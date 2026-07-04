import json
import hashlib
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QLineEdit, QToolButton

import data_store
from ui_utils import apply_auth_window_size, open_window_with_geometry


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
DB_TEST_DIR = BASE_DIR / "db_test"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def load_accounts() -> dict:
    return data_store.load_accounts()


def is_same_identifier(input_value: str, account_value) -> bool:
    if account_value is None:
        return False

    return input_value.strip().lower() == str(account_value).strip().lower()


def find_customer(identifier: str):
    data = load_accounts()

    for customer in data.get("customers", []):
        if (
            is_same_identifier(identifier, customer.get("phone"))
            or is_same_identifier(identifier, customer.get("email"))
        ):
            return customer

    return None


def find_employee(identifier: str):
    data = load_accounts()

    for employee in data.get("employees", []):
        if (
            is_same_identifier(identifier, employee.get("username"))
            or is_same_identifier(identifier, employee.get("phone"))
            or is_same_identifier(identifier, employee.get("email"))
        ):
            return employee

    return None


def is_inactive_employee(user: dict) -> bool:
    status = str(user.get("status", "")).strip().lower()
    position = str(user.get("position", "")).strip().lower()
    inactive_values = {
        "inactive",
        "locked",
        "lock",
        "disabled",
        "đã khóa",
        "da khoa",
        "khóa",
        "khoa",
        "ngừng hoạt động",
        "ngung hoat dong",
    }
    return status in inactive_values or position in inactive_values


class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        login_ui_path = UI_DIR / "login.ui"

        if not login_ui_path.exists():
            QMessageBox.critical(
                self,
                "Lỗi giao diện",
                f"Không tìm thấy file login.ui tại:\n{login_ui_path}"
            )
            raise FileNotFoundError(login_ui_path)

        uic.loadUi(str(login_ui_path), self)
        apply_auth_window_size(self)

        self.setWindowTitle("411+ Lab - Đăng nhập")

        self.current_user = None
        self.next_window = None
        self.is_password_visible = False

        self.check_required_objects()
        self.setup_ui()
        self.connect_events()

    def check_required_objects(self):
        required_objects = [
            "txt_kh_phone_login",
            "txt_kh_password_login",
            "btn_kh_login",
            "btn_goto_register",
            "checkbox_nv_login"
        ]

        missing_objects = []

        for object_name in required_objects:
            if not hasattr(self, object_name):
                missing_objects.append(object_name)

        if missing_objects:
            message = "Thiếu objectName trong file login.ui:\n\n"
            message += "\n".join(missing_objects)
            message += "\n\nMở Qt Designer và kiểm tra lại objectName."

            QMessageBox.critical(self, "Lỗi objectName", message)
            raise AttributeError(message)

    def setup_ui(self):
        self.txt_kh_password_login.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_kh_phone_login.setPlaceholderText("Nhập email, SĐT hoặc tên đăng nhập")
        self.setup_password_toggle_button()

        logo_paths = [
            BASE_DIR / "logo.png",
            BASE_DIR / "assets" / "logo.png",
            UI_DIR / "logo.png"
        ]

        if hasattr(self, "lbl_logo"):
            for logo_path in logo_paths:
                if logo_path.exists():
                    pixmap = QPixmap(str(logo_path))
                    self.lbl_logo.setPixmap(pixmap)
                    self.lbl_logo.setScaledContents(True)
                    break

    def setup_password_toggle_button(self):
        self.btn_toggle_password_login = QToolButton(self.txt_kh_password_login)
        self.btn_toggle_password_login.setText("Hiện")
        self.btn_toggle_password_login.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_password_login.setCheckable(True)
        self.btn_toggle_password_login.setToolTip("Hiện mật khẩu")

        self.btn_toggle_password_login.setStyleSheet("""
            QToolButton {
                border: none;
                background: transparent;
                color: #6B4F3F;
                font-size: 11px;
                padding: 0px;
            }

            QToolButton:hover {
                color: #2F1F16;
                font-weight: bold;
            }
        """)

        button_height = max(24, self.txt_kh_password_login.sizeHint().height() - 4)
        self.btn_toggle_password_login.setFixedSize(45, button_height)

        self.txt_kh_password_login.setTextMargins(
            0,
            0,
            self.btn_toggle_password_login.width() + 8,
            0
        )

        self.txt_kh_password_login.installEventFilter(self)
        self.update_password_button_position()

    def update_password_button_position(self):
        if not hasattr(self, "btn_toggle_password_login"):
            return

        line_edit_rect = self.txt_kh_password_login.rect()
        button_width = self.btn_toggle_password_login.width()
        button_height = self.btn_toggle_password_login.height()

        x = line_edit_rect.right() - button_width - 4
        y = (line_edit_rect.height() - button_height) // 2

        self.btn_toggle_password_login.move(x, y)

    def eventFilter(self, watched_object, event):
        if watched_object == self.txt_kh_password_login and event.type() == QEvent.Type.Resize:
            self.update_password_button_position()

        return super().eventFilter(watched_object, event)

    def connect_events(self):
        self.btn_kh_login.clicked.connect(self.handle_login)
        self.btn_goto_register.clicked.connect(self.open_register)

        self.txt_kh_phone_login.returnPressed.connect(self.handle_login)
        self.txt_kh_password_login.returnPressed.connect(self.handle_login)

        self.btn_toggle_password_login.clicked.connect(self.toggle_password_visibility)

    def toggle_password_visibility(self):
        self.is_password_visible = self.btn_toggle_password_login.isChecked()

        if self.is_password_visible:
            self.txt_kh_password_login.setEchoMode(QLineEdit.EchoMode.Normal)
            self.btn_toggle_password_login.setText("Ẩn")
            self.btn_toggle_password_login.setToolTip("Ẩn mật khẩu")
        else:
            self.txt_kh_password_login.setEchoMode(QLineEdit.EchoMode.Password)
            self.btn_toggle_password_login.setText("Hiện")
            self.btn_toggle_password_login.setToolTip("Hiện mật khẩu")

    def handle_login(self):
        identifier = self.txt_kh_phone_login.text().strip()
        password = self.txt_kh_password_login.text().strip()
        is_employee_login = self.checkbox_nv_login.isChecked()

        if not identifier:
            QMessageBox.warning(
                self,
                "Thiếu thông tin",
                "Vui lòng nhập Email, SĐT hoặc tên đăng nhập."
            )
            self.txt_kh_phone_login.setFocus()
            return

        if not password:
            QMessageBox.warning(
                self,
                "Thiếu thông tin",
                "Vui lòng nhập mật khẩu."
            )
            self.txt_kh_password_login.setFocus()
            return

        try:
            if is_employee_login:
                user = find_employee(identifier)
            else:
                user = find_customer(identifier)

            if user is None:
                QMessageBox.warning(
                    self,
                    "Tài khoản không tồn tại",
                    "Không tìm thấy tài khoản phù hợp. Nếu đăng nhập nhân viên/quản trị viên, hãy tick ô nhân viên và nhập TenDangNhap."
                )
                return

            if is_employee_login and is_inactive_employee(user):
                QMessageBox.warning(
                    self,
                    "Tài khoản bị khóa",
                    "Tài khoản đã bị khóa hoặc ngừng hoạt động."
                )
                return

            password_hash = hash_password(password)
            stored_password_hash = user.get("password_hash")
            stored_plain_password = user.get("password")

            if stored_password_hash:
                password_matches = password_hash == stored_password_hash
            else:
                password_matches = bool(stored_plain_password) and password == stored_plain_password

            if not password_matches:
                QMessageBox.warning(
                    self,
                    "Sai mật khẩu",
                    "Mật khẩu không đúng. Vui lòng nhập lại."
                )
                self.txt_kh_password_login.clear()
                self.txt_kh_password_login.setFocus()
                return

            self.current_user = user
            role = user.get("role")

            QMessageBox.information(
                self,
                "Đăng nhập thành công",
                f"Xin chào {user.get('name')}!"
            )

            self.route_by_role(role)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Lỗi hệ thống",
                str(error)
            )

    def route_by_role(self, role: str):
        if role == "customer":
            from KhachHang_window import KhachHangWindow

            self.next_window = KhachHangWindow(self.current_user)
            open_window_with_geometry(self, self.next_window, mode="main", transfer=False)
            self.close()
            return

        if role == "staff":
            from staff_window import StaffWindow

            self.next_window = StaffWindow(self.current_user)
            open_window_with_geometry(self, self.next_window, mode="main", transfer=False)
            self.close()
            return

        if role == "admin":
            from admin_window import AdminWindow

            self.next_window = AdminWindow(self.current_user)
            open_window_with_geometry(self, self.next_window, mode="main", transfer=False)
            self.close()
            return

        QMessageBox.warning(
            self,
            "Lỗi phân quyền",
            f"Vai trò không hợp lệ: {role}"
        )

    def open_register(self):
        from register_window import RegisterWindow

        self.next_window = RegisterWindow()
        open_window_with_geometry(self, self.next_window, mode="auth", transfer=True)
        self.close()

    def open_ui_file(self, ui_file_name: str, title: str):
        ui_path = UI_DIR / ui_file_name

        if not ui_path.exists():
            QMessageBox.warning(
                self,
                "Không tìm thấy giao diện",
                f"Không tìm thấy file:\n{ui_path}"
            )
            return

        self.next_window = uic.loadUi(str(ui_path))
        self.next_window.setWindowTitle(title)
        self.next_window.show()

        self.close()
