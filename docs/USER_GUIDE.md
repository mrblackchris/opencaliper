# User guide

## Trace appearance and cursor visibility

Right-click a trace or select signals in its plot sidebar and choose
**Line and markers…**. Set line width, solid/dashed/dotted/dash-dot style,
marker shape and size, or filled/unfilled markers. **None (markers only)**
shows sample markers without a connecting line. The plot background menu also
provides a per-signal appearance submenu. Color remains a separate control and
updates both lines and markers. Styles are plot-local, survive axis moves and
recalculation, appear in PNG/SVG/PDF exports, and persist in workspaces and undo.
Time plots may downsample for display; zoom in to inspect individual samples.

Differential cursor lines and labels are drawn above traces, annotations and legends,
with a stronger hover line and an opaque label background for readability.

## Set axis ranges and lock scaling

Double-click the bottom X axis, left Y axis or an additional right Y axis to
open its settings. Enter minimum and maximum in physical units, including
scientific notation such as `1e-6`, select linear/logarithmic scaling and click
**Apply** or **OK**. Frequency entries are Hz and time entries are seconds,
even if the axis labels display MHz or µs. Logarithmic bounds must be positive.
Minimum must be smaller than maximum. **Cancel** closes without applying further
edits; changes already made with **Apply** remain in effect.

**Lock X** in each plot header holds the shared horizontal range for the entire
analysis page. **Lock Y** holds all vertical ranges in that plot, including
additional Y axes. They work independently: zoom, pan, rectangle zoom, fitting
and added channels leave a locked range unchanged. New subplots inherit a
locked X range. Uncheck a lock to resume normal navigation; use Fit to refit.

Axis settings can explicitly replace a locked range. Double-click an additional
right axis to set its own Y bounds. Log Y applies to all Y axes in a plot.
Locked ranges containing zero or negative values must be adjusted before
switching to logarithmic scaling. Settings and locks are saved in workspaces
and support Undo/Redo.

For Keysight oscilloscope HDF5, Touchstone S2P/S4P, **New S Parameter Analysis**
and Smith charts, see [HDF5 and S-parameters](RF_AND_HDF5.md).

Use this walkthrough with the bundled synthetic measurement before opening your own data. It requires no acquisition hardware.

- [Start the application](#start-the-application)
- [Load and display signals](#load-and-display-signals)
- [Navigate and organize](#navigate-and-organize)
- [Differential cursors](#measure-with-differential-cursors) and [click placement after zooming](#place-cursors-after-zooming)
- [FFT analysis](#analyze-a-spectrum) and [resampling/troubleshooting](#fft-input-errors)
- [Workspace, math, filters, alignment, annotations and exports](#workspace-and-signal-tools)
- [ESRP receiver spectra](#esrp-receiver-frequency-spectra) and [plot names](#rename-a-signal-in-a-plot)
- [Command-line use](#export-and-command-line-use)
- [Troubleshooting](#if-something-does-not-work)

## Start the application

If you have a standalone Windows release, double-click `OpenCaliper.exe`; Python
installation is not required. Drag supported measurement files onto the EXE or
use **Open files** after startup. The instructions below apply to the source
checkout. [Windows build instructions](../bundle/README.md) are available for
release maintainers.

Install Python 3.10 or newer (Python 3.12 is tested), download and extract the complete project, then start the launcher for your platform:

- **Windows:** double-click `start_opencaliper.bat`.
- **Linux:** open a terminal in the project folder and run `sh start_opencaliper.sh`.

The first run creates `.venv` inside the project and downloads dependencies. Wait for installation to finish; the GUI opens afterward. Keep the project in a writable folder. Subsequent runs reuse the environment. If setup fails, read the terminal message; the Windows launcher pauses to keep it visible. More setup options are in the [README](../README.md#easy-start-on-windows-and-linux).

To use an already installed Python environment instead, install with `python -m pip install -e .` from the project folder (use `python3` on Linux if needed), then run `start_opencaliper_no_venv.bat` on Windows or `sh start_opencaliper_no_venv.sh` on Linux. These launchers use your current Python and do not create `.venv` or install dependencies. See the [existing-environment instructions](../README.md#use-an-already-installed-python-environment-without-venv) for interpreter selection and setup details.

You can also run **`python run_opencaliper.py`** from the top-level project folder, or open that script in your IDE and run it with your chosen Python interpreter. Install dependencies first as described above. Add measurement paths after the script name, for example `python run_opencaliper.py examples/example.mat`. The script uses the current Python environment, including `.venv` if you explicitly select its interpreter. See [direct Python startup](../README.md#run-the-gui-directly-with-python) for details.

To open the example immediately on Linux, run:

```bash
sh start_opencaliper.sh examples/example.mat
```

On Windows, either drag `examples\example.mat` onto the batch launcher or run:

```bat
start_opencaliper.bat examples\example.mat
```

## Load and display signals

1. Click **Open files** and select `examples/example.mat`, or drop the file into the Variable Explorer.
2. Expand the file entry using **+**. Four channel entries appear.
3. Drag `Channel1` into the plot, or double-click the channel to add it to the active tab's first plot.

You can also drop channels from the measurement explorer onto a plot's signal list. This works in Time, Spectrum and S Parameter analyses, including calculating an FFT when dropping a time signal into Spectrum. Drag one or more rows within the list to reorder them, or copy channels between subplot lists. The first row is drawn in front of other curves on the same Y axis. The legend follows the list order. Existing channels are moved rather than duplicated, and ordering is preserved by Undo/Redo and saved workspaces. Dropping a channel into another analysis retains it in the source analysis.
4. Add another channel to compare traces. The sidebar beside the plot lists the signals displayed there.
5. Use **Fit both axes** if you cannot see the complete trace.

The explorer is shared by all analysis tabs. Its filter searches signal entries. Loading time-domain data makes its channels available without adding every channel to a plot. Frequency-domain recordings, including ESRP MAT files, automatically plot their channels in a Spectrum tab. For paired waveform files, open the `.wvf` and keep its matching `.hdr` beside it.

## Navigate and organize

Use the mouse wheel to zoom. Select **Pan** to move the view by dragging, or **Rectangle zoom** to select an area. **Zoom in**, **Zoom out** and **Fit both axes** provide toolbar alternatives. Plots in a tab synchronize their horizontal ranges.

**Add plot** creates another subplot in the current tab. Drag the dividers to change plot heights or sidebar widths. **New Time Analysis** creates an independent time-domain tab. **New Spectrum Analysis** creates an empty frequency-domain tab accepting both time channels (calculated FFT) and receiver channels (measured spectra). Double-click a tab label to rename it. The explorer stays available when switching tabs.

Right-click a signal in a plot's sidebar to change its color, rename it locally to that plot, or assign its Y axis. Signals may use the main axis, share an additional axis, or use separate axes. Axis assignment changes display scaling, not the stored values or units. Right-click empty plot space for additional color options.

## Measure with differential cursors

Enable **Diff cursors** and left-click inside a plot to place A, then B, alternating on subsequent clicks. You can also drag either cursor. All plots in that tab use the same horizontal cursor positions. The readout shows their positions, separation and per-signal amplitude differences. For time plots it also shows `1 / |Δt|` when the separation is nonzero.

Amplitudes are linearly interpolated between source samples. A cursor outside a channel's recorded range produces an unavailable value shown as NaN. A channel with a different time range can therefore show NaN while other channels still have valid values. Cursors are a readout tool; they do not add samples to the recording.

Select a channel and click **Statistics** for minimum, maximum, peak-to-peak, mean, RMS and population standard deviation. Enabled cursors select the analysis interval; otherwise the full signal is used. Nonfinite values are excluded from statistics.

With **Diff cursors** enabled, the readout below the plots also shows live A–B statistics for each visible real-valued signal: sample count, average, RMS, minimum, maximum, peak-to-peak and population standard deviation. Move either cursor to update the results. The interval includes both bounds and works with A and B in either order. Calculations use the original samples of the displayed signal, excluding nonfinite values; boundary values are not interpolated for statistics. Spectrum pages use the selected frequency interval. Empty intervals display a message instead of a result.

## Analyze a spectrum

Select `Channel1` and click **FFT**. A general-purpose Spectrum tab opens with the selected signal. You can also start with **New Spectrum Analysis**, then drag in time channels for FFT or receiver channels for direct plotting. Drag additional source channels into its plots to calculate more spectra. FFT requires at least four finite real samples. For irregular acquisition times, explicitly enable **Resample (linear)** and select Auto or a sample rate in Hz before clicking **Recalculate**; otherwise timestamps must be uniformly spaced.

The calculation removes the mean and applies a Hann window. The vertical axis shows one-sided peak amplitude in the source unit. It is neither RMS amplitude nor power spectral density. The example's first channel has a 10 kHz sine component; the largest FFT bin will be near that frequency.

**Log X** is enabled and **Log Y** is disabled by default. This keeps measured negative dB levels visible when receiver data and calculated FFTs share a tab. Enable Log Y for positive linear amplitudes, or disable Log X for a linear frequency axis. Logarithmic axes hide nonpositive coordinates, including the zero-frequency bin. Log Y does not convert amplitudes to decibels.

If time cursors were enabled when you opened FFT, their time interval becomes the FFT input interval. Use the Spectrum tab's **Time interval** fields and **Recalculate** to change it. The cursors inside the FFT plot measure **Hz and amplitude**, not source time. Changing frequency cursors does not change which time samples enter the FFT. Cursor amplitudes interpolate between FFT bins; this does not improve frequency resolution.

## Remove views or unload data

| Action | Effect |
| --- | --- |
| Select sidebar signals and press **Delete** | Removes those curves from that plot |
| **Clear plot** | Removes all curves from that subplot |
| **×** in a plot header | Removes the subplot |
| **Clear plots** toolbar action | Clears curves in the active tab's plots |
| Close an analysis tab | Removes that tab's views |
| Select a file in the explorer and press **Delete** | Unloads the file and removes its curves from every tab |

These actions do not delete measurement files on disk. Use **Workspace → Save workspace** to retain the session, and **Edit → Undo/Redo** to recover structural edits. [Workspace details](#save-and-reopen-your-analysis) explain what is saved.

## Export and command-line use

**Export all** exports all loaded source signals, including channels not currently plotted. It exports source data, including imported frequency-domain sources and derived channels. Calculated FFT curves are not source channels. Use **Workspace → Export plot** for PNG/SVG/PDF views, or **Save workspace** for the complete session. Select an output format in the save dialog. MAT export preserves individual channel time vectors using OpenCaliper's interchange layout, described in the [MAT guide](MAT_FORMAT.md#opencaliper-mat-exports).

RAW and WVF export require real signals on identical uniform time axes. RAW accepts finite voltage/current data and starts the exported time axis at zero. WVF uses integer quantization. Conversion does not preserve all acquisition-specific metadata.

After activating the environment, the same operations are available without the GUI:

```bash
python -m opencaliper info examples/example.mat
python -m opencaliper stats examples/example.mat --signal 0
python -m opencaliper fft examples/example.mat spectrum.csv --signal 0
python -m opencaliper convert examples/example.mat output.raw
```

The channel index is zero-based and is printed by `info`. Existing outputs are refused by default. Conversion supports `--overwrite`; FFT CSV output requires a new filename. Command-line `--start` and `--stop` select source time bounds in seconds for FFT. Statistics use the channel domain: seconds for time data, Hz for an imported spectrum. [The command-line guide](COMMAND_LINE.md) covers all entry points and FFT resampling flags.

## If something does not work

- **No trace:** expand the file, add a channel, then fit both axes. On log axes, check that the relevant coordinates are positive.
- **MAT layout rejected:** compare field names, array lengths, dtypes and timing metadata with [the documented convention](MAT_FORMAT.md) and `examples/example.py`.
- **FFT rejected:** check the interval contains at least four finite real samples. For uneven timestamps, enable **Resample (linear)** in the Spectrum tab, choose **Auto** or a sample rate in Hz, and click **Recalculate**.
- **Large file feels slow:** recordings are loaded into memory. FFT and export currently run on the GUI thread and can temporarily block interaction.
- **Window will not close during loading:** wait for current imports to finish. Import cancellation is not implemented.
- **Need to report a bug:** include the command or GUI steps, error text, operating system and Python version. Reproduce it with synthetic data where possible. Keep private recordings in `measFiles/` and out of public reports.

## Further reading

Use the [documentation index](README.md) to find all guides. For file conversion, start with the [MAT convention](MAT_FORMAT.md). To understand the implementation, read the [architecture overview](ARCHITECTURE.md) and [developer guide](DEVELOPMENT.md). The optional [Doxygen reference](DOXYGEN.md) adds browsable APIs and architecture drawings; you do not need its tools to run the viewer.


## Workspace and signal tools

### Save and reopen your analysis

Use **Workspace → Save workspace** (`Ctrl+Shift+S`) to write an `.ocw` archive. **Open workspace** (`Ctrl+Shift+O`) replaces the current session; you can undo that replacement. Save your current work first if you need it later.

The archive embeds all loaded horizontal axes and samples, including derived channels. It stores original source channel names and plot-local aliases. See the [workspace format](WORKSPACE_FORMAT.md) for the schema and metadata limits. It restores tabs, subplot layout, signal colors, shared/separate axes, logarithmic settings, view ranges, cursor positions and annotations without requiring the original measurement files. Saving large recordings can take time and disk space. Spectrogram windows are temporary and can be regenerated from their source channels.

### Signal math and calculus

Open **Signal tools → Signal math**. The dialog lists channel identifiers such as `CH0` and `CH1`, including their names and units. Use these identifiers in expressions:

```text
CH0 - CH1
CH0 * CH1
abs(CH0) / 2
integrate(CH0)
differentiate(CH0)
```

Supported functions are `abs`, `sqrt`, `sin`, `cos`, `integrate` and `differentiate`; arithmetic supports `+`, `-`, `*` and `/`, parentheses and numbers. Channels in an expression must have identical timestamps. Calculus additionally requires strictly increasing timestamps. Integration is cumulative trapezoidal integration starting at zero; differentiation uses the sample time axis. Enter the output name and unit yourself; automatic physical unit algebra and implicit resampling are not performed. The result appears as a new source and curve, preserving the inputs.

### Filter a signal

**Signal tools → Filter** creates a zero-phase low-pass, high-pass or notch-filtered channel. Choose a cutoff/notch frequency in Hz. Butterworth order controls low/high-pass steepness; notch Q controls notch width. The input must have finite real values on a uniform time axis, the frequency must be below Nyquist, and the recording must contain enough samples for forward/backward filter padding. Inspect boundary transients before interpreting results. Add the original channel to the same plot to compare.

**Signal tools → Resample** creates a uniform time signal from uneven timestamps.
Choose a sample rate in Hz, or Auto for the reciprocal median input spacing.
The result uses linear interpolation over the full original interval, starting
at the first timestamp without extrapolating past the last. Inputs must contain
at least two finite real samples and strictly increasing timestamps; resolve
duplicates or invalid samples first. The output grid is limited to 100 million
samples. Interpolation does not recover missing detail or provide anti-alias
filtering when reducing the rate. Each result appears as a new signal; the
original stays unchanged. Resampling is undoable, and you can also right-click
one or more time channels and choose **Resample…**.

For an uneven acquisition, resample at a suitable rate, then use **Signal tools
→ Filter** on the new signal. The last resampled result is automatically selected
in the channel picker. To save your processed results, select one or more signals
in the explorer or a plot's signal list, right-click and choose **Export selected
signals to MAT**. Its submenu offers **Separate axes** or **One shared time
vector (t1)**, each with **Original precision** or **Single precision** amplitudes.
Single precision stores float32/complex64 amplitudes (about seven significant
digits); axes remain float64 to preserve sample spacing. Shared-time export
requires all selected signals to have identical uniform time vectors and writes
one `t1` plus `SignalN_t1` amplitudes. It does not align or resample implicitly;
prepare matching time axes first or use separate axes. Shared-time options are
disabled for frequency and S Parameter data. These options work for multiple
selected channels. The Signal tools menu also exports selected explorer channels.
Choose a filename; confirm replacing an existing file in the save dialog if
needed. Export writes the complete selected arrays rather than the zoomed or
cursor interval, using `SignalN_u` amplitudes and `SignalN_t` seconds or `SignalN_f`
Hz, plus names, units and domain metadata. The files reload directly in
OpenCaliper. Explorer export saves source channels; plot-list or curve export
saves the displayed analysis data and plot-local names, including calculated
FFT spectra or the current S Parameter representation. Exported S Parameter
display values reload as frequency spectra, avoiding a second dB/phase transform.
S Parameter complex source coefficients remain available through explorer export.

### Signal context menus

All **Signal tools** actions are also available when you right-click a signal in
the variable explorer, a plot's signal list or a plotted curve: math, resampling,
filtering, alignment, event detection, cursor-interval annotation, spectrogram
and selected MAT export. Time-only tools are disabled for imported frequency
and S Parameter channels. Processing uses source data, including when a time
source is displayed as an FFT; export from a plot still saves displayed data.
The first selected source is preselected for alignment, event detection and
spectrogram dialogs. Filtering and resampling apply the chosen settings to all
selected channels as one undoable action, preserving the original signals.
Event detection requires a Time analysis; annotations use the current analysis
page's cursor interval, as in the Signal tools menu.

### Align recordings

**Signal tools → Align recording** creates shifted copies of a selected channel or all channels in its source recording. A positive offset moves the source later in time. Choose:

- **Manual shift:** enter a time offset in seconds.
- **Cross-correlation:** choose a reference; the tool maximizes demeaned cross-correlation over the initial overlap. Inputs need uniform, matching sample rates and nonconstant overlapping data. Periodic signals can produce ambiguous alignment.
- **Rising edge:** align the first interpolated rising threshold crossing in each selected channel.

Alignment shifts timestamps; it does not resample or change amplitudes.

### Annotations and events

Position A and B, then choose **Signal tools → Annotate cursor interval** and enter a label. The annotation is placed on the first plot in the current tab. Equal cursor positions create a point marker. Annotations are included in workspaces and plot exports. Right-click empty plot space and choose **Clear annotations** to remove a plot's markers; undo can recover them.

**Detect events** finds rising/falling threshold crossings, peaks above a level, pulse boundaries (both crossing directions), or outliers whose distance from the mean exceeds the selected standard-deviation multiple. Peak separation is specified in samples. Crossing times are linearly interpolated. Events are marked on the first time plot and their timestamps appear in the readout, where they can be copied. Refine settings if more than 1,000 events are found; markers are capped to keep the interface responsive. Pulse markers show boundaries; pulse widths can be measured with cursors.

### Spectrograms

**Signal tools → Spectrogram** opens a time/frequency heatmap for the selected channel. Choose samples per segment and overlap fraction. Longer segments improve frequency resolution while reducing time resolution. Input requires finite real values and uniform timestamps. The heatmap uses a Hann window, removes each segment's mean and displays power spectral density in dB relative to one squared signal unit per Hz. The color bar controls the display range. Pan and zoom with the mouse.

### Export plots

Choose **Workspace → Export plot**, select the subplot number and save a `.png`, `.svg` or `.pdf`. Exports include the current plot view, legend, units, visible cursor markers and annotations. Enabled cursors add numeric positions and per-channel amplitude measurements below the plot. PNG output is 2,400 pixels wide with 300 DPI metadata; SVG and PDF retain vector drawing for curves and text.

### Undo and redo

Use **Edit → Undo/Redo** (`Ctrl+Z` and the platform redo shortcut) for up to 50 structural actions, including curve removal, source unload, tabs, plots, colors, axis assignments, log modes, processing results and annotations. Undo retains references to original sample arrays rather than copying them for every edit. An unloaded recording can therefore remain in memory until its undo history expires. Mouse panning, wheel zooming, cursor dragging/click placement, source selection and external exports are outside structural history. Imports must finish before undoing or opening a workspace.

### Large recordings

Plots already use automatic peak-preserving display downsampling and clip curves to the visible horizontal range. Numerical operations continue to use full-resolution samples.

For data larger than convenient RAM capacity, open a NumPy `.npy` array containing rows of samples: column zero is time in seconds and each following column is one real numeric channel. A float64 array avoids converting the time column. For example:

```python
import numpy as np

# Allocate an on-disk array; fill it incrementally from your acquisition reader.
array = np.lib.format.open_memmap('large.npy', mode='w+', dtype='float64',
                                shape=(10_000_000, 3))
# Fill every row: array[:, 0] = times; array[:, 1:] = channel_samples
# Use bounded slices when writing large acquisitions.
array.flush()
```

After filling every row, open `large.npy` through **Open files**. The source arrays retain memory-mapped backing, and the operating system brings file pages into memory as accessed. Validation, fitting and processing still scan samples; filtering, FFT, derived channels and workspace loading can allocate full arrays. Existing MAT/MDF and other format readers still load their data into memory. Keep mapped files available and unchanged while using them.


### FFT input errors

FFT needs at least four real, finite samples on a uniform time axis. If an error
reports too few samples, widen **Time interval** in the Spectrum tab, or disable it to
use the full recording, then click **Recalculate**. A channel whose initial FFT
failed is retained for this retry. Enabled time-domain differential cursors set
the initial FFT interval, so closely spaced cursors can select too few samples.

For NaN/Inf errors, select a continuous interval without invalid values. The
viewer does not silently drop or fill missing samples, since doing so can change
the sample spacing and spectrum. Complex-valued data requires explicit
preprocessing before this real-valued FFT.

For **uneven timestamps**, enable **Resample (linear)** in the Spectrum tab, leave
**Sample rate** at **Auto (median interval)** or enter a rate in Hz, and click
**Recalculate**. This also retries channels that failed to appear initially.

FFT controls are pinned above the plots and cannot be collapsed by dragging the
plot/readout divider. If uneven samples prevent a trace from appearing, dismiss
the error message and click **Enable resampling and recalculate** in that
Spectrum tab. This explicitly enables linear interpolation and retries pending
signals using the selected rate (Auto by default). You can also check
**Resample (linear)** manually, adjust the rate, then click **Recalculate**.
Auto chooses the reciprocal median time interval separately for each source in
the selected interval. A specified rate applies to every channel in the tab.
The setting is saved in workspaces and follows duplicated Spectrum tabs.

Resampling linearly interpolates onto a uniform grid within the available sample
range, without modifying source timestamps or values. It does not fill NaN/Inf
amplitudes or resolve duplicate timestamps. Grid generation is limited to
10 million samples; reduce the rate or interval if that limit is exceeded.
Interpolation can attenuate high-frequency content and bridge recording gaps;
select a continuous acquisition interval where possible. A higher interpolation
rate does not create measured bandwidth, and linear interpolation is not an
anti-alias filter for reducing the sample rate.

The Python API supports `fft(signal, resample=True, sample_rate=1000)`;
`sample_rate=None` selects Auto. Command-line example:

```bash
opencaliper fft recording.mf4 spectrum.csv --signal 0 --resample --sample-rate 1000
```

Omit `--sample-rate` for Auto. Resampling is opt-in in all interfaces.


## ESRP receiver frequency spectra

Open a MAT file containing `freq` and one or more of `avg`, `peak` (legacy `pk`), `qpk`. The viewer
uses the current **Spectrum** tab, or creates one if needed, and immediately plots each available detector as
**Average**, **Peak**, or **Quasipeak**. These are measured spectra, so no FFT is
performed. The horizontal axis is frequency, and differential cursors show Hz
and Δf. **Statistics** analyzes amplitudes over the selected frequency interval.

Each detector must be a real row or column vector matching `freq`. Frequencies
must be finite, nonnegative and strictly increasing; nonuniform sweeps are
supported and displayed without automatic decimation. Amplitudes, including
negative dB values, are preserved. Log X is enabled initially; Log Y stays off.
Uncheck Log X for a linear frequency axis or to display a zero-frequency point.

By default, `freq` is interpreted in Hz. If your MATLAB script stores kHz, MHz or
GHz, add `freq_unit = 'MHz'` (or the appropriate unit) before saving. Optional
`unit = 'dBm'` labels all detector amplitudes; `avg_unit`, `peak_unit` and `qpk_unit`
can override it individually. Files without unit metadata have unlabeled
amplitude units. The viewer does not infer dBm versus dBµV or convert levels.

Native OpenCaliper MAT conversion and `.ocw` workspaces preserve the frequency
domain. Use MAT when exporting spectra; time-only MDF/RAW/WVF exports reject
frequency-domain channels. Time filters, alignment, spectrograms and FFT require
time-domain sources; they do not reinterpret receiver frequency bins as seconds.

### Rename a signal in a plot

Right-click a curve or its signal entry beside the plot and select
**Rename signal…**. You can also right-click empty plot space and use the
**Rename signal** submenu. The new name appears in the plot sidebar, legend,
separate-axis labels, cursor readout and exported plot. It affects that subplot;
other plots and original source names remain unchanged. Undo/redo and saved
workspaces preserve these display names. Double-click the tab title to rename
the **Spectrum** tab itself.


## Place cursors after zooming

Enable **Diff cursors**, then left-click inside a plot to place **A** at that
horizontal position. The next left-click places **B**, then subsequent clicks
alternate A/B. This brings off-screen cursors back into the zoomed view. The
status bar identifies which cursor the next click will place.

The sequence is shared across subplots in one tab and independent between tabs.
Turning Diff cursors off and on restarts with A. Placement works in time, FFT
and Spectrum tabs, including logarithmic frequency axes. Existing cursor
positions still synchronize across the tab's plots. Dragging cursors, panning,
rectangle zooming and right-click context menus continue to work; drag gestures
do not consume an A/B placement click.


## Unified Spectrum analyses

Use **New Time Analysis** for source waveforms and **New Spectrum Analysis** for
frequency plots. Spectrum tabs accept both calculated FFTs and measured receiver
spectra, including together in one subplot (use separate Y axes for unlike units).
The **FFT** toolbar action opens a Spectrum tab and adds the selected channel.

- Drag a time channel from the explorer to a Spectrum plot to compute its FFT.
- Drag a receiver channel to plot its measured values without an FFT.
- Drop a receiver MAT file directly onto a Spectrum plot to load and display its
  detectors in that subplot. Time recordings dropped there are transformed too.
- **Time interval**, **Resample (linear)**, sample rate and **Recalculate** affect
  calculated FFTs only; measured frequency vectors and amplitudes stay unchanged.

ESRP files support `peak` as the primary peak-vector name; `pk` remains a legacy
alias. If both occur, `peak` is used once. `avg` and `qpk` remain optional. Old
saved FFT pages restore as Spectrum analyses with their settings and curves.


### Optional MAT date/time metadata

Acquisition date/time does not determine the signal's horizontal axis. Recognized
`recording_timestamp` or `date`/`time` fields are read when available. Missing,
malformed, ambiguous or differently formatted metadata is ignored without an
error or warning, using 1970-01-01 as the unknown-date default. This applies to
acquisition, native OpenCaliper and ESRP MAT layouts. Invalid sample intervals or
horizontal sample coordinates still need to be corrected.


## Hide and show plotted signals

Each channel in a plot's sidebar has a checkbox. Uncheck it to hide that trace;
check it to show it again. Select one or more sidebar entries and press **Space**
to toggle each selected trace. **Delete** still removes the curves from that plot.
Visibility is local to a subplot: hiding a trace does not unload it, alter its
source data, or hide it in another plot.

Hidden traces are excluded from cursor readouts and **Fit both axes** bounds.
Legend visibility toggles and sidebar checkboxes stay synchronized. Visibility
changes support undo/redo and are saved in workspaces; old workspaces default to
all traces visible. Data export still includes loaded sources, even hidden ones.

Cursor positions, differences, reciprocal time intervals and amplitudes now use
scientific notation with an explicit exponent, for example `1e-6 s` and `6.4e1 Hz`.
The on-plot A/B labels and exported cursor measurements use the same notation.

## Application logo and taskbar icon

OpenCaliper includes a cyan caliper/amber waveform logo as its window and
application icon. Windows startup sets a distinct application identity for taskbar
grouping. The logo is packaged with the application and works with each launcher.

Linux desktops may require an application-menu entry to associate a Wayland
window with its icon. Optionally create one using the same interpreter that runs
OpenCaliper:

```bash
.venv/bin/python scripts/create_desktop_launcher.py
```

For an existing environment use `python` or `python3` instead. This explicitly
writes `opencaliper.desktop` under `$XDG_DATA_HOME/applications`, defaulting to
`~/.local/share/applications`. It points to this checkout, its logo and the current
interpreter; keep them in place. Launch **OpenCaliper** from the application menu
and pin that entry. Existing entries are preserved unless `--overwrite` is given;
`--output path` allows writing the entry somewhere else. The application does not
install or replace desktop entries automatically.

Windows shortcuts pinned previously to Python may retain their shortcut icon;
unpin the old shortcut if it continues to identify the Python interpreter.


## Version and license information

**Help → About OpenCaliper** shows the installed version and source location.
**Help → Licenses and notices** displays project notices and available dependency
license texts. These are included in standalone Windows builds too.
