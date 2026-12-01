===========
TrXASViewer
===========

.. image:: https://img.shields.io/pypi/v/trxasviewer.svg?cacheSeconds=300
        :target: https://pypi.org/project/trxasviewer/

A PySide6 GUI for visualizing and analyzing **Time-Resolved X-ray Absorption
Spectroscopy (TrXAS)** datasets collected at synchrotron light sources such as
the Advanced Photon Source (APS).

* Free software: Apache Software License 2.0
* Source: https://github.com/AdvancedPhotonSource/trxasviewer


Features
--------

**Viewer GUI** (``trxasviewer view``)

* File browser for SPEC-format raw TrXAS scan files with live detection of new
  scans during acquisition (NFS-safe polling)
* Interactive 2-D energy–time difference map with crosshair line-cuts and
  zoom-in ROI
* Flexible time-binning: linear, logarithmic, or manual multi-level binning
* Ground-state subtraction: bunch-average or orbital-average methods
* Per-channel signals: process the two sample DAQs (ch1, ch2) as one averaged
  signal or side by side as ch1/ch0 and ch2/ch0, with overlaid line cuts and
  kinetics for direct comparison
* Kinetics extraction: up to four user-defined energy ROIs with interactive
  drag handles on the 2-D map, ±1σ error bars from scan-to-scan variance
* Outlier fixing: outlier bunches detected on the background channel by scaled
  median absolute deviation or standard deviation, then interpolated from the
  neighbouring bunches
* Multiple output formats: NumPy NPZ, HDF5, OriginLab CSV, PNG/PDF plots
* Background saving thread — GUI stays responsive during export

**Modeler GUI** (``trxasviewer model``)

* Load kinetics traces exported from the viewer
* Build arbitrary multi-state kinetic models via an adjacency matrix
* ODE-based rate-equation fitting with ``scipy.optimize``
* Parallel multi-start optimization for robust global minimum search
* SVD decomposition of the difference map


Installation
------------

**Via pip** (requires Python 3.10+):

.. code-block:: bash

    pip install trxasviewer

**Standalone executable** (no Python required): single-file builds for
Windows, macOS, and Linux are attached to each
`GitHub Release <https://github.com/AdvancedPhotonSource/trxasviewer/releases>`_:

* Windows: ``trxasviewer-<version>-windows.exe``
* macOS: ``trxasviewer-<version>-macos.dmg`` (signed and notarized)
* Linux: ``trxasviewer-<version>-x86_64.AppImage`` (make executable with
  ``chmod +x`` before running)

Double-clicking the executable launches the viewer GUI directly; run it
from a terminal with a ``model`` argument to open the kinetic modeler
instead.


Usage
-----

.. code-block:: bash

    # Open viewer with a raw data folder
    trxasviewer view --rawfolder /path/to/data --syncbunch 1820

    # Open the kinetic modeler
    trxasviewer model

    # Use a dedicated NPZ cache folder for faster repeated loading
    trxasviewer view --rawfolder /path/to/data --cachefolder /path/to/cache

See ``trxasviewer view --help`` for the full list of options.


Scripting / Jupyter
-------------------

The ``trxasviewer.core`` module is fully Qt-free and can be imported in
plain Python scripts or Jupyter notebooks without launching the GUI:

.. code-block:: python

    from trxasviewer.core import TrXASDataset, TrXASDatasetManager, save_results

    dset = TrXASDataset("/path/to/setup-full-00178")
    results = dset.get_energy_vs_time(
        target="normalized-GS",
        norm_kwargs={"sync_type": "bunch", "sync_value": 1820,
                     "gs_method": "bunch-average", "gs_value": 5},
        binning_kwargs={"method": "Linear", "lin_num": 5},
        signal_method="separated",     # ch1/ch0 and ch2/ch0; default "averaged" -> (ch1+ch2)/2ch0
    )
    print(results["diff"].shape)                    # (n_energy, n_time), primary signal (ch1/ch0 here)
    print(results["signals"]["ch1"]["diff"].shape)  # ch1/ch0 alone

A full worked example covering single-file loading, multi-file averaging,
SVD, plotting, and saving is in ``examples/analyze_trxas.py``.


Development
-----------

.. code-block:: bash

    git clone https://github.com/AdvancedPhotonSource/trxasviewer
    cd trxasviewer
    pip install -e ".[dev]"
    pytest tests/
    ruff check src/
