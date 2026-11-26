"""The seizure marks a clinical file carries: found, paired, shown, exported."""
import mne
import numpy as np
import pytest

from onset_hfo.edfplus import seizure_marks


def _raw(marks):
    info = mne.create_info(["A1-A2", "A2-A3"], 1000.0, "seeg")
    raw = mne.io.RawArray(np.zeros((2, 60_000)), info, verbose=False)
    raw.set_annotations(mne.Annotations([t for t, _ in marks], [0.0] * len(marks),
                                        [d for _, d in marks]))
    return raw


def test_nihon_kohden_onset_without_an_end():
    raw = _raw([(0.0, "Segment: REC START stereo-AV"), (0.0, "A1+A2 OFF"), (34.0, "Onset")])
    assert seizure_marks(raw) == [{"onset": 34.0, "offset": None, "label": "Onset"}]


def test_onsets_pair_with_the_next_end():
    raw = _raw([(10.0, "SZ onset"), (25.5, "SZ end"), (40.0, "EEG onset"), (52.0, "Offset")])
    marks = seizure_marks(raw)
    assert [(m["onset"], m["offset"]) for m in marks] == [(10.0, 25.5), (40.0, 52.0)]


def test_bookkeeping_and_other_notes_are_not_seizures():
    raw = _raw([(0.0, "REC START"), (5.0, "Eyes closed"), (9.0, "artefact")])
    assert seizure_marks(raw) == []


def test_the_comparison_workbook_has_the_seizure_sheet(tmp_path, monkeypatch):
    openpyxl = pytest.importorskip("openpyxl")
    from types import SimpleNamespace

    import pandas as pd

    import onset_review.trends as trends
    from onset_review import sharetable

    session = SimpleNamespace(
        recording=SimpleNamespace(start_clock_s=36943.0, seizure_marks=(
            {"onset": 34.0, "offset": 80.0, "label": "Onset"},)),
        findings=pd.DataFrame(), candidates=[], read=None, events=[],
        request=SimpleNamespace(primary="rms"))
    monkeypatch.setattr(sharetable, "_settings_rows", lambda s, r: [("Versions", "test")])
    monkeypatch.setattr(trends, "event_table", lambda s: pd.DataFrame(
        columns=["t_file", "channel", "kind", "detector", "duration_ms",
                 "frequency_hz", "amplitude_uv", "key"]))
    path = sharetable.write_comparison(session, tmp_path / "c.xlsx")
    book = openpyxl.load_workbook(path)
    rows = list(book.worksheets[1].iter_rows(values_only=True))
    assert rows[1][1:] == ("Onset", "10:16:17.0", 34, "10:17:03.0", 80, 46)
