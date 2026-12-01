# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install in editable mode with dev dependencies
pip install -e ".[dev]"

# Lint
ruff check src/

# Run tests
pytest tests/

# Run the viewer GUI
trxasviewer view --rawfolder /home/beams/MQICHU/Datasets/trxas_datasets/Dugan_2024_3_saveddata --syncbunch 4334

# Run with NPZ cache folder
trxasviewer view --rawfolder /path/to/data --cachefolder /path/to/cache

# Run the kinetic modeler
trxasviewer model
```

Version is managed by `setuptools_scm` — do not set it manually.


## Conda environment

Always use `/home/beams4/MQICHU/miniforge3/envs/d2610_trxasviewer` (editable install of this `dev/` checkout) when debugging or implementing new features on Linux:

```bash
conda activate /home/beams4/MQICHU/miniforge3/envs/d2610_trxasviewer
```

`tests/packaging/` needs the optional `pyinstaller` extra; run `pytest tests/ --ignore=tests/packaging` without it.


## Architecture

**TrXASViewer** is a PySide6 GUI for visualizing and analyzing Time-Resolved X-ray Absorption Spectroscopy (TrXAS) data from the APS synchrotron. The project follows an MVC pattern with a clean Qt-free `core/` library.

### Module layout

```
src/trxasviewer/
├── core/                        # Qt-free; importable standalone
│   ├── dataset.py               # TrXASDataset, TrXASDatasetManager, parse_header()
│   ├── array_ops.py             # preprocess_xas_data, normalize_by_orbitalmean
│   ├── utilities.py             # prepare_binning_matrix, remove_outlier, format_time
│   ├── file_io.py               # get_scan_type, FolderIndex, scan_data_folder, NFS helpers
│   ├── result.py                # TrXASResult (container with lazy SVD)
│   ├── fitting.py               # ODE-based kinetic model, global_fit_kinetic_model
│   ├── graph.py                 # Decay diagram rendering — Graphviz when available, matplotlib fallback
│   ├── io.py                    # save_results_with_progress, save_as_hdf5/json/origin
│   ├── plot.py                  # Matplotlib export plots (lazy import)
│   └── constants.py             # TIME_SCALES, SCALE_TO_TIME
├── gui/
│   ├── model/viewer_model.py    # ViewerModel(QObject) — app state + Qt signals
│   ├── view/
│   │   ├── viewer_view.py       # ViewerView(QMainWindow) — widgets only, emits signals
│   │   ├── viewer.ui            # Qt Designer source
│   │   ├── generated_ui.py      # pyside6-uic output + hand-kept `set_tool_tips()` block; regenerate from viewer.ui and re-add header/tooltips
│   │   ├── widgets.py           # Custom Qt widgets (ROI, SaveOptionsDialog, etc.)
│   │   └── pg_plot.py           # PyQtGraph kinetics rendering
│   └── control/
│       ├── viewer_controller.py # ViewerController — wires model ↔ view, calls core/
│       └── workers.py           # AverageWorker, CacheWorker, SaveWorker (QThread)
├── modeling_gui/
│   ├── trxas_modeling.py        # Kinetic modeler GUI (untouched in MVC refactor)
│   └── generated_modeling_ui.py # Auto-generated — do not edit directly
├── cli.py                       # Entry points: trxasviewer view / model
└── __init__.py                  # Lazy-loads GUI; exposes TrXASDataset at top level
```

### Data model

Raw data files are SPEC-format text files. Each column is either a metadata column or an XAS payload column encoded as `c{channel}o{orbital}b{bunch}` (parsed by `TRXAS_PATTERN` in `dataset.py`). There are always exactly 3 channels: **ch0 = background**, ch1 and ch2 = sample signals (two DAQs, e.g. HERFD and total fluorescence yield).

**Signals.** A signal is one background-normalized combination of the sample channels. `signal_method` (kwarg of `get_energy_vs_time`, GUI combo `comboBox_channel2signal_method`) selects which are computed — `"averaged"` → `avg = (ch1+ch2)/2ch0` (historical behaviour), `"separated"` → `ch1/ch0` and `ch2/ch0` only (no `avg`: the two DAQs record different kinds of signal, so their mean is not meaningful). Keys and labels live in `core/constants.py` (`SIGNAL_METHODS`, `SIGNAL_LABELS`). Every result dict carries all processed signals under `results["signals"][key] = {data, diff, kinetics, long_label, short_label}` (`long_label` is the full formula for the signal selector, `short_label` just the channel for axes and legends) and mirrors one of them (`results["primary_signal"]`) at the top-level `data`/`diff`/`kinetics` keys that saving, plotting and the modeler consume; `select_signal(results, key)` re-points that mirror without reprocessing. The raw target always exposes `ch0`, `ch1`, `ch2` as signals.

Two scan types are detected from the `#L` header line:
- **EXAFS**: energy axis (`Energy` keyword) — kinetics ROI extraction is available
- **LASERD**: delay axis (`laserd`/`dutd` keyword) — no energy ROIs; kinetics group disabled in GUI

`parse_header(fname)` (LRU-cached on filename) reads the `#L` header line and delegates to `_parse_header_line(header_str, is_double)` (pure, testable). Returns `(dset_type, shape, labels, labels_mask, is_double)` where `shape = (num_channels, num_orbitals, num_bunches)`.

### Processing pipeline (inside `TrXASDataset`)

1. **Header parse** → determine shape, scan type, column layout
2. **Load** raw columns via `np.loadtxt` → reshape to `(num_energy, num_channel, total_bunches)`
3. **`preprocess_xas_data()`** in `array_ops.py`:
   - Calls `remove_outlier()` if enabled: detects outlier bunches on background ch0 (scaled MAD or std-dev, threshold in σ) and replaces them in all channels by interpolating between the nearest good neighbouring bunches
   - Calls `normalize_signals()` → returns a dict `signal key → (num_rows, total_bunches)` (`xas_data_norm`); the per-bunch factor is the orbital mean of ch0, shared by all signals
4. **`prepare_binning_matrix()`** (LRU-cached in `utilities.py`): converts bunch index → time bin via a sparse transform matrix
5. **`subtract_groundstate(data, ...)`**: bunch-average or orbital-average GS subtraction, run once per signal
6. **`apply_binning()`**: time-bin the difference map (per signal; the binning matrix is cached)
7. **`extract_kenetics()`**: average ΔA within each enabled energy ROI (per signal)

Steps 5–7 skip NaN bunches (e.g. the NaN-padded scan end): the ground state and the ROI average use `nanmean`, and each time bin is the mean of its finite bunches (`_bin_finite_mean`), NaN only when the whole bin is.

`TrXASDatasetManager` aggregates multiple `TrXASDataset` files using `safe_mean()` (NaN-aware mean), signal by signal. Shorter (aborted) scans are padded to the longest one, whose `x_axis` the result takes. The kinetics error bar is the standard error over the scans that have a value at each time point (NaN where fewer than two do), not over the number of files.

**Processing record.** The averaged results also say what went into them. `n_scans` is the number of scans with a value at each averaged point (per signal, mirrored at the top level like `data`/`diff`, and per kinetics ROI); `n_bunches` is the number of finite bunch readings behind each binned point, summed over those scans (`normalized-GS` only; outlier-replaced bunches count, they are interpolated values). `results["provenance"]` holds the package version, `files_used` / `files_skipped` / `skip_reasons` (`flist` stays the list of files *requested*), per-file arrays aligned with `files_used` — `num_outliers`, and `sync_index` / `gs_value` as actually used after clamping (`resolve_groundstate`) — and one-line descriptions of the fixed steps that applied (`PROCESSING_NOTES` in `core/constants.py`). All of it lands in `results.hdf` and `results.npz`; `provenance.json` is the readable copy next to `settings.json` (which stays `analysis_kwargs` only, so it can be fed back as kwargs). The Origin text files and images carry none of it.

### MVC signal flow

```
User action (widget)
  → ViewerView emits signal (folder_selected, files_selected, replot_requested, ...)
  → ViewerController slot (on_folder_selected, on_files_selected, ...)
  → core/ processing via AverageWorker (QThread)
  → ViewerModel.result_ready emitted
  → ViewerView.update_image / update_kinetics called
```

The view's signal selector (`comboBox_channel_num`) is refilled from `results["signals"]` on every result; choosing another signal only re-renders (`select_signal`), it never reprocesses. The 2D map shows the selected signal; line cuts and kinetics overlay all signals of a normalized target (raw channels are cut individually); because the signals differ in magnitude, the first stays on the main axis and the others are drawn against a twin right (or top, for the vertical cut) axis via `TwinAxis`/`twin_axis()` in `pg_plot.py`, and the exported `kinetics_all_signals` figure uses `twinx()` the same way. Save and the modeler receive `view.selected_results()`.

### GUI threading

- **AverageWorker**: runs `TrXASDatasetManager.get_energy_vs_time()` in a QThread
- **CacheWorker**: spawns multiprocessing workers to pre-build NPZ caches
- **SaveWorker**: writes results to disk in a QThread (keeps GUI responsive)
- **`_watch_timer`** (2 s): polls for new files and file size changes using `statx(AT_STATX_FORCE_SYNC)` to bypass NFS attribute cache
- The file tree (mouse selection) shows `DatasetListModel` rows fed from the `FolderIndex` the watch keeps up to date — not `QFileSystemModel`, whose inotify-based updates never see files written by another NFS client (the DAQ host)

### Caching

Dataset NPZ cache goes to a user-specified `--cachefolder` (off by default). The old `.cache/` subdirectory alongside raw files is no longer used. `DataTypeCache` (JSON file-type cache) was removed; scan-type detection now uses in-memory `FolderIndex` built by `scan_data_folder()`.

### Kinetic modeling (`fitting.py`)

Rate matrices are constructed from user-defined adjacency parameters → ODEs solved with `scipy.integrate.solve_ivp` → concentrations multiplied by species spectra → residuals minimized with `scipy.optimize.minimize`. Multi-start optimization uses multiprocessing for robustness.

The modeler GUI's decay diagram (`TrXASModeler._render_decay_diagram`) renders via Graphviz's `dot` layout engine when it's found on `PATH` (`is_graphviz_available()`), falling back to `core/graph.py`'s matplotlib renderer otherwise. Availability is checked once per session; a missing install shows an OS-specific instructional dialog on that first check only, never again. The `graphviz` PyPI package is a pure-Python subprocess wrapper (no C extension), so it's always safe to import — only calls that invoke `dot` can fail if the binary isn't installed.

### Constants

`P0 = 352055282.0 / 1296` — APS RF frequency (Hz) divided by buckets per orbit. Used to convert bunch index to real time. The maximum bunch mode at APS is 1296.

### Standalone library use

`core/` has no Qt dependency and is safe to import in scripts and Jupyter notebooks:

```python
from trxasviewer.core import TrXASDataset, TrXASDatasetManager, TrXASResult, save_results
```

See `examples/analyze_trxas.py` for a full worked example.
