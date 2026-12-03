"""Electrode groups and the montage chosen when a file is opened.

A Nihon Kohden export names every input `A1 … A64`, so nothing in the names
says where one electrode ends and the next begins. The groups say it: typed as
ranges, kept beside the recording as a CSV, or given on the command line. With
them, a bipolar pair, an electrode average or a Laplacian never crosses from
one electrode to the next. The montage the clinic reads in (AV, SD) is chosen
in the import dialog, before anything is detected.
"""

from __future__ import annotations

import numpy as np
import pytest

from onset_hfo.groups import (
    find_groups_file,
    format_ranges,
    group_of,
    lead_of,
    parse_ranges,
    read_groups_file,
    write_groups_file,
)

CONTACTS = [f"A{i}" for i in range(1, 25)]
RANGES = "A3-A10 = Occipital; A11-A20 = Temporal"


def test_ranges_are_read_and_written_back():
    groups = parse_ranges(RANGES, CONTACTS)
    assert groups["A3"] == groups["A10"] == "Occipital"
    assert groups["A11"] == "Temporal" and "A1" not in groups and "A21" not in groups
    assert parse_ranges(format_ranges(groups), CONTACTS) == groups
    # Contacts the recording does not have are not invented.
    assert "A30" not in parse_ranges("A20-A30 = T", CONTACTS)
    assert parse_ranges("A5, A7..A8 = X")["A8"] == "X"
    with pytest.raises(ValueError):
        parse_ranges("A3-A10 Occipital")
    with pytest.raises(ValueError):
        parse_ranges("A3-B10 = X")


def test_a_given_group_overrides_the_names_letters():
    groups = parse_ranges(RANGES, CONTACTS)
    assert lead_of("A5", groups) == ("Occipital", 5)
    assert lead_of("A1", groups) == ("A", 1)
    assert group_of("A10-A11", groups) == "Occipital"
    assert group_of("LA1-LA2") == "LA"


def test_bipolar_pairs_and_averages_stay_inside_a_group():
    from onset_hfo.preprocess import _shaft_of, bipolar_plan, laplacian_neighbours

    groups = parse_ranges(RANGES, CONTACTS)
    pairs, _, _ = bipolar_plan(CONTACTS, groups=groups)
    assert ("A10", "A11") not in pairs and ("A2", "A3") not in pairs
    assert ("A3", "A4") in pairs and ("A19", "A20") in pairs
    # Without groups, 24 contacts named A are one electrode, and the warning says so.
    plain, _, warned = bipolar_plan(CONTACTS)
    assert ("A10", "A11") in plain and warned
    near, _ = laplacian_neighbours(CONTACTS, groups=groups)
    assert near["A10"] == ["A9"] and near["A11"] == ["A12"]
    assert _shaft_of("A5", groups) != _shaft_of("A15", groups)


def _recording(names, data):
    import mne

    from onset_hfo.datasets import Recording

    info = mne.create_info(names, 2000.0, ch_types="seeg")
    raw = mne.io.RawArray(data, info, verbose="ERROR")
    return Recording(raw=raw, source="test", subject="t", task="t", run="01",
                     line_freq=50.0)


def test_the_electrode_average_is_taken_per_group():
    pytest.importorskip("mne")
    from onset_hfo.config import PreprocessConfig
    from onset_hfo.preprocess import prepare

    rng = np.random.default_rng(0)
    names = CONTACTS[2:20]                       # A3..A20: two groups
    data = rng.normal(0, 5e-6, (len(names), 4000))
    data[:8] += 200e-6                           # a constant on the occipital group only
    rec = _recording(names, data)
    cfg = PreprocessConfig(reference="shaft", bipolar=False, highpass=0.0, notch=False,
                           groups=tuple(parse_ranges(RANGES, names).items()))
    prep = prepare(rec, cfg, verbose=False)
    assert prep.montage == "shaft" and prep.groups["A3"] == "Occipital"
    assert abs(prep.data[:8].mean()) < 1.0            # the offset removed within its group
    assert any("electrode groups given" in s for s in prep.steps)


def test_a_groups_table_is_found_beside_the_recording(tmp_path):
    seg = tmp_path / "patient1_segments"
    seg.mkdir()
    recording = seg / "patient1_seg2_from_2651.0s.edf"
    recording.write_bytes(b"")
    assert find_groups_file(recording) is None
    table = write_groups_file(tmp_path / "patient1_groups.csv", parse_ranges(RANGES, CONTACTS))
    assert find_groups_file(recording) == table
    assert read_groups_file(table, CONTACTS) == parse_ranges(RANGES, CONTACTS)
    ranged = tmp_path / "other.csv"
    ranged.write_text("channel,group\nA3-A5,Occ\n", encoding="utf-8")
    assert read_groups_file(ranged) == {"A3": "Occ", "A4": "Occ", "A5": "Occ"}


def test_service_inputs_are_recognised():
    from onset_hfo.io import service_channel

    for name in ("POL BP1", "POL DC03", "POL E", "ECG", "EKG2", "Photic"):
        assert service_channel(name), name
    for name in ("POL A3", "EEG A1-Ref", "E1", "LA1", "B'2"):
        assert not service_channel(name), name


# -- the import dialog ------------------------------------------------------------------------

@pytest.fixture(scope="module")
def nihon_edf(tmp_path_factory):
    pytest.importorskip("edfio")
    import mne

    names = [f"POL A{i}" for i in range(1, 21)] + ["POL BP1", "POL DC01", "POL E"]
    data = np.random.default_rng(1).normal(0, 5e-6, (len(names), 4000))
    raw = mne.io.RawArray(data, mne.create_info(names, 2000.0, ch_types="eeg"), verbose="ERROR")
    path = tmp_path_factory.mktemp("nk") / "nk-study.edf"
    mne.export.export_raw(path, raw, fmt="edf", overwrite=True, verbose="ERROR")
    return path


@pytest.fixture(scope="module")
def qapp():
    pytest.importorskip("qtpy.QtWidgets", reason="the review extra is not installed")
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qtpy.QtWidgets import QApplication

    yield QApplication.instance() or QApplication([])


def test_the_dialog_takes_a_montage_and_groups(qapp, nihon_edf):
    from onset_review.importer import ImportDialog

    dialog = ImportDialog(nihon_edf)
    types = dialog.channel_types()
    assert types["POL BP1"] == types["POL DC01"] == types["POL E"] == "misc"
    assert types["POL A3"] == "seeg"
    assert "named A" in dialog.groups_note.text()        # 20 contacts, one name
    assert dialog.request().preprocess is None            # the measured defaults
    dialog.set_group_ranges("A1-A10 = Occipital; A11-A20 = Other")
    assert dialog.set_montage("sd")
    request = dialog.request()
    assert request.preprocess.reference == "laplacian"
    assert dict(request.preprocess.groups)["A12"] == "Other"   # the analysed name, not POL A12
    assert "Occipital" in dialog.groups_note.text()
    dialog.set_montage("av")
    from onset_hfo.preprocess import effective_reference

    assert effective_reference(dialog.request().preprocess) == "average"
    assert "AV" in request.__class__(preprocess=dialog.request().preprocess).preprocess_label()


def test_a_table_beside_the_file_fills_the_dialog(qapp, nihon_edf):
    from onset_review.importer import ImportDialog

    table = nihon_edf.parent / "nk-study_groups.csv"
    write_groups_file(table, parse_ranges("A1-A20 = Occipital"))
    try:
        dialog = ImportDialog(nihon_edf)
        assert set(dialog.groups().values()) == {"Occipital"}
        assert table.name in dialog.groups_note.text()
    finally:
        table.unlink()


def test_a_session_shows_each_channel_s_group(qapp, nihon_edf):
    """Opened with groups and AV: the ranking and the event list carry the group."""
    from onset_review.importer import ImportDialog
    from onset_review.panels import FindingsPanel
    from onset_review.session import load_session
    from onset_review.trends import event_table

    dialog = ImportDialog(nihon_edf)
    dialog.set_group_ranges("A1-A10 = Occipital; A11-A20 = Other")
    request = dialog.request()
    session = load_session(request)
    assert session.group_of("A3-A4") == "Occipital"
    assert set(session.findings["channel"]).isdisjoint({"A10-A11", "BP1", "DC01"})
    panel = FindingsPanel(session)
    assert "group" in panel._columns()
    frame = panel._with_read()
    assert set(frame["group"]) <= {"Occipital", "Other"}
    assert "group" in event_table(session, include_rejected=True).columns
    assert "electrode group" in session.request.preprocess_label()
