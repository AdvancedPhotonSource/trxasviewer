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
