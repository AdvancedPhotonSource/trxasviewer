# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import os

import trxasviewer.core.file_io as file_io


def test_statx_get_size_falls_back_without_statx_symbol(tmp_path, monkeypatch):
    """glibc < 2.28 has no statx(); the size helper must fall back to os.stat."""
    f = tmp_path / "scan"
    f.write_bytes(b"x" * 123)
    monkeypatch.setattr(file_io, "_statx", None)
    assert file_io._statx_get_size(str(f)) == os.stat(f).st_size


def test_statx_sync_dir_noop_without_statx_symbol(tmp_path, monkeypatch):
    monkeypatch.setattr(file_io, "_statx", None)
    file_io._statx_sync_dir(tmp_path)  # must not raise
