# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import os
import platform
import sys
import json
import logging
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QByteArray, QSortFilterProxyModel, Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QRadioButton,
    QSpinBox,
    QTabWidget,
)

from trxasviewer import __version__
from trxasviewer.core.constants import (
    OUTLIER_THRESHOLD_DEFAULTS,
    RAW_SIGNAL_KEYS,
    SIGNAL_METHODS,
    signal_long_label,
)
from trxasviewer.core.dataset import select_signal
from trxasviewer.core.utilities import (
    format_time,
    compute_sync_max_bounds,
    bunch_index_to_sync_time_us,
    sync_time_us_to_bunch_index,
)
from trxasviewer.gui.view.generated_ui import Ui_MainWindow
from trxasviewer.gui.view.widgets import (
    VlockedRectROI,
    SaveOptionsDialog,
    DatasetListModel,
    show_error_dialog,
    show_warning_dialog,
)
from trxasviewer.gui.view.pg_plot import plot_kinetics_profile, plot_kinetics_error, twin_axis

logger = logging.getLogger(__name__)

CONFIG_FILE = Path.home() / ".trxasviewer" / "config.json"
CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)

PGCOLORS = ("r", "b", "k", "m", "g", "m", "y")
PGSYMBOLS = ("o", "s", "t", "d", "+", "*", "x", "p", "h")

# Index of comboBox_channel2signal_method -> signal_method kwarg of the core.
SIGNAL_METHOD_BY_INDEX = ("averaged", "separated")
# Line-cut colours when several signals are overlaid (one per signal, in order).
SIGNAL_CUT_COLORS = ("r", "b", "k")

pg.setConfigOption("background", "w")
pg.setConfigOption("foreground", "k")
pg.setConfigOptions(antialias=True)
pg.setConfigOptions(imageAxisOrder="row-major")


class ViewerView(QMainWindow, Ui_MainWindow):
    # Signals emitted by the view for controller to handle
    folder_selected = Signal(Path)
    files_selected = Signal(list)
    replot_requested = Signal()
    save_requested = Signal(dict)

    def __init__(self, syncbunch=None, autoload=False, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.image = None
        self.results = None
        self.last_position = None
        self.roi = None
        self.folder_index = None
        self.kinetics_roi = {}
        self.is_processing = False
        self.modeler = None
        self.auto_save_load = autoload
        self.setWindowTitle(f"TrXASViewer v{__version__}")

        self.setup_imageview()
        self.update_colormap()
        self.dataset_model = DatasetListModel(self)
        self.proxy_model = QSortFilterProxyModel(self)  # click-to-sort on the column headers
        self.proxy_model.setSourceModel(self.dataset_model)
        self.proxy_model.setSortRole(DatasetListModel.SORT_ROLE)
        self.treeView_fs.setModel(self.proxy_model)
        self.treeView_fs.setRootIsDecorated(False)  # a flat list of files
        self.treeView_fs.setUniformRowHeights(True)  # skips re-measuring every row on updates
        self.treeView_fs.setColumnWidth(0, 200)
        self.treeView_fs.setSortingEnabled(True)

        # Widget → Signal connections
        self.pushButton_select_rawfolder.clicked.connect(self._on_folder_button_clicked)
        self.treeView_fs.selectionModel().selectionChanged.connect(self._on_selection_changed)
        self.comboBox_cmap.currentIndexChanged.connect(self.update_colormap)
        self.spinBox_roix.valueChanged.connect(self.update_roi)
        self.spinBox_roiy.valueChanged.connect(self.update_roi)
        self.comboBox_channel_num.currentIndexChanged.connect(self._on_signal_selected)
        self.comboBox_channel2signal_method.currentIndexChanged.connect(self._on_signal_method_changed)
        self.comboBox_target.currentIndexChanged.connect(self._on_target_changed)
        self.comboBox_outlier_method.currentTextChanged.connect(self._on_outlier_method_changed)
        self.pushButton_replot.clicked.connect(self._on_replot_clicked)
        self.pushButton_select_savefname.clicked.connect(self._on_save_clicked)
        self.comboBox_fileindex_prefix.currentIndexChanged.connect(self.update_fileindex)
        self.toolButton_refresh.clicked.connect(self.reload_rawfolder)
        self.spinBox_syncbunch_number.editingFinished.connect(self._on_sync_param_changed)
        self.spinBox_syncbunch_number.editingFinished.connect(self.update_groundstate_label)
        self.spinBox_syncbunch_number.valueChanged.connect(self._sync_time_from_bunch)
        self.doubleSpinBox_sync_time_us.valueChanged.connect(self._on_sync_param_changed)
        self.doubleSpinBox_sync_time_us.valueChanged.connect(self._sync_bunch_from_time)
        self.doubleSpinBox_sync_time_us.valueChanged.connect(self.update_groundstate_label)
        self.radioButton_sync_time.toggled.connect(self._on_sync_param_changed)
        self.radioButton_sync_time.toggled.connect(self.doubleSpinBox_sync_time_us.setEnabled)
        self.radioButton_sync_time.toggled.connect(self.update_groundstate_label)
        self.radioButton_sync_bunch.toggled.connect(self.spinBox_syncbunch_number.setEnabled)
        self.radioButton_sync_bunch.toggled.connect(self.update_groundstate_label)
        self.pushButton_select_savefname.setDisabled(True)
        self.comboBox_groundstate_method.currentIndexChanged.connect(
            self.update_groundstate_label
        )
        self.pushButton_model.clicked.connect(self._on_model_button_clicked)

        for n in range(5):
            def callback(index=n):
                self.update_binning_params(index=index)
            self.__dict__[f"spinBox_anchor{n}"].editingFinished.connect(callback)
            self.__dict__[f"spinBox_numb{n}"].editingFinished.connect(callback)

        self.setup_tooltips()

        if autoload:
            self.save_load_settings(mode="load")
        if syncbunch:
            self.spinBox_syncbunch_number.setValue(syncbunch)
        self.update_kinetics_signal()
        self._refresh_signal_selector_preview()
        self._on_outlier_method_changed(self.comboBox_outlier_method.currentText())

    # -------------------------------------------------------------------------
    # Display methods — called by controller via model signals
    # -------------------------------------------------------------------------

    def update_image(self, results: dict):
        if not isinstance(results, dict):
            return
        if results.get("target") == "normalized-GS":
            self.pushButton_select_savefname.setEnabled(True)
        else:
            self.pushButton_select_savefname.setEnabled(False)
        self.results = results
        self._update_sync_timing_display(results)
        signals = results.get("signals") or {}
        if signals:
            labels = {key: sig.get("long_label", key) for key, sig in signals.items()}
            self._populate_signal_selector(tuple(signals), labels, results.get("primary_signal"))
        self._render_selected_signal()

    def selected_results(self) -> dict:
        """Current results with the top-level arrays re-pointed at the signal
        chosen in the signal selector (see :func:`select_signal`)."""
        return select_signal(self.results, self.get_selected_signal())

    def _render_selected_signal(self):
        """Draw the 2D map (and dependent cuts/ROIs) of the selected signal."""
        results = self.selected_results()
        data = results["diff"].T
        if self.image is None or data.shape != self.image.shape:
            if self.roi is not None:
                self.pg_hdl_img2d.removeItem(self.roi)
                self.roi = None
            self.spinBox_roix.setValue(data.shape[1] // 10)
            self.spinBox_roiy.setValue(data.shape[0] // 10)
        if results.get("target") == "normalized-GS":
            vmin, vmax = np.nanpercentile(data.ravel(), [0.2, 99.8])
            vmax = max(abs(vmax), abs(vmin))
            vmin = -vmax
        else:
            vmin, vmax = np.nanpercentile(data.ravel(), [0, 100])
        self.image, prev_image = np.flipud(data), self.image
        self.pg_hdl_img2d.setImage(self.image, levels=(vmin, vmax))
        if (
            prev_image is None
            or prev_image.shape[0] != self.image.shape[0]
            or self.results["dset_type"] != "EXAFS"
        ):
            self.remove_kinetics_ROIs()
        is_exafs = self.results["dset_type"] == "EXAFS"
        self.groupBox_6.setEnabled(is_exafs)
        if not self.kinetics_roi:
            self.create_kinetics_ROIs()
        self.mouse_clicked()
        self.update_groundstate_label()

    def update_kinetics(self, results: dict):
        if not results or not results.get("kinetics"):
            return
        use_errorbar = self.checkBox_kinetics_errorbar.isChecked()
        plot_kinetics_profile(results, self.pg_hdl_kinetics, use_errorbar=use_errorbar,
                              overlay_signals=True)
        plot_kinetics_error(results, self.pg_hdl_kinetics_err, overlay_signals=True)

    def update_sync_timing(self, results: dict):
        """Public display method called by controller after new results arrive."""
        if results is None:
            return
        self._update_sync_timing_display(results)

    def _update_sync_timing_display(self, results: dict):
        """Internal helper: updates the timing group-box title and clamps the
        sync bunch/time widgets to the loaded dataset's size, so a sync value
        can't be entered that indexes past the end of the dataset's per-bunch
        arrays (see compute_sync_max_bounds)."""
        bunch_mode = results["bunch_mode"]
        dt_ns = results["delta_t_s"] * 1e9
        self.groupBox_timing.setTitle(
            f"Sync Timing: [{bunch_mode}-bunch]:[{dt_ns:.3f} ns]"
        )
        max_bunch_index, max_time_us = compute_sync_max_bounds(
            results["shape"], results["delta_t_s"]
        )
        # Signals are blocked while adjusting bounds: otherwise Qt's own
        # clamp-on-setMaximum for the *passive* (disabled) widget fires its
        # valueChanged, which would run through _sync_time_from_bunch /
        # _sync_bunch_from_time and overwrite the active widget's still-valid
        # value before the authoritative resync below runs.
        self._clamp_to_maximum(self.spinBox_syncbunch_number, max_bunch_index)
        self._clamp_to_maximum(self.doubleSpinBox_sync_time_us, max_time_us)
        # delta_t_s can change between datasets (different bunch modes), so
        # re-derive the passive widget's value from whichever one is active.
        if self.radioButton_sync_bunch.isChecked():
            self._sync_time_from_bunch(self.spinBox_syncbunch_number.value())
        else:
            self._sync_bunch_from_time(self.doubleSpinBox_sync_time_us.value())

    @staticmethod
    def _clamp_to_maximum(widget, maximum):
        """Set a spinbox's maximum and ensure its current value is <= it."""
        widget.blockSignals(True)
        widget.setMaximum(maximum)
        if widget.value() > maximum:
            widget.setValue(maximum)
        widget.blockSignals(False)

    def _sync_time_from_bunch(self, bunch_value: int):
        """Mirror the bunch spinbox's value into the time spinbox (µs)."""
        if self.results is None:
            return
        time_us = bunch_index_to_sync_time_us(bunch_value, self.results["delta_t_s"])
        self.doubleSpinBox_sync_time_us.blockSignals(True)
        self.doubleSpinBox_sync_time_us.setValue(time_us)
        self.doubleSpinBox_sync_time_us.blockSignals(False)

    def _sync_bunch_from_time(self, time_us: float):
        """Mirror the time spinbox's value (µs) into the bunch spinbox."""
        if self.results is None:
            return
        bunch_value = sync_time_us_to_bunch_index(time_us, self.results["delta_t_s"])
        self.spinBox_syncbunch_number.blockSignals(True)
        self.spinBox_syncbunch_number.setValue(bunch_value)
        self.spinBox_syncbunch_number.blockSignals(False)

    def clear_display(self):
        self.image = None
        self.results = None
        self.groupBox_6.setEnabled(True)  # re-enable until scan type is known

    def set_loading(self, loading: bool):
        self.is_processing = loading
        self.pushButton_replot.setText("Processing..." if loading else "Process")
        self.pushButton_replot.setDisabled(loading)

    def update_progress_bar(self, value: int):
        self.progressBar.setValue(value)

    def update_status(self, msg: str, timeout: int = 5000):
        self.statusBar().showMessage(msg, timeout)

    def set_save_in_progress(self, saving: bool):
        self.pushButton_select_savefname.setEnabled(not saving)
        if saving:
            self.update_status("Saving…")

    def show_save_confirmation(self, dest: str):
        QMessageBox.information(self, "Saved", f"Results saved to:\n{dest}")

    def show_error(self, title: str, message: str):
        show_error_dialog(self, title, message)

    def show_warning(self, title: str, message: str):
        show_warning_dialog(self, title, message)
        self.update_status(message, timeout=8000)

    def update_folder_ui(self, path: Path, combos: list, folder_index):
        self.lineEdit_rawfolder.setText(str(path))
        self.folder_index = folder_index
        self.update_dataset_list(folder_index.type_db)
        self.refresh_prefix_combos(combos)  # keeps the current prefix on a rescan
        self.treeView_fs.sortByColumn(0, Qt.AscendingOrder)

    def update_dataset_list(self, type_db: dict):
        """List the folder's dataset files in the tree; rows already listed keep their selection."""
        self.dataset_model.set_files(type_db)

    def refresh_dataset_stats(self):
        """Re-read the sizes and dates shown in the tree (and re-sort if sorted by them)."""
        self.dataset_model.refresh_stats()

    def refresh_prefix_combos(self, combos: list):
        """Update prefix combobox when new scan prefixes are discovered."""
        current = self.comboBox_fileindex_prefix.currentText()
        self.comboBox_fileindex_prefix.clear()
        self.comboBox_fileindex_prefix.addItems(combos)
        idx = self.comboBox_fileindex_prefix.findText(current)
        self.comboBox_fileindex_prefix.setCurrentIndex(max(0, idx))

    # -------------------------------------------------------------------------
    # Widget-state reader methods — called by controller to build kwargs
    # -------------------------------------------------------------------------

    def get_channel(self) -> int:
        """Raw channel index matching the selected signal (0 when a normalized signal is selected)."""
        key = self.get_selected_signal()
        return RAW_SIGNAL_KEYS.index(key) if key in RAW_SIGNAL_KEYS else 0

    def get_selected_signal(self):
        """Signal key chosen in the signal selector (``"ch0"``, ``"ch1"``, ``"ch2"`` or ``"avg"``)."""
        key = self.comboBox_channel_num.currentData()
        if key is None:  # items straight from the .ui file carry no data
            key = f"ch{max(0, self.comboBox_channel_num.currentIndex())}"
        return key

    def get_signal_method(self) -> str:
        index = max(0, self.comboBox_channel2signal_method.currentIndex())
        return SIGNAL_METHOD_BY_INDEX[min(index, len(SIGNAL_METHOD_BY_INDEX) - 1)]

    def get_target(self) -> str:
        return self.comboBox_target.currentText()

    # -------------------------------------------------------------------------
    # Signal selector (comboBox_channel_num) — which signal the 2D map shows
    # -------------------------------------------------------------------------

    def _populate_signal_selector(self, keys, labels, primary=None):
        """Fill the signal selector with ``keys`` (display text from ``labels``).

        The current choice is kept when it is still available, otherwise the
        primary signal is selected.  Signals are blocked so that refilling never
        triggers a re-render or a reprocess.
        """
        keys = tuple(keys)
        if not keys:
            return
        combo = self.comboBox_channel_num
        current = combo.currentData()
        combo.blockSignals(True)
        combo.clear()
        for key in keys:
            combo.addItem(labels.get(key, key), key)
        if current in keys:
            choice = current
        elif primary in keys:
            choice = primary
        else:
            choice = keys[0]
        combo.setCurrentIndex(keys.index(choice))
        combo.blockSignals(False)
        combo.setEnabled(len(keys) > 1)

    def _refresh_signal_selector_preview(self):
        """List the signals the current target / signal method will produce,
        so the selector is meaningful before the first results arrive."""
        target = self.get_target()
        if target == "raw":
            keys, primary = RAW_SIGNAL_KEYS, "ch0"
        else:
            keys = SIGNAL_METHODS[self.get_signal_method()]
            primary = keys[0]  # same default as TrXASDataset.compile_results
        labels = {key: signal_long_label(target, key) for key in keys}
        self._populate_signal_selector(keys, labels, primary)

    def _on_signal_selected(self, _index=None):
        if self.results is None:
            return
        if self.get_selected_signal() in (self.results.get("signals") or {}):
            self._render_selected_signal()  # every signal is already computed
        else:
            self.replot_requested.emit()

    def _on_signal_method_changed(self, _index=None):
        self._refresh_signal_selector_preview()
        self.replot_requested.emit()

    def _on_target_changed(self, _index=None):
        self._refresh_signal_selector_preview()
        self.replot_requested.emit()

    def _on_outlier_method_changed(self, method):
        # MAD and SD thresholds have different sensible values, so a switch resets it.
        self.doubleSpinBox_outlier_threshold.setValue(OUTLIER_THRESHOLD_DEFAULTS[method])

    def get_preprocessing_kwargs(self):
        remove_outlier = self.checkBox_outlier.isChecked()
        if remove_outlier:
            outlier_method = self.comboBox_outlier_method.currentText()
        else:
            outlier_method = None
        outlier_threshold = self.doubleSpinBox_outlier_threshold.value()
        return {
            "outlier_method": outlier_method,
            "outlier_threshold": outlier_threshold,
        }

    def get_normalization_subgs_kwargs(self):
        sync_time = self.radioButton_sync_time.isChecked()
        sync_bunch = self.radioButton_sync_bunch.isChecked()
        assert sync_time != sync_bunch, "Please check sync conditions"
        sync_type = "time" if sync_time else "bunch"
        sync_value = (
            self.spinBox_syncbunch_number.value()
            if sync_bunch
            else self.doubleSpinBox_sync_time_us.value() * 1e-6  # us to s
        )
        norm_kwargs = {
            "sync_type": sync_type,
            "sync_value": sync_value,
            "gs_method": self.comboBox_groundstate_method.currentText(),
            "gs_value": self.spinBox_groundstate_number.value(),
        }
        return norm_kwargs

    def get_kinetics_kwargs(self):
        roi_kwargs = {}
        for n in range(1, 5):
            label = f"ROI{n}"
            roi_kwargs[label] = {
                "center_energy": getattr(
                    self, f"doubleSpinBox_kinetics_ecenter{n}"
                ).value(),
                "delta_energy": getattr(
                    self, f"doubleSpinBox_kinetics_edelta{n}"
                ).value(),
                "enabled": getattr(self, f"checkBox_kinetics_roi{n}").isChecked(),
                "label": label,
            }
        return roi_kwargs

    def get_binning_kwargs(self):
        current_tab_index = self.tabWidget_binning.currentIndex()
        method = self.tabWidget_binning.tabText(current_tab_index)
        binning_kwargs = {
            "lin_num": self.spinBox_binning_linnum.value(),
            "log_num": self.spinBox_binning_lognum.value(),
            "method": method,
        }
        if method == "Manual":
            anchors = [self.__dict__[f"spinBox_anchor{n}"].value() for n in range(5)]
            lengths = [self.__dict__[f"spinBox_numb{n}"].value() for n in range(5)]
            binning_kwargs.update(
                {
                    "anchors": tuple(anchors),
                    "lengths": tuple(lengths),
                }
            )
        return binning_kwargs

    # -------------------------------------------------------------------------
    # Private signal-emitting slots
    # -------------------------------------------------------------------------

    def _on_folder_button_clicked(self, placeholder=None):
        folder_path = QFileDialog.getExistingDirectory(self, "Select Input Folder")
        if folder_path:
            self.folder_selected.emit(Path(folder_path))

    def _on_selection_changed(self, selected, deselected):
        if not self.radioButton_selection_by_mouse.isChecked():
            return
        rows = self.treeView_fs.selectionModel().selectedRows(0)
        file_paths = [self.dataset_model.file_path(self.proxy_model.mapToSource(i).row()) for i in rows]
        self.files_selected.emit(file_paths)

    def _on_save_clicked(self):
        if self.is_processing or self.results is None:
            self.update_status("No data to save.", 3000)
            return
        prefix = self.selected_results()["label"]
        dialog = SaveOptionsDialog(parent=self, prefix=prefix)
        result = dialog.exec()
        if result == QDialog.DialogCode.Accepted:
            options = dialog.get_selected_options()
            options["signal"] = self.get_selected_signal()
            self.save_requested.emit(options)

    def _on_model_button_clicked(self):
        from trxasviewer.modeling_gui.trxas_modeling import TrXASModeler
        from trxasviewer.core.result import TrXASResult
        if self.modeler is None:
            self.modeler = TrXASModeler()
            self.modeler.closed.connect(self._on_modeler_closed)
            self.modeler.show()
        else:
            self.modeler.raise_()
            self.modeler.activateWindow()
        if self.results is None:
            return
        if self.results.get("kinetics") is None:
            show_warning_dialog(
                self,
                title="No kinetics to model",
                message="Kinetic modeling needs ground-state-subtracted data. "
                "Set the target to 'normalized-GS' and reprocess.",
            )
            return
        self.modeler.select_dataset(TrXASResult(self.selected_results()))

    def _on_modeler_closed(self):
        self.modeler = None

    def _on_replot_clicked(self):
        if self.radioButton_selection_by_index.isChecked():
            self.process_range()
        else:
            self.replot_requested.emit()

    def _on_sync_param_changed(self):
        self.replot_requested.emit()

    # -------------------------------------------------------------------------
    # UI helpers — kept from TrXASViewer unchanged
    # -------------------------------------------------------------------------

    def setup_tooltips(self):
        # --- existing binning tooltips ---
        self.label_binbunches.setToolTip(
            "Number of bunches to bin:\n"
            "  -1: disable this level and beyond\n"
            "   0: do not bin the lasered/delayed branches\n"
            "   1: bin all lasered/delayed branches into one bunch\n"
            "  N≥2: bin N bunches into one after merging all lasered branches"
        )
        self.label_anchorbunch.setToolTip(
            "Index of bunch to anchor:\n"
            "Laser fires at bunch 0. Binning occurs between the previous anchor (inclusive)\n"
            "and this anchor (exclusive), using the 'Bin Bunches' count defined below."
        )

        # --- file browser ---
        self.pushButton_select_rawfolder.setToolTip(
            "Open a folder containing raw SPEC-format scan files."
        )
        self.toolButton_refresh.setToolTip(
            "Load (or rescan) the folder named in the box. Use it to load the folder\n"
            "remembered from the last session, or when new scans are being acquired\n"
            "and the file list is stale."
        )

        # --- sync timing ---
        self.groupBox_timing.setToolTip(
            "Defines which bunch in the orbit the laser fires at. Used to align data to the laser pulse."
        )
        self.radioButton_sync_bunch.setToolTip(
            "Specify the laser sync point by bunch index within the orbit."
        )
        self.spinBox_syncbunch_number.setToolTip(
            "Bunch index (0-based) at which the laser fires. Varies by beamline configuration.\n"
            "Determines which bunches are 'before laser' (ground state) vs 'after laser' (excited state)."
        )
        self.radioButton_sync_time.setToolTip(
            "Specify the laser sync point by absolute time offset (µs) instead of bunch index."
        )
        self.doubleSpinBox_sync_time_us.setToolTip(
            "Laser fire time in microseconds from the start of the orbit.\n"
            "Automatically converted to a bunch index using the bunch spacing."
        )

        # --- data target & channel ---
        self.comboBox_target.setToolTip(
            "Processing mode:\n"
            "  raw            — raw detector counts, no normalization\n"
            "  normalized     — divided by ring current (ch0), no ground-state subtraction\n"
            "  normalized-GS  — normalized + ground-state subtracted; required for kinetics and saving"
        )
        self.comboBox_channel_num.setToolTip(
            "Signal shown in the 2D map and line cuts.\n"
            "  raw target: ch0 (background), ch1 or ch2\n"
            "  normalized targets: the averaged signal, or with 'Separated Signals'\n"
            "  ch1/ch0 or ch2/ch0. Switching needs no reprocessing."
        )
        self.comboBox_channel2signal_method.setToolTip(
            "How the two sample channels (ch1, ch2) become the signal:\n"
            "  Averaged Signal   — s = (ch1 + ch2) / (2 ch0)\n"
            "  Separated Signals — s1 = ch1 / ch0 and s2 = ch2 / ch0 processed side by side\n"
            "                      (no average: the two DAQs record different kinds of signal);\n"
            "                      line cuts and kinetics overlay both, s2 on its own right/top axis."
        )

        # --- ground state normalization ---
        self.comboBox_groundstate_method.setToolTip(
            "Method for computing the pre-laser ground-state reference:\n"
            "  bunch-average  — average N bunches immediately before the laser pulse\n"
            "  orbital-average — average N full orbital cycles before the laser pulse\n"
            "orbital-average is less sensitive to single-bunch noise."
        )
        self.spinBox_groundstate_number.setToolTip(
            "Number of bunches (bunch-average) or orbitals (orbital-average) used to compute the ground state.\n"
            "Maximum is constrained by the sync bunch index."
        )

        # --- outlier removal ---
        self.checkBox_outlier.setToolTip(
            "Remove anomalous ring-current spikes from the background channel (ch0) before normalization.\n"
            "Recommended for datasets with beam instability."
        )
        self.comboBox_outlier_method.setToolTip(
            "Algorithm for detecting outlier shots:\n"
            "  ScaledMedianAbsoluteDeviation — robust; σ estimated as 1.4826 × MAD\n"
            "  StandardDeviation             — assumes Gaussian noise"
        )
        self.doubleSpinBox_outlier_threshold.setToolTip(
            "Detection threshold in standard deviations (for MAD, σ = 1.4826 × MAD).\n"
            "Lower values remove more shots. Defaults: 3.5 for MAD, 3.0 for StandardDeviation;\n"
            "switching the method resets the threshold to that method's default."
        )

        # --- colormap & zoom ROI ---
        self.comboBox_cmap.setToolTip(
            "Colormap for the 2D difference map.\n"
            "Diverging maps (bwr, coolwarm, seismic) work best for difference data."
        )
        self.spinBox_roix.setToolTip(
            "Width of the zoom-in ROI box (pixels along the energy/delay axis).\n"
            "The zoomed view updates when you click on the 2D map."
        )
        self.spinBox_roiy.setToolTip(
            "Height of the zoom-in ROI box (pixels along the time axis)."
        )

        # --- file index selection ---
        self.radioButton_selection_by_mouse.setToolTip(
            "Select files by clicking in the file browser tree. Ctrl+click for multiple selection."
        )
        self.radioButton_selection_by_index.setToolTip(
            "Select a contiguous range of scan files by numeric index.\n"
            "Useful for batch averaging many scans without manual clicking."
        )
        self.comboBox_fileindex_prefix.setToolTip(
            "Scan prefix and type (e.g., 'setup-full@laserd').\n"
            "The index range below applies to files matching this prefix."
        )
        self.spinBox_fileindex_min.setToolTip("First scan index to include in the selection.")
        self.spinBox_fileindex_max.setToolTip("Last scan index to include in the selection.")

        # --- binning tabs ---
        self.spinBox_binning_linnum.setToolTip(
            "Number of bunches to average together in linear binning mode.\n"
            "Larger values improve signal-to-noise at the cost of time resolution."
        )
        self.spinBox_binning_lognum.setToolTip(
            "Logarithmic base for log binning.\n"
            "Controls how rapidly bin widths increase at later delay times. Typical range: 1.1–2.0."
        )

        # --- kinetics ROIs ---
        for n in range(1, 5):
            getattr(self, f"checkBox_kinetics_roi{n}").setToolTip(
                f"Enable kinetics ROI {n}. The average ΔA within ±δE of the center energy "
                f"is extracted and plotted as a kinetics trace."
            )
            getattr(self, f"doubleSpinBox_kinetics_ecenter{n}").setToolTip(
                f"Center energy (keV) for kinetics ROI {n}.\n"
                f"Drag the dashed rectangle on the 2D map to set this interactively."
            )
            getattr(self, f"doubleSpinBox_kinetics_edelta{n}").setToolTip(
                f"Half-width (±δE in keV) of kinetics ROI {n}.\n"
                f"Averages all energy points within [ecenter − δE, ecenter + δE]."
            )
        self.checkBox_kinetics_errorbar.setToolTip(
            "Display ±1σ error bars on kinetics traces, computed from scan-to-scan variance."
        )

        # --- control buttons ---
        self.pushButton_replot.setToolTip(
            "Reprocess and redisplay the currently selected file(s) with the current parameter settings."
        )
        self.pushButton_select_savefname.setToolTip(
            "Save results (NPZ, HDF5, OriginLab text, PNG/PDF) to a folder.\n"
            "Only available after normalized-GS processing."
        )
        self.pushButton_model.setToolTip(
            "Open the TrXAS Kinetic Modeler to fit kinetics to a rate-equation model."
        )

    def _current_sync_index(self):
        """Bunch-index equivalent of the current sync setting, or None if not
        resolvable yet (time-sync mode before any dataset has been loaded)."""
        if self.radioButton_sync_bunch.isChecked():
            return self.spinBox_syncbunch_number.value()
        if self.results and self.results.get("delta_t_s"):
            return sync_time_us_to_bunch_index(
                self.doubleSpinBox_sync_time_us.value(), self.results["delta_t_s"]
            )
        return None

    def update_groundstate_label(self):
        text = self.comboBox_groundstate_method.currentText()
        num_bunches = self.results.get("bunch_mode") if self.results else None
        sync_index = self._current_sync_index()
        if text == "orbital-average":
            self.label_groundstate_num.setText("Number of orbitals:")
            if sync_index is not None and num_bunches:
                max_orbitals = sync_index // num_bunches
                if max_orbitals < 1:
                    self.comboBox_groundstate_method.setCurrentText("bunch-average")
                    return
                self.spinBox_groundstate_number.setMaximum(max_orbitals)
                if self.spinBox_groundstate_number.value() > max_orbitals:
                    self.spinBox_groundstate_number.setValue(max_orbitals)
            else:
                self.spinBox_groundstate_number.setMaximum(999999)
        elif text == "bunch-average":
            self.label_groundstate_num.setText("Number of bunches:")
            if sync_index is not None:
                max_bunches = max(1, sync_index)
                self.spinBox_groundstate_number.setMaximum(max_bunches)
                if self.spinBox_groundstate_number.value() > max_bunches:
                    self.spinBox_groundstate_number.setValue(max_bunches)
            else:
                self.spinBox_groundstate_number.setMaximum(999999)

    def reload_rawfolder(self):
        """Refresh button: (re)load the folder named in the raw-folder box.

        Goes through the same ``folder_selected`` path as the folder dialog, so
        a folder that was only restored into the box from the saved settings
        at startup (shown, not loaded) or typed by hand is scanned, filtered
        and watched like a freshly chosen one.  For a folder that is already
        loaded this is a full rescan that picks up new or changed files.
        """
        text = self.lineEdit_rawfolder.text().strip()
        raw_folder = Path(text).expanduser() if text else None
        if raw_folder is None or not raw_folder.is_dir():
            msg = f"Refresh: {text or '(empty)'} is not an existing folder"
            logger.warning(msg)
            self.update_status(msg, timeout=8000)
            return
        self.folder_selected.emit(raw_folder)

    def show_status(self, msg, level=logging.INFO, timeout=5000):
        """Internal alias kept for backward compatibility (e.g. worker error callbacks)."""
        logger.log(level, msg)
        self.statusBar().showMessage(msg, timeout)

    def update_kinetics_signal(self):
        for n in range(1, 5):
            def signal_func(value=None, target=n):
                return self.update_kinetics_ROI(target=target, mode="value-roi")

            widget = getattr(self, f"doubleSpinBox_kinetics_ecenter{n}")
            widget.editingFinished.connect(signal_func)
            widget = getattr(self, f"doubleSpinBox_kinetics_edelta{n}")
            widget.editingFinished.connect(signal_func)
            widget = getattr(self, f"checkBox_kinetics_roi{n}")
            widget.toggled.connect(signal_func)

    def update_binning_params(self, index=0, prev_enable=True):
        if index >= 5:
            return

        length = self.__dict__[f"spinBox_numb{index}"].value()
        anchor = self.__dict__[f"spinBox_anchor{index}"].value()
        label_widget = self.__dict__[f"label_rtime{index}"]

        if index == 0:
            prev_anchor = 0
        else:
            prev_anchor = self.__dict__[f"spinBox_anchor{index - 1}"].value()
        if length == -1 or not prev_enable:
            self.__dict__[f"spinBox_anchor{index}"].setEnabled(False)
            self.update_binning_params(index=index + 1, prev_enable=False)
            label_widget.setText("∞")
            return
        else:
            self.__dict__[f"spinBox_anchor{index}"].setEnabled(True)
            total_size = max(1, anchor - prev_anchor)
            if length == 0:
                length = 1
            fit_size = (total_size + length - 1) // length * length
            fit_anchor = prev_anchor + fit_size
            if fit_anchor != anchor:
                self.__dict__[f"spinBox_anchor{index}"].setValue(fit_anchor)
            if self.results is not None:
                rtime = self.results["delta_t_s"] * fit_anchor * 1e6  # us
                label_widget.setText(f"{rtime:.3f}")
            self.update_binning_params(index=index + 1, prev_enable=True)

    def setup_imageview(self):
        self.pg_hdl_img2d.getView().setAspectLocked(False)

        self.view = self.pg_hdl_img2d.getView()
        self.vLine = pg.InfiniteLine(angle=90, movable=False, pen=pg.mkPen("r"))
        self.hLine = pg.InfiniteLine(angle=0, movable=False, pen=pg.mkPen("b"))
        self.view.addItem(self.vLine, ignoreBounds=True)
        self.view.addItem(self.hLine, ignoreBounds=True)
        self.h_curves = {}
        self.v_curves = {}
        self._line_cut_keys = None
        self.pg_hdl_hline.setLabel("bottom", "Energy", units="keV")
        self.pg_hdl_hline.setLabel("left", "Intensity (a.u.)")
        self.pg_hdl_vline.setLabel("left", "Time", units="s")
        self.pg_hdl_vline.setLabel("bottom", "Intensity (a.u.)")
        self.zoomin_image = pg.ImageItem()
        self.pg_hdl_zoomin.addItem(self.zoomin_image)
        self.pg_hdl_zoomin.setAspectLocked(False)
        self.pg_hdl_zoomin.hideAxis("bottom")
        self.pg_hdl_zoomin.hideAxis("left")
        self.proxy = pg.SignalProxy(
            self.view.scene().sigMouseClicked, rateLimit=60, slot=self.mouse_clicked
        )

    def update_roi(self, value, position=None):
        roi_size = (self.spinBox_roix.value(), self.spinBox_roiy.value())
        if self.roi is None:
            self.roi = pg.RectROI(
                [0, 0], roi_size, pen="k", hoverPen="k", sideScalers=False
            )
            self.roi.mouseClickEvent = lambda ev: ev.ignore()
            self.pg_hdl_img2d.addItem(self.roi)

        if self.roi.size() != roi_size:
            self.roi.setSize(roi_size)

        if position is not None and self.roi.pos() != position:
            self.roi.setPos(
                (position[0] - roi_size[0] / 2, position[1] - roi_size[1] / 2)
            )

    def compute_ROI_geometry(self, center, delta):
        energy = self.results["x_axis"]["value"]
        idx = np.argmin(np.abs(energy - center))
        v_size = self.image.shape[0]
        e0, e1 = center - delta, center + delta
        h_size = np.argmin(np.abs(energy - e1)) - np.argmin(np.abs(energy - e0))
        pos = (idx - h_size // 2, 0)
        size = (h_size, v_size)
        return pos, size

    def compute_energy_bounds(self, pos, size):
        energy = self.results["x_axis"]["value"]
        e0 = energy[max(0, int(pos[0]))]
        e1 = energy[min(int(pos[0] + size[0]), len(energy) - 1)]
        center_energy = (e0 + e1) / 2.0
        delta_energy = (e1 - e0) / 2.0
        return center_energy, delta_energy

    def create_kinetics_ROIs(self):
        if (
            self.kinetics_roi
            or not self.results
            or self.results["dset_type"] != "EXAFS"
        ):
            return False

        for label, kwargs in self.get_kinetics_kwargs().items():
            target = int(label[-1])
            pos, size = self.compute_ROI_geometry(
                kwargs["center_energy"], kwargs["delta_energy"]
            )
            color = PGCOLORS[(target - 1) % len(PGCOLORS)]
            pen = pg.mkPen(color, width=2, style=Qt.PenStyle.DotLine)
            handle_pen = pg.mkPen(color=color, width=3)
            handlehover_pen = pg.mkPen(color=color, width=5)
            hover_pen = pg.mkPen(color=color, width=5, style=Qt.PenStyle.DotLine)
            roi = VlockedRectROI(
                pos,
                size,
                pen=pen,
                hoverPen=hover_pen,
                handlePen=handle_pen,
                handleHoverPen=handlehover_pen,
            )
            roi.setVisible(kwargs["enabled"])
            roi.mouseClickEvent = lambda ev: ev.ignore()
            self.kinetics_roi[target] = roi
            self.pg_hdl_img2d.addItem(roi)

            def update_values(value=None, target=target):
                self.update_kinetics_ROI(mode="roi-value", target=target)

            roi.sigRegionChanged.connect(update_values)
        return True

    def remove_kinetics_ROIs(self):
        for roi in self.kinetics_roi.values():
            self.pg_hdl_img2d.removeItem(roi)
        self.kinetics_roi = {}

    def update_kinetics_ROI(self, mode="roi-value", target=None):
        if (
            self.kinetics_roi is None
            or self.results is None
            or self.results["dset_type"] != "EXAFS"
        ):
            return
        if target not in (1, 2, 3, 4):
            return

        if mode == "value-roi":
            kwargs = self.get_kinetics_kwargs()[f"ROI{target}"]
            pos, size = self.compute_ROI_geometry(
                kwargs["center_energy"], kwargs["delta_energy"]
            )
            self.kinetics_roi[target].setPos(pos)
            self.kinetics_roi[target].setSize(size)
            self.kinetics_roi[target].setVisible(kwargs["enabled"])
        elif mode == "roi-value":
            roi = self.kinetics_roi[target]
            center_energy, delta_energy = self.compute_energy_bounds(
                roi.pos(), roi.size()
            )
            (
                getattr(self, f"doubleSpinBox_kinetics_ecenter{target}").setValue(
                    center_energy
                ),
            )
            (
                getattr(self, f"doubleSpinBox_kinetics_edelta{target}").setValue(
                    delta_energy
                ),
            )

    def mouse_clicked(self, event=None):
        if self.image is None:
            return

        if event is None:
            if self.last_position is None:
                return
            else:
                pos = self.last_position
        else:
            pos = event[0].scenePos()
            self.last_position = pos

        if self.view.sceneBoundingRect().contains(pos):
            mouse_point = self.view.mapSceneToView(pos)
            self.vLine.setPos(mouse_point.x())
            self.hLine.setPos(mouse_point.y())
            x = int(mouse_point.x())
            y = int(mouse_point.y())
            if 0 <= x < self.image.shape[1] and 0 <= y < self.image.shape[0]:
                x_positions = self.results["x_axis"]["value"][0 : self.image.shape[1]]
                y_positions = self.results["t_axis"][0 : self.image.shape[0]]
                y_positions = y_positions[::-1]

                sources = self._line_cut_sources()
                self._ensure_line_cut_curves(sources)
                for key, image in sources.items():
                    self.h_curves[key].setData(x_positions, image[y, :])
                    self.v_curves[key].setData(image[:, x], y_positions)
                self.update_roi(None, position=(x, y))

                pos_value = self.results["x_axis"]["value"][x]
                pos_time = y_positions[y]
                unit = self.results["x_axis"]["unit"]
                label = self.results["x_axis"]["label"]

                if label == "Energy":
                    self.groupBox_vlinecut.setTitle(
                        f"Vertical Cut @ Energy={pos_value:.4f} {unit}"
                    )
                    self.groupBox_hlinecut.setTitle(
                        f"Horizontal Cut @ Time={format_time(pos_time)}"
                    )
                    self.groupBox_data.setTitle(
                        f"Data @ Energy={pos_value:.4f} {unit}, Time={format_time(pos_time)}"
                    )
                    self.pg_hdl_hline.setLabel("bottom", "Energy", units="keV")
                elif label == "Delay":
                    self.groupBox_vlinecut.setTitle(
                        f"Vertical Cut @ Delay={format_time(pos_value)}"
                    )
                    self.groupBox_hlinecut.setTitle(
                        f"Horizontal Cut @ Time={format_time(pos_time)}"
                    )
                    self.groupBox_data.setTitle(
                        f"Data @ Delay={format_time(pos_value)}, Time={format_time(pos_time)}"
                    )
                    self.pg_hdl_hline.setLabel("bottom", "Delay", units=unit)
            self.update_zoomed_view()

    def _line_cut_sources(self):
        """Images whose line cuts are drawn, keyed by signal, in results order.

        Only the displayed signal is cut for the raw target (its channels live
        on different scales); normalized targets overlay every signal so that
        ch1/ch0 and ch2/ch0 can be compared directly.
        """
        selected = self.get_selected_signal()
        signals = self.results.get("signals") or {}
        if self.results.get("target") == "raw" or len(signals) <= 1:
            return {selected: self.image}
        sources = {}
        for key, sig in signals.items():
            if key == selected:
                sources[key] = self.image
            elif sig.get("diff") is not None:
                sources[key] = np.flipud(sig["diff"].T)
        return sources

    def _ensure_line_cut_curves(self, sources):
        """(Re)create one horizontal and one vertical cut curve per signal.

        Single signal: the historical blue/red curves.  Several signals: one
        colour per signal with a legend; the displayed signal is drawn thicker.
        Because the signals can differ in magnitude (ch1/ch0 vs ch2/ch0), the
        first signal keeps the main intensity axis and the others get their
        own scale on a twin axis (right for the horizontal cut, top for the
        vertical cut) coloured like their curves.
        """
        keys = tuple(sources)
        multi = len(keys) > 1
        selected = self.get_selected_signal()
        if keys != self._line_cut_keys:
            self._line_cut_keys = keys
            labels = {k: s.get("short_label", k) for k, s in (self.results.get("signals") or {}).items()}
            twins = {}
            for hdl, side in ((self.pg_hdl_hline, "right"), (self.pg_hdl_vline, "top")):
                hdl.clear()
                twin = twin_axis(hdl, side, create=multi)
                if twin is not None:
                    twin.clear()
                    twin.setVisible(multi)
                twins[side] = twin if multi else None
                if multi:
                    hdl.addLegend()  # must exist before plot(name=...) for auto-registration
                legend = hdl.plotItem.legend
                if legend is not None:
                    legend.setVisible(multi)
            self.h_curves, self.v_curves = {}, {}
            for idx, key in enumerate(keys):
                name = labels.get(key, key) if multi else None
                h_target = twins["right"] if idx else self.pg_hdl_hline
                v_target = twins["top"] if idx else self.pg_hdl_vline
                self.h_curves[key] = h_target.plot(pen="b", name=name)
                self.v_curves[key] = v_target.plot(pen="r", name=name)
            self._label_line_cut_axes(keys, labels, twins)
        if multi:
            for idx, key in enumerate(keys):
                pen = pg.mkPen(SIGNAL_CUT_COLORS[idx % len(SIGNAL_CUT_COLORS)],
                               width=2 if key == selected else 1)
                self.h_curves[key].setPen(pen)
                self.v_curves[key].setPen(pen)

    def _label_line_cut_axes(self, keys, labels, twins):
        """Label (and colour) the intensity axes of both line-cut plots.

        One signal: plain ``Intensity (a.u.)`` in the default colour.  Several:
        the main axis carries the first signal and the twin axis the others
        (``ch1 (a.u.)`` / ``ch2 (a.u.)``), each in the colour its curves are
        drawn with.
        """
        base = "Intensity (a.u.)"
        panels = (
            (self.pg_hdl_hline, "left", twins.get("right")),
            (self.pg_hdl_vline, "bottom", twins.get("top")),
        )
        for hdl, main_side, twin in panels:
            main_axis = hdl.plotItem.getAxis(main_side)
            if twin is None:
                hdl.setLabel(main_side, base)
                main_axis.setPen()
                main_axis.setTextPen()
                continue
            first_color = SIGNAL_CUT_COLORS[0]
            rest_color = SIGNAL_CUT_COLORS[1 % len(SIGNAL_CUT_COLORS)]
            hdl.setLabel(main_side, f"{labels.get(keys[0], keys[0])} (a.u.)")
            main_axis.setPen(first_color)
            main_axis.setTextPen(first_color)
            twin.setLabel(f"{', '.join(labels.get(k, k) for k in keys[1:])} (a.u.)")
            twin.axis.setPen(rest_color)
            twin.axis.setTextPen(rest_color)

    def update_zoomed_view(self):
        if self.roi is None:
            return
        image_data = self.image
        roi_data = self.roi.getArrayRegion(image_data, self.pg_hdl_img2d.getImageItem())
        if roi_data.size > 0:
            self.zoomin_image.setImage(np.flipud(roi_data))

    def update_colormap(self):
        cmap = self.comboBox_cmap.currentText()
        cmap = pg.colormap.getFromMatplotlib(cmap)
        self.pg_hdl_img2d.setColorMap(cmap)
        self.zoomin_image.setColorMap(cmap)

    def update_fileindex(self):
        selection = self.comboBox_fileindex_prefix.currentText()
        if selection and self.folder_index is not None:
            current_prefix, scan_type = selection.split("@")
            vbeg, vend = self.folder_index.get_index_range(current_prefix, scan_type)
            self.spinBox_fileindex_min.setValue(vbeg)
            self.spinBox_fileindex_max.setValue(vend)

    def process_range(self):
        """Emit files_selected for the index-based file selection mode."""
        if not self.radioButton_selection_by_index.isChecked():
            return
        idx_min = self.spinBox_fileindex_min.value()
        idx_max = self.spinBox_fileindex_max.value()
        selection = self.comboBox_fileindex_prefix.currentText()
        if not selection or self.folder_index is None:
            return
        current_prefix, scan_type = selection.split("@")
        file_paths = self.folder_index.get_valid_filepaths_with_condition(
            current_prefix, scan_type, idx_min, idx_max
        )
        if file_paths:
            self.files_selected.emit(file_paths)

    def save_load_settings(self, mode="save"):
        keys = [
            "comboBox_cmap",
            "comboBox_target",
            "comboBox_channel2signal_method",
            "lineEdit_rawfolder",
            "radioButton_sync_time",
            "doubleSpinBox_sync_time_us",
            "radioButton_sync_bunch",
            "spinBox_syncbunch_number",
            "comboBox_groundstate_method",
            "spinBox_groundstate_number",
            "spinBox_binning_linnum",
            "spinBox_binning_lognum",
            "radioButton_selection_by_mouse",
            "radioButton_selection_by_index",
            "tabWidget_binning",
        ]
        keys += [f"spinBox_anchor{n}" for n in range(5)]
        keys += [f"spinBox_numb{n}" for n in range(5)]
        keys += [f"doubleSpinBox_kinetics_ecenter{n}" for n in range(1, 5)]
        keys += [f"doubleSpinBox_kinetics_edelta{n}" for n in range(1, 5)]
        keys += [f"checkBox_kinetics_roi{n}" for n in range(1, 5)]

        if mode == "save":
            config = {}

            for key in keys:
                widget = getattr(self, key, None)
                if isinstance(widget, QLineEdit):
                    config[key] = widget.text()
                elif isinstance(widget, QRadioButton):
                    config[key] = widget.isChecked()
                elif isinstance(widget, (QDoubleSpinBox, QSpinBox)):
                    config[key] = widget.value()
                elif isinstance(widget, QComboBox):
                    config[key] = widget.currentIndex()
                elif isinstance(widget, QCheckBox):
                    config[key] = widget.isChecked()
                elif isinstance(widget, QTabWidget):
                    config[key] = widget.currentIndex()

            config["main_geometry"] = self.saveGeometry().toBase64().data().decode()
            if hasattr(self, "splitter"):
                config["splitter_state"] = (
                    self.splitter.saveState().toBase64().data().decode()
                )
            if hasattr(self, "splitter_2"):
                config["splitter_2_state"] = (
                    self.splitter_2.saveState().toBase64().data().decode()
                )

            with open(CONFIG_FILE, "w") as f:
                json.dump(config, f, indent=4)
            logger.info(f"Saved configuration to [{CONFIG_FILE}]")

        elif mode == "load":
            if CONFIG_FILE.is_file():
                logger.info(f"Loading configuration from [{CONFIG_FILE}]")
                with open(CONFIG_FILE, "r") as f:
                    config = json.load(f)

                for key, value in config.items():
                    widget = getattr(self, key, None)
                    if key == "main_geometry":
                        self.restoreGeometry(QByteArray.fromBase64(value.encode()))
                    elif key == "splitter_state" and hasattr(self, "splitter"):
                        self.splitter.restoreState(
                            QByteArray.fromBase64(value.encode())
                        )
                    elif key == "splitter_2_state" and hasattr(self, "splitter_2"):
                        self.splitter_2.restoreState(
                            QByteArray.fromBase64(value.encode())
                        )
                    elif isinstance(widget, QLineEdit):
                        widget.setText(value)
                    elif isinstance(widget, QRadioButton):
                        widget.setChecked(value)
                    elif isinstance(widget, (QDoubleSpinBox, QSpinBox)):
                        widget.setValue(value)
                    elif isinstance(widget, QComboBox):
                        widget.setCurrentIndex(value)
                    elif isinstance(widget, QCheckBox):
                        widget.setChecked(value)
                    elif isinstance(widget, QTabWidget):
                        widget.setCurrentIndex(value)
            else:
                logger.error(f"Configuration file [{CONFIG_FILE}] not found.")

    def closeEvent(self, event):
        if self.is_processing:
            event.ignore()
            return
        reply = QMessageBox.question(
            self, "Quit", "Are you sure you want to quit?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            event.ignore()
            return
        if hasattr(self, "_controller"):
            self._controller.shutdown()
        if self.auto_save_load:
            self.save_load_settings(mode="save")
        event.accept()


def main_gui(rawfolder=None, syncbunch=None, autoload=True, cache_folder=None):
    from trxasviewer.gui.model.viewer_model import ViewerModel
    from trxasviewer.gui.control.viewer_controller import ViewerController

    if cache_folder is not None:
        cache_folder = Path(cache_folder)
        try:
            cache_folder.mkdir(parents=True, exist_ok=True)
            if not os.access(cache_folder, os.W_OK):
                raise PermissionError(f"no write permission on {cache_folder}")
        except Exception as e:
            logger.warning(f"Cache folder {cache_folder} is not usable ({e}); caching disabled.")
            cache_folder = None

    app = QApplication.instance() or QApplication(sys.argv)
    if platform.system() == "Windows":
        app.setStyle("Fusion")
    model = ViewerModel(cache_folder=cache_folder)
    view = ViewerView(syncbunch=syncbunch, autoload=autoload)
    controller = ViewerController(model, view)
    view._controller = controller
    if rawfolder:
        controller.on_folder_selected(Path(rawfolder))
    view.show()
    return app.exec()
