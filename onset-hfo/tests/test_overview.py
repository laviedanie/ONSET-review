"""Review › Whole recording: the scan of a whole file, and its page.

A synthetic recording with a seizure-like change planted at a known second on
known contacts: the scan must put the first signs just after it, on those
contacts, and its peak inside it; the file's own "Onset" mark must come back
at the right time; a scan read from a file in chunks must match the same
signal scanned in memory.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from onset_hfo.overview import (
    FileSpan,
    Overview,
    file_spans,
    find_episodes,
    scan,
    scan_array,
)

SF = 1000.0
T = 480.0
ONSET = 240.0


def _signal(n_channels: int = 12, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(int(SF * T)) / SF
    x = rng.standard_normal((n_channels, t.size)) * 20e-6
    x += 10e-6 * np.sin(2 * np.pi * 8 * t)

    def plant(channel: int, t0: float, duration: float, amplitude: float) -> None:
        inside = (t >= t0) & (t < t0 + duration)
        tt = t[inside] - t0
        ramp = np.clip(tt / 8.0, 0.0, 1.0)
        x[channel, inside] += amplitude * ramp * (np.sin(2 * np.pi * 25 * tt)
                                                  + 0.5 * np.sin(2 * np.pi * 120 * tt))

    for channel in (0, 1, 2):
        plant(channel, ONSET, 40.0, 80e-6)
    for channel in (3, 4, 5):
        plant(channel, ONSET + 12.0, 28.0, 60e-6)
    return x


NAMES = [f"A{i + 1}" for i in range(12)]


def test_the_planted_change_is_found_where_it_is():
    overview = scan_array(_signal(), SF, NAMES, window_s=2.0)
    assert len(overview.episodes) == 1
    episode = overview.episodes[0]
    assert ONSET <= episode.start <= ONSET + 8.0          # first signs, with the ramp
    assert episode.start < episode.peak < ONSET + 40.0    # most pronounced, inside it
    assert set(episode.first_channels[:3]) <= {"A1", "A2", "A3"}
    assert episode.peak_index > overview.threshold


def test_a_quiet_recording_has_no_episode():
    rng = np.random.default_rng(1)
    quiet = rng.standard_normal((8, int(SF * 300))) * 20e-6
    overview = scan_array(quiet, SF, NAMES[:8], window_s=2.0)
    assert overview.episodes == []


def test_a_higher_threshold_finds_less():
    overview = scan_array(_signal(), SF, NAMES, window_s=2.0)
    strict = find_episodes(overview.index, overview.score, overview.times,
                           overview.window_s, overview.channels, threshold=50.0)
    assert strict == []


def _fif(tmp_path, marks=True):
    mne = pytest.importorskip("mne")
    info = mne.create_info(NAMES, SF, ch_types="seeg")
    raw = mne.io.RawArray(_signal(), info, verbose="ERROR")
    if marks:
        raw.set_annotations(mne.Annotations([ONSET + 3.0], [0.0], ["Onset"]))
    path = tmp_path / "synthetic_raw.fif"
    raw.save(path, verbose="ERROR")
    return path


def test_a_file_read_in_chunks_matches_the_signal_in_memory(tmp_path):
    path = _fif(tmp_path)
    steps = []
    from_file = scan([FileSpan(path)], window_s=2.0,
                     progress=lambda f, m: steps.append(f))
    in_memory = scan_array(_signal(), SF, NAMES, window_s=2.0)
    np.testing.assert_allclose(from_file.index, in_memory.index, rtol=1e-4, atol=1e-4)
    assert [e.start for e in from_file.episodes] == [e.start for e in in_memory.episodes]
    assert steps and steps[-1] == 1.0
    assert [m["onset"] for m in from_file.marks] == [pytest.approx(ONSET + 3.0)]


def test_the_scan_round_trips_through_its_cache(tmp_path):
    overview = scan_array(_signal(), SF, NAMES, window_s=2.0,
                          marks=[{"onset": 240.0, "offset": None, "label": "Onset"}])
    overview.to_npz(tmp_path / "o.npz")
    again = Overview.from_npz(tmp_path / "o.npz")
    assert again.channels == overview.channels
    assert [e.start for e in again.episodes] == [e.start for e in overview.episodes]
    assert again.marks == overview.marks
    np.testing.assert_array_equal(again.index, overview.index)


def test_a_gap_between_segments_is_not_counted_as_recorded(tmp_path):
    mne = pytest.importorskip("mne")
    pytest.importorskip("edfio")
    info = mne.create_info(NAMES, SF, ch_types="seeg")
    signal = _signal()
    for n, (start, piece) in enumerate(((0.0, signal[:, :int(120 * SF)]),
                                        (600.0, signal[:, int(120 * SF):int(300 * SF)])), 1):
        raw = mne.io.RawArray(piece, info, verbose="ERROR")
        mne.export.export_raw(tmp_path / f"p_seg{n}_from_{start:.1f}s.edf", raw,
                              verbose="ERROR")
    overview = scan(file_spans(tmp_path / "p_seg1_from_0.0s.edf"), window_s=2.0)
    assert overview.span >= 780.0
    assert overview.duration == pytest.approx(300.0, abs=4.0)


def test_segments_of_one_edf_plus_d_file_are_found_together(tmp_path):
    for name in ("p1_seg1_from_0.0s.edf", "p1_seg2_from_2651.0s.edf",
                 "p2_seg1_from_0.0s.edf"):
        (tmp_path / name).write_bytes(b"")
    spans = file_spans(tmp_path / "p1_seg2_from_2651.0s.edf")
    assert [(s.path.name, s.offset_s) for s in spans] == [
        ("p1_seg1_from_0.0s.edf", 0.0), ("p1_seg2_from_2651.0s.edf", 2651.0)]
    alone = file_spans(tmp_path / "p1_seg2_from_2651.0s.edf", all_segments=False)
    assert [(s.path.name, s.offset_s) for s in alone] == [("p1_seg2_from_2651.0s.edf", 2651.0)]
    assert file_spans(tmp_path / "other.edf")[0].offset_s == 0.0


def test_the_page_draws_the_scan_and_lists_the_episode(tmp_path):
    pytest.importorskip("qtpy.QtWidgets", reason="the review extra is not installed")
    pytest.importorskip("pyqtgraph")
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtWidgets import QApplication

    from onset_review.overview_view import OverviewPanel

    app = QApplication.instance() or QApplication([])
    path = _fif(tmp_path)
    session = SimpleNamespace(request=SimpleNamespace(path=path, channel_types=(),
                                                      line_freq=50.0))
    os.environ["ONSET_HFO_HOME"] = str(tmp_path / "home")
    panel = OverviewPanel(session)
    panel.set_overview(scan([FileSpan(path)], window_s=2.0))
    app.processEvents()
    assert panel.table.rowCount() == 1
    assert "A1" in panel.table.item(0, 3).text() or "A2" in panel.table.item(0, 3).text()
    assert "after first signs" in panel.table.item(0, 4).text()
    assert "first signs" in panel.headline.text()
    asked = []
    panel.analyseRequested.connect(lambda a, b: asked.append((a, b)))
    panel.table.selectRow(0)
    panel._analyse_selected()
    assert asked and asked[0][0] < ONSET + 8.0 < asked[0][1]


def test_the_page_is_after_map_in_review():
    from onset_review import pages

    review = dict((key, [p for p, _ in group]) for key, _label, group in pages.SECTIONS)
    order = review["review"]
    assert order.index("overview") == order.index("map") + 1
