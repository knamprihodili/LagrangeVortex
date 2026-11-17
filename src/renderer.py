import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor, QFont
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QSlider, QLabel, QGroupBox, QComboBox, QCheckBox
)
import src.config as cfg

pg.setConfigOptions(antialias=True)


class AdditiveScatter(pg.ScatterPlotItem):
    def paint(self, p, *args):
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        super().paint(p, *args)


class SimulationWindow(QMainWindow):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.setWindowTitle("Точки Лагранжа (ограниченная задача трех тел)")
        self.resize(1250, 820)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        # график
        self.view = pg.GraphicsLayoutWidget()
        self.view.setBackground('#07090e')
        layout.addWidget(self.view, stretch=1)

        self.plot = self.view.addPlot()
        self.plot.setXRange(-1.55, 1.55)
        self.plot.setYRange(-1.35, 1.35)
        self.plot.setAspectLocked(True)
        self.plot.hideAxis('left')
        self.plot.hideAxis('bottom')

        # сетка для линий уровня потенциала
        self.grid_n = 220
        self.extent = 1.65
        scale = (2.0 * self.extent) / (self.grid_n - 1)

        self.contours = []
        pen_iso = pg.mkPen(color=(70, 170, 230, 45), width=1.0)
        for _ in range(14):
            c = pg.IsocurveItem(pen=pen_iso)
            c.setPos(-self.extent, -self.extent)
            c.setScale(scale)
            c.setZValue(-10)
            self.plot.addItem(c)
            self.contours.append(c)

        # сепаратрисы через L1, L2, L3
        self.separatrices = []
        pen_sep = pg.mkPen(color=(130, 210, 255, 110), width=1.4, style=Qt.PenStyle.DashLine)
        for _ in range(3):
            c = pg.IsocurveItem(pen=pen_sep)
            c.setPos(-self.extent, -self.extent)
            c.setScale(scale)
            c.setZValue(-9)
            self.plot.addItem(c)
            self.separatrices.append(c)

        # частицы
        self.scatter = AdditiveScatter(size=cfg.PARTICLE_SIZE, pen=None)
        self.plot.addItem(self.scatter)

        # массивные тела (pxMode=False чтобы масштабировались при зуме)
        self.bodies_glow = AdditiveScatter(pxMode=False, pen=None)
        self.bodies_core = pg.ScatterPlotItem(pxMode=False, pen=None)
        self.bodies_glow.setZValue(5)
        self.bodies_core.setZValue(6)
        self.plot.addItem(self.bodies_glow)
        self.plot.addItem(self.bodies_core)

        # точки L1-L5
        self.l_dots = self.plot.plot(
            [], [], pen=None, symbol='+', symbolSize=10,
            symbolPen=pg.mkPen('#ff5e7e', width=1.5)
        )
        self.l_dots.setZValue(7)

        self.l_text = {}
        for name in ["L1", "L2", "L3", "L4", "L5"]:
            t = pg.TextItem(text=name, color='#ff9eb5', anchor=(0.5, 1.3))
            t.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            t.setZValue(8)
            self.plot.addItem(t)
            self.l_text[name] = t

        self.plot.scene().sigMouseClicked.connect(self.on_click)

        # боковая панель
        layout.addWidget(self.init_ui())

        self.apply_preset("Земля - Луна")

        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // cfg.FPS)

    def init_ui(self):
        panel = QWidget()
        panel.setFixedWidth(290)
        vbox = QVBoxLayout(panel)

        # выбор системы
        grp_sys = QGroupBox("Система")
        l_sys = QVBoxLayout(grp_sys)
        self.combo_preset = QComboBox()
        self.combo_preset.addItems(cfg.PRESETS.keys())
        self.combo_preset.currentTextChanged.connect(self.apply_preset)
        l_sys.addWidget(self.combo_preset)
        vbox.addWidget(grp_sys)

        # параметр масс
        grp_mu = QGroupBox("Приведенная масса μ")
        l_mu = QVBoxLayout(grp_mu)

        self.lbl_mu = QLabel()
        l_mu.addWidget(self.lbl_mu)

        self.slider_mu = QSlider(Qt.Orientation.Horizontal)
        self.slider_mu.setRange(5, 3000)
        self.slider_mu.valueChanged.connect(self.on_slider_mu)
        l_mu.addWidget(self.slider_mu)

        self.lbl_status = QLabel()
        self.lbl_status.setWordWrap(True)
        l_mu.addWidget(self.lbl_status)

        self.chk_coriolis = QCheckBox("Учитывать силу Кориолиса")
        self.chk_coriolis.setChecked(True)
        self.chk_coriolis.toggled.connect(self.on_coriolis_toggle)
        l_mu.addWidget(self.chk_coriolis)

        vbox.addWidget(grp_mu)

        # начальные условия
        grp_init = QGroupBox("Начальное распределение")
        l_init = QVBoxLayout(grp_init)

        b_troj = QPushButton("Облака в L4 и L5")
        b_troj.clicked.connect(self.engine.spawn_trojans)
        l_init.addWidget(b_troj)

        b_l1 = QPushButton("Поток через L1")
        b_l1.clicked.connect(self.engine.spawn_l1_stream)
        l_init.addWidget(b_l1)

        b_horse = QPushButton("Кольцо (орбиты-подковы)")
        b_horse.clicked.connect(self.engine.spawn_horseshoe)
        l_init.addWidget(b_horse)

        vbox.addWidget(grp_init)

        # info = QLabel("ЛКМ по графику — добавить частицы\nКолесико — масштаб")
        # info.setStyleSheet("color: #888; font-size: 11px;")
        # vbox.addWidget(info)

        vbox.addStretch()
        return panel

    def apply_preset(self, name):
        p = cfg.PRESETS[name]
        self.engine.mu = p["mu"]

        self.slider_mu.blockSignals(True)
        self.slider_mu.setValue(int(p["mu"] * 10000))
        self.slider_mu.blockSignals(False)

        r, g, b = p["p_color"]
        self.scatter.setBrush(pg.mkBrush(r, g, b, cfg.PARTICLE_ALPHA))

        self.m1_style = (p["m1_color"], p["m1_size"])
        self.m2_style = (p["m2_color"], p["m2_size"])

        self.update_scene()
        if "двойная" in name.lower():
            self.engine.spawn_l1_stream()
        else:
            self.engine.spawn_trojans()

    def on_slider_mu(self, val):
        self.engine.mu = val / 10000.0
        self.update_scene()

    def on_coriolis_toggle(self, checked):
        self.engine.k_cor = 1.0 if checked else 0.0

    def update_scene(self):
        mu = self.engine.mu
        self.lbl_mu.setText(f"μ = {mu:.5f}  (μ_кр = {cfg.MU_ROUTH:.5f})")

        if mu < cfg.MU_ROUTH:
            self.lbl_status.setText("L4, L5 устойчивы (условие Рауса выполнено)")
            self.lbl_status.setStyleSheet("color: #4cd137;")
        else:
            self.lbl_status.setText("L4, L5 неустойчивы (μ > μ_кр)")
            self.lbl_status.setStyleSheet("color: #e84118;")

        c1, s1 = self.m1_style
        c2, s2 = self.m2_style
        w1, w2 = s1 * 0.0042, s2 * 0.0042
        x1, x2 = -mu, 1.0 - mu

        self.bodies_core.setData(
            x=[x1, x2], y=[0.0, 0.0],
            size=[w1, w2],
            brush=[pg.mkBrush(QColor(c1)), pg.mkBrush(QColor(c2))]
        )

        # ореол вокруг планет
        gx, gy, gs, gb = [], [], [], []
        for px, col, w in [(x1, c1, w1), (x2, c2, w2)]:
            for mult, alpha in [(1.45, 90), (2.1, 45), (3.1, 20)]:
                gx.append(px)
                gy.append(0.0)
                gs.append(w * mult)
                qc = QColor(col)
                qc.setAlpha(alpha)
                gb.append(pg.mkBrush(qc))

        self.bodies_glow.setData(x=gx, y=gy, size=gs, brush=gb)

        pts = self.engine.get_lagrange_points()
        self.l_dots.setData([p[0] for p in pts.values()], [p[1] for p in pts.values()])
        for name, (px, py) in pts.items():
            self.l_text[name].setPos(px, py)

        self.update_contours(pts)

    def update_contours(self, pts):
        mu = self.engine.mu
        lin = np.linspace(-self.extent, self.extent, self.grid_n)
        X, Y = np.meshgrid(lin, lin, indexing='ij')

        r1 = np.sqrt((X + mu)**2 + Y**2 + 1e-4)
        r2 = np.sqrt((X - 1.0 + mu)**2 + Y**2 + 1e-4)
        U = -0.5 * (X**2 + Y**2) - (1.0 - mu) / r1 - mu / r2

        u_max = -1.5 + 0.5 * mu * (1.0 - mu)
        t = np.linspace(0.045, 0.95, len(self.contours))
        levels = u_max - t**2

        for iso, lvl in zip(self.contours, levels):
            iso.setData(U, level=float(lvl))

        for iso, key in zip(self.separatrices, ["L1", "L2", "L3"]):
            px, py = pts[key]
            r1_p = np.hypot(px + mu, py)
            r2_p = np.hypot(px - 1.0 + mu, py)
            u_sep = -0.5 * (px**2 + py**2) - (1.0 - mu) / r1_p - mu / r2_p
            iso.setData(U, level=float(u_sep))

    def on_click(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            pos = ev.scenePos()
            if self.plot.sceneBoundingRect().contains(pos):
                pt = self.plot.vb.mapSceneToView(pos)
                self.engine.spawn_at(pt.x(), pt.y(), count=500)

    def tick(self):
        for _ in range(cfg.SUBSTEPS):
            self.engine.step(dt=cfg.DT)
        self.scatter.setData(self.engine.x, self.engine.y)