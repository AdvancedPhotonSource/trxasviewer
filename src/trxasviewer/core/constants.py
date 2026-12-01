# Copyright © UChicago Argonne LLC
# See LICENSE file for details
# Map from time unit label to scale factor (relative to seconds)
TIME_SCALES = {"ns": 1e-9, "µs": 1e-6, "ms": 1e-3, "s": 1}

# Inverse map: scale factor → time unit label
SCALE_TO_TIME = {v: k for k, v in TIME_SCALES.items()}

# --- Detector-channel → signal handling -------------------------------------
# Raw files always carry three channels: ch0 is the background (ring current /
# ion chamber), ch1 and ch2 are two sample-signal DAQs (e.g. HERFD and total
# fluorescence yield).  A "signal" is one background-normalized combination of
# the sample channels; ``signal_method`` selects which signals are computed.
SIGNAL_METHODS = {
    "averaged": ("avg",),               # historical behaviour: (ch1 + ch2) / (2 ch0)
    "separated": ("ch1", "ch2"),        # ch1/ch0 and ch2/ch0 side by side (different kinds of signal)
}
RAW_SIGNAL_KEYS = ("ch0", "ch1", "ch2")

# Human-readable label of each signal key for each processing target.
SIGNAL_LABELS = {
    "raw": {"ch0": "ch0 (background)", "ch1": "ch1", "ch2": "ch2"},
    "normalized": {"ch1": "ch1/ch0", "ch2": "ch2/ch0", "avg": "(ch1+ch2)/2ch0"},
    "normalized-GS": {
        "ch1": "ch1(ES-GS)/ch0",
        "ch2": "ch2(ES-GS)/ch0",
        "avg": "(ch1+ch2)(ES-GS)/2ch0",
    },
}


def signal_long_label(target, key):
    """Return the display label of signal ``key`` for processing ``target``."""
    return SIGNAL_LABELS.get(target, {}).get(key, key)


# Concise form for axes and legends, where the processing level is already
# implied by the result's target (shown in the target combo): just the channel.
SIGNAL_SHORT_LABELS = {"ch0": "ch0", "ch1": "ch1", "ch2": "ch2", "avg": "avg"}


def signal_short_label(key):
    """Return the concise label of signal ``key`` (e.g. ``"ch1"``), used on
    axes and in legends when several signals are overlaid."""
    return SIGNAL_SHORT_LABELS.get(key, key)


# Default outlier-rejection threshold, in standard deviations, for each
# ``outlier_method`` of :func:`~trxasviewer.core.utilities.remove_outlier`.
OUTLIER_THRESHOLD_DEFAULTS = {
    "ScaledMedianAbsoluteDeviation": 3.5,
    "StandardDeviation": 3.0,
}

# Fixed steps of the pipeline that no setting describes.  The ones that applied
# are saved with the averaged results (``results["provenance"]``), next to the
# settings that were chosen.
PROCESSING_NOTES = {
    "averaging": "NaN-aware mean over scans; within a scan, a time bin is the mean of its finite bunches",
    "normalization": "sample channel(s) divided by ch0 averaged over all orbitals at the same bunch position",
    "outlier_detection": "ch0, row by row: deviation from the row median above outlier_threshold sigma",
    "outlier_fill": "all channels: linear interpolation between the nearest good bunches of the same row",
}
