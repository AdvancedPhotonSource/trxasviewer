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
