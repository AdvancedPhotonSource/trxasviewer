# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import re
import time
from functools import lru_cache
from pathlib import Path
import numpy as np
import logging
import datetime
import traceback
import warnings
from .utilities import prepare_binning_matrix
from .array_ops import preprocess_xas_data, pad_last_dim
from .constants import PROCESSING_NOTES, RAW_SIGNAL_KEYS, signal_long_label, signal_short_label
from .file_io import _statx_get_size, is_recently_modified


logger = logging.getLogger(__name__)

TRXAS_PATTERN = re.compile(r"c(\d+)o(\d+)b(\d+)")
P0 = 352055282.000000 / 1296  # RF frequency in Hz / number of bucket
# Each orbital has 1296 bunket, so the maximum bunch mode can be 1296
# at the APS, the RF frequency can be read from
# caget A014-IETS:BTC:CFG:SRNomFreqM -f8 -a
# A014-IETS:BTC:CFG:SRNomFreqM   2025-11-11 13:15:24.536419 352055282.00000000


CACHE_PATH = "trxasviewer_cache"


def get_scan_type_from_header(header_line):
    """
    Determines the scan type from a header line.

    - If the header contains "Energy", returns "exafs".
    - If the header contains "laserd", returns "laserd".
    - Otherwise, returns "invalid".
    """
    header = header_line[3:128]
    if re.match(r".* Energy ", header):
        return "EXAFS"
    elif re.match(r".* laserd ", header) or re.match(r".* dutd ", header):
        return "LASERD"
    else:
        return "INVALID"


def _parse_header_line(header_line: str, is_double: bool = False):
    """Pure: parse an ``#L`` header line into dataset metadata.

    Parameters
    ----------
    header_line : str
        The raw ``#L ...`` header line (including the ``#L`` prefix).
    is_double : bool
        Whether the file uses double-length acquisition mode.

    Returns
    -------
    dset_type : str
        ``"EXAFS"`` or ``"LASERD"``.
    shape : list of int
        ``[num_channels, num_orbitals, num_bunches]``.
    labels : list of str
        Column labels with XAS payload columns removed.
    labels_mask : numpy.ndarray
        Boolean mask — ``True`` for metadata columns, ``False`` for XAS columns.
    is_double : bool
        Echoes back the ``is_double`` argument (for caller convenience).
    """
    dset_type = get_scan_type_from_header(header_line)

    header = header_line[3:].strip()
    labels = header.split()
    if dset_type == "LASERD" and "dutd" in labels:
        index = labels.index("dutd")
        labels[index] = "laserd"

    labels_mask = np.ones(len(labels), dtype=bool)
    record = []
    matches = [TRXAS_PATTERN.match(col) for col in labels]
    for index, match in enumerate(matches):
        if match:
            labels_mask[index] = False
            record.append(tuple(map(int, match.groups())))
    labels = [labels[n] for n in range(len(labels)) if labels_mask[n]]

    record = np.array(record)
    c_min, o_min, b_min = record.min(axis=0)
    c_max, o_max, b_max = record.max(axis=0)

    if c_min != 0 or o_min != 0 or b_min != 0:
        raise ValueError(f"Column indices must start at 0; got c_min={c_min}, o_min={o_min}, b_min={b_min}")
    shape = [c_max + 1, o_max + 1, b_max + 1]  # channel, orbital, bunch
    return dset_type, shape, labels, labels_mask, is_double


@lru_cache(maxsize=128)
def parse_header(fname):
    """
    Processes a header line to determine the dataset type and extract relevant metadata.

    This function extracts the dataset type (either "Energy" or "laserd") from the header line,
    parses labels, and computes indexing information for a structured dataset.

    Parameters
    ----------
    fname : path-like
        Path to the data file. The ``#L`` header line and optional
        ``doublelength`` marker are read from this file.

    Returns
    -------
    dset_type : str
        The dataset type, either "EXAFS" or "LASERD".
    shape : tuple of int
        The shape of the dataset inferred from parsed indices, given as (channels, orbitals, bunches).
    labels : list of str
        The cleaned column labels after processing.
    labels_mask : numpy.ndarray
        A boolean array indicating which labels are retained (`True`) and which are removed (`False`).
    is_double_length : bool
        Whether the file uses double-length acquisition mode.

    Raises
    ------
    ValueError
        If the dataset type cannot be determined from the header.
    """
    is_double_length = False
    with open(fname, "r") as f:
        for line in f:
            if "acquisition.message1 = doublelength" in line:
                # this line is always ahead of the header line
                is_double_length = True
            if line.startswith("#L "):  # Header line
                header_line = line
                break

    return _parse_header_line(header_line, is_double=is_double_length)


def _standard_error(values):
    """Standard error of the mean along axis 0, over the non-NaN entries of each point.

    A point with fewer than two values has no error estimate and is NaN.
    """
    count = np.sum(~np.isnan(values), axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # a point that is NaN in every scan
        std = np.nanstd(values, axis=0)
    return np.where(count > 1, std / np.sqrt(np.maximum(count, 1)), np.nan)


def safe_mean(data_list, compute_kinetics_errorbar=False):
    """Compute the element-wise mean of a list of arrays, ignoring None entries.

    Args:
        data_list: List of numpy arrays of identical shape, or None placeholders.
        compute_kinetics_errorbar: If True, ``data_list`` holds kinetics profiles
            (rows: time, value); the standard error of the value across the list
            is appended as a third row, and the mean error bar as a function of
            the number of profiles averaged is returned as well. Default False.

    Returns:
        Mean array if compute_kinetics_errorbar is False; tuple
        ``(profile_with_error_row, error_vs_num)`` otherwise.
        Returns None if data_list is empty or contains only None entries.
    """
    if any(item is None for item in data_list):
        return None

    num_dsets = len(data_list)
    if num_dsets == 0:
        return None

    shapes = np.array([d.shape for d in data_list])
    max_shape = np.max(shapes, axis=0)
    max_time_steps = max(shapes[:, 0])

    data_full = np.full((num_dsets, max_time_steps, max_shape[1]), np.nan)

    # Fill the array with valid data
    for i, d in enumerate(data_list):
        valid_rows, valid_cols = d.shape
        # Only fill valid regions
        data_full[i, :valid_rows, :valid_cols] = d

    data_sum = np.nansum(data_full, axis=0)
    data_count = np.nansum(~np.isnan(data_full), axis=0)
    data_count = np.clip(data_count, 1, None)
    data_avg = data_sum / data_count

    if not compute_kinetics_errorbar:
        return data_avg
    else:
        nan_row = np.full(data_avg.shape[1], np.nan)
        if num_dsets < 2:
            return np.vstack([data_avg, nan_row]), None
        # The error bar is the standard error of the mean. Each time point counts
        # the scans that have a value there, which is fewer than num_dsets where
        # a scan was aborted or a bin is empty.
        data_avg = np.vstack((data_avg[0], data_avg[1], _standard_error(data_full[:, 1])))

        # compute errorbar as function of num_dsets
        data_err_num = []
        for n in range(2, num_dsets):
            error_t = _standard_error(data_full[:n, 1])
            if np.isfinite(error_t).any():
                data_err_num.append((n, np.nanmean(error_t)))
        data_err_num = np.array(data_err_num)
        if data_err_num.size == 0:  # fewer than 3 datasets: no error-vs-N curve
            return data_avg, None
        return data_avg, data_err_num


def _sum_padded(arrays):
    """Element-wise integer sum of arrays whose shapes may differ.

    The arrays are aligned at the origin, as in :func:`safe_mean`; positions an
    array does not cover add nothing.
    """
    total = np.zeros(np.max([a.shape for a in arrays], axis=0), dtype=np.int64)
    for a in arrays:
        total[tuple(slice(0, n) for n in a.shape)] += a
    return total


def select_signal(results, key):
    """Return a copy of ``results`` whose top-level arrays mirror signal ``key``.

    Results produced by :meth:`TrXASDataset.get_energy_vs_time` carry every
    processed signal under ``results["signals"]`` and mirror one of them
    (``results["primary_signal"]``) at the top level ``data``/``diff``/``kinetics``
    keys (and the ``n_scans``/``n_bunches`` counts), which is what saving,
    plotting and the kinetic modeler consume.  This re-points that mirror at
    another signal without reprocessing.

    When more than one signal is present the ``label`` is suffixed with the key
    (e.g. ``result_setup-full-00178_ch1``) so saves and modeler entries of
    different signals do not collide.

    Args:
        results: Results dict (single dataset or manager-averaged).
        key: Signal key, e.g. ``"ch1"``, ``"ch2"``, ``"avg"`` or ``"ch0"``.

    Returns:
        A shallow copy of ``results``; returned unchanged if it carries no
        ``signals`` or ``key`` is not one of them.
    """
    signals = results.get("signals") if isinstance(results, dict) else None
    if not signals or key not in signals:
        return results
    out = dict(results)
    sig = signals[key]
    out["data"] = sig["data"]
    out["diff"] = sig["diff"]
    out["kinetics"] = sig["kinetics"]
    out["n_scans"] = sig.get("n_scans")
    out["n_bunches"] = sig.get("n_bunches")
    out["primary_signal"] = key
    if len(signals) > 1 and isinstance(results.get("label"), str):
        out["label"] = f"{results['label']}_{key}"
    return out


class TrXASDatasetManager:
    """Aggregate multiple TrXASDataset files and compute their average."""

    def __init__(self):
        self.flist = []
        self.label = None

    def update_flist(self, flist):
        """Set the list of files to process and generate a result label.

        Args:
            flist: List of path-like objects pointing to raw scan files.
        """
        self.flist = flist
        if len(flist) == 1:
            self.label = f"result_{Path(flist[0]).name}"
        else:
            flist.sort()
            self.label = f"result_{Path(flist[0]).name}-{Path(flist[-1]).name[-5:]}"

    def get_energy_vs_time(self, progress=None, cache_folder=None, **kwargs):
        """Load, process, and average all datasets in the file list.

        Args:
            progress: Optional callable accepting an int (0–100) for progress updates
                (typically a Qt signal).
            cache_folder: If provided, load from / save to NPZ cache files at this path.
            **kwargs: Forwarded to :meth:`TrXASDataset.get_energy_vs_time`
                (``channel``, ``target``, ``preprocessing_kwargs``, ``norm_kwargs``,
                ``binning_kwargs``, ``kinetics_kwargs``).

        Returns:
            Averaged results dict, or ``None`` if no files could be loaded.  On
            top of the single-dataset keys it records what went into the average:
            ``n_scans`` (per signal, mirrored at the top level, and per kinetics
            ROI) is the number of scans with a value at each averaged point,
            ``n_bunches`` the bunch readings of all those scans, and
            ``provenance`` lists the software version, the files used and
            skipped, and the per-file values of
            :meth:`TrXASDataset.compile_results` as arrays aligned with
            ``files_used``.  ``flist`` remains the list of files *requested*.
        """
        if len(self.flist) == 0:
            return None, None, None
        # signal key -> {"data": [...], "diff": [...], "n_bunches": [...], "kinetics": {roi: [...]}}
        per_signal = {}
        dset_type = None
        good_results = None
        x_axis = None
        files_used, file_provenance, files_skipped, skip_reasons = [], [], [], []
        # Load datasets
        for n, fname in enumerate(self.flist):
            if progress is not None:
                progress.emit(int(100 * (n + 1) / len(self.flist)))
            dset = create_trxas_dataset(fname, cache_folder=cache_folder)
            if dset is None:
                logger.error(f"Failed to load dataset from {fname}")
                files_skipped.append(str(fname))
                skip_reasons.append("failed to load")
                continue

            logger.debug(f"{dset.num_rows} rows in {fname}")
            if dset_type is None:
                dset_type = dset.dset_type
            elif dset_type != dset.dset_type:
                logger.warning(f"Skipping {fname}: {dset.dset_type} scan in a {dset_type} average")
                files_skipped.append(str(fname))
                skip_reasons.append(f"{dset.dset_type} scan in a {dset_type} average")
                continue
            results = dset.get_energy_vs_time(**kwargs)
            files_used.append(str(fname))
            file_provenance.append(results["provenance"])
            if good_results is None:
                good_results = results
            # safe_mean pads shorter (aborted) scans to the longest one, so the
            # row axis has to come from that scan, not from the first.
            if x_axis is None or np.size(results["x_axis"]["value"]) > np.size(x_axis["value"]):
                x_axis = results["x_axis"]
            for key, sig in results["signals"].items():
                bucket = per_signal.setdefault(
                    key, {"data": [], "diff": [], "n_bunches": [], "kinetics": {}}
                )
                bucket["data"].append(sig["data"])
                bucket["diff"].append(sig["diff"])
                if sig.get("n_bunches") is not None:
                    bucket["n_bunches"].append(sig["n_bunches"])
                if sig["kinetics"]:
                    for roi, value in sig["kinetics"].items():
                        bucket["kinetics"].setdefault(roi, []).append(value["profile"])

        if good_results is None:
            logger.error(f"Failed to load any dataset from {self.flist}")
            return None

        # Average every signal across files, then mirror the primary one at the top level.
        for key, bucket in per_signal.items():
            sig = good_results["signals"].get(key)
            if sig is None:
                continue
            sig["data"] = safe_mean(bucket["data"])
            sig["diff"] = safe_mean(bucket["diff"])
            # Counts mirror the averaging: safe_mean skips NaN, binning skips non-finite.
            sig["n_scans"] = _sum_padded([~np.isnan(d) for d in bucket["diff"]])
            if bucket["n_bunches"]:
                sig["n_bunches"] = _sum_padded(bucket["n_bunches"])
            for roi, profiles in bucket["kinetics"].items():
                profile, err_profile = safe_mean(profiles, compute_kinetics_errorbar=True)
                sig["kinetics"][roi]["profile"] = {
                    "main": profile,
                    "error": err_profile,
                }
                sig["kinetics"][roi]["n_scans"] = _sum_padded([~np.isnan(p[1]) for p in profiles])
        primary = good_results["signals"][good_results["primary_signal"]]
        good_results["data"] = primary["data"]
        good_results["diff"] = primary["diff"]
        good_results["kinetics"] = primary["kinetics"]
        good_results["n_scans"] = primary["n_scans"]
        good_results["x_axis"] = x_axis
        good_results["n_bunches"] = primary.get("n_bunches")

        from trxasviewer import __version__  # deferred: the package imports this module

        notes = ["averaging"]
        if good_results["target"] != "raw":  # raw channels are neither normalized nor outlier-filtered
            notes.append("normalization")
            if (kwargs.get("preprocessing_kwargs") or {}).get("outlier_method") is not None:
                notes += ["outlier_detection", "outlier_fill"]
        provenance = {
            "software": "trxasviewer",
            "version": __version__,
            "files_used": files_used,
            "files_skipped": files_skipped,
            "skip_reasons": skip_reasons,
            # one entry per file of files_used
            **{key: np.array([p[key] for p in file_provenance]) for key in file_provenance[0]},
            **{step: PROCESSING_NOTES[step] for step in notes},
        }

        good_results.update(
            {
                "flist": self.flist,
                "label": self.label,
                "analysis_type": "normalized-GS",
                "analysis_kwargs": kwargs,
                "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "provenance": provenance,
            }
        )
        return good_results


# @lru_cache(maxsize=512)
def create_trxas_dataset(fname, cache_folder=None):
    """Load a single scan file and return a TrXASDataset, or None on failure.

    Args:
        fname: Path to the raw SPEC-format data file.
        cache_folder: Directory for NPZ cache files. Pass ``None`` to disable caching.

    Returns:
        A :class:`TrXASDataset` instance, or ``None`` if loading fails.
    """
    fname = Path(fname)
    if not fname.exists():
        logger.error(f"check dataset file: {fname}")
        return None
    try:
        return TrXASDataset(fname, cache_folder=cache_folder)
    except Exception as e:
        logger.error(f"Failed to load TrXASDataset from {fname}: {e}")
        traceback.print_exc()
        return None


def create_trxas_cache_from_flist(flist, cache_folder):
    """Pre-compute NPZ caches for a list of scan files.

    Args:
        flist: Iterable of file paths to process.
        cache_folder: Directory where NPZ cache files will be written.
    """
    for fname in flist:
        create_trxas_cache(fname, cache_folder)


def create_trxas_cache(fname, cache_folder, skip_recent=True):
    """Pre-compute the NPZ cache for a single scan file.

    By default skips files that are too recently modified (likely still being written).
    The cache stores the raw 3-channel array (no outlier removal); outlier
    removal is applied in memory on each use.

    Args:
        fname: Path to the raw scan file.
        cache_folder: Directory for the NPZ cache file.
        skip_recent: Skip files modified within the last 45 s. Pass ``False``
            when the caller already knows the file is complete.

    Returns:
        Path to the written cache file, or ``None`` if skipped or failed.
    """
    fname = Path(fname)
    if not fname.exists():
        logger.error(f"check dataset file: {fname}")
        return None
    if skip_recent and is_recently_modified(fname):
        logger.warning(f"{fname} is recently modified, skip caching")
        return None
    try:
        cache_name, cache_exists = TrXASDataset.check_cache(fname, cache_folder)
        if not cache_exists:
            TrXASDataset(fname, cache_folder=cache_folder)
            return cache_name
    except Exception as e:
        logger.error(f"Failed to load TrXASDataset from {fname}: {e}")
        traceback.print_exc()
        return None


def _bin_finite_mean(values, binning_mat):
    """Bin ``values`` (bunches on axis 1) to the mean of each bin's finite bunches.

    Outlier bunches may have been set to NaN; a bin with no finite bunch (e.g. at
    the NaN-padded scan end) is NaN. Column 0 of ``binning_mat`` (excluded
    bunches) is dropped.
    """
    finite = np.isfinite(values)
    with np.errstate(invalid="ignore"):  # 0 / 0 for an all-NaN bin
        return ((np.where(finite, values, 0) @ binning_mat) / (finite.astype(float) @ binning_mat))[:, 1:]


def _bin_finite_count(values, binning_mat):
    """Number of finite bunches of ``values`` in each bin: what :func:`_bin_finite_mean` averaged."""
    membership = binning_mat.astype(bool)  # the weights themselves are 1 / bin size
    return (np.isfinite(values).astype(np.int64) @ membership)[:, 1:]


def _preprocessing_equals(a: dict, b: dict) -> bool:
    """Semantically compare preprocessing kwargs.

    When ``outlier_method`` is ``None`` in both dicts, the threshold value is
    irrelevant (no outlier removal is applied either way).
    """
    if a.get("outlier_method") is None and b.get("outlier_method") is None:
        return True
    return a == b


class TrXASDataset:
    """Load and process a single raw SPEC-format TrXAS scan file.

    Data is read via :func:`numpy.loadtxt`. Preprocessing (outlier removal,
    normalization, ground-state subtraction, binning) is applied on demand.
    Processed data can be cached as an NPZ file for faster subsequent access.
    """

    def __init__(self, fname, cache_folder=None):
        """Initialize from a raw scan file, loading from cache when available.

        Args:
            fname: Path to the raw SPEC-format data file.
            cache_folder: Directory for NPZ cache files. If ``None``, caching is disabled.
        """
        self.fname = Path(fname)
        self.cache_name, cache_exists = self.check_cache(fname, cache_folder)
        # xas_data: raw 3-channel array before outlier removal (float32, cached)
        # xas_data_norm: dict signal-key -> (num_rows, total_bunches) array,
        #   computed on demand from xas_data with the current settings
        self.dset_attributes = [
            "energy",
            "laserd",
            "num_rows",
            "labels",
            "meta_data",
            "dset_type",
            "shape",
            "delta_t_s",
            "xas_data",
            "source_size",
            "is_double",
        ]
        self.curr_preprocessing_kwargs = {"outlier_method": None}
        self.curr_signal_method = "averaged"
        self.xas_data = None
        self.xas_data_norm = None
        if cache_folder is not None and cache_exists:
            self._load_npz(self.cache_name)
        else:
            self.init_from_file(fname, {"outlier_method": None})
            if cache_folder is not None:
                self.save_to_cache()

    @staticmethod
    def check_cache(fname, cache_folder=None):
        """Return the cache file path and whether a fresh cache exists.

        A cache is fresh only if it was built from the raw file at its current
        size, so scans cached mid-acquisition are rebuilt once they grow.

        Args:
            fname: Path to the raw scan file.
            cache_folder: Cache directory. If ``None``, returns ``(None, False)``.

        Returns:
            Tuple ``(cache_path, fresh)`` where cache_path is a Path or None.
        """
        if cache_folder is None:
            return None, False
        fname = Path(fname)
        cache_name = Path(cache_folder) / f"{fname.stem}.npz"
        if not cache_name.exists():
            return cache_name, False
        try:
            with np.load(cache_name, allow_pickle=True) as data:
                # Caches written before source_size was recorded are treated as stale.
                cached_size = int(data["source_size"]) if "source_size" in data.files else -1
            return cache_name, cached_size == _statx_get_size(str(fname))
        except Exception:
            return cache_name, False

    def _load_npz(self, path):
        """Populate dataset attributes from a pre-existing NPZ cache file."""
        data = np.load(path, allow_pickle=True)
        self.dset_attributes = list(data.files)
        for attr in self.dset_attributes:
            setattr(self, attr, data[attr])
        self.dset_type = str(self.dset_type)
        # xas_data loaded; xas_data_norm computed on demand in get_energy_vs_time
        self.xas_data_norm = None
        logger.debug(f"Loaded from cache {path}")

    def save_to_cache(self, fname=None):
        """Save this dataset to an npz cache file.

        Parameters
        ----------
        fname : path-like, optional
            Destination path. Defaults to ``self.cache_name``.
        """
        dest = Path(fname) if fname is not None else self.cache_name
        if dest is None:
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".tmp.npz")
        attrs = {}
        for attr in self.dset_attributes:
            val = getattr(self, attr)
            # Store xas_data as float32 to halve cache size vs float64
            if attr == "xas_data" and isinstance(val, np.ndarray):
                val = val.astype(np.float32)
            attrs[attr] = val
        np.savez(tmp, **attrs)
        tmp.replace(dest)
        logger.debug(f"Cache saved to {dest}")

    @classmethod
    def load_from_cache(cls, fname):
        """Load a dataset from an npz cache file and return a new instance.

        Parameters
        ----------
        fname : path-like
            Path to the ``.npz`` cache file.

        Returns
        -------
        TrXASDataset
        """
        fname = Path(fname)
        obj = cls.__new__(cls)
        obj.fname = fname
        obj.cache_name = fname
        obj.curr_preprocessing_kwargs = {"outlier_method": None}
        obj.curr_signal_method = "averaged"
        obj.xas_data = None
        obj._load_npz(fname)
        return obj

    def _setup_metadata(self, raw_table, labels, labels_mask, dset_type):
        """Populate metadata attributes from the raw data table and header info."""
        self.num_rows = raw_table.shape[0]
        self.labels = labels
        self.dset_type = dset_type
        self.meta_data = raw_table[:, labels_mask[: raw_table.shape[1]]]
        if self.dset_type == "EXAFS":
            self.energy = self.get("Energy")
            self.laserd = 0.0
        elif self.dset_type == "LASERD":
            self.laserd = self.get("laserd") * 1e-9  # convert to seconds
            self.energy = 0.0

    @staticmethod
    def _extract_xas_payload(raw_table, labels_mask, shape):
        """Extract XAS columns, drop the last (potentially incomplete) bunch, and pad."""
        num_channel, num_orbital, num_bunch = shape
        num_row = raw_table.shape[0]
        xas_part = raw_table[:, ~labels_mask[: raw_table.shape[1]]].reshape(num_row, num_channel, -1)
        xas_part = xas_part[:, :, :-1]  # drop last bunch — may be incomplete
        return pad_last_dim(xas_part, num_orbital * num_bunch)

    @staticmethod
    def _split_xas_parts(xas_part, shape, is_double):
        """Return (xas_parts, part_shape, full_shape).

        For double-length mode the interleaved acquisition is de-interleaved into
        two sub-parts; otherwise the data is returned as-is.
        """
        num_channel, num_orbital, num_bunch = shape
        num_row = xas_part.shape[0]
        if not is_double:
            return [xas_part], shape, shape
        xas_part = xas_part.reshape(num_row, num_channel, num_orbital, num_bunch // 2, 2)
        part_0 = xas_part[:, :, :, :, 0].reshape(num_row, num_channel, -1)
        part_1 = xas_part[:, :, :, :, 1].reshape(num_row, num_channel, -1)
        full_shape = np.array([num_channel, num_orbital * 2, num_bunch // 2])
        part_shape = np.array([num_channel, num_orbital, num_bunch // 2])
        return [part_1, part_0], part_shape, full_shape

    @staticmethod
    def _preprocess_and_combine(xas_parts, part_shape, num_rows, preprocessing_kwargs,
                                signal_method="averaged"):
        """Preprocess each part and concatenate along the bunch axis.

        Returns:
            Tuple ``(xas_data, norm_signals, num_outliers)`` where norm_signals is a
            dict mapping signal key to a ``(num_rows, total_bunches)`` array and
            num_outliers the number of outlier bunches replaced.
        """
        raw_parts, norm_parts, outlier_counts = zip(*[
            preprocess_xas_data(part, part_shape, num_rows, signal_method=signal_method,
                                return_outlier_count=True, **preprocessing_kwargs)
            for part in xas_parts
        ])
        num_outliers = sum(outlier_counts)
        if len(raw_parts) == 1:
            return raw_parts[0], norm_parts[0], num_outliers
        norm_signals = {
            key: np.hstack([part[key] for part in norm_parts]) for key in norm_parts[0]
        }
        return np.concatenate(raw_parts, axis=2), norm_signals, num_outliers

    def init_from_file(self, fname, preprocessing_kwargs=None):
        """Parse the raw scan file and run initial preprocessing.

        Args:
            fname: Path to the raw SPEC-format data file.
            preprocessing_kwargs: Forwarded to :func:`preprocess_xas_data`.
        """
        if preprocessing_kwargs is None:
            preprocessing_kwargs = {}

        dset_type, shape, labels, labels_mask, is_double = parse_header(fname)
        if shape[0] != 3:
            raise ValueError(f"Only 3-channel datasets are supported; got {shape[0]} channels in {fname}")

        # Record the size before reading: if the file grows mid-read, the cache
        # is under-sized and gets rebuilt on the next load rather than masking new rows.
        self.source_size = _statx_get_size(str(fname))
        raw_table = np.loadtxt(fname, comments="#", dtype=np.float64, delimiter="\t")
        if raw_table.size == 0:
            raise ValueError(f"No data found in {fname}")
        if raw_table.ndim == 1:
            raw_table = raw_table.reshape(1, -1)

        self._setup_metadata(raw_table, labels, labels_mask, dset_type)

        xas_part = self._extract_xas_payload(raw_table, labels_mask, shape)
        self.is_double = is_double
        xas_parts, part_shape, shape = self._split_xas_parts(xas_part, shape, is_double)
        self.xas_data, self.xas_data_norm, self.num_outliers = self._preprocess_and_combine(
            xas_parts, part_shape, self.num_rows, preprocessing_kwargs
        )
        self.curr_preprocessing_kwargs = preprocessing_kwargs
        self.curr_signal_method = "averaged"
        self.shape = shape
        self.delta_t_s = 1 / P0 / self.shape[2] 

    def get_energy_vs_time(
        self,
        channel=0,
        target="raw",
        preprocessing_kwargs=None,
        norm_kwargs=None,
        binning_kwargs=None,
        kinetics_kwargs=None,
        signal_method="averaged",
    ):
        """Extract and process XAS data for the requested output target.

        Args:
            channel: Raw detector channel mirrored at the top level of the results
                when ``target="raw"`` (0 = background, 1 or 2 = sample signal).
            target: Processing level: ``"raw"``, ``"normalized"``, or ``"normalized-GS"``.
            preprocessing_kwargs: Forwarded to :func:`preprocess_xas_data`.
            norm_kwargs: Forwarded to :meth:`subtract_groundstate`.
            binning_kwargs: Forwarded to :meth:`apply_binning`.
            kinetics_kwargs: Forwarded to :meth:`extract_kenetics`.
            signal_method: ``"averaged"`` processes the single signal
                ``(ch1+ch2)/2ch0``; ``"separated"`` processes ``ch1/ch0`` and
                ``ch2/ch0`` instead (no average: the two DAQs record different
                kinds of signal).  Ignored for ``target="raw"``, which always
                exposes the three raw channels.

        Returns:
            Results dict as produced by :meth:`compile_results`.  Every processed
            signal is available under ``results["signals"]``; the top-level
            ``data``/``diff``/``kinetics`` mirror ``results["primary_signal"]``.
        """
        if preprocessing_kwargs is None:
            preprocessing_kwargs = {}
        # An omitted outlier_method has always meant "no outlier removal" (see
        # _preprocessing_equals); make that explicit so a reprocess triggered by
        # a signal_method change cannot fall back to remove_outlier's defaults.
        preprocessing_kwargs = {"outlier_method": None, **preprocessing_kwargs}

        # Ensure xas_data (raw 3-channel array) is available — from cache or file.
        if self.xas_data is None:
            self.init_from_file(self.fname, {"outlier_method": None})
            if self.cache_name is not None:
                self.save_to_cache()

        # Recompute xas_data_norm if settings changed or not yet computed.
        reprocess_flag = (
            not _preprocessing_equals(self.curr_preprocessing_kwargs, preprocessing_kwargs)
            or signal_method != self.curr_signal_method
        )
        if reprocess_flag or self.xas_data_norm is None:
            self.curr_preprocessing_kwargs = preprocessing_kwargs
            self.curr_signal_method = signal_method
            # remove_outlier copies xas_data internally, so self.xas_data is preserved.
            # Double-length parts were concatenated along the bunch axis; split them
            # back so each is normalized by its own orbital mean, as init_from_file does.
            if bool(getattr(self, "is_double", False)):
                xas_parts = np.split(self.xas_data, 2, axis=2)
                part_shape = np.array([self.shape[0], self.shape[1] // 2, self.shape[2]])
            else:
                xas_parts, part_shape = [self.xas_data], self.shape
            _, self.xas_data_norm, self.num_outliers = self._preprocess_and_combine(
                xas_parts, part_shape, self.num_rows, preprocessing_kwargs,
                signal_method=signal_method,
            )

        if target == "raw":
            primary = f"ch{int(channel)}"
            if primary not in RAW_SIGNAL_KEYS[: self.xas_data.shape[1]]:
                raise ValueError(f"channel must be 0..{self.xas_data.shape[1] - 1}; got {channel}")
            t_axis = np.arange(self.xas_data.shape[2]) * self.delta_t_s
            signals = {
                key: {"data": None, "diff": self.xas_data[:, idx, :], "kinetics": None}
                for idx, key in enumerate(RAW_SIGNAL_KEYS[: self.xas_data.shape[1]])
            }
            return self.compile_results("raw", signals, t_axis, primary=primary)
        elif target == "normalized":
            first = next(iter(self.xas_data_norm.values()))
            t_axis = np.arange(first.shape[1]) * self.delta_t_s
            signals = {
                key: {"data": None, "diff": norm, "kinetics": None}
                for key, norm in self.xas_data_norm.items()
            }
            return self.compile_results(
                "normalized", signals, t_axis, provenance={"num_outliers": self.num_outliers}
            )
        elif target == "normalized-GS":
            if self.dset_type == "LASERD":
                return self.process_laserd(norm_kwargs, binning_kwargs)
            elif self.dset_type == "EXAFS":
                return self.process_energy(norm_kwargs, binning_kwargs, kinetics_kwargs)
        else:
            raise ValueError("Unknown target")

    def get(self, label):
        """Return the metadata column matching the given label.

        Args:
            label: Column label string (e.g. ``"Energy"`` or ``"laserd"``).

        Returns:
            1-D array of values for that column across all rows.
        """
        index = self.labels.index(label)
        return self.meta_data[:, index]

    def get_temporal_coordinates(self, index):
        """Return the (orbital, bunch) coordinates for a linear bunch index.

        Args:
            index: Linear bunch index within the orbit.

        Returns:
            Tuple ``(orbital, bunch)``.
        """
        # shape is (num_channel, num_orbital, num_bunch)
        bunch = index % self.shape[2]
        orbital = index // self.shape[2]
        return (orbital, bunch)

    def resolve_groundstate(self, sync_type="bunch", sync_value=1820, gs_method="per_bunch", gs_value=5):
        """Resolve the sync bunch index and ground-state window actually used.

        Takes the arguments of :meth:`subtract_groundstate`.

        Returns:
            Tuple ``(sync_index, gs_value)``: the laser bunch index, and gs_value
            limited to the bunches or orbitals available before it.
        """
        sync_index = int(sync_value / self.delta_t_s) if sync_type == "time" else sync_value
        if gs_method == "orbital-average":
            available = sync_index // self.shape[2]
        elif gs_method == "bunch-average":
            available = sync_index
        else:
            raise ValueError(f"Unknown gs_method: {gs_method}")
        return sync_index, min(gs_value, available)

    def subtract_groundstate(
        self,
        data,
        sync_type="bunch",
        sync_value=1820,
        gs_method="per_bunch",
        gs_value=5,
    ):
        """Subtract the pre-laser ground state from one normalized XAS signal.

        Args:
            data: Normalized signal of shape ``(num_rows, total_bunches)`` — one
                entry of ``self.xas_data_norm``.
            sync_type: Interpretation of sync_value: ``"time"`` (seconds) or ``"bunch"`` (index).
            sync_value: Laser fire time in seconds or bunch index, depending on sync_type.
            gs_method: Averaging method: ``"bunch-average"`` or ``"orbital-average"``.
            gs_value: Number of bunches or orbitals used to compute the ground state.

        Returns:
            Tuple ``(data, diff, sync_index)`` where data is the normalized XAS array,
            diff is the difference signal, and sync_index is the resolved bunch index.
        """
        num_bunches = self.shape[2]

        sync_index, gs_used = self.resolve_groundstate(sync_type, sync_value, gs_method, gs_value)
        if gs_used < gs_value:
            unit = "orbitals" if gs_method == "orbital-average" else "bunches"
            logger.warning(
                f"gs_value={gs_value} exceeds available {unit} before sync "
                f"({gs_used}); clamping to {gs_used}"
            )
            gs_value = gs_used

        if gs_method == "orbital-average":
            avg_slice = slice(sync_index - gs_value * num_bunches, sync_index)
            avg_data = data[:, avg_slice].reshape(-1, gs_value, num_bunches)
            avg_data = np.nanmean(avg_data, axis=1)  # num_energys * num_bunches
            offset = (-1 * sync_index) % num_bunches
            cycle_indices = (np.arange(data.shape[1]) + offset) % num_bunches
            assert cycle_indices[sync_index] == 0, "sync_index not aligned"
            diff = data - avg_data[:, cycle_indices]

        else:  # "bunch-average"; resolve_groundstate rejected anything else
            avg_slice = slice(sync_index - gs_value, sync_index)
            avg_data = np.nanmean(data[:, avg_slice], axis=1)
            diff = data - avg_data.reshape(-1, 1)

        return data, diff, sync_index

    def compile_results(self, target, signals, t_axis, primary=None, provenance=None):
        """Assemble a standardized results dict from per-signal processed arrays.

        Args:
            target: ``"raw"``, ``"normalized"`` or ``"normalized-GS"``.
            signals: Ordered dict mapping signal key to a dict with keys
                ``data``, ``diff`` and ``kinetics``, plus ``n_bunches`` (finite
                bunches averaged into each point) when the signal was binned.
                ``long_label`` (full formula, for the signal selector) and
                ``short_label`` (just the channel, for axes and legends) are
                added here for display.
            t_axis: Shared time axis (seconds).
            primary: Signal key mirrored at the top level (``data``, ``diff``,
                ``kinetics``, ``n_bunches``); defaults to the first signal
                (``avg`` for ``signal_method="averaged"``, ``ch1`` for
                ``"separated"``).
            provenance: What the processing of this file actually did, where the
                settings alone do not tell: ``num_outliers`` (bunches replaced),
                ``sync_index`` and ``gs_value`` (as used, after clamping).  Empty
                for ``"raw"``, which applies none of it.

        Returns:
            Dict with keys: ``target``, ``data``, ``diff``, ``kinetics``,
            ``n_bunches``, ``signals``, ``primary_signal``, ``t_axis``,
            ``x_axis``, ``bunch_mode``, ``delta_t_s``, ``shape``, ``dset_type``,
            ``provenance``.
        """
        if self.dset_type == "EXAFS":
            x_axis = {"value": self.energy, "label": "Energy", "unit": "keV"}
        elif self.dset_type == "LASERD":
            x_axis = {"value": self.laserd * (-1), "label": "Delay", "unit": "s"}
        # y_axis = {"value": t_axis, "label": "Time", "unit": "s"}

        if primary is None or primary not in signals:
            primary = next(iter(signals))
        for key, sig in signals.items():
            sig["long_label"] = signal_long_label(target, key)
            sig["short_label"] = signal_short_label(key)
        prim = signals[primary]

        results = {
            "target": target,
            "data": prim["data"],
            "diff": prim["diff"],
            "kinetics": prim["kinetics"],
            "n_bunches": prim.get("n_bunches"),
            "signals": signals,
            "primary_signal": primary,
            "t_axis": t_axis,
            "x_axis": x_axis,
            "bunch_mode": self.shape[2],
            "delta_t_s": self.delta_t_s,
            "shape": self.shape,
            "dset_type": self.dset_type,
            "provenance": dict(provenance or {}),
        }
        return results

    def apply_binning(self, data, diff, t_axis_raw, sync_index, **binning_kwargs):
        """Apply time binning to the difference map and raw data.

        Args:
            data: Normalized XAS array of shape ``(num_energy, total_bunches)``.
            diff: Difference signal array of the same shape as data.
            t_axis_raw: 1-D array of raw bunch times in seconds.
            sync_index: Resolved laser bunch index.
            **binning_kwargs: Forwarded to :func:`prepare_binning_matrix`.

        Returns:
            Tuple ``(binned_data, binned_diff, t_axis_binned)``.
        """
        size = diff.shape[1]
        binning_mat, nobin_laserd_idx = prepare_binning_matrix(
            size, sync_index, **binning_kwargs
        )
        # diff is always 2d
        b_data = _bin_finite_mean(data, binning_mat)
        b_diff = _bin_finite_mean(diff, binning_mat)
        if t_axis_raw.ndim == 1:
            t_axis = (t_axis_raw @ binning_mat)[1:]
        else:
            t_axis = (t_axis_raw @ binning_mat)[:, 1:]
        return b_data, b_diff, t_axis, nobin_laserd_idx

    def count_binned_bunches(self, diff, sync_index, **binning_kwargs):
        """Count the finite bunches :meth:`apply_binning` averages into each point.

        Args:
            diff: Unbinned difference signal of shape ``(num_rows, total_bunches)``.
            sync_index: Resolved laser bunch index.
            **binning_kwargs: Forwarded to :func:`prepare_binning_matrix`.

        Returns:
            Integer array with the shape of the binned difference map.
        """
        binning_mat, _ = prepare_binning_matrix(diff.shape[1], sync_index, **binning_kwargs)
        return _bin_finite_count(diff, binning_mat)

    def _groundstate_provenance(self, norm_kwargs):
        """Provenance entries of a normalized-GS result (see :meth:`compile_results`)."""
        sync_index, gs_value = self.resolve_groundstate(**norm_kwargs)
        return {
            "num_outliers": self.num_outliers,
            "sync_index": int(sync_index),
            "gs_value": int(gs_value),
        }

    def extract_single_kinetics(
        self, avg, t_axis, center_energy, delta_energy, label, enabled=True
    ):
        """Extract one kinetics trace for a single energy ROI.

        Args:
            avg: Difference map of shape ``(num_energy, num_time)``.
            t_axis: 1-D time axis array (seconds).
            center_energy: ROI center in keV.
            delta_energy: ROI half-width in keV.
            label: String label for this ROI (e.g. ``"ROI1"``).
            enabled: If False, returns an empty placeholder dict. Default True.

        Returns:
            Dict with key ``"profile"`` containing the kinetics trace array.
        """
        if self.dset_type != "EXAFS":
            raise ValueError(f"Expected EXAFS scan; got {self.dset_type}")
        if not enabled:
            return None
        e0, e1 = center_energy - delta_energy, center_energy + delta_energy
        slected = (self.energy >= e0) & (self.energy <= e1)
        if np.sum(slected) == 0:
            kinetics_profile = np.stack([t_axis, np.zeros_like(t_axis)])
        else:
            # nanmean: an all-NaN time bin (NaN-padded scan end) stays NaN, silently
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                kinetics_profile = np.stack([t_axis, np.nanmean(avg[slected], axis=0)])

        single_result = {
            "profile": kinetics_profile,
            "long_label": f"{label}: {center_energy:.3f}±{delta_energy:.3f} keV",
        }
        return single_result

    def extract_kenetics(self, avg, t_axis, kwargs_all):
        """Extract kinetics traces for all enabled ROIs.

        Args:
            avg: Difference map of shape ``(num_energy, num_time)``.
            t_axis: 1-D time axis array (seconds).
            kwargs_all: Dict of ROI configurations keyed by label (``"ROI1"``–``"ROI4"``).

        Returns:
            Dict mapping ROI label to its kinetics profile dict.
        """
        results = {}
        if not kwargs_all:
            return results
        for label, kwargs in kwargs_all.items():
            temp = self.extract_single_kinetics(avg, t_axis, **kwargs)
            if temp:
                results[label] = temp
        return results

    def process_energy(
        self,
        norm_kwargs,
        binning_kwargs,
        kinetics_kwargs,
    ):
        """Full normalized-GS pipeline for EXAFS (energy-axis) datasets.

        Args:
            norm_kwargs: Forwarded to :meth:`subtract_groundstate`.
            binning_kwargs: Forwarded to :meth:`apply_binning`.
            kinetics_kwargs: Forwarded to :meth:`extract_kenetics`.

        Returns:
            Results dict from :meth:`compile_results`.
        """
        if self.dset_type != "EXAFS":
            raise ValueError(f"Expected EXAFS scan; got {self.dset_type}")
        signals = {}
        for key, norm in self.xas_data_norm.items():
            data, diff, sync_index = self.subtract_groundstate(norm, **norm_kwargs)
            t_axis_raw = (np.arange(diff.shape[1]) - sync_index) * self.delta_t_s
            # The binning matrix is LRU-cached, so repeating this per signal is cheap.
            b_data, b_diff, t_axis, _ = self.apply_binning(
                data, diff, t_axis_raw, sync_index, **binning_kwargs
            )
            kinetics = self.extract_kenetics(b_diff, t_axis, kinetics_kwargs)
            n_bunches = self.count_binned_bunches(diff, sync_index, **binning_kwargs)
            signals[key] = {"data": b_data, "diff": b_diff, "kinetics": kinetics, "n_bunches": n_bunches}
        return self.compile_results(
            "normalized-GS", signals, t_axis, provenance=self._groundstate_provenance(norm_kwargs)
        )

    def process_laserd(
        self,
        norm_kwargs,
        binning_kwargs,
    ):
        """Full normalized-GS pipeline for LASERD (delay-axis) datasets.

        Args:
            norm_kwargs: Forwarded to :meth:`subtract_groundstate`.
            binning_kwargs: Forwarded to :meth:`apply_binning`.

        Returns:
            Results dict from :meth:`compile_results`.
        """
        if self.dset_type != "LASERD":
            raise ValueError(f"Expected LASERD scan; got {self.dset_type}")
        signals = {}
        for key, norm in self.xas_data_norm.items():
            data, diff, sync_index = self.subtract_groundstate(norm, **norm_kwargs)
            t_mat = (np.arange(diff.shape[1]) - sync_index) * self.delta_t_s
            # append a non-delayed time axis to the begining for display
            laserd = np.insert(self.laserd, 0, 0)
            t_mat = t_mat - laserd[:, np.newaxis]
            b_data, b_diff, t_mat2, nobin_idx = self.apply_binning(
                data, diff, t_mat, sync_index, **binning_kwargs
            )
            # separate the time axis from the rest of the matrix
            t_axis = t_mat2[0]
            t_mat2 = t_mat2[1:]

            # assemble kinetics
            nobin_set = set(nobin_idx)
            sval = []
            tval = []
            for n in range(b_diff.shape[1]):
                if n in nobin_set:
                    sval.extend(b_diff[:, n].tolist())
                    tval.extend(t_mat2[:, n].tolist())
                else:
                    sval.append(np.mean(b_diff[:, n]))
                    tval.append(np.mean(t_mat2[:, n]))

            profile = np.stack((tval, sval))
            profile = profile[:, profile[0].argsort()]
            kinetics = {
                "profile": profile,
                "long_label": "Laser Delay",
            }
            n_bunches = self.count_binned_bunches(diff, sync_index, **binning_kwargs)
            signals[key] = {
                "data": b_data, "diff": b_diff, "kinetics": {"laserd": kinetics}, "n_bunches": n_bunches,
            }
        return self.compile_results(
            "normalized-GS", signals, t_axis, provenance=self._groundstate_provenance(norm_kwargs)
        )


if __name__ == "__main__":
    # read_trsaxs_dataset('/Users/mqichu/Documents/trxas/XTA_data/setup-full-00099')
    for n in range(1):
        t0 = time.perf_counter()
        # fname = "/Users/mqichu/Documents/trxas/XTA_data/setup-full-00099"
        fname = "/local/MQICHU/playground/Dugan_2024_3_saveddata/setup-full-00737"
        dset = TrXASDataset(fname)
        # dset.plot()
        dset.process_energy()
        t1 = time.perf_counter()
        print(f"Time elapsed: {t1 - t0:.2f} seconds")
