"""Uniform resampling and selected paired-MAT export workflows."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from scipy.io import loadmat
from PySide6 import QtCore, QtWidgets as Q
from opencaliper import Signal, Recording, load
from opencaliper.processing import resampled, uniform
from opencaliper.gui import Window


class ResamplingTests(unittest.TestCase):
    def test_linear_interpolation_full_interval_and_unchanged_source(self):
        t = np.array([3., 3.1, 3.24, 3.4, 3.6])
        source = Signal('Ramp', t, 2*t+1, 'V')
        result = resampled(source, 100)
        self.assertAlmostEqual(uniform(result), 100)
        self.assertEqual(len(result.time), 61)
        np.testing.assert_allclose(result.values, 2*result.time+1)
        np.testing.assert_array_equal(source.time, t)
        self.assertLessEqual(result.time[-1], t[-1])
        automatic = resampled(source)
        self.assertAlmostEqual(uniform(automatic), 1/np.median(np.diff(t)))

    def test_invalid_inputs_and_oversized_grids(self):
        valid = Signal('test', [0, .1, .3, 1], [1, 2, 3, 4])
        for rate in (0, -1, np.nan, np.inf, 1e12):
            with self.subTest(rate=rate), self.assertRaises(ValueError): resampled(valid, rate)
        for source in (Signal('duplicate', [0, 0, 1], [1, 2, 3]),
                       Signal('missing', [0, 1], [1, np.nan]),
                       Signal('complex', [0, 1], [1j, 2j]),
                       Signal('spectrum', [1, 2], [1, 2], domain='frequency'),
                       Signal('short', [0], [1])):
            with self.assertRaises(ValueError): resampled(source, 100)


class ResampleExportWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = Q.QApplication.instance() or Q.QApplication([])

    def setUp(self):
        self.w = Window()
        t = np.arange(600)/1000
        t[1:-1] += .0001*np.sin(np.arange(598))
        self.w.loaded(Recording([Signal('Uneven', t, np.sin(2*np.pi*20*t), 'V')], 'input.mat'))
        self.w.add_signal(0, self.w.plots[0])
        self.w.show(); self.app.processEvents()
        self.errors = []; self.w.error = self.errors.append

    def tearDown(self):
        self.w.close(); self.app.processEvents()

    def test_context_menus_include_all_signal_tools_and_preselect_source(self):
        w = self.w
        w.derived(resampled(w.signals[0], 1000))
        tools = next(a.menu() for a in w.menuBar().actions() if a.text() == 'Signal tools')
        expected = {a.text() for a in tools.actions() if not a.isSeparator()}
        menu = w.axis_menu(w.plots[0], [1])
        self.assertTrue(expected.issubset({a.text() for a in menu.actions()}))
        menu.deleteLater()
        # Explorer uses the same inventory and context channel preselection.
        w.list.setCurrentItem(w.signal_items[0])
        with patch.object(w, 'align_dialog') as align:
            menu = Q.QMenu(w); w.add_signal_tools(menu, [1])
            self.assertEqual({a.text() for a in menu.actions()}, expected)
            next(a for a in menu.actions() if a.text() == 'Align recording…').trigger()
            align.assert_called_once()
            self.assertEqual(w.channel_combo().currentData(), 1)
            menu.deleteLater()

    def test_context_filter_multiple_sources_is_one_undo_action(self):
        w = self.w
        for name in ('One', 'Two'):
            w.derived(Signal(name, np.arange(600)/1000, np.sin(np.arange(600)/10), 'V'))
        menu = w.axis_menu(w.plots[0], [1, 2])
        with patch.object(w, 'form', return_value=True):
            next(a for a in menu.actions() if a.text() == 'Filter…').trigger()
        menu.deleteLater(); self.app.processEvents()
        self.assertEqual(len(w.signals), 5)
        self.assertFalse(self.errors, self.errors)
        w.undo(); self.app.processEvents()
        self.assertEqual(len(w.signals), 3)

    def test_frequency_context_retains_math_annotation_and_export(self):
        w = self.w
        w.derived(Signal('Sweep', [1., 2.], [3., 4.], domain='frequency'))
        menu = w.axis_menu(w.plots[0], [1])
        actions = {a.text(): a for a in menu.actions()}
        for name in ('Filter…', 'Resample…', 'Align recording…', 'Detect events…', 'Spectrogram…'):
            self.assertFalse(actions[name].isEnabled())
        for name in ('Signal math…', 'Annotate cursor interval…', 'Export selected signals to MAT'):
            self.assertTrue(actions[name].isEnabled())
        menu.deleteLater()

    def test_export_submenu_shared_time_and_single_precision(self):
        w = self.w
        t = np.arange(1000)/1000
        for name in ('First', 'Second'):
            w.derived(Signal(name, t, np.sin(t), 'V'))
        menu = w.axis_menu(w.plots[0], [1, 2])
        submenu = next(a.menu() for a in menu.actions() if a.text() == 'Export selected signals to MAT')
        with tempfile.TemporaryDirectory() as folder:
            for mode in ('per_signal', 'shared_time'):
                for precision in ('Original precision', 'Single precision'):
                    path = Path(folder)/(mode+precision+'.mat')
                    action = next(a for a in submenu.actions() if a.data() == mode and precision in a.text())
                    self.assertTrue(action.isEnabled())
                    with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
                        action.trigger()
                    fields = loadmat(path)
                    shared = mode == 'shared_time'
                    self.assertEqual('t1' in fields, shared)
                    self.assertEqual(fields['t1' if shared else 'Signal1_t'].dtype, np.dtype('float64'))
                    self.assertEqual(fields['Signal1_t1' if shared else 'Signal1_u'].dtype,
                                     np.dtype('float32' if precision == 'Single precision' else 'float64'))
                    self.assertEqual([s.name for s in load(path).signals], ['First', 'Second'])
        menu.deleteLater()
        self.assertFalse(self.errors, self.errors)

    def test_shared_time_rejects_mismatched_axes_and_frequency_menu_disables_it(self):
        w = self.w
        w.derived(Signal('Other', [0., .2, .4], [1., 2., 3.]))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'bad.mat'
            with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
                w.export_selected_mat([0, 1], axis_mode='shared_time')
            self.assertFalse(path.exists())
            self.assertEqual(len(self.errors), 1)
        w.derived(Signal('Spectrum', [1., 2.], [3., 4.], domain='frequency'))
        menu = w.axis_menu(w.plots[0], [2])
        submenu = next(a.menu() for a in menu.actions() if a.text() == 'Export selected signals to MAT')
        for action in submenu.actions():
            if not action.isSeparator(): self.assertEqual(action.isEnabled(), action.data() == 'per_signal')
        menu.deleteLater()

    def test_real_resample_dialog_then_filter_and_export_multiple(self):
        w = self.w
        def accept():
            dialog = Q.QApplication.activeModalWidget()
            dialog.findChild(Q.QDoubleSpinBox).setValue(1000)
            dialog.accept()
        QtCore.QTimer.singleShot(0, accept)
        w.resample_dialog([0]); self.app.processEvents()
        self.assertEqual(len(w.signals), 2)
        self.assertAlmostEqual(uniform(w.signals[1]), 1000)
        # The new result is preselected for the next processing operation.
        self.assertEqual(w.channel_combo().currentData(), 1)
        with patch.object(w, 'form', return_value=True): w.filter_dialog()
        self.assertEqual(len(w.signals), 3)
        self.assertFalse(self.errors, self.errors)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'selected.mat'
            with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
                menu = w.axis_menu(w.plots[0], [1, 2])
                next(a for a in menu.actions() if a.text() == 'Export selected signals to MAT').menu().actions()[0].trigger()
                menu.deleteLater()
            restored = load(path)
            self.assertEqual(len(restored.signals), 2)
            for index, signal in zip((1, 2), restored.signals):
                np.testing.assert_array_equal(signal.values, w.signals[index].values)
                np.testing.assert_array_equal(signal.time, w.signals[index].time)
        w.undo(); self.app.processEvents()
        self.assertEqual(len(w.signals), 2)
        w.undo(); self.app.processEvents()
        self.assertEqual(len(w.signals), 1)

    def test_spectrum_export_is_displayed_frequency_data_not_source_time(self):
        w = self.w; w.derived(resampled(w.signals[0], 1000))
        page = w.add_analysis('spectrum'); plot = page.plots[0]
        w.add_signal(1, plot); plot.signal_names[1] = 'My FFT'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'fft.mat'
            with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
                w.export_selected_mat([1], plot)
            signal = load(path).signals[0]
            self.assertEqual((signal.domain, signal.name), ('frequency', 'My FFT'))
            np.testing.assert_array_equal(signal.values, plot.display_signals[1].values)
        self.assertFalse(self.errors, self.errors)

    def test_source_multiselection_and_cancel(self):
        w = self.w; w.derived(resampled(w.signals[0], 1000))
        w.list.clearSelection()
        for item in w.signal_items.values(): item.setSelected(True)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'sources'
            with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
                w.export_selected_mat()
            self.assertEqual(len(load(path.with_suffix('.mat')).signals), 2)
        before = len(w.signals)
        with patch.object(w, 'form', return_value=False): w.resample_dialog([0])
        self.assertEqual(len(w.signals), before)
        with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=('', '')):
            w.export_selected_mat([0])
        self.assertFalse(self.errors, self.errors)

    def test_sparameter_display_export_reloads_without_transforming_twice(self):
        w = self.w
        w.loaded(Recording([Signal('S11', [1e6, 2e6], [.1j, .5], domain='sparameter')], 'network.s2p'))
        index = w.next_signal_id-1; plot = w.plots[0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'display.mat'; source = Path(folder)/'source.mat'
            with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
                w.export_selected_mat([index], plot)
            displayed = load(path).signals[0]
            self.assertEqual((displayed.domain, displayed.unit), ('frequency', 'dB'))
            np.testing.assert_array_equal(displayed.values, plot.display_signals[index].values)
            with patch.object(Q.QFileDialog, 'getSaveFileName', return_value=(str(source), '')):
                w.export_selected_mat([index])
            self.assertEqual(load(source).signals[0].domain, 'sparameter')
        self.assertFalse(self.errors, self.errors)
