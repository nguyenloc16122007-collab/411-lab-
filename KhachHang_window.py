import sys
import json
from pathlib import Path
from datetime import datetime, date

from PyQt6 import uic
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

import data_store
from ui_utils import apply_main_window_size, open_window_with_geometry


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
DB_DIR = BASE_DIR / "db_test"
ORDERS_PATH = data_store.ORDERS_PATH
SERVICES_PATH = data_store.SERVICES_PATH
EXTRA_SERVICES_PATH = DB_DIR / "dich_vu_cong_them.json"
VOUCHERS_PATH = DB_DIR / "voucher.json"


def read_json(path: Path, default):
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def as_text(value, default=""):
    if value is None:
        return default
    return str(value)


def money(value):
    return f"{as_int(value):,}".replace(",", ".") + " đ"


def normalize_order_status(text):
    status_map = {
        "Ä\x90Ă£ tiáº¿p nháº\xadn": "Đã tiếp nhận",
        "Chá»\x9d trĂ¡ng": "Chờ tráng",
        "ChÆ°a thanh toĂ¡n": "Chưa thanh toán",
        "Táº¡i lab": "Tại lab",
        "TrĂ¡ng scan C-41": "Tráng scan C-41",
        "TrĂ¡ng scan B&W": "Tráng scan B&W",
        "Xá»\xad lĂ½ kháº©n": "Xử lý khẩn",
    }
    return status_map.get(text, text)


def normalize_service_name(text):
    service_map = {
        "TrĂ¡ng scan C-41": "Tráng scan C-41",
        "TrĂ¡ng scan B&W": "Tráng scan B&W",
        "Xá»\xad lĂ½ kháº©n": "Xử lý khẩn",
        "Scan Ä‘á»™ phĂ¢n giáº£i cao": "Scan độ phân giải cao",
        "Xá»\xad lĂ½ kháº©n (láº¥y trong 24h)": "Xử lý khẩn (lấy trong 24h)",
        "Scan kĂ¨m viá»n film": "Scan kèm viền film",
        "Xuáº¥t file TIFF cháº¥t lÆ°á»£ng cao": "Xuất file TIFF chất lượng cao",
        "Chá»‰nh mĂ u theo yĂªu cáº§u": "Chỉnh màu theo yêu cầu",
    }
    return service_map.get(text, text)


class KhachHangWindow(QMainWindow):
    def __init__(self, current_user: dict | None = None):
        super().__init__()

        self.current_user = current_user or {}
        self.current_customer_id = self.current_user.get("id", "")
        self.current_customer_phone = self.current_user.get("phone", "")
        self.services = []
        self.extra_services = []
        self.vouchers = []
        self.selected_voucher = None
        self.current_subtotal = 0
        self.current_discount = 0
        self.current_total = 0
        self.film_rolls = []

        ui_path = UI_DIR / "KhachHang.ui"
        uic.loadUi(ui_path, self)

        self.setup_window_size()
        self.setup_scroll_area()
        self.load_reference_data()
        self.setup_customer_form()
        self.setup_radio_groups()
        self.setup_film_roll_controls()
        self.setup_form_defaults()
        self.setup_auth_header()
        self.polish_customer_ui()
        self.connect_signals()
        self.update_totals()

        QTimer.singleShot(0, self.apply_responsive_ui)

    def setup_window_size(self):
        apply_main_window_size(self)

    def setup_scroll_area(self):
        if not hasattr(self, "scrollArea"):
            return

        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def setup_auth_header(self):
        self.ensure_customer_name_label()

        display_name = (
            as_text(self.current_user.get("name")).strip()
            or as_text(self.current_user.get("email")).strip()
            or as_text(self.current_user.get("phone")).strip()
        )
        is_logged_in = bool(display_name)

        if hasattr(self, "pushButtonDangNhap"):
            self.pushButtonDangNhap.setVisible(not is_logged_in)

        if hasattr(self, "pushButtonDangXuat"):
            self.pushButtonDangXuat.setVisible(is_logged_in)

        if hasattr(self, "lblCustomerHeaderName"):
            self.lblCustomerHeaderName.setVisible(is_logged_in)
            greeting = f"Xin chào, {display_name}" if is_logged_in else ""
            self.lblCustomerHeaderName.setText(greeting)
            self.lblCustomerHeaderName.setToolTip(greeting)

        self.apply_responsive_header()

    def ensure_customer_name_label(self):
        if hasattr(self, "lblCustomerHeaderName"):
            return

        parent = getattr(self, "pushButtonDangNhap", self).parent() if hasattr(self, "pushButtonDangNhap") else self
        self.lblCustomerHeaderName = QLabel(parent)
        self.lblCustomerHeaderName.setObjectName("lblCustomerHeaderName")
        self.lblCustomerHeaderName.setMinimumWidth(260)
        self.lblCustomerHeaderName.setFixedHeight(40)
        self.lblCustomerHeaderName.setStyleSheet("""
            QLabel#lblCustomerHeaderName {
                color: #FFF7EF;
                background: transparent;
                border: none;
                font-family: "Segoe UI";
                font-size: 10pt;
                font-weight: 600;
            }
        """)
        self.lblCustomerHeaderName.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def position_header_actions(self):
        self.apply_responsive_header()

    def apply_responsive_header(self):
        available_width = max(1100, self.width())
        header_height = 76
        button_y = 17
        gap = 24 if available_width < 1180 else 32

        header = self.toolButtonGuiFilm.parent() if hasattr(self, "toolButtonGuiFilm") else getattr(self, "widget_2", None)
        if header is not None:
            header.setGeometry(0, 0, available_width, header_height)
            header.setStyleSheet("background-color: #4A3329;")

        is_logged_in = bool(getattr(self, "lblCustomerHeaderName", None) and self.lblCustomerHeaderName.isVisible())
        name_width = min(270, max(220, available_width // 5)) if is_logged_in else 0
        auth_width = 118
        group_width = 122 + gap + 132 + gap + (name_width + gap if is_logged_in else 0) + auth_width
        left = max(24, (available_width - group_width) // 2)

        if hasattr(self, "toolButtonGuiFilm"):
            self.toolButtonGuiFilm.setGeometry(left, button_y, 122, 41)
        left += 122 + gap

        if hasattr(self, "toolButtonDonGuiFilm"):
            self.toolButtonDonGuiFilm.setGeometry(left, button_y, 132, 41)
        left += 132 + gap

        if is_logged_in and hasattr(self, "lblCustomerHeaderName"):
            self.lblCustomerHeaderName.setGeometry(left, button_y, name_width, 41)
            left += name_width + gap

        if is_logged_in:
            if hasattr(self, "pushButtonDangXuat"):
                self.pushButtonDangXuat.setGeometry(left, button_y, auth_width, 41)
        elif hasattr(self, "pushButtonDangNhap"):
            self.pushButtonDangNhap.setGeometry(left, button_y, auth_width, 41)

    def apply_responsive_content_layout(self):
        viewport_width = self.scrollArea.viewport().width() if hasattr(self, "scrollArea") else self.width()
        available_width = max(1000, viewport_width)
        content_width = min(1160, max(980, available_width - 80))
        content_left = max(40, (available_width - content_width) // 2)
        form_width = min(780, max(640, content_width - 350))
        gap = 30
        summary_width = min(320, content_width - form_width - gap)
        summary_left = content_left + form_width + gap
        content_height = 1800

        if hasattr(self, "scrollAreaWidgetContents"):
            self.scrollAreaWidgetContents.setMinimumWidth(0)
            self.scrollAreaWidgetContents.resize(available_width, content_height)

        if hasattr(self, "widget"):
            self.widget.setMinimumWidth(0)
            self.widget.resize(available_width, max(self.widget.height(), content_height))

        title_width = 360
        subtitle_width = 520
        if hasattr(self, "label"):
            self.label.setGeometry(content_left + (content_width - title_width) // 2, 100, title_width, 51)
        if hasattr(self, "label_2"):
            self.label_2.setGeometry(content_left + (content_width - subtitle_width) // 2, 150, subtitle_width, 31)
        if hasattr(self, "groupBoxThongtin"):
            self.groupBoxThongtin.setGeometry(content_left, 220, form_width, 1361)
        if hasattr(self, "groupBox_6"):
            self.groupBox_6.setGeometry(summary_left, 220, summary_width, 471)
        if hasattr(self, "groupBox_5"):
            self.groupBox_5.setGeometry(content_left, 1600, form_width, 111)

    def apply_responsive_ui(self):
        if hasattr(self, "scrollArea"):
            self.scrollArea.setGeometry(self.centralwidget.rect())
            self.scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.apply_responsive_header()
        self.apply_responsive_content_layout()

    def polish_customer_ui(self):
        if hasattr(self, "scrollArea"):
            self.scrollArea.setWidgetResizable(True)
            self.scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.scrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        if hasattr(self, "scrollAreaWidgetContents"):
            self.scrollAreaWidgetContents.setMinimumWidth(0)

        if hasattr(self, "widget"):
            self.widget.setMinimumWidth(0)

        if hasattr(self, "groupBoxThongtin"):
            self.groupBoxThongtin.setStyleSheet("""
                QGroupBox#groupBoxThongtin {
                    background-color: #FFFDF8;
                    border: 1px solid #D9C9B7;
                    border-radius: 12px;
                    font-family: "Segoe UI";
                    font-size: 11pt;
                }
            """)

        if hasattr(self, "groupBoxThongtinkhachhang"):
            self.groupBoxThongtinkhachhang.setStyleSheet("""
                QGroupBox#groupBoxThongtinkhachhang {
                    background-color: #F3DFCB;
                    border: none;
                    border-radius: 10px;
                    font-family: "Segoe UI";
                    font-size: 10.5pt;
                }
            """)

        if hasattr(self, "groupBox_6"):
            self.groupBox_6.setStyleSheet("""
                QGroupBox#groupBox_6 {
                    background-color: #FFF4EF;
                    border: 1px solid #D9C0B8;
                    border-radius: 12px;
                    font-family: "Segoe UI";
                    font-size: 11pt;
                }
                QLineEdit {
                    background-color: #FFFDF8;
                    color: #1F1A17;
                    border: 1px solid #CFC6BC;
                    border-radius: 8px;
                    padding: 8px 12px;
                    font-family: "Segoe UI";
                    font-size: 10.5pt;
                }
            """)

        for group_name in ("groupBoxHinhThucGuiFilm", "groupBoxNhanAmBan"):
            group = getattr(self, group_name, None)
            if group is not None:
                group.setStyleSheet("""
                    QGroupBox {
                        background-color: #F4EDE3;
                        border: none;
                        border-radius: 10px;
                        font-family: "Segoe UI";
                        font-size: 10.5pt;
                    }
                """)

        for line_edit_name in ("lineEditHoVaTen", "lineEditSoDienThoai", "lineEditEmail", "lineEditDiaChi", "lineEditMaGiamGia"):
            line_edit = getattr(self, line_edit_name, None)
            if line_edit is not None:
                line_edit.setMinimumHeight(38)
                line_edit.setStyleSheet("""
                    QLineEdit {
                        background-color: #FFFDF8;
                        color: #1F1A17;
                        border: 1px solid #CFC6BC;
                        border-radius: 8px;
                        padding: 8px 12px;
                        font-family: "Segoe UI";
                        font-size: 10.5pt;
                    }
                """)

        if hasattr(self, "pushButtonGuiFilm"):
            self.pushButtonGuiFilm.setStyleSheet("""
                QPushButton#pushButtonGuiFilm {
                    background-color: #B80024;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    min-height: 38px;
                    font-family: "Segoe UI";
                    font-weight: 700;
                }
                QPushButton#pushButtonGuiFilm:hover {
                    background-color: #9F001F;
                }
            """)

        if hasattr(self, "pushButtonHuy"):
            self.pushButtonHuy.setStyleSheet("""
                QPushButton#pushButtonHuy {
                    background-color: #F28A0A;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    min-height: 38px;
                    font-family: "Segoe UI";
                    font-weight: 700;
                }
                QPushButton#pushButtonHuy:hover {
                    background-color: #D97908;
                }
            """)

        self.apply_responsive_ui()

    def fit_scroll_area(self):
        if hasattr(self, "scrollArea"):
            self.scrollArea.setGeometry(self.centralwidget.rect())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.apply_responsive_ui()

    def load_reference_data(self):
        services_data = data_store.load_services()
        self.services = self.normalize_services(services_data)
        self.extra_services = self.normalize_extra_services(services_data)

        external_extra_services = read_json(EXTRA_SERVICES_PATH, [])
        self.extra_services.extend(self.normalize_extra_services(external_extra_services))

        seen_ids = set()
        unique_extra_services = []
        for service in self.extra_services:
            service_id = service.get("id")
            if service_id and service_id not in seen_ids:
                seen_ids.add(service_id)
                unique_extra_services.append(service)
        self.extra_services = unique_extra_services

        self.vouchers = self.normalize_vouchers(read_json(VOUCHERS_PATH, []))
        self.populate_service_combo()
        self.bind_extra_service_checkboxes()

    def normalize_services(self, data):
        raw_services = data.get("services", []) if isinstance(data, dict) else data
        services = []
        for item in raw_services if isinstance(raw_services, list) else []:
            services.append({
                "id": as_text(item.get("id") or item.get("MaDV")),
                "name": normalize_service_name(as_text(item.get("name") or item.get("TenDV"))),
                "film_type": as_text(item.get("film_type") or item.get("LoaiFilm"), "35mm"),
                "price": as_int(item.get("price") or item.get("GiaDichVu")),
            })
        return [service for service in services if service["id"] and service["name"]]

    def normalize_extra_services(self, data):
        raw_services = data.get("extra_services", []) if isinstance(data, dict) else data
        services = []
        for item in raw_services if isinstance(raw_services, list) else []:
            services.append({
                "id": as_text(item.get("id") or item.get("MaDVCT")),
                "name": normalize_service_name(as_text(item.get("name") or item.get("TenDVCT"))),
                "price": as_int(item.get("price") or item.get("GiaCongThem")),
            })
        return [service for service in services if service["id"] and service["name"]]

    def normalize_vouchers(self, data):
        raw_vouchers = data.get("vouchers", []) if isinstance(data, dict) else data
        vouchers = []
        for item in raw_vouchers if isinstance(raw_vouchers, list) else []:
            vouchers.append({
                "code": as_text(item.get("code") or item.get("MaVoucher")).strip().upper(),
                "name": as_text(item.get("name") or item.get("TenVoucher")),
                "type": normalize_service_name(as_text(item.get("type") or item.get("LoaiGiamGia"))),
                "value": as_int(item.get("value") or item.get("GiaTriGiam")),
                "start_date": as_text(item.get("start_date") or item.get("NgayBatDau")),
                "end_date": as_text(item.get("end_date") or item.get("NgayKetThuc")),
                "used": as_int(item.get("used") or item.get("SoLuongDaSuDung")),
                "limit": as_int(item.get("limit") or item.get("SoLuongSuDungToiDa")),
                "raw": item,
            })
        return [voucher for voucher in vouchers if voucher["code"]]

    def populate_service_combo(self):
        if not hasattr(self, "comboBoxDichVu"):
            return

        self.comboBoxDichVu.clear()
        for service in self.services:
            label = f"{service['name']} - {money(service['price'])}"
            self.comboBoxDichVu.addItem(label, service)

    def bind_extra_service_checkboxes(self):
        for checkbox_name in ("checkBoxPush", "checkBoxPull", "checkBoxScan", "checkBoxXuLyKhan"):
            checkbox = getattr(self, checkbox_name, None)
            if checkbox is not None:
                checkbox.hide()

    def setup_film_roll_controls(self):
        if not hasattr(self, "verticalLayout_2"):
            return

        self.film_rolls = []
        first_roll = {
            "widget": getattr(self, "widgetCuonFilm1", None),
            "title": getattr(self, "label_7", None),
            "service_combo": getattr(self, "comboBoxDichVu", None),
            "film_combo": getattr(self, "comboBoxLoaiFilm", None),
            "quantity_spin": getattr(self, "spinBoxSoluong", None),
            "total_label": getattr(self, "label_21", None),
            "extra_checkboxes": [],
            "no_extra_checkbox": getattr(self, "checkBoxKhong", None),
            "remove_button": None,
        }
        self.rebuild_extra_service_controls(first_roll)
        self.film_rolls.append(first_roll)
        self.prepare_roll_controls(first_roll, 1)

    def make_extra_service_checkbox(self, service):
        checkbox = QCheckBox(f"{service['name']} (+{money(service['price'])})")
        checkbox.setProperty("extra_service", service)
        checkbox.setStyleSheet("color:#1F1A17;background:transparent;border:none;")
        checkbox.setToolTip(f"{service['id']} - {service['name']}")
        return checkbox

    def rebuild_extra_service_controls(self, roll):
        parent = roll.get("widget")
        if parent is None:
            return

        old_container = roll.get("extra_services_container")
        if old_container is not None:
            old_container.setParent(None)
            old_container.deleteLater()

        container = QWidget(parent)
        container.setObjectName("dynamicExtraServicesContainer")
        container.setStyleSheet("background: transparent; border: none;")
        container.setGeometry(10, 180, max(620, parent.width() - 20), self.extra_services_grid_height())

        extra_layout = QGridLayout(container)
        extra_layout.setContentsMargins(0, 0, 0, 0)
        extra_layout.setHorizontalSpacing(18)
        extra_layout.setVerticalSpacing(6)

        no_extra = roll.get("no_extra_checkbox")
        if no_extra is None:
            no_extra = QCheckBox("Không")
            roll["no_extra_checkbox"] = no_extra
        else:
            no_extra.setParent(container)
            no_extra.show()
        no_extra.setText("Không")
        no_extra.setStyleSheet("color:#1F1A17;background:transparent;border:none;")
        extra_layout.addWidget(no_extra, 0, 0)

        checkboxes = []
        columns = 2
        for service_index, service in enumerate(self.extra_services, start=1):
            checkbox = self.make_extra_service_checkbox(service)
            checkboxes.append(checkbox)
            extra_layout.addWidget(checkbox, service_index // columns, service_index % columns)

        roll["extra_services_container"] = container
        roll["extra_checkboxes"] = checkboxes

        rows = max(1, (len(self.extra_services) + columns) // columns)
        if parent.minimumHeight() < 210 + rows * 30:
            parent.setMinimumHeight(210 + rows * 30)
        container.show()

    def extra_services_grid_height(self):
        columns = 2
        rows = max(1, (len(self.extra_services) + columns) // columns)
        return max(90, rows * 31)

    def prepare_roll_controls(self, roll, index):
        title = roll.get("title")
        if title is not None:
            title.setText(f"Cuộn film #{index}")
            title.setStyleSheet("color: #6B4F3F; background: transparent; border: none; font-weight: 700;")

        quantity_spin = roll.get("quantity_spin")
        if quantity_spin is not None:
            quantity_spin.setMinimum(1)
            if quantity_spin.value() < 1:
                quantity_spin.setValue(1)

        total_label = roll.get("total_label")
        if total_label is not None:
            total_label.setStyleSheet("color: #6B4F3F; background: transparent; border: none; font-weight: 700;")

        no_extra = roll.get("no_extra_checkbox")
        if no_extra is not None and not any(checkbox.isChecked() for checkbox in roll.get("extra_checkboxes", [])):
            no_extra.setChecked(True)

    def find_extra_service(self, keyword, primary_id, fallback_id):
        keyword = keyword.lower()
        for service_id in (primary_id, fallback_id):
            for service in self.extra_services:
                if service["id"] == service_id:
                    return service

        for service in self.extra_services:
            if keyword in service["name"].lower():
                return service

        return None

    def setup_customer_form(self):
        field_map = {
            "lineEditHoVaTen": self.current_user.get("name", ""),
            "lineEditSoDienThoai": self.current_user.get("phone", ""),
            "lineEditEmail": self.current_user.get("email", ""),
            "lineEditDiaChi": self.current_user.get("address", ""),
        }

        for field_name, value in field_map.items():
            field = getattr(self, field_name, None)
            if field is not None:
                field.setText(as_text(value))

    def setup_radio_groups(self):
        self.delivery_group = QButtonGroup(self)
        for name in ("radioButtonMangDenLab", "radioButtonNoiThanh", "radioButtonTinhThanhKhac"):
            button = getattr(self, name, None)
            if button is not None:
                self.delivery_group.addButton(button)

        self.receive_negative_group = QButtonGroup(self)
        for name in ("radioButtonKhong", "radioButtonCo"):
            button = getattr(self, name, None)
            if button is not None:
                self.receive_negative_group.addButton(button)

        self.negative_delivery_group = QButtonGroup(self)
        for name in ("radioButtonNhanTructIep", "radioButtonNoiThanh_2", "radioButtonTinhThanhKhac_2"):
            button = getattr(self, name, None)
            if button is not None:
                self.negative_delivery_group.addButton(button)

    def setup_form_defaults(self):
        if hasattr(self, "radioButtonMangDenLab"):
            self.radioButtonMangDenLab.setChecked(True)
        if hasattr(self, "radioButtonKhong"):
            self.radioButtonKhong.setChecked(True)
        if hasattr(self, "radioButtonNhanTructIep"):
            self.radioButtonNhanTructIep.setChecked(True)
        if hasattr(self, "spinBoxSoluong"):
            self.spinBoxSoluong.setMinimum(1)
            if self.spinBoxSoluong.value() < 1:
                self.spinBoxSoluong.setValue(1)
        self.update_negative_delivery_options()
        self.update_film_summary_label()

        for field_name in ("lineEditSoLoaiFilm", "lineEditTongSoCuon", "lineEditTamTinh", "lineEditThanhTien"):
            field = getattr(self, field_name, None)
            if field is not None:
                field.setReadOnly(True)

    def connect_signals(self):
        signal_map = {
            "pushButtonApDung": self.apply_voucher,
            "pushButtonGuiFilm": self.create_order,
            "pushButtonHuy": self.reset_form,
            "pushButtonThemCuonFilm": self.add_film_roll,
            "pushButtonDangXuat": self.logout,
            "pushButtonDangNhap": self.open_login,
            "toolButtonGuiFilm": self.show_send_film_form,
            "toolButtonDonGuiFilm": self.show_order_history_placeholder,
        }

        for widget_name, handler in signal_map.items():
            widget = getattr(self, widget_name, None)
            if widget is not None:
                widget.clicked.connect(handler)

        for radio_name in ("radioButtonKhong", "radioButtonCo"):
            radio = getattr(self, radio_name, None)
            if radio is not None:
                radio.toggled.connect(self.update_negative_delivery_options)

        self.connect_roll_signals(self.film_rolls[0])

    def connect_roll_signals(self, roll):
        service_combo = roll.get("service_combo")
        if service_combo is not None:
            service_combo.currentIndexChanged.connect(self.on_price_input_changed)

        quantity_spin = roll.get("quantity_spin")
        if quantity_spin is not None:
            quantity_spin.valueChanged.connect(self.on_price_input_changed)

        for checkbox in roll.get("extra_checkboxes", []):
            checkbox.toggled.connect(lambda checked, current_roll=roll: self.on_extra_service_toggled(current_roll, checked))

        no_extra = roll.get("no_extra_checkbox")
        if no_extra is not None:
            no_extra.toggled.connect(lambda checked, current_roll=roll: self.on_no_extra_service_toggled(current_roll, checked))

    def show_send_film_form(self):
        self.update_totals()

    def show_order_history_placeholder(self):
        from DonGuiFilm_window import DonGuiFilmWindow

        self.order_history_window = DonGuiFilmWindow(self.current_user)
        open_window_with_geometry(self, self.order_history_window, mode="main", transfer=True)
        self.close()

    def on_price_input_changed(self):
        self.selected_voucher = None
        self.update_film_summary_label()
        self.update_totals()

    def add_film_roll(self):
        if not hasattr(self, "verticalLayout_2"):
            return

        roll = self.create_film_roll_widget(len(self.film_rolls) + 1)
        self.film_rolls.append(roll)
        self.verticalLayout_2.addWidget(roll["widget"])
        self.connect_roll_signals(roll)
        self.update_roll_titles()
        self.selected_voucher = None
        self.update_totals()

    def create_film_roll_widget(self, index):
        widget = QWidget()
        widget.setMinimumHeight(300)
        widget.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        header_layout = QHBoxLayout()
        title = QLabel(f"Cuộn film #{index}")
        title.setStyleSheet("color: #6B4F3F; background: transparent; border: none; font-weight: 700;")
        remove_button = QPushButton("Xóa")
        remove_button.setFixedWidth(72)
        remove_button.setToolTip("Xóa cuộn film này")
        remove_button.setStyleSheet(
            "QPushButton{background:#FFFDF8;color:#6B4F3F;border:1px solid #DED4C8;"
            "border-radius:6px;padding:4px 8px;} QPushButton:hover{background:#EFE6DA;}"
        )
        header_layout.addWidget(title)
        header_layout.addStretch(1)
        header_layout.addWidget(remove_button)
        layout.addLayout(header_layout)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)

        service_label = QLabel("Dịch vụ")
        film_label = QLabel("Loại film")
        quantity_label = QLabel("Số lượng")
        for label in (service_label, film_label, quantity_label):
            label.setStyleSheet("font-weight: 700; color: #1F1A17; background: transparent; border: none;")

        service_combo = QComboBox()
        self.populate_service_combo_widget(service_combo)
        film_combo = QComboBox()
        if hasattr(self, "comboBoxLoaiFilm"):
            for item_index in range(self.comboBoxLoaiFilm.count()):
                film_combo.addItem(self.comboBoxLoaiFilm.itemText(item_index))
        quantity_spin = QSpinBox()
        quantity_spin.setMinimum(1)
        quantity_spin.setValue(1)

        input_style = (
            "background-color:#FFFDF8;color:#1F1A17;border:1px solid #DED4C8;"
            "border-radius:6px;padding:6px 8px;"
        )
        for control in (service_combo, film_combo, quantity_spin):
            control.setStyleSheet(input_style)

        grid.addWidget(service_label, 0, 0)
        grid.addWidget(film_label, 0, 1)
        grid.addWidget(quantity_label, 0, 2)
        grid.addWidget(service_combo, 1, 0)
        grid.addWidget(film_combo, 1, 1)
        grid.addWidget(quantity_spin, 1, 2)
        layout.addLayout(grid)

        total_label = QLabel()
        total_label.setStyleSheet("color:#6B4F3F;background:transparent;border:none;font-weight:700;")
        layout.addWidget(total_label)

        extra_title = QLabel("Dịch vụ cộng thêm")
        extra_title.setStyleSheet("font-weight:700;color:#1F1A17;background:transparent;border:none;")
        layout.addWidget(extra_title)

        extra_layout = QGridLayout()
        extra_layout.setHorizontalSpacing(12)
        extra_layout.setVerticalSpacing(6)

        no_extra = QCheckBox("Không")
        no_extra.setChecked(True)
        no_extra.setStyleSheet("color:#1F1A17;background:transparent;border:none;")
        extra_layout.addWidget(no_extra, 0, 0)

        extra_checkboxes = []
        columns = 2
        for extra_index, service in enumerate(self.extra_services, start=1):
            checkbox = self.make_extra_service_checkbox(service)
            extra_checkboxes.append(checkbox)
            extra_layout.addWidget(checkbox, extra_index // columns, extra_index % columns)

        layout.addLayout(extra_layout)
        rows = max(1, (len(self.extra_services) + columns) // columns)
        widget.setMinimumHeight(max(300, 230 + rows * 30))

        roll = {
            "widget": widget,
            "title": title,
            "service_combo": service_combo,
            "film_combo": film_combo,
            "quantity_spin": quantity_spin,
            "total_label": total_label,
            "extra_checkboxes": extra_checkboxes,
            "no_extra_checkbox": no_extra,
            "remove_button": remove_button,
        }
        remove_button.clicked.connect(lambda: self.remove_film_roll(roll))
        self.prepare_roll_controls(roll, index)
        return roll

    def populate_service_combo_widget(self, combo):
        combo.clear()
        for service in self.services:
            combo.addItem(f"{service['name']} - {money(service['price'])}", service)

    def remove_film_roll(self, roll):
        if roll not in self.film_rolls or len(self.film_rolls) <= 1:
            return

        self.film_rolls.remove(roll)
        roll["widget"].setParent(None)
        roll["widget"].deleteLater()
        self.update_roll_titles()
        self.selected_voucher = None
        self.update_totals()

    def update_roll_titles(self):
        for index, roll in enumerate(self.film_rolls, start=1):
            title = roll.get("title")
            if title is not None:
                title.setText(f"Cuộn film #{index}")
            remove_button = roll.get("remove_button")
            if remove_button is not None:
                remove_button.setVisible(index > 1)

    def update_film_summary_label(self):
        self.update_roll_titles()

    def update_negative_delivery_options(self):
        receive_negative = hasattr(self, "radioButtonCo") and self.radioButtonCo.isChecked()
        group = getattr(self, "groupBoxHinhThucNhan", None)
        if group is not None:
            group.setEnabled(receive_negative)

        if receive_negative and hasattr(self, "radioButtonNhanTructIep"):
            if not any(
                getattr(self, name, None) is not None and getattr(self, name).isChecked()
                for name in ("radioButtonNhanTructIep", "radioButtonNoiThanh_2", "radioButtonTinhThanhKhac_2")
            ):
                self.radioButtonNhanTructIep.setChecked(True)

    def on_extra_service_toggled(self, roll, checked):
        no_extra = roll.get("no_extra_checkbox")
        if checked and no_extra is not None:
            no_extra.setChecked(False)
        self.selected_voucher = None
        self.update_totals()

    def on_no_extra_service_toggled(self, roll, checked):
        if not checked:
            self.update_totals()
            return

        for checkbox in roll.get("extra_checkboxes", []):
            checkbox.setChecked(False)
        self.selected_voucher = None
        self.update_totals()

    def roll_service(self, roll):
        combo = roll.get("service_combo")
        if combo is None:
            return None
        data = combo.currentData()
        return data if isinstance(data, dict) else None

    def roll_extra_services(self, roll):
        no_extra = roll.get("no_extra_checkbox")
        if no_extra is not None and no_extra.isChecked():
            return []

        selected = []
        for checkbox in roll.get("extra_checkboxes", []):
            if checkbox is not None and checkbox.isChecked():
                service = checkbox.property("extra_service")
                if isinstance(service, dict):
                    selected.append(service)
        return selected

    def roll_quantity(self, roll):
        spin = roll.get("quantity_spin")
        if spin is None:
            return 1
        return max(1, spin.value())

    def roll_film_name(self, roll):
        combo = roll.get("film_combo")
        return combo.currentText().strip() if combo is not None else ""

    def roll_total(self, roll):
        service = self.roll_service(roll)
        quantity = self.roll_quantity(roll)
        service_price = service["price"] if service else 0
        extra_total = sum(item["price"] for item in self.roll_extra_services(roll))
        return quantity * (service_price + extra_total)

    def selected_quantity(self):
        return sum(self.roll_quantity(roll) for roll in self.film_rolls)

    def update_totals(self):
        quantity = self.selected_quantity()
        self.current_subtotal = sum(self.roll_total(roll) for roll in self.film_rolls)

        self.current_discount = self.calculate_discount(self.selected_voucher, self.current_subtotal)
        self.current_total = max(0, self.current_subtotal - self.current_discount)

        for roll in self.film_rolls:
            total_label = roll.get("total_label")
            if total_label is not None:
                total_label.setText(f"Thành tiền cuộn: {money(self.roll_total(roll))}")

        self.set_line_text("lineEditSoLoaiFilm", str(len(self.film_rolls)))
        self.set_line_text("lineEditTongSoCuon", str(quantity))
        self.set_line_text("lineEditTamTinh", money(self.current_subtotal))
        self.set_line_text("lineEditThanhTien", money(self.current_total))

    def set_line_text(self, field_name, text):
        field = getattr(self, field_name, None)
        if field is not None:
            field.setText(text)

    def calculate_discount(self, voucher, subtotal):
        if not voucher or subtotal <= 0:
            return 0

        voucher_type = voucher["type"].lower()
        if "phần trăm" in voucher_type or "percent" in voucher_type:
            return min(subtotal, subtotal * voucher["value"] // 100)
        return min(subtotal, voucher["value"])

    def apply_voucher(self):
        code = ""
        if hasattr(self, "lineEditVoucherGiamGia"):
            code = self.lineEditVoucherGiamGia.text().strip().upper()

        if not code:
            self.selected_voucher = None
            self.update_totals()
            QMessageBox.information(self, "Voucher", "Vui lòng nhập mã voucher.")
            return

        voucher = next((item for item in self.vouchers if item["code"] == code), None)
        if voucher is None:
            self.selected_voucher = None
            self.update_totals()
            QMessageBox.warning(self, "Voucher", "Mã voucher không tồn tại.")
            return

        if not self.is_voucher_valid(voucher):
            self.selected_voucher = None
            self.update_totals()
            QMessageBox.warning(self, "Voucher", "Voucher đã hết hạn hoặc hết lượt sử dụng.")
            return

        self.selected_voucher = voucher
        self.update_totals()
        QMessageBox.information(self, "Voucher", f"Đã áp dụng {voucher['code']}: giảm {money(self.current_discount)}.")

    def is_voucher_valid(self, voucher):
        today = date.today()
        start_date = self.parse_date(voucher.get("start_date"))
        end_date = self.parse_date(voucher.get("end_date"))

        if start_date and today < start_date:
            return False
        if end_date and today > end_date:
            return False
        if voucher["limit"] > 0 and voucher["used"] >= voucher["limit"]:
            return False
        return True

    def parse_date(self, value):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            return None

    def create_order(self):
        if not self.film_rolls or any(self.roll_service(roll) is None for roll in self.film_rolls):
            QMessageBox.warning(self, "Gửi film", "Vui lòng chọn dịch vụ.")
            return

        customer_name = self.field_text("lineEditHoVaTen")
        customer_phone = self.field_text("lineEditSoDienThoai")
        if not customer_name or not customer_phone:
            QMessageBox.warning(self, "Gửi film", "Vui lòng nhập họ tên và số điện thoại.")
            return

        self.update_totals()
        orders_data = self.load_orders()
        orders = orders_data["orders"]
        order_id = self.next_order_id(orders)
        films = self.build_order_films(orders)

        order = {
            "id": order_id,
            "customer_id": self.current_customer_id,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "customer_email": self.field_text("lineEditEmail"),
            "customer_address": self.field_text("lineEditDiaChi"),
            "staff_id": "",
            "staff_name": "",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "received_at": "",
            "completed_at": "",
            "delivered_at": "",
            "source": "customer_online",
            "status": "Chờ tiếp nhận",
            "payment_status": "Chưa thanh toán",
            "payment_method": "",
            "delivery_type": self.selected_delivery_type(),
            "negative_delivery_type": self.selected_negative_delivery_type(),
            "voucher": self.selected_voucher["code"] if self.selected_voucher else "",
            "subtotal": self.current_subtotal,
            "discount": self.current_discount,
            "total": self.current_total,
            "drive_link": "",
            "note": self.note_text(),
            "films": films,
        }

        orders.append(order)
        data_store.save_orders(orders_data)
        self.increment_selected_voucher_usage()

        QMessageBox.information(
            self,
            "Gửi film",
            f"Đã gửi yêu cầu {order_id}. Lab sẽ xác nhận tiếp nhận sau khi nhận film."
        )
        self.reset_form(clear_customer=False)

    def load_orders(self):
        return data_store.load_orders()

    def field_text(self, field_name):
        field = getattr(self, field_name, None)
        return field.text().strip() if field is not None else ""

    def note_text(self):
        if hasattr(self, "textEditGhiChu"):
            return self.textEditGhiChu.toPlainText().strip()
        return ""

    def selected_delivery_type(self):
        if hasattr(self, "radioButtonMangDenLab") and self.radioButtonMangDenLab.isChecked():
            return "Tại lab"
        if hasattr(self, "radioButtonNoiThanh") and self.radioButtonNoiThanh.isChecked():
            return "Nội thành"
        if hasattr(self, "radioButtonTinhThanhKhac") and self.radioButtonTinhThanhKhac.isChecked():
            return "Tỉnh/thành khác"
        return "Tại lab"

    def selected_negative_delivery_type(self):
        if not self.receive_negative():
            return ""
        if hasattr(self, "radioButtonNhanTructIep") and self.radioButtonNhanTructIep.isChecked():
            return "Nhận trực tiếp tại lab"
        if hasattr(self, "radioButtonNoiThanh_2") and self.radioButtonNoiThanh_2.isChecked():
            return "Nội thành"
        if hasattr(self, "radioButtonTinhThanhKhac_2") and self.radioButtonTinhThanhKhac_2.isChecked():
            return "Tỉnh/thành khác"
        return "Nhận trực tiếp tại lab"

    def receive_negative(self):
        if hasattr(self, "radioButtonCo"):
            return self.radioButtonCo.isChecked()
        return False

    def build_order_films(self, orders):
        existing_films = [film for order in orders for film in order.get("films", []) if isinstance(film, dict)]
        first_film_number = self.next_number(existing_films, "id", "CTF")
        first_barcode_number = self.next_number(existing_films, "barcode", "ROLL")
        raw_films = []

        for roll in self.film_rolls:
            service = self.roll_service(roll)
            if service is None:
                continue
            extras = self.roll_extra_services(roll)
            unit_price = service["price"] + sum(item["price"] for item in extras)

            for _ in range(self.roll_quantity(roll)):
                raw_films.append({
                    "film_name": self.roll_film_name(roll),
                    "film_type": service.get("film_type", ""),
                    "service_id": service["id"],
                    "service_name": service["name"],
                    "extra_service_ids": [item["id"] for item in extras],
                    "extra_service_names": [item["name"] for item in extras],
                    "raw_price": unit_price,
                })

        prices = self.discounted_film_prices([film["raw_price"] for film in raw_films])
        films = []
        for index, raw_film in enumerate(raw_films):
            films.append({
                "id": f"CTF{first_film_number + index:03d}",
                "barcode": f"ROLL{first_barcode_number + index:03d}",
                "film_name": raw_film["film_name"],
                "film_type": raw_film["film_type"],
                "service_id": raw_film["service_id"],
                "service_name": raw_film["service_name"],
                "extra_service_ids": raw_film["extra_service_ids"],
                "extra_service_names": raw_film["extra_service_names"],
                "receive_negative": self.receive_negative(),
                "status": "Chờ tráng",
                "drive_link": "",
                "note": self.note_text(),
                "price": prices[index],
            })

        return films

    def discounted_film_prices(self, raw_prices):
        if not raw_prices:
            return []
        subtotal = sum(raw_prices)
        if subtotal <= 0 or self.current_discount <= 0:
            return raw_prices

        discounts = [(price * self.current_discount) // subtotal for price in raw_prices]
        remainder = self.current_discount - sum(discounts)
        for index in range(remainder):
            discounts[index % len(discounts)] += 1
        return [max(0, price - discounts[index]) for index, price in enumerate(raw_prices)]

    def next_order_id(self, orders):
        return f"DH{self.next_number(orders, 'id', 'DH'):03d}"

    def next_film_id(self, orders):
        films = [film for order in orders for film in order.get("films", []) if isinstance(film, dict)]
        return f"CTF{self.next_number(films, 'id', 'CTF'):03d}"

    def next_barcode(self, orders):
        films = [film for order in orders for film in order.get("films", []) if isinstance(film, dict)]
        return f"ROLL{self.next_number(films, 'barcode', 'ROLL'):03d}"

    def next_number(self, items, field_name, prefix):
        max_number = 0
        for item in items:
            value = as_text(item.get(field_name))
            if value.startswith(prefix):
                number = as_int(value.removeprefix(prefix), 0)
                max_number = max(max_number, number)
        return max_number + 1

    def increment_selected_voucher_usage(self):
        if not self.selected_voucher:
            return

        data = read_json(VOUCHERS_PATH, [])
        raw_vouchers = data.get("vouchers", []) if isinstance(data, dict) else data
        for voucher in raw_vouchers if isinstance(raw_vouchers, list) else []:
            code = as_text(voucher.get("code") or voucher.get("MaVoucher")).strip().upper()
            if code == self.selected_voucher["code"]:
                if "SoLuongDaSuDung" in voucher:
                    voucher["SoLuongDaSuDung"] = as_int(voucher.get("SoLuongDaSuDung")) + 1
                elif "used" in voucher:
                    voucher["used"] = as_int(voucher.get("used")) + 1
                break
        write_json(VOUCHERS_PATH, data)

    def reset_form(self, clear_customer=True):
        if clear_customer:
            self.setup_customer_form()

        if hasattr(self, "lineEditVoucherGiamGia"):
            self.lineEditVoucherGiamGia.clear()
        if hasattr(self, "textEditGhiChu"):
            self.textEditGhiChu.clear()
        if hasattr(self, "spinBoxSoluong"):
            self.spinBoxSoluong.setValue(1)
        if hasattr(self, "comboBoxDichVu") and self.comboBoxDichVu.count() > 0:
            self.comboBoxDichVu.setCurrentIndex(0)
        if hasattr(self, "comboBoxLoaiFilm") and self.comboBoxLoaiFilm.count() > 0:
            self.comboBoxLoaiFilm.setCurrentIndex(0)
        if hasattr(self, "checkBoxKhong"):
            self.checkBoxKhong.setChecked(True)
        if self.film_rolls:
            for checkbox in self.film_rolls[0].get("extra_checkboxes", []):
                checkbox.setChecked(False)
        if hasattr(self, "radioButtonKhong"):
            self.radioButtonKhong.setChecked(True)
        if hasattr(self, "radioButtonMangDenLab"):
            self.radioButtonMangDenLab.setChecked(True)
        if hasattr(self, "radioButtonNhanTructIep"):
            self.radioButtonNhanTructIep.setChecked(True)
        self.remove_extra_film_rolls()
        self.selected_voucher = None
        self.update_negative_delivery_options()
        self.update_film_summary_label()
        self.update_totals()

    def remove_extra_film_rolls(self):
        for roll in list(self.film_rolls[1:]):
            self.film_rolls.remove(roll)
            roll["widget"].setParent(None)
            roll["widget"].deleteLater()
        self.update_roll_titles()

    def logout(self):
        from login_window import LoginWindow

        self.login_window = LoginWindow()
        open_window_with_geometry(self, self.login_window, mode="auth", transfer=False)
        self.close()

    def open_login(self):
        from login_window import LoginWindow

        self.login_window = LoginWindow()
        open_window_with_geometry(self, self.login_window, mode="auth", transfer=False)
        self.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = KhachHangWindow()
    window.show()

    sys.exit(app.exec())
