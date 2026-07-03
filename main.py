import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from login_window import LoginWindow


BASE_DIR = Path(__file__).resolve().parent
APP_QSS_PATH = BASE_DIR / "styles" / "app.qss"


def load_app_stylesheet(app: QApplication):
    if APP_QSS_PATH.exists():
        app.setStyleSheet(APP_QSS_PATH.read_text(encoding="utf-8"))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    load_app_stylesheet(app)

    window = LoginWindow()
    window.show()

    sys.exit(app.exec())
