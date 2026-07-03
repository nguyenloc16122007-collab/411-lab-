import sys
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QApplication, QMainWindow


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"


class KhachHangWindow(QMainWindow):
    def __init__(self, current_user: dict | None = None):
        super().__init__()

        self.current_user = current_user or {}
        self.current_customer_id = self.current_user.get("id", "")
        self.current_customer_phone = self.current_user.get("phone", "")

        ui_path = UI_DIR / "KhachHang.ui"
        uic.loadUi(ui_path, self)

        self.setup_window_size()
        self.setup_scroll_area()

        QTimer.singleShot(0, self.fit_scroll_area)

    def setup_window_size(self):
        screen = QApplication.primaryScreen()

        if screen is None:
            self.resize(1180, 760)
            return

        available_geometry = screen.availableGeometry()
        width = min(1280, int(available_geometry.width() * 0.92))
        height = min(820, int(available_geometry.height() * 0.9))

        self.resize(width, height)
        self.move(
            available_geometry.x() + (available_geometry.width() - width) // 2,
            available_geometry.y() + (available_geometry.height() - height) // 2
        )

    def setup_scroll_area(self):
        if not hasattr(self, "scrollArea"):
            return

        self.scrollArea.setWidgetResizable(False)
        self.scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def fit_scroll_area(self):
        if hasattr(self, "scrollArea"):
            self.scrollArea.setGeometry(self.centralwidget.rect())

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "scrollArea"):
            self.scrollArea.setGeometry(self.centralwidget.rect())


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = KhachHangWindow()
    window.showMaximized()

    sys.exit(app.exec())
