# Copyright © UChicago Argonne LLC
# See LICENSE file for details
from pathlib import Path

import numpy as np

import trxasviewer.core.io as io_mod


def test_save_numpy_survives_missing_plot_script(tmp_path, monkeypatch):
    """Frozen builds may lack plot.py on disk; saving must still complete."""
    monkeypatch.setattr(io_mod, "_PLOT_SCRIPT", Path(tmp_path / "missing" / "plot.py"))
    results = {"diff": np.zeros((2, 2)), "analysis_kwargs": {}}
    io_mod.save_results(
        results, tmp_path, "out",
        save_image=False, save_numpy=True, save_hdf=False, save_origin=False,
    )
    assert (tmp_path / "out" / "results.npz").exists()
    assert (tmp_path / "out" / "settings.json").exists()  # later steps still ran


def _signal(scale, t):
    profile = np.stack([t, scale * t, np.zeros_like(t)])
    return {
        "data": scale * np.ones((3, t.size)),
        "diff": scale * np.ones((3, t.size)),
        "kinetics": {"ROI1": {"profile": {"main": profile, "error": None}, "long_label": "ROI1"}},
        "long_label": f"signal x{scale}",
    }


def test_origin_export_writes_one_file_set_per_signal(tmp_path):
    t = np.linspace(0.0, 1.0, 4)
    signals = {"ch1": _signal(1, t), "ch2": _signal(2, t)}
    results = {
        "dset_type": "EXAFS",
        "x_axis": {"value": np.linspace(7.0, 8.0, 3)},
        "t_axis": t,
        "signals": signals,
        "primary_signal": "ch1",
        **{key: signals["ch1"][key] for key in ("data", "diff", "kinetics")},
    }
    io_mod.save_as_origin_format(tmp_path, results)

    names = {p.name for p in tmp_path.iterdir()}
    for key in ("ch1", "ch2"):
        assert {f"data_full_{key}.txt", f"data_diff_{key}.txt", f"kinetics_ROI1_{key}.txt"} <= names
    # unsuffixed files still hold the primary signal
    assert (tmp_path / "data_diff.txt").read_text() == (tmp_path / "data_diff_ch1.txt").read_text()
    assert (tmp_path / "kinetics_ROI1.txt").read_text() == (tmp_path / "kinetics_ROI1_ch1.txt").read_text()
    assert (tmp_path / "kinetics_ROI1_ch2.txt").read_text() != (tmp_path / "kinetics_ROI1_ch1.txt").read_text()


def test_origin_export_single_signal_writes_no_suffixed_files(tmp_path):
    t = np.linspace(0.0, 1.0, 4)
    sig = _signal(1, t)
    results = {
        "dset_type": "EXAFS", "x_axis": {"value": np.linspace(7.0, 8.0, 3)}, "t_axis": t,
        "signals": {"avg": sig}, "primary_signal": "avg",
        **{key: sig[key] for key in ("data", "diff", "kinetics")},
    }
    io_mod.save_as_origin_format(tmp_path, results)
    assert {p.name for p in tmp_path.iterdir()} == {"data_full.txt", "data_diff.txt", "kinetics_ROI1.txt"}


def test_hdf5_keeps_file_lists_and_numeric_tuples(tmp_path):
    import h5py

    results = {
        "flist": [Path("/data/setup-full-00001"), Path("/data/setup-full-00002")],
        "analysis_kwargs": {"binning_kwargs": {"anchors": (0, 10, 100), "lengths": (0, 2, -1)}},
        "provenance": {"files_skipped": [], "labels": np.array(["a", "b"], dtype=object)},
    }
    io_mod.save_as_hdf5(tmp_path / "results.hdf", results)

    with h5py.File(tmp_path / "results.hdf") as f:
        assert list(f["flist"].asstr()[()]) == ["/data/setup-full-00001", "/data/setup-full-00002"]
        np.testing.assert_array_equal(f["analysis_kwargs/binning_kwargs/anchors"][()], [0, 10, 100])
        np.testing.assert_array_equal(f["analysis_kwargs/binning_kwargs/lengths"][()], [0, 2, -1])
        assert f["provenance/files_skipped"].shape == (0,)
        assert list(f["provenance/labels"].asstr()[()]) == ["a", "b"]


def test_save_writes_the_processing_record(tmp_path):
    import json

    results = {
        "diff": np.zeros((2, 2)),
        "analysis_kwargs": {},
        "label": "result_x",
        "created": "2026-11-10 12:00:00",
        "flist": [Path("/data/a"), Path("/data/b")],
        "provenance": {"version": "1.2.3", "files_used": ["/data/a"], "files_skipped": ["/data/b"],
                       "skip_reasons": ["failed to load"], "num_outliers": np.array([4])},
    }
    io_mod.save_results(
        results, tmp_path, "out",
        save_image=False, save_numpy=False, save_hdf=False, save_origin=False,
    )
    record = json.loads((tmp_path / "out" / "provenance.json").read_text())
    assert record["files_requested"] == ["/data/a", "/data/b"]
    assert record["files_used"] == ["/data/a"] and record["num_outliers"] == [4]
    assert record["label"] == "result_x" and record["version"] == "1.2.3"


def test_origin_export_skips_the_missing_presubtraction_map(tmp_path):
    # "raw" and "normalized" results carry one map (diff) and neither data nor kinetics
    t = np.linspace(0.0, 1.0, 4)
    results = {
        "dset_type": "EXAFS", "x_axis": {"value": np.linspace(7.0, 8.0, 3)}, "t_axis": t,
        "data": None, "diff": np.ones((3, t.size)), "kinetics": None,
    }
    io_mod.save_as_origin_format(tmp_path, results)
    assert {p.name for p in tmp_path.iterdir()} == {"data_diff.txt"}
