# Copyright © UChicago Argonne LLC
# See LICENSE file for details

"""Tests for ViewerController folder-loading behavior."""
from pathlib import Path
from unittest.mock import MagicMock

from trxasviewer.gui.control.viewer_controller import ViewerController
from trxasviewer.gui.model.viewer_model import ViewerModel


def _write_scan_file(path: Path, index: int = 65) -> None:
    lines = [
        f"#F /some/path/setup-full-{index:05d}\n",
        "#E 1739341861\n",
        "#D Wed Feb 12 00:31:01 2025\n",
        "\n",
        "\n",
        f"#S {index} exafs_scan Energy 7000 8000 200\n",
        "#N 3\n",
        "#L Energy c0o0b0 c1o0b0\n",
        "7000 1 1\n",
        "7001 1 1\n",
        "7002 1 1\n",
        "7003 1 1\n",
    ]
    path.write_text("".join(lines))


def test_on_folder_selected_resolves_relative_path(qtbot, tmp_path, monkeypatch):
    """A relative --rawfolder path must be resolved to an absolute path.

    QFileSystemModel.filePath() always returns canonicalized absolute paths,
    so a relative (or symlink-containing) root leaves DatasetFilterModel's
    type_db keyed differently from what the tree view queries — the root
    index then fails to map and the tree renders empty (see
    DatasetFilterModel.set_root_path's docstring).
    """
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    _write_scan_file(data_dir / "setup-full-00065")

    monkeypatch.chdir(tmp_path)

    model = ViewerModel()
    view = MagicMock()
    controller = ViewerController(model, view)
    try:
        controller.on_folder_selected(Path("data"))

        view.update_folder_ui.assert_called_once()
        resolved_path, combos, folder_index = view.update_folder_ui.call_args.args

        assert resolved_path.is_absolute()
        assert resolved_path == data_dir.resolve()
        assert combos == ["setup-full-@exafs"]
        assert folder_index.type_db
        for key in folder_index.type_db:
            assert Path(key).is_absolute()
    finally:
        controller.shutdown()


def test_partially_written_new_file_is_reclassified(qtbot, tmp_path):
    """A new file read before its header is complete must not stay 'invalid' forever."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    _write_scan_file(data_dir / "setup-full-00065", 65)

    model = ViewerModel()
    controller = ViewerController(model, MagicMock())
    try:
        controller.on_folder_selected(data_dir)
        new_file = data_dir / "setup-full-00066"
        new_file.write_text("#F /some/path/setup-full-00066\n#E 1739341861\n")
        controller._discover_new_files()

        _write_scan_file(new_file, 66)
        controller._discover_new_files()
        assert controller._folder_index.type_db[str(new_file.resolve())] == "exafs"
    finally:
        controller.shutdown()


def test_completed_predecessor_is_cached_despite_recent_write(qtbot, tmp_path, monkeypatch):
    import trxasviewer.core.dataset as dataset

    data_dir = tmp_path / "data"
    data_dir.mkdir()
    _write_scan_file(data_dir / "setup-full-00065", 65)

    calls = []
    monkeypatch.setattr(
        dataset, "create_trxas_cache", lambda *a, **kw: calls.append((a, kw))
    )
    model = ViewerModel()
    controller = ViewerController(model, MagicMock())
    try:
        controller.on_folder_selected(data_dir)
        model.cache_folder = tmp_path / "cache"
        _write_scan_file(data_dir / "setup-full-00066", 66)
        controller._discover_new_files()
        qtbot.waitUntil(lambda: len(calls) == 1, timeout=2000)
        args, kwargs = calls[0]
        assert Path(args[0]).name == "setup-full-00065"
        assert kwargs.get("skip_recent") is False
    finally:
        controller.shutdown()


def test_rebuilding_cache_keeps_running_worker_alive(qtbot, tmp_path, monkeypatch):
    """Replacing a still-running CacheWorker must not drop its last reference
    (Qt aborts with 'QThread: Destroyed while thread is still running')."""
    import threading
    import weakref

    from PySide6.QtCore import QThread

    import trxasviewer.gui.control.viewer_controller as vc

    release = threading.Event()

    class BlockingWorker(QThread):
        def __init__(self, *args):
            super().__init__()

        def run(self):
            release.wait(5)

    monkeypatch.setattr(vc, "CacheWorker", BlockingWorker)
    model = ViewerModel()
    controller = ViewerController(model, MagicMock())
    try:
        model.cache_folder = tmp_path / "cache"
        controller._folder_index = MagicMock()
        controller._folder_index.get_valid_filepaths.return_value = ["a", "b"]

        controller._build_cache()
        first = weakref.ref(controller._cache_worker)
        controller._build_cache()
        assert first() is not None and first().isRunning()

        release.set()
        qtbot.waitUntil(lambda: first() is None or first().isFinished(), timeout=5000)
        controller._cache_worker.wait()
    finally:
        controller.shutdown()
