# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt

PGCOLORS = ("r", "b", "k", "m", "g", "m", "y")
PGSYMBOLS = ("o", "s", "t", "d", "+", "*", "x", "p", "h")

# When several signals (e.g. ch1/ch0 and ch2/ch0) are overlaid, colour still
# identifies the ROI while line style and marker identify the signal.
SIGNAL_LINE_STYLES = (Qt.PenStyle.SolidLine, Qt.PenStyle.DashLine, Qt.PenStyle.DotLine)
SIGNAL_SYMBOLS = ("o", "s", "t")


class TwinAxis:
    """Independent scale on the ``right`` (or ``top``) axis of a plot.

    A second :class:`~pyqtgraph.ViewBox` is linked to the plot's normally hidden
    ``right``/``top`` axis and shares the plot's x (respectively y) range, so
    items added here are drawn against their own auto-ranged y (respectively x)
    scale.  This is how signals of different magnitude, e.g. ``ch1/ch0`` and
    ``ch2/ch0`` in separated mode, are overlaid without one flattening the
    other.  The twin box is stacked beneath the plot item, so mouse zoom and pan
    keep acting on the main plot and reach the twin through the axis link.

    Obtain instances through :func:`twin_axis` so each plot has at most one twin
    per side; the twin starts hidden and is shown with :meth:`setVisible`.
    """

    def __init__(self, plot_item, side="right"):
        if side not in ("right", "top"):
            raise ValueError(f"side must be 'right' or 'top'; got {side!r}")
        scene = plot_item.scene()
        if scene is None:
            raise RuntimeError("TwinAxis needs a PlotItem that is already in a scene")
        self.plot_item = plot_item
        self.side = side
        self.axis = plot_item.getAxis(side)
        self.items = []
        self.vb = pg.ViewBox()
        # Below the plot item: the main ViewBox stays topmost and keeps the mouse.
        self.vb.setZValue(plot_item.zValue() - 1)
        scene.addItem(self.vb)
        self.axis.linkToView(self.vb)
        if side == "right":
            self.vb.setXLink(plot_item.vb)
            self._shared_axis = pg.ViewBox.XAxis
        else:
            self.vb.setYLink(plot_item.vb)
            self._shared_axis = pg.ViewBox.YAxis
        plot_item.vb.sigResized.connect(self._sync_geometry)
        self._sync_geometry()
        self.setVisible(False)

    def _sync_geometry(self):
        self.vb.setGeometry(self.plot_item.vb.sceneBoundingRect())
        self.vb.linkedViewChanged(self.plot_item.vb, self._shared_axis)

    def setVisible(self, visible):
        """Show or hide both the twin axis and the items drawn against it."""
        self.plot_item.showAxis(self.side, show=visible)
        self.vb.setVisible(visible)

    def isVisible(self):
        return self.vb.isVisible()

    def clear(self):
        """Remove every item added through this twin (and its legend entries)."""
        legend = self.plot_item.legend
        for item in self.items:
            self.vb.removeItem(item)
            if legend is not None:
                legend.removeItem(item)
        self.items = []

    def addItem(self, item, name=None):
        """Add ``item`` to the twin ViewBox; ``name`` (or the item's own name)
        is registered in the plot's legend when one exists."""
        self.vb.addItem(item)
        self.items.append(item)
        if name is None and callable(getattr(item, "name", None)):
            name = item.name()
        if name is not None and self.plot_item.legend is not None:
            self.plot_item.legend.addItem(item, name)
        return item

    def plot(self, *args, name=None, **kwargs):
        """Like :meth:`PlotItem.plot`, but drawn against the twin scale."""
        return self.addItem(pg.PlotDataItem(*args, **kwargs), name)

    def setLabel(self, text=None, units=None, **kwargs):
        self.axis.setLabel(text, units, **kwargs)


def twin_axis(plot, side="right", create=True):
    """Return the :class:`TwinAxis` on ``side`` of ``plot`` (a PlotWidget or
    PlotItem).  Created on first use when ``create`` is true; ``None`` when the
    plot has no twin on that side yet and ``create`` is false."""
    item = getattr(plot, "plotItem", plot)
    attr = f"_trxas_twin_{side}"
    twin = getattr(item, attr, None)
    if twin is None and create:
        twin = TwinAxis(item, side)
        setattr(item, attr, twin)
    return twin


def _lookup(results, key):
    """``results[key]`` for dicts and TrXASResult objects alike; None if absent."""
    try:
        return results[key]
    except (KeyError, TypeError, IndexError):
        return None


def overlaid_signal_labels(results, overlay_signals=False):
    """Short labels (``"ch1"``, ``"ch2"``, ...) of the signals
    :func:`iter_kinetics` overlays, in order.

    Empty when only the top-level kinetics are drawn (no overlay requested, or
    fewer than two entries in ``results["signals"]``).
    """
    signals = _lookup(results, "signals")
    if overlay_signals and signals and len(signals) > 1:
        return [sig.get("short_label", key) for key, sig in signals.items()]
    return []


def iter_kinetics(results, overlay_signals=False):
    """Yield ``(roi_index, signal_index, legend_name, kinetics_entry)`` tuples.

    With ``overlay_signals`` and more than one entry in ``results["signals"]``,
    every signal's kinetics are yielded (signal index 0, 1, ...); otherwise only
    the top-level ``results["kinetics"]`` (signal index 0).
    """
    signals = _lookup(results, "signals")
    if overlay_signals and signals and len(signals) > 1:
        for sig_idx, (key, sig) in enumerate(signals.items()):
            for roi_idx, value in enumerate((sig.get("kinetics") or {}).values()):
                name = f"{value['long_label']} [{sig.get('short_label', key)}]"
                yield roi_idx, sig_idx, name, value
        return
    for roi_idx, value in enumerate((_lookup(results, "kinetics") or {}).values()):
        yield roi_idx, 0, value["long_label"], value


def _prepare_overlay(plot, results, overlay_signals, side="right"):
    """Clear ``plot`` and its twin, then show the twin only when at least two
    signals are overlaid.

    Returns ``(labels, twin)`` where ``labels`` are the overlaid signals' long
    labels (see :func:`overlaid_signal_labels`) and ``twin`` is the
    :class:`TwinAxis` the second and later signals should be drawn on, or
    ``None`` when everything goes on the main axes.
    """
    plot.clear()
    labels = overlaid_signal_labels(results, overlay_signals)
    use_twin = len(labels) > 1
    twin = twin_axis(plot, side, create=use_twin)
    if twin is not None:
        twin.clear()
        twin.setVisible(use_twin)
    plot.addLegend()
    return labels, (twin if use_twin else None)


def _label_value_axes(plot, main_side, twin, labels, base, fmt):
    """Label the main value axis with ``base`` or, when overlaying on a twin,
    each axis with the signal(s) it carries through ``fmt``, e.g.
    ``"{} (a.u.)"`` -> ``ch1 (a.u.)`` left and ``ch2 (a.u.)`` right."""
    if twin is None:
        plot.setLabel(main_side, base)
    else:
        plot.setLabel(main_side, fmt.format(labels[0]))
        twin.setLabel(fmt.format(", ".join(labels[1:])))


def plot_kinetics_profile(results, kinetics_hdl, fit_data=None, points_only=False,
                          use_errorbar=True, overlay_signals=False):
    """Plots the kinetics data with optional fitted curve.

    Args:
        overlay_signals: Also draw the kinetics of every entry in
            ``results["signals"]`` (same colour per ROI, line style per signal).
            The first signal uses the left axis; the others are drawn against
            their own scale on the right axis (:class:`TwinAxis`), since e.g.
            ``ch1/ch0`` and ``ch2/ch0`` can differ in magnitude.
    """
    labels, twin = _prepare_overlay(kinetics_hdl, results, overlay_signals)

    for roi_idx, sig_idx, name, value in iter_kinetics(results, overlay_signals):
        target = twin if (twin is not None and sig_idx > 0) else kinetics_hdl
        data = value["profile"]["main"]
        x, y = data[0], data[1]
        pen = pg.mkPen(
            PGCOLORS[roi_idx % len(PGCOLORS)],
            width=2,
            style=SIGNAL_LINE_STYLES[sig_idx % len(SIGNAL_LINE_STYLES)],
        )

        # Plot line only if not points_only
        if not points_only:
            target.plot(x, y, pen=pen)

        # Always plot points
        scatter_plot = pg.ScatterPlotItem(
            x=x,
            y=y,
            size=3,
            pen=pen,
            brush=None,
            symbol=SIGNAL_SYMBOLS[sig_idx % len(SIGNAL_SYMBOLS)],
            name=name,
        )
        target.addItem(scatter_plot)

        # Optional error bars
        if use_errorbar and data.shape[0] == 3:
            yerr = data[2]
            beam = (x.max() - x.min()) / 200
            target.addItem(
                pg.ErrorBarItem(x=x, y=y, height=yerr, beam=beam, pen=pen)
            )

    # Optional: plot fitted line
    if fit_data is not None:
        for idx, (key, line) in enumerate(fit_data.items()):
            fit_pen = pg.mkPen(PGCOLORS[idx % len(PGCOLORS)], width=2)
            kinetics_hdl.plot(line[0], line[1], pen=fit_pen, name=key + "_fit")

    _label_value_axes(kinetics_hdl, "left", twin, labels, "Intensity (a.u.)", "{} (a.u.)")
    kinetics_hdl.setLabel("bottom", "Time", units="s")


def plot_kinetics_error(results, kinetics_err_hdl, x_range=(-1, 10), overlay_signals=False):
    """
    Plot the error profile of the kinetics data.

    The error is an absolute standard error, so with ``overlay_signals`` the
    second and later signals get their own scale on the right axis, as in
    :func:`plot_kinetics_profile`.
    """
    labels, twin = _prepare_overlay(kinetics_err_hdl, results, overlay_signals)
    for roi_idx, sig_idx, name, value in iter_kinetics(results, overlay_signals):
        target = twin if (twin is not None and sig_idx > 0) else kinetics_err_hdl
        pen = pg.mkPen(
            PGCOLORS[roi_idx % len(PGCOLORS)],
            width=2,
            style=SIGNAL_LINE_STYLES[sig_idx % len(SIGNAL_LINE_STYLES)],
        )
        err_profile = value["profile"]["error"]
        if err_profile is not None and np.ndim(err_profile) == 2 and len(err_profile):
            target.plot(
                err_profile[:, 0],
                err_profile[:, 1],
                pen=pen,
                symbol=PGSYMBOLS[(roi_idx + sig_idx) % len(PGSYMBOLS)],
                symbolPen=pen,
                name=name,
            )
    _label_value_axes(kinetics_err_hdl, "left", twin, labels, "Normalized Uncertainty",
                      "{} uncertainty")
    kinetics_err_hdl.setLabel("bottom", "Number of scans")
