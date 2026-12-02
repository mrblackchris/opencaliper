"""Standalone startup and a noninteractive release-bundle smoke test."""
import json
import os
from pathlib import Path
import sys
import tempfile
import traceback


def self_test(report):
    """Exercise bundled GUI/resources, dynamic converters and plots without a display.

    Results go to JSON because Windows windowed executables do not have stdout.
    Source and installed-package runs use synthetic data just like frozen runs.
    """
    report = Path(report).resolve()
    result = {'status': 'failed', 'python': sys.version.split()[0], 'platform': sys.platform,
              'frozen': bool(getattr(sys, 'frozen', False))}
    window = None
    try:
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        import importlib
        import numpy as np
        from scipy.io import savemat
        from PySide6 import QtCore, QtWidgets as Q
        from .core import Signal, Recording, load, export
        from .analysis import fft
        from .converterscripts.formats import FORMATS
        from .gui import Window
        from .branding import configure_windows_identity
        configure_windows_identity()
        app = Q.QApplication.instance() or Q.QApplication([])
        app.setApplicationName('opencaliper')
        app.setDesktopFileName('opencaliper')
        time = np.arange(1024)/1024
        source = Recording([Signal('Voltage', time, np.sin(2*np.pi*64*time), 'V')])
        for format in FORMATS.values():
            for module in (format.reader, format.writer):
                if module: importlib.import_module('.'+module, 'opencaliper.converterscripts')
        with tempfile.TemporaryDirectory(prefix='OpenCaliper release check ') as folder:
            folder = Path(folder)
            checked = []
            for extension in ('mat', 'mf4', 'mdf', 'raw', 'wvf'):
                path = folder/('signal.'+extension)
                export(source, path)
                restored = load(path)
                assert restored.signals, f'No channels in {extension}'
                np.testing.assert_allclose(restored.signals[0].values, source.signals[0].values, atol=1e-4)
                checked.append(extension)
            path = folder/'columns.npy'
            np.save(path, np.column_stack((time, source.signals[0].values)))
            assert len(load(path).signals) == 1
            checked.append('npy')
            import struct
            values = np.array([0.,1.,0.,-1.], dtype='<f4')
            header = bytearray(140)
            struct.pack_into('<4I',header,0,140,1,1,4)
            struct.pack_into('<dd',header,32,.001,0.)
            struct.pack_into('<II',header,48,2,1)
            path = folder/'scope.bin'
            path.write_bytes(struct.pack('<2s2sII',b'AG',b'10',180,1)+header+
                             struct.pack('<IHHI',12,1,4,16)+values.tobytes())
            np.testing.assert_allclose(load(path).signals[0].values,values)
            checked.append('bin')
            import hdf5storage
            path = folder/'hdf.mat'
            hdf5storage.savemat(str(path),dict(signal_0_name='HDF',signal_0_unit='V',
                                signal_0_time=time,signal_0_values=source.signals[0].values),
                                format='7.3',appendmat=False)
            np.testing.assert_allclose(load(path).signals[0].values,source.signals[0].values)
            checked.append('mat-v7.3')
            path = folder/'paired.mat'
            savemat(path, dict(Signal1_t=time, Signal1_u=source.signals[0].values,
                               Signal2_f=[1e6, 2e6], Signal2_u=[-40., -30.]))
            paired = load(path)
            assert [s.domain for s in paired.signals] == ['time', 'frequency']
            np.testing.assert_allclose(paired.signals[0].values, source.signals[0].values)
            checked.append('mat-paired')
            from .converterscripts.pairedexport import write as write_paired
            shared = folder/'shared.mat'; write_paired(source, shared, axis_mode='shared_time')
            np.testing.assert_allclose(load(shared).signals[0].values, source.signals[0].values)
            checked.append('mat-shared-t1')
            single = folder/'single.mat'; write_paired(source, single, single_precision=True)
            single_signal = load(single).signals[0]
            assert single_signal.values.dtype == np.dtype('float32')
            np.testing.assert_array_equal(single_signal.time, source.signals[0].time)
            checked.append('mat-single-precision')
            from .processing import resampled, uniform, filtered
            prepared = resampled(source.signals[0], 2000)
            assert np.isclose(uniform(prepared), 2000)
            prepared = filtered(prepared, 'lowpass', 100)
            path = folder/'processed.mat'; write_paired(Recording([prepared]), path)
            np.testing.assert_allclose(load(path).signals[0].values, prepared.values)
            checked.append('resample-filter-mat')
            path = folder/'scope.csv'
            path.write_text('Time [ms];Voltage [V]\nMeasurement comment\n0,0;1,25\n2,5;2,75\n', encoding='utf-8')
            csv_recording = load(path)
            np.testing.assert_allclose(csv_recording.signals[0].time, [0., .0025])
            np.testing.assert_allclose(csv_recording.signals[0].values, [1.25, 2.75])
            checked.append('csv')
            path = folder/'emc.csv'
            path.write_text('Frequency;QPK Level;PK+ Level;AVG Level;Polarization\n'
                            'MHz;dBµV/m;dBµV/m;dBµV/m;\n'
                            '30,0;12,1;18,0;0,8;V\n31,0;11,0;17,0;0,1;V\n', encoding='utf-8-sig')
            from .converterscripts.conversion import convert_one, create_template, Converter
            converted = convert_one(path, folder/'emc paired.mat')
            assert len(load(converted).signals) == 3
            assert load(converted).signals[0].unit == 'dBµV/m'
            # Verify editable external scripts work with the bundled interpreter.
            script = create_template(folder/'user_reader.py')
            numeric = folder/'custom.unknown'; numeric.write_text('0,1\n1,2\n', encoding='utf-8')
            custom_output = convert_one(numeric, folder/'custom paired.mat', Converter('Custom', script=script))
            np.testing.assert_array_equal(load(custom_output).signals[0].values, [1, 2])
            checked.extend(['emc-csv', 'converter-script'])
            import h5py
            path = folder/'scope.h5'
            with h5py.File(path, 'w') as file:
                file['FileType/KeysightH5FileType'] = np.bytes_('Keysight Waveform')
                for index in (1, 2):
                    group = file.create_group(f'Waveforms/Channel {index}')
                    group.attrs.update(XOrg=0., XInc=.001, YInc=.25, YOrg=1.,
                                       NumPoints=4, XUnits='Second', YUnits='Volt')
                    group[f'Channel {index}Data'] = np.array([-2, 0, 2, 4], dtype=np.int16)
            scope = load(path)
            assert len(scope.signals) == 2
            np.testing.assert_allclose(scope.signals[0].values, [.5, 1., 1.5, 2.])
            checked.append('h5')
            networks = []
            for ports in (2, 4):
                path = folder/f'network.s{ports}p'
                pairs = ' '.join(f'{i+1} 0' for i in range(ports*ports))
                path.write_text(f'# MHz S RI R 75\n1 {pairs}\n2 {pairs}\n', encoding='utf-8')
                network = load(path)
                assert len(network.signals) == ports*ports
                assert all(s.domain == 'sparameter' for s in network.signals)
                networks.append(network)
                checked.append(f's{ports}p')
            path = folder/'receiver.mat'
            savemat(path, dict(freq=np.arange(1,5)*1e6, avg=[-50.,-40.,-45.,-55.], peak=[-40.,-30.,-35.,-45.]))
            receiver = load(path)
            assert [s.name for s in receiver.signals] == ['Average', 'Peak']
            assert all(s.domain == 'frequency' for s in receiver.signals)
            f, a = fft(source.signals[0])
            assert abs(f[int(np.argmax(a))]-64) < 1e-6
            window = Window()
            def fail(message): raise RuntimeError(message)
            window.error = fail
            window.show(); app.processEvents()
            converter = window.open_converter()
            converter.add_files([str(numeric)])
            converter.select_script(script)
            converter.start()
            deadline = QtCore.QElapsedTimer(); deadline.start()
            while converter.busy and deadline.elapsed() < 10000:
                app.processEvents(); QtCore.QThread.msleep(1)
            assert not converter.busy and len(converter.outputs) == 1, 'Converter window did not produce MAT'
            converter.close()
            assert not window.windowIcon().isNull(), 'Packaged logo is missing'
            window.loaded(source); window.add_signal(0, window.plots[0])
            window.set_signal_visibility(window.plots[0], [0], False)
            assert not window.plots[0].curves[0].isVisible()
            window.set_signal_visibility(window.plots[0], [0], True)
            window.set_signal_style(window.plots[0], [0], dict(width=2, line='Dashed', marker='Circle', size=4))
            assert window.plots[0].cursors[0].zValue() > window.plots[0].curves[0].zValue()
            for extension in ('png', 'svg', 'pdf'):
                path = folder/('plot.'+extension)
                window.export_plot_to(window.plots[0], path)
                assert path.stat().st_size > 100
            window.loaded(receiver)
            assert window.workspace.kind == 'spectrum'
            plot = window.plots[0]
            window.apply_axis_settings(plot, 'x', None, 1e6, 4e6, True, True)
            window.apply_axis_settings(plot, 'y', None, -80., 0., False, True)
            window.zoom_by(.5)
            np.testing.assert_allclose(plot.physical_x_range(), [1e6, 4e6])
            np.testing.assert_allclose(plot.physical_y_range(), [-80., 0.])
            archive = folder/'session.ocw'; window.save_workspace(archive)
            window.open_workspace(archive)
            assert window.workspace.kind == 'spectrum'
            assert window.workspace.x_locked and window.plots[0].y_locked
            window.loaded(networks[0])
            assert window.workspace.kind == 'sparameter'
            window.workspace.representation.setCurrentText('Phase (degrees)')
            chart = window.show_smith_chart(window.workspace)
            assert len(chart.traces) == 2
            app.processEvents()
            window.export_plot_to(chart.plot, folder/'smith.svg')
            chart.close()
            window.save_workspace(archive); window.open_workspace(archive)
            assert window.workspace.sparameter_representation == 'Phase (degrees)'
            assert window.signals[max(window.signals)].reference_impedance == 75
            from .release_info import license_documents
            assert license_documents(), 'License documents are missing'
            result.update(status='ok', converters=checked, receiver=True, fft=True,
                          gui=True, icon=True, plot_exports=['png','svg','pdf'], workspace=True,
                          sparameters=True, smith_chart=True, axis_settings=True)
    except Exception:
        result['error'] = traceback.format_exc()
    finally:
        if window is not None:
            window.close()
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(result, indent=2), encoding='utf-8')
    return 0 if result['status'] == 'ok' else 1


def main(args=None):
    args = list(sys.argv[1:] if args is None else args)
    if args and args[0] == '--self-test':
        if len(args) != 2: return 2
        return self_test(args[1])
    from .gui import run
    return run(args)
