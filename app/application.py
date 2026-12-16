"""Application bootstrap for JAGGU AI."""

import sys
from PySide6.QtWidgets import QApplication
from core.config import AppConfig
from interface.main_window import MainWindow


def run_app() -> int:
    """Initialize configuration, Qt application, and main window."""
    config = AppConfig.from_env()
    app = QApplication(sys.argv)
    app.setApplicationName("JAGGU AI")
    window = MainWindow(config)
    window.show()
    return app.exec()
