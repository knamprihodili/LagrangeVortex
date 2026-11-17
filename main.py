import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor
from src.engine import LagrangePhysics
from src.renderer import SimulationWindow
import src.config as cfg

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # темная тема для стандартных виджетов Qt
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(25, 28, 34))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Base, QColor(18, 20, 24))
    palette.setColor(QPalette.ColorRole.Button, QColor(38, 42, 50))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
    app.setPalette(palette)

    engine = LagrangePhysics(num_particles=cfg.N_PARTICLES, mu=cfg.PRESETS["Земля - Луна"]["mu"])
    win = SimulationWindow(engine)
    win.show()
    sys.exit(app.exec())