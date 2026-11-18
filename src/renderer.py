import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor, QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QSlider, QLabel, QGroupBox, QComboBox
)
import src.config as cfg
from src.items import ParticleItem, ContourLayer

pg.setConfigOptions(antialias=True)


class AdditiveScatter(pg.ScatterPlotItem):
    def paint(self, p, *args):
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        super().paint(p, *args)


class SimulationWindow(QMainWindow):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.restore_maximized = False
        self.setWindowTitle("Точки Лагранжа (ограниченная задача трех тел)")
        self.resize(1250, 820)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        self.view = pg.GraphicsLayoutWidget()
        self.view.setBackground('#07090e')
        layout.addWidget(self.view, stretch=1)

        self.plot = self.view.addPlot()
        self.plot.setXRange(-1.55, 1.55)
        self.plot.setYRange(-1.35, 1.35)
        self.plot.setAspectLocked(True)
        self.plot.hideAxis('left')
        self.plot.hideAxis('bottom')

        self.grid_n = 220
        self.extent = 1.65
        scale = (2.0 * self.extent) / (self.grid_n - 1)
        lin = np.linspace(-self.extent, self.extent, self.grid_n)
        self.grid = np.meshgrid(lin, lin, indexing='ij')

        self.contours = []
        pen_iso = pg.mkPen(color=(70, 170, 230, 45), width=1.0)
        for _ in range(14):
            c = pg.IsocurveItem(pen=pen_iso)
            c.setPos(-self.extent, -self.extent)
            c.setScale(scale)
            c.setZValue(-10)
            self.contours.append(c)

        self.separatrices = []
        pen_sep = pg.mkPen(color=(130, 210, 255, 110), width=1.4, style=Qt.PenStyle.DashLine)
        for _ in range(3):
            c = pg.IsocurveItem(pen=pen_sep)
            c.setPos(-self.extent, -self.extent)
            c.setScale(scale)
            c.setZValue(-9)
            self.separatrices.append(c)

        self.background = ContourLayer(self.contours + self.separatrices, self.extent, scale)
        self.plot.addItem(self.background)

        self.scatter = ParticleItem(size=cfg.PARTICLE_SIZE)
        self.plot.addItem(self.scatter, ignoreBounds=True)

        self.bodies_glow = AdditiveScatter(pxMode=False, pen=None)
        self.bodies_core = pg.ScatterPlotItem(pxMode=False, pen=None)
        self.bodies_glow.setZValue(5)
        self.bodies_core.setZValue(6)
        self.plot.addItem(self.bodies_glow)
        self.plot.addItem(self.bodies_core)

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

        layout.addWidget(self.init_ui())

        self.fullscreen_shortcut = QShortcut(QKeySequence('F11'), self)
        self.fullscreen_shortcut.setAutoRepeat(False)
        self.fullscreen_shortcut.activated.connect(self.toggle_fullscreen)
        self.escape_shortcut = QShortcut(QKeySequence('Esc'), self)
        self.escape_shortcut.activated.connect(self.leave_fullscreen)

        self.contour_timer = QTimer(self)
        self.contour_timer.setSingleShot(True)
        self.contour_timer.setInterval(120)
        self.contour_timer.timeout.connect(self.update_contours)

        self.apply_preset("Земля - Луна")

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000 // cfg.FPS)

        self.diagnostic_timer = QTimer(self)
        self.diagnostic_timer.timeout.connect(self.update_diagnostics)
        self.diagnostic_timer.start(250)

    def init_ui(self):
        panel = QWidget()
        panel.setFixedWidth(290)
        vbox = QVBoxLayout(panel)

        grp_sys = QGroupBox("Система")
        l_sys = QVBoxLayout(grp_sys)
        self.combo_preset = QComboBox()
        self.combo_preset.addItems(cfg.PRESETS.keys())
        self.combo_preset.currentTextChanged.connect(self.apply_preset)
        l_sys.addWidget(self.combo_preset)
        vbox.addWidget(grp_sys)

        grp_mu = QGroupBox("Приведенная масса μ")
        l_mu = QVBoxLayout(grp_mu)

        self.lbl_mu = QLabel()
        l_mu.addWidget(self.lbl_mu)

        self.slider_mu = QSlider(Qt.Orientation.Horizontal)
        self.slider_mu.setRange(5, 3000)
        self.slider_mu.valueChanged.connect(self.on_slider_mu)
        self.slider_mu.sliderReleased.connect(self.update_contours)
        l_mu.addWidget(self.slider_mu)

        self.lbl_status = QLabel()
        self.lbl_status.setWordWrap(True)
        l_mu.addWidget(self.lbl_status)

        vbox.addWidget(grp_mu)

        grp_init = QGroupBox("Начальное распределение")
        l_init = QVBoxLayout(grp_init)

        b_troj = QPushButton("Облака в L4 и L5")
        b_troj.clicked.connect(lambda: self.engine.spawn_trojans())
        l_init.addWidget(b_troj)

        b_l1 = QPushButton("Поток через L1")
        b_l1.clicked.connect(self.engine.spawn_l1_stream)
        l_init.addWidget(b_l1)

        b_horse = QPushButton("Кольцо (орбиты-подковы)")
        b_horse.clicked.connect(self.engine.spawn_horseshoe)
        l_init.addWidget(b_horse)

        vbox.addWidget(grp_init)

        grp_error = QGroupBox("Ошибка интеграла Якоби")
        l_error = QVBoxLayout(grp_error)
        self.lbl_error = QLabel()
        self.lbl_error.setToolTip(
            "Изменение интеграла Якоби относительно начального значения.\n"
            "При изменении массы или распределения отсчёт начинается заново."
        )
        l_error.addWidget(self.lbl_error)
        vbox.addWidget(grp_error)

        vbox.addStretch()
        self.fullscreen_button = QPushButton("На весь экран · F11")
        self.fullscreen_button.clicked.connect(self.toggle_fullscreen)
        self.fullscreen_button.setToolTip("F11 — переключить режим, Esc — выйти из полноэкранного режима")
        vbox.addWidget(self.fullscreen_button)
        return panel

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.leave_fullscreen()
        else:
            self.restore_maximized = self.isMaximized()
            self.showFullScreen()
            self.fullscreen_button.setText("Выйти из полного экрана · F11")

    def leave_fullscreen(self):
        if not self.isFullScreen():
            return
        if self.restore_maximized:
            self.showMaximized()
        else:
            self.showNormal()
        self.fullscreen_button.setText("На весь экран · F11")

    def apply_preset(self, name):
        p = cfg.PRESETS[name]
        self.engine.set_mu(p["mu"])

        self.slider_mu.blockSignals(True)
        self.slider_mu.setValue(int(p["mu"] * 10000))
        self.slider_mu.blockSignals(False)

        r, g, b = p["p_color"]
        self.scatter.setBrush(pg.mkBrush(r, g, b, cfg.PARTICLE_ALPHA))

        self.m1_style = (p["m1_color"], p["m1_size"])
        self.m2_style = (p["m2_color"], p["m2_size"])

        self.update_scene()
        self.update_contours()
        if "двойная" in name.lower():
            self.engine.spawn_l1_stream()
        else:
            self.engine.spawn_trojans()
        self.scatter.setData(self.engine.x, self.engine.y)
        self.update_diagnostics()

    def on_slider_mu(self, val):
        self.engine.set_mu(val / 10000.0)
        self.update_scene()
        self.update_diagnostics()
        self.contour_timer.stop()
        self.background.hide()
        for iso in self.contours + self.separatrices:
            iso.hide()
        if not self.slider_mu.isSliderDown():
            self.contour_timer.start()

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

        self.points = self.engine.get_lagrange_points()
        self.l_dots.setData([p[0] for p in self.points.values()], [p[1] for p in self.points.values()])
        for name, (px, py) in self.points.items():
            self.l_text[name].setPos(px, py)

    def update_contours(self):
        self.contour_timer.stop()
        U = self.engine.potential(*self.grid)
        u_max = self.engine.potential(*self.points["L4"])
        t = np.linspace(0.045, 0.95, len(self.contours))
        levels = u_max - t**2

        for iso, lvl in zip(self.contours, levels):
            iso.setData(U, level=float(lvl))
            iso.generatePath()
            iso.show()

        for iso, key in zip(self.separatrices, ["L1", "L2", "L3"]):
            u_sep = self.engine.potential(*self.points[key])
            iso.setData(U, level=float(u_sep))
            iso.generatePath()
            iso.show()
        self.background.update()
        self.background.show()

    def update_diagnostics(self):
        error = self.engine.jacobi_error()
        median, p95, maximum = np.percentile(error, [50, 95, 100])
        self.lbl_error.setText(
            f"Медиана |ΔC|: {median:.2e}\n"
            f"95-й процентиль: {p95:.2e}\n"
            f"Максимум: {maximum:.2e}"
        )

    def on_click(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            pos = ev.scenePos()
            if self.plot.sceneBoundingRect().contains(pos):
                pt = self.plot.vb.mapSceneToView(pos)
                self.engine.spawn_at(pt.x(), pt.y(), count=500)

    def tick(self):
        for _ in range(cfg.SUBSTEPS):
            self.engine.step(dt=cfg.DT * cfg.TIME_SCALE)
        self.scatter.setData(self.engine.x, self.engine.y)
