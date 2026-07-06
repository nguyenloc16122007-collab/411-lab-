import sys
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QEvent, QTimer, Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QApplication, QLabel, QListWidgetItem, QMainWindow, QMessageBox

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


def sanitize_links(text):
    links = []
    seen = set()
    for line in as_text(text).splitlines():
        link = line.strip()
        if not link or link in seen:
            continue
        seen.add(link)
        links.append(link)
    return "\n".join(links)


def first_present_text(data, keys):
    for key in keys:
        value = as_text(data.get(key)).strip()
        if value:
            return value
    return ""


def is_web_url(value):
    text = as_text(value).strip().lower()
    return text.startswith("http://") or text.startswith("https://")


class DonGuiFilmWindow(QMainWindow):
    def __init__(self, current_user: dict | None = None):
        super().__init__()

        self.current_user = current_user or {}
        self.customer_id = as_text(self.current_user.get("id"))
        self.customer_phone = as_text(self.current_user.get("phone"))
        self.customer_email = as_text(self.current_user.get("email")).lower()
        self.customer_orders = []
        self.selected_order = None
        self.extra_service_name_map = {}
        self.login_window = None
        self.customer_window = None

        ui_path = UI_DIR / "DonGuiFilm.ui"
        uic.loadUi(str(ui_path), self)

        self.setup_window()
        self.setup_scroll_area()
        self.setup_auth_header()
        self.polish_ui()
        self.load_extra_service_name_map()
        self.connect_signals()
        self.load_customer_orders()
        self.apply_responsive_layout()
        QTimer.singleShot(0, self.apply_responsive_layout)

    def setup_window(self):
        self.setWindowTitle("411+ Lab - Đơn gửi film của tôi")
        apply_main_window_size(self)

    def setup_scroll_area(self):
        if not hasattr(self, "scrollArea"):
            return

        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def setup_auth_header(self):
        self.ensure_customer_name_label()
        self.position_header_actions()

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
            self.lblCustomerHeaderName.setText(f"Xin chào, {display_name}" if is_logged_in else "")

    def ensure_customer_name_label(self):
        if hasattr(self, "lblCustomerHeaderName"):
            return

        parent = self.pushButtonDangNhap.parent() if hasattr(self, "pushButtonDangNhap") else self
        self.lblCustomerHeaderName = QLabel(parent)
        self.lblCustomerHeaderName.setObjectName("lblCustomerHeaderName")
        self.lblCustomerHeaderName.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.lblCustomerHeaderName.setStyleSheet("""
            QLabel {
                color: #FFF7EF;
                background: transparent;
                border: none;
                font-family: "Segoe UI";
                font-size: 10pt;
                font-weight: 600;
            }
        """)

    def position_header_actions(self):
        header_height = 74
        btn_w = 120
        order_btn_w = 140
        name_w = 260 if hasattr(self, "lblCustomerHeaderName") and self.lblCustomerHeaderName.isVisible() else 0
        auth_w = 120
        gap = 24
        total_w = btn_w + order_btn_w + auth_w + gap * 2
        if name_w:
            total_w += name_w + gap
        viewport_width = self.scrollArea.viewport().width() if hasattr(self, "scrollArea") else self.width()
        start_x = max(20, (max(980, viewport_width) - total_w) // 2)
        y = (header_height - 41) // 2

        if hasattr(self, "toolButtonGuiFilm"):
            self.toolButtonGuiFilm.setGeometry(start_x, y, btn_w, 41)
        x = start_x + btn_w + gap
        if hasattr(self, "toolButtonDonGuiFilm"):
            self.toolButtonDonGuiFilm.setGeometry(x, y, order_btn_w, 41)
        x += order_btn_w + gap
        if name_w and hasattr(self, "lblCustomerHeaderName"):
            self.lblCustomerHeaderName.setMinimumWidth(name_w)
            self.lblCustomerHeaderName.setGeometry(x, y, name_w, 41)
            x += name_w + gap
        if hasattr(self, "pushButtonDangNhap"):
            self.pushButtonDangNhap.setGeometry(x, y, auth_w, 41)
        if hasattr(self, "pushButtonDangXuat"):
            self.pushButtonDangXuat.setGeometry(x, y, auth_w, 41)

    def polish_ui(self):
        if hasattr(self, "widget"):
            self.widget.setStyleSheet("background-color: #F7F3EC;")
        if hasattr(self, "widget_2"):
            self.widget_2.setStyleSheet("background:#4A3329;")

        header_button_style = """
            QToolButton {
                background: transparent;
                color: #FFF7EF;
                border: none;
                font-family: "Segoe UI";
                font-size: 10.5pt;
                font-weight: 600;
                padding: 8px 14px;
            }
            QToolButton:hover { color: #FFD9A6; }
        """
        for name in ("toolButtonGuiFilm", "toolButtonDonGuiFilm"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setStyleSheet(header_button_style)

        auth_button_style = """
            QPushButton {
                background: transparent;
                color: #FFF7EF;
                border: 1px solid #CDB8A5;
                border-radius: 8px;
                padding: 8px 18px;
                font-family: "Segoe UI";
                font-size: 10pt;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: rgba(255,255,255,0.08);
                color:#FFD9A6;
            }
        """
        for name in ("pushButtonDangNhap", "pushButtonDangXuat"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setStyleSheet(auth_button_style)

        if hasattr(self, "widgetDanhSachDon"):
            self.widgetDanhSachDon.setStyleSheet("""
                QWidget#widgetDanhSachDon {
                    background-color: #FFFDF8;
                    border: 1px solid #D9C9B7;
                    border-radius: 12px;
                }
                QLabel {
                    color: #1F1A17;
                    font-family: "Segoe UI";
                    font-weight: 700;
                }
                QLineEdit {
                    background: #FFFDF8;
                    border: 1px solid #CFC6BC;
                    border-radius: 8px;
                    padding: 6px 10px;
                    color: #1F1A17;
                    font-family: "Segoe UI";
                }
                QListWidget {
                    background: #FBF6EF;
                    border: 1px solid #D9C9B7;
                    border-radius: 8px;
                    color: #1F1A17;
                    font-family: "Segoe UI";
                }
                QListWidget::item {
                    padding: 8px;
                    min-height: 34px;
                }
                QListWidget::item:selected {
                    background: #6B4F3F;
                    color: white;
                }
                QScrollBar:vertical {
                    background: #F1E8DE;
                    width: 10px;
                    margin: 2px;
                    border-radius: 5px;
                }
                QScrollBar::handle:vertical {
                    background: #BFA995;
                    min-height: 32px;
                    border-radius: 5px;
                }
                QScrollBar::handle:vertical:hover {
                    background: #9C806B;
                }
                QScrollBar::add-line:vertical,
                QScrollBar::sub-line:vertical {
                    height: 0px;
                }
                QScrollBar:horizontal {
                    height: 0px;
                }
            """)

        if hasattr(self, "widgetChiTietDonHang"):
            self.widgetChiTietDonHang.setStyleSheet("""
                QWidget#widgetChiTietDonHang {
                    background-color: #FFFDF8;
                    border: 1px solid #D9C9B7;
                    border-radius: 12px;
                }
                QLabel {
                    color: #1F1A17;
                    font-family: "Segoe UI";
                }
                QLineEdit, QTextEdit {
                    background: #FFFDF8;
                    color: #1F1A17;
                    border: 1px solid #CFC6BC;
                    border-radius: 8px;
                    padding: 7px 10px;
                    font-family: "Segoe UI";
                    font-size: 10pt;
                }
                QScrollBar:vertical {
                    background: #F1E8DE;
                    width: 10px;
                    margin: 2px;
                    border-radius: 5px;
                }
                QScrollBar::handle:vertical {
                    background: #BFA995;
                    min-height: 32px;
                    border-radius: 5px;
                }
                QScrollBar::handle:vertical:hover {
                    background: #9C806B;
                }
                QScrollBar::add-line:vertical,
                QScrollBar::sub-line:vertical {
                    height: 0px;
                }
            """)

        if hasattr(self, "listWidgetDanhSachDon"):
            self.listWidgetDanhSachDon.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.listWidgetDanhSachDon.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.listWidgetDanhSachDon.setWordWrap(True)

        if hasattr(self, "textEditGhiChu"):
            self.textEditGhiChu.setMinimumHeight(96)

    def apply_responsive_layout(self):
        viewport_w = self.scrollArea.viewport().width() if hasattr(self, "scrollArea") else self.width()
        window_w = max(980, viewport_w)
        window_h = max(760, self.height())
        header_h = 74
        content_w = min(1180, max(980, window_w - 120))
        left = max(40, (window_w - content_w) // 2)

        if hasattr(self, "scrollArea"):
            self.scrollArea.setGeometry(self.centralwidget.rect())
            self.scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.scrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        content_height = max(1180, window_h)
        if hasattr(self, "scrollAreaWidgetContents"):
            self.scrollAreaWidgetContents.resize(window_w, content_height)
            self.scrollAreaWidgetContents.setMinimumWidth(window_w)

        if hasattr(self, "widget"):
            self.widget.setGeometry(0, 0, window_w, content_height)
            self.widget.setMinimumWidth(window_w)

        if hasattr(self, "widget_2"):
            self.widget_2.setGeometry(0, 0, window_w, header_h)

        self.position_header_actions()

        if hasattr(self, "label"):
            self.label.setGeometry(left + (content_w - 470) // 2, 96, 470, 60)
        if hasattr(self, "label_2"):
            self.label_2.setGeometry(left + (content_w - 420) // 2, 145, 420, 36)
        if hasattr(self, "groupBox"):
            self.groupBox.setGeometry(left + 150, 190, content_w - 300, 151)

        list_w = 330
        gap = 30
        detail_w = content_w - list_w - gap
        body_h = max(700, min(820, window_h - 410))
        if hasattr(self, "widgetDanhSachDon"):
            self.widgetDanhSachDon.setGeometry(left, 360, list_w, body_h)
        if hasattr(self, "listWidgetDanhSachDon"):
            self.listWidgetDanhSachDon.setGeometry(10, 100, list_w - 20, max(420, body_h - 120))
        if hasattr(self, "widgetChiTietDonHang"):
            self.widgetChiTietDonHang.setGeometry(left + list_w + gap, 360, detail_w, body_h)
        self.position_order_link_controls()

    def position_order_link_controls(self):
        if not hasattr(self, "widgetChiTietDonHang"):
            return

        detail_width = max(520, self.widgetChiTietDonHang.width())
        detail_height = max(700, self.widgetChiTietDonHang.height())
        content_w = max(480, detail_width - 40)

        if hasattr(self, "label_18"):
            self.label_18.setGeometry(20, 58, 64, 34)
            self.label_18.raise_()
        if hasattr(self, "lineEditMaDon"):
            self.lineEditMaDon.setGeometry(90, 58, 200, 41)
            self.lineEditMaDon.raise_()
        if hasattr(self, "label_17"):
            self.label_17.setGeometry(310, 58, 74, 34)
            self.label_17.raise_()
        if hasattr(self, "lineEditNgayGui"):
            self.lineEditNgayGui.setGeometry(390, 58, max(180, detail_width - 410), 41)
            self.lineEditNgayGui.raise_()
        top_row_bottom = 58 + 41
        label_w = 140
        circle_d = 34
        margin = 20
        caption_y = top_row_bottom + 16
        caption_h = 22
        if hasattr(self, "label_6"):
            self.label_6.setGeometry(margin, caption_y, content_w, caption_h)
            self.label_6.raise_()

        circles_y = caption_y + caption_h + 8
        x0 = margin
        x2 = content_w - margin - circle_d
        x1 = (x0 + x2) // 2

        if hasattr(self, "labelDaTaoDon"):
            self.labelDaTaoDon.setGeometry(x0, circles_y, circle_d, circle_d)
            self.labelDaTaoDon.raise_()
        if hasattr(self, "labelDaNhan"):
            self.labelDaNhan.setGeometry(x1, circles_y, circle_d, circle_d)
            self.labelDaNhan.raise_()
        if hasattr(self, "labelDaHoanThanh"):
            self.labelDaHoanThanh.setGeometry(x2, circles_y, circle_d, circle_d)
            self.labelDaHoanThanh.raise_()

        line_y = circles_y + circle_d // 2 - 1
        if hasattr(self, "line_2"):
            self.line_2.setGeometry(x0 + circle_d + 6, line_y, max(10, x1 - (x0 + circle_d) - 12), 3)
            self.line_2.raise_()
        if hasattr(self, "line_3"):
            self.line_3.setGeometry(x1 + circle_d + 6, line_y, max(10, x2 - (x1 + circle_d) - 12), 3)
            self.line_3.raise_()

        stage_label_y = circles_y + circle_d + 6
        stage_label_h = 24
        stage_label_w = 110
        if hasattr(self, "label_20"):
            self.label_20.setGeometry(x0 + circle_d // 2 - stage_label_w // 2, stage_label_y, stage_label_w,
                                      stage_label_h)
            self.label_20.raise_()
        if hasattr(self, "label_23"):
            self.label_23.setGeometry(x1 + circle_d // 2 - stage_label_w // 2, stage_label_y, stage_label_w,
                                      stage_label_h)
            self.label_23.raise_()
        if hasattr(self, "label_24"):
            self.label_24.setGeometry(x2 + circle_d // 2 - stage_label_w // 2, stage_label_y, stage_label_w,
                                      stage_label_h)
            self.label_24.raise_()

        row_h = 41
        row_gap = 12
        label_w = 140
        field_x = 20 + label_w + 10
        field_w = content_w - label_w - 10
        detail_rows = [
            ("label_30", "lineEditDichVu"),
            ("label_15", "lineEditLoaiFilm"),
            ("label_16", "lineEditSoLuong"),
            ("label_9", "lineEditThanhTien"),
            ("label_21", "lineEditDichVuCongThem"),
        ]
        row_y=stage_label_y+stage_label_h+20
        for label_name, field_name in detail_rows:
            label = getattr(self, label_name, None)
            if label is not None:
                label.setGeometry(20, row_y, label_w, row_h)
                label.raise_()
            field = getattr(self, field_name, None)
            if field is not None:
                field.setGeometry(field_x, row_y, field_w, row_h)
                field.raise_()
            row_y += row_h + row_gap
        note_y = max(500, row_y + 16)
        link_y = detail_height - 61
        link_label_y = link_y - 28
        note_h = max(90, min(120, link_label_y - note_y - 16))

        if hasattr(self, "label_10"):
            self.label_10.setGeometry(20, note_y - 28, 180, 22)
            self.label_10.raise_()
        if hasattr(self, "textEditGhiChu"):
            self.textEditGhiChu.setGeometry(20, note_y, content_w, note_h)
            self.textEditGhiChu.raise_()
        if hasattr(self, "line_4"):
            self.line_4.setGeometry(20, note_y + note_h + 8, content_w, 3)
            self.line_4.raise_()
        if hasattr(self, "label_22"):
            self.label_22.setGeometry(20, link_label_y, 180, 22)
            self.label_22.raise_()

        button_w = 132
        gap = 12
        link_w = max(260, content_w - button_w - gap)

        if hasattr(self, "lineEditLinkAnh"):
            self.lineEditLinkAnh.setGeometry(20, link_y, link_w, 41)
            self.lineEditLinkAnh.setVisible(True)
            self.lineEditLinkAnh.raise_()
        if hasattr(self, "pushButtonTaiAnhXuong"):
            self.pushButtonTaiAnhXuong.setGeometry(20 + link_w + gap, link_y, button_w, 41)
            self.pushButtonTaiAnhXuong.setVisible(True)
            self.pushButtonTaiAnhXuong.raise_()

    def connect_signals(self):
        signal_map = {
            "pushButtonDangNhap": self.open_login,
            "pushButtonDangXuat": self.logout,
            "toolButtonGuiFilm": self.open_customer_home,
            "toolButtonDonGuiFilm": self.load_customer_orders,
            "pushButtonTaiAnhXuong": self.open_selected_order_link,
        }

        for widget_name, handler in signal_map.items():
            widget = getattr(self, widget_name, None)
            if widget is not None:
                widget.clicked.connect(handler)

        if hasattr(self, "lineEditTimMaDon"):
            self.lineEditTimMaDon.textChanged.connect(self.render_order_list)
        if hasattr(self, "listWidgetDanhSachDon"):
            self.listWidgetDanhSachDon.currentRowChanged.connect(self.show_order_by_row)
            self.listWidgetDanhSachDon.itemDoubleClicked.connect(lambda item: self.show_order_by_row(self.listWidgetDanhSachDon.row(item)))

    def load_extra_service_name_map(self):
        try:
            extra_services = data_store.load_extra_services().get("extra_services", [])
        except Exception:
            extra_services = []
        self.extra_service_name_map = {
            as_text(service.get("id")): as_text(service.get("name"))
            for service in extra_services
            if as_text(service.get("id")) and as_text(service.get("name"))
        }

    def film_extra_service_names(self, film):
        names = []
        for name in as_list(film.get("TenDVCTs")):
            text = as_text(name).strip()
            if text and text not in names:
                names.append(text)

        if names:
            return names

        extra_ids = as_list(film.get("MaDVCTs"))
        for extra_id in extra_ids:
            name = self.extra_service_name_map.get(as_text(extra_id))
            if name and name not in names:
                names.append(name)
        return names

    def load_customer_lookup(self):
        customers = data_store.load_customers()
        return {as_text(c.get("MaKH")): c for c in customers}

    def load_service_lookup(self):
        services = data_store.read_json(data_store.SERVICES_PATH, [])
        return {as_text(s.get("MaDV")): as_text(s.get("TenDV")) for s in services}

    def load_customer_orders(self):
        self.customer_lookup = self.load_customer_lookup()
        self.service_lookup = self.load_service_lookup()
        orders = data_store.load_orders().get("orders", [])
        self.customer_orders = [order for order in orders if self.is_order_of_current_customer(order)]
        self.customer_orders.sort(key=lambda order: as_text(order.get("NgayNhan")), reverse=True)
        self.update_summary_cards()
        self.render_order_list()

    def is_order_of_current_customer(self, order):
        if not self.current_user:
            return False

        order_customer_id = as_text(order.get("MaKH"))
        customer = self.customer_lookup.get(order_customer_id, {})
        order_phone = as_text(customer.get("SoDienThoai"))
        order_email = as_text(customer.get("Email")).lower()

        return (
            bool(self.customer_id and order_customer_id == self.customer_id)
            or bool(self.customer_phone and order_phone == self.customer_phone)
            or bool(self.customer_email and order_email == self.customer_email)
        )

    def update_summary_cards(self):
        total = len(self.customer_orders)
        waiting = sum(1 for order in self.customer_orders if order.get("TrangThaiDH") == "Chờ tiếp nhận")
        processing = sum(1 for order in self.customer_orders if order.get("TrangThaiDH") == "Đang xử lý")
        completed = sum(1 for order in self.customer_orders if order.get("TrangThaiDH") in ("Đã hoàn thành", "Đã lưu kho"))

        for name, value in {
            "labelTongCuon": total,
            "labelChoGui": waiting,
            "labelDangXuLy": processing,
            "labelHoanThanh": completed,
        }.items():
            label = getattr(self, name, None)
            if label is not None:
                label.setText(str(value))

    def render_order_list(self):
        if not hasattr(self, "listWidgetDanhSachDon"):
            return

        keyword = as_text(self.lineEditTimMaDon.text()).strip().lower() if hasattr(self, "lineEditTimMaDon") else ""
        self.listWidgetDanhSachDon.clear()

        for order in self.customer_orders:
            searchable = " ".join([
                as_text(order.get("MaDH")),
                as_text(order.get("TrangThaiDH")),
                as_text(order.get("TrangThaiThanhToan")),
            ]).lower()
            if keyword and keyword not in searchable:
                continue

            full_text = f"{as_text(order.get('MaDH'))} | {as_text(order.get('TrangThaiDH'))} | {money(order.get('TongTien'))}"
            item_text = f"{as_text(order.get('MaDH'))}\n{as_text(order.get('TrangThaiDH'))} • {money(order.get('TongTien'))}"
            item = QListWidgetItem(item_text)
            item.setToolTip(full_text)
            item.setData(Qt.ItemDataRole.UserRole, order)
            self.listWidgetDanhSachDon.addItem(item)

        if self.listWidgetDanhSachDon.count() > 0:
            self.listWidgetDanhSachDon.setCurrentRow(0)
        else:
            self.clear_order_detail()

    def show_order_by_row(self, row):
        if not hasattr(self, "listWidgetDanhSachDon") or row < 0:
            return

        item = self.listWidgetDanhSachDon.item(row)
        if item is None:
            return

        order = item.data(Qt.ItemDataRole.UserRole)
        if order:
            self.render_order_detail(order)

    def render_order_detail(self, order):
        self.selected_order = order
        films = order.get("films", [])
        services = sorted({
            self.service_lookup.get(as_text(film.get("MaDV")), as_text(film.get("MaDV")))
            for film in films if as_text(film.get("MaDV"))
        })
        film_types = sorted({as_text(film.get("KieuFilm")) for film in films if as_text(film.get("KieuFilm"))})
        extra_names = []
        for film in films:
            for name in self.film_extra_service_names(film):
                if name and name not in extra_names:
                    extra_names.append(name)

        status = as_text(order.get("TrangThaiDH"))
        self.set_text("lineEditDichVu", ", ".join(services) or "Không có")
        self.set_text("lineEditLoaiFilm", ", ".join(film_types) or "Không có")
        self.set_text("lineEditSoLuong", str(len(films)))
        self.set_text("lineEditThanhTien", money(order.get("TongTien")))
        self.set_text("lineEditDichVuCongThem", ", ".join(extra_names) or "Không có")
        self.set_text("textEditGhiChu", self.build_order_note(order, films))
        self.set_text("lineEditMaDon", as_text(order.get("MaDH")))
        self.set_text("lineEditNgayGui", as_text(order.get("NgayNhan")))
        self.set_text("lineEditLinkAnh", self.customer_visible_image_link_text(order))
        if hasattr(self, "lineEditLinkAnh"):
            self.lineEditLinkAnh.setToolTip(self.customer_visible_image_link_text(order))
        if hasattr(self, "pushButtonTaiAnhXuong"):
            self.pushButtonTaiAnhXuong.setEnabled(bool(self.customer_openable_image_link(order)))
        self.update_progress_labels(status)
        self.set_detail_editable(order)
        self.position_order_link_controls()

    def order_image_references(self, order):
        folder_link = sanitize_links(as_text(order.get("LinkThuMucHinhAnh")))
        if folder_link:
            return folder_link

        links = []
        seen = set()
        films = order.get("films", []) if isinstance(order.get("films"), list) else []
        for film in films:
            film_link = as_text(film.get("LinkAnhChiTiet"))
            for line in sanitize_links(film_link).splitlines():
                if line and line not in seen:
                    seen.add(line)
                    links.append(line)
        return "\n".join(links)

    def order_image_links(self, order):
        return "\n".join(
            line
            for line in self.order_image_references(order).splitlines()
            if is_web_url(line)
        )

    def primary_order_image_link(self, order):
        links = self.order_image_links(order)
        return links.splitlines()[0].strip() if links else ""

    def is_order_paid(self, order):
        payment_status = as_text(order.get("TrangThaiThanhToan"))
        return payment_status == "Đã thanh toán"

    def customer_openable_image_link(self, order):
        if not self.is_order_paid(order):
            return ""
        return self.primary_order_image_link(order)

    def customer_visible_image_link_text(self, order):
        if not self.is_order_paid(order):
            return "Vui lòng thanh toán để nhận link ảnh."

        references = self.order_image_references(order)
        if not references:
            return "Đơn đã thanh toán, đang chờ cập nhật link ảnh."

        link = self.primary_order_image_link(order)
        if not link:
            return "Ảnh đã được lab chuẩn bị. Nhân viên sẽ gửi file/thư mục ảnh cho bạn."
        return link

    def build_order_note(self, order, films):
        image_links = self.order_image_links(order)
        lines = [
            f"Trạng thái đơn: {as_text(order.get('TrangThaiDH'))}",
            f"Thanh toán: {as_text(order.get('TrangThaiThanhToan'))}",
            f"Hình thức gửi: {as_text(order.get('HinhThucGuiFilm'))}",
            f"Tạm tính: {money(order.get('TamTinh'))}",
            f"Giảm giá: {money(order.get('GiamGia'))}",
            f"Tổng thanh toán: {money(order.get('TongTien'))}",
        ]
        if image_links:
            lines.append("Link ảnh:")
            lines.extend(f"- {line}" for line in image_links.splitlines())

        for film in films:
            extra_text = ", ".join(self.film_extra_service_names(film)) or "Không"
            film_links = sanitize_links(as_text(film.get("LinkAnhChiTiet")))
            lines.append(
                f"{as_text(film.get('MaChiTietFilm'))} - {as_text(film.get('TenFilm'))} - "
                f"{as_text(film.get('TrangThaiXuLy'))} - DV thêm: {extra_text}"
            )
            if film_links:
                lines.extend(f"  Link cuộn: {line}" for line in film_links.splitlines())

        return "\n".join(lines)

    def is_waiting_order(self, order):
        return as_text(order.get("TrangThaiDH")).strip() == "Chờ tiếp nhận"

    def set_detail_editable(self, order):
        editable = self.is_waiting_order(order)
        for name in (
            "lineEditDichVu",
            "lineEditLoaiFilm",
            "lineEditSoLuong",
            "lineEditThanhTien",
            "lineEditDichVuCongThem",
            "lineEditMaDon",
            "lineEditNgayGui",
            "lineEditLinkAnh",
        ):
            widget = getattr(self, name, None)
            if widget is not None and hasattr(widget, "setReadOnly"):
                widget.setReadOnly(not editable)
                widget.setToolTip("" if editable else "Chỉ đơn Chờ tiếp nhận mới được chỉnh sửa.")
                widget.installEventFilter(self)
        if hasattr(self, "textEditGhiChu"):
            self.textEditGhiChu.setReadOnly(not editable)
            self.textEditGhiChu.setToolTip("" if editable else "Chỉ đơn Chờ tiếp nhận mới được chỉnh sửa.")
            self.textEditGhiChu.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress and self.selected_order and not self.is_waiting_order(self.selected_order):
            detail_widgets = {
                getattr(self, name, None)
                for name in (
                    "lineEditDichVu",
                    "lineEditLoaiFilm",
                    "lineEditSoLuong",
                    "lineEditThanhTien",
                    "lineEditDichVuCongThem",
                    "lineEditMaDon",
                    "lineEditNgayGui",
                    "lineEditLinkAnh",
                    "textEditGhiChu",
                )
            }
            if obj in detail_widgets:
                QMessageBox.warning(self, "Không thể chỉnh sửa", "Chỉ đơn Chờ tiếp nhận mới được chỉnh sửa.")
                return True
        return super().eventFilter(obj, event)

    def update_progress_labels(self, status):
        active_style = "background:#6B4F3F; color:white; border-radius:17px; font-weight:700;"
        inactive_style = "background:#E6D8CA; color:#6E625B; border-radius:17px; font-weight:700;"

        stages = [
            ("labelDaTaoDon", True),
            ("labelDaNhan", status in ("Đang xử lý", "Đã hoàn thành", "Đã lưu kho")),
            ("labelDaHoanThanh", status in ("Đã hoàn thành", "Đã lưu kho")),
        ]

        for label_name, active in stages:
            label = getattr(self, label_name, None)
            if label is not None:
                label.setStyleSheet(active_style if active else inactive_style)

    def clear_order_detail(self):
        self.selected_order = None
        for name in (
            "lineEditDichVu", "lineEditLoaiFilm", "lineEditSoLuong", "lineEditThanhTien",
            "lineEditDichVuCongThem", "lineEditMaDon", "lineEditNgayGui", "lineEditLinkAnh",
        ):
            self.set_text(name, "")
        self.set_text("textEditGhiChu", "Chưa có đơn gửi film.")
        if hasattr(self, "pushButtonTaiAnhXuong"):
            self.pushButtonTaiAnhXuong.setEnabled(False)

    def set_text(self, widget_name, value):
        widget = getattr(self, widget_name, None)
        if widget is not None:
            widget.setText(as_text(value))

    def open_selected_order_link(self):
        if not self.selected_order:
            QMessageBox.information(self, "Chưa chọn đơn", "Vui lòng chọn đơn cần xem link ảnh.")
            return

        if not self.is_order_paid(self.selected_order):
            QMessageBox.warning(self, "Link ảnh", "Vui lòng thanh toán để nhận link ảnh.")
            return

        link = self.customer_openable_image_link(self.selected_order)
        if not link:
            QMessageBox.warning(self, "Link ảnh", self.customer_visible_image_link_text(self.selected_order))
            return

        QDesktopServices.openUrl(QUrl(link))

    def open_customer_home(self):
        from KhachHang_window import KhachHangWindow

        self.customer_window = KhachHangWindow(self.current_user)
        open_window_with_geometry(self, self.customer_window, mode="main", transfer=True)
        self.close()

    def open_login(self):
        from login_window import LoginWindow

        self.login_window = LoginWindow()
        open_window_with_geometry(self, self.login_window, mode="auth", transfer=False)
        self.close()

    def logout(self):
        self.open_login()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.apply_responsive_layout()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DonGuiFilmWindow()
    window.show()
    sys.exit(app.exec())
