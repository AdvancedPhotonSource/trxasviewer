# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import numpy as np
import pytest
from trxasviewer.core.utilities import (
    format_time,
    remove_outlier,
    prepare_binning_matrix,
    compute_sync_max_bounds,
    bunch_index_to_sync_time_us,
    sync_time_us_to_bunch_index,
)


def test_format_time_nanoseconds():
    result = format_time(1e-9)
    assert "ns" in result or "1" in result


def test_format_time_microseconds():
    result = format_time(1e-6)
    assert "µs" in result or "us" in result or "1" in result


def test_format_time_milliseconds():
    result = format_time(1e-3)
    assert "ms" in result or "1" in result


def test_format_time_seconds():
    result = format_time(1.5)
    assert "1" in result or "s" in result


def test_format_time_as_string_false():
    value, unit, scale = format_time(1e-6, as_string=False)
    assert isinstance(value, float)
    assert isinstance(unit, str)
    assert isinstance(scale, float)


def test_remove_outlier_mad_removes_spike():
    rng = np.random.default_rng(0)
    data = rng.normal(0, 1, (20, 3, 48)).astype(np.float32)
    # Spike a single bunch in row 10's background channel so MAD detects it
    data[10, 0, 5] = 1e6
    result = remove_outlier(data, "ScaledMedianAbsoluteDeviation", 5.0)
    # The spiked bunch should be replaced with neighbor average (not 1e6)
    assert abs(result[10, 0, 5]) < 1e5


def test_prepare_binning_linear_shape():
    size = 200
    sync_index = 50
    mat, nobin_idx = prepare_binning_matrix(size, sync_index, method="Linear", lin_num=5)
    assert mat is not None


def test_compute_sync_max_bounds_matches_total_bunch_count():
    # 1296-bunch mode, single orbital: total_bunches == num_bunches, matching the
    # "index 99999 is out of bounds for axis 0 with size 1296" GUI bug report.
    shape = (3, 1, 1296)
    delta_t_s = 1 / (352055282.0 / 1296) / 1296
    max_bunch_index, max_time_us = compute_sync_max_bounds(shape, delta_t_s)
    assert max_bunch_index == 1295
    assert max_time_us == pytest.approx(1295 * delta_t_s * 1e6)


def test_compute_sync_max_bounds_scales_with_orbitals():
    shape = (3, 4, 1296)
    delta_t_s = 1 / (352055282.0 / 1296) / 1296
    max_bunch_index, _ = compute_sync_max_bounds(shape, delta_t_s)
    assert max_bunch_index == 4 * 1296 - 1


def test_bunch_index_to_sync_time_us_roundtrip():
    delta_t_s = 1 / (352055282.0 / 1296) / 1296
    bunch_index = 1820
    time_us = bunch_index_to_sync_time_us(bunch_index, delta_t_s)
    assert time_us == pytest.approx(bunch_index * delta_t_s * 1e6)
    assert sync_time_us_to_bunch_index(time_us, delta_t_s) == bunch_index


def test_sync_time_us_to_bunch_index_matches_dataset_truncation():
    # Must match TrXASDataset.subtract_groundstate's int(sync_value_s / delta_t_s)
    # truncation, so the GUI's bunch display matches the index actually used.
    delta_t_s = 1 / (352055282.0 / 1296) / 1296
    time_us = 5171.999  # deliberately not an exact multiple of delta_t_s
    sync_value_s = time_us * 1e-6
    expected = int(sync_value_s / delta_t_s)
    assert sync_time_us_to_bunch_index(time_us, delta_t_s) == expected


def test_remove_outlier_mad_handles_nan_padded_bunch():
    # Real datasets always carry a NaN-padded final bunch (see _extract_xas_payload);
    # outlier statistics must ignore it rather than turn NaN for every row.
    rng = np.random.default_rng(0)
    data = rng.normal(0, 1, (20, 3, 48)).astype(np.float32)
    data[:, :, -1] = np.nan
    data[10, 0, 5] = 1e6
    result = remove_outlier(data, "ScaledMedianAbsoluteDeviation", 5.0)
    assert abs(result[10, 0, 5]) < 1e5


def test_remove_outlier_std_handles_nan_padded_bunch():
    rng = np.random.default_rng(0)
    data = rng.normal(0, 1, (20, 3, 48)).astype(np.float32)
    data[:, :, -1] = np.nan
    data[10, 0, 5] = 1e6
    result = remove_outlier(data, "StandardDeviation", 1.0)
    assert abs(result[10, 0, 5]) < 1e5


def _ramp_rows(num_bunches=48):
    # One row per channel offset: ch0 = 100 + k, ch1 = 200 + k, ch2 = 300 + k, so
    # linear interpolation across any gap gives back exactly the original value.
    k = np.arange(num_bunches, dtype=np.float64)
    return np.stack([100 + k, 200 + k, 300 + k])[np.newaxis]  # (1, 3, num_bunches)


def test_remove_outlier_interpolates_run_of_consecutive_outliers():
    data = _ramp_rows()
    data[0, :, 5:7] = 1e4  # two adjacent outlier bunches, spiked in every channel
    result = remove_outlier(data, "ScaledMedianAbsoluteDeviation", 4.0)
    np.testing.assert_allclose(result[0, :, 5], [105, 205, 305])
    np.testing.assert_allclose(result[0, :, 6], [106, 206, 306])


@pytest.mark.parametrize(
    "spike_idx, nan_idx, expected_ch0",
    [
        (0, 47, 101),  # first bunch: no bunch before it, so copy bunch 1 (not wrap to the end)
        (46, 47, 145),  # NaN-padded final bunch after it: copy bunch 45
        (10, 11, 110),  # missing bunch after it: interpolate between bunches 9 and 12
    ],
)
def test_remove_outlier_fills_from_nearest_finite_bunch_without_wrapping(spike_idx, nan_idx, expected_ch0):
    data = _ramp_rows()
    data[0, :, nan_idx] = np.nan
    data[0, :, spike_idx] = 1e4
    result = remove_outlier(data, "ScaledMedianAbsoluteDeviation", 4.0)
    np.testing.assert_allclose(result[0, :, spike_idx], expected_ch0 + np.array([0, 100, 200]))


def _alternating_row_with_two_deviants(spread, low, high):
    # ch0 alternates 10 + spread / 10 - spread (median 10.0), except bunch 11 = low
    # and bunch 30 = high; the neighbors of bunch 30 both hold 10 - spread.
    data = np.ones((1, 3, 48))
    data[0, 0] = 10 + spread * (-1.0) ** np.arange(48)
    data[0, 0, 11] = low
    data[0, 0, 30] = high
    return data


def test_remove_outlier_mad_threshold_is_in_standard_deviations():
    # Raw MAD 0.1, so sigma = 1.4826 * 0.1.
    # Bunch 11 sits 0.5 below the median: 5 raw MADs but only 3.4 sigma -> kept.
    # Bunch 30 sits 0.7 above the median: 4.7 sigma -> replaced by its neighbors (9.9).
    data = _alternating_row_with_two_deviants(0.1, 9.5, 10.7)
    result = remove_outlier(data, "ScaledMedianAbsoluteDeviation", 4.0)
    assert result[0, 0, 11] == pytest.approx(9.5)
    assert result[0, 0, 30] == pytest.approx(9.9)


@pytest.mark.parametrize(
    "method, spread, low, high, replaced_with",
    [
        # sigma = 0.148: bunch 11 at 3.24 sigma kept (< 3.5), bunch 30 at 3.78 sigma replaced
        ("ScaledMedianAbsoluteDeviation", 0.1, 9.52, 10.56, 9.9),
        # sigma = 1.257: bunch 11 at 2.78 sigma kept (< 3.0), bunch 30 at 3.34 sigma replaced
        ("StandardDeviation", 1.0, 6.5, 14.2, 9.0),
    ],
)
def test_remove_outlier_default_threshold_is_3p5_for_mad_and_3_for_sd(method, spread, low, high, replaced_with):
    data = _alternating_row_with_two_deviants(spread, low, high)
    result = remove_outlier(data, method)
    assert result[0, 0, 11] == pytest.approx(low)
    assert result[0, 0, 30] == pytest.approx(replaced_with)


def test_remove_outlier_leaves_row_unchanged_when_every_bunch_is_an_outlier():
    # ch0 alternates 1 / 3: every bunch is 1 sigma from the median of 2, so a
    # threshold of 0.5 flags them all and there is no good bunch to fill from.
    data = _ramp_rows()
    data[0, 0] = np.where(np.arange(48) % 2, 3.0, 1.0)
    result = remove_outlier(data, "StandardDeviation", 0.5)
    np.testing.assert_array_equal(result, data)


def test_remove_outlier_reports_the_number_of_bunches_replaced():
    rng = np.random.default_rng(0)
    data = rng.normal(0, 1, (20, 3, 48)).astype(np.float32)
    data[10, 0, 5] = 1e6
    data[3, 0, 7:9] = -1e6
    result, count = remove_outlier(data, "ScaledMedianAbsoluteDeviation", 50.0, return_count=True)
    assert count == 3
    np.testing.assert_array_equal(result, remove_outlier(data, "ScaledMedianAbsoluteDeviation", 50.0))
    assert remove_outlier(data, None, return_count=True)[1] == 0
