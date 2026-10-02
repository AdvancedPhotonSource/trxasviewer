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
