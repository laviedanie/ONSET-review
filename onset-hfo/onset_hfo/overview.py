"""The whole recording at a glance: where the signal changes, and how much.

The review window analyses a minute. A clinician scrolling a night of
intracranial EEG looks for something else first: *where* in the hours the
signal stops looking like itself, which contacts change first, and when the
change is at its strongest. This module answers that question for a whole
file, read a chunk at a time so an hour at 5 kHz never sits in memory.

**What is measured.** The file is cut into short windows (2 s by default). In
each window, for each contact:

* line length -- the summed sample-to-sample change, per second; it rises
  with amplitude and with frequency, and is the classic seizure-onset feature;
* the energy ratio of fast (beta-gamma, 12--127 Hz) to slow (theta-alpha,
  4--12 Hz) activity, the quantity the Epileptogenicity Index is built on
  (Bartolomei et al. 2008);
* the energy in the ripple band (80--250 Hz, capped at 0.45 of the sampling
  rate), where high-frequency oscillations live.

Each is taken as a logarithm and expressed in robust standard deviations from
*that contact's own* median over the whole file (median and MAD, so a few
minutes of seizure do not move the baseline). A contact's score in a window is
the mean of its three; the recording's index is the mean of its highest
scores (the top tenth of contacts, at least three), so a change on a handful
of contacts is seen and a single noisy contact is not enough.

**What is reported.** Every stretch where the index stays above a threshold
(3 robust SD by default) for a few seconds is an *episode*: when it first
crossed (``start``), when it peaked (``peak``), and which contacts led at each.
The file's own seizure marks are carried alongside for comparison.

**What it is not.** Not a seizure detector, and not validated as one. Movement,
chewing and electrode artefacts raise line length too, which is why every
episode is a place to look, never a finding, and why the marks a clinician
made are drawn next to it.
"""

from __future__ import annotations

import math
import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

__all__ = ["Episode", "Overview", "FileSpan", "scan", "scan_array", "file_spans",
           "find_episodes", "DEFAULT_WINDOW_S", "DEFAULT_THRESHOLD"]

DEFAULT_WINDOW_S = 2.0
DEFAULT_THRESHOLD = 3.0
#: How long the index must stay up to count, and how short a dip still joins
#: two stretches into one episode.
DEFAULT_SUSTAIN_S = 6.0
DEFAULT_MERGE_S = 10.0
#: Seconds read at a time. Sixty seconds of 64 contacts at 5 kHz is 77 MB as
#: float32; the whole of a long file never is.
CHUNK_S = 60.0
FEATURES = ("line_length", "energy_ratio", "ripple_energy")
FEATURE_LABELS = {"line_length": "line length",
                  "energy_ratio": "fast/slow energy ratio",
                  "ripple_energy": "ripple-band energy"}
#: Channel types that are scanned; everything else (ECG, EMG, triggers) is not.
SCANNED_TYPES = ("seeg", "ecog", "eeg", "dbs")

_SEGMENT_RE = re.compile(r"^(?P<stem>.+)_seg(?P<n>\d+)_from_(?P<t>[0-9.]+)s$")


@dataclass(frozen=True)
class FileSpan:
    """One file of the recording and where it sits in the original's seconds."""
    path: Path
    offset_s: float = 0.0


@dataclass
class Episode:
    start: float                  #: original-recording seconds
    peak: float
    stop: float
    peak_index: float
    first_channels: list[str] = field(default_factory=list)
    peak_channels: list[str] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return self.stop - self.start


@dataclass
class Overview:
    times: np.ndarray             #: window starts, original-recording seconds
    window_s: float
    channels: list[str]
    #: (feature, channel, window) robust z, NaN where nothing was recorded
    z: np.ndarray
    score: np.ndarray             #: (channel, window)
    index: np.ndarray             #: (window,)
    threshold: float
    episodes: list[Episode]
    marks: list[dict]             #: the files' seizure marks, original seconds
    clock: np.ndarray             #: (window,) seconds after midnight, NaN unknown
    sfreq: float
    notes: list[str] = field(default_factory=list)

    @property
    def duration(self) -> float:
        """Seconds actually recorded: the gaps between the stretches of an
        EDF+D file are on the time axis but were never recorded."""
        recorded = np.isfinite(self.index) if len(self.index) else np.zeros(0, bool)
        return float(int(recorded.sum()) * self.window_s)

    @property
    def span(self) -> float:
        """Seconds from the first window to the end of the last, gaps included."""
        return float(len(self.times) * self.window_s)

    def strongest(self) -> Episode | None:
        return max(self.episodes, key=lambda e: e.peak_index, default=None)

    def clock_at(self, t: float) -> float | None:
        """Seconds after midnight at original second `t`, or None."""
        if not len(self.times):
            return None
        i = int(np.clip(np.searchsorted(self.times, t, side="right") - 1,
                        0, len(self.times) - 1))
        c = self.clock[i]
        if not np.isfinite(c):
            return None
        return float((c + (t - self.times[i])) % 86400.0)

    def to_npz(self, path) -> None:
        import json

        np.savez_compressed(
            path, times=self.times, z=self.z, score=self.score, index=self.index,
            clock=self.clock,
            meta=json.dumps({
                "window_s": self.window_s, "channels": self.channels,
                "threshold": self.threshold, "sfreq": self.sfreq,
                "marks": self.marks, "notes": self.notes,
                "episodes": [e.__dict__ for e in self.episodes]}))

    @classmethod
    def from_npz(cls, path) -> Overview:
        import json

        with np.load(path, allow_pickle=False) as data:
            meta = json.loads(str(data["meta"]))
            return cls(times=data["times"], window_s=meta["window_s"],
                       channels=meta["channels"], z=data["z"], score=data["score"],
                       index=data["index"], threshold=meta["threshold"],
                       episodes=[Episode(**e) for e in meta["episodes"]],
                       marks=meta["marks"], clock=data["clock"],
                       sfreq=meta["sfreq"], notes=meta.get("notes", []))


# -- the measurements -------------------------------------------------------------
def _bands(sfreq: float) -> dict[str, tuple[float, float]]:
    top = 0.45 * sfreq
    return {"slow": (4.0, 12.0), "fast": (12.0, min(127.0, top)),
            "ripple": (80.0, min(250.0, top))}


def window_features(data: np.ndarray, sfreq: float, window_s: float,
                    line_freq: float | None = 50.0) -> np.ndarray:
    """(feature, channel, window) raw measurements for consecutive windows.

    `data` is (channel, sample) in volts; a trailing part shorter than a
    window is dropped. Band energies come from one Hann-windowed FFT per
    window with the mains frequency and its harmonics (±2 Hz) left out, so a
    noisy recording does not read as fast activity.
    """
    from scipy import fft as _fft

    n = int(round(window_s * sfreq))
    n_ch, n_samp = data.shape
    n_win = n_samp // n
    out = np.full((len(FEATURES), n_ch, n_win), np.nan)
    if n_win == 0:
        return out
    x = np.asarray(data[:, :n_win * n], dtype=np.float32).reshape(n_ch, n_win, n)
    out[0] = np.abs(np.diff(x, axis=2)).sum(axis=2) / window_s
    x = x - x.mean(axis=2, keepdims=True)
    x *= np.hanning(n).astype(np.float32)
    power = np.abs(_fft.rfft(x, axis=2, workers=-1)) ** 2
    freqs = np.fft.rfftfreq(n, 1.0 / sfreq)
    keep = np.ones_like(freqs, dtype=bool)
    if line_freq:
        for k in range(1, int(freqs[-1] // line_freq) + 1):
            keep &= np.abs(freqs - k * line_freq) > 2.0
    bands = _bands(sfreq)

    def energy(name: str) -> np.ndarray:
        lo, hi = bands[name]
        sel = keep & (freqs >= lo) & (freqs < hi)
        if hi <= lo or not sel.any():
            return np.full((n_ch, n_win), np.nan)
        return power[..., sel].sum(axis=2)

    slow = energy("slow")
    with np.errstate(divide="ignore", invalid="ignore"):
        out[1] = energy("fast") / slow
    out[2] = energy("ripple")
    return out


def robust_z(raw_features: np.ndarray) -> np.ndarray:
    """Log, then robust SD from each contact's own median over all windows."""
    with np.errstate(divide="ignore", invalid="ignore"):
        logged = np.log(np.where(raw_features > 0, raw_features, np.nan))
        median = np.nanmedian(logged, axis=2, keepdims=True)
        mad = np.nanmedian(np.abs(logged - median), axis=2, keepdims=True) * 1.4826
        mad = np.where(mad > 1e-9, mad, np.nan)
        return (logged - median) / mad


def summarise(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """A contact's score (mean of its features) and the recording's index
    (mean of the top tenth of contacts, at least three)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        score = np.nanmean(z, axis=0)
    n_ch = score.shape[0]
    k = max(1, min(n_ch, max(3, int(math.ceil(0.1 * n_ch)))))
    filled = np.where(np.isfinite(score), score, -np.inf)
    top = -np.sort(-filled, axis=0)[:k]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        top = np.where(np.isfinite(top), top, np.nan)
        index = np.nanmean(top, axis=0)
    # a three-window running median: one window of a cable knock is not a change
    if index.size >= 3:
        padded = np.concatenate([index[:1], index, index[-1:]])
        stacked = np.vstack([padded[:-2], padded[1:-1], padded[2:]])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            index = np.nanmedian(stacked, axis=0)
    return score, index


def find_episodes(index: np.ndarray, score: np.ndarray, times: np.ndarray,
                  window_s: float, channels: list[str],
                  threshold: float = DEFAULT_THRESHOLD,
                  sustain_s: float = DEFAULT_SUSTAIN_S,
                  merge_s: float = DEFAULT_MERGE_S, top: int = 5) -> list[Episode]:
    """Stretches where the index stays at or above `threshold`."""
    above = np.nan_to_num(index, nan=-np.inf) >= threshold
    runs: list[list[int]] = []
    i = 0
    while i < above.size:
        if above[i]:
            j = i
            while j + 1 < above.size and above[j + 1]:
                j += 1
            runs.append([i, j])
            i = j + 1
        else:
            i += 1
    merged: list[list[int]] = []
    for run in runs:
        if merged and (times[run[0]] - times[merged[-1][1]] - window_s) <= merge_s:
            merged[-1][1] = run[1]
        else:
            merged.append(run)

    def leaders(column: int) -> list[str]:
        values = np.nan_to_num(score[:, column], nan=-np.inf)
        order = np.argsort(-values)
        return [channels[c] for c in order[:top] if values[c] >= threshold] or \
               [channels[c] for c in order[:min(3, len(order))]]

    episodes = []
    for a, b in merged:
        if (b - a + 1) * window_s < sustain_s:
            continue
        p = a + int(np.nanargmax(index[a:b + 1]))
        episodes.append(Episode(start=float(times[a]), peak=float(times[p]),
                                stop=float(times[b] + window_s),
                                peak_index=float(index[p]),
                                first_channels=leaders(a), peak_channels=leaders(p)))
    return episodes


def scan_array(data: np.ndarray, sfreq: float, channels: list[str], *,
               window_s: float = DEFAULT_WINDOW_S, line_freq: float | None = 50.0,
               threshold: float = DEFAULT_THRESHOLD, offset_s: float = 0.0,
               marks: list[dict] | None = None) -> Overview:
    """`scan` for a signal already in memory (tests, the console)."""
    features = window_features(data, sfreq, window_s, line_freq)
    times = offset_s + np.arange(features.shape[2]) * window_s
    return _finish(features, times, window_s, channels, threshold, sfreq,
                   marks or [], np.full(times.size, np.nan), [])


def _finish(features, times, window_s, channels, threshold, sfreq, marks,
            clock, notes) -> Overview:
    z = robust_z(features)
    score, index = summarise(z)
    episodes = find_episodes(index, score, times, window_s, channels, threshold)
    return Overview(times=times, window_s=window_s, channels=list(channels), z=z,
                    score=score, index=index, threshold=threshold,
                    episodes=episodes, marks=marks, clock=clock, sfreq=sfreq,
                    notes=notes)


# -- reading a file -----------------------------------------------------------------
def file_spans(path, all_segments: bool = True) -> list[FileSpan]:
    """The file, or with `all_segments` every segment split from the same
    EDF+D original, each at its offset in the original's seconds."""
    path = Path(path)
    match = _SEGMENT_RE.match(path.stem)
    if not match:
        return [FileSpan(path, 0.0)]
    if not all_segments:
        return [FileSpan(path, float(match["t"]))]
    spans = []
    for sibling in path.parent.glob(f"{match['stem']}_seg*_from_*s{path.suffix}"):
        m = _SEGMENT_RE.match(sibling.stem)
        if m and m["stem"] == match["stem"]:
            spans.append((int(m["n"]), FileSpan(sibling, float(m["t"]))))
    return [span for _n, span in sorted(spans)] or [FileSpan(path, float(match["t"]))]


def _picks(raw, channel_types: dict[str, str] | None) -> tuple[list[int], list[str]]:
    types = dict(zip(raw.ch_names, raw.get_channel_types(), strict=True))
    for name, kind in (channel_types or {}).items():
        if name in types:
            types[name] = kind
    wanted = ("seeg", "ecog") if any(t in ("seeg", "ecog") for t in types.values()) \
        else SCANNED_TYPES
    bads = set(raw.info.get("bads") or [])
    from onset_hfo.io import service_channel

    # An amplifier's service inputs (BP, DC, E, ECG...) are left out unless
    # the reviewer typed one as a contact on purpose.
    stated = set(channel_types or {})
    keep = [i for i, name in enumerate(raw.ch_names)
            if types[name] in wanted and name not in bads
            and (name in stated or not service_channel(name))]
    return keep, [raw.ch_names[i] for i in keep]


def scan(spans: list[FileSpan], *, channel_types: dict[str, str] | None = None,
         window_s: float = DEFAULT_WINDOW_S, line_freq: float | None = 50.0,
         threshold: float = DEFAULT_THRESHOLD, progress=None,
         should_stop=None) -> Overview:
    """Read every file in `spans` a chunk at a time and measure every window.

    `progress(fraction, message)` is called as chunks finish; `should_stop()`
    returning True ends the scan early with what has been read. Gaps between
    files are left as empty windows, so the time axis stays the original's.
    """
    from onset_hfo import edfplus
    from onset_hfo.io import _read, clean_contact_names, detect_format

    readers = []
    for span in spans:
        fmt = detect_format(span.path)
        if fmt is None:
            raise ValueError(f"cannot read {span.path.name}")
        readers.append((span, _read(span.path, fmt, preload=False)))

    first_raw = readers[0][1]
    _keep, names = _picks(first_raw, channel_types)
    if not names:
        raise ValueError("no intracranial (or EEG) channel to scan; check the channel types")
    sfreq = float(first_raw.info["sfreq"])
    n_win_s = int(round(window_s * sfreq))
    total_s = sum(raw.n_times / float(raw.info["sfreq"]) for _s, raw in readers)
    done_s = 0.0
    blocks, block_times, block_clock, marks, notes = [], [], [], [], []
    expected_end = None
    for span, raw in readers:
        if float(raw.info["sfreq"]) != sfreq:
            notes.append(f"{span.path.name} is sampled at {raw.info['sfreq']:g} Hz, "
                         f"not {sfreq:g} Hz: left out")
            continue
        index_of = {name: i for i, name in enumerate(raw.ch_names)}
        missing = [n for n in names if n not in index_of]
        if missing:
            notes.append(f"{span.path.name} lacks {len(missing)} contact(s): left out")
            continue
        picks = [index_of[n] for n in names]
        start_clock = edfplus.start_clock_s(raw)
        try:
            for mark in edfplus.seizure_marks(raw):
                marks.append({"onset": mark["onset"] + span.offset_s,
                              "offset": None if mark["offset"] is None
                              else mark["offset"] + span.offset_s,
                              "label": mark["label"]})
        except Exception:
            pass
        if expected_end is not None and span.offset_s > expected_end + window_s:
            gap = int((span.offset_s - expected_end) // window_s)
            blocks.append(np.full((len(FEATURES), len(names), gap), np.nan))
            block_times.append(expected_end + np.arange(gap) * window_s)
            block_clock.append(np.full(gap, np.nan))
        chunk = max(n_win_s, int(CHUNK_S * sfreq) // n_win_s * n_win_s)
        local = 0
        while local + n_win_s <= raw.n_times:
            if should_stop is not None and should_stop():
                notes.append("the scan was stopped before the end of the recording")
                break
            stop = min(raw.n_times, local + chunk)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                data = raw.get_data(picks=picks, start=local, stop=stop)
            feats = window_features(data, sfreq, window_s, line_freq)
            t_local = local / sfreq + np.arange(feats.shape[2]) * window_s
            blocks.append(feats)
            block_times.append(span.offset_s + t_local)
            block_clock.append((start_clock + t_local) % 86400.0
                               if start_clock is not None else np.full(t_local.size, np.nan))
            done_s += (stop - local) / sfreq
            local = stop
            if progress is not None:
                progress(min(0.99, done_s / max(total_s, 1e-9)),
                         f"{done_s / 60:.0f} of {total_s / 60:.0f} min read")
        else:
            expected_end = span.offset_s + raw.n_times / sfreq
            continue
        break                                  # stopped
    if not blocks:
        raise ValueError("nothing could be read from this recording")
    features = np.concatenate(blocks, axis=2)
    times = np.concatenate(block_times)
    clock = np.concatenate(block_clock)
    shown = clean_contact_names(names)
    channels = [shown.get(n, n) for n in names]
    notes.insert(0, f"{len(channels)} contacts, {times.size} windows of {window_s:g} s, "
                    f"{sfreq:g} Hz; features: "
                    + ", ".join(FEATURE_LABELS[f] for f in FEATURES))
    if _bands(sfreq)["ripple"][1] <= _bands(sfreq)["ripple"][0]:
        notes.append(f"at {sfreq:g} Hz the ripple band is out of reach; that "
                     "feature is left out")
    overview = _finish(features, times, window_s, channels, threshold, sfreq,
                       marks, clock, notes)
    if progress is not None:
        progress(1.0, f"{len(overview.episodes)} episode(s) above {threshold:g}")
    return overview
