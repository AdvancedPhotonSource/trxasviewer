# Copyright © UChicago Argonne LLC
# See LICENSE file for details
from types import SimpleNamespace
from unittest.mock import MagicMock

import trxasviewer.gui.view.viewer_view as viewer_view
import trxasviewer.modeling_gui.trxas_modeling as trxas_modeling


def test_model_button_without_kinetics_warns_instead_of_crashing(monkeypatch):
    """raw / normalized results carry kinetics=None, which TrXASResult can't load."""
    modeler = MagicMock()
    monkeypatch.setattr(trxas_modeling, "TrXASModeler", MagicMock(return_value=modeler))
    warn_spy = MagicMock()
    monkeypatch.setattr(viewer_view, "show_warning_dialog", warn_spy)
    view = SimpleNamespace(modeler=None, results={"kinetics": None, "target": "raw"},
                           _on_modeler_closed=lambda: None)

    viewer_view.ViewerView._on_model_button_clicked(view)

    warn_spy.assert_called_once()
    modeler.select_dataset.assert_not_called()


# ---------------------------------------------------------------------------
# Signal selector / multi-signal display (real ViewerView, offscreen)
# ---------------------------------------------------------------------------
import numpy as np
import pyqtgraph as pg
import pytest

from trxasviewer.gui.view.pg_plot import twin_axis
from trxasviewer.gui.view.viewer_view import ViewerView


def _results(signal_keys, target="normalized-GS", primary="avg"):
    n_e, n_t = 6, 5
    t = np.linspace(-1e-6, 4e-6, n_t)
    signals = {}
    for i, key in enumerate(signal_keys):
        profile = np.stack([t, (i + 1) * np.ones(n_t), np.zeros(n_t)])
        signals[key] = {
            "data": (i + 1) * np.ones((n_e, n_t)),
            "diff": (i + 1) * np.ones((n_e, n_t)),
            "kinetics": {"ROI1": {"profile": {"main": profile, "error": None}, "long_label": "ROI1"}},
            "long_label": f"label-{key}",
        }
    return {
        "target": target, "signals": signals, "primary_signal": primary,
        **{k: signals[primary][k] for k in ("data", "diff", "kinetics")},
        "t_axis": t,
        "x_axis": {"value": np.linspace(7.0, 7.1, n_e), "label": "Energy", "unit": "keV"},
        "bunch_mode": 24, "delta_t_s": 1e-9, "shape": np.array([3, 2, 24]),
        "dset_type": "EXAFS", "label": "result_x",
    }


def _selector_keys(view):
    combo = view.comboBox_channel_num
    return [combo.itemData(i) for i in range(combo.count())]


@pytest.fixture
def view(qtbot, monkeypatch):
    monkeypatch.setattr(ViewerView, "closeEvent", lambda self, event: event.accept())  # no quit dialog
    v = ViewerView(autoload=False)
    qtbot.addWidget(v)
    return v


def test_selector_previews_signals_of_target_and_method(view):
    view.comboBox_target.setCurrentText("raw")
    assert _selector_keys(view) == ["ch0", "ch1", "ch2"]
    assert view.get_channel() == 0

    view.comboBox_target.setCurrentText("normalized-GS")
    view.comboBox_channel2signal_method.setCurrentIndex(1)
    assert view.get_signal_method() == "separated"
    assert _selector_keys(view) == ["ch1", "ch2"]
    assert view.get_selected_signal() == "ch1"
    assert view.comboBox_channel_num.isEnabled()

    view.comboBox_channel2signal_method.setCurrentIndex(0)
    assert view.get_signal_method() == "averaged"
    assert _selector_keys(view) == ["avg"]
    assert not view.comboBox_channel_num.isEnabled()


def test_refresh_loads_the_folder_named_in_the_box(view, qtbot, tmp_path):
    """A folder restored from the saved settings is only shown at startup; the
    Refresh button loads it through the same path as the folder dialog."""
    view.lineEdit_rawfolder.setText(str(tmp_path))
    with qtbot.waitSignal(view.folder_selected, timeout=1000) as blocker:
        view.toolButton_refresh.click()
    assert blocker.args == [tmp_path]


def test_refresh_rejects_a_missing_folder(view, qtbot, tmp_path):
    view.lineEdit_rawfolder.setText(str(tmp_path / "nope"))
    with qtbot.assertNotEmitted(view.folder_selected):
        view.toolButton_refresh.click()
    assert "not an existing folder" in view.statusBar().currentMessage()

    view.lineEdit_rawfolder.setText("")
    with qtbot.assertNotEmitted(view.folder_selected):
        view.toolButton_refresh.click()


def test_update_folder_ui_keeps_the_prefix_choice_on_rescan(view, tmp_path):
    # combos are "<prefix>@<scan_type>"; changing the combo queries the folder index
    index = SimpleNamespace(type_db={}, get_index_range=lambda prefix, scan_type: (1, 9))
    combos = ["setup-full@exafs", "setup-half@laserd"]
    view.update_folder_ui(tmp_path, combos, index)
    assert view.comboBox_fileindex_prefix.currentText() == "setup-full@exafs"
    view.comboBox_fileindex_prefix.setCurrentIndex(1)
    view.update_folder_ui(tmp_path, combos, index)  # rescan of the same folder
    assert view.comboBox_fileindex_prefix.currentText() == "setup-half@laserd"
    # a prefix that no longer exists falls back to the first one
    view.update_folder_ui(tmp_path, ["other@exafs"], index)
    assert view.comboBox_fileindex_prefix.currentText() == "other@exafs"


def test_method_and_target_changes_request_reprocessing(view, qtbot):
    with qtbot.waitSignal(view.replot_requested, timeout=1000):
        view.comboBox_channel2signal_method.setCurrentIndex(1)
    with qtbot.waitSignal(view.replot_requested, timeout=1000):
        view.comboBox_target.setCurrentText("raw")


def test_outlier_threshold_starts_at_the_selected_methods_default(view):
    assert view.comboBox_outlier_method.currentText() == "StandardDeviation"
    assert view.doubleSpinBox_outlier_threshold.value() == pytest.approx(3.0)


def test_switching_outlier_method_resets_threshold_to_its_default(view):
    view.comboBox_outlier_method.setCurrentText("ScaledMedianAbsoluteDeviation")
    assert view.doubleSpinBox_outlier_threshold.value() == pytest.approx(3.5)

    view.doubleSpinBox_outlier_threshold.setValue(5.0)
    view.comboBox_outlier_method.setCurrentText("StandardDeviation")
    assert view.doubleSpinBox_outlier_threshold.value() == pytest.approx(3.0)
    assert view.get_preprocessing_kwargs()["outlier_threshold"] == pytest.approx(3.0)


def test_switching_signal_rerenders_without_reprocessing(view, qtbot):
    res = _results(("ch1", "ch2"), primary="ch1")
    view.update_image(res)
    view.update_kinetics(res)
    assert _selector_keys(view) == ["ch1", "ch2"]
    assert view.get_selected_signal() == "ch1"
    assert np.all(view.image == 1)

    with qtbot.assertNotEmitted(view.replot_requested):
        view.comboBox_channel_num.setCurrentIndex(1)
    assert view.get_selected_signal() == "ch2"
    assert np.all(view.image == 2)
    assert view.selected_results()["label"] == "result_x_ch2"
    assert view.selected_results()["diff"] is res["signals"]["ch2"]["diff"]

    # kinetics plot overlays one named curve per signal
    legend = view.pg_hdl_kinetics.plotItem.legend
    assert len(legend.items) == 2


def test_kinetics_overlay_puts_second_signal_on_right_axis(view):
    res = _results(("ch1", "ch2"), primary="ch1")
    view.update_kinetics(res)
    plot_item = view.pg_hdl_kinetics.plotItem
    twin = twin_axis(view.pg_hdl_kinetics, "right", create=False)
    assert twin is not None and twin.isVisible()
    assert plot_item.getAxis("right").isVisible()
    # ch2 (scatter + line) is drawn against the twin scale, ch1 on the main one
    assert twin.items and all(item.getViewBox() is twin.vb for item in twin.items)
    assert any(item.getViewBox() is plot_item.vb for item in plot_item.items)
    # concise axis labels: the channel only, the target combo says how it was processed
    assert plot_item.getAxis("left").labelText == "ch1 (a.u.)"
    assert plot_item.getAxis("right").labelText == "ch2 (a.u.)"
    assert [label.text for _, label in plot_item.legend.items] == ["ROI1 [ch1]", "ROI1 [ch2]"]
    # each ViewBox auto-ranges on its own data (ch2 == 2 on the twin, ch1 == 1 on
    # the main axis); hidden widgets only auto-range on paint, so force it here
    twin.vb.updateAutoRange()
    plot_item.vb.updateAutoRange()
    lo, hi = twin.vb.viewRange()[1]
    assert lo < 2 < hi
    lo, hi = plot_item.vb.viewRange()[1]
    assert lo < 1 < hi

    # back to a single signal: twin cleared and hidden, plain label restored
    view.update_kinetics(_results(("avg",)))
    assert twin.items == [] and not twin.isVisible()
    assert not plot_item.getAxis("right").isVisible()
    assert plot_item.getAxis("left").labelText == "Intensity (a.u.)"
    assert len(plot_item.legend.items) == 1


def test_line_cuts_overlay_all_normalized_signals(view):
    view.update_image(_results(("ch1", "ch2"), primary="ch1"))
    sources = view._line_cut_sources()
    assert list(sources) == ["ch1", "ch2"]
    view._ensure_line_cut_curves(sources)
    assert set(view.h_curves) == set(view.v_curves) == {"ch1", "ch2"}
    assert view.pg_hdl_hline.plotItem.legend.isVisible()
    assert view.h_curves["ch1"].opts["pen"].width() == 2  # displayed signal is emphasised

    # ch2 is drawn against its own scale: right axis of the horizontal cut
    # (intensity is y there) and top axis of the vertical cut (intensity is x)
    h_item, v_item = view.pg_hdl_hline.plotItem, view.pg_hdl_vline.plotItem
    h_twin = twin_axis(view.pg_hdl_hline, "right", create=False)
    v_twin = twin_axis(view.pg_hdl_vline, "top", create=False)
    assert view.h_curves["ch1"].getViewBox() is h_item.vb
    assert view.h_curves["ch2"].getViewBox() is h_twin.vb
    assert view.v_curves["ch1"].getViewBox() is v_item.vb
    assert view.v_curves["ch2"].getViewBox() is v_twin.vb
    assert h_item.getAxis("right").isVisible() and v_item.getAxis("top").isVisible()
    assert h_item.getAxis("left").labelText == "ch1 (a.u.)"
    assert h_item.getAxis("right").labelText == "ch2 (a.u.)"
    assert v_item.getAxis("bottom").labelText == "ch1 (a.u.)"
    assert v_item.getAxis("top").labelText == "ch2 (a.u.)"
    assert [label.text for _, label in h_item.legend.items] == ["ch1", "ch2"]
    # axes are coloured like the curves they belong to
    assert h_item.getAxis("left").pen().color().name() == pg.mkColor("r").name()
    assert h_item.getAxis("right").pen().color().name() == pg.mkColor("b").name()
    assert len(h_item.legend.items) == 2

    # back to a single signal: classic single curve, legend hidden, twins off
    view.update_image(_results(("avg",)))
    sources = view._line_cut_sources()
    assert list(sources) == ["avg"]
    view._ensure_line_cut_curves(sources)
    assert list(view.h_curves) == ["avg"]
    assert not view.pg_hdl_hline.plotItem.legend.isVisible()
    assert not h_item.getAxis("right").isVisible() and not v_item.getAxis("top").isVisible()
    assert h_twin.items == [] and v_twin.items == []
    assert h_item.getAxis("left").labelText == "Intensity (a.u.)"
    assert h_item.getAxis("left").pen().color().name() == pg.mkColor(pg.getConfigOption("foreground")).name()


def test_raw_target_cuts_only_the_displayed_channel(view):
    view.update_image(_results(("ch0", "ch1", "ch2"), target="raw", primary="ch0"))
    assert view.get_selected_signal() == "ch0"
    assert list(view._line_cut_sources()) == ["ch0"]
    assert view.get_channel() == 0
    view.comboBox_channel_num.setCurrentIndex(2)
    assert view.get_channel() == 2
    assert list(view._line_cut_sources()) == ["ch2"]


def test_selection_survives_switching_between_targets(view):
    view.update_image(_results(("ch1", "ch2"), primary="ch1"))
    view.comboBox_channel_num.setCurrentIndex(1)  # ch2
    view.update_image(_results(("ch0", "ch1", "ch2"), target="raw", primary="ch0"))
    assert view.get_selected_signal() == "ch2"  # still available -> kept
    view.update_image(_results(("avg",)))
    assert view.get_selected_signal() == "avg"  # gone -> primary


# ---------------------------------------------------------------------------
# Dataset list behind the file tree (mouse selection)
# ---------------------------------------------------------------------------
import os
from pathlib import Path

from PySide6.QtCore import QItemSelectionModel, QPersistentModelIndex, Qt

from trxasviewer.gui.view.widgets import DatasetListModel


def _names(model):
    return [model.index(r, 0).data() for r in range(model.rowCount())]


def _tree_names(view):
    proxy, root = view.proxy_model, view.treeView_fs.rootIndex()
    return [proxy.index(r, 0, root).data() for r in range(proxy.rowCount(root))]


def _select_tree_rows(view, rows):
    proxy, root = view.proxy_model, view.treeView_fs.rootIndex()
    selection = view.treeView_fs.selectionModel()
    for r in rows:
        selection.select(proxy.index(r, 0, root),
                         QItemSelectionModel.Select | QItemSelectionModel.Rows)


def _selected_tree_names(view):
    return sorted(i.data() for i in view.treeView_fs.selectionModel().selectedRows(0))


def _folder_index(type_db):
    return SimpleNamespace(type_db=type_db, get_index_range=lambda prefix, scan_type: (0, 1))


def test_dataset_list_shows_only_exafs_and_laserd_files(qtbot):
    model = DatasetListModel()
    model.set_files({"/d/scan-00001": "exafs", "/d/notes-00001": "invalid", "/d/scan-00002": "laserd"})
    assert _names(model) == ["scan-00001", "scan-00002"]
    assert [model.index(r, 2).data() for r in range(2)] == ["exafs", "laserd"]
    assert model.file_path(1) == "/d/scan-00002"


def test_dataset_list_inserts_new_files_without_disturbing_existing_rows(qtbot):
    """A model reset would invalidate existing rows and drop the user's selection."""
    model = DatasetListModel()
    model.set_files({"/d/scan-00001": "exafs"})
    first = QPersistentModelIndex(model.index(0, 0))
    model.set_files({"/d/scan-00001": "exafs", "/d/scan-00002": "exafs"})
    assert _names(model) == ["scan-00001", "scan-00002"]
    assert first.isValid() and first.data() == "scan-00001"


def test_dataset_list_rescan_drops_deleted_files_and_keeps_the_rest(qtbot):
    model = DatasetListModel()
    model.set_files({"/d/scan-00001": "exafs", "/d/scan-00002": "exafs"})
    second = QPersistentModelIndex(model.index(1, 0))
    model.set_files({"/d/scan-00002": "exafs"})
    assert _names(model) == ["scan-00002"]
    assert second.isValid() and second.data() == "scan-00002"


def test_dataset_list_refresh_signals_only_the_files_that_changed(qtbot, tmp_path):
    """Signalling every row makes the tree re-measure and the proxy re-sort them all each tick."""
    paths = [tmp_path / f"scan-{i:05d}" for i in (1, 2, 3)]
    for p in paths:
        p.write_text("x")
    model = DatasetListModel()
    model.set_files({str(p): "exafs" for p in paths})
    changed = []
    model.dataChanged.connect(lambda tl, br, roles=(): changed.append((tl.row(), br.row())))
    model.refresh_stats()
    assert changed == []
    paths[1].write_text("still being written")
    model.refresh_stats()
    assert changed == [(1, 1)]


@pytest.mark.parametrize("column, expected", [
    # 10 B < 300 B < 2000 B, although as text "1.95 KB" < "10.00 B" < "300.00 B"
    (1, ["scan-00001", "scan-00002", "scan-00003"]),
    # mtimes run opposite to the names
    (3, ["scan-00003", "scan-00002", "scan-00001"]),
])
def test_tree_sorts_size_and_date_columns_by_value(view, tmp_path, column, expected):
    sizes_mtimes = {"scan-00002": (300, 2000), "scan-00003": (2000, 1000), "scan-00001": (10, 3000)}
    type_db = {}
    for name, (size, mtime) in sizes_mtimes.items():  # inserted out of order on purpose
        path = tmp_path / name
        path.write_bytes(b"x" * size)
        os.utime(path, (mtime, mtime))
        type_db[str(path)] = "exafs"
    view.update_folder_ui(tmp_path, [], _folder_index(type_db))
    view.treeView_fs.sortByColumn(column, Qt.AscendingOrder)
    assert _tree_names(view) == expected


def test_selecting_tree_rows_emits_their_file_paths(view, qtbot, tmp_path):
    paths = [str(tmp_path / f"setup-full-{i:05d}") for i in (1, 2, 3)]
    for p in paths:
        Path(p).write_text("x")
    view.update_folder_ui(tmp_path, [], _folder_index({p: "exafs" for p in paths}))
    qtbot.waitUntil(lambda: len(_tree_names(view)) == 3, timeout=2000)
    view.radioButton_selection_by_mouse.setChecked(True)
    emitted = []
    view.files_selected.connect(emitted.append)
    _select_tree_rows(view, [0, 2])
    assert sorted(emitted[-1]) == [paths[0], paths[2]]


def test_rescan_adds_new_scans_and_keeps_the_tree_selection(view, qtbot, tmp_path):
    paths = [str(tmp_path / f"setup-full-{i:05d}") for i in (1, 2)]
    for p in paths:
        Path(p).write_text("x")
    view.update_folder_ui(tmp_path, [], _folder_index({paths[0]: "exafs"}))
    qtbot.waitUntil(lambda: len(_tree_names(view)) == 1, timeout=2000)
    view.radioButton_selection_by_mouse.setChecked(True)
    _select_tree_rows(view, [0])

    with qtbot.assertNotEmitted(view.files_selected):
        view.update_folder_ui(tmp_path, [], _folder_index({p: "exafs" for p in paths}))
        qtbot.waitUntil(lambda: len(_tree_names(view)) == 2, timeout=2000)
    assert _tree_names(view) == ["setup-full-00001", "setup-full-00002"]
    assert _selected_tree_names(view) == ["setup-full-00001"]
