# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import numpy as np
import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")

from trxasviewer.core import plot as plot_mod


def _entry(scale, t, label, axis=None):
    entry = {"profile": {"main": np.stack([t, scale * np.ones_like(t)])}, "long_label": label}
    if axis is not None:
        entry["axis"] = axis
    return entry


def test_plot_kinetics_single_axis_by_default(tmp_path):
    t = np.linspace(0.0, 1e-6, 5)
    fig = plot_mod.plot_kinetics(tmp_path / "k", {"ROI1": _entry(1.0, t, "ROI1")})
    assert len(fig.axes) == 1
    assert fig.axes[0].get_ylabel() == "Intensity (a.u.)"
    assert {p.suffix for p in tmp_path.iterdir()} == set(plot_mod.FIG_TYPES)


def test_plot_kinetics_draws_axis_1_entries_on_a_twin_y_axis(tmp_path):
    t = np.linspace(0.0, 1e-6, 5)
    entries = {
        "ROI1_ch1": _entry(1.0, t, "ROI1 [ch1]", axis=0),
        "ROI1_ch2": _entry(1e3, t, "ROI1 [ch2]", axis=1),
    }
    fig = plot_mod.plot_kinetics(tmp_path / "k", entries, y_labels={0: "left", 1: "right"})
    assert len(fig.axes) == 2
    left, right = fig.axes
    assert left.get_ylabel() == "left" and right.get_ylabel() == "right"
    # each axis is scaled to its own signal, so ch2 does not flatten ch1
    assert left.get_ylim()[1] < 10 and right.get_ylim()[1] > 100
    # one legend lists the curves of both axes
    legend = left.get_legend()
    assert [text.get_text() for text in legend.get_texts()] == ["ROI1 [ch1]", "ROI1 [ch2]"]


def test_plot_results_combined_kinetics_figure_uses_twin_axis(tmp_path, monkeypatch):
    t = np.linspace(0.0, 1e-6, 5)
    calls = {}

    def fake_plot_kinetics(save_name, data_list, y_labels=None):
        calls[save_name.name] = (data_list, y_labels)

    monkeypatch.setattr(plot_mod, "plot_kinetics", fake_plot_kinetics)
    monkeypatch.setattr(plot_mod, "plot_2d_scan", lambda *a, **k: None)
    signals = {
        "ch1": {"data": np.ones((3, 5)), "diff": np.ones((3, 5)), "long_label": "ch1(ES-GS)/ch0",
                "kinetics": {"ROI1": {"profile": {"main": np.stack([t, np.ones(5)])}, "long_label": "ROI1"}}},
        "ch2": {"data": np.ones((3, 5)), "diff": np.ones((3, 5)), "long_label": "ch2(ES-GS)/ch0",
                "kinetics": {"ROI1": {"profile": {"main": np.stack([t, 1e3 * np.ones(5)])}, "long_label": "ROI1"}}},
    }
    results = {
        "x_axis": {"value": np.linspace(7.0, 7.1, 3), "label": "Energy", "unit": "keV"}, "t_axis": t,
        "signals": signals, "primary_signal": "ch1",
        **{k: signals["ch1"][k] for k in ("data", "diff", "kinetics")},
    }
    plot_mod.plot_results(results, tmp_path)

    combined, y_labels = calls["kinetics_all_signals"]
    assert combined["ROI1_ch1"]["axis"] == 0 and combined["ROI1_ch2"]["axis"] == 1
    assert combined["ROI1_ch1"]["long_label"] == "ROI1 [ch1]"
    assert y_labels == {0: "ch1 (a.u.)", 1: "ch2 (a.u.)"}
    assert set(calls) == {"kinetics", "kinetics_ch1", "kinetics_ch2", "kinetics_all_signals"}


def test_plot_results_without_presubtraction_map_or_kinetics(tmp_path, monkeypatch):
    # "raw" and "normalized" results carry one map (diff) and neither data nor kinetics
    monkeypatch.setattr(plot_mod, "FIG_TYPES", [".png"])
    t = np.linspace(0.0, 1e-6, 5)
    results = {
        "target": "normalized",
        "x_axis": {"value": np.linspace(7.0, 7.1, 3), "label": "Energy"},
        "t_axis": t,
        "data": None,
        "diff": 1.0 + np.random.default_rng(0).random((3, t.size)),
        "kinetics": None,
    }
    plot_mod.plot_results(results, folder=tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {"data_diff.png"}

    # ground-state-subtracted, but no ROI enabled: both maps, still no kinetics figure
    plot_mod.plot_results({**results, "target": "normalized-GS", "data": results["diff"], "kinetics": {}},
                          folder=tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {"data_diff.png", "data_full.png"}
