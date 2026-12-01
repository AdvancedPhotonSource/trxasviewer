# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import warnings

import numpy as np
from trxasviewer.core.dataset import TrXASDataset


def test_subtract_groundstate_default_sync_type_is_bunch():
    """The default sync_value=1820 is a bunch index by convention (see
    examples/analyze_trxas.py and the GUI's spinBox_syncbunch_number default),
    so sync_type must default to "bunch" — defaulting to "time" would instead
    misinterpret 1820 as seconds."""
    dset = object.__new__(TrXASDataset)
    dset.shape = (3, 1, 40)
    dset.delta_t_s = 2.0
    _, _, sync_index = dset.subtract_groundstate(
        np.arange(40.0).reshape(1, 40), sync_value=10, gs_value=3, gs_method="bunch-average"
    )
    assert sync_index == 10


def _write_laserd_scan(path, num_rows, num_bunches=8, double_length=False, seed=0):
    cols = [f"c{c}o0b{b}" for c in range(3) for b in range(num_bunches)]
    header = [
        "#F x\n", "#E 1\n", "#D d\n", "\n", "\n",
        *(["#C acquisition.message1 = doublelength\n"] if double_length else []),
        "#S 1 rscan laserd 0.5 0.1 4 12\n",
        "#N 3\n",
        "#L N  laserd  " + "  ".join(cols) + "\n",
    ]
    rng = np.random.default_rng(seed)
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
    first_load = {key: arr.copy() for key, arr in dset.xas_data_norm.items()}

    dset.xas_data_norm = None
    dset.get_energy_vs_time(target="normalized", preprocessing_kwargs={"outlier_method": None})
    assert dset.xas_data_norm.keys() == first_load.keys()
    for key, arr in first_load.items():
        np.testing.assert_allclose(dset.xas_data_norm[key], arr, equal_nan=True)


def test_double_length_cached_load_matches_raw_load(tmp_path):
    fname = tmp_path / "setup-full-00001"
    _write_laserd_scan(fname, 6, num_bunches=16, double_length=True)
    raw = TrXASDataset(fname)
    raw.get_energy_vs_time(target="normalized", preprocessing_kwargs={"outlier_method": None})

    TrXASDataset(fname, cache_folder=tmp_path / "cache")  # writes cache
    cached = TrXASDataset(fname, cache_folder=tmp_path / "cache")
    cached.get_energy_vs_time(target="normalized", preprocessing_kwargs={"outlier_method": None})
    # cache stores xas_data as float32, hence the tolerance
    assert cached.xas_data_norm.keys() == raw.xas_data_norm.keys()
    for key, arr in raw.xas_data_norm.items():
        np.testing.assert_allclose(cached.xas_data_norm[key], arr, rtol=1e-5, equal_nan=True)


def test_get_temporal_coordinates_uses_bunch_axis():
    dset = object.__new__(TrXASDataset)
    dset.shape = (3, 4, 1296)  # channels, orbitals, bunches
    assert dset.get_temporal_coordinates(1296 * 2 + 5) == (2, 5)


def _write_exafs_scan(path, num_rows, num_bunches=16, seed=0):
    """3-channel EXAFS scan where ch2 is exactly twice ch1 (ch0 is independent)."""
    cols = [f"c{c}o0b{b}" for c in range(3) for b in range(num_bunches)]
    header = [
        "#F x\n", "#E 1\n", "#D d\n", "\n", "\n",
        "#S 1 exafs_scan Energy 7.0 7.1 10\n",
        "#N 3\n",
        "#L N  Energy  " + "  ".join(cols) + "\n",
    ]
    rng = np.random.default_rng(seed)
    rows = []
    for i, energy in enumerate(np.linspace(7.0, 7.1, num_rows)):
        ch0 = np.round(1 + rng.random(num_bunches), 4)
        ch1 = np.round(1 + rng.random(num_bunches), 4)
        vals = np.concatenate([ch0, ch1, 2 * ch1])
        rows.append("\t".join([str(i), f"{energy:.4f}"] + [f"{v:.4f}" for v in vals]) + "\n")
    path.write_text("".join(header + rows))


_NORM = {"sync_type": "bunch", "sync_value": 8, "gs_method": "bunch-average", "gs_value": 3}
_BINNING = {"method": "Linear", "lin_num": 2}


def test_raw_results_expose_every_channel(tmp_path):
    fname = tmp_path / "setup-full-00001"
    _write_laserd_scan(fname, 4)
    dset = TrXASDataset(fname)
    res = dset.get_energy_vs_time(target="raw", channel=2)

    assert list(res["signals"]) == ["ch0", "ch1", "ch2"]
    assert res["primary_signal"] == "ch2"
    assert res["diff"] is res["signals"]["ch2"]["diff"]
    np.testing.assert_array_equal(res["signals"]["ch1"]["diff"], dset.xas_data[:, 1, :])
    assert res["signals"]["ch0"]["long_label"] == "ch0 (background)"


def test_averaged_method_is_the_single_historical_signal(tmp_path):
    fname = tmp_path / "setup-full-00001"
    _write_laserd_scan(fname, 4)
    dset = TrXASDataset(fname)
    res = dset.get_energy_vs_time(target="normalized")

    assert list(res["signals"]) == ["avg"]
    assert res["primary_signal"] == "avg"
    assert res["diff"] is dset.xas_data_norm["avg"]
    assert res["signals"]["avg"]["long_label"] == "(ch1+ch2)/2ch0"


def test_separated_signals_run_through_the_same_pipeline(tmp_path):
    fname = tmp_path / "setup-full-00001"
    _write_laserd_scan(fname, 6, num_bunches=16)
    dset = TrXASDataset(fname)
    sep = dset.get_energy_vs_time(target="normalized-GS", signal_method="separated",
                                  norm_kwargs=_NORM, binning_kwargs=_BINNING)
    avg_only = dset.get_energy_vs_time(target="normalized-GS", signal_method="averaged",
                                       norm_kwargs=_NORM, binning_kwargs=_BINNING)

    # the two DAQs record different kinds of signal: no averaged signal is formed
    assert list(sep["signals"]) == ["ch1", "ch2"]
    assert sep["primary_signal"] == "ch1"
    assert sep["diff"] is sep["signals"]["ch1"]["diff"]
    assert sep["signals"]["ch1"]["long_label"] == "ch1(ES-GS)/ch0"  # full formula: signal selector
    assert sep["signals"]["ch1"]["short_label"] == "ch1"  # concise: axes and legends
    assert list(avg_only["signals"]) == ["avg"]
    # ground-state subtraction and binning are linear, so the channel mean of the
    # separated signals reproduces the "averaged" method's (ch1+ch2)/2ch0 result
    channel_mean = (sep["signals"]["ch1"]["diff"] + sep["signals"]["ch2"]["diff"]) / 2
    np.testing.assert_allclose(channel_mean, avg_only["diff"], rtol=1e-5, atol=1e-7, equal_nan=True)
    for sig in sep["signals"].values():
        assert "laserd" in sig["kinetics"]


def test_separated_kinetics_follow_their_own_channel(tmp_path):
    fname = tmp_path / "setup-full-00001"
    _write_exafs_scan(fname, 10)
    dset = TrXASDataset(fname)
    rois = {
        "ROI1": {"center_energy": 7.05, "delta_energy": 0.02, "enabled": True, "label": "ROI1"},
        "ROI2": {"center_energy": 7.00, "delta_energy": 0.01, "enabled": False, "label": "ROI2"},
    }
    res = dset.get_energy_vs_time(target="normalized-GS", signal_method="separated",
                                  norm_kwargs=_NORM, binning_kwargs=_BINNING, kinetics_kwargs=rois)
    s = res["signals"]

    assert list(s["ch1"]["kinetics"]) == ["ROI1"]
    # ch2 was written as exactly 2 x ch1, and both share the ch0 normalization
    np.testing.assert_allclose(s["ch2"]["diff"], 2 * s["ch1"]["diff"], rtol=1e-6, atol=1e-9, equal_nan=True)
    p1 = s["ch1"]["kinetics"]["ROI1"]["profile"]
    p2 = s["ch2"]["kinetics"]["ROI1"]["profile"]
    np.testing.assert_array_equal(p2[0], p1[0])
    np.testing.assert_allclose(p2[1], 2 * p1[1], rtol=1e-6, atol=1e-9, equal_nan=True)
    assert res["kinetics"] is s["ch1"]["kinetics"]  # primary = first separated signal


def test_manager_averages_each_signal_and_mirrors_primary(tmp_path):
    from trxasviewer.core.dataset import TrXASDatasetManager

    files = [tmp_path / "setup-full-00001", tmp_path / "setup-full-00002"]
    for seed, f in enumerate(files):
        _write_laserd_scan(f, 6, num_bunches=16, seed=seed)
    kwargs = {"target": "normalized-GS", "signal_method": "separated",
              "norm_kwargs": _NORM, "binning_kwargs": _BINNING}
    singles = [TrXASDataset(f).get_energy_vs_time(**kwargs) for f in files]

    manager = TrXASDatasetManager()
    manager.update_flist(list(files))
    avg = manager.get_energy_vs_time(**kwargs)

    assert list(avg["signals"]) == ["ch1", "ch2"]
    for key, sig in avg["signals"].items():
        expected = np.nanmean([s["signals"][key]["diff"] for s in singles], axis=0)
        finite = np.isfinite(expected)
        np.testing.assert_allclose(sig["diff"][finite], expected[finite])
        assert sig["kinetics"]["laserd"]["profile"]["main"].shape[0] == 3  # error-bar row added
        assert sig["kinetics"]["laserd"]["profile"]["error"] is None  # 2 files: no error-vs-N curve
    assert avg["primary_signal"] == "ch1"
    assert avg["diff"] is avg["signals"]["ch1"]["diff"]
    assert avg["kinetics"] is avg["signals"]["ch1"]["kinetics"]
    assert avg["analysis_kwargs"]["signal_method"] == "separated"
    assert not np.allclose(avg["signals"]["ch1"]["diff"], avg["signals"]["ch2"]["diff"], equal_nan=True)


def test_select_signal_repoints_top_level_and_label():
    from trxasviewer.core.dataset import select_signal

    signals = {
        "ch1": {"data": 1, "diff": 2, "kinetics": None},
        "avg": {"data": 3, "diff": 4, "kinetics": None},
    }
    results = {"signals": signals, "primary_signal": "avg", "data": 3, "diff": 4,
               "kinetics": None, "label": "result_x"}
    sel = select_signal(results, "ch1")
    assert (sel["data"], sel["diff"], sel["primary_signal"], sel["label"]) == (1, 2, "ch1", "result_x_ch1")
    assert results["primary_signal"] == "avg" and results["label"] == "result_x"  # untouched
    assert select_signal(results, "nope") is results
    assert select_signal(results, None) is results

    single = {"signals": {"avg": signals["avg"]}, "primary_signal": "avg", "label": "result_x"}
    assert select_signal(single, "avg")["label"] == "result_x"  # one signal: no suffix


def _bare_dataset(num_orbital, num_bunch):
    dset = object.__new__(TrXASDataset)
    dset.shape = (3, num_orbital, num_bunch)
    dset.delta_t_s = 1.0
    dset.dset_type = "EXAFS"
    return dset


def test_bunch_average_groundstate_ignores_nan_bunches():
    # Ground state = bunches 7, 8, 9 before sync 10; bunch 9 is NaN -> mean(7, 8) = 7.5
    data = np.arange(40.0).reshape(1, 40)
    data[0, 9] = np.nan
    _, diff, _ = _bare_dataset(1, 40).subtract_groundstate(
        data, sync_value=10, gs_method="bunch-average", gs_value=3
    )
    assert diff[0, 20] == 20 - 7.5


def test_orbital_average_groundstate_ignores_nan_bunches():
    # 5 orbitals x 4 bunches, value = 10*orbital + bunch; sync at orbital 3 bunch 0,
    # ground state from orbitals 1 and 2. Orbital 1 bunch 2 is NaN, so the ground
    # state of bunch position 2 is orbital 2 alone (22) instead of NaN.
    data = (10.0 * np.arange(5)[:, None] + np.arange(4)[None, :]).reshape(1, 20)
    data[0, 1 * 4 + 2] = np.nan
    _, diff, _ = _bare_dataset(5, 4).subtract_groundstate(
        data, sync_value=12, gs_method="orbital-average", gs_value=2
    )
    assert diff[0, 4 * 4 + 2] == 42 - 22
    assert diff[0, 4 * 4 + 1] == 41 - 16  # bunch position 1: mean of 11 and 21


def test_binning_averages_the_finite_bunches_of_each_bin():
    # sync 0, 5 bunches per bin: bin 1 = bunches 0-4 (bunch 2 NaN), bin 2 = bunches 5-9 (all NaN)
    data = np.arange(10.0).reshape(1, 10)
    data[0, 2] = np.nan
    data[0, 5:] = np.nan
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an all-NaN bin is normal (padded scan end): no warning
        b_data, b_diff, t_axis, _ = _bare_dataset(1, 10).apply_binning(
            data, data, np.arange(10.0), 0, method="Linear", lin_num=5
        )
    np.testing.assert_array_equal(b_data, [[(0 + 1 + 3 + 4) / 4, np.nan]])
    np.testing.assert_array_equal(b_diff, b_data)
    np.testing.assert_allclose(t_axis, [2.0, 7.0])


def test_kinetics_averages_the_finite_energy_rows_of_the_roi():
    dset = _bare_dataset(1, 3)
    dset.energy = np.array([7.10, 7.11, 7.12, 7.50])  # the last row lies outside the ROI
    avg = np.array([[1.0, 2.0, np.nan], [3.0, np.nan, np.nan], [5.0, 6.0, np.nan], [99.0, 99.0, 99.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an all-NaN time bin (padded scan end) is normal: no warning
        result = dset.extract_single_kinetics(avg, np.arange(3.0), 7.11, 0.015, "ROI1")
    np.testing.assert_array_equal(result["profile"][1], [3.0, 4.0, np.nan])


def test_binned_bunch_count_matches_the_bunches_averaged():
    # same layout as the binning test above: bin 1 has 4 finite bunches, bin 2 none
    data = np.arange(10.0).reshape(1, 10)
    data[0, 2] = np.nan
    data[0, 5:] = np.nan
    count = _bare_dataset(1, 10).count_binned_bunches(data, 0, method="Linear", lin_num=5)
    np.testing.assert_array_equal(count, [[4, 0]])


def test_resolve_groundstate_reports_the_clamped_window():
    dset = _bare_dataset(5, 4)
    assert dset.resolve_groundstate(sync_value=10, gs_method="bunch-average", gs_value=3) == (10, 3)
    assert dset.resolve_groundstate(sync_value=10, gs_method="bunch-average", gs_value=30) == (10, 10)
    assert dset.resolve_groundstate(sync_value=10, gs_method="orbital-average", gs_value=30) == (10, 2)
    assert dset.resolve_groundstate("time", 6.5, "bunch-average", 3) == (6, 3)  # delta_t_s = 1


def test_manager_records_what_went_into_the_average(tmp_path):
    from trxasviewer import __version__
    from trxasviewer.core.dataset import TrXASDatasetManager

    # three EXAFS scans (the last one aborted after 6 of 10 rows), one scan of
    # another type and one missing file
    exafs = [tmp_path / f"setup-full-0000{n}" for n in (1, 2, 3)]
    for seed, (f, num_rows) in enumerate(zip(exafs, (10, 10, 6))):
        _write_exafs_scan(f, num_rows, seed=seed)
    laserd = tmp_path / "setup-full-00004"
    _write_laserd_scan(laserd, 4)
    missing = tmp_path / "setup-full-00005"
    rois = {"ROI1": {"center_energy": 7.05, "delta_energy": 0.02, "enabled": True, "label": "ROI1"}}
    kwargs = {
        "target": "normalized-GS",
        "preprocessing_kwargs": {"outlier_method": "ScaledMedianAbsoluteDeviation", "outlier_threshold": 1.5},
        "norm_kwargs": {**_NORM, "gs_value": 30},  # only 8 bunches precede the sync
        "binning_kwargs": {"method": "Linear", "lin_num": 3},
        "kinetics_kwargs": rois,
    }
    singles = [TrXASDataset(f).get_energy_vs_time(**kwargs) for f in exafs]

    manager = TrXASDatasetManager()
    manager.update_flist([*exafs, laserd, missing])
    avg = manager.get_energy_vs_time(**kwargs)

    prov = avg["provenance"]
    assert prov["version"] == __version__
    assert prov["files_used"] == [str(f) for f in exafs]
    assert prov["files_skipped"] == [str(laserd), str(missing)]
    assert prov["skip_reasons"] == ["LASERD scan in a EXAFS average", "failed to load"]
    assert len(avg["flist"]) == 5  # the request, including what was skipped
    np.testing.assert_array_equal(prov["sync_index"], [8, 8, 8])
    np.testing.assert_array_equal(prov["gs_value"], [8, 8, 8])  # as used, not as requested
    np.testing.assert_array_equal(prov["num_outliers"], [s["provenance"]["num_outliers"] for s in singles])
    assert prov["num_outliers"].min() > 0
    assert "outlier_fill" in prov

    sig = avg["signals"]["avg"]
    assert sig["n_scans"].shape == sig["diff"].shape
    assert (sig["n_scans"][:6] == 3).all() and (sig["n_scans"][6:] == 2).all()
    # 15 finite bunches per scan (the 16th is the dropped, NaN-padded one), 3 per bin
    np.testing.assert_array_equal(singles[0]["n_bunches"][0], [2, 3, 3, 3, 3, 1])
    np.testing.assert_array_equal(sig["n_bunches"][0], 3 * singles[0]["n_bunches"][0])
    np.testing.assert_array_equal(sig["n_bunches"][9], 2 * singles[0]["n_bunches"][0])
    np.testing.assert_array_equal(sig["kinetics"]["ROI1"]["n_scans"], np.full(6, 3))
    assert avg["n_scans"] is sig["n_scans"] and avg["n_bunches"] is sig["n_bunches"]


def test_raw_average_claims_no_processing(tmp_path):
    from trxasviewer.core.dataset import TrXASDatasetManager

    files = [tmp_path / "setup-full-00001", tmp_path / "setup-full-00002"]
    for seed, f in enumerate(files):
        _write_laserd_scan(f, 4, seed=seed)
    manager = TrXASDatasetManager()
    manager.update_flist(list(files))
    avg = manager.get_energy_vs_time(
        target="raw", preprocessing_kwargs={"outlier_method": "StandardDeviation", "outlier_threshold": 1.0}
    )

    prov = avg["provenance"]
    assert prov["files_used"] == [str(f) for f in files] and prov["files_skipped"] == []
    for key in ("num_outliers", "sync_index", "normalization", "outlier_fill"):
        assert key not in prov
    assert avg["n_bunches"] is None  # nothing was binned
    # the 8th bunch is the dropped, NaN-padded one
    np.testing.assert_array_equal(avg["n_scans"], np.tile([2] * 7 + [0], (4, 1)))


def test_kinetics_error_bar_counts_the_scans_present_at_each_point():
    from trxasviewer.core.dataset import safe_mean

    t = np.arange(4.0)
    values = np.array([
        [1.0, 2.0, 5.0, np.nan],
        [3.0, 4.0, np.nan, np.nan],
        [5.0, np.nan, np.nan, np.nan],
        [7.0, np.nan, np.nan, np.nan],
    ])
    profile, err_vs_num = safe_mean([np.stack([t, v]) for v in values], compute_kinetics_errorbar=True)

    np.testing.assert_allclose(profile[1, :3], [4.0, 3.0, 5.0])
    # point 0: four scans; point 1: two; point 2: one scan, point 3: none -> no estimate
    np.testing.assert_allclose(profile[2, :2], [np.std([1, 3, 5, 7]) / 2, np.std([2, 4]) / np.sqrt(2)])
    assert np.isnan(profile[2, 2:]).all()
    # error vs number of scans: the missing values are left out, not counted as zeros
    np.testing.assert_allclose(err_vs_num, [[2, np.mean([1 / np.sqrt(2)] * 2)],
                                            [3, np.mean([np.std([1, 3, 5]) / np.sqrt(3), 1 / np.sqrt(2)])]])


def test_manager_takes_the_row_axis_from_the_longest_scan(tmp_path):
    from trxasviewer.core.dataset import TrXASDatasetManager

    files = [tmp_path / "setup-full-00001", tmp_path / "setup-full-00002"]
    for seed, (f, num_rows) in enumerate(zip(files, (6, 10))):  # the first scan was aborted
        _write_exafs_scan(f, num_rows, seed=seed)
    manager = TrXASDatasetManager()
    manager.update_flist(list(files))
    avg = manager.get_energy_vs_time(target="normalized-GS", norm_kwargs=_NORM, binning_kwargs=_BINNING)

    assert avg["diff"].shape[0] == 10
    np.testing.assert_allclose(avg["x_axis"]["value"], np.linspace(7.0, 7.1, 10), atol=1e-4)
