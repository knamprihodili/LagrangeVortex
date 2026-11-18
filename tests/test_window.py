import os
import unittest
from unittest.mock import patch
import numpy as np

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtGui import QPalette
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton
from main import set_theme
from src.engine import LagrangePhysics
from src.renderer import SimulationWindow


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        set_theme(cls.app)

    def setUp(self):
        np.random.seed(42)
        self.engine = LagrangePhysics(256)
        self.window = SimulationWindow(self.engine)
        self.window.timer.stop()
        self.window.diagnostic_timer.stop()

    def tearDown(self):
        self.window.contour_timer.stop()
        self.window.close()
        self.window.deleteLater()

    def test_cloud_button_keeps_spread(self):
        button = next(b for b in self.window.findChildren(QPushButton) if b.text() == 'Облака в L4 и L5')
        button.click()
        self.assertGreater(np.std(self.engine.x[:128]), 0.04)
        np.testing.assert_array_equal(self.engine.jacobi_error(), 0.0)

    def test_contours_wait_for_slider_release(self):
        slider = self.window.slider_mu
        iso = self.window.contours[0]
        with patch.object(iso, 'setData', wraps=iso.setData) as update:
            slider.setSliderDown(True)
            slider.setValue(150)
            slider.setValue(200)
            QTest.qWait(180)
            update.assert_not_called()
            self.assertFalse(iso.isVisible())
            slider.setSliderDown(False)
            update.assert_called_once()
        np.testing.assert_array_equal(iso.data, self.engine.potential(*self.window.grid))
        self.assertTrue(iso.isVisible())

    def test_contours_debounce_keyboard_changes(self):
        iso = self.window.contours[0]
        with patch.object(iso, 'setData', wraps=iso.setData) as update:
            for value in (150, 200, 250):
                self.window.slider_mu.setValue(value)
            update.assert_not_called()
            QTest.qWait(180)
            update.assert_called_once()
        np.testing.assert_array_equal(iso.data, self.engine.potential(*self.window.grid))

    def test_critical_levels_use_engine_potential(self):
        for iso, key in zip(self.window.separatrices, ['L1', 'L2', 'L3']):
            self.assertAlmostEqual(iso.level, self.engine.potential(*self.window.points[key]))

    def test_fullscreen_shortcuts_with_child_focus(self):
        self.window.show()
        self.window.activateWindow()
        self.window.slider_mu.setFocus()
        self.app.processEvents()
        QTest.keyClick(self.window.slider_mu, Qt.Key.Key_F11)
        self.assertTrue(self.window.isFullScreen())
        QTest.keyClick(self.window.slider_mu, Qt.Key.Key_F11)
        self.assertFalse(self.window.isFullScreen())
        self.window.fullscreen_button.click()
        self.assertTrue(self.window.isFullScreen())
        QTest.keyClick(self.window.slider_mu, Qt.Key.Key_Escape)
        self.assertFalse(self.window.isFullScreen())
        QTest.keyClick(self.window.slider_mu, Qt.Key.Key_Escape)
        self.assertTrue(self.window.isVisible())

    def test_fullscreen_restores_maximized_window(self):
        self.window.showMaximized()
        self.app.processEvents()
        self.window.toggle_fullscreen()
        self.window.leave_fullscreen()
        self.assertTrue(self.window.isMaximized())

    def test_text_contrast(self):
        def luminance(color):
            channels = np.array(color.getRgbF()[:3])
            linear = np.where(channels <= 0.04045, channels / 12.92, ((channels + 0.055) / 1.055)**2.4)
            return np.dot(linear, [0.2126, 0.7152, 0.0722])

        palette = self.app.palette()
        roles = QPalette.ColorRole
        pairs = [(roles.WindowText, roles.Window), (roles.Text, roles.Base),
                 (roles.ButtonText, roles.Button), (roles.ToolTipText, roles.ToolTipBase),
                 (roles.HighlightedText, roles.Highlight)]
        for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
            for text, background in pairs:
                light = luminance(palette.color(group, text))
                dark = luminance(palette.color(group, background))
                self.assertGreater((light + 0.05) / (dark + 0.05), 4.5)


if __name__ == '__main__':
    unittest.main()
