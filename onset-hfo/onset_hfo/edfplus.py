"""EDF+D: recordings with gaps, and the clock time of a recording.

A clinical system that exports only the stretches around seizures (Nihon
Kohden does this) writes an *EDF+D* file: one file, several segments, and
between them a gap that can last an hour. The data records carry their own
start times in the annotation channel; MNE ignores them and reads the records
back to back. Every time after the first gap is then wrong by the length of
the gap, and the marks that fall after the (shortened) end are dropped.

This module reads the record times, says where the segments are, and writes
each segment as an ordinary continuous EDF+C file next to the original, with
its own start time in the header and its marks moved to its own time base.
The data records are copied byte for byte: nothing is resampled or rescaled.

It also gives the time of day a recording started, so that a finding can be
quoted the way a clinician's viewer shows it ("10:16:17.4") as well as in
seconds from the start of the file.
"""

from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass
from pathlib import Path

__all__ = ["Segment", "is_discontinuous", "segments", "split", "start_clock_s",
           "seizure_marks",
           "clock", "when"]

_TAL_SEP = "\x14"
_DUR_SEP = "\x15"


@dataclass(frozen=True)
class Segment:
    index: int              # 1-based
    first_record: int
    n_records: int
    start_s: float          # seconds from the file's header start time
    duration_s: float

    @property
    def stop_s(self) -> float:
        return self.start_s + self.duration_s


def _header(handle) -> dict:
    head = handle.read(256).decode("latin-1")
    ns = int(head[252:256])
    signals = handle.read(ns * 256).decode("latin-1")

    def field(offset: int, width: int) -> list[str]:
        base = ns * offset
        return [signals[base + i * width: base + (i + 1) * width] for i in range(ns)]

    labels = [x.strip() for x in field(0, 16)]
    spr = [int(x) for x in field(216, 8)]
    return {"head": head, "ns": ns, "labels": labels, "spr": spr,
            "n_records": int(head[236:244]), "record_s": float(head[244:252]),
            "reserved": head[192:236], "header_bytes": 256 + ns * 256}


def is_discontinuous(path) -> bool:
    """True for an EDF+D file."""
    path = Path(path)
    if path.suffix.lower() not in (".edf", ".bdf"):
        return False
    try:
        with open(path, "rb") as handle:
            return _header(handle)["reserved"].startswith("EDF+D")
    except (OSError, ValueError):
        return False


def _record_onsets(path) -> tuple[dict, list[float], list[list[tuple]]]:
    """Every record's start time and the marks it carries (onset, duration, text)."""
    with open(path, "rb") as handle:
        info = _header(handle)
        if "EDF Annotations" not in info["labels"]:
            raise ValueError("an EDF+ file without an annotation channel")
        k = info["labels"].index("EDF Annotations")
        width = 2 if not path.suffix.lower() == ".bdf" else 3
        record_bytes = width * sum(info["spr"])
        offset = width * sum(info["spr"][:k])
        length = width * info["spr"][k]
        onsets, marks = [], []
        for _ in range(info["n_records"]):
            block = handle.read(record_bytes)
            if len(block) < record_bytes:
                break
            text = block[offset:offset + length].decode("latin-1")
            here, kept = _parse_tals(text)
            onsets.append(here if here is not None else float("nan"))
            marks.append(kept)
    return info, onsets, marks


_ONSET = re.compile(r"^[+-]\d+(?:\.\d*)?(?:\x15\d+(?:\.\d*)?)?$")


def _parse_tals(text: str) -> tuple[float | None, list[tuple]]:
    """A record's time and its marks. Tolerant of exporters (Nihon Kohden)
    that run the time-keeping TAL into the next without the 0x00 between."""
    here, kept, current = None, [], None
    for token in text.replace("\x00", "\x14").split(_TAL_SEP):
        if _ONSET.match(token):
            onset_text, _, dur_text = token.partition(_DUR_SEP)
            current = (float(onset_text), float(dur_text) if dur_text else 0.0)
            if here is None:
                here = current[0]           # the first stamp is the record's own time
        elif token and current is not None:
            kept.append((current[0], current[1], token))
    return here, kept


def segments(path) -> list[Segment]:
    """The continuous stretches of an EDF+ file, in file order."""
    path = Path(path)
    info, onsets, _ = _record_onsets(path)
    rec = info["record_s"]
    out, first = [], 0
    for i in range(1, len(onsets) + 1):
        if i == len(onsets) or abs(onsets[i] - (onsets[i - 1] + rec)) > 1e-3:
            out.append(Segment(len(out) + 1, first, i - first, onsets[first],
                               (i - first) * rec))
            first = i
    return out


def _start_datetime(head: str) -> _dt.datetime | None:
    try:
        day, month, year = (int(x) for x in head[168:176].split("."))
        hour, minute, second = (int(x) for x in head[176:184].split("."))
    except ValueError:
        return None
    year += 2000 if year < 85 else 1900
    return _dt.datetime(year, month, day, hour, minute, second)


def _tal(onset: float, texts=(), duration: float | None = None) -> str:
    stamp = f"{onset:+.6f}".rstrip("0").rstrip(".") if onset else "+0"
    if duration:
        stamp += f"{_DUR_SEP}{duration:g}"
    body = "".join(t + _TAL_SEP for t in texts) or _TAL_SEP   # time-keeping: an empty text
    return stamp + _TAL_SEP + body + "\x00"


def split(path, out_dir=None) -> list[Path]:
    """Write every segment of an EDF+D file as its own EDF+C file.

    Files go to ``<name>_segments/`` beside the original unless `out_dir` is
    given, named ``<name>_seg<k>_from_<start>s.edf``. A file that is already
    continuous is returned as it is.
    """
    path = Path(path)
    if not is_discontinuous(path):
        return [path]
    info, onsets, marks = _record_onsets(path)
    parts = segments(path)
    out = Path(out_dir) if out_dir else path.with_name(path.stem + "_segments")
    out.mkdir(parents=True, exist_ok=True)
    width = 3 if path.suffix.lower() == ".bdf" else 2
    k = info["labels"].index("EDF Annotations")
    record_bytes = width * sum(info["spr"])
    a_off, a_len = width * sum(info["spr"][:k]), width * info["spr"][k]
    start = _start_datetime(info["head"])
    written = []
    with open(path, "rb") as handle:
        signal_header = None
        handle.seek(256)
        signal_header = handle.read(info["ns"] * 256)
        for seg in parts:
            whole = int(seg.start_s)                 # the header holds whole seconds
            head = bytearray(info["head"].encode("latin-1"))
            if start is not None:
                begin = start + _dt.timedelta(seconds=whole)
                head[168:176] = begin.strftime("%d.%m.%y").encode()
                head[176:184] = begin.strftime("%H.%M.%S").encode()
            head[192:236] = "EDF+C".ljust(44).encode()
            head[236:244] = str(seg.n_records).ljust(8).encode()
            name = out / f"{path.stem}_seg{seg.index}_from_{seg.start_s:.1f}s.edf"
            with open(name, "wb") as target:
                target.write(bytes(head))
                target.write(signal_header)
                handle.seek(info["header_bytes"] + seg.first_record * record_bytes)
                for r in range(seg.n_records):
                    block = bytearray(handle.read(record_bytes))
                    # Time-keeping first, relative to the new header start; the
                    # fraction of a second the header cannot hold stays in it.
                    t0 = onsets[seg.first_record + r] - whole
                    here = marks[seg.first_record + r]
                    text = _tal(t0) + "".join(_tal(o - whole, (x,), d) for o, d, x in here)
                    if len(text.encode("latin-1")) > a_len:      # durations dropped first
                        text = _tal(t0) + "".join(_tal(o - whole, (x,)) for o, _d, x in here)
                    raw = text.encode("latin-1")
                    if len(raw) > a_len:
                        raise ValueError(f"the marks of record {seg.first_record + r} do "
                                         "not fit its annotation space once re-timed")
                    block[a_off:a_off + a_len] = raw + b"\x00" * (a_len - len(raw))
                    target.write(bytes(block))
            written.append(name)
    return written


# -- clock time --------------------------------------------------------------

def start_clock_s(raw) -> float | None:
    """Seconds after midnight at which `raw`'s first sample was recorded, or
    None when the file carries no start time."""
    when_ = raw.info.get("meas_date")
    if when_ is None:
        return None
    first = float(getattr(raw, "first_time", 0.0) or 0.0)
    return (when_.hour * 3600 + when_.minute * 60 + when_.second
            + when_.microsecond / 1e6 + first) % 86400.0


def seizure_marks(raw) -> list[dict]:
    """The seizure marks a file carries, in its own seconds.

    Every annotation that reads as a seizure onset ("Onset", "SZ onset",
    "EEG onset", "seizure start", ...; the same rule the public datasets are
    read with, `onset_hfo.datasets`), each with the end mark that follows it
    when there is one ("Offset", "SZ end", ...). Recording bookkeeping such
    as Nihon Kohden's "REC START" is not a seizure. Returned as dicts with
    ``onset`` and ``offset`` (seconds from the start of the file, ``offset``
    None when the file marks no end) and the ``label`` as written.

    For display only: the analysis does not change because a file is marked.
    """
    from onset_hfo.datasets import _NOT_A_SEIZURE_RE, _OFFSET_RE, _ONSET_RE

    annotations = getattr(raw, "annotations", None)
    if annotations is None or not len(annotations):
        return []
    first = float(getattr(raw, "first_time", 0.0) or 0.0)
    marks: list[dict] = []
    for onset, text in sorted(zip(annotations.onset, annotations.description),
                              key=lambda pair: float(pair[0])):
        label = str(text).strip()
        t = float(onset) - first
        if not label or _NOT_A_SEIZURE_RE.search(label):
            continue
        if _OFFSET_RE.search(label):
            for mark in reversed(marks):
                if mark["offset"] is None and mark["onset"] <= t:
                    mark["offset"] = t
                    break
            continue
        if _ONSET_RE.search(label):
            marks.append({"onset": t, "offset": None, "label": label})
    return marks


def clock(seconds_after_midnight: float, decimals: int = 1) -> str:
    """'10:16:17.4'."""
    s = float(seconds_after_midnight) % 86400.0
    h, rest = divmod(s, 3600)
    m, sec = divmod(rest, 60)
    width = 2 if decimals <= 0 else 3 + decimals
    if round(sec, max(decimals, 0)) >= 60:            # 59.96 s shown as 60.0
        sec = 0.0
        m += 1
        if m >= 60:
            m, h = 0, (h + 1) % 24
    return f"{int(h):02d}:{int(m):02d}:{sec:0{width}.{max(decimals, 0)}f}"


def when(t_file: float, start_clock: float | None = None) -> str:
    """A time a clinician can find again: the clock time when the file has
    one, and the seconds from the start of the file in either case."""
    if t_file is None or t_file != t_file:
        return "—"
    seconds = f"{float(t_file):.1f} s"
    if start_clock is None:
        return seconds
    return f"{clock(start_clock + float(t_file))} ({seconds})"


def split_for_reading(path) -> list[Path]:
    """`split`, into the folder beside the file when it can be written to and
    into this software's own cache otherwise; segments already written are
    reused."""
    import os

    path = Path(path)
    beside = path.with_name(path.stem + "_segments")
    home = Path(os.environ.get("ONSET_HFO_HOME", Path.home() / ".onset-hfo"))
    for folder in (beside, home / "segments" / path.stem):
        done = sorted(folder.glob(f"{path.stem}_seg*_from_*s.edf")) if folder.exists() else []
        if done and len(done) == len(segments(path)):
            return sorted(done, key=lambda p: int(p.name.split("_seg")[1].split("_")[0]))
        try:
            return split(path, folder)
        except OSError:
            continue
    raise OSError(f"could not write the segments of {path.name} anywhere")


def describe(segment_file) -> str:
    """One line a reader chooses a segment by: when it starts, how long, and
    the seizure marks in it, all as clock time and seconds."""
    import mne

    raw = mne.io.read_raw_edf(segment_file, preload=False, verbose="ERROR")
    start = start_clock_s(raw)
    length = raw.n_times / raw.info["sfreq"]
    marks = [f"{d} at {when(o, start)}" for o, d in
             zip(raw.annotations.onset, raw.annotations.description)
             if "onset" in str(d).lower() or "seiz" in str(d).lower()]
    head = (f"starts {clock(start, 0)}, " if start is not None else "") + f"{length:.0f} s"
    return head + ("; " + "; ".join(marks) if marks else "; no seizure mark")
