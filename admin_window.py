import hashlib
import re
import sys
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QDate, QSize, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QFrame
)

import data_store
from ui_utils import apply_main_window_size, open_window_with_geometry


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"


def as_text(value, default=""):
    if value is None:
        return default
    return str(value)


def as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def as_list(value):
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [item.strip() for item in str(value).split(",") if item.strip()]


def money(value):
    return f"{as_int(value):,}".replace(",", ".") + " đ"


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class StaffDialog(QDialog):
    def __init__(self, parent=None, staff_data=None):
        super().__init__(parent)
        self.staff_data = staff_data or {}
        self.setWindowTitle("Nhân sự")

        self.id_edit = QLineEdit(as_text(self.staff_data.get("MaNV")))
        self.name_edit = QLineEdit(as_text(self.staff_data.get("TenNV")))
        self.username_edit = QLineEdit(as_text(self.staff_data.get("TenDangNhap")))

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)

        self.role_combo = QComboBox()
        self.role_combo.addItems(["Nhân viên tiếp nhận", "Kỹ thuật viên", "Quản trị viên"])
        saved_role = as_text(self.staff_data.get("ChucVu") or "Nhân viên tiếp nhận")
        role_index = self.role_combo.findText(saved_role)
        self.role_combo.setCurrentIndex(max(0, role_index))

        form = QFormLayout()
        form.addRow("Mã nhân viên:", self.id_edit)
        form.addRow("Họ tên:", self.name_edit)
        form.addRow("Tên đăng nhập:", self.username_edit)
        form.addRow("Mật khẩu mới:", self.password_edit)
        form.addRow("Chức vụ:", self.role_combo)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def data(self):
        result = dict(self.staff_data)
        result["MaNV"] = self.id_edit.text().strip()
        result["TenNV"] = self.name_edit.text().strip()
        result["TenDangNhap"] = self.username_edit.text().strip()
        result["ChucVu"] = self.role_combo.currentText()
        password = self.password_edit.text().strip()
        if password:
            result["MatKhau"] = password
        return result


class ServiceDialog(QDialog):
    def __init__(self, parent=None, service_data=None):
        super().__init__(parent)
        self.service_data = service_data or {}
        self.setWindowTitle("Dịch vụ")
        self.id_edit = QLineEdit(as_text(self.service_data.get("MaDV")))
        self.name_edit = QLineEdit(as_text(self.service_data.get("TenDV")))
        self.price_edit = QLineEdit(str(as_int(self.service_data.get("GiaGoc"))))
        self.chemical_edit = QLineEdit(as_text(self.service_data.get("LoaiHoaChat")))
        self.film_type_edit = QLineEdit(as_text(self.service_data.get("KhoFilm")))

        form = QFormLayout()
        form.addRow("Mã dịch vụ:", self.id_edit)
        form.addRow("Tên dịch vụ:", self.name_edit)
        form.addRow("Giá:", self.price_edit)
        form.addRow("Loại hóa chất:", self.chemical_edit)
        form.addRow("Khổ film:", self.film_type_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def data(self):
        return {
            "MaDV": self.id_edit.text().strip(),
            "TenDV": self.name_edit.text().strip(),
            "GiaGoc": as_int(self.price_edit.text(), -1),
            "LoaiHoaChat": self.chemical_edit.text().strip(),
            "KhoFilm": self.film_type_edit.text().strip()
        }


class ExtraServiceDialog(QDialog):
    def __init__(self, parent=None, service_data=None):
        super().__init__(parent)
        self.service_data = service_data or {}
        self.setWindowTitle("Dịch vụ cộng thêm")

        self.id_edit = QLineEdit(as_text(self.service_data.get("MaDVCT")))
        self.name_edit = QLineEdit(as_text(self.service_data.get("TenDVCT")))
        self.price_edit = QLineEdit(str(as_int(self.service_data.get("GiaCongThem"))))

        form = QFormLayout()
        form.addRow("Mã DVCT:", self.id_edit)
        form.addRow("Tên DVCT:", self.name_edit)
        form.addRow("Giá:", self.price_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def data(self):
        return {
            "MaDVCT": self.id_edit.text().strip(),
            "TenDVCT": self.name_edit.text().strip(),
            "GiaCongThem": as_int(self.price_edit.text(), -1)
        }


class VoucherDialog(QDialog):
    def __init__(self, parent=None, voucher_data=None):
        super().__init__(parent)
        self.voucher_data = voucher_data or {}
        self.setWindowTitle("Voucher")

        self.code_edit = QLineEdit(as_text(self.voucher_data.get("MaVoucher")))
        self.name_edit = QLineEdit(as_text(self.voucher_data.get("TenVoucher")))

        self.type_combo = QComboBox()
        self.type_combo.addItems(["Phần trăm", "Số tiền"])

        discount_type = as_text(self.voucher_data.get("LoaiGiamGia"))

        if "Phần trăm" in discount_type or "phan_tram" in discount_type.lower():
            self.type_combo.setCurrentText("Phần trăm")
        elif discount_type:
            self.type_combo.setCurrentText("Số tiền")

        self.value_edit = QLineEdit(str(as_int(self.voucher_data.get("GiaTriGiam"))))
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.used_edit = QLineEdit(str(as_int(self.voucher_data.get("SoLuongDaSuDung"))))
        self.limit_edit = QLineEdit(str(as_int(self.voucher_data.get("SoLuongSuDungToiDa"))))
        self.start_date.setDate(self.parse_date(self.voucher_data.get("NgayBatDau")) or QDate.currentDate())
        self.end_date.setDate(self.parse_date(self.voucher_data.get("NgayKetThuc")) or QDate.currentDate().addMonths(1))

        form = QFormLayout()
        form.addRow("Mã voucher:", self.code_edit)
        form.addRow("Tên voucher:", self.name_edit)
        form.addRow("Loại giảm giá:", self.type_combo)
        form.addRow("Giá trị giảm:", self.value_edit)
        form.addRow("Ngày bắt đầu:", self.start_date)
        form.addRow("Ngày kết thúc:", self.end_date)
        form.addRow("Đã dùng:", self.used_edit)
        form.addRow("Giới hạn:", self.limit_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def parse_date(self, value):
        date = QDate.fromString(as_text(value), "yyyy-MM-dd")
        return date if date.isValid() else None

    def data(self):
        return {
            "MaVoucher": self.code_edit.text().strip(),
            "TenVoucher": self.name_edit.text().strip(),
            "LoaiGiamGia": self.type_combo.currentText(),
            "GiaTriGiam": as_int(self.value_edit.text(), 0),
            "NgayBatDau": self.start_date.date().toString("yyyy-MM-dd"),
            "NgayKetThuc": self.end_date.date().toString("yyyy-MM-dd"),
            "SoLuongDaSuDung": as_int(self.used_edit.text(), 0),
            "SoLuongSuDungToiDa": as_int(self.limit_edit.text(), 0)
        }


class CustomerDialog(QDialog):
    def __init__(self, parent=None, customer_data=None):
        super().__init__(parent)
        self.customer_data = customer_data or {}
        self.setWindowTitle("Khách hàng")

        self.id_edit = QLineEdit(as_text(self.customer_data.get("MaKH") or self.customer_data.get("id")))
        self.id_edit.setReadOnly(True)
        self.name_edit = QLineEdit(as_text(self.customer_data.get("HoTen") or self.customer_data.get("name")))
        self.phone_edit = QLineEdit(as_text(self.customer_data.get("SoDienThoai") or self.customer_data.get("phone")))
        self.email_edit = QLineEdit(as_text(self.customer_data.get("Email") or self.customer_data.get("email")))
        self.address_edit = QLineEdit(as_text(self.customer_data.get("DiaChi") or self.customer_data.get("address")))

        form = QFormLayout()
        form.addRow("Mã KH:", self.id_edit)
        form.addRow("Họ tên:", self.name_edit)
        form.addRow("SĐT:", self.phone_edit)
        form.addRow("Email:", self.email_edit)
        form.addRow("Địa chỉ:", self.address_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def data(self):
        return {
            "HoTen": self.name_edit.text().strip(),
            "SoDienThoai": self.phone_edit.text().strip(),
            "Email": self.email_edit.text().strip(),
            "DiaChi": self.address_edit.text().strip(),
            "MaKH": self.id_edit.text().strip(),
        }


class AdminWindow(QMainWindow):
    def __init__(self, current_user: dict | None = None):
        super().__init__()

        self.current_user = current_user or {}
        self.current_admin_id = self.current_user.get("id", "")
        self.current_admin_username = self.current_user.get("username", "")
        self.accounts_data = {}
        self.orders_data = {"orders": []}
        self.services_data = {"services": [], "extra_services": []}
        self.sub_services = []
        self.vouchers = []
        self.customers_raw = []

        self.hr_rows = []
        self.customer_rows = []
        self.service_rows = []
        self.sub_service_rows = []
        self.voucher_rows = []
        self.dashboard_order_rows = []
        self.selected_staff_id = ""
        self.selected_customer_id = ""
        self.selected_service_id = ""
        self.selected_sub_service_id = ""
        self.selected_voucher_code = ""
        self.customer_page_index = -1

        admin_ui_path = UI_DIR / "admin.ui"
        if not admin_ui_path.exists():
            QMessageBox.critical(self, "Lỗi giao diện", f"Không tìm thấy admin.ui tại:\n{admin_ui_path}")
            raise FileNotFoundError(admin_ui_path)

        uic.loadUi(str(admin_ui_path), self)
        self.setWindowTitle("411+ Lab - Giao diện quản trị")
        apply_main_window_size(self)

        self.fix_sidebar_background()
        self.ensure_missing_action_buttons()
        self.ensure_customer_management_page()
        self.polish_sidebar_buttons()

        self.load_data()
        self.setup_tables()
        self.ensure_service_widgets()
        self.connect_signals()
        self.show_page(0)
        self.refresh_all()

    def fix_sidebar_background(self):
        sidebar = getattr(self, "frame_sidebar", None)
        if sidebar is None:
            return

        sidebar_width = 220
        sidebar.setMinimumWidth(sidebar_width)
        sidebar.setMaximumWidth(sidebar_width)
        sidebar.setStyleSheet("""
            QFrame#frame_sidebar {
                background-color: #2A160C;
                border: none;
            }
            QFrame#frameLogo {
                background-color: #2A160C;
                border: none;
            }
        """)

        if hasattr(self, "frameLogo"):
            self.frameLogo.setStyleSheet("background-color: #2A160C; border: none;")
        if hasattr(self, "centralwidget"):
            self.centralwidget.setStyleSheet("background-color: #FFFDF9;")
        if hasattr(self, "horizontalLayout_2"):
            self.horizontalLayout_2.setContentsMargins(0, 0, 0, 0)
            self.horizontalLayout_2.setSpacing(0)
        if hasattr(self, "verticalLayout_2"):
            self.verticalLayout_2.setContentsMargins(12, 0, 12, 12)
            self.verticalLayout_2.setSpacing(8)

    def ensure_service_widgets(self):
        if not hasattr(self, "stackedWidget_main"):
            return

        service_page = None
        for i in range(self.stackedWidget_main.count()):
            widget = self.stackedWidget_main.widget(i)
            if i == 2:
                service_page = widget
                break

        if service_page is None:
            service_page = QWidget()
            service_page.setObjectName("pageServices")
            self.stackedWidget_main.addWidget(service_page)

        for child in service_page.children():
            if isinstance(child, QWidget):
                child.deleteLater()

        old_layout = service_page.layout()
        if old_layout is not None:
            while old_layout.count():
                item = old_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
                elif item.layout():
                    sub_layout = item.layout()
                    while sub_layout.count():
                        sub_item = sub_layout.takeAt(0)
                        if sub_item.widget():
                            sub_item.widget().deleteLater()
            QWidget().setLayout(old_layout)

        main_layout = QVBoxLayout(service_page)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(12)

        title = QLabel("Quản lý dịch vụ")
        title.setStyleSheet("font-size: 18pt; font-weight: 800; color: #4A3329;")
        main_layout.addWidget(title)

        search_layout = QHBoxLayout()
        search_layout.setSpacing(10)

        self.service_search_input = QLineEdit()
        self.service_search_input.setObjectName("service_search_input")
        self.service_search_input.setPlaceholderText("Tìm theo mã, tên dịch vụ...")
        self.service_search_input.setMinimumHeight(38)
        self.service_search_input.setStyleSheet("""
            QLineEdit {
                background-color: #FFFDF8;
                border: 1px solid #CFC6BC;
                border-radius: 8px;
                padding: 8px 12px;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #6B4F3F;
            }
        """)
        search_layout.addWidget(self.service_search_input, 1)

        refresh_btn = QPushButton("🔄 Làm mới")
        refresh_btn.setObjectName("service_refresh_btn")
        refresh_btn.setMinimumHeight(38)
        refresh_btn.setMinimumWidth(120)
        refresh_btn.setStyleSheet("""
            QPushButton#service_refresh_btn {
                background-color: #F8F1E8;
                color: #4A3329;
                border: 1px solid #D8C6B8;
                border-radius: 8px;
                font-weight: 600;
                padding: 8px 14px;
            }
            QPushButton#service_refresh_btn:hover {
                background-color: #EFE3D8;
            }
        """)
        refresh_btn.clicked.connect(self.refresh_services)
        search_layout.addWidget(refresh_btn)

        main_layout.addLayout(search_layout)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)
        content_layout.setContentsMargins(0, 0, 0, 0)

        table_container = QFrame()
        table_container.setObjectName("service_table_container")
        table_container.setStyleSheet("""
            QFrame#service_table_container {
                background-color: #FFFDF8;
                border: 1px solid #D9C9B7;
                border-radius: 12px;
            }
        """)
        table_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        table_layout = QVBoxLayout(table_container)
        table_layout.setContentsMargins(8, 8, 8, 8)
        table_layout.setSpacing(0)

        self.service_table = QTableWidget()
        self.service_table.setObjectName("service_table")
        self.service_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.service_table.setAlternatingRowColors(True)
        self.service_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.service_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.service_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.service_table.setMinimumHeight(400)
        self.service_table.setStyleSheet("""
            QTableWidget {
                background-color: #FFFDF8;
                border: none;
                gridline-color: #EDE5DC;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #6B4F3F;
                color: white;
            }
            QTableWidget::item:selected:!active {
                background-color: #6B4F3F;
                color: white;
            }
            QHeaderView::section {
                background-color: #F4EDE3;
                color: #4A3329;
                padding: 10px 8px;
                border: none;
                border-right: 1px solid #EDE5DC;
                font-weight: 700;
            }
            QHeaderView::section:last {
                border-right: none;
            }
        """)
        self.service_table = QTableWidget()
        self.service_table.setObjectName("service_table")
        self.service_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.service_table.setAlternatingRowColors(True)
        self.service_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.service_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.service_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.service_table.setMinimumHeight(400)
        self.service_table.horizontalHeader().setStretchLastSection(True)
        self.service_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.service_table.verticalHeader().setVisible(False)

        table_layout.addWidget(self.service_table)
        content_layout.addWidget(table_container, 2)

        self.service_right_frame = QFrame()
        self.service_right_frame.setObjectName("service_right_frame")
        self.service_right_frame.setMinimumSize(350, 450)
        self.service_right_frame.setMaximumSize(400, 16777215)
        self.service_right_frame.setStyleSheet("""
            QFrame#service_right_frame {
                background-color: #FFFDF8;
                border: 1px solid #D9C9B7;
                border-radius: 12px;
            }
        """)

        right_layout = QVBoxLayout(self.service_right_frame)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(15)

        form_title = QLabel("Thông tin dịch vụ")
        form_title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #4A3329;")
        right_layout.addWidget(form_title)

        form_layout = QFormLayout()
        form_layout.setSpacing(12)
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.service_name_edit = QLineEdit()
        self.service_name_edit.setObjectName("service_name_edit")
        self.service_name_edit.setPlaceholderText("VD: Combo Tráng & Scan 48h")
        self.service_name_edit.setMinimumHeight(38)
        self.service_name_edit.setStyleSheet("""
            QLineEdit {
                background-color: #FFFDF8;
                border: 1px solid #CFC6BC;
                border-radius: 8px;
                padding: 8px 12px;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #6B4F3F;
            }
        """)
        form_layout.addRow("Tên dịch vụ:", self.service_name_edit)

        self.service_price_edit = QLineEdit()
        self.service_price_edit.setObjectName("service_price_edit")
        self.service_price_edit.setPlaceholderText("VD: 100000")
        self.service_price_edit.setMinimumHeight(38)
        self.service_price_edit.setStyleSheet("""
            QLineEdit {
                background-color: #FFFDF8;
                border: 1px solid #CFC6BC;
                border-radius: 8px;
                padding: 8px 12px;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #6B4F3F;
            }
        """)
        form_layout.addRow("Giá (VNĐ):", self.service_price_edit)

        self.txtLoaiHoaChat = QLineEdit()
        self.txtLoaiHoaChat.setObjectName("txtLoaiHoaChat")
        self.txtLoaiHoaChat.setPlaceholderText("VD: C-41")
        self.txtLoaiHoaChat.setMinimumHeight(38)
        self.txtLoaiHoaChat.setStyleSheet("""
            QLineEdit {
                background-color: #FFFDF8;
                border: 1px solid #CFC6BC;
                border-radius: 8px;
                padding: 8px 12px;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #6B4F3F;
            }
        """)
        form_layout.addRow("Loại hóa chất:", self.txtLoaiHoaChat)

        self.txtKhoFilm = QLineEdit()
        self.txtKhoFilm.setObjectName("txtKhoFilm")
        self.txtKhoFilm.setPlaceholderText("VD: 35mm")
        self.txtKhoFilm.setMinimumHeight(38)
        self.txtKhoFilm.setStyleSheet("""
            QLineEdit {
                background-color: #FFFDF8;
                border: 1px solid #CFC6BC;
                border-radius: 8px;
                padding: 8px 12px;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #6B4F3F;
            }
        """)
        form_layout.addRow("Khổ film:", self.txtKhoFilm)

        right_layout.addLayout(form_layout)
        right_layout.addStretch()

        self.service_btn_frame = QFrame()
        self.service_btn_frame.setObjectName("service_btn_frame")
        self.service_btn_frame.setMinimumHeight(50)
        self.service_btn_frame.setStyleSheet("""
            QFrame#service_btn_frame {
                background: transparent;
                border: none;
            }
        """)

        btn_layout = QHBoxLayout(self.service_btn_frame)
        btn_layout.setSpacing(10)
        btn_layout.setContentsMargins(0, 0, 0, 0)

        self.service_add_btn = QPushButton("Thêm mới")
        self.service_add_btn.setObjectName("service_add_btn")
        self.service_add_btn.setMinimumHeight(38)
        self.service_add_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.service_add_btn.setStyleSheet("""
            QPushButton#service_add_btn {
                background-color: #6B4F3F;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: 600;
                padding: 8px 14px;
            }
            QPushButton#service_add_btn:hover {
                background-color: #563D30;
            }
        """)

        self.service_save_btn = QPushButton("Cập nhật")
        self.service_save_btn.setObjectName("service_save_btn")
        self.service_save_btn.setMinimumHeight(38)
        self.service_save_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.service_save_btn.setStyleSheet("""
            QPushButton#service_save_btn {
                background-color: #FFF7EF;
                color: #4A3329;
                border: 1px solid #CDB8A5;
                border-radius: 8px;
                font-weight: 600;
                padding: 8px 14px;
            }
            QPushButton#service_save_btn:hover {
                background-color: #EFE3D8;
            }
            QPushButton#service_save_btn:disabled {
                background-color: #E6DED5;
                color: #9A8C80;
            }
        """)
        self.service_save_btn.setEnabled(False)

        self.service_delete_btn = QPushButton("Xóa")
        self.service_delete_btn.setObjectName("service_delete_btn")
        self.service_delete_btn.setMinimumHeight(38)
        self.service_delete_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.service_delete_btn.setStyleSheet("""
            QPushButton#service_delete_btn {
                background-color: #B80024;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: 600;
                padding: 8px 14px;
            }
            QPushButton#service_delete_btn:hover {
                background-color: #99001E;
            }
            QPushButton#service_delete_btn:disabled {
                background-color: #E6DED5;
                color: #9A8C80;
            }
        """)
        self.service_delete_btn.setEnabled(False)

        self.service_cancel_btn = QPushButton("Hủy")
        self.service_cancel_btn.setObjectName("service_cancel_btn")
        self.service_cancel_btn.setMinimumHeight(38)
        self.service_cancel_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.service_cancel_btn.setStyleSheet("""
            QPushButton#service_cancel_btn {
                background-color: #F8F1E8;
                color: #4A3329;
                border: 1px solid #D8C6B8;
                border-radius: 8px;
                font-weight: 600;
                padding: 8px 14px;
            }
            QPushButton#service_cancel_btn:hover {
                background-color: #EFE3D8;
            }
        """)

        btn_layout.addWidget(self.service_add_btn)
        btn_layout.addWidget(self.service_save_btn)
        btn_layout.addWidget(self.service_delete_btn)
        btn_layout.addWidget(self.service_cancel_btn)

        right_layout.addWidget(self.service_btn_frame)
        right_layout.addSpacing(5)

        content_layout.addWidget(self.service_right_frame, 1)
        main_layout.addLayout(content_layout)

        self.service_search_input.textChanged.connect(self.refresh_services)
        self.service_table.itemSelectionChanged.connect(self.on_service_selected)
        self.service_add_btn.clicked.connect(self.add_service)
        self.service_save_btn.clicked.connect(self.edit_selected_service)
        self.service_delete_btn.clicked.connect(self.delete_selected_service)
        self.service_cancel_btn.clicked.connect(self.clear_service_form)
        self.service_name_edit.textChanged.connect(self.on_service_form_changed)
        self.service_price_edit.textChanged.connect(self.on_service_form_changed)
        self.txtLoaiHoaChat.textChanged.connect(self.on_service_form_changed)
        self.txtKhoFilm.textChanged.connect(self.on_service_form_changed)

        self.refresh_services()

    def fix_sidebar_geometry(self):
        self.fix_sidebar_background()

    def polish_sidebar_buttons(self):
        nav_buttons = ["pushButtonOverview", "pushButtonHR", "pushButtonService", "btnSubService", "btnVoucher", "btnCustomer"]
        normal_style = """
            QPushButton {
                background-color: transparent;
                color: #FFF7EF;
                border: 1px solid #8A6A55;
                border-radius: 8px;
                padding: 9px 14px;
                text-align: left;
                font-family: "Segoe UI";
                font-size: 10pt;
                font-weight: 700;
                min-height: 34px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.08);
                color: #FFD9A6;
                border: 1px solid #CDB8A5;
            }
        """
        active_style = """
            QPushButton {
                background-color: #FFF7EF;
                color: #2A160C;
                border: 1px solid #FFF7EF;
                border-radius: 8px;
                padding: 9px 14px;
                text-align: left;
                font-family: "Segoe UI";
                font-size: 10pt;
                font-weight: 800;
                min-height: 34px;
            }
            QPushButton:hover {
                background-color: #FFEBD6;
                color: #2A160C;
                border: 1px solid #FFEBD6;
            }
        """

        for button_name in nav_buttons:
            button = getattr(self, button_name, None)
            if button is None:
                continue
            button.setMinimumHeight(46)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setIconSize(QSize(18, 18))
            button.setStyleSheet(active_style if button.property("active") else normal_style)
            button.update()

    def ensure_missing_action_buttons(self):
        self.ensure_hr_action_buttons()
        self.create_button_if_missing("service_delete_btn", "✕ Xóa/khóa", "service_cancel_btn", 0, 44)
        self.create_admin_logout_button()

    def ensure_hr_action_buttons(self):
        actions = [
            ("hr_edit_btn", "Sửa"),
            ("hr_delete_btn", "Xóa"),
            ("hr_refresh_btn", "Làm mới"),
        ]
        layout = getattr(self, "horizontalLayout_4", None)
        parent = getattr(self, "hr_filter_frame", self)

        for object_name, text in actions:
            if not hasattr(self, object_name):
                button = QPushButton(text, parent)
                button.setObjectName(object_name)
                setattr(self, object_name, button)
                if layout is not None:
                    layout.addWidget(button)
                else:
                    button.show()

        self.style_hr_action_buttons()
        self.update_hr_action_buttons()

    def style_hr_action_buttons(self):
        style = """
            QPushButton#hr_add_btn,
            QPushButton#hr_edit_btn,
            QPushButton#hr_delete_btn,
            QPushButton#hr_refresh_btn {
                min-height: 36px;
                min-width: 96px;
                border-radius: 8px;
                padding: 7px 14px;
                font-family: "Segoe UI";
                font-size: 10pt;
                font-weight: 600;
            }
            QPushButton#hr_add_btn {
                background-color: #6B4F3F;
                color: white;
                border: none;
            }
            QPushButton#hr_add_btn:hover {
                background-color: #563D30;
            }
            QPushButton#hr_edit_btn {
                background-color: #FFF7EF;
                color: #4A3329;
                border: 1px solid #CDB8A5;
            }
            QPushButton#hr_edit_btn:hover {
                background-color: #EFE3D8;
            }
            QPushButton#hr_delete_btn {
                background-color: #B80024;
                color: white;
                border: none;
            }
            QPushButton#hr_delete_btn:hover {
                background-color: #99001E;
            }
            QPushButton#hr_refresh_btn {
                background-color: #F8F1E8;
                color: #4A3329;
                border: 1px solid #D8C6B8;
            }
            QPushButton#hr_refresh_btn:hover {
                background-color: #EFE3D8;
            }
            QPushButton#hr_edit_btn:disabled,
            QPushButton#hr_delete_btn:disabled {
                background-color: #E6DED5;
                color: #9A8C80;
                border: 1px solid #D6C8BA;
            }
        """
        for name in ("hr_add_btn", "hr_edit_btn", "hr_delete_btn", "hr_refresh_btn"):
            button = getattr(self, name, None)
            if button is not None:
                button.setStyleSheet(style)

    def update_hr_action_buttons(self):
        has_selection = bool(self.selected_staff_id)
        if hasattr(self, "hr_edit_btn"):
            self.hr_edit_btn.setEnabled(has_selection)
        if hasattr(self, "hr_delete_btn"):
            self.hr_delete_btn.setEnabled(has_selection)

    def create_admin_logout_button(self):
        if hasattr(self, "btnAdminLogout"):
            return

        sidebar = getattr(self, "frame_sidebar", self)
        button = QPushButton("🚪 Đăng xuất", sidebar)
        button.setObjectName("btnAdminLogout")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip("Đăng xuất và quay lại màn hình đăng nhập")
        button.setMinimumHeight(42)
        button.setStyleSheet("""
            QPushButton#btnAdminLogout {
                background: transparent;
                color: #FFF7EF;
                border: 1px solid #CDB8A5;
                border-radius: 8px;
                padding: 8px 14px;
                font-family: "Segoe UI";
                font-size: 10pt;
                font-weight: 700;
                text-align: left;
            }
            QPushButton#btnAdminLogout:hover {
                background-color: rgba(255,255,255,0.08);
                color: #FFD9A6;
            }
        """)

        layout = getattr(self, "verticalLayout_2", None)
        if layout is not None:
            insert_index = max(0, layout.count() - 1)
            layout.insertWidget(insert_index, button)
        else:
            button.setGeometry(12, 12, 210, 42)
            button.show()

        self.btnAdminLogout = button

    def ensure_customer_management_page(self):
        if self.customer_page_index >= 0 or not hasattr(self, "stackedWidget_main"):
            return

        page = QWidget()
        page.setObjectName("pageCustomers")
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(18, 18, 18, 18)
        page_layout.setSpacing(12)

        title = QLabel("Quản lý khách hàng")
        title.setObjectName("lblCustomerPageTitle")
        title.setStyleSheet("font-size: 18pt; font-weight: 800; color: #4A3329;")
        page_layout.addWidget(title)

        action_layout = QHBoxLayout()
        self.customer_search_input = QLineEdit()
        self.customer_search_input.setObjectName("customer_search_input")
        self.customer_search_input.setPlaceholderText("Tìm theo mã, họ tên, SĐT hoặc email")
        action_layout.addWidget(self.customer_search_input, 1)

        self.customer_add_btn = QPushButton("Thêm")
        self.customer_add_btn.setObjectName("customer_add_btn")
        self.customer_edit_btn = QPushButton("Sửa")
        self.customer_edit_btn.setObjectName("customer_edit_btn")
        self.customer_delete_btn = QPushButton("Xóa/khóa")
        self.customer_delete_btn.setObjectName("customer_delete_btn")
        self.customer_refresh_btn = QPushButton("Làm mới")
        self.customer_refresh_btn.setObjectName("customer_refresh_btn")

        for button in (
            self.customer_add_btn,
            self.customer_edit_btn,
            self.customer_delete_btn,
            self.customer_refresh_btn,
        ):
            button.setMinimumHeight(36)
            action_layout.addWidget(button)

        page_layout.addLayout(action_layout)

        self.customer_table = QTableWidget()
        self.customer_table.setObjectName("customer_table")
        page_layout.addWidget(self.customer_table, 1)

        self.customer_page_index = self.stackedWidget_main.addWidget(page)
        self.create_customer_sidebar_button()

    def create_customer_sidebar_button(self):
        if hasattr(self, "btnCustomer"):
            return

        sidebar = getattr(self, "frame_sidebar", self)
        button = QPushButton("👥 Quản lý khách hàng", sidebar)
        button.setObjectName("btnCustomer")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setMinimumHeight(46)

        layout = getattr(self, "verticalLayout_2", None)
        if layout is not None:
            insert_index = max(0, layout.count() - 2)
            layout.insertWidget(insert_index, button)
        else:
            button.show()

        self.btnCustomer = button

    def create_button_if_missing(self, object_name, text, anchor_name, dx=0, dy=44):
        if hasattr(self, object_name):
            return

        anchor = getattr(self, anchor_name, None)
        if anchor is None or anchor.parent() is None:
            return

        button = QPushButton(text, anchor.parent())
        button.setObjectName(object_name)
        button.setGeometry(anchor.x() + dx, anchor.y() + dy, anchor.width(), anchor.height())
        button.setStyleSheet(anchor.styleSheet())
        button.show()
        setattr(self, object_name, button)

    def load_data(self):
        self.accounts_data = {"employees": data_store.load_staffs()}
        self.orders_data = data_store.load_orders()

        services_data = data_store.load_services()
        if isinstance(services_data, list):
            self.services_data = {"services": services_data}
        else:
            self.services_data = services_data

        self.sub_services = data_store.load_sub_services()
        self.vouchers = data_store.load_vouchers()
        self.customers_raw = data_store.load_customers()

    def setup_tables(self):
        for table_name in ("table_recent_orders", "hr_table", "service_table", "tableSubServices", "tableVouchers", "customer_table"):
            table = getattr(self, table_name, None)
            if table is None:
                continue
            table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

            header = table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            header.setStretchLastSection(True)
            table.verticalHeader().setVisible(False)
            table.setAlternatingRowColors(True)
            table.setSelectionBehavior(table.SelectionBehavior.SelectRows)
            table.setSelectionMode(table.SelectionMode.SingleSelection)
            table.setEditTriggers(table.EditTrigger.NoEditTriggers)
            table.setMinimumHeight(200)

    def connect_signals(self):
        page_buttons = {
            "pushButtonOverview": 0,
            "pushButtonHR": 1,
            "pushButtonService": 2,
            "btnSubService": 3,
            "btnVoucher": 4,
        }
        if self.customer_page_index >= 0:
            page_buttons["btnCustomer"] = self.customer_page_index
        for button_name, index in page_buttons.items():
            button = getattr(self, button_name, None)
            if button is not None:
                button.clicked.connect(lambda checked=False, page_index=index: self.show_page(page_index))

        self.connect_if_exists("btn_refresh_dashboard", self.refresh_all)
        self.connect_if_exists("btn_export_excel", self.export_report_excel)
        self.connect_if_exists("btnAdminLogout", self.logout)
        self.connect_if_exists("hr_add_btn", self.add_staff)
        self.connect_if_exists("hr_edit_btn", self.edit_selected_staff)
        self.connect_if_exists("hr_delete_btn", self.delete_selected_staff)
        self.connect_if_exists("hr_refresh_btn", self.refresh_hr_filters)
        self.connect_if_exists("service_add_btn", self.add_service)
        self.connect_if_exists("service_save_btn", self.edit_selected_service)
        self.connect_if_exists("service_delete_btn", self.delete_selected_service)
        self.connect_if_exists("service_cancel_btn", self.clear_service_form)
        self.connect_if_exists("btnSearch", self.refresh_sub_services)
        self.connect_if_exists("btnRefresh", self.refresh_sub_services)
        self.connect_if_exists("btnNewSubService", self.add_sub_service)
        self.connect_if_exists("btnUpdate", self.edit_selected_sub_service)
        self.connect_if_exists("btnDelete", self.delete_selected_sub_service)
        self.connect_if_exists("btnSearchVoucher", self.refresh_vouchers)
        self.connect_if_exists("btnRefreshVoucher", self.refresh_vouchers)
        self.connect_if_exists("btnNewVoucher", self.add_voucher)
        self.connect_if_exists("btnUpdateVoucher", self.edit_selected_voucher)
        self.connect_if_exists("btnDeleteVoucher", self.delete_selected_voucher)
        self.connect_if_exists("customer_add_btn", self.add_customer)
        self.connect_if_exists("customer_edit_btn", self.edit_selected_customer)
        self.connect_if_exists("customer_delete_btn", self.delete_selected_customer)
        self.connect_if_exists("customer_refresh_btn", self.refresh_customers)

        if hasattr(self, "txt_search_dashboard"):
            self.txt_search_dashboard.textChanged.connect(self.refresh_dashboard)
        if hasattr(self, "table_recent_orders"):
            self.table_recent_orders.setToolTip("Double click vào một đơn hàng để xem chi tiết.")
            self.table_recent_orders.cellDoubleClicked.connect(self.show_order_detail_from_dashboard)
        if hasattr(self, "hr_search_input"):
            self.hr_search_input.textChanged.connect(self.refresh_hr)
        if hasattr(self, "hr_role_combo"):
            self.hr_role_combo.currentIndexChanged.connect(self.refresh_hr)
        if hasattr(self, "hr_table"):
            self.hr_table.itemSelectionChanged.connect(self.on_staff_selected)
        if hasattr(self, "service_search_input"):
            self.service_search_input.textChanged.connect(self.refresh_services)
        if hasattr(self, "service_table"):
            self.service_table.itemSelectionChanged.connect(self.on_service_selected)
        if hasattr(self, "txtSearchInput"):
            self.txtSearchInput.textChanged.connect(self.refresh_sub_services)
        if hasattr(self, "txtSearchInputVoucher"):
            self.txtSearchInputVoucher.textChanged.connect(self.refresh_vouchers)
        if hasattr(self, "tableSubServices"):
            self.tableSubServices.itemSelectionChanged.connect(self.on_sub_service_selected)
        if hasattr(self, "tableVouchers"):
            self.tableVouchers.itemSelectionChanged.connect(self.on_voucher_selected)
        if hasattr(self, "customer_search_input"):
            self.customer_search_input.textChanged.connect(self.refresh_customers)
        if hasattr(self, "customer_table"):
            self.customer_table.itemSelectionChanged.connect(self.on_customer_selected)

    def connect_if_exists(self, button_name, handler):
        button = getattr(self, button_name, None)
        if button is not None:
            button.clicked.connect(handler)

    def show_page(self, index):
        if hasattr(self, "stackedWidget_main"):
            self.stackedWidget_main.setCurrentIndex(index)
        self.set_active_nav(index)
        if index == 2:
            self.ensure_service_widgets()
            self.refresh_services()

    def set_active_nav(self, index):
        buttons = [
            ("pushButtonOverview", 0),
            ("pushButtonHR", 1),
            ("pushButtonService", 2),
            ("btnSubService", 3),
            ("btnVoucher", 4),
            ("btnCustomer", self.customer_page_index),
        ]
        for button_name, button_index in buttons:
            button = getattr(self, button_name, None)
            if button is not None:
                button.setProperty("active", button_index == index)
                button.style().unpolish(button)
                button.style().polish(button)
                button.update()
        self.polish_sidebar_buttons()

    def refresh_all(self):
        self.load_data()
        self.refresh_dashboard()
        self.refresh_hr()
        self.refresh_services()
        self.refresh_sub_services()
        self.refresh_vouchers()
        self.refresh_customers()

    def refresh_dashboard(self):
        orders = self.filtered_orders(self.line_text("txt_search_dashboard"))
        self.dashboard_order_rows = orders

        customers = data_store.load_customers()
        customer_name_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers if isinstance(c, dict)}

        services_data = self.services_data
        if isinstance(services_data, list):
            services_list = services_data
        else:
            services_list = services_data.get("services", [])
        if not isinstance(services_list, list):
            services_list = []
        service_name_map = {s.get("MaDV"): s.get("TenDV", "") for s in services_list if isinstance(s, dict)}

        total_revenue = self.paid_revenue(self.orders_data.get("orders", []))
        film_count = 0
        new_orders = 0
        for order in self.orders_data.get("orders", []):
            if isinstance(order, dict):
                film_count += len(order.get("films", []))
                status = order.get("TrangThaiDH", "")
                if status in ("Chờ tiếp nhận", "Đang xử lý"):
                    new_orders += 1
        self.set_label_text("labelNumberOfRevenue", money(total_revenue))
        self.set_label_text("labelNumberOfNewOrder", f"{new_orders} đơn")
        self.set_label_text("labelNumberOfFilms", f"{film_count} cuộn")

        rows = []
        for order in orders:
            if isinstance(order, dict):
                films = order.get("films", []) if isinstance(order.get("films"), list) else []

                service_names = []
                for film in films:
                    if isinstance(film, dict):
                        ma_dv = film.get("MaDV")
                        service_name = service_name_map.get(ma_dv, "")
                        if service_name and service_name not in service_names:
                            service_names.append(service_name)

                customer_name = customer_name_map.get(order.get("MaKH"), "Không rõ")

                order_id = as_text(order.get("MaDH"))
                try:
                    order_number = int(order_id.replace("DH", ""))
                except:
                    order_number = 999999
                has_service = len(service_names) > 0

                rows.append({
                    "order_number": order_number,
                    "has_service": has_service,
                    "data": [
                        order_id,
                        customer_name,
                        ", ".join(service_names) if service_names else "Chưa có dịch vụ",
                        money(order.get("TongTien", 0)),
                        as_text(order.get("TrangThaiDH", "Chưa rõ"))
                    ]
                })

        rows.sort(key=lambda x: (not x["has_service"], x["order_number"]))

        final_rows = [row["data"] for row in rows]
        self.fill_table("table_recent_orders", ["Mã đơn", "Khách hàng", "Dịch vụ", "Tổng tiền", "Trạng thái"],
                        final_rows)

    def filtered_orders(self, query):
        query = query.lower().strip()
        orders = list(self.orders_data.get("orders", []))

        orders.sort(key=lambda order: as_text(order.get("NgayNhan")), reverse=True)
        if not query:
            return orders
        customers = data_store.load_customers()
        customer_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers if isinstance(c, dict)}

        filtered = []
        for order in orders:
            if isinstance(order, dict):
                customer_name = customer_map.get(order.get("MaKH"), "")
                searchable = " ".join([
                    as_text(order.get("MaDH")),
                    customer_name,
                    as_text(order.get("TrangThaiDH"))
                ]).lower()
                if query in searchable:
                    filtered.append(order)

        return filtered

    def paid_revenue(self, orders):
        total = 0
        for order in orders:
            if isinstance(order, dict):
                payment_status = as_text(order.get("TrangThaiThanhToan"))
                status = as_text(order.get("TrangThaiDH"))
                if payment_status == "Đã thanh toán" and status != "Đã hủy":
                    total += as_int(order.get("TongTien", 0))
        return total

    def normalize_role(self, role_text):
        role_text = as_text(role_text).lower()
        if "quản trị" in role_text or "admin" in role_text:
            return "admin"
        if "kỹ thuật" in role_text or "ky thuat" in role_text:
            return "technician"
        if "tiếp nhận" in role_text or "tiep nhan" in role_text:
            return "receptionist"
        return "staff"

    def normalize_customer(self, customer):
        return {
            "id": as_text(customer.get("id") or customer.get("MaKH")),
            "name": as_text(customer.get("name") or customer.get("HoTen")),
            "phone": as_text(customer.get("phone") or customer.get("SoDienThoai")),
            "email": as_text(customer.get("email") or customer.get("Email")),
            "address": as_text(customer.get("address") or customer.get("DiaChi")),
            "raw": customer,
        }

    def customer_to_raw(self, customer, old_raw=None):
        raw = dict(old_raw or {})
        raw.update({
            "MaKH": as_text(customer.get("id")),
            "HoTen": as_text(customer.get("name")),
            "SoDienThoai": as_text(customer.get("phone")),
            "Email": as_text(customer.get("email")),
            "DiaChi": as_text(customer.get("address"))
        })
        return raw

    def next_customer_id(self):
        return data_store.next_id("KH", [customer.get("MaKH") for customer in self.customers_raw if isinstance(customer, dict)])

    def customer_order_counts(self):
        counts = {}
        for order in self.orders_data.get("orders", []):
            customer_id = as_text(order.get("customer_id"))
            if customer_id:
                counts[customer_id] = counts.get(customer_id, 0) + 1
        return counts

    def refresh_customers(self):
        self.customers_raw = data_store.load_customers()
        query = self.line_text("customer_search_input").lower().strip()
        filtered = []
        rows = []

        for raw_customer in self.customers_raw:
            if not isinstance(raw_customer, dict):
                continue

            customer_id = as_text(raw_customer.get("MaKH"))
            customer_name = as_text(raw_customer.get("HoTen"))
            customer_phone = as_text(raw_customer.get("SoDienThoai"))
            customer_email = as_text(raw_customer.get("Email"))
            customer_address = as_text(raw_customer.get("DiaChi"))

            searchable = " ".join([
                customer_id,
                customer_name,
                customer_phone,
                customer_email,
            ]).lower()

            if query and query not in searchable:
                continue

            filtered.append(raw_customer)
            rows.append([
                customer_id,
                customer_name,
                customer_phone,
                customer_email,
                customer_address
            ])

        self.customer_rows = filtered
        self.fill_table("customer_table", ["Mã KH", "Họ tên", "SĐT", "Email", "Địa chỉ"], rows)
        self.selected_customer_id = ""
        self.update_customer_action_buttons()

        # FORCE REFRESH
        table = getattr(self, "customer_table", None)
        if table is not None:
            table.viewport().update()
            table.update()

    def update_customer_action_buttons(self):
        has_selection = bool(self.selected_customer_id)
        if hasattr(self, "customer_edit_btn"):
            self.customer_edit_btn.setEnabled(has_selection)
        if hasattr(self, "customer_delete_btn"):
            self.customer_delete_btn.setEnabled(has_selection)

    def on_customer_selected(self):
        row = self.current_row("customer_table")
        if row < 0 or row >= len(self.customer_rows):
            self.selected_customer_id = ""
            self.update_customer_action_buttons()
            return

        customer = self.customer_rows[row]
        if isinstance(customer, dict):
            self.selected_customer_id = as_text(customer.get("MaKH") or customer.get("id"))
        else:
            self.selected_customer_id = ""

        self.update_customer_action_buttons()

    def find_raw_customer(self, customer_id):
        if not customer_id:
            return None
        for customer in self.customers_raw:
            if isinstance(customer, dict) and as_text(customer.get("MaKH")) == customer_id:
                return customer
        return None

    def is_valid_email(self, email):
        if not email:
            return True
        return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None

    def validate_customer(self, customer, old_id=""):
        name = customer.get("HoTen") or customer.get("name")
        phone = customer.get("SoDienThoai") or customer.get("phone")
        email = customer.get("Email") or customer.get("email")

        if not name:
            return "Họ tên khách hàng không được bỏ trống."
        if not phone:
            return "Số điện thoại khách hàng không được bỏ trống."
        if email and not self.is_valid_email(email):
            return "Email không hợp lệ."

        for raw_customer in self.customers_raw:
            if not isinstance(raw_customer, dict):
                continue
            raw_id = as_text(raw_customer.get("MaKH"))
            if old_id and raw_id == old_id:
                continue
            if as_text(raw_customer.get("SoDienThoai")) == phone:
                return "Số điện thoại khách hàng đã tồn tại."
            if email and as_text(raw_customer.get("Email")).lower() == email.lower():
                return "Email khách hàng đã tồn tại."
        return ""

    def add_customer(self):
        customer = {
            "id": self.next_customer_id()
        }
        dialog = CustomerDialog(self, customer)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        customer = dialog.data()
        error = self.validate_customer(customer)
        if error:
            QMessageBox.warning(self, "Khách hàng", error)
            return

        query = """
            INSERT INTO KHACH_HANG (MaKH, HoTen, SoDienThoai, Email, DiaChi, MatKhau)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        data_store.execute_query(query, (
            customer.get("MaKH"),
            customer.get("HoTen"),
            customer.get("SoDienThoai"),
            customer.get("Email"),
            customer.get("DiaChi"),
            customer.get("MatKhau") or ""
        ))

        self.load_data()
        self.refresh_customers()
        self.refresh_dashboard()
        QMessageBox.information(self, "Khách hàng", "Đã thêm khách hàng.")

    def edit_selected_customer(self):
        raw_customer = self.find_raw_customer(self.selected_customer_id)
        if raw_customer is None:
            QMessageBox.information(self, "Khách hàng", "Vui lòng chọn khách hàng cần sửa.")
            return

        customer_data = {
            "MaKH": raw_customer.get("MaKH"),
            "HoTen": raw_customer.get("HoTen"),
            "SoDienThoai": raw_customer.get("SoDienThoai"),
            "Email": raw_customer.get("Email"),
            "DiaChi": raw_customer.get("DiaChi"),
        }

        dialog = CustomerDialog(self, customer_data)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated = dialog.data()
        query = """
                UPDATE KHACH_HANG 
                SET HoTen = ?, SoDienThoai = ?, Email = ?, DiaChi = ?
                WHERE MaKH = ?
            """
        data_store.execute_query(query, (
            updated.get("HoTen", ""),
            updated.get("SoDienThoai", ""),
            updated.get("Email", ""),
            updated.get("DiaChi", ""),
            self.selected_customer_id
        ))

        self.load_data()
        self.refresh_customers()
        self.refresh_dashboard()
        QMessageBox.information(self, "Khách hàng", "Đã cập nhật khách hàng.")

    def delete_selected_customer(self):
        raw_customer = self.find_raw_customer(self.selected_customer_id)
        if raw_customer is None:
            QMessageBox.information(self, "Khách hàng", "Vui lòng chọn khách hàng cần xóa.")
            return

        customer_name = raw_customer.get("HoTen", "Không rõ")
        customer_id = self.selected_customer_id

        # KIỂM TRA KHÁCH HÀNG CÓ ĐƠN HÀNG KHÔNG
        has_orders, order_list = self.check_customer_has_orders(customer_id)

        if has_orders:
            orders_str = ", ".join(order_list[:5])
            if len(order_list) > 5:
                orders_str += f", ... và {len(order_list) - 5} đơn khác"

            reply = QMessageBox.question(
                self,
                "Xóa khách hàng và tất cả dữ liệu",
                f"Khách hàng {customer_name} có {len(order_list)} đơn hàng.\n"
                f"Đơn hàng: {orders_str}\n\n"
                "Hành động này sẽ xóa TẤT CẢ:\n"
                "✅ Đơn hàng của khách hàng\n"
                "✅ Film trong đơn hàng\n"
                "✅ Dịch vụ cộng thêm của film\n\n"
                "Bạn có chắc chắn muốn tiếp tục?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.No:
                return

            # XÓA TẤT CẢ ĐƠN HÀNG VÀ DỮ LIỆU LIÊN QUAN
            try:
                self.delete_customer_orders(customer_id)
            except Exception as e:
                QMessageBox.critical(self, "Lỗi xóa dữ liệu", str(e))
                return

        # XÁC NHẬN XÓA KHÁCH HÀNG LẦN CUỐI
        reply = QMessageBox.question(
            self,
            "Xóa khách hàng",
            f"Bạn có chắc chắn muốn xóa khách hàng {customer_name}?\n"
            "Hành động này KHÔNG THỂ HOÀN TÁC!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            # XÓA KHÁCH HÀNG
            query = "DELETE FROM KHACH_HANG WHERE MaKH = ?"
            data_store.execute_query(query, (customer_id,))

            self.selected_customer_id = ""
            self.load_data()
            self.refresh_customers()
            self.refresh_dashboard()

            QMessageBox.information(
                self,
                "Xóa thành công",
                f"Đã xóa khách hàng {customer_name} và tất cả dữ liệu liên quan."
            )

        except Exception as e:
            error_msg = str(e)
            if "FOREIGN KEY" in error_msg or "REFERENCE" in error_msg:
                QMessageBox.warning(
                    self,
                    "Không thể xóa khách hàng",
                    f"Khách hàng {customer_name} vẫn còn dữ liệu liên quan.\n"
                    "Vui lòng thử lại."
                )
            else:
                QMessageBox.critical(self, "Lỗi xóa khách hàng", error_msg)

    def delete_customer_orders(self, customer_id):
        """Xóa tất cả đơn hàng và dữ liệu liên quan của khách hàng"""

        # 1. LẤY DANH SÁCH MÃ ĐƠN CỦA KHÁCH HÀNG
        orders_data = data_store.load_orders()
        orders = orders_data.get("orders", [])

        order_ids = []
        for order in orders:
            if isinstance(order, dict) and order.get("MaKH") == customer_id:
                order_ids.append(order.get("MaDH"))

        if not order_ids:
            return

        print(f"Bắt đầu xóa {len(order_ids)} đơn hàng của khách hàng {customer_id}")

        # 2. LẤY DANH SÁCH MÃ CHI TIẾT FILM
        film_ids = []
        all_films = data_store.load_films()
        for film in all_films:
            if isinstance(film, dict) and film.get("MaDH") in order_ids:
                film_ids.append(film.get("MaChiTietFilm"))

        print(f"Tìm thấy {len(film_ids)} film cần xóa")

        # 3. XÓA CHI_TIET_DV_CONG_THEM (DVCT của Film) - THỨ TỰ 1
        if film_ids:
            deleted_count = 0
            for film_id in film_ids:
                query = "DELETE FROM CHI_TIET_DV_CONG_THEM WHERE MaChiTietFilm = ?"
                data_store.execute_query(query, (film_id,))
                deleted_count += 1
            print(f"Đã xóa {deleted_count} DVCT")

        # 4. XÓA CHI_TIET_FILM (Film) - THỨ TỰ 2
        all_films = [f for f in all_films if f.get("MaDH") not in order_ids]
        data_store.save_films(all_films)
        print(f"Đã xóa {len(film_ids)} film")

        # 5. XÓA DON_HANG (Đơn hàng) - THỨ TỰ 3
        orders = [o for o in orders if o.get("MaKH") != customer_id]
        orders_data["orders"] = orders
        data_store.save_orders(orders_data)
        print(f"Đã xóa {len(order_ids)} đơn hàng")

        self.orders_data = orders_data

        print(f"✅ Đã xóa thành công tất cả dữ liệu của khách hàng {customer_id}")

    def edit_selected_service(self):
        if not self.selected_service_id:
            QMessageBox.information(self, "Dịch vụ", "Vui lòng chọn dịch vụ cần sửa.")
            return

        service = self.find_service(self.selected_service_id)
        if not service:
            QMessageBox.information(self, "Dịch vụ", "Không tìm thấy dịch vụ.")
            return

        old_id = as_text(service.get("MaDV"))
        dialog = ServiceDialog(self, service)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated = dialog.data()
        error = self.validate_service(updated, old_id=old_id)
        if error:
            QMessageBox.warning(self, "Dịch vụ", error)
            return

        service.clear()
        service.update(updated)
        data_store.save_services(self.services_data)
        self.selected_service_id = as_text(updated.get("MaDV"))
        self.refresh_services()

        if hasattr(self, "service_save_btn"):
            self.service_save_btn.setEnabled(True)
        if hasattr(self, "service_delete_btn"):
            self.service_delete_btn.setEnabled(True)

        QMessageBox.information(self, "Dịch vụ", "Đã cập nhật dịch vụ.")

    def show_order_detail_from_dashboard(self, row: int, column: int = 0):
        if row < 0 or row >= len(self.dashboard_order_rows):
            return
        self.show_order_detail_dialog(self.dashboard_order_rows[row])

    def show_order_detail_dialog(self, order: dict):
        dialog = QDialog(self)
        order_id = as_text(order.get("MaDH"))
        dialog.setWindowTitle(f"Chi tiết đơn hàng {order_id}")
        dialog.setMinimumSize(820, 620)
        dialog.resize(900, 680)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #FFFDF8;
            }
            QLabel {
                color: #4A3329;
                font-family: "Segoe UI";
                font-weight: 700;
                font-size: 12pt;
            }
            QTextEdit {
                background-color: #FBF6EF;
                color: #1F1A17;
                border: 1px solid #D9C9B7;
                border-radius: 8px;
                padding: 10px;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
        """)

        title = QLabel(f"Đơn {order_id} - {as_text(order.get('customer_name'))}")
        title.setWordWrap(True)

        detail = QTextEdit()
        detail.setReadOnly(True)
        detail.setPlainText(self.build_order_detail_text(order))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)

        layout = QVBoxLayout(dialog)
        layout.addWidget(title)
        layout.addWidget(detail)
        layout.addWidget(buttons)
        dialog.exec()

    def build_order_detail_text(self, order: dict):
        customers = data_store.load_customers()
        customer_name_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers if isinstance(c, dict)}
        customer_phone_map = {c.get("MaKH"): c.get("SoDienThoai", "") for c in customers if isinstance(c, dict)}
        customer_email_map = {c.get("MaKH"): c.get("Email", "") for c in customers if isinstance(c, dict)}
        customer_address_map = {c.get("MaKH"): c.get("DiaChi", "") for c in customers if isinstance(c, dict)}

        customer_id = order.get("MaKH")
        lines =  [
            f"Mã đơn: {as_text(order.get('MaDH'))}",
            f"Khách hàng: {customer_name_map.get(customer_id, 'Không rõ')}",
            f"SĐT: {customer_phone_map.get(customer_id, 'Không rõ')}",
            f"Email: {customer_email_map.get(customer_id, 'Không rõ')}",
            f"Địa chỉ: {customer_address_map.get(customer_id, 'Không rõ')}",
            f"Hình thức gửi: {as_text(order.get('HinhThucGuiFilm'))}",
            f"Ngày nhận: {as_text(order.get('NgayNhan'))}",
            f"Ngày hoàn thành: {as_text(order.get('NgayHoanThanh'))}",
            f"Ngày bàn giao: {as_text(order.get('NgayBanGiao'))}",
            f"Trạng thái đơn: {as_text(order.get('TrangThaiDH'))}",
            f"Trạng thái thanh toán: {as_text(order.get('TrangThaiThanhToan'))}",
            f"Phương thức thanh toán: {as_text(order.get('HinhThucThanhToan'))}",
            f"Tạm tính: {money(order.get('TamTinh', 0))}",
            f"Giảm giá: {money(order.get('GiamGia', 0))}",
            f"Tổng thanh toán: {money(order.get('TongTien', 0))}",
            f"Link ảnh: {as_text(order.get('LinkThuMucHinhAnh'))}",
            f"Voucher: {as_text(order.get('MaVoucher'))}",
            "",
            "Danh sách film:",
        ]

        films = order.get("films", []) if isinstance(order.get("films"), list) else []
        if not films:
            lines.append("Không có cuộn film.")
        else:
            for index, film in enumerate(films, start=1):
                if not isinstance(film, dict):
                    continue
                extra_text = self.format_extra_services(film)
                negative_text = "Có" if film.get("NhanAmBan") == 1 else "Không"
                lines.extend([
                    "",
                    f"{index}. {as_text(film.get('TenFilm'))}",
                    f"   Barcode: {as_text(film.get('MaVachRoll'))}",
                    f"   Loại film: {as_text(film.get('KieuFilm'))}",
                    f"   Dịch vụ: {as_text(film.get('MaDV'))}",
                    f"   DV cộng thêm: {extra_text}",
                    f"   Nhận âm bản: {negative_text}",
                    f"   Trạng thái film: {as_text(film.get('TrangThaiXuLy'))}",
                    f"   Giá: {money(film.get('ThanhTien', 0))}",
                    f"   Link ảnh: {as_text(film.get('LinkAnhChiTiet'))}",
                ])
        return "\n".join(lines)

    def order_image_reference(self, order: dict) -> str:
        for key in ("drive_link", "LinkThuMucHinhAnh", "link_thu_muc_hinh_anh", "image_folder_link", "folder_link", "link_anh"):
            value = as_text(order.get(key)).strip()
            if value:
                return value
        return ""

    def film_image_reference(self, film: dict) -> str:
        for key in ("drive_link", "LinkAnhChiTiet", "image_link"):
            value = as_text(film.get(key)).strip()
            if value:
                return value
        return ""

    def format_extra_services(self, film: dict) -> str:
        ma_chi_tiet_film = film.get("MaChiTietFilm")
        if ma_chi_tiet_film:
            extra_ids = data_store.get_chi_tiet_dvct_by_film(ma_chi_tiet_film)
            if extra_ids:
                extra_by_id = {
                    as_text(service.get("MaDVCT") or service.get("id")): as_text(
                        service.get("TenDVCT") or service.get("name"))
                    for service in self.sub_services
                }
                names = [extra_by_id.get(as_text(extra_id), "") for extra_id in extra_ids]
                names = [name for name in names if name]
                if names:
                    return ", ".join(names)
        return "Không"

    def refresh_hr(self):
        employees = data_store.load_staffs()
        self.accounts_data["employees"] = employees

        self.selected_staff_id = ""
        query = self.line_text("hr_search_input").lower().strip()
        raw_combo_text = self.combo_text("hr_role_combo")
        role_filter = self.normalize_role(raw_combo_text)

        filtered = []
        rows = []

        for employee in employees:
            emp_id = as_text(employee.get("MaNV"))
            emp_name = as_text(employee.get("TenNV"))
            emp_username = as_text(employee.get("TenDangNhap"))
            emp_role = as_text(employee.get("ChucVu"))
            role = self.normalize_role(emp_role)

            searchable = " ".join([emp_id, emp_name, emp_username, emp_role]).lower()
            if query and query not in searchable:
                continue
            if raw_combo_text and "tất cả" not in raw_combo_text.lower() and role_filter != role:
                continue
            filtered.append(employee)
            rows.append([
                emp_id,
                emp_name,
                emp_role,
                emp_username
            ])

        self.hr_rows = filtered

        self.hr_table.setRowCount(0)
        self.fill_table("hr_table", ["Mã NV", "Họ tên", "Chức vụ", "Tên đăng nhập"], rows)
        self.update_hr_action_buttons()

        # FORCE REFRESH
        table = getattr(self, "hr_table", None)
        if table is not None:
            table.viewport().update()
            table.update()

    def refresh_hr_filters(self):
        if hasattr(self, "hr_search_input"):
            self.hr_search_input.clear()
        if hasattr(self, "hr_role_combo"):
            self.hr_role_combo.setCurrentIndex(0)
        self.selected_staff_id = ""

        self.accounts_data["employees"] = data_store.load_staffs()
        self.refresh_hr()

    def on_staff_selected(self):
        row = self.current_row("hr_table")
        if row < 0 or row >= len(self.hr_rows):
            self.selected_staff_id = ""
            self.update_hr_action_buttons()
            return
        staff=self.hr_rows[row]
        self.selected_staff_id = as_text(staff.get("MaNV"))
        self.update_hr_action_buttons()

    def find_staff(self, staff_id):
        return next((staff for staff in self.accounts_data.get("employees", [])
                     if as_text(staff.get("MaNV")) == staff_id), None)

    def validate_staff(self, staff, old_id=""):
        staff_id = as_text(staff.get("MaNV"))
        staff_name = as_text(staff.get("TenNV"))
        staff_username = as_text(staff.get("TenDangNhap"))
        if not staff_id or not staff_name or not staff_username:
            return "Mã nhân viên, họ tên và tên đăng nhập không được bỏ trống."

        employees = self.accounts_data.get("employees", [])
        for item in employees:
            item_id = as_text(item.get("MaNV"))
            item_username = as_text(item.get("TenDangNhap"))

            if old_id and item_id == old_id:
                continue
            if item_id == staff_id:
                return "Mã nhân viên đã tồn tại."
            if item_username.lower() == staff_username.lower():
                return "Tên đăng nhập đã tồn tại."
        return ""

    def add_staff(self):
        dialog = StaffDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        staff = dialog.data()

        if not staff.get("MaNV"):
            existing_ids = [s.get("MaNV", "") for s in data_store.load_staffs()]
            max_num = 0
            for eid in existing_ids:
                if eid.startswith("NV"):
                    try:
                        num = int(eid.replace("NV", ""))
                        if num > max_num:
                            max_num = num
                    except:
                        pass
            staff["MaNV"] = f"NV{max_num + 1:03d}"

        if not staff.get("MatKhau"):
            QMessageBox.warning(self, "Nhân sự", "Mật khẩu không được bỏ trống khi thêm mới.")
            return

        error = self.validate_staff(staff)
        if error:
            QMessageBox.warning(self, "Nhân sự", error)
            return

        # THÊM TRỰC TIẾP VÀO SQL
        query = """
            INSERT INTO NHAN_VIEN (MaNV, TenNV, ChucVu, TenDangNhap, MatKhau)
            VALUES (?, ?, ?, ?, ?)
        """
        data_store.execute_query(query, (
            staff.get("MaNV"),
            staff.get("TenNV"),
            staff.get("ChucVu"),
            staff.get("TenDangNhap"),
            staff.get("MatKhau")
        ))

        self.load_data()
        self.refresh_hr()
        self.update_hr_action_buttons()

        QMessageBox.information(self, "Nhân sự", f"Đã thêm nhân viên {staff.get('TenNV')}.")

    def delete_selected_staff(self):
        staff = self.find_staff(self.selected_staff_id)
        if not staff:
            QMessageBox.information(self, "Nhân sự", "Vui lòng chọn nhân viên cần xóa.")
            return

        has_orders, order_list = self.check_staff_has_orders(self.selected_staff_id)
        if has_orders:
            orders_str = ", ".join(order_list[:5])
            if len(order_list) > 5:
                orders_str += f", ... và {len(order_list) - 5} đơn khác"
            QMessageBox.warning(
                self,
                "Không thể xóa nhân viên",
                f"Nhân viên '{staff.get('TenNV')}' đang xử lý {len(order_list)} đơn hàng.\n"
                f"Đơn hàng: {orders_str}\n\n"
                "Vui lòng chuyển đơn hàng cho nhân viên khác trước khi xóa."
            )
            return

        reply = QMessageBox.question(
            self,
            "Xóa nhân viên",
            f"Bạn có chắc muốn xóa nhân viên {staff.get('TenNV')}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        query = "DELETE FROM NHAN_VIEN WHERE MaNV = ?"
        data_store.execute_query(query, (self.selected_staff_id,))

        self.selected_staff_id = ""
        self.load_data()
        self.refresh_hr()
        self.update_hr_action_buttons()
        QMessageBox.information(self, "Nhân sự", f"Đã xóa nhân viên {staff.get('TenNV')}.")

    def refresh_services(self):
        query = self.line_text("service_search_input").lower().strip()
        services_data = self.services_data

        if isinstance(services_data, list):
            services_list = services_data
        else:
            services_list = services_data.get("services", [])

        if not isinstance(services_list, list):
            services_list = []

        filtered = []
        rows = []
        for service in services_list:
            if not isinstance(service, dict):
                continue
            searchable = " ".join([
                as_text(service.get("MaDV")),
                as_text(service.get("TenDV")),
                as_text(service.get("KhoFilm")),
                as_text(service.get("LoaiHoaChat"))
            ]).lower()
            if query and query not in searchable:
                continue
            filtered.append(service)
            rows.append([
                as_text(service.get("MaDV")),
                as_text(service.get("TenDV")),
                money(service.get("GiaGoc", 0)),
                as_text(service.get("LoaiHoaChat")),
                as_text(service.get("KhoFilm"))
            ])
        self.service_rows = filtered
        self.fill_table("service_table", ["Mã DV", "Tên dịch vụ", "Giá", "Hóa chất", "Khổ film"], rows)

        # FORCE REFRESH
        table = getattr(self, "service_table", None)
        if table is not None:
            table.viewport().update()
            table.update()

    def on_service_form_changed(self):
        if self.selected_service_id:
            if hasattr(self, "service_save_btn"):
                self.service_save_btn.setEnabled(True)

    def on_service_selected(self):
        row = self.current_row("service_table")
        if row < 0 or row >= len(self.service_rows):
            self.selected_service_id = ""

            if hasattr(self, "service_save_btn"):
                self.service_save_btn.setEnabled(False)
            if hasattr(self, "service_delete_btn"):
                self.service_delete_btn.setEnabled(False)
            return

        service = self.service_rows[row]
        self.selected_service_id = as_text(service.get("MaDV"))

        self.set_line_text("service_name_edit", as_text(service.get("TenDV")))
        self.set_line_text("service_price_edit", str(as_int(service.get("GiaGoc"))))
        self.set_line_text("txtLoaiHoaChat", as_text(service.get("LoaiHoaChat")))
        self.set_line_text("txtKhoFilm", as_text(service.get("KhoFilm")))

        if hasattr(self, "service_save_btn"):
            self.service_save_btn.setEnabled(True)
        if hasattr(self, "service_delete_btn"):
            self.service_delete_btn.setEnabled(True)

    def find_service(self, service_id):
        services_data = self.services_data
        if isinstance(services_data, list):
            services_list = services_data
        else:
            services_list = services_data.get("services", [])

        for service in services_list:
            if as_text(service.get("MaDV")) == service_id:
                return service
        return None

    def validate_service(self, service, old_id=""):
        service_id = service.get("MaDV")
        service_name = service.get("TenDV")
        service_price = as_int(service.get("GiaGoc"), -1)
        if not service_id or not service_name:
            return "Mã dịch vụ và tên dịch vụ không được bỏ trống."
        if service_price < 0:
            return "Giá phải là số nguyên >= 0."

        services_data = self.services_data
        if isinstance(services_data, list):
            services_list = services_data
        else:
            services_list = services_data.get("services", [])

        for item in services_list:
            if old_id and as_text(item.get("MaDV")) == old_id:
                continue
            if as_text(item.get("MaDV")) == service_id:
                return "Mã dịch vụ đã tồn tại."
        return ""

    def add_service(self):
        dialog = ServiceDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        service = dialog.data()
        error = self.validate_service(service)
        if error:
            QMessageBox.warning(self, "Dịch vụ", error)
            return

        services_data = self.services_data
        if isinstance(services_data, list):
            services_list = services_data
        else:
            services_list = services_data.get("services", [])

        services_list.append(service)

        if isinstance(self.services_data, list):
            self.services_data = services_list
        else:
            self.services_data["services"] = services_list

        data_store.save_services(self.services_data)
        self.refresh_services()
        QMessageBox.information(self, "Dịch vụ", "Đã thêm dịch vụ.")

    def delete_selected_service(self):
        if not self.selected_service_id:
            QMessageBox.information(self, "Dịch vụ", "Vui lòng chọn dịch vụ cần xóa.")
            return

        in_use, film_id = self.check_service_in_use(self.selected_service_id)
        if in_use:
            QMessageBox.warning(
                self,
                "Không thể xóa dịch vụ",
                f"Dịch vụ '{self.selected_service_id}' đang được sử dụng trong film {film_id}.\n"
                "Vui lòng xóa film hoặc cập nhật dịch vụ trước khi xóa."
            )
            return

        service = self.find_service(self.selected_service_id)
        if not service:
            return

        reply = QMessageBox.question(
            self,
            "Xóa dịch vụ",
            f"Bạn có chắc muốn xóa dịch vụ {as_text(service.get('TenDV'))}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        services_data = self.services_data
        if isinstance(services_data, list):
            services_list = services_data
        else:
            services_list = services_data.get("services", [])

        services_list = [s for s in services_list if s.get("MaDV") != self.selected_service_id]

        if isinstance(self.services_data, list):
            self.services_data = services_list
        else:
            self.services_data["services"] = services_list

        data_store.save_services(self.services_data)

        self.selected_service_id = ""
        self.refresh_services()
        self.clear_service_form()
        QMessageBox.information(self, "Dịch vụ", "Đã xóa dịch vụ.")

    def clear_service_form(self):
        self.selected_service_id = ""
        for field_name in ("service_name_edit", "service_price_edit", "txtLoaiHoaChat", "txtKhoFilm"):
            self.set_line_text(field_name, "")
        table = getattr(self, "service_table", None)
        if table is not None:
            table.clearSelection()
        if hasattr(self, "service_name_edit"):
            self.service_name_edit.setPlaceholderText("VD: Combo Tráng & Scan 48h")
        if hasattr(self, "service_price_edit"):
            self.service_price_edit.setPlaceholderText("VD: 100,000 VNĐ")
        if hasattr(self, "txtLoaiHoaChat"):
            self.txtLoaiHoaChat.setPlaceholderText("VD: CPAC")
        if hasattr(self, "txtKhoFilm"):
            self.txtKhoFilm.setPlaceholderText("VD: 35")

    def refresh_sub_services(self):
        self.sub_services = data_store.load_extra_services()

        query = self.line_text("txtSearchInput").lower().strip()
        filtered = []
        rows = []

        for service in self.sub_services:
            searchable = " ".join([
                as_text(service.get("MaDVCT")),
                as_text(service.get("TenDVCT"))
            ]).lower()
            if query and query not in searchable:
                continue
            filtered.append(service)
            rows.append([
                as_text(service.get("MaDVCT")),
                as_text(service.get("TenDVCT")),
                money(service.get("GiaCongThem"))
            ])

        self.sub_service_rows = filtered
        self.fill_table("tableSubServices", ["Mã DVCT", "Tên DVCT", "Giá"], rows)

        if not filtered:
            self.selected_sub_service_id = ""
            self.set_label_text("lblSubServiceIDValue", "")
            self.set_label_text("lblSubServiceNameValue", "")
            self.set_label_text("lblPriceValue", "")

        # FORCE REFRESH
        table = getattr(self, "tableSubServices", None)
        if table is not None:
            table.viewport().update()
            table.update()

    def on_sub_service_selected(self):
        row = self.current_row("tableSubServices")
        if row < 0 or row >= len(self.sub_service_rows):
            self.selected_sub_service_id = ""
            self.set_label_text("lblSubServiceIDValue", "")
            self.set_label_text("lblSubServiceNameValue", "")
            self.set_label_text("lblPriceValue", "")
            return

        service = self.sub_service_rows[row]
        self.selected_sub_service_id = as_text(service.get("MaDVCT"))

        self.set_label_text("lblSubServiceIDValue", as_text(service.get("MaDVCT")))
        self.set_label_text("lblSubServiceNameValue", as_text(service.get("TenDVCT")))
        self.set_label_text("lblPriceValue", money(service.get("GiaCongThem")))

    def find_sub_service(self, service_id):
        if not service_id:
            return None
        for item in self.sub_services:
            if as_text(item.get("MaDVCT")) == service_id:
                return item
        return None

    def validate_sub_service(self, service, old_id=""):
        if not service.get("MaDVCT") or not service.get("TenDVCT"):
            return "Mã và tên dịch vụ cộng thêm không được bỏ trống."

        gia = as_int(service.get("GiaCongThem"), -1)
        if gia < 0:
            return "Giá phải là số nguyên >= 0."

        for item in self.sub_services:
            item_id = as_text(item.get("MaDVCT"))
            if old_id and item_id == old_id:
                continue
            if item_id == service.get("MaDVCT"):
                return "Mã dịch vụ cộng thêm đã tồn tại."

        return ""

    def add_sub_service(self):
        dialog = ExtraServiceDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        service = dialog.data()
        error = self.validate_sub_service(service)
        if error:
            QMessageBox.warning(self, "DV cộng thêm", error)
            return

        # THÊM TRỰC TIẾP VÀO SQL
        query = """
            INSERT INTO DICH_VU_CONG_THEM (MaDVCT, TenDVCT, GiaCongThem)
            VALUES (?, ?, ?)
        """
        data_store.execute_query(query, (
            service.get("MaDVCT"),
            service.get("TenDVCT"),
            service.get("GiaCongThem", 0)
        ))

        # LOAD LẠI DỮ LIỆU
        self.sub_services = data_store.load_extra_services()
        self.refresh_sub_services()
        QMessageBox.information(self, "DV cộng thêm", f"Đã thêm dịch vụ cộng thêm {service.get('TenDVCT')}.")

    def edit_selected_sub_service(self):
        if not self.selected_sub_service_id:
            QMessageBox.information(self, "DV cộng thêm", "Vui lòng chọn dịch vụ cộng thêm cần sửa.")
            return

        service = self.find_sub_service(self.selected_sub_service_id)
        if not service:
            QMessageBox.information(self, "DV cộng thêm", "Không tìm thấy dịch vụ cộng thêm.")
            return

        old_id = as_text(service.get("MaDVCT"))
        dialog = ExtraServiceDialog(self, service)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated = dialog.data()
        updated["MaDVCT"] = old_id

        error = self.validate_sub_service(updated, old_id=old_id)
        if error:
            QMessageBox.warning(self, "DV cộng thêm", error)
            return

        # CẬP NHẬT TRỰC TIẾP VÀO SQL
        query = """
            UPDATE DICH_VU_CONG_THEM 
            SET TenDVCT = ?, GiaCongThem = ?
            WHERE MaDVCT = ?
        """
        data_store.execute_query(query, (
            updated.get("TenDVCT"),
            updated.get("GiaCongThem", 0),
            old_id
        ))

        # LOAD LẠI DỮ LIỆU
        self.sub_services = data_store.load_extra_services()
        self.selected_sub_service_id = as_text(updated.get("MaDVCT"))
        self.refresh_sub_services()
        QMessageBox.information(self, "DV cộng thêm", f"Đã cập nhật dịch vụ cộng thêm {updated.get('TenDVCT')}.")

    def edit_selected_staff(self):
        staff = self.find_staff(self.selected_staff_id)
        if not staff:
            QMessageBox.information(self, "Nhân sự", "Vui lòng chọn nhân viên cần sửa.")
            return

        old_id = as_text(staff.get("MaNV"))
        dialog = StaffDialog(self, staff)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated = dialog.data()

        updated["MaNV"] = old_id

        error = self.validate_staff(updated, old_id=old_id)
        if error:
            QMessageBox.warning(self, "Nhân sự", error)
            return
        query = """
                UPDATE NHAN_VIEN 
                SET TenNV = ?, ChucVu = ?, TenDangNhap = ?, MatKhau = ?
                WHERE MaNV = ?
            """
        password = updated.get("MatKhau", "")
        # NẾU CÓ MẬT KHẨU MỚI THÌ UPDATE, KHÔNG THÌ GIỮ NGUYÊN
        if password and password != staff.get("MatKhau"):
            data_store.execute_query(query, (
                updated.get("TenNV", ""),
                updated.get("ChucVu", ""),
                updated.get("TenDangNhap", ""),
                password,
                old_id
            ))
        else:
            query_no_pass = """
                    UPDATE NHAN_VIEN 
                    SET TenNV = ?, ChucVu = ?, TenDangNhap = ?
                    WHERE MaNV = ?
                """
            data_store.execute_query(query_no_pass, (
                updated.get("TenNV", ""),
                updated.get("ChucVu", ""),
                updated.get("TenDangNhap", ""),
                old_id
            ))

        self.load_data()
        self.selected_staff_id = as_text(updated.get("MaNV"))
        self.refresh_hr()
        self.refresh_all()
        self.update_hr_action_buttons()

        QMessageBox.information(self, "Nhân sự", f"Đã cập nhật nhân viên {updated.get('TenNV')}.")

    def delete_selected_sub_service(self):
        if not self.selected_sub_service_id:
            QMessageBox.information(self, "DV cộng thêm", "Vui lòng chọn dịch vụ cộng thêm cần xóa.")
            return

        in_use, film_id = self.check_extra_service_in_use(self.selected_sub_service_id)
        if in_use:
            QMessageBox.warning(
                self,
                "Không thể xóa dịch vụ cộng thêm",
                f"DVCT '{self.selected_sub_service_id}' đang được sử dụng trong film {film_id}.\n"
                "Vui lòng xóa film hoặc cập nhật DVCT trước khi xóa."
            )
            return

        service = self.find_sub_service(self.selected_sub_service_id)
        if not service:
            return

        reply = QMessageBox.question(
            self,
            "Xóa DVCT",
            f"Bạn có chắc muốn xóa {as_text(service.get('TenDVCT'))}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # XÓA TRỰC TIẾP TỪ SQL
        query = "DELETE FROM DICH_VU_CONG_THEM WHERE MaDVCT = ?"
        data_store.execute_query(query, (self.selected_sub_service_id,))

        # LOAD LẠI DỮ LIỆU
        self.sub_services = data_store.load_extra_services()
        self.selected_sub_service_id = ""
        self.refresh_sub_services()
        QMessageBox.information(self, "DV cộng thêm", f"Đã xóa dịch vụ cộng thêm {service.get('TenDVCT')}.")

    def refresh_vouchers(self):
        self.vouchers = data_store.load_vouchers()

        query = self.line_text("txtSearchInputVoucher").lower().strip()
        filtered = []
        rows = []
        for voucher in self.vouchers:
            if not isinstance(voucher, dict):
                continue
            searchable = " ".join([
                as_text(voucher.get("MaVoucher")),
                as_text(voucher.get("TenVoucher")),
                as_text(voucher.get("LoaiGiamGia"))
            ]).lower()
            if query and query not in searchable:
                continue
            filtered.append(voucher)
            rows.append([
                as_text(voucher.get("MaVoucher")),
                as_text(voucher.get("TenVoucher")),
                as_text(voucher.get("LoaiGiamGia")),
                as_text(voucher.get("GiaTriGiam")),
                as_text(voucher.get("NgayBatDau")),
                as_text(voucher.get("NgayKetThuc")),
                as_text(voucher.get("SoLuongDaSuDung")),
                as_text(voucher.get("SoLuongSuDungToiDa"))
            ])
        self.voucher_rows = filtered
        self.fill_table("tableVouchers", ["Mã", "Tên", "Loại", "Giá trị", "Bắt đầu", "Kết thúc", "Đã dùng", "Giới hạn"],
                        rows)

        # FORCE REFRESH
        table = getattr(self, "tableVouchers", None)
        if table is not None:
            table.viewport().update()
            table.update()

    def on_voucher_selected(self):
        row = self.current_row("tableVouchers")
        if row < 0 or row >= len(self.voucher_rows):
            return
        voucher = self.voucher_rows[row]
        self.selected_voucher_code = as_text(voucher.get("MaVoucher"))
        self.set_label_text("lblVoucherIDValue", as_text(voucher.get("MaVoucher")))
        self.set_label_text("lblVoucherNameValue", as_text(voucher.get("TenVoucher")))
        self.set_label_text("lblVoucherValueInput", f"{voucher.get('GiaTriGiam', '')} - {voucher.get('LoaiGiamGia', '')}")
        self.set_text_edit("txtVoucherDescription", self.voucher_description(voucher))
        self.set_date_edit("dateEditStartDate", as_text(voucher.get("NgayBatDau")))
        self.set_date_edit("dateEditEndDate", as_text(voucher.get("NgayKetThuc")))

    def voucher_description(self, voucher):
        return "\n".join([
            f"Loại giảm giá: {as_text(voucher.get('LoaiGiamGia'))}",
            f"Giá trị giảm: {as_text(voucher.get('GiaTriGiam'))}",
            f"Lượt dùng: {as_text(voucher.get('SoLuongDaSuDung'))}/{as_text(voucher.get('SoLuongSuDungToiDa'))}"
        ])

    def find_voucher(self, code):
        if not code:
            return None
        for item in self.vouchers:
            if as_text(item.get("MaVoucher")) == code:
                return item
        return None

    def check_voucher_in_use(self, voucher_code):
        orders_data = data_store.load_orders()
        orders = orders_data.get("orders", [])

        for order in orders:
            if order.get("MaVoucher") == voucher_code:
                return True, order.get("MaDH")
        return False, None

    def check_service_in_use(self, service_id):
        films = data_store.load_films()

        for film in films:
            if film.get("MaDV") == service_id:
                return True, film.get("MaChiTietFilm")
        return False, None

    def check_extra_service_in_use(self, extra_service_id):
        chi_tiet_list = data_store.load_chi_tiet_dvct()

        for item in chi_tiet_list:
            if item.get("MaDVCT") == extra_service_id:
                return True, item.get("MaChiTietFilm")
        return False, None

    def check_customer_has_orders(self, customer_id):
        orders_data = data_store.load_orders()
        orders = orders_data.get("orders", [])

        customer_orders = []
        for order in orders:
            if isinstance(order, dict) and order.get("MaKH") == customer_id:
                customer_orders.append(order.get("MaDH"))

        return len(customer_orders) > 0, customer_orders

    def check_staff_has_orders(self, staff_id):
        orders_data = data_store.load_orders()
        orders = orders_data.get("orders", [])

        staff_orders = []
        for order in orders:
            if order.get("MaNV") == staff_id:
                staff_orders.append(order.get("MaDH"))

        return len(staff_orders) > 0, staff_orders

    def validate_voucher(self, voucher, old_code=""):
        if not voucher.get("MaVoucher") or not voucher.get("TenVoucher"):
            return "Mã và tên voucher không được bỏ trống."

        value = as_int(voucher.get("GiaTriGiam"), -1)
        if value <= 0:
            return "Giá trị giảm phải > 0."

        if voucher.get("LoaiGiamGia") == "Phần trăm" and not (1 <= value <= 100):
            return "Giá trị giảm phần trăm phải từ 1 đến 100."

        if as_text(voucher.get("NgayKetThuc")) < as_text(voucher.get("NgayBatDau")):
            return "Ngày kết thúc không được trước ngày bắt đầu."

        if as_int(voucher.get("SoLuongSuDungToiDa")) < as_int(voucher.get("SoLuongDaSuDung")):
            return "Giới hạn sử dụng phải >= số lượt đã dùng."

        for item in self.vouchers:
            if old_code and as_text(item.get("MaVoucher")) == old_code:
                continue
            if as_text(item.get("MaVoucher")) == voucher.get("MaVoucher"):
                return "Mã voucher đã tồn tại."

        return ""

    def add_voucher(self):
        dialog = VoucherDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        voucher = dialog.data()
        error = self.validate_voucher(voucher)
        if error:
            QMessageBox.warning(self, "Voucher", error)
            return

        query = """
            INSERT INTO VOUCHER (MaVoucher, TenVoucher, LoaiGiamGia, GiaTriGiam, 
                NgayBatDau, NgayKetThuc, SoLuongDaSuDung, SoLuongSuDungToiDa)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        data_store.execute_query(query, (
            voucher.get("MaVoucher"),
            voucher.get("TenVoucher"),
            voucher.get("LoaiGiamGia"),
            voucher.get("GiaTriGiam", 0),
            voucher.get("NgayBatDau"),
            voucher.get("NgayKetThuc"),
            voucher.get("SoLuongDaSuDung", 0),
            voucher.get("SoLuongSuDungToiDa", 0)
        ))
        self.vouchers = data_store.load_vouchers()
        self.refresh_vouchers()
        QMessageBox.information(self, "Voucher", "Đã thêm voucher.")

    def edit_selected_voucher(self):
        if not self.selected_voucher_code:
            QMessageBox.information(self, "Voucher", "Vui lòng chọn voucher cần sửa.")
            return

        voucher = self.find_voucher(self.selected_voucher_code)
        if not voucher:
            QMessageBox.information(self, "Voucher", "Không tìm thấy voucher.")
            return

        old_code = as_text(voucher.get("MaVoucher"))
        dialog = VoucherDialog(self, voucher)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated = dialog.data()
        updated["MaVoucher"] = old_code

        error = self.validate_voucher(updated, old_code=old_code)
        if error:
            QMessageBox.warning(self, "Voucher", error)
            return

        query = """
            UPDATE VOUCHER 
            SET TenVoucher = ?, LoaiGiamGia = ?, GiaTriGiam = ?,
                NgayBatDau = ?, NgayKetThuc = ?, SoLuongDaSuDung = ?, SoLuongSuDungToiDa = ?
            WHERE MaVoucher = ?
        """
        data_store.execute_query(query, (
            updated.get("TenVoucher"),
            updated.get("LoaiGiamGia"),
            updated.get("GiaTriGiam", 0),
            updated.get("NgayBatDau"),
            updated.get("NgayKetThuc"),
            updated.get("SoLuongDaSuDung", 0),
            updated.get("SoLuongSuDungToiDa", 0),
            old_code
        ))

        self.vouchers = data_store.load_vouchers()
        self.selected_voucher_code = as_text(updated.get("MaVoucher"))
        self.refresh_vouchers()
        QMessageBox.information(self, "Voucher", "Đã cập nhật voucher.")

    def delete_selected_voucher(self):
        if not self.selected_voucher_code:
            QMessageBox.information(self, "Voucher", "Vui lòng chọn voucher cần xóa.")
            return

        in_use, order_id = self.check_voucher_in_use(self.selected_voucher_code)
        if in_use:
            QMessageBox.warning(
                self,
                "Không thể xóa voucher",
                f"Voucher '{self.selected_voucher_code}' đang được sử dụng trong đơn hàng {order_id}.\n"
                "Vui lòng xóa đơn hàng hoặc cập nhật voucher trước khi xóa."
            )
            return

        voucher = self.find_voucher(self.selected_voucher_code)
        if not voucher:
            QMessageBox.information(self, "Voucher", "Không tìm thấy voucher.")
            return

        reply = QMessageBox.question(
            self,
            "Xóa voucher",
            f"Bạn có chắc muốn xóa voucher {as_text(voucher.get('TenVoucher'))}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        query = "DELETE FROM VOUCHER WHERE MaVoucher = ?"
        data_store.execute_query(query, (self.selected_voucher_code,))

        self.vouchers = data_store.load_vouchers()
        self.selected_voucher_code = ""
        self.refresh_vouchers()

        self.set_label_text("lblVoucherIDValue", "")
        self.set_label_text("lblVoucherNameValue", "")
        self.set_label_text("lblVoucherValueInput", "")
        self.set_text_edit("txtVoucherDescription", "")

        QMessageBox.information(self, "Voucher", f"Đã xóa voucher {voucher.get('TenVoucher')}.")

    def export_report_excel(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
            from openpyxl.utils import get_column_letter
        except Exception as error:
            QMessageBox.critical(self, "Lỗi xuất Excel", f"Không import được openpyxl: {error}")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Lưu báo cáo Excel", "bao_cao_411_lab.xlsx", "Excel (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"

        try:
            workbook = Workbook()
            header_font = Font(bold=True, color="1F1A17")
            fill = PatternFill("solid", fgColor="DED4C8")
            border = Border(
                left=Side(style="thin", color="DED4C8"),
                right=Side(style="thin", color="DED4C8"),
                top=Side(style="thin", color="DED4C8"),
                bottom=Side(style="thin", color="DED4C8")
            )

            def write_sheet(sheet, headers, rows):
                sheet.append(headers)
                for row in rows:
                    sheet.append(row)
                sheet.freeze_panes = "A2"
                for cell in sheet[1]:
                    cell.font = header_font
                    cell.fill = fill
                    cell.alignment = Alignment(horizontal="center")
                for row in sheet.iter_rows():
                    for cell in row:
                        cell.border = border
                for column in sheet.columns:
                    try:
                        width = max(len(as_text(cell.value)) for cell in column) + 2
                        sheet.column_dimensions[get_column_letter(column[0].column)].width = min(40, max(10, width))
                    except:
                        pass

            orders = self.orders_data.get("orders", [])
            employees = self.accounts_data.get("employees", [])
            services = self.services_data.get("services", [])
            customers = getattr(self, "customers_raw", [])

            customer_map = {}
            for c in customers:
                if isinstance(c, dict):
                    customer_map[c.get("MaKH")] = c

            staff_map = {}
            for e in employees:
                if isinstance(e, dict):
                    staff_map[e.get("MaNV")] = e

            overview = [
                ["Tổng số đơn", len(orders)],
                ["Tổng doanh thu", money(self.paid_revenue(orders))],
                ["Tổng số cuộn film", sum(len(order.get("films", [])) for order in orders if isinstance(order, dict))],
                ["Số đơn chờ tiếp nhận",
                 sum(1 for order in orders if isinstance(order, dict) and order.get("TrangThaiDH") == "Chờ tiếp nhận")],
                ["Số đơn đang xử lý",
                 sum(1 for order in orders if isinstance(order, dict) and order.get("TrangThaiDH") == "Đang xử lý")],
                ["Số đơn đã hoàn thành",
                 sum(1 for order in orders if isinstance(order, dict) and order.get("TrangThaiDH") == "Đã hoàn thành")],
                ["Số đơn đã lưu kho",
                 sum(1 for order in orders if isinstance(order, dict) and order.get("TrangThaiDH") == "Đã lưu kho")],
                ["Số khách hàng", len(customers)],
                ["Số nhân viên", len(employees)],
                ["Số dịch vụ", len(services)],
                ["Số dịch vụ cộng thêm", len(self.sub_services)],
                ["Số voucher", len(self.vouchers)],
            ]
            sheet = workbook.active
            sheet.title = "TongQuan"
            write_sheet(sheet, ["Chỉ số", "Giá trị"], overview)

            order_rows = []
            for order in orders:
                if not isinstance(order, dict):
                    continue
                customer = customer_map.get(order.get("MaKH"), {})
                staff = staff_map.get(order.get("MaNV"), {})
                order_rows.append([
                    as_text(order.get("MaDH")),
                    as_text(customer.get("HoTen", "")),
                    as_text(customer.get("SoDienThoai", "")),
                    as_text(customer.get("Email", "")),
                    as_text(staff.get("TenNV", "")),
                    as_text(order.get("NgayNhan", "")),
                    as_text(order.get("NgayHoanThanh", "")),
                    as_text(order.get("TrangThaiDH", "")),
                    as_text(order.get("TrangThaiThanhToan", "")),
                    money(order.get("TongTien", 0)),
                    as_text(order.get("HinhThucGuiFilm", "")),
                ])
            write_sheet(
                workbook.create_sheet("DonHang"),
                ["Mã đơn", "Khách hàng", "SĐT", "Email", "Nhân viên", "Ngày nhận", "Ngày hoàn thành", "Trạng thái",
                 "Thanh toán", "Tổng tiền", "Hình thức gửi"],
                order_rows
            )

            staff_rows = []
            for employee in employees:
                if not isinstance(employee, dict):
                    continue
                order_count = sum(
                    1 for order in orders if isinstance(order, dict) and order.get("MaNV") == employee.get("MaNV"))
                staff_rows.append([
                    as_text(employee.get("MaNV")),
                    as_text(employee.get("TenNV")),
                    as_text(employee.get("TenDangNhap")),
                    as_text(employee.get("ChucVu", "Nhân viên")),
                    str(order_count),
                ])
            write_sheet(
                workbook.create_sheet("NhanSu"),
                ["Mã nhân viên", "Họ tên", "Tên đăng nhập", "Chức vụ", "Số đơn"],
                staff_rows
            )

            service_rows = []
            for service in services:
                if not isinstance(service, dict):
                    continue
                service_rows.append([
                    as_text(service.get("MaDV")),
                    as_text(service.get("TenDV")),
                    money(service.get("GiaGoc", 0)),
                    as_text(service.get("LoaiHoaChat", "")),
                    as_text(service.get("KhoFilm", "")),
                    as_text(service.get("TrangThai", "active")),
                ])
            write_sheet(
                workbook.create_sheet("DichVu"),
                ["Mã dịch vụ", "Tên dịch vụ", "Giá", "Loại hóa chất", "Khổ film", "Trạng thái"],
                service_rows
            )

            extra_rows = []
            for service in self.sub_services:
                if not isinstance(service, dict):
                    continue
                extra_rows.append([
                    as_text(service.get("MaDVCT")),
                    as_text(service.get("TenDVCT")),
                    money(service.get("GiaCongThem", 0)),
                ])
            write_sheet(
                workbook.create_sheet("DichVuCongThem"),
                ["Mã", "Tên", "Giá"],
                extra_rows
            )

            voucher_rows = []
            for voucher in self.vouchers:
                if not isinstance(voucher, dict):
                    continue
                voucher_rows.append([
                    as_text(voucher.get("MaVoucher")),
                    as_text(voucher.get("TenVoucher")),
                    as_text(voucher.get("LoaiGiamGia")),
                    as_text(voucher.get("GiaTriGiam")),
                    as_text(voucher.get("NgayBatDau")),
                    as_text(voucher.get("NgayKetThuc")),
                    as_text(voucher.get("SoLuongDaSuDung")),
                    as_text(voucher.get("SoLuongSuDungToiDa")),
                ])
            write_sheet(
                workbook.create_sheet("Voucher"),
                ["Mã", "Tên", "Loại", "Giá trị", "Bắt đầu", "Kết thúc", "Đã dùng", "Giới hạn"],
                voucher_rows
            )

            workbook.save(path)
            QMessageBox.information(self, "Xuất báo cáo", "Đã xuất báo cáo Excel thành công.")

        except Exception as error:
            QMessageBox.critical(self, "Lỗi xuất Excel", str(error))

    def fill_table(self, table_name, headers, rows):
        table = getattr(self, table_name, None)
        if table is None:
            return

        table.setRowCount(0)
        table.clearContents()

        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(True)

        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)

        for row_index, row_data in enumerate(rows):
            table.insertRow(row_index)
            for column_index, value in enumerate(row_data):
                item = QTableWidgetItem(as_text(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if table_name == "customer_table" and isinstance(row_data, dict):
                    item.setData(Qt.ItemDataRole.UserRole, row_data)
                table.setItem(row_index, column_index, item)

        table.viewport().update()

    def force_refresh_hr(self):
        employees = data_store.load_staffs()
        self.accounts_data["employees"] = employees
        self.refresh_hr()

    def current_row(self, table_name):
        table = getattr(self, table_name, None)
        return table.currentRow() if table is not None else -1

    def line_text(self, field_name):
        field = getattr(self, field_name, None)
        return field.text().strip() if field is not None else ""

    def combo_text(self, combo_name):
        combo = getattr(self, combo_name, None)
        return combo.currentText().strip() if combo is not None else ""

    def set_line_text(self, field_name, text):
        field = getattr(self, field_name, None)
        if field is not None:
            field.setText(as_text(text))

    def set_label_text(self, label_name, text):
        label = getattr(self, label_name, None)
        if label is not None:
            label.setText(as_text(text))

    def set_text_edit(self, text_edit_name, text):
        text_edit = getattr(self, text_edit_name, None)
        if text_edit is not None:
            text_edit.setPlainText(as_text(text))

    def set_date_edit(self, date_edit_name, value):
        date_edit = getattr(self, date_edit_name, None)
        if date_edit is None:
            return
        date = QDate.fromString(value, "yyyy-MM-dd")
        if date.isValid():
            date_edit.setDate(date)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fix_sidebar_geometry()

    def logout(self):
        from login_window import LoginWindow

        self.login_window = LoginWindow()
        open_window_with_geometry(self, self.login_window, mode="auth", transfer=False)
        self.close()

    def force_refresh_all(self):
        """Force refresh tất cả các bảng"""
        self.refresh_hr()
        self.refresh_services()
        self.refresh_sub_services()
        self.refresh_vouchers()
        self.refresh_customers()
        self.refresh_customers()
        self.refresh_dashboard()

    def delete_order_with_all_related(self, order_id):
        """Xóa đơn hàng và tất cả dữ liệu liên quan"""

        # 1. LẤY DANH SÁCH FILM CỦA ĐƠN HÀNG
        all_films = data_store.load_films()
        film_ids = []
        for film in all_films:
            if isinstance(film, dict) and film.get("MaDH") == order_id:
                film_ids.append(film.get("MaChiTietFilm"))

        # 2. XÓA CHI_TIET_DV_CONG_THEM
        if film_ids:
            for film_id in film_ids:
                query = "DELETE FROM CHI_TIET_DV_CONG_THEM WHERE MaChiTietFilm = ?"
                data_store.execute_query(query, (film_id,))

        # 3. XÓA CHI_TIET_FILM
        all_films = [f for f in all_films if f.get("MaDH") != order_id]
        data_store.save_films(all_films)

        # 4. XÓA DON_HANG
        orders_data = data_store.load_orders()
        orders = orders_data.get("orders", [])
        orders = [o for o in orders if o.get("MaDH") != order_id]
        orders_data["orders"] = orders
        data_store.save_orders(orders_data)

    def check_customer_data(self, customer_id):
        """Kiểm tra dữ liệu của khách hàng trước khi xóa"""

        orders_data = data_store.load_orders()
        orders = orders_data.get("orders", [])
        order_ids = [o.get("MaDH") for o in orders if o.get("MaKH") == customer_id]

        all_films = data_store.load_films()
        films = [f for f in all_films if f.get("MaDH") in order_ids]

        dvct = data_store.load_chi_tiet_dvct()
        film_ids = [f.get("MaChiTietFilm") for f in films]
        dvcts = [d for d in dvct if d.get("MaChiTietFilm") in film_ids]

        print(f"Khách hàng {customer_id}:")
        print(f"  - {len(order_ids)} đơn hàng")
        print(f"  - {len(films)} film")
        print(f"  - {len(dvcts)} DVCT")

        return {
            "orders": len(order_ids),
            "films": len(films),
            "dvcts": len(dvcts)
        }


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AdminWindow()
    window.show()
    sys.exit(app.exec())