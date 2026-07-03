import sys
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"


class AdminWindow(QMainWindow):
    def __init__(self, current_user: dict | None = None):
        super().__init__()

        self.current_user = current_user or {}
        self.current_admin_id = self.current_user.get("id", "")
        self.current_admin_username = self.current_user.get("username", "")

        admin_ui_path = UI_DIR / "admin.ui"

        if not admin_ui_path.exists():
            QMessageBox.critical(
                self,
                "Lỗi giao diện",
                f"Không tìm thấy admin.ui tại:\n{admin_ui_path}"
            )
            raise FileNotFoundError(admin_ui_path)

        uic.loadUi(str(admin_ui_path), self)
        self.setWindowTitle("411+ Lab - Giao diện quản trị")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = AdminWindow()
    window.show()

    sys.exit(app.exec())
