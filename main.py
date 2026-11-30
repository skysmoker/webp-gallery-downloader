"""Точка входа приложения WebP Gallery Downloader."""

import sys
from pathlib import Path

from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.styles import STYLESHEET


def resource_path(relative: str) -> Path:
    """Путь к файлу ресурсов: рядом с исходниками или внутри собранного .exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("WebP Gallery Downloader")
    app.setApplicationDisplayName("WebP Gallery Downloader")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLESHEET)

    icon_path = resource_path("assets/icons/app.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
