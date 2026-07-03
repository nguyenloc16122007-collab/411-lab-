import json
import hashlib
import re
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QLineEdit, QToolButton


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
DB_TEST_DIR = BASE_DIR / "db_test"
ACCOUNTS_PATH = DB_TEST_DIR / "accounts.json"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def ensure_accounts_file():
    DB_TEST_DIR.mkdir(exist_ok=True)

    if not ACCOUNTS_PATH.exists():
        default_data = {
            "customers": [],
            "employees": []
        }

        with open(ACCOUNTS_PATH, "w", encoding="utf-8") as file:
            json.dump(default_data, file, ensure_ascii=False, indent=4)


def load_accounts() -> dict:
    ensure_accounts_file()

    with open(ACCOUNTS_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def save_accounts(data: dict):
    ensure_accounts_file()

    with open(ACCOUNTS_PATH, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def is_same_identifier(input_value: str, account_value) -> bool:
    if account_value is None:
        return False

    return input_value.strip().lower() == str(account_value).strip().lower()


def is_valid_email(email: str) -> bool:
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(pattern, email) is not None


def is_valid_phone(phone: str) -> bool:
    return phone.isdigit() and 9 <= len(phone) <= 15


def customer_phone_exists(phone: str) -> bool:
    data = load_accounts()

    for customer in data.get("customers", []):
        if is_same_identifier(phone, customer.get("phone")):
            return True

    return False


def customer_email_exists(email: str) -> bool:
    data = load_accounts()

    for customer in data.get("customers", []):
        if is_same_identifier(email, customer.get("email")):
            return True

    return False


def generate_customer_id() -> str:
    data = load_accounts()
    max_number = 0

    for customer in data.get("customers", []):
        customer_id = str(customer.get("id", ""))

        if customer_id.startswith("KH"):
            number_part = customer_id.replace("KH", "")

            if number_part.isdigit():
                max_number = max(max_number, int(number_part))

    return f"KH{max_number + 1:03d}"


class RegisterWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        register_ui_path = UI_DIR / "register.ui"

        if not register_ui_path.exists():
            QMessageBox.critical(
                self,
                "Lỗi giao diện",
                f"Không tìm thấy file register.ui tại:\n{register_ui_path}"
            )
            raise FileNotFoundError(register_ui_path)

        uic.loadUi(str(register_ui_path), self)

        self.setWindowTitle("411+ Lab - Đăng ký tài khoản")

        self.next_window = None
        self.password_buttons = {}

        self.check_required_objects()
        self.setup_ui()
        self.connect_events()

    def check_required_objects(self):
        required_objects = [
            "txt_kh_name",
            "txt_kh_phone",
            "txt_kh_email",
            "txt_kh_password",
            "txt_kh_password_confirm",
            "btnRegister",
            "btnLogin",
            "radbut_policy"
        ]

        missing_objects = []

        for object_name in required_objects:
            if not hasattr(self, object_name):
                missing_objects.append(object_name)

        if missing_objects:
            message = "Thiếu objectName trong register.ui:\n\n"
            message += "\n".join(missing_objects)

            QMessageBox.critical(self, "Lỗi objectName", message)
            raise AttributeError(message)

    def setup_ui(self):
        self.txt_kh_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_kh_password_confirm.setEchoMode(QLineEdit.EchoMode.Password)

        self.setup_password_toggle_button(
            line_edit=self.txt_kh_password,
            button_name="btn_toggle_password"
        )

        self.setup_password_toggle_button(
            line_edit=self.txt_kh_password_confirm,
            button_name="btn_toggle_password_confirm"
        )

    def connect_events(self):
        self.btnRegister.clicked.connect(self.handle_register)
        self.btnLogin.clicked.connect(self.back_to_login)

        self.txt_kh_name.returnPressed.connect(self.handle_register)
        self.txt_kh_phone.returnPressed.connect(self.handle_register)
        self.txt_kh_email.returnPressed.connect(self.handle_register)
        self.txt_kh_password.returnPressed.connect(self.handle_register)
        self.txt_kh_password_confirm.returnPressed.connect(self.handle_register)
        self.btn_toggle_password.clicked.connect(
            lambda: self.toggle_password_visibility(
                line_edit=self.txt_kh_password,
                button=self.btn_toggle_password
            )
        )

        self.btn_toggle_password_confirm.clicked.connect(
            lambda: self.toggle_password_visibility(
                line_edit=self.txt_kh_password_confirm,
                button=self.btn_toggle_password_confirm
            )
        )

    def setup_password_toggle_button(self, line_edit: QLineEdit, button_name: str):
        button = QToolButton(line_edit)
        button.setText("Hiện")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(True)
        button.setToolTip("Hiện mật khẩu")

        button.setStyleSheet("""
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

        button_height = max(24, line_edit.sizeHint().height() - 4)
        button.setFixedSize(45, button_height)

        line_edit.setTextMargins(
            0,
            0,
            button.width() + 8,
            0
        )

        setattr(self, button_name, button)

        self.password_buttons[line_edit] = button

        line_edit.installEventFilter(self)
        self.update_password_button_position(line_edit)

    def update_password_button_position(self, line_edit: QLineEdit):
        if line_edit not in self.password_buttons:
            return

        button = self.password_buttons[line_edit]

        line_edit_rect = line_edit.rect()
        button_width = button.width()
        button_height = button.height()

        x = line_edit_rect.right() - button_width - 4
        y = (line_edit_rect.height() - button_height) // 2

        button.move(x, y)

    def eventFilter(self, watched_object, event):
        if watched_object in self.password_buttons and event.type() == QEvent.Type.Resize:
            self.update_password_button_position(watched_object)

        return super().eventFilter(watched_object, event)

    def toggle_password_visibility(self, line_edit: QLineEdit, button: QToolButton):
        is_password_visible = button.isChecked()

        if is_password_visible:
            line_edit.setEchoMode(QLineEdit.EchoMode.Normal)
            button.setText("Ẩn")
            button.setToolTip("Ẩn mật khẩu")
        else:
            line_edit.setEchoMode(QLineEdit.EchoMode.Password)
            button.setText("Hiện")
            button.setToolTip("Hiện mật khẩu")
    def handle_register(self):
        full_name = self.txt_kh_name.text().strip()
        phone = self.txt_kh_phone.text().strip()
        email = self.txt_kh_email.text().strip()
        password = self.txt_kh_password.text().strip()
        password_confirm = self.txt_kh_password_confirm.text().strip()
        accepted_policy = self.radbut_policy.isChecked()

        if not full_name:
            QMessageBox.warning(
                self,
                "Thiếu thông tin",
                "Vui lòng nhập họ và tên."
            )
            self.txt_kh_name.setFocus()
            return

        if not phone:
            QMessageBox.warning(
                self,
                "Thiếu thông tin",
                "Vui lòng nhập số điện thoại."
            )
            self.txt_kh_phone.setFocus()
            return

        if not is_valid_phone(phone):
            QMessageBox.warning(
                self,
                "Số điện thoại không hợp lệ",
                "Số điện thoại chỉ được chứa số và có độ dài từ 9 đến 15 chữ số."
            )
            self.txt_kh_phone.setFocus()
            return

        if not email:
            QMessageBox.warning(
                self,
                "Thiếu thông tin",
                "Vui lòng nhập email."
            )
            self.txt_kh_email.setFocus()
            return

        if not is_valid_email(email):
            QMessageBox.warning(
                self,
                "Email không hợp lệ",
                "Vui lòng nhập email đúng định dạng. Ví dụ: example@gmail.com"
            )
            self.txt_kh_email.setFocus()
            return

        if not password:
            QMessageBox.warning(
                self,
                "Thiếu thông tin",
                "Vui lòng nhập mật khẩu."
            )
            self.txt_kh_password.setFocus()
            return

        if len(password) < 6:
            QMessageBox.warning(
                self,
                "Mật khẩu quá ngắn",
                "Mật khẩu phải có ít nhất 6 ký tự."
            )
            self.txt_kh_password.setFocus()
            return

        if not password_confirm:
            QMessageBox.warning(
                self,
                "Thiếu thông tin",
                "Vui lòng nhập lại mật khẩu xác nhận."
            )
            self.txt_kh_password_confirm.setFocus()
            return

        if password != password_confirm:
            QMessageBox.warning(
                self,
                "Mật khẩu không khớp",
                "Mật khẩu xác nhận không trùng với mật khẩu đã nhập."
            )
            self.txt_kh_password_confirm.clear()
            self.txt_kh_password_confirm.setFocus()
            return

        if not accepted_policy:
            QMessageBox.warning(
                self,
                "Chưa đồng ý điều khoản",
                "Vui lòng đồng ý với điều khoản sử dụng dịch vụ."
            )
            return

        try:
            if customer_phone_exists(phone):
                QMessageBox.warning(
                    self,
                    "Số điện thoại đã tồn tại",
                    "Số điện thoại này đã được đăng ký."
                )
                self.txt_kh_phone.setFocus()
                return

            if customer_email_exists(email):
                QMessageBox.warning(
                    self,
                    "Email đã tồn tại",
                    "Email này đã được đăng ký."
                )
                self.txt_kh_email.setFocus()
                return

            data = load_accounts()

            new_customer = {
                "id": generate_customer_id(),
                "name": full_name,
                "phone": phone,
                "email": email,
                "password_hash": hash_password(password),
                "role": "customer"
            }

            data.setdefault("customers", [])
            data.setdefault("employees", [])

            data["customers"].append(new_customer)

            save_accounts(data)

            QMessageBox.information(
                self,
                "Đăng ký thành công",
                f"Tài khoản {full_name} đã được tạo thành công."
            )

            self.back_to_login()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Lỗi hệ thống",
                str(error)
            )

    def back_to_login(self):
        from login_window import LoginWindow

        self.next_window = LoginWindow()
        self.next_window.show()
        self.close()