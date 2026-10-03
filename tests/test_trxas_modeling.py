# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import io
from unittest.mock import MagicMock

import matplotlib.pyplot as plt
import pytest

import trxasviewer.modeling_gui.trxas_modeling as trxas_modeling
from trxasviewer.modeling_gui.trxas_modeling import TrXASModeler

SEQUENTIAL_ADJ = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]  # S1 -> S2 -> GS


def _tiny_png_bytes():
    fig = plt.figure(figsize=(1, 1))
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


@pytest.fixture(autouse=True)
def fresh_graphviz_session(monkeypatch):
    """Each test starts a fresh 'session': graphviz not yet checked, and no real
    (blocking) dialog can open, whatever this machine has installed."""
    monkeypatch.setitem(trxas_modeling._GRAPHVIZ, "checked", False)
    monkeypatch.setitem(trxas_modeling._GRAPHVIZ, "available", False)
    monkeypatch.setattr(trxas_modeling, "show_warning_dialog", MagicMock())
    monkeypatch.setattr(trxas_modeling, "show_error_dialog", MagicMock())


@pytest.fixture
def modeler(qtbot, monkeypatch):
    window = TrXASModeler()
    qtbot.addWidget(window)
    # __init__ already triggers one graphviz-availability check via
    # change_model() -> draw_graph(); reset it so each test controls its own
    # "first render of the session" scenario.
    monkeypatch.setitem(trxas_modeling._GRAPHVIZ, "checked", False)
    monkeypatch.setitem(trxas_modeling._GRAPHVIZ, "available", False)
    return window


def test_render_uses_graphviz_when_available(modeler, monkeypatch):
    monkeypatch.setattr(trxas_modeling, "is_graphviz_available", lambda: True)
    graphviz_spy = MagicMock(return_value=(True, _tiny_png_bytes()))
    monkeypatch.setattr(trxas_modeling, "render_decay_graph_graphviz", graphviz_spy)
    matplotlib_spy = MagicMock(return_value=(True, None))
    monkeypatch.setattr(trxas_modeling, "render_decay_graph", matplotlib_spy)

    flag, msg = modeler._render_decay_diagram(SEQUENTIAL_ADJ)

    assert flag
    graphviz_spy.assert_called_once_with(SEQUENTIAL_ADJ)
    matplotlib_spy.assert_not_called()


def test_render_falls_back_to_matplotlib_when_graphviz_missing(modeler, monkeypatch, qtbot):
    monkeypatch.setattr(trxas_modeling, "is_graphviz_available", lambda: False)
    matplotlib_spy = MagicMock(return_value=(True, None))
    monkeypatch.setattr(trxas_modeling, "render_decay_graph", matplotlib_spy)
    warn_spy = MagicMock()
    monkeypatch.setattr(trxas_modeling, "show_warning_dialog", warn_spy)

    flag, msg = modeler._render_decay_diagram(SEQUENTIAL_ADJ)

    assert flag
    matplotlib_spy.assert_called_once()
    qtbot.waitUntil(lambda: warn_spy.called, timeout=1000)
    warn_spy.assert_called_once()


def test_missing_graphviz_dialog_shown_only_once_per_session(modeler, monkeypatch, qtbot):
    availability_spy = MagicMock(return_value=False)
    monkeypatch.setattr(trxas_modeling, "is_graphviz_available", availability_spy)
    monkeypatch.setattr(trxas_modeling, "render_decay_graph", MagicMock(return_value=(True, None)))
    warn_spy = MagicMock()
    monkeypatch.setattr(trxas_modeling, "show_warning_dialog", warn_spy)

    modeler._render_decay_diagram(SEQUENTIAL_ADJ)
    modeler._render_decay_diagram(SEQUENTIAL_ADJ)
    qtbot.waitUntil(lambda: warn_spy.called, timeout=1000)
    qtbot.wait(50)

    availability_spy.assert_called_once()
    warn_spy.assert_called_once()


def test_render_falls_back_to_matplotlib_when_graphviz_render_raises(modeler, monkeypatch):
    monkeypatch.setattr(trxas_modeling, "is_graphviz_available", lambda: True)
    monkeypatch.setattr(
        trxas_modeling, "render_decay_graph_graphviz", MagicMock(side_effect=RuntimeError("dot crashed"))
    )
    matplotlib_spy = MagicMock(return_value=(True, None))
    monkeypatch.setattr(trxas_modeling, "render_decay_graph", matplotlib_spy)

    flag, msg = modeler._render_decay_diagram(SEQUENTIAL_ADJ)

    assert flag
    matplotlib_spy.assert_called_once()


@pytest.mark.parametrize(
    "system_name,expected_snippet",
    [
        ("Darwin", "brew install graphviz"),
        ("Linux", "apt install graphviz"),
        ("Windows", "graphviz.org"),
    ],
)
def test_graphviz_missing_dialog_is_platform_specific(modeler, monkeypatch, qtbot, system_name, expected_snippet):
    monkeypatch.setattr(trxas_modeling, "is_graphviz_available", lambda: False)
    monkeypatch.setattr(trxas_modeling, "render_decay_graph", MagicMock(return_value=(True, None)))
    monkeypatch.setattr(trxas_modeling.platform, "system", lambda: system_name)
    warn_spy = MagicMock()
    monkeypatch.setattr(trxas_modeling, "show_warning_dialog", warn_spy)

    modeler._render_decay_diagram(SEQUENTIAL_ADJ)
    qtbot.waitUntil(lambda: warn_spy.called, timeout=1000)

    message = warn_spy.call_args.kwargs["message"]
    assert expected_snippet in message


def test_fit_worker_emits_error_when_kinetic_data_fails():
    dset = MagicMock()
    dset.get_kinetic_data.side_effect = RuntimeError("bad data")
    worker = trxas_modeling.FitWorker(dset, None, None, dset_kwargs={})
    errors = []
    worker.error.connect(errors.append)
    worker.run()
    assert errors == ["bad data"]


def test_fit_error_reenables_fit_button(modeler, monkeypatch):
    critical = MagicMock()
    monkeypatch.setattr(trxas_modeling, "show_error_dialog", critical)
    modeler.is_fitting_running = True
    modeler.pushButton_fit.setDisabled(True)
    modeler.on_fit_error("boom")
    assert modeler.is_fitting_running is False
    assert modeler.pushButton_fit.isEnabled()
    critical.assert_called_once()


def test_graphviz_warning_does_not_block_construction(qtbot, monkeypatch):
    """The missing-Graphviz dialog must not run (modally) inside __init__."""
    monkeypatch.setattr(trxas_modeling, "is_graphviz_available", lambda: False)
    warn_spy = MagicMock()
    monkeypatch.setattr(trxas_modeling, "show_warning_dialog", warn_spy)

    window = TrXASModeler()
    qtbot.addWidget(window)
    warn_spy.assert_not_called()
    qtbot.waitUntil(lambda: warn_spy.called, timeout=1000)


def test_graphviz_check_is_shared_across_modeler_windows(qtbot, monkeypatch):
    """Reopening the modeler (a new instance) must not re-check or re-warn."""
    availability_spy = MagicMock(return_value=False)
    monkeypatch.setattr(trxas_modeling, "is_graphviz_available", availability_spy)
    warn_spy = MagicMock()
    monkeypatch.setattr(trxas_modeling, "show_warning_dialog", warn_spy)

    for _ in range(2):
        window = TrXASModeler()
        qtbot.addWidget(window)
        qtbot.wait(50)
        window.close()

    availability_spy.assert_called_once()
    warn_spy.assert_called_once()


def test_reducing_states_in_advanced_mode_unchecks_removed_states(modeler):
    modeler.comboBox_model.setCurrentText("sequential")
    modeler.spinBox_nstates.setValue(5)
    modeler.comboBox_model.setCurrentText("advanced")
    modeler.spinBox_nstates.setValue(2)

    state_mat = modeler.get_state_mat()
    assert state_mat.shape == (3, 3)  # S1, S2, GS
    assert not modeler.checkBox_m33.isChecked()


def test_update_model_with_no_states_shows_error(modeler, monkeypatch):
    error_spy = MagicMock()
    monkeypatch.setattr(trxas_modeling, "show_error_dialog", error_spy)
    modeler.comboBox_model.setCurrentText("advanced")
    for n in range(trxas_modeling.MAX_STATES):
        for m in range(n + 1):
            box = getattr(modeler, f"checkBox_m{n + 1}{m + 1}", None)
            if box:
                box.setChecked(False)

    modeler.draw_graph()

    error_spy.assert_called_once()


def test_fit_progress_counts_each_run_once(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    import numpy as np

    monkeypatch.setattr(trxas_modeling, "ProcessPoolExecutor", ThreadPoolExecutor)
    monkeypatch.setattr(
        trxas_modeling, "run_single_optimization",
        lambda *args: (1.0, None, np.ones((1, 1)), np.ones((1, 1)), None),
    )
    worker = trxas_modeling.FitWorker(MagicMock(), None, None, num_tries=3, num_workers=1)
    progress = []
    worker.progress.connect(lambda done, total: progress.append(done))

    worker.single_run(None, None, None, offset=0, total_run=3)

    assert progress == [1, 2, 3]


def test_svd_plot_replaced_not_appended_on_reselect(modeler):
    import numpy as np

    dset = MagicMock()
    dset.get_svd_spectrum.return_value = np.arange(5.0)
    dset.combined_fitting_data.return_value = (np.zeros((6, 9)), (0, 1))
    modeler.curr_dset = dset
    modeler.checkBox_kinetics_profiles.setChecked(False)

    modeler.update_plot()
    modeler.update_plot()

    assert len(modeler.img_hdl["svd_spectrum"].listDataItems()) == 1
