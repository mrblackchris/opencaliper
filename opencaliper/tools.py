"""Interactive processing, annotations, spectrograms and plot export."""
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets as Q
import pyqtgraph as pg
from .core import Signal, Recording
from . import processing
from .display import scientific


class ToolsMixin:
    """GUI-thread actions for processing, plot annotations and image/vector export."""
    def init_tools(self):
        file = self.menuBar().addMenu('Workspace')
        file.addAction('Save workspace…', lambda: self.save_workspace()).setShortcut('Ctrl+Shift+S')
        file.addAction('Open workspace…', lambda: self.open_workspace()).setShortcut('Ctrl+Shift+O')
        file.addAction('Export plot…', self.export_plot)
        tools = self.menuBar().addMenu('Signal tools')
        self.add_signal_tools(tools)
        help_menu = self.menuBar().addMenu('Help')
        help_menu.addAction('About OpenCaliper', self.about)
        help_menu.addAction('Licenses and notices', self.show_licenses)

    def about(self):
        from .release_info import version
        Q.QMessageBox.about(self, 'About OpenCaliper',
                            f'OpenCaliper {version()}\nOpen-source signal viewer and analyzer.\n'
                            'GPL-3.0-only\nhttps://github.com/mrblackchris/opencaliper\n'
                            'See Help → Licenses and notices for bundled license texts.')

    def show_licenses(self):
        from .release_info import license_documents
        documents = license_documents()
        dialog = Q.QDialog(self); dialog.setWindowTitle('Licenses and notices'); dialog.resize(850,600)
        layout = Q.QVBoxLayout(dialog)
        choices = Q.QComboBox(); choices.addItems(documents)
        text = Q.QPlainTextEdit(); text.setReadOnly(True)
        choices.currentTextChanged.connect(lambda key: text.setPlainText(documents[key]))
        if documents: text.setPlainText(documents[choices.currentText()])
        layout.addWidget(choices); layout.addWidget(text)
        buttons = Q.QDialogButtonBox(Q.QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        dialog.exec(); dialog.deleteLater()

    def form(self,title,fields):
        """Show a modal form and return acceptance, keeping supplied widgets alive.

        Controls are detached before deferred dialog deletion so callers can read
        their values after return. This applies on acceptance and cancellation.
        """
        dialog = Q.QDialog(self); dialog.setWindowTitle(title)
        layout = Q.QFormLayout(dialog)
        for label,widget in fields: layout.addRow(label,widget)
        buttons = Q.QDialogButtonBox(Q.QDialogButtonBox.StandardButton.Ok | Q.QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addRow(buttons)
        try:
            return dialog.exec() == Q.QDialog.DialogCode.Accepted
        finally:
            # Callers read these controls after this helper returns. Detach
            # them before destroying the dialog, which otherwise owns them.
            for _, widget in fields:
                widget.setParent(None)
            dialog.deleteLater()

    def channel_combo(self):
        box = Q.QComboBox()
        for i,s in self.signals.items(): box.addItem(f'CH{i}: {s.name} [{s.unit}]',i)
        item = self.list.currentItem()
        if item and item.parent(): box.setCurrentIndex(box.findData(item.data(0,QtCore.Qt.ItemDataRole.UserRole)))
        return box

    def derived(self,signal):
        """Register a materialized result and display it in a matching-domain tab."""
        self.loaded(Recording([signal],'Derived signals'))
        kind = {'frequency': 'spectrum', 'sparameter': 'sparameter'}.get(signal.domain, 'time')
        if self.workspace.kind != kind: self.add_analysis(kind)
        if not self.plots: self.add_plot()
        self.add_signal(self.next_signal_id-1,self.plots[0])

    def math_dialog(self):
        if not self.signals: self.error('Load signals first'); return
        expression = Q.QLineEdit(); expression.setPlaceholderText('CH0 - CH1; integrate(CH0); differentiate(CH0)')
        name = Q.QLineEdit('Math'); unit = Q.QLineEdit()
        channels = Q.QPlainTextEdit('\n'.join(f'CH{i} = {s.name} [{s.unit}]' for i,s in self.signals.items()))
        channels.setReadOnly(True)
        if self.form('Signal math',[('Channels',channels),('Expression',expression),('Name',name),('Output unit',unit)]):
            try: self.derived(processing.expression(expression.text(),{f'CH{i}':s for i,s in self.signals.items()},name.text(),unit.text()))
            except Exception as exc: self.error(str(exc))

    def resample_dialog(self, indices=None):
        """Create new uniform time channels, staging all selected results first."""
        if not self.signals: self.error('Load signals first'); return
        channel = self.channel_combo()
        rate = Q.QDoubleSpinBox(); rate.setDecimals(9); rate.setRange(0, 1e15)
        rate.setSpecialValueText('Auto (median source rate)'); rate.setSuffix(' Hz')
        note = Q.QLabel('Uses the full signal and linear interpolation without extrapolation.\n'
                        'No anti-alias filtering; reducing the rate may alias high frequencies.\n'
                        'A new signal is created; the original is preserved.')
        note.setWordWrap(True)
        fields = [('Channels', Q.QLabel('\n'.join(self.signals[i].name for i in indices)))] if indices else [('Channel', channel)]
        if not self.form('Resample to uniform sample rate', fields+[('Sample rate', rate), ('', note)]): return
        try:
            selected = indices if indices else [channel.currentData()]
            results = [processing.resampled(self.signals[i], rate.value() or None) for i in selected]
            for signal in results: self.derived(signal)
            self.list.setCurrentItem(self.signal_items[self.next_signal_id-1])
        except Exception as exc: self.error(str(exc))

    def add_signal_export_menu(self, parent, indices=None, plot=None):
        """Offer independent/shared axes and amplitude precision in every export menu."""
        menu = parent.addMenu('Export selected signals to MAT')
        for axis_mode, label in [('per_signal', 'Separate axes'), ('shared_time', 'One shared time vector (t1)')]:
            if axis_mode == 'shared_time': menu.addSeparator()
            for single, precision in [(False, 'Original precision'), (True, 'Single precision')]:
                action = menu.addAction(f'{label} — {precision}…')
                action.triggered.connect(lambda checked=False, mode=axis_mode, single=single:
                                         self.export_selected_mat(indices, plot, mode, single))
                action.setData(axis_mode)
        def update():
            selected = indices if indices is not None else [item.data(0, QtCore.Qt.ItemDataRole.UserRole)
                       for item in self.list.selectedItems() if item.parent() is not None]
            signals = [plot.display_signals[i] if plot is not None else self.signals[i] for i in selected]
            for action in menu.actions():
                if not action.isSeparator():
                    action.setEnabled(bool(signals) and (action.data() != 'shared_time' or all(s.domain == 'time' for s in signals)))
        menu.aboutToShow.connect(update)
        update()
        return menu

    def add_signal_tools(self, menu, indices=None, plot=None):
        """Use the same action inventory in the menu bar and signal context menus."""
        actions = [('Signal math…', self.math_dialog, False),
                   ('Resample…', lambda: self.resample_dialog(indices), True),
                   ('Filter…', lambda: self.filter_dialog(indices), True),
                   ('Align recording…', self.align_dialog, True),
                   ('Detect events…', self.event_dialog, True),
                   ('Annotate cursor interval…', self.annotate_dialog, False),
                   ('Spectrogram…', self.spectrogram_dialog, True)]
        for label, callback, time_only in actions:
            action = menu.addAction(label)
            action.triggered.connect(lambda checked=False, fn=callback: self.run_signal_tool(fn, indices))
            if indices:
                action.setEnabled(not time_only or all(self.signals[i].domain == 'time' for i in indices))
                if label == 'Detect events…' and self.workspace.kind != 'time': action.setEnabled(False)
                if label in ('Align recording…', 'Detect events…', 'Spectrogram…'):
                    action.setToolTip('Opens with the first selected source channel preselected.')
        self.add_signal_export_menu(menu, indices, plot)

    def run_signal_tool(self, callback, indices=None):
        """Preselect the context channel before opening the existing tool dialog."""
        if indices: self.list.setCurrentItem(self.signal_items[indices[0]])
        callback()

    def export_selected_mat(self, indices=None, plot=None, axis_mode='per_signal', single_precision=False):
        """Export selected full-resolution source or displayed channels in paired MAT."""
        from .converterscripts.pairedexport import write
        from pathlib import Path
        if indices is None:
            indices = [item.data(0, QtCore.Qt.ItemDataRole.UserRole)
                       for item in self.list.selectedItems() if item.parent() is not None]
        if not indices: self.error('Select one or more signals to export'); return
        path, _ = Q.QFileDialog.getSaveFileName(self, 'Export selected signals', '', 'MAT files (*.mat)')
        if not path: return
        if not path.lower().endswith('.mat'): path += '.mat'
        try:
            signals = []
            for index in dict.fromkeys(indices):
                s = plot.display_signals[index] if plot is not None else self.signals[index]
                name = self.display_name(plot, index) if plot is not None else s.name
                # Displayed dB/phase values are spectra, not complex network coefficients.
                domain = 'frequency' if plot is not None and s.domain == 'sparameter' else s.domain
                reference = None if domain != s.domain else s.reference_impedance
                signals.append(Signal(name, s.time, s.values, s.unit, domain, reference))
            write(Recording(signals), path, overwrite=Path(path).exists(),
                  axis_mode=axis_mode, single_precision=single_precision)
            self.statusBar().showMessage(f'Exported {len(signals)} signals to {path}')
        except Exception as exc: self.error(str(exc))

    def explorer_signal_menu(self, pos):
        """Offer processing and MAT export for selected explorer channels."""
        item = self.list.itemAt(pos)
        if item is None or item.parent() is None: return
        if not item.isSelected(): self.list.setCurrentItem(item)
        indices = [i.data(0, QtCore.Qt.ItemDataRole.UserRole)
                   for i in self.list.selectedItems() if i.parent() is not None]
        menu = Q.QMenu(self)
        self.add_signal_tools(menu, indices)
        try: menu.exec(self.list.viewport().mapToGlobal(pos))
        finally: menu.deleteLater()

    def filter_dialog(self, indices=None):
        if not self.signals: self.error('Load signals first'); return
        channel = self.channel_combo(); kind = Q.QComboBox(); kind.addItems(['lowpass','highpass','notch'])
        frequency = Q.QDoubleSpinBox(); frequency.setDecimals(6); frequency.setRange(0.000001,1e15); frequency.setValue(50); frequency.setSuffix(' Hz')
        order = Q.QSpinBox(); order.setRange(1,12); order.setValue(4)
        quality = Q.QDoubleSpinBox(); quality.setRange(0.1,10000); quality.setValue(30)
        channels = [('Channels', Q.QLabel('\n'.join(self.signals[i].name for i in indices)))] if indices else [('Channel', channel)]
        if self.form('Zero-phase filter',channels+[('Type',kind),('Cutoff / notch',frequency),('Butterworth order',order),('Notch Q',quality)]):
            try:
                selected = indices if indices else [channel.currentData()]
                results = [processing.filtered(self.signals[i],kind.currentText(),frequency.value(),order.value(),quality.value()) for i in selected]
                for signal in results: self.derived(signal)
            except Exception as exc: self.error(str(exc))

    def align_dialog(self):
        if not self.signals: self.error('Load signals first'); return
        source = self.channel_combo(); reference = self.channel_combo()
        mode = Q.QComboBox(); mode.addItems(['Manual shift','Cross-correlation','Rising edge'])
        shift = Q.QDoubleSpinBox(); shift.setDecimals(12); shift.setRange(-1e15,1e15); shift.setSuffix(' s')
        level = Q.QDoubleSpinBox(); level.setRange(-1e15,1e15); level.setDecimals(8)
        whole = Q.QCheckBox('Shift every channel from the source recording'); whole.setChecked(True)
        if not self.form('Align recording',[('Source',source),('Reference',reference),('Method',mode),('Manual offset',shift),('Edge threshold',level),('',whole)]): return
        try:
            s,r = self.signals[source.currentData()],self.signals[reference.currentData()]
            if s.domain != 'time' or (mode.currentIndex() != 0 and r.domain != 'time'):
                raise ValueError('Recording alignment requires time-domain samples')
            offset = shift.value()
            if mode.currentIndex() == 1: offset = processing.aligned(s,r).time[0]-s.time[0]
            if mode.currentIndex() == 2:
                a,b = processing.events(s,'rising',level.value()),processing.events(r,'rising',level.value())
                if not len(a) or not len(b): raise ValueError('Both channels need a rising threshold crossing')
                offset = b[0]-a[0]
            ids = [source.currentData()]
            if whole.isChecked(): ids = next(ids for root,ids in self.files.values() if source.currentData() in ids)
            if any(self.signals[i].domain != 'time' for i in ids):
                raise ValueError('Cannot time-shift a recording containing frequency-domain channels')
            shifted = [Signal(f'{self.signals[i].name} shifted {offset:+g} s',self.signals[i].time+offset,self.signals[i].values,self.signals[i].unit) for i in ids]
            start = self.next_signal_id; self.loaded(Recording(shifted,'Aligned recording'))
            if self.workspace.kind != 'time': self.add_analysis()
            if not self.plots: self.add_plot()
            for i in range(start,self.next_signal_id): self.add_signal(i,self.plots[0])
        except Exception as exc: self.error(str(exc))

    def draw_annotation(self,plot,annotation):
        if not hasattr(plot,'annotations'): plot.annotations = []; plot.annotation_items = []
        a,b,text = annotation
        plot.annotations.append(list(annotation))
        if plot.log_x and (a <= 0 or b <= 0): return
        if a == b:
            item = pg.InfiniteLine(plot.x_to_scene(a),angle=90,pen=pg.mkPen('#90e0ef'),label=text)
        else:
            item = pg.LinearRegionItem([plot.x_to_scene(a),plot.x_to_scene(b)],movable=False,brush=(80,180,220,35))
        plot.addItem(item,ignoreBounds=True)
        label = pg.TextItem(text,color='#90e0ef',anchor=(0,0)); label.setPos(plot.x_to_scene(a),plot.viewRange()[1][1])
        plot.addItem(label,ignoreBounds=True)
        plot.annotation_items.extend([item,label])

    def update_annotation_labels(self, plot, bounds):
        for label in getattr(plot, 'annotation_items', [])[1::2]:
            label.setPos(label.pos().x(), bounds[1])

    def annotate_dialog(self):
        if not self.plots: self.error('Add a plot first'); return
        text,ok = Q.QInputDialog.getText(self,'Annotation','Label for the current A–B cursor interval:')
        if ok and text.strip(): self.draw_annotation(self.plots[0],[*sorted(self.cursor_positions),text.strip()])

    def clear_annotations(self,plot):
        for item in getattr(plot,'annotation_items',[]): plot.removeItem(item)
        plot.annotations = []; plot.annotation_items = []

    def event_dialog(self):
        if self.workspace.kind != 'time': self.error('Use a time analysis tab to detect events'); return
        if not self.signals or not self.plots: self.error('Load a signal and add a plot first'); return
        channel = self.channel_combo(); kind = Q.QComboBox(); kind.addItems(['rising','falling','peaks','pulses','outliers'])
        threshold = Q.QDoubleSpinBox(); threshold.setRange(-1e15,1e15); threshold.setDecimals(8); threshold.setValue(1)
        distance = Q.QSpinBox(); distance.setRange(1,100000000); distance.setValue(1)
        if not self.form('Detect events',[('Channel',channel),('Type',kind),('Threshold (outliers: std multiples)',threshold),('Peak separation (samples)',distance)]): return
        try:
            times = processing.events(self.signals[channel.currentData()],kind.currentText(),threshold.value(),distance.value())
            if len(times)>1000: raise ValueError(f'{len(times)} events found; refine the threshold to show at most 1000 markers')
            for t in times: self.draw_annotation(self.plots[0],[float(t),float(t),kind.currentText()])
            self.readout.setPlainText(f'{len(times)} {kind.currentText()} events (seconds):\n'+'\n'.join(f'{t:.12g}' for t in times))
        except Exception as exc: self.error(str(exc))

    def spectrogram_dialog(self):
        if not self.signals: self.error('Load signals first'); return
        channel = self.channel_combo(); segment = Q.QSpinBox(); segment.setRange(4,1048576); segment.setValue(256)
        overlap = Q.QDoubleSpinBox(); overlap.setRange(0,0.99); overlap.setSingleStep(0.05); overlap.setValue(0.5)
        if not self.form('Spectrogram',[('Channel',channel),('Samples per segment',segment),('Overlap fraction',overlap)]): return
        try:
            s = self.signals[channel.currentData()]
            t,f,power = processing.spectrogram(s,segment.value(),overlap.value())
            dialog = Q.QDialog(self); dialog.setWindowTitle(f'Spectrogram — {s.name}'); dialog.resize(1000,650)
            layout = Q.QVBoxLayout(dialog)
            graphics = pg.GraphicsLayoutWidget(); layout.addWidget(graphics)
            plot = graphics.addPlot(); plot.setLabel('bottom','Time',units='s'); plot.setLabel('left','Frequency',units='Hz')
            image = pg.ImageItem(axisOrder='row-major'); plot.addItem(image); image.setImage(power,autoLevels=True)
            dt = (segment.value()-int(segment.value()*overlap.value()))/processing.uniform(s)
            df = f[1]-f[0]
            image.setRect(QtCore.QRectF(t[0]-dt/2,f[0]-df/2,len(t)*dt,len(f)*df))
            color = pg.ColorBarItem(values=(float(power.max()-100),float(power.max())),colorMap=pg.colormap.get('viridis'),label=f'PSD dB re 1 {s.unit or "unit"}²/Hz')
            color.setImageItem(image,insert_in=plot)
            layout.addWidget(Q.QLabel('Hann window · Per-segment mean removed · Power spectral density · Drag to pan, wheel to zoom'))
            dialog.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
            self.dialogs.append(dialog); dialog.destroyed.connect(lambda: self.dialogs.remove(dialog) if dialog in self.dialogs else None)
            dialog.show()
        except Exception as exc: self.error(str(exc))

    def export_plot(self):
        if not self.plots: self.error('Add a plot first'); return
        number,ok = Q.QInputDialog.getInt(self,'Export plot','Plot number:',1,1,len(self.plots))
        if not ok: return
        path,_ = Q.QFileDialog.getSaveFileName(self,'Export plot','','PNG (*.png);;SVG (*.svg);;PDF (*.pdf)')
        if not path: return
        try: self.export_plot_to(self.plots[number-1],path)
        except Exception as exc: self.error(str(exc))

    def export_plot_to(self,plot,path):
        """Render a subplot to PNG, SVG or PDF, including labels and cursor values.

        PNG width is 2400 pixels with 300 DPI metadata. Vector formats retain
        scene drawing. Plot-local aliases and visible annotations are included.
        Uses GUI objects and must run on the GUI thread; existing output is replaced.
        """
        from pathlib import Path
        from PySide6 import QtSvg
        suffix = Path(path).suffix.lower()
        size = QtCore.QSize(2400,1400)
        if suffix == '.png':
            device = QtGui.QImage(size,QtGui.QImage.Format.Format_ARGB32); device.fill(plot.backgroundBrush().color())
        elif suffix == '.svg':
            device = QtSvg.QSvgGenerator(); device.setFileName(str(path)); device.setSize(size); device.setViewBox(QtCore.QRect(QtCore.QPoint(),size))
        elif suffix == '.pdf':
            device = QtGui.QPdfWriter(str(path)); device.setResolution(300)
            device.setPageSize(QtGui.QPageSize(QtGui.QPageSize.PageSizeId.A4)); device.setPageOrientation(QtGui.QPageLayout.Orientation.Landscape)
        else: raise ValueError('Choose .png, .svg or .pdf')
        painter = QtGui.QPainter(device)
        try:
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            width, height = device.width(), device.height()
            footer = []
            page = plot.workspace
            if page.cursors_visible:
                from .analysis import cursor_values
                a,b = page.cursor_positions
                axis_unit = 's' if page.kind == 'time' else 'Hz'
                footer.append(f'A = {scientific(a)} {axis_unit}   B = {scientific(b)} {axis_unit}   Δ = {scientific(b-a)} {axis_unit}')
                for index, s in plot.display_signals.items():
                    if index in plot.hidden_signals or np.iscomplexobj(s.values): continue
                    values = cursor_values(s,a,b)
                    footer.append(f'{self.display_name(plot, index)}: A {scientific(values["a"])}  B {scientific(values["b"])}  ΔY {scientific(values["delta"])} {s.unit}')
            font = QtGui.QFont(); font.setPixelSize(max(14,int(width/100)))
            footer_height = min(height/3, (len(footer)+1)*width/70) if footer else 0
            painter.fillRect(QtCore.QRectF(0,0,width,height),plot.backgroundBrush())
            from pyqtgraph.exporters.Exporter import Exporter
            exporter = Exporter(plot.plotItem)
            tick_font = Q.QApplication.font()
            tick_font.setPixelSize(QtGui.QFontInfo(tick_font).pixelSize())
            painter.setFont(tick_font)
            try:
                exporter.setExportMode(True,dict(antialias=True,background=plot.backgroundBrush().color(),
                                                 painter=painter,resolutionScale=width/plot.width()))
                plot.scene().render(painter,QtCore.QRectF(0,0,width,height-footer_height),exporter.getSourceRect())
            finally: exporter.setExportMode(False)
            painter.setFont(font)
            painter.setPen(plot.getAxis('bottom').textPen())
            if footer:
                painter.drawText(QtCore.QRectF(20,height-footer_height,width-40,footer_height),
                                 QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignTop,
                                 '\n'.join(footer))
        finally: painter.end()
        if suffix == '.png':
            device.setDotsPerMeterX(11811); device.setDotsPerMeterY(11811)
            if not device.save(str(path)): raise OSError('Could not save PNG')
        self.statusBar().showMessage(f'Exported {path}')
