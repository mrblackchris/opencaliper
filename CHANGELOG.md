# Changelog

## Unreleased

## 1.27 — 2026-12-06

- All Signal tools actions in signal context menus, using the same shared menu
  inventory and preselecting context channels; filter multiple selected channels
  as one undoable action, with time-domain availability checks.

## 1.26 — 2026-12-06

- Selected MAT export submenu with original/single amplitude precision and
  separate axes or one shared uniform t1 vector for selected time signals.

## 1.25 — 2026-12-02

- Uniform-rate time resampling in Signal tools and signal context menus, with
  explicit Hz/Auto selection, new derived channels and undo support.
- Selected-signal paired MAT export from Signal tools, explorer and plot context
  menus, including processed channels, displayed spectra and plot-local names.

## 1.24 — 2026-11-30

- Optional single-precision Converter amplitude storage (float32/complex64),
  preserving double-precision axes, with overflow validation and unchanged
  source data. Package version now matches the release tag.

### Earlier development changes

- Raise the Converter shared-time resampling guard to 100 million samples and
  reduce temporary grid allocations for long recordings such as 10 s at 200 ns.

- Converter low/high-pass filtering and anti-aliased downsampling, plus optional
  uncompressed MAT output for faster large exports; test round trips above one
  million points in both MAT layouts.

- Signal-list drop targets and drag reordering across Time, Spectrum and
  S Parameter analyses; list order controls curve stacking and legend order,
  and persists in workspaces and undo history.

- Live per-signal RMS, average, min/max, peak-to-peak, standard deviation and
  sample count between cursors A and B in the cursor readout.

- Per-trace line widths, dash patterns and sample markers, saved with workspaces
  and undo history; cursor lines/labels stack above data and annotations.
- Converter option for one shared t1 time vector with SignalN_t1 amplitudes,
  including optional explicit interpolation over the common interval.

- Converter window with file selection/drops, built-in/custom Python readers,
  paired MAT output, per-file results, cancellation and loading converted files.
- EMC receiver CSV import for Frequency and QPK/PK+/AVG Level tables with units
  and categorical metadata; a copyable converter script template.

- Keep Spectrum FFT controls visible outside collapsible plot splitters, remove
  fixed-height clipping and offer a direct resampling retry for uneven timestamps.

- CSV import with delimiter/header/metadata detection, units, missing amplitudes
  and shared or independently paired time/frequency columns.
- MAT pre-parser supports PREFIX_u + PREFIX_t/PREFIX_f alongside existing layouts,
  including mixed-layout files and complex frequency samples.

- Double-click axis dialogs for manual bounds and logarithmic scaling, with shared
  X locks and per-plot Y locks preserved in workspaces and undo history.

- Import LTspice AC RAW frequency sweeps with complex voltage/current samples;
  open directly in Spectrum with linear magnitude plots and cursor readouts.

## 1.14 — 2026-10-30

### Viewer and analysis

- S Parameter analysis pages for Touchstone S2P/S4P, with dB/linear magnitude,
  wrapped/unwrapped phase, real/imaginary views and reference-aware Smith charts.
- Keysight Infiniium HDF5 waveform import with integer scaling and float passthrough.
- Complex network samples, reference impedances and view choices persist in native MAT/workspaces.

- Per-subplot trace visibility checkboxes and Space-key toggles, preserved in workspaces and undo history.
- Scientific notation for cursor labels, measurements and plot-export readouts.
- Generated OpenCaliper logo, packaged window/taskbar icon and optional Linux desktop launcher.

- Unified Spectrum analyses for both calculated FFTs and receiver spectra, with New Time Analysis/New Spectrum Analysis toolbar actions.
- Spectrum file drops add detector traces to the target subplot; ESRP imports accept peak and legacy pk fields.

- Desktop viewer with shared file/signal explorer and independent time, FFT and Spectrum tabs.
- Resizable linked plots, shared/separate Y axes, configurable colors and logarithmic scales.
- Plot-local signal renaming with context menus, workspace persistence and undo/redo.
- Differential cursors with interpolated values and alternating A/B left-click placement after zooming.
- Hann-windowed FFT, source intervals, frequency cursors and descriptive statistics.
- Explicit linear FFT resampling for uneven timestamps with Auto/manual Hz rates and retry support.
- Signal expressions, differentiation/integration, zero-phase filtering and recording alignment.
- Annotations, threshold/peak/pulse/outlier detection and interactive PSD spectrograms.
- PNG/SVG/PDF plot export with legends, units and cursor measurements.

### Files and sessions

- Optional MAT date/time metadata is read when recognized and silently defaults to the epoch when missing, malformed or ambiguous.

- Portable workspace archives containing source/derived channels and plot settings.
- Structural undo/redo and memory-mapped NPY input with cached, bounded-memory fit scans.
- Shared converter registry and separate per-format readers/exporters, with a native MAT dispatcher.
- ESRP MAT vectors (`freq`, `avg`, `pk`, `qpk`) open directly as measured spectra.
- Numeric MDF/MF4 state channels retain values when text labels are present.
- MAT, MDF/MF4, Keysight BIN, Yokogawa WVF/HDR and LTspice RAW support within documented limits.

### Startup, fixes and contributor support

- Single-file Windows PyInstaller build recipe, native Windows artifact workflow and packaged executable self-test.
- Embedded project/dependency notices with Help menu access.

- Bound Qt/Shiboken below 6.12 on Python versions below 3.12 to avoid a reproduced None-reference-count abort during plot use.
- CI reports dependency versions and lets Python matrix jobs finish independently.

- Managed `.venv` launchers, existing-environment launchers and root `run_opencaliper.py`.
- Shared GUI, command-line and Python interfaces for import, analysis and export.
- Modal processing dialogs keep controls alive until values have been read.
- Specific FFT input diagnostics and retry of channels that initially failed.
- Synthetic regression tests for numerical, format, workspace and real mouse/dialog behavior.
- User, CLI, Python API, workspace, architecture, development and converter guides.
- Doxygen API reference and synchronized Graphviz/Mermaid architecture drawings.
- CI test/package builds and downloadable HTML reference generation with warning checks.
