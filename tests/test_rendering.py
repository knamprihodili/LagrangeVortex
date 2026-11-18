import os
import unittest
from unittest.mock import patch
import numpy as np

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pyqtgraph as pg
from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtWidgets import QApplication
from src.items import ParticleItem, ContourLayer


class RenderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.view = pg.PlotWidget(background='black')
        self.view.resize(320, 320)
        self.view.hideAxis('left')
        self.view.hideAxis('bottom')
        self.view.setRange(xRange=(-1, 1), yRange=(-1, 1), padding=0)
        self.particles = ParticleItem(5.5)
        self.particles.setBrush(pg.mkBrush(255, 0, 0, 100))
        self.view.addItem(self.particles, ignoreBounds=True)
        self.view.show()
        self.app.processEvents()

    def tearDown(self):
        self.view.close()
        self.view.deleteLater()

    def render(self, ratio=1):
        image = QImage(320 * ratio, 320 * ratio, QImage.Format.Format_RGBA8888)
        image.setDevicePixelRatio(ratio)
        image.fill(0)
        p = QPainter(image)
        self.view.render(p, QRectF(0, 0, 320, 320))
        p.end()
        return np.frombuffer(image.constBits().asstring(image.sizeInBytes()), dtype=np.uint8).reshape(320 * ratio, 320 * ratio, 4)

    def test_particles_keep_size_and_add_light(self):
        self.particles.setData(np.array([0.0]), np.array([0.0]))
        first = self.render()[:, :, 0]
        self.view.setRange(xRange=(-0.1, 0.1), yRange=(-0.1, 0.1), padding=0)
        zoomed = self.render()[:, :, 0]
        self.assertGreater(np.count_nonzero(first), 10)
        self.assertEqual(np.count_nonzero(first), np.count_nonzero(zoomed))
        self.particles.setData(np.zeros(2), np.zeros(2))
        overlap = self.render()[:, :, 0]
        self.assertGreater(overlap.max(), first.max() * 1.8)

    def test_particles_follow_pan_and_ignore_invalid_positions(self):
        self.particles.setData(np.array([0.0, np.nan, np.inf, 1e100]), np.zeros(4))
        self.assertGreater(self.render()[:, :, 0].max(), 0)
        self.view.setRange(xRange=(2, 4), yRange=(2, 4), padding=0)
        self.assertEqual(self.render()[:, :, 0].max(), 0)
        self.view.setRange(xRange=(-1, 1), yRange=(-1, 1), padding=0)
        self.assertGreater(self.render()[:, :, 0].max(), 0)

    def test_particles_scale_with_pixel_density(self):
        self.particles.setData(np.zeros(1), np.zeros(1))
        normal = self.render()[:, :, 0]
        dense = self.render(2)[:, :, 0]
        normal_width = np.ptp(np.nonzero(normal > 10)[1]) + 1
        dense_width = np.ptp(np.nonzero(dense > 10)[1]) + 1
        self.assertLessEqual(abs(dense_width - 2 * normal_width), 2)

    def test_contours_reuse_cache_and_refresh(self):
        curve = pg.IsocurveItem(np.array([[-1., -1.], [1., 1.]]), level=0, pen=pg.mkPen('green'))
        curve.setPos(-1, -1)
        layer = ContourLayer([curve], 1, 1)
        self.view.addItem(layer)
        self.render()
        with patch.object(curve, 'paint', wraps=curve.paint) as paint:
            self.render()
            self.render()
            paint.assert_not_called()
            self.view.setRange(xRange=(-2, 2), yRange=(-2, 2), padding=0)
            self.render()
            self.assertGreater(paint.call_count, 0)
            paint.reset_mock()
            curve.setData(np.array([[-1., 1.], [-1., 1.]]))
            layer.update()
            self.render()
            self.assertGreater(paint.call_count, 0)


if __name__ == '__main__':
    unittest.main()
