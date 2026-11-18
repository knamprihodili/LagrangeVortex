import numpy as np
import pyqtgraph as pg
from PyQt6 import sip
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainter, QPixmap, QPixmapCache
from PyQt6.QtWidgets import QGraphicsItem


class ParticleItem(pg.GraphicsObject):
    def __init__(self, size):
        super().__init__()
        self.size = size
        self.positions = np.empty((0, 2))
        self.fragments = sip.array(QPainter.PixmapFragment, 0)
        self.sprite = None
        self.ratio = 1.0
        self.bounds = QRectF()
        self.setBrush(pg.mkBrush('white'))
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)

    def setBrush(self, brush):
        self.brush = brush
        self.sprite = None
        self.update()

    def setData(self, x, y):
        if len(self.positions) != len(x):
            self.positions = np.empty((len(x), 2))
            self.fragments = sip.array(QPainter.PixmapFragment, len(x))
            self.fragment_data = np.frombuffer(self.fragments, dtype=np.float64).reshape(-1, 10)
        self.positions[:, 0] = x
        self.positions[:, 1] = y
        self.update()

    def boundingRect(self):
        return self.bounds

    def viewTransformChanged(self):
        super().viewTransformChanged()
        rect = self.viewRect()
        if rect is not None:
            self.prepareGeometryChange()
            self.bounds = rect
            self.update()

    def paint(self, p, *args):
        view = self.getViewBox()
        if view is None:
            return
        dx = self.size * self.bounds.width() / max(view.width(), 1)
        dy = self.size * self.bounds.height() / max(view.height(), 1)
        rect = self.bounds.adjusted(-dx, -dy, dx, dy)
        x, y = self.positions.T
        visible = (x >= rect.left()) & (x <= rect.right()) & (y >= rect.top()) & (y <= rect.bottom())
        positions = self.positions[visible]
        if len(positions) == 0:
            return
        ratio = p.device().devicePixelRatioF()
        if self.sprite is None or self.ratio != ratio:
            self.make_sprite(ratio)
        fragments = self.fragment_data[:len(positions)]
        fragments[:, :2] = pg.functions.transformCoordinates(p.deviceTransform(), positions.T).T
        fragments[:, 2:] = [0, 0, self.sprite.width(), self.sprite.height(), 1, 1, 0, 1]
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        p.resetTransform()
        p.scale(1 / ratio, 1 / ratio)
        p.drawPixmapFragments(self.fragments[:len(positions)], self.sprite)

    def make_sprite(self, ratio):
        self.ratio = ratio
        diameter = self.size * ratio
        side = int(np.ceil(diameter)) + 2
        self.sprite = QPixmap(side, side)
        self.sprite.fill(Qt.GlobalColor.transparent)
        p = QPainter(self.sprite)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.brush)
        offset = (side - diameter) / 2
        p.drawEllipse(QRectF(offset, offset, diameter, diameter))
        p.end()


class ContourLayer(pg.GraphicsObject):
    def __init__(self, curves, extent, scale):
        super().__init__()
        self.curves = curves
        self.bounds = QRectF(-extent - scale, -extent - scale, 2 * extent + 3 * scale, 2 * extent + 3 * scale)
        self.setZValue(-10)
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.setCacheMode(QGraphicsItem.CacheMode.DeviceCoordinateCache)
        QPixmapCache.setCacheLimit(max(QPixmapCache.cacheLimit(), 65536))

    def boundingRect(self):
        return self.bounds

    def paint(self, p, *args):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for curve in self.curves:
            p.save()
            p.setWorldTransform(curve.sceneTransform(), True)
            curve.paint(p)
            p.restore()
