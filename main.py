import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor
from src.engine import LagrangePhysics
from src.renderer import SimulationWindow
import src.config as cfg


def set_theme(app):
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(25, 28, 34))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Base, QColor(18, 20, 24))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(30, 33, 40))
    palette.setColor(QPalette.ColorRole.Text, QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Button, QColor(38, 42, 50))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(35, 110, 190))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(38, 42, 50))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(220, 220, 220))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(150, 158, 170))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(150, 158, 170))
    app.setPalette(palette)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    set_theme(app)

    engine = LagrangePhysics(num_particles=cfg.N_PARTICLES, mu=cfg.PRESETS["Земля - Луна"]["mu"])
    win = SimulationWindow(engine)
    win.show()
    sys.exit(app.exec())
