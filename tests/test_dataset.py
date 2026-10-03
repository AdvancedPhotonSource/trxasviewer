# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import numpy as np
from trxasviewer.core.dataset import TrXASDataset


def test_subtract_groundstate_default_sync_type_is_bunch():
    """The default sync_value=1820 is a bunch index by convention (see
    examples/analyze_trxas.py and the GUI's spinBox_syncbunch_number default),
    so sync_type must default to "bunch" — defaulting to "time" would instead
    misinterpret 1820 as seconds."""
    dset = object.__new__(TrXASDataset)
    dset.xas_data_norm = np.arange(40.0).reshape(1, 40)
    dset.shape = (3, 1, 40)
    dset.delta_t_s = 2.0
    _, _, sync_index = dset.subtract_groundstate(
        sync_value=10, gs_value=3, gs_method="bunch-average"
    )
    assert sync_index == 10


def _write_laserd_scan(path, num_rows, num_bunches=8, double_length=False):
    cols = [f"c{c}o0b{b}" for c in range(3) for b in range(num_bunches)]
    header = [
        "#F x\n", "#E 1\n", "#D d\n", "\n", "\n",
        *(["#C acquisition.message1 = doublelength\n"] if double_length else []),
        "#S 1 rscan laserd 0.5 0.1 4 12\n",
        "#N 3\n",
        "#L N  laserd  " + "  ".join(cols) + "\n",
    ]
    rng = np.random.default_rng(0)
    rows = [
        "\t".join([str(i), "0.5"] + [f"{v:.4f}" for v in 1 + rng.random(len(cols))]) + "\n"
        for i in range(num_rows)
    ]
    path.write_text("".join(header + rows))


def test_cache_is_rebuilt_when_source_file_grows(tmp_path):
    """A scan cached while still being acquired must not freeze at its first contents."""
    fname = tmp_path / "setup-full-00001"
    cache = tmp_path / "cache"
    _write_laserd_scan(fname, 5)
    assert TrXASDataset(fname, cache_folder=cache).num_rows == 5

    _write_laserd_scan(fname, 9)
    assert TrXASDataset(fname, cache_folder=cache).num_rows == 9


def test_cache_is_reused_when_source_unchanged(tmp_path, monkeypatch):
    fname = tmp_path / "setup-full-00001"
    cache = tmp_path / "cache"
    _write_laserd_scan(fname, 5)
    TrXASDataset(fname, cache_folder=cache)

    def fail(*args, **kwargs):
        raise AssertionError("raw file re-read despite a fresh cache")

    monkeypatch.setattr(TrXASDataset, "init_from_file", fail)
    assert TrXASDataset(fname, cache_folder=cache).num_rows == 5


def test_create_trxas_cache_can_include_recent_files(tmp_path):
    from trxasviewer.core.dataset import create_trxas_cache

    fname = tmp_path / "setup-full-00001"
    _write_laserd_scan(fname, 5)
    assert create_trxas_cache(fname, tmp_path / "cache") is None  # just written → skipped
    assert create_trxas_cache(fname, tmp_path / "cache", skip_recent=False) is not None


def test_double_length_normalization_matches_between_load_paths(tmp_path):
    """Double-length parts are normalized separately on first load; reprocessing
    (cache load, changed preprocessing settings) must give the same result."""
    fname = tmp_path / "setup-full-00001"
    _write_laserd_scan(fname, 6, num_bunches=16, double_length=True)
    dset = TrXASDataset(fname)
    first_load = dset.xas_data_norm.copy()

    dset.xas_data_norm = None
    dset.get_energy_vs_time(target="normalized", preprocessing_kwargs={"outlier_method": None})
    np.testing.assert_allclose(dset.xas_data_norm, first_load, equal_nan=True)


def test_double_length_cached_load_matches_raw_load(tmp_path):
    fname = tmp_path / "setup-full-00001"
    _write_laserd_scan(fname, 6, num_bunches=16, double_length=True)
    raw = TrXASDataset(fname)
    raw.get_energy_vs_time(target="normalized", preprocessing_kwargs={"outlier_method": None})

    TrXASDataset(fname, cache_folder=tmp_path / "cache")  # writes cache
    cached = TrXASDataset(fname, cache_folder=tmp_path / "cache")
    cached.get_energy_vs_time(target="normalized", preprocessing_kwargs={"outlier_method": None})
    # cache stores xas_data as float32, hence the tolerance
    np.testing.assert_allclose(cached.xas_data_norm, raw.xas_data_norm, rtol=1e-5, equal_nan=True)


def test_get_temporal_coordinates_uses_bunch_axis():
    dset = object.__new__(TrXASDataset)
    dset.shape = (3, 4, 1296)  # channels, orbitals, bunches
    assert dset.get_temporal_coordinates(1296 * 2 + 5) == (2, 5)
