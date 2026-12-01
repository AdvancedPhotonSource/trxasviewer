# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import numpy as np
import pytest
from trxasviewer.core.array_ops import (
    pad_last_dim, normalize_by_orbitalmean_and_background, normalize_signals, preprocess_xas_data,
)
from trxasviewer.core.utilities import construct_transform_mat


def test_pad_last_dim_already_correct_size():
    data = np.ones((5, 3, 10))
    result = pad_last_dim(data, 10)
    assert result.shape == (5, 3, 10)
    assert not np.any(np.isnan(result))


def test_pad_last_dim_pads_with_nan():
    data = np.ones((5, 3, 8))
    result = pad_last_dim(data, 10)
    assert result.shape == (5, 3, 10)
    assert np.all(np.isnan(result[:, :, 8:]))
    assert not np.any(np.isnan(result[:, :, :8]))


def test_construct_transform_mat_basic():
    idx_mask = np.array([1, 1, 2, 2, 3])
    weights = np.ones(5)
    mat = construct_transform_mat(idx_mask, weights)
    # mat shape is (num_ins=5, num_outs=max_idx+1=4)
    assert mat.shape[0] == 5  # rows = num inputs
    assert mat.shape[1] == 4  # cols = num outputs (max_idx + 1)


def test_preprocess_no_outlier(synthetic_xas_3d, synthetic_shape):
    xas, norm = preprocess_xas_data(synthetic_xas_3d, synthetic_shape, synthetic_xas_3d.shape[0], outlier_method=None)
    assert xas.shape == synthetic_xas_3d.shape
    assert list(norm) == ["avg"]  # default signal_method="averaged"
    assert norm["avg"].shape == (synthetic_xas_3d.shape[0], synthetic_xas_3d.shape[2])


def test_preprocess_separated_returns_each_channel_without_average(synthetic_xas_3d, synthetic_shape):
    _, norm = preprocess_xas_data(synthetic_xas_3d, synthetic_shape, synthetic_xas_3d.shape[0],
                                  signal_method="separated", outlier_method=None)
    assert list(norm) == ["ch1", "ch2"]  # different kinds of signal: no (ch1+ch2)/2ch0
    for arr in norm.values():
        assert arr.shape == (synthetic_xas_3d.shape[0], synthetic_xas_3d.shape[2])


def test_preprocess_rejects_unknown_signal_method(synthetic_xas_3d, synthetic_shape):
    with pytest.raises(ValueError, match="signal_method"):
        preprocess_xas_data(synthetic_xas_3d, synthetic_shape, synthetic_xas_3d.shape[0],
                            signal_method="sum", outlier_method=None)


def test_normalize_signals_match_hand_computation(synthetic_xas_3d, synthetic_shape):
    """ch1/ch0 and ch2/ch0 use the same per-bunch ch0 factor as the averaged
    signal, so their mean reproduces the historical (ch1+ch2)/2ch0 result."""
    num_rows = synthetic_xas_3d.shape[0]
    num_ch, num_orb, num_bunch = synthetic_shape
    sep = normalize_signals(synthetic_xas_3d, synthetic_shape, num_rows, ("ch1", "ch2", "avg"))
    legacy = normalize_by_orbitalmean_and_background(synthetic_xas_3d, synthetic_shape, num_rows)
    np.testing.assert_array_equal(sep["avg"], legacy)
    np.testing.assert_allclose((sep["ch1"] + sep["ch2"]) / 2, sep["avg"], rtol=1e-5)

    ch0_per_bunch = synthetic_xas_3d[:, 0].reshape(num_rows, num_orb, num_bunch).mean(axis=1)
    factor = np.tile(ch0_per_bunch, (1, num_orb))
    np.testing.assert_allclose(sep["ch1"], synthetic_xas_3d[:, 1] / factor, rtol=1e-5)
    np.testing.assert_allclose(sep["ch2"], synthetic_xas_3d[:, 2] / factor, rtol=1e-5)


def test_preprocess_with_outlier_mad(synthetic_xas_3d, synthetic_shape):
    # Inject a known outlier in ch0
    data = synthetic_xas_3d.copy()
    data[5, 0, :] = 1e6  # extreme outlier in background channel
    xas, norm = preprocess_xas_data(data, synthetic_shape, data.shape[0],
                                     outlier_method="ScaledMedianAbsoluteDeviation", outlier_threshold=5.0)
    assert xas.shape == data.shape
