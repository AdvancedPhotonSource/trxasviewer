# Copyright © UChicago Argonne LLC
# See LICENSE file for details
import json
import logging
import shutil
import numpy as np
import h5py
from pathlib import Path

from .utilities import NumpyEncoder

logger = logging.getLogger(__name__)


def _write_origin_files(origin_folder, results, suffix=""):
    """Write the top-level arrays of ``results`` as OriginLab CSV files."""
    corner_label = "Energy(keV)/Time(s)" if results["dset_type"] == "EXAFS" else "Delay(s)/Time(s)"
    for key, label in zip(("data", "diff"), ("data_full", "data_diff")):
        temp = results[key]
        if temp is None:  # "raw" and "normalized" results have no map before subtraction
            continue
        shape = temp.shape
        data_full = np.zeros(np.array(shape) + 1, dtype=np.float32)
        data_full[1:, 1:] = temp
        data_full[1:, 0] = results["x_axis"]["value"]
        data_full[0, 1:] = results["t_axis"]
        data_full = data_full.astype(object)
        data_full[0, 0] = corner_label
        np.savetxt(
            origin_folder / f"{label}{suffix}.txt", data_full, fmt="%s", delimiter=","
        )
    for key, value in (results.get("kinetics") or {}).items():
        np.savetxt(
            origin_folder / f"kinetics_{key}{suffix}.txt",
            value["profile"]["main"].T,
            fmt="%.7e",
            delimiter=",",
            header="Delay(s),Intensity,Error",
            comments="",
        )


def save_as_origin_format(origin_folder, results):
    """Save difference map and kinetics as OriginLab-compatible CSV files.

    Writes two 2-D arrays (``data_full.txt``, ``data_diff.txt``) where the first
    row holds the time axis and the first column holds the energy/delay axis.
    One kinetics file per ROI label is also written.

    When the results carry more than one signal (``signal_method="separated"``),
    the unsuffixed files hold the primary signal and every signal is additionally
    written with a ``_<key>`` suffix, e.g. ``data_diff_ch1.txt``.

    Args:
        origin_folder: Destination directory (must already exist).
        results: Processed results dict from :class:`TrXASDatasetManager`.
    """
    _write_origin_files(origin_folder, results, "")
    signals = results.get("signals") or {}
    if len(signals) > 1:
        from .dataset import select_signal  # deferred: dataset is the heavier module

        for key in signals:
            _write_origin_files(origin_folder, select_signal(results, key), f"_{key}")


def save_as_json(fname, results):
    """Save the analysis settings from a results dict to a JSON file.

    Args:
        fname: Destination file path.
        results: Processed results dict; only ``results["analysis_kwargs"]`` is saved.
    """
    with open(fname, "w") as f:
        json.dump(results["analysis_kwargs"], f, indent=4)


def save_provenance_json(fname, results):
    """Save the processing record of a results dict to a JSON file.

    The human-readable counterpart of the ``provenance`` group of the HDF5 file:
    software version, files used and skipped, and what the processing of each
    file actually did (see :meth:`TrXASDatasetManager.get_energy_vs_time`).  The
    settings themselves are in ``settings.json``.

    Args:
        fname: Destination file path.
        results: Processed results dict from :class:`TrXASDatasetManager`.
    """
    record = {
        "label": results.get("label"),
        "created": results.get("created"),
        "files_requested": [str(f) for f in results.get("flist", [])],
        **results["provenance"],
    }
    with open(fname, "w") as f:
        json.dump(record, f, indent=4, cls=NumpyEncoder)


def save_as_hdf5(fname, results_raw):
    """Save a results dict to an HDF5 file, recursively mirroring its structure.

    Dicts become HDF5 groups. Numeric numpy arrays larger than 4 KiB are stored
    with gzip compression. Numeric lists (e.g. Manual binning anchors) are stored
    as numeric datasets; object-dtype arrays and other lists (e.g. ``flist``) as
    UTF-8 string datasets.

    Args:
        fname: Destination ``.hdf`` file path.
        results_raw: Processed results dict from :class:`TrXASDatasetManager`.
    """
    results = results_raw.copy()
    string_dt = h5py.string_dtype(encoding="utf-8")

    def save_strings(group, key, values, shape=None):
        # h5py has no conversion from numpy "U" arrays: variable-length strings
        # must be handed over as an object array.
        arr = np.array([str(v) for v in values], dtype=object)
        group.create_dataset(key, data=arr if shape is None else arr.reshape(shape), dtype=string_dt)

    def save_recursively(group, data):
        for key, value in data.items():
            if value is None:
                continue
            if isinstance(value, dict):
                subgroup = group.create_group(key)
                save_recursively(subgroup, value)
            else:
                if isinstance(value, str):
                    group.create_dataset(key, data=value, dtype=string_dt)
                elif isinstance(value, (list, tuple)):
                    try:
                        if value and all(isinstance(v, (int, float, np.number)) for v in value):
                            group.create_dataset(key, data=np.asarray(value))
                        else:
                            save_strings(group, key, value)
                    except Exception as e:
                        logger.warning(f"Could not save {key!r} to HDF5: {e}")
                else:
                    compression = None
                    if isinstance(value, np.ndarray):
                        if value.dtype == object:
                            try:
                                save_strings(group, key, value.ravel(), value.shape)
                            except Exception as e:
                                logger.warning(f"Could not save {key!r} to HDF5: {e}")
                            continue
                        value = np.ascontiguousarray(value)
                        compression = "gzip" if value.size > 4096 else None
                    group.create_dataset(key, data=value, compression=compression)

    with h5py.File(fname, "w") as f:
        save_recursively(f, results)


# Copied next to saved results as load_and_plot.py. Frozen builds bundle it as
# a data file (see trxasviewer.spec), since modules there ship as bytecode.
_PLOT_SCRIPT = Path(__file__).parent / "plot.py"


def save_results_with_progress(results, kwargs, progress=None):
    """Save results to disk, emitting progress strings at each step.

    Args:
        results: raw results dict from TrXASDatasetManager
        kwargs: save options (directory, subdirectory, save_image, save_numpy, save_hdf, save_origin)
        progress: optional callable(str) for status updates
    """
    from trxasviewer.core.plot import plot_results  # deferred to avoid circular import

    directory = kwargs.get("directory")
    subdirectory = kwargs.get("subdirectory", "Avg")
    save_image = kwargs.get("save_image", True)
    save_numpy = kwargs.get("save_numpy", True)
    save_hdf = kwargs.get("save_hdf", True)
    save_origin = kwargs.get("save_origin", True)

    def emit(msg):
        if progress:
            progress(msg)

    folder = Path(directory) / subdirectory
    folder.mkdir(parents=True, exist_ok=True)

    if save_numpy:
        emit("Saving NPZ…")
        tmp = folder / "results.tmp.npz"
        np.savez_compressed(tmp, **results)
        tmp.replace(folder / "results.npz")          # atomic rename
        try:
            shutil.copy(_PLOT_SCRIPT, folder / "load_and_plot.py")
        except OSError as e:
            # Convenience script only; don't abort the rest of the save over it.
            logger.warning(f"Could not copy {_PLOT_SCRIPT.name} next to results: {e}")

    if save_image:
        emit("Saving images…")
        img_folder = folder / "images"
        img_folder.mkdir(parents=True, exist_ok=True)
        plot_results(results, folder=img_folder)

    if save_origin:
        emit("Saving Origin format…")
        o_folder = folder / "origin"
        o_folder.mkdir(parents=True, exist_ok=True)
        save_as_origin_format(o_folder, results)

    if save_hdf:
        emit("Saving HDF5…")
        save_as_hdf5(folder / "results.hdf", results)

    emit("Saving settings…")
    save_as_json(folder / "settings.json", results)
    if results.get("provenance"):
        save_provenance_json(folder / "provenance.json", results)
    emit("Saved.")


def save_results(
    results,
    directory=None,
    subdirectory="Avg",
    save_image=True,
    save_numpy=True,
    save_hdf=True,
    save_origin=True,
):
    """Backward-compatible wrapper around save_results_with_progress."""
    save_results_with_progress(results, {
        "directory": directory,
        "subdirectory": subdirectory,
        "save_image": save_image,
        "save_numpy": save_numpy,
        "save_hdf": save_hdf,
        "save_origin": save_origin,
    })
