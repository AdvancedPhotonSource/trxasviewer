# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import warnings
import logging

import numpy as np

from .constants import SIGNAL_METHODS
from .utilities import remove_outlier


logger = logging.getLogger(__name__)


def pad_last_dim(data, target_size):
    """Pad the last dimension of a 3D array with NaN to reach target_size.

    Args:
        data: Input array of shape ``(a, b, n)`` where ``n <= target_size``.
        target_size: Desired size of the last dimension.

    Returns:
        Array of shape ``(a, b, target_size)``.
        If ``n == target_size``, returns the input array unchanged.
    """
    if data.shape[2] >= target_size:
        return data
    padded = np.full((*data.shape[:2], target_size), np.nan, dtype=data.dtype)
    padded[:, :, : data.shape[2]] = data
    return padded


def compute_background_factor(xas_data_3d, shape, num_rows):
    """Per-bunch normalization factor derived from the background channel (ch0).

    ch0 is averaged over all orbitals, giving one factor per bunch position in
    the orbit, which is then tiled cyclically over every orbital.

    Args:
        xas_data_3d: Shape ``(num_rows, num_channel, total_bunches)`` array.
        shape: ``(num_channel, num_orbital, num_bunch)`` tuple from the file header.
        num_rows: Number of energy/delay rows.

    Returns:
        Tuple ``(xas_data_3d, factor)`` where xas_data_3d is NaN-padded to a whole
        number of orbitals and factor has shape ``(num_rows, total_bunches)``.
    """
    num_channel, num_orbital, num_bunch = shape
    shape_4d = (num_rows, num_channel, num_orbital, num_bunch)

    # pad with nan if needed, so that we can reshape to 4d for easier processing;
    xas_data_3d = pad_last_dim(xas_data_3d, num_orbital * num_bunch)
    xas_data_4d = xas_data_3d.reshape(shape_4d)

    # ch0 is background; ch1 and ch2 are signals
    orbital_mean_ch0 = np.nanmean(xas_data_4d[:, 0], axis=1)  # rows x [orbital] x bunch
    cycle_indices = np.arange(xas_data_3d.shape[2]) % num_bunch
    return xas_data_3d, orbital_mean_ch0[:, cycle_indices]


def normalize_signals(xas_data_3d, shape, num_rows, signals=("avg",)):
    """Normalize the requested sample-channel signals by the background factor.

    Signal keys (see :data:`~trxasviewer.core.constants.SIGNAL_METHODS`):

    * ``"avg"`` — ``(ch1 + ch2) / (2 ch0)``, the historical single signal
    * ``"ch1"`` — ``ch1 / ch0``
    * ``"ch2"`` — ``ch2 / ch0``

    Args:
        xas_data_3d: Shape ``(num_rows, num_channel, total_bunches)`` float32 array.
        shape: ``(num_channel, num_orbital, num_bunch)`` tuple from the file header.
        num_rows: Number of energy/delay rows.
        signals: Iterable of signal keys to compute.

    Returns:
        Dict mapping each requested key to a ``(num_rows, total_bunches)`` array,
        in the order the keys were given.
    """
    xas_data_3d, factor = compute_background_factor(xas_data_3d, shape, num_rows)
    norm = {}
    for key in signals:
        if key == "avg":
            # Suppress numpy RuntimeWarning: NaN-padded bunches from incomplete
            # acquisitions produce all-NaN slices, which nanmean handles correctly
            # by returning NaN.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                numerator = np.nanmean(xas_data_3d[:, 1:3], axis=1)
        elif key == "ch1":
            numerator = xas_data_3d[:, 1]
        elif key == "ch2":
            numerator = xas_data_3d[:, 2]
        else:
            raise ValueError(f"Unknown signal key: {key!r}")
        norm[key] = numerator / factor
    return norm


def normalize_by_orbitalmean_and_background(xas_data_3d, shape, num_rows):
    """Normalize the averaged sample signal by the per-orbital background mean.

    Background channel (ch0) is averaged over each orbital to obtain a per-bunch
    normalization factor. The mean of the signal channels (ch1, ch2) is divided
    by this factor. Equivalent to ``normalize_signals(..., ("avg",))["avg"]``.

    Args:
        xas_data_3d: Shape ``(num_rows, num_channel, total_bunches)`` float32 array.
        shape: ``(num_channel, num_orbital, num_bunch)`` tuple from the file header.
        num_rows: Number of energy/delay rows.

    Returns:
        norm_data: Shape ``(num_rows, total_bunches)`` normalized float32 array.
    """
    return normalize_signals(xas_data_3d, shape, num_rows, ("avg",))["avg"]


def preprocess_xas_data(xas_data_3d, shape, num_rows, signal_method="averaged", return_outlier_count=False,
                        **outlier_kwargs):
    """Remove outliers from the background channel and normalize XAS data.

    Args:
        xas_data_3d: Shape ``(num_rows, num_channel, total_bunches)`` float32 array.
        shape: ``(num_channel, num_orbital, num_bunch)`` tuple from the file header.
        num_rows: Number of energy/delay rows.
        signal_method: ``"averaged"`` (one signal, ``(ch1+ch2)/2ch0``) or
            ``"separated"`` (``ch1/ch0`` and ``ch2/ch0`` only; the two DAQs
            record different kinds of signal, so no average is formed).
        return_outlier_count: If True, append the number of outlier bunches
            detected to the returned tuple.
        **outlier_kwargs: Forwarded to :func:`remove_outlier`
            (``outlier_method``, ``outlier_threshold``).

    Returns:
        Tuple of (xas_data_corrected, norm_signals).  xas_data_corrected has the
        same shape as the input with outlier bunches replaced; norm_signals is a
        dict mapping signal key to a ``(num_rows, total_bunches)`` array (see
        :func:`normalize_signals`).  With ``return_outlier_count`` the tuple is
        (xas_data_corrected, norm_signals, num_outliers).
    """
    try:
        signal_keys = SIGNAL_METHODS[signal_method]
    except KeyError:
        raise ValueError(
            f"Unknown signal_method {signal_method!r}; expected one of {tuple(SIGNAL_METHODS)}"
        ) from None
    xas_data_3d, num_outliers = remove_outlier(xas_data_3d, return_count=True, **outlier_kwargs)
    norm_signals = normalize_signals(xas_data_3d, shape, num_rows, signal_keys)
    if return_outlier_count:
        return xas_data_3d, norm_signals, num_outliers
    return xas_data_3d, norm_signals
