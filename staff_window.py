from datetime import datetime
from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import Qt, QDate, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QComboBox,
    QCheckBox,
    QFileDialog,
    QPushButton,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QTableWidgetItem,
    QMenu,
    QHeaderView
)

import data_store
from ui_utils import apply_main_window_size, open_window_with_geometry


BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
DB_TEST_DIR = BASE_DIR / "db_test"


def money(value: int) -> str:
    return f"{value:,}".replace(",", ".") + " đ"


def as_text(value, default: str = "") -> str:
    if value is None:
        return default

    return str(value)


def as_int(value, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default

        return int(value)
    except (TypeError, ValueError):
        return default


def as_list(value) -> list:
    if isinstance(value, list):
        return value

    return []


def order_films(order: dict) -> list:
    films = order.get("films", [])
    if isinstance(films, list):
        return films
    return []


def film_extra_service_names(film: dict) -> list:
    ma_chi_tiet_film = film.get("MaChiTietFilm")
    if not ma_chi_tiet_film:
        return []
    extra_ids = data_store.get_chi_tiet_dvct_by_film(ma_chi_tiet_film)

    names = []
    if extra_ids:
        extra_services = data_store.load_sub_services()
        extra_by_id = {as_text(s.get("MaDVCT")): as_text(s.get("TenDVCT")) for s in extra_services}
        for extra_id in extra_ids:
            name = extra_by_id.get(as_text(extra_id))
            if name:
                names.append(name)
    return names

def load_accounts() -> dict:
    return data_store.load_accounts()

def load_services() -> dict:
    return data_store.load_services()

def load_orders() -> dict:
    """Load orders từ data_store, đảm bảo trả về dict"""
    data = data_store.load_orders()
    if not isinstance(data, dict):
        return {"orders": []}
    return data

def save_orders(data: dict):
    """Save orders, đảm bảo dữ liệu hợp lệ"""
    if not isinstance(data, dict):
        data = {"orders": []}
    data_store.save_orders(data)

def generate_next_id(prefix: str, existing_ids: list[str], width: int = 3) -> str:
    max_number = 0

    for item_id in existing_ids:
        item_id = str(item_id)

        if item_id.startswith(prefix):
            number_part = item_id.replace(prefix, "")

            if number_part.isdigit():
                max_number = max(max_number, int(number_part))

    return f"{prefix}{max_number + 1:0{width}d}"


def generate_customer_id() -> str:
    customers = data_store.load_customers()
    existing_ids = [customer.get("MaKH", "") for customer in customers]
    return generate_next_id("KH", existing_ids)


def generate_order_id() -> str:
    return data_store.generate_order_id()


def generate_film_id() -> str:
    return data_store.generate_film_id()


def generate_barcode() -> str:
    return data_store.generate_barcode()


def find_customer_by_phone(phone: str):
    customers = data_store.load_customers()
    for customer in customers:
        if str(customer.get("SoDienThoai", "")).strip() == phone.strip():
            return customer
    return None

def add_customer_to_json(customer: dict):
    data_store.add_customer(customer)

class CustomerDialog(QDialog):
    def __init__(self, phone: str, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Thêm khách hàng mới")
        self.customer_data = None

        self.txtName = QLineEdit()
        self.txtPhone = QLineEdit(phone)
        self.txtEmail = QLineEdit()
        self.txtAddress = QLineEdit()

        self.txtPhone.setReadOnly(True)

        form = QFormLayout()
        form.addRow("Họ tên:", self.txtName)
        form.addRow("SĐT:", self.txtPhone)
        form.addRow("Email:", self.txtEmail)
        form.addRow("Địa chỉ:", self.txtAddress)

        self.btnSave = QPushButton("Lưu")
        self.btnCancel = QPushButton("Hủy")

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.btnSave)
        button_layout.addWidget(self.btnCancel)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(button_layout)

        self.setLayout(layout)

        self.btnSave.clicked.connect(self.save_customer)
        self.btnCancel.clicked.connect(self.reject)

    def save_customer(self):
        name = self.txtName.text().strip()
        phone = self.txtPhone.text().strip()
        email = self.txtEmail.text().strip()
        address = self.txtAddress.text().strip()

        if not name:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập họ tên khách hàng.")
            self.txtName.setFocus()
            return

        self.customer_data = {
            "MaKH": generate_customer_id(),
            "HoTen": name,
            "SoDienThoai": phone,
            "Email": email,
            "DiaChi": address,
            "MatKhau": "",
        }

        self.accept()


class AddFilmDialog(QDialog):
    def __init__(self, parent=None, film_data: dict | None = None):
        super().__init__(parent)
        self.original_film_data = film_data or {}
        self.setWindowTitle("Sửa cuộn film" if film_data else "Thêm cuộn film")
        self.film_data = None

        services_data = data_store.load_services()
        services_list = services_data.get("services", []) if isinstance(services_data, dict) else []

        self.txtFilmName = QLineEdit()
        self.cboFilmType = QComboBox()
        self.cboService = QComboBox()
        self.chkNegative = QCheckBox("Khách nhận lại âm bản")

        self.cboFilmType.addItems(["35", "120", "110"])

        for service in services_list:
            service_text = (
                f"{service.get('TenDV')} - "
                f"{service.get('KhoFilm')} - "
                f"{money(int(service.get('GiaGoc', 0)))}"
            )
            self.cboService.addItem(service_text, service)

        form = QFormLayout()
        form.addRow("Tên film:", self.txtFilmName)
        form.addRow("Loại film:", self.cboFilmType)
        form.addRow("Dịch vụ:", self.cboService)
        form.addRow("Âm bản:", self.chkNegative)

        layout = QVBoxLayout()
        layout.addLayout(form)

        self.extra_checkboxes = []
        extra_services = data_store.load_sub_services()
        for extra in extra_services:
            checkbox = QCheckBox(
                f"{extra.get('TenDVCT')} - {money(int(extra.get('GiaCongThem', 0)))}"
            )
            checkbox.setProperty("extra_service", extra)
            self.extra_checkboxes.append(checkbox)
            layout.addWidget(checkbox)

        self.btnSave = QPushButton("Lưu cuộn")
        self.btnCancel = QPushButton("Hủy")

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.btnSave)
        button_layout.addWidget(self.btnCancel)

        layout.addLayout(button_layout)
        self.setLayout(layout)

        self.btnSave.clicked.connect(self.save_film)
        self.btnCancel.clicked.connect(self.reject)
        self.load_existing_film()

    def load_existing_film(self):
        if not self.original_film_data:
            return

        self.txtFilmName.setText(as_text(self.original_film_data.get("TenFilm")))

        film_type_index = self.cboFilmType.findText(as_text(self.original_film_data.get("KieuFilm")))
        if film_type_index >= 0:
            self.cboFilmType.setCurrentIndex(film_type_index)

        service_id = as_text(self.original_film_data.get("MaDV"))
        for index in range(self.cboService.count()):
            service = self.cboService.itemData(index)
            if service and as_text(service.get("MaDV")) == service_id:
                self.cboService.setCurrentIndex(index)
                break

        ma_chi_tiet_film = self.original_film_data.get("MaChiTietFilm")
        selected_extra_ids = []
        if ma_chi_tiet_film:
            selected_extra_ids = data_store.get_chi_tiet_dvct_by_film(ma_chi_tiet_film)

        selected_extra_ids = set(selected_extra_ids)

        for checkbox in self.extra_checkboxes:
            extra_service = checkbox.property("extra_service")
            extra_id = as_text(extra_service.get("MaDVCT")) if extra_service else ""
            checkbox.setChecked(extra_id in selected_extra_ids)

        self.chkNegative.setChecked(bool(self.original_film_data.get("NhanAmBan")))

    def save_film(self):
        film_name = self.txtFilmName.text().strip()

        if not film_name:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập tên film.")
            self.txtFilmName.setFocus()
            return

        service = self.cboService.currentData()

        if service is None:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng chọn dịch vụ.")
            return

        selected_extra_services = []

        for checkbox in self.extra_checkboxes:
            if checkbox.isChecked():
                selected_extra_services.append(checkbox.property("extra_service"))

        service_price = int(service.get("GiaGoc", 0))
        extra_total = sum(int(extra.get("GiaCongThem", 0)) for extra in selected_extra_services)
        total_price = service_price + extra_total

        ma_chi_tiet_film = as_text(self.original_film_data.get("MaChiTietFilm")) or generate_film_id()

        if self.original_film_data.get("MaChiTietFilm"):
            old_extra_ids = data_store.get_chi_tiet_dvct_by_film(ma_chi_tiet_film)
            for old_id in old_extra_ids:
                data_store.remove_chi_tiet_dvct(ma_chi_tiet_film, old_id)

        for extra in selected_extra_services:
            ma_dvct = extra.get("MaDVCT")
            if ma_dvct:
                data_store.add_chi_tiet_dvct(ma_chi_tiet_film, ma_dvct)

        self.film_data = {
            "MaChiTietFilm": ma_chi_tiet_film,
            "MaDH": as_text(self.original_film_data.get("MaDH")),
            "MaDV": service.get("MaDV"),
            "TenFilm": film_name,
            "KieuFilm": self.cboFilmType.currentText(),
            "MaVachRoll": as_text(self.original_film_data.get("MaVachRoll")) or generate_barcode(),
            "PhuThu": 0,
            "ThanhTien": total_price,
            "TrangThaiXuLy": as_text(self.original_film_data.get("TrangThaiXuLy")) or "Chờ tráng",
            "LinkAnhChiTiet": as_text(self.original_film_data.get("LinkAnhChiTiet")),
            "NhanAmBan": 1 if self.chkNegative.isChecked() else 0,
        }

        self.accept()
class OrderDetailDialog(QDialog):
    def __init__(self, parent, title: str, summary_text: str, detail_text: str):
        super().__init__(parent)

        self.setWindowTitle(title)
        self.setMinimumSize(800, 560)
        self.resize(900, 640)

        summary_label = QLabel(summary_text)
        summary_label.setWordWrap(True)
        summary_label.setStyleSheet("""
            QLabel {
                color: #1F1A17;
                font-size: 15px;
                font-weight: 700;
                padding: 4px 0;
            }
        """)

        self.detail_editor = QPlainTextEdit()
        self.detail_editor.setPlainText(detail_text)
        self.detail_editor.setReadOnly(True)
        self.detail_editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.detail_editor.setStyleSheet("""
            QPlainTextEdit {
                background: #FFFDF8;
                color: #1F1A17;
                border: 1px solid #DED4C8;
                border-radius: 8px;
                padding: 10px;
                font-family: "Consolas", "Segoe UI";
                font-size: 12px;
            }
        """)

        self.btnCopy = QPushButton("Copy chi tiết")
        self.btnClose = QPushButton("Đóng")
        self.btnClose.setDefault(True)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(self.btnCopy)
        button_layout.addWidget(self.btnClose)

        layout = QVBoxLayout(self)
        layout.addWidget(summary_label)
        layout.addWidget(self.detail_editor)
        layout.addLayout(button_layout)

        self.btnCopy.clicked.connect(self.copy_detail_text)
        self.btnClose.clicked.connect(self.accept)

    def copy_detail_text(self):
        QApplication.clipboard().setText(self.detail_editor.toPlainText())


class StaffWindow(QMainWindow):
    def __init__(self, current_user: dict):
        super().__init__()

        staff_ui_path = UI_DIR / "staff.ui"

        if not staff_ui_path.exists():
            QMessageBox.critical(
                self,
                "Lỗi giao diện",
                f"Không tìm thấy staff.ui tại:\n{staff_ui_path}"
            )
            raise FileNotFoundError(staff_ui_path)

        uic.loadUi(str(staff_ui_path), self)
        apply_main_window_size(self)

        self.current_user = current_user
        self.current_customer = None
        self.current_order = None
        self.temp_films = []
        self.processing_rows = []
        self.selected_processing_film = None
        self.receive_order_rows = []
        self.delivery_rows = []
        self.my_order_rows = []
        self.selected_delivery_order = None
        self.next_window = None
        self.current_discount = 0
        self.current_voucher_code = ""

        self.check_required_objects()
        self.setup_ui()
        self.connect_events()

        self.show_receive_page()
        self.load_receive_waiting_orders()
        self.load_my_orders()
        self.load_processing_films()
        self.load_delivery_orders()

    def check_required_objects(self):
        required_objects = [
            "lblEmployee",
            "btnReceive",
            "btnOrders",
            "btnProcess",
            "btnDelivery",
            "btnLogout",
            "stackedWidget",
            "pageReceive",
            "pageMyOrders",
            "pageProcess",
            "txtPhoneSearch",
            "btnFindCustomer",
            "lblCustomerSearchStatus",
            "lblCustomerFullName",
            "lblPhoneValue",
            "lblVoucherValue",
            "lblStatusValue",
            "lblDeliveryValue",
            "lblAddressValue",
            "tableWidget",
            "tableFilm",
            "lblSubTotalValue",
            "lblDiscountValue",
            "lblGrandTotalValue",
            "txtSearchOrder",
            "txtSearchPhone",
            "comboBox",
            "dateFrom",
            "dateTo",
            "btnSearch",
            "btnRefresh",
            "tableOrders",
            "lblOrderCount",
            "txtSearchFilm",
            "btnSearchFilm",
            "btnRefresh_2",
            "cboStatusFilter",
            "tableQueue",
            "txtOrderID",
            "txtBarcode",
            "txtCUstomer",
            "cbOrderStatus",
            "txtReceiveDate",
            "txtProcessDate",
            "txtFilm",
            "txtFilmType",
            "txtService",
            "txtSubService",
            "txtDriveLink",
            "txtTechnician",
            "txtNote",
            "cbProcessStatus",
            "btnUpdate",
            "btnFinishProcess",
            "pageDelivery",
            "txtSearchOrders",
            "btnSearchOrder",
            "btnRefreshOrder",
            "tableDeliveryOrder",
            "txtOrderIDValue",
            "txtCusNameValue",
            "txtCusPhone",
            "txtReceiveDateValue",
            "txtTotalValue",
            "txtDriveLinkValue",
            "btnUpdate_3",
            "cbPayment",
            "btnFinishDelivery",
            "btnSave",
        ]

        missing_objects = []

        for object_name in required_objects:
            if not hasattr(self, object_name):
                missing_objects.append(object_name)

        if missing_objects:
            message = "Thiếu objectName trong staff.ui:\n\n"
            message += "\n".join(missing_objects)
            QMessageBox.critical(self, "Lỗi objectName", message)
            raise AttributeError(message)

    def setup_ui(self):
        if hasattr(self, "btnFinishProcess"):
            self.btnFinishProcess.setVisible(False)
        staff_name = self.current_user.get("name", "Nhân viên")
        self.lblEmployee.setText(staff_name)

        self.dateFrom.setDate(QDate.currentDate().addMonths(-1))
        self.dateTo.setDate(QDate.currentDate())
        self.ensure_status_options()
        self.setup_order_date_filters()
        if hasattr(self, "lblReceiveDateValue"):
            self.lblReceiveDateValue.hide()
            self.lblReceiveDateValue.setVisible(False)
            self.lblReceiveDateValue.setEnabled(False)

        self.tableWidget.setSelectionBehavior(self.tableWidget.SelectionBehavior.SelectRows)
        self.tableFilm.setSelectionBehavior(self.tableFilm.SelectionBehavior.SelectRows)
        self.tableOrders.setSelectionBehavior(self.tableOrders.SelectionBehavior.SelectRows)
        self.tableQueue.setSelectionBehavior(self.tableQueue.SelectionBehavior.SelectRows)
        self.tableDeliveryOrder.setSelectionBehavior(self.tableDeliveryOrder.SelectionBehavior.SelectRows)

        self.tableWidget.setEditTriggers(self.tableWidget.EditTrigger.NoEditTriggers)
        self.tableFilm.setEditTriggers(self.tableFilm.EditTrigger.NoEditTriggers)
        self.tableOrders.setEditTriggers(self.tableOrders.EditTrigger.NoEditTriggers)
        self.tableQueue.setEditTriggers(self.tableQueue.EditTrigger.NoEditTriggers)
        self.tableDeliveryOrder.setEditTriggers(self.tableDeliveryOrder.EditTrigger.NoEditTriggers)

        for table in [self.tableWidget, self.tableFilm, self.tableOrders, self.tableQueue, self.tableDeliveryOrder]:
            header = table.horizontalHeader()
            header.setStretchLastSection(True)
            header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            table.verticalHeader().setVisible(False)

        self.tableWidget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tableWidget.customContextMenuRequested.connect(self.show_receive_order_context_menu)
        self.setup_receive_waiting_order_actions()
        self.setup_delivery_action_labels()

        self.set_readonly_fields()
        self.reset_receive_form()
        self.hide_unused_fields()
        self.setup_processing_table_header()
        if hasattr(self, "comboBox"):
            self.comboBox.setVisible(False)
            if hasattr(self, "lblStatus"):
                self.lblStatus.setVisible(False)
        if hasattr(self, "frameStatus"):
            self.frameStatus.setVisible(False)
        self.tableQueue.setStyleSheet("""
                QTableWidget {
                    gridline-color: #DED4C8;
                    font-family: "Segoe UI";
                    font-size: 10pt;
                }
                QTableWidget::item {
                    padding: 5px 8px;
                }
                QHeaderView::section {
                    background-color: #F4EDE3;
                    color: #4A3329;
                    padding: 8px;
                    border: none;
                    border-right: 1px solid #EDE5DC;
                    font-weight: 700;
                }
                QHeaderView::section:last {
                    border-right: none;
                }
            """)


    def setup_processing_table_header(self):
        headers = ["STT", "Mã đơn", "Mã vạch", "Tên film", "Loại film", "Trạng thái xử lý"]
        self.tableQueue.setColumnCount(len(headers))
        self.tableQueue.setHorizontalHeaderLabels(headers)

        header = self.tableQueue.horizontalHeader()
        header.setStretchLastSection(True)

        self.tableQueue.setColumnWidth(0, 50)
        self.tableQueue.setColumnWidth(1, 120)
        self.tableQueue.setColumnWidth(2, 130)
        self.tableQueue.setColumnWidth(3, 200)
        self.tableQueue.setColumnWidth(4, 100)

    def setup_delivery_action_labels(self):
        if hasattr(self, "btnUpdate_3"):
            self.btnUpdate_3.setText("Chọn thư mục")
            self.btnUpdate_3.setToolTip("Chọn thư mục ảnh local đã tổng hợp cho đơn.")
        if hasattr(self, "btnSave"):
            self.btnSave.setText("Lưu thanh toán")
            self.btnSave.setToolTip("Chỉ lưu phương thức và trạng thái thanh toán.")
        if hasattr(self, "btnFinishDelivery"):
            self.btnFinishDelivery.setToolTip("Hoàn tất bàn giao sau khi có link ảnh và đã thanh toán.")

    def setup_receive_waiting_order_actions(self):
        if hasattr(self, "btnViewWaitingOrderDetail") and hasattr(self, "btnConfirmWaitingOrder"):
            return

        parent = self.tableWidget.parent()
        layout = parent.layout() if parent is not None else None
        if layout is None:
            return

        action_layout = QHBoxLayout()
        action_layout.addStretch(1)

        self.btnViewWaitingOrderDetail = QPushButton("Xem chi tiết")
        self.btnViewWaitingOrderDetail.setObjectName("btnViewWaitingOrderDetail")
        self.btnViewWaitingOrderDetail.setToolTip("Xem chi tiết đơn chờ tiếp nhận đang chọn.")
        self.btnViewWaitingOrderDetail.clicked.connect(self.show_selected_waiting_order_detail)

        self.btnConfirmWaitingOrder = QPushButton("Tiếp nhận đơn")
        self.btnConfirmWaitingOrder.setObjectName("btnConfirmWaitingOrder")
        self.btnConfirmWaitingOrder.setToolTip("Xác nhận tiếp nhận đơn chờ đang chọn.")
        self.btnConfirmWaitingOrder.clicked.connect(self.receive_selected_waiting_order)

        action_layout.addWidget(self.btnViewWaitingOrderDetail)
        action_layout.addWidget(self.btnConfirmWaitingOrder)
        layout.addLayout(action_layout)

    def ensure_status_options(self):
        official_statuses = [
            "Chờ tiếp nhận",
            "Đang xử lý",
            "Đã hoàn thành",
            "Đã lưu kho",
            "Đã hủy",
        ]

        if hasattr(self, "comboBox"):
            for status in official_statuses:
                if self.comboBox.findText(status) < 0:
                    self.comboBox.addItem(status)

        if hasattr(self, "cbOrderStatus"):
            for status in official_statuses:
                if self.cbOrderStatus.findText(status) < 0:
                    self.cbOrderStatus.addItem(status)

    def setup_order_date_filters(self):
        for date_edit in (self.dateFrom, self.dateTo):
            date_edit.setCalendarPopup(True)
            date_edit.setDisplayFormat("dd/MM/yyyy")
            date_edit.setToolTip("Bấm vào ô ngày hoặc biểu tượng lịch để chọn ngày nhanh.")
            date_edit.dateChanged.connect(self.load_my_orders)

        self.add_order_range_button("Hôm nay", lambda: self.set_order_date_range(0))
        self.add_order_range_button("7 ngày", lambda: self.set_order_date_range(7))
        self.add_order_range_button("30 ngày", lambda: self.set_order_date_range(30))
        self.add_order_range_button("Tất cả", self.set_all_order_dates)

    def add_order_range_button(self, text: str, handler):
        if not hasattr(self, "horizontalLayout_11"):
            return

        button = QPushButton(text)
        button.setMinimumHeight(30)
        button.setToolTip(f"Lọc nhanh: {text}")
        button.clicked.connect(handler)
        self.horizontalLayout_11.addWidget(button)

    def set_order_date_range(self, days: int):
        today = QDate.currentDate()
        self.dateFrom.blockSignals(True)
        self.dateTo.blockSignals(True)
        self.dateFrom.setDate(today.addDays(-days))
        self.dateTo.setDate(today)
        self.dateFrom.blockSignals(False)
        self.dateTo.blockSignals(False)
        self.load_my_orders()

    def set_all_order_dates(self):
        today = QDate.currentDate()
        self.dateFrom.blockSignals(True)
        self.dateTo.blockSignals(True)
        self.dateFrom.setDate(QDate(2000, 1, 1))
        self.dateTo.setDate(today)
        self.dateFrom.blockSignals(False)
        self.dateTo.blockSignals(False)
        self.load_my_orders()

    def set_readonly_fields(self):
        readonly_line_edits = [
            self.txtOrderID,
            self.txtBarcode,
            self.txtCUstomer,
            self.txtReceiveDate,
            self.txtProcessDate,
            self.txtFilm,
            self.txtFilmType,
            self.txtService,
            self.txtSubService,
            self.txtTechnician,
        ]

        for line_edit in readonly_line_edits:
            line_edit.setReadOnly(True)

        delivery_readonly_line_edits = [
            self.txtOrderIDValue,
            self.txtCusNameValue,
            self.txtCusPhone,
            self.txtReceiveDateValue,
            self.txtTotalValue,
        ]

        for line_edit in delivery_readonly_line_edits:
            line_edit.setReadOnly(True)

        self.cbOrderStatus.setEnabled(False)

    def connect_events(self):
        self.btnReceive.clicked.connect(self.show_receive_page)
        self.btnOrders.clicked.connect(self.show_orders_page)
        self.btnProcess.clicked.connect(self.show_process_page)
        self.btnDelivery.clicked.connect(self.show_delivery_page)
        self.btnLogout.clicked.connect(self.logout)

        self.btnFindCustomer.clicked.connect(self.search_customer)
        self.txtPhoneSearch.returnPressed.connect(self.search_customer)

        if hasattr(self, "btnAdjust"):
            self.btnAdjust.clicked.connect(self.edit_selected_film)

        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.load_receive_waiting_orders)

        if hasattr(self, "btnPrintBarcode"):
            self.btnPrintBarcode.clicked.connect(self.print_barcode_placeholder)

        self.tableWidget.cellClicked.connect(self.on_receive_order_selected)
        self.tableWidget.cellDoubleClicked.connect(self.show_receive_waiting_order_detail)

        self.btnSearch.clicked.connect(self.load_my_orders)
        self.btnRefresh.clicked.connect(self.reset_my_order_filters)
        self.tableOrders.cellDoubleClicked.connect(self.show_my_order_detail)
        self.txtSearchOrder.returnPressed.connect(self.load_my_orders)
        self.txtSearchPhone.returnPressed.connect(self.load_my_orders)
        self.comboBox.currentIndexChanged.connect(self.load_my_orders)
        self.dateFrom.dateChanged.connect(self.load_my_orders)
        self.dateTo.dateChanged.connect(self.load_my_orders)

        self.btnSearchFilm.clicked.connect(self.load_processing_films)
        self.btnRefresh_2.clicked.connect(self.load_processing_films)

        self.tableQueue.itemSelectionChanged.connect(self.load_selected_processing_film)

        self.btnUpdate.clicked.connect(self.update_current_film)
        self.btnFinishProcess.clicked.connect(self.finish_current_film)

        self.btnSearchOrder.clicked.connect(self.load_delivery_orders)
        self.btnRefreshOrder.clicked.connect(self.load_delivery_orders)
        self.txtSearchOrders.returnPressed.connect(self.load_delivery_orders)
        self.tableDeliveryOrder.itemSelectionChanged.connect(self.load_selected_delivery_order)
        self.btnUpdate_3.clicked.connect(self.choose_delivery_image_folder)
        self.btnSave.clicked.connect(self.save_payment_info)
        self.btnFinishDelivery.clicked.connect(self.finish_delivery_order)

        if hasattr(self, "rdbPaid"):
            self.rdbPaid.toggled.connect(self.update_payment_status_label)

        if hasattr(self, "rdbUnpaid"):
            self.rdbUnpaid.toggled.connect(self.update_payment_status_label)

    def on_receive_order_selected(self, row: int, column: int = 0):
        """Xử lý khi chọn một đơn hàng trong bảng chờ tiếp nhận"""
        if row < 0 or row >= len(self.receive_order_rows):
            print(f"DEBUG: Invalid row {row}, total rows {len(self.receive_order_rows)}")
            return

        selected_order = self.receive_order_rows[row]
        self.current_order = selected_order

        print(f"DEBUG: Selected order: {selected_order.get('MaDH')}")
        print(f"DEBUG: Order films: {selected_order.get('films', [])}")

        self.display_receive_order_info(selected_order)

    def display_receive_order_info(self, order: dict):
        if not order:
            return

        customers = data_store.load_customers()
        customer_info = {}
        for c in customers:
            if c.get("MaKH") == order.get("MaKH"):
                customer_info = c
                break

        self.lblCustomerFullName.setText(as_text(customer_info.get("HoTen", "")))
        self.lblPhoneValue.setText(as_text(customer_info.get("SoDienThoai", "")))
        self.lblAddressValue.setText(as_text(customer_info.get("DiaChi", "")))
        self.lblVoucherValue.setText(as_text(order.get("MaVoucher", "Không có")))
        self.lblStatusValue.setText(as_text(order.get("TrangThaiDH", "Chờ tiếp nhận")))
        self.lblDeliveryValue.setText(as_text(order.get("HinhThucGuiFilm", "Chưa rõ")))

        films = order.get("films", [])

        if not films:
            all_films = data_store.load_films()
            order_id = order.get("MaDH")
            films = []
            for film in all_films:
                if isinstance(film, dict) and film.get("MaDH") == order_id:
                    films.append(film)
            order["films"] = films

        if not isinstance(films, list):
            films = []

        self.temp_films = films

        print(f"DEBUG: Số lượng films trong order {order.get('MaDH')}: {len(films)}")
        for f in films:
            print(f"  - Film: {f.get('TenFilm')}")

        # RENDER BẢNG
        self.render_temp_film_table()

        # CẬP NHẬT TỔNG TIỀN
        self.update_payment_summary_from_order(order)

    def show_receive_page(self):
        self.stackedWidget.setCurrentWidget(self.pageReceive)

    def show_orders_page(self):
        self.stackedWidget.setCurrentWidget(self.pageMyOrders)
        self.load_my_orders()

    def show_process_page(self):
        self.stackedWidget.setCurrentWidget(self.pageProcess)
        self.load_processing_films()

    def show_delivery_page(self):
        self.stackedWidget.setCurrentWidget(self.pageDelivery)
        self.load_delivery_orders()

    def logout(self):
        from login_window import LoginWindow

        self.next_window = LoginWindow()
        open_window_with_geometry(self, self.next_window, mode="auth", transfer=False)
        self.close()

    def search_customer(self):
        phone = self.txtPhoneSearch.text().strip()

        if not phone:
            QMessageBox.warning(self, "Thiếu thông tin", "Vui lòng nhập số điện thoại.")
            self.txtPhoneSearch.setFocus()
            return

        customer = find_customer_by_phone(phone)

        if customer:
            self.current_customer = customer
            self.lblCustomerSearchStatus.setText("Đã tìm thấy khách hàng.")
            self.render_customer_info()
            return

        dialog = CustomerDialog(phone, self)

        if dialog.exec():
            self.current_customer = dialog.customer_data
            self.lblCustomerSearchStatus.setText("Khách hàng mới, sẽ lưu khi tạo đơn.")
            self.render_customer_info()
        else:
            self.lblCustomerSearchStatus.setText("Chưa tạo khách hàng mới.")

    def render_customer_info(self):
        if not self.current_customer:
            return
        self.lblCustomerFullName.setText(self.current_customer.get("HoTen", ""))
        self.lblPhoneValue.setText(self.current_customer.get("SoDienThoai", ""))
        self.lblAddressValue.setText(self.current_customer.get("DiaChi", ""))

    def add_film(self):
        if not self.current_customer:
            QMessageBox.warning(
                self,
                "Chưa có khách hàng",
                "Vui lòng tra cứu khách hàng trước khi thêm cuộn film."
            )
            return

        dialog = AddFilmDialog(self)

        if dialog.exec():
            film_data = dialog.film_data
            if hasattr(dialog, 'selected_extra_ids'):
                film_data['_extra_ids'] = dialog.selected_extra_ids
            self.temp_films.append(film_data)
            self.render_temp_film_table()
            self.update_payment_summary()

    def edit_selected_film(self):
        selected_row = self.tableFilm.currentRow()

        if selected_row < 0 or selected_row >= len(self.temp_films):
            QMessageBox.warning(self, "Chưa chọn cuộn", "Vui lòng chọn cuộn film cần sửa.")
            return

        dialog = AddFilmDialog(self, self.temp_films[selected_row])

        if dialog.exec():
            film_data = dialog.film_data
            if hasattr(dialog, 'selected_extra_ids'):
                film_data['_extra_ids'] = dialog.selected_extra_ids
            self.temp_films[selected_row] = film_data
            self.render_temp_film_table()
            self.update_payment_summary()
            self.tableFilm.selectRow(selected_row)

    def delete_selected_film(self):
        selected_row = self.tableFilm.currentRow()

        if selected_row < 0:
            QMessageBox.warning(self, "Chưa chọn cuộn", "Vui lòng chọn cuộn film cần xóa.")
            return

        self.temp_films.pop(selected_row)
        self.render_temp_film_table()
        self.update_payment_summary()

    def render_temp_film_table(self):
        """Render bảng danh sách cuộn film"""

        print(
            f"DEBUG: render_temp_film_table - temp_films = {self.temp_films if hasattr(self, 'temp_films') else 'NOT EXISTS'}")

        if not hasattr(self, "temp_films") or not self.temp_films:
            self.tableFilm.setRowCount(0)
            if hasattr(self, "lblSubTotalValue"):
                self.lblSubTotalValue.setText(money(0))
            if hasattr(self, "lblGrandTotalValue"):
                self.lblGrandTotalValue.setText(money(0))
            print("DEBUG: temp_films is empty, cleared table")
            return

        self.tableFilm.setRowCount(0)

        header = self.tableFilm.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

        services_data = data_store.load_services()
        if isinstance(services_data, list):
            services_list = services_data
        else:
            services_list = services_data.get("services", [])

        print(f"DEBUG: Rendering {len(self.temp_films)} films")

        for index, film in enumerate(self.temp_films):
            if not isinstance(film, dict):
                print(f"DEBUG: Film at index {index} is not a dict: {film}")
                continue

            row = self.tableFilm.rowCount()
            self.tableFilm.insertRow(row)

            extra_text = ", ".join(film_extra_service_names(film)) or "Không"
            negative_text = "Có" if film.get("NhanAmBan") == 1 else "Không"

            service_name = "Không rõ"
            for s in services_list:
                if s.get("MaDV") == film.get("MaDV"):
                    service_name = s.get("TenDV", "")
                    break

            thanh_tien = as_int(film.get("ThanhTien", 0))

            values = [
                str(index + 1),
                as_text(film.get("TenFilm", "Chưa có tên")),
                as_text(film.get("KieuFilm", "Chưa rõ")),
                service_name,
                extra_text,
                negative_text,
                as_text(film.get("MaVachRoll", "Chưa có")),
                money(thanh_tien)
            ]
            self.set_table_row(self.tableFilm, row, values)

        # CẬP NHẬT TỔNG TIỀN
        subtotal = sum(as_int(film.get("ThanhTien", 0)) for film in self.temp_films if isinstance(film, dict))

        if hasattr(self, "lblSubTotalValue"):
            self.lblSubTotalValue.setText(money(subtotal))

        if hasattr(self, "current_discount") and self.current_discount > 0:
            grand_total = max(0, subtotal - self.current_discount)
            if hasattr(self, "lblDiscountValue"):
                self.lblDiscountValue.setText(money(self.current_discount))
            if hasattr(self, "lblGrandTotalValue"):
                self.lblGrandTotalValue.setText(money(grand_total))
        else:
            if hasattr(self, "lblDiscountValue"):
                self.lblDiscountValue.setText(money(0))
            if hasattr(self, "lblGrandTotalValue"):
                self.lblGrandTotalValue.setText(money(subtotal))

        self.tableFilm.resizeColumnsToContents()
        self.tableFilm.viewport().update()
        print(f"DEBUG: Rendered {self.tableFilm.rowCount()} rows")

    def update_payment_summary(self,discount=0):
        subtotal = sum(as_int(film.get("ThanhTien")) for film in self.temp_films)
        self.current_discount = discount
        grand_total = max(0, subtotal - self.current_discount)
        self.lblSubTotalValue.setText(money(subtotal))
        # Giảm giá
        self.lblDiscountValue.setText(money(self.current_discount))
        self.lblGrandTotalValue.setText(money(grand_total))

    def create_order(self):
        if not self.current_customer:
            QMessageBox.warning(self, "Không thể tạo đơn", "Chưa có khách hàng.")
            return

        if not self.temp_films:
            QMessageBox.warning(self, "Không thể tạo đơn", "Chưa có cuộn film nào.")
            return

        try:
            existing_customer = find_customer_by_phone(self.current_customer.get("SoDienThoai", ""))

            if existing_customer is None:
                add_customer_to_json(self.current_customer)

            order_id = generate_order_id()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            total = sum(as_int(film.get("ThanhTien")) for film in self.temp_films)
            discount = self.current_discount if hasattr(self, 'current_discount') else 0
            final_total = max(0, total - discount)

            new_order = {
                "MaDH": order_id,
                "MaKH": self.current_customer.get("MaKH"),
                "MaNV": self.current_user.get("MaNV") or self.current_user.get("id"),
                "HinhThucGuiFilm": "Gửi tại lab",
                "NgayNhan": now,
                "NgayHoanThanh": "",
                "NgayBanGiao": "",
                "MaVoucher": self.current_voucher_code if hasattr(self, 'current_voucher_code') else "",
                "TrangThaiThanhToan": "Chưa thanh toán",
                "HinhThucThanhToan": "",
                "TamTinh": total,
                "GiamGia": discount,
                "TongTien": final_total,
                "LinkThuMucHinhAnh": "",
                "TrangThaiDH": "Đang xử lý"
            }

            orders_data = load_orders()
            orders = orders_data.get("orders", [])
            if not isinstance(orders, list):
                orders = []
            orders.append(new_order)
            orders_data["orders"] = orders
            save_orders(orders_data)

            for film in self.temp_films:
                film["MaDH"] = order_id
                if not film.get("MaChiTietFilm"):
                    film["MaChiTietFilm"] = generate_film_id()
                if not film.get("MaVachRoll"):
                    film["MaVachRoll"] = generate_barcode()

            if hasattr(data_store, 'load_films') and hasattr(data_store, 'save_films'):
                films_data = data_store.load_films()
                films_data.extend(self.temp_films)
                data_store.save_films(films_data)
            else:
                import json
                film_file_path = BASE_DIR / "db_test" / "chi_tiet_film.json"
                if not film_file_path.exists():
                    film_file_path = BASE_DIR / "chi_tiet_film.json"

                try:
                    with open(film_file_path, "r", encoding="utf-8") as f:
                        current_films = json.load(f)
                except:
                    current_films = []
                current_films.extend(self.temp_films)
                with open(film_file_path, "w", encoding="utf-8") as f:
                    json.dump(current_films, f, ensure_ascii=False, indent=4)

            for film in self.temp_films:
                ma_chi_tiet_film = film.get("MaChiTietFilm")
                if not ma_chi_tiet_film:
                    continue

                extra_ids = film.get("_extra_ids", [])

            QMessageBox.information(
                self,
                "Tạo đơn thành công",
                f"Đã tạo đơn {order_id}.\n"
                f"Tạm tính: {money(total)}\n"
                f"Giảm giá: {money(discount)}\n"
                f"Tổng thanh toán: {money(final_total)}"
            )

            self.reset_receive_form()
            self.load_receive_waiting_orders()
            self.load_my_orders()
            self.load_processing_films()

        except Exception as error:
            QMessageBox.critical(self, "Lỗi tạo đơn", str(error))

    def reset_receive_form(self):
        """Reset form tiếp nhận đơn"""
        self.current_customer = None
        self.current_order = None
        self.temp_films = []
        self.current_discount = 0  # RESET GIẢM GIÁ

        self.txtPhoneSearch.clear()
        self.lblCustomerSearchStatus.setText("Chưa tra cứu khách hàng.")

        self.lblCustomerFullName.setText("")
        self.lblPhoneValue.setText("")
        self.lblVoucherValue.setText("")
        self.lblStatusValue.setText("")
        self.lblDeliveryValue.setText("")
        self.lblAddressValue.setText("")

        # RESET BẢNG
        self.render_temp_film_table()

        # RESET TỔNG TIỀN VỀ 0
        if hasattr(self, "lblSubTotalValue"):
            self.lblSubTotalValue.setText(money(0))
        if hasattr(self, "lblDiscountValue"):
            self.lblDiscountValue.setText(money(0))
        if hasattr(self, "lblGrandTotalValue"):
            self.lblGrandTotalValue.setText(money(0))

    def load_receive_waiting_orders(self):
        """Load danh sách đơn hàng chờ tiếp nhận"""
        orders_data = load_orders()
        customers = data_store.load_customers()
        customer_name_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers if isinstance(c, dict)}
        customer_phone_map = {c.get("MaKH"): c.get("SoDienThoai", "") for c in customers if isinstance(c, dict)}

        headers = ["Mã đơn", "Khách hàng", "SĐT"]
        self.tableWidget.setColumnCount(len(headers))
        self.tableWidget.setHorizontalHeaderLabels(headers)

        header = self.tableWidget.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        if not isinstance(orders_data, dict):
            orders_data = {"orders": []}
        orders = orders_data.get("orders", [])
        if not isinstance(orders, list):
            orders = []

        # ===> LOAD TẤT CẢ FILMS MỘT LẦN <===
        all_films = data_store.load_films()
        if not isinstance(all_films, list):
            all_films = []

        # ===> NHÓM FILMS THEO MÃ ĐƠN HÀNG <===
        films_by_order = {}
        for film in all_films:
            if isinstance(film, dict):
                order_id = film.get("MaDH")
                if order_id:
                    if order_id not in films_by_order:
                        films_by_order[order_id] = []
                    films_by_order[order_id].append(film)

        # ===> LỌC ĐƠN CHỜ TIẾP NHẬN VÀ GÁN FILMS <===
        receive_orders = []
        for order in orders:
            if not isinstance(order, dict):
                continue
            status = as_text(order.get("TrangThaiDH"))
            staff_id = as_text(order.get("MaNV"))
            if status == "Chờ tiếp nhận" and not staff_id:
                # GÁN FILMS VÀO ORDER
                order_id = order.get("MaDH")
                order["films"] = films_by_order.get(order_id, [])  # <=== QUAN TRỌNG
                receive_orders.append(order)

        self.receive_order_rows = receive_orders
        self.tableWidget.setRowCount(0)

        for order in receive_orders:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)
            cust_id = order.get("MaKH")
            values = [
                as_text(order.get("MaDH")),
                customer_name_map.get(cust_id, "Ẩn danh"),
                customer_phone_map.get(cust_id, "Không có")
            ]
            self.set_table_row(self.tableWidget, row, values)

        self.tableWidget.viewport().update()

        # ===> CHỌN ĐƠN ĐẦU TIÊN VÀ HIỂN THỊ <===
        if receive_orders:
            # CHỌN DÒNG ĐẦU TIÊN
            self.tableWidget.selectRow(0)
            # GỌI HÀM HIỂN THỊ
            self.on_receive_order_selected(0)
        else:
            # NẾU KHÔNG CÓ ĐƠN, RESET FORM
            self.reset_receive_form()

    def confirm_receive_online_order(self, row: int, column: int = 0):
        if row < 0 or row >= len(self.receive_order_rows):
            return

        selected_order = self.receive_order_rows[row]

        if selected_order.get("TrangThaiDH") != "Chờ tiếp nhận" or as_text(selected_order.get("MaNV")):
            self.show_order_summary(selected_order, "Đơn đã tiếp nhận")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận tiếp nhận",
            f"Xác nhận lab đã nhận film cho đơn {as_text(selected_order.get('MaDH'))}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        orders_data = load_orders()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        updated = False
        orders = orders_data.get("orders", []) if isinstance(orders_data, dict) else []
        for order in orders:
            if order.get("MaDH") != selected_order.get("MaDH"):
                continue
            if as_text(order.get("MaNV")):
                QMessageBox.warning(self, "Đã được tiếp nhận", "Đơn này đã được nhân viên khác tiếp nhận.")
                return

            order["MaNV"] = self.current_user.get("MaNV")
            order["NgayNhan"] = now
            order["TrangThaiDH"] = "Đang xử lý"
            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn cần tiếp nhận.")
            return

        save_orders(orders_data)
        QMessageBox.information(self, "Đã tiếp nhận",
                                f"Đã tiếp nhận đơn {as_text(selected_order.get('MaDH'))} và chuyển sang Đang xử lý.")
        self.load_receive_waiting_orders()
        self.load_my_orders()
        self.load_processing_films()

    def receive_selected_waiting_order(self):
        row = self.tableWidget.currentRow()
        if row < 0 or row >= len(self.receive_order_rows):
            QMessageBox.warning(self, "Tiếp nhận đơn", "Vui lòng chọn một đơn chờ tiếp nhận.")
            return

        self.confirm_receive_online_order(row, 0)

    def show_selected_waiting_order_detail(self):
        row = self.tableWidget.currentRow()
        if row < 0 or row >= len(self.receive_order_rows):
            QMessageBox.warning(self, "Xem chi tiết", "Vui lòng chọn một đơn chờ tiếp nhận.")
            return

        self.show_receive_waiting_order_detail(row, 0)

    def show_receive_order_context_menu(self, position):
        row = self.tableWidget.rowAt(position.y())
        if row < 0 or row >= len(self.receive_order_rows):
            return

        self.tableWidget.selectRow(row)
        menu = QMenu(self)
        view_action = QAction("Xem chi tiết", self)
        receive_action = QAction("Tiếp nhận đơn này", self)
        view_action.triggered.connect(lambda: self.show_receive_waiting_order_detail(row, 0))
        receive_action.triggered.connect(lambda: self.confirm_receive_online_order(row, 0))
        menu.addAction(view_action)
        menu.addAction(receive_action)
        menu.exec(self.tableWidget.viewport().mapToGlobal(position))

    def show_receive_waiting_order_detail(self, row: int, column: int = 0):
        if row < 0 or row >= len(self.receive_order_rows):
            return

        self.show_order_summary(self.receive_order_rows[row], "Chi tiết đơn chờ tiếp nhận")

    def load_my_orders(self):
        headers = ["STT", "Mã đơn", "Khách hàng", "SĐT", "Ngày nhận", "Tổng tiền", "Trạng thái đơn", "Thanh toán"]
        self.tableOrders.setColumnCount(len(headers))
        self.tableOrders.setHorizontalHeaderLabels(headers)

        header = self.tableOrders.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        orders_data = load_orders()
        if not isinstance(orders_data, dict):
            orders_data = {"orders": []}
        orders = orders_data.get("orders", [])
        if not isinstance(orders, list):
            orders = []
        customers = data_store.load_customers()
        if not isinstance(customers, list):
            customers = []
        customer_phone_map = {c.get("MaKH"): c.get("SoDienThoai", "") for c in customers if isinstance(c, dict)}
        customer_name_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers if isinstance(c, dict)}

        keyword_order = self.txtSearchOrder.text().strip().lower()
        keyword_phone = self.txtSearchPhone.text().strip().lower()

        date_from = self.dateFrom.date().toString("yyyy-MM-dd")
        date_to = self.dateTo.date().toString("yyyy-MM-dd")

        filtered_orders = []
        for order in orders:
            current_id = self.current_user.get("id") or self.current_user.get("MaNV")
            if order.get("MaNV") != current_id:
                continue

            # LỌC THEO MÃ ĐƠN
            if keyword_order and keyword_order not in as_text(order.get("MaDH")).lower():
                continue

            # LỌC THEO SĐT KHÁCH HÀNG
            order_phone = customer_phone_map.get(order.get("MaKH"), "")
            if keyword_phone and keyword_phone not in order_phone.lower():
                continue

            # LỌC THEO NGÀY NHẬN
            order_date = as_text(order.get("NgayNhan"))
            if order_date:
                # LẤY PHẦN NGÀY (YYYY-MM-DD)
                order_date_only = order_date.split(" ")[0] if " " in order_date else order_date
                if order_date_only < date_from or order_date_only > date_to:
                    continue

            filtered_orders.append(order)

        self.my_order_rows = filtered_orders

        self.tableOrders.setRowCount(0)
        for index, order in enumerate(filtered_orders):
            row = self.tableOrders.rowCount()
            self.tableOrders.insertRow(row)
            cust_id = order.get("MaKH")
            customer_name = customer_name_map.get(cust_id, "Ẩn danh")
            customer_phone = customer_phone_map.get(cust_id, "Không có")
            values = [
                str(index + 1),
                as_text(order.get("MaDH")),
                customer_name,
                customer_phone,
                as_text(order.get("NgayNhan")),
                money(int(order.get("TongTien", 0))),
                as_text(order.get("TrangThaiDH")),
                as_text(order.get("TrangThaiThanhToan"))
            ]
            self.set_table_row(self.tableOrders, row, values)

        self.lblOrderCount.setText(f"Tổng số đơn: {len(filtered_orders)}")
        self.tableOrders.viewport().update()

    def reset_my_order_filters(self):
        self.txtSearchOrder.clear()
        self.txtSearchPhone.clear()

        all_index = self.comboBox.findText("Tất cả")
        if all_index >= 0:
            self.comboBox.setCurrentIndex(all_index)

        self.set_order_date_range(30)

    def show_my_order_detail(self, row: int, column: int = 0):
        if row < 0 or row >= len(self.my_order_rows):
            return

        order = self.my_order_rows[row]
        self.show_order_summary(order, "Chi tiết đơn hàng")

    def show_order_summary(self, order: dict, title: str = "Chi tiết đơn hàng"):
        customers = data_store.load_customers()
        customer_info = {}
        for c in customers:
            if c.get("MaKH") == order.get("MaKH"):
                customer_info = c
                break

        customer_name = customer_info.get("HoTen", "Không rõ")
        customer_phone = customer_info.get("SoDienThoai", "Không rõ")
        customer_email = customer_info.get("Email", "Không rõ")
        customer_address = customer_info.get("DiaChi", "Không rõ")

        films = order_films(order)
        film_lines = []

        services_list = data_store.load_services()
        if not isinstance(services_list, list):
            services_list = []

        for index, film in enumerate(films, start=1):
            service_name = film.get("MaDV", "Không rõ")
            for s in services_list:
                if s.get("MaDV") == film.get("MaDV"):
                    service_name = s.get("TenDV", "Không rõ")
                    break
            extra_names = film_extra_service_names(film)
            extra_text = ", ".join(extra_names) if extra_names else "Không"
            negative_text = "Có" if film.get("NhanAmBan") == 1 else "Không"
            film_lines.append(
                "\n".join([
                    f"{index}. {as_text(film.get('TenFilm', 'Chưa có tên'))}",
                    f"   Mã vạch: {as_text(film.get('MaVachRoll', 'Chưa có'))}",
                    f"   Kiểu film: {as_text(film.get('KieuFilm', 'Chưa rõ'))}",
                    f"   Dịch vụ: {service_name}",
                    f"   DV thêm: {extra_text}",
                    f"   Âm bản: {negative_text}",
                    f"   Trạng thái film: {as_text(film.get('TrangThaiXuLy', 'Chưa rõ'))}",
                    f"   Giá: {money(as_int(film.get('ThanhTien', 0)))}",
                ])
            )

        detail_text = "\n".join([
            f"Mã đơn: {as_text(order.get('MaDH', 'Chưa có'))}",
            f"Khách hàng: {customer_name}",
            f"SĐT: {customer_phone}",
            f"Email: {customer_email}",
            f"Địa chỉ: {customer_address}",
            f"Ngày nhận: {as_text(order.get('NgayNhan', 'Chưa có'))}",
            f"Ngày hoàn thành: {as_text(order.get('NgayHoanThanh', 'Chưa có'))}",
            f"Ngày bàn giao: {as_text(order.get('NgayBanGiao', 'Chưa có'))}",
            f"Hình thức gửi: {as_text(order.get('HinhThucGuiFilm', 'Chưa rõ'))}",
            f"Trạng thái đơn: {as_text(order.get('TrangThaiDH', 'Chưa rõ'))}",
            f"Thanh toán: {as_text(order.get('TrangThaiThanhToan', 'Chưa rõ'))}",
            f"Tạm tính: {money(as_int(order.get('TamTinh', 0)))}",
            f"Giảm giá: {money(as_int(order.get('GiamGia', 0)))}",
            f"Tổng thanh toán: {money(as_int(order.get('TongTien', 0)))}",
            f"Link ảnh: {as_text(order.get('LinkThuMucHinhAnh', 'Chưa có'))}",
            f"Voucher: {as_text(order.get('MaVoucher', 'Không có'))}",
            "",
            "Danh sách film:",
            "\n\n".join(film_lines) if film_lines else "Không có cuộn film.",
        ])

        summary_text = f"Đơn {as_text(order.get('MaDH'))} - {customer_name}"
        dialog = OrderDetailDialog(self, title, summary_text, detail_text)
        dialog.exec()

    def load_processing_films(self):
        orders_data = load_orders()
        if not isinstance(orders_data, dict):
            orders_data = {"orders": []}

        orders = orders_data.get("orders", [])
        if not isinstance(orders, list):
            orders = []
        keyword = self.txtSearchFilm.text().strip().lower()

        customers = data_store.load_customers()
        customer_name_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers if isinstance(c, dict)}

        self.processing_rows = []
        current_id = self.current_user.get("MaNV") or self.current_user.get("id")

        for order in orders:
            if not isinstance(order, dict):
                continue
            if order.get("MaNV") != current_id:
                continue

            customer_name = customer_name_map.get(order.get("MaKH"), "Không rõ")

            films = order.get("films", [])
            if not isinstance(films, list):
                films = []

            for film in films:
                if not isinstance(film, dict):
                    continue
                film_status = as_text(film.get("TrangThaiXuLy"))

                searchable = " ".join([
                    as_text(order.get("MaDH")),
                    as_text(film.get("MaVachRoll")),
                    as_text(film.get("TenFilm")),
                ]).lower()

                if keyword and keyword not in searchable:
                    continue

                self.processing_rows.append({
                    "order": order,
                    "film": film,
                    "customer_name": customer_name
                })

        headers = ["STT", "Mã đơn", "Mã vạch", "Tên film", "Loại film", "Trạng thái xử lý"]
        self.tableQueue.setColumnCount(len(headers))
        self.tableQueue.setHorizontalHeaderLabels(headers)

        header = self.tableQueue.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        self.tableQueue.setColumnWidth(0, 45)
        self.tableQueue.setColumnWidth(1, 110)
        self.tableQueue.setColumnWidth(2, 120)
        self.tableQueue.setColumnWidth(3, 200)
        self.tableQueue.setColumnWidth(4, 90)

        self.tableQueue.setRowCount(0)

        for index, item in enumerate(self.processing_rows):
            order = item["order"]
            film = item["film"]
            customer_name = item.get("customer_name", "Không rõ")

            row = self.tableQueue.rowCount()
            self.tableQueue.insertRow(row)

            values = [
                str(index + 1),
                as_text(order.get("MaDH")),
                as_text(film.get("MaVachRoll")),
                as_text(film.get("TenFilm")),
                as_text(film.get("KieuFilm")),
                as_text(film.get("TrangThaiXuLy"))
            ]
            self.set_table_row(self.tableQueue, row, values)

            self.tableQueue.setRowHeight(row, 30)

        self.tableQueue.viewport().update()
        self.clear_processing_detail()

    def hide_unused_fields(self):
        if hasattr(self, "lblTechnician"):
            self.lblTechnician.hide()
        if hasattr(self, "txtTechnician"):
            self.txtTechnician.hide()
        if hasattr(self, "lblNote"):
            self.lblNote.hide()
        if hasattr(self, "txtNote"):
            self.txtNote.hide()
        if hasattr(self, "cboStatusFilter"):
            self.cboStatusFilter.setEnabled(False)
            self.cboStatusFilter.setToolTip("Chức năng lọc theo trạng thái đã bị vô hiệu hóa")
        if hasattr(self, "cboStatusFilter"):
            self.cboStatusFilter.setVisible(False)
        if hasattr(self, "lblStatusFilter"):
            self.lblStatusFilter.setVisible(False)
        if hasattr(self, "framecboStatusFilter"):
            self.framecboStatusFilter.setVisible(False)

    def load_selected_processing_film(self):
        selected_row = self.tableQueue.currentRow()

        if selected_row < 0 or selected_row >= len(self.processing_rows):
            return

        self.selected_processing_film = self.processing_rows[selected_row]

        order = self.selected_processing_film["order"]
        film = self.selected_processing_film["film"]
        customer_name = self.selected_processing_film.get("customer_name", "Không rõ")

        self.txtOrderID.setText(as_text(order.get("MaDH")))
        self.txtBarcode.setText(as_text(film.get("MaVachRoll")))
        self.txtCUstomer.setText(customer_name)
        self.txtReceiveDate.setText(as_text(order.get("NgayNhan")))
        self.txtProcessDate.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        self.txtFilm.setText(as_text(film.get("TenFilm")))
        self.txtFilmType.setText(as_text(film.get("KieuFilm")))
        self.txtService.setText(as_text(film.get("MaDV")))
        self.txtSubService.setText(", ".join(film_extra_service_names(film)) or "Không")

        self.txtDriveLink.setText(as_text(film.get("LinkAnhChiTiet")))

        order_status_index = self.cbOrderStatus.findText(as_text(order.get("TrangThaiDH")))
        if order_status_index >= 0:
            self.cbOrderStatus.setCurrentIndex(order_status_index)
        current_film_status = as_text(film.get("TrangThaiXuLy"))
        film_status_index = self.cbProcessStatus.findText(current_film_status)
        if film_status_index >= 0:
            self.cbProcessStatus.setCurrentIndex(film_status_index)
        else:
            self.cbProcessStatus.addItem(current_film_status)
            self.cbProcessStatus.setCurrentIndex(self.cbProcessStatus.count() - 1)

        # Ẩn các trường không sử dụng
        self.hide_unused_fields()

    def clear_processing_detail(self):
        self.selected_processing_film = None

        self.txtOrderID.clear()
        self.txtBarcode.clear()
        self.txtCUstomer.clear()
        self.txtReceiveDate.clear()
        self.txtProcessDate.clear()
        self.txtFilm.clear()
        self.txtFilmType.clear()
        self.txtService.clear()
        self.txtSubService.clear()
        self.txtDriveLink.clear()

    def is_valid_film_status_transition(self, current_status: str, new_status: str) -> bool:
        status_flow = ["Chờ tráng", "Đang tráng", "Đang scan", "Hoàn thành"]
        current_status = as_text(current_status)
        new_status = as_text(new_status)

        if current_status == new_status:
            return True
        if current_status not in status_flow or new_status not in status_flow:
            return False

        return status_flow.index(new_status) == status_flow.index(current_status) + 1

    def update_current_film(self):
        if not self.selected_processing_film:
            QMessageBox.warning(self, "Chưa chọn film", "Vui lòng chọn một cuộn film.")
            return
        order = self.selected_processing_film["order"]
        film = self.selected_processing_film["film"]
        order_id = order.get("MaDH")
        film_id = film.get("MaChiTietFilm")

        current_status = as_text(film.get("TrangThaiXuLy"))
        new_status = self.cbProcessStatus.currentText()
        drive_link = self.txtDriveLink.text().strip()

        if not self.is_valid_film_status_transition(current_status, new_status):
            QMessageBox.warning(
                self,
                "Trạng thái không hợp lệ",
            f"Không thể chuyển từ '{current_status}' sang '{new_status}'.\n"
            "Quy trình hợp lệ: Chờ tráng -> Đang tráng -> Đang scan -> Hoàn thành."
        )
            status_index = self.cboStatusFilter.findText(current_status)
            if status_index >= 0:
                self.cboStatusFilter.setCurrentIndex(status_index)
            return

        if new_status in ["Đang scan", "Hoàn thành"] and not drive_link:
            QMessageBox.warning(
                self,
                "Thiếu link ảnh",
                "Link ảnh bắt buộc khi trạng thái là Đang scan hoặc Hoàn thành."
            )
            self.txtDriveLink.setFocus()
            return

        orders_data = load_orders()
        orders = orders_data["orders"]

        current_id = self.current_user.get("MaNV") or self.current_user.get("id")
        updated = False
        for ord_item in orders:
            if ord_item.get("MaDH") != order_id:
                continue

            if ord_item.get("MaNV") != current_id:
                QMessageBox.warning(
                    self,
                    "Không có quyền",
                    "Bạn chỉ được thao tác trên đơn do chính mình tiếp nhận."
                )
                return

            films = ord_item.get("films", [])
            for film_item in films:
                if film_item.get("MaChiTietFilm") == film_id:
                    film_item["TrangThaiXuLy"] = new_status
                    film_item["LinkAnhChiTiet"] = drive_link
                    updated = True
                    break

            if updated:
                all_completed = all(
                    f.get("TrangThaiXuLy") == "Hoàn thành"
                    for f in ord_item.get("films", [])
                )
                if all_completed:
                    ord_item["TrangThaiDH"] = "Đã hoàn thành"
                    ord_item["NgayHoanThanh"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    ord_item["LinkThuMucHinhAnh"] = self.collect_order_drive_links(ord_item)
                else:
                    if ord_item.get("TrangThaiDH") in ["Chờ tiếp nhận", "Đang xử lý"]:
                        ord_item["TrangThaiDH"] = "Đang xử lý"
            break

        if updated:
            orders_data["orders"] = orders
            data_store.save_orders(orders_data)
            QMessageBox.information(self, "Cập nhật thành công", f"Đã cập nhật film sang '{new_status}'.")
        else:
            QMessageBox.warning(self, "Không tìm thấy film", "Không tìm thấy film cần cập nhật.")

        self.load_receive_waiting_orders()
        self.load_my_orders()
        self.load_processing_films()
        self.load_delivery_orders()

    def finish_current_film(self):
        index = self.cbProcessStatus.findText("Hoàn thành")

        if index >= 0:
            self.cbProcessStatus.setCurrentIndex(index)

        self.update_current_film()

    def collect_order_drive_links(self, order: dict) -> str:
        links = []

        # LẤY LINK TỪ ORDER
        order_link = as_text(order.get("LinkThuMucHinhAnh") or order.get("drive_link")).strip()
        if order_link:
            links.append(order_link)

        # LẤY LINK TỪ FILMS
        for film in order_films(order):
            if not isinstance(film, dict):
                continue
            drive_link = as_text(film.get("LinkAnhChiTiet") or film.get("drive_link")).strip()
            if drive_link and drive_link not in links:
                links.append(drive_link)

        return self.sanitize_drive_links("\n".join(links))

    def sanitize_drive_links(self, text: str) -> str:
        links = []
        seen = set()
        for line in as_text(text).splitlines():
            link = line.strip()
            if not link or link in seen:
                continue
            seen.add(link)
            links.append(link)
        return "\n".join(links)

    def first_delivery_link(self, order: dict) -> str:
        drive_link = self.sanitize_drive_links(order.get("drive_link"))
        if drive_link:
            return drive_link
        return self.collect_order_drive_links(order)

    def load_delivery_orders(self):
        orders_data = load_orders()
        if not isinstance(orders_data, dict):
            orders_data = {"orders": []}
        orders = orders_data.get("orders", [])
        if not isinstance(orders, list):
            orders = []

        customers = data_store.load_customers()
        customer_phone_map = {c.get("MaKH"): c.get("SoDienThoai", "") for c in customers}
        customer_name_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers}
        keyword = self.txtSearchOrders.text().strip().lower()
        self.delivery_rows = []
        current_id = self.current_user.get("id") or self.current_user.get("MaNV")

        for order in orders:
            if not isinstance(order, dict):
                continue
            if order.get("MaNV") != current_id:
                continue

            # CHỈ LẤY ĐƠN CÓ TRẠNG THÁI "Đã hoàn thành" HOẶC "Đã lưu kho"
            # NHƯNG CHƯA CÓ NGÀY BÀN GIAO HOẶC CHƯA CÓ LINK ẢNH ĐẦY ĐỦ
            if order.get("TrangThaiDH") not in ["Đã hoàn thành", "Đã lưu kho"]:
                continue

            # NẾU ĐÃ CÓ NGÀY BÀN GIAO VÀ LINK ẢNH, KHÔNG HIỂN THỊ NỮA (ĐÃ BÀN GIAO XONG)
            if order.get("NgayBanGiao") and order.get("LinkThuMucHinhAnh"):
                continue

            cust_id = order.get("MaKH")
            customer_name = customer_name_map.get(cust_id, "Ẩn danh")
            customer_phone = customer_phone_map.get(cust_id, "Không có")
            searchable = " ".join([
                as_text(order.get("MaDH")),
                customer_name.lower(),
                customer_phone
            ]).lower()

            if keyword and keyword not in searchable:
                continue
            self.delivery_rows.append(order)

        header = self.tableDeliveryOrder.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.tableDeliveryOrder.setRowCount(0)

        for index, order in enumerate(self.delivery_rows):
            row = self.tableDeliveryOrder.rowCount()
            self.tableDeliveryOrder.insertRow(row)
            cust_id = order.get("MaKH")
            values = [
                as_text(order.get("MaDH")),
                customer_name_map.get(cust_id, "Ẩn danh"),
                customer_phone_map.get(cust_id, "Không có"),
                as_text(order.get("NgayNhan")),
                money(as_int(order.get("TongTien", 0))),
                as_text(order.get("TrangThaiThanhToan"), "Chưa thanh toán"),
            ]
            self.set_table_row(self.tableDeliveryOrder, row, values)

        self.tableDeliveryOrder.viewport().update()
        self.clear_delivery_detail()

    def get_selected_payment_status(self) -> str:
        if hasattr(self, "rdbPaid") and self.rdbPaid.isChecked():
            return "Đã thanh toán"

        return "Chưa thanh toán"

    def get_selected_payment_method(self) -> str:
        if hasattr(self, "cbPayment"):
            return as_text(self.cbPayment.currentText())

        return ""

    def set_payment_radio_from_status(self, payment_status: str):
        is_paid = payment_status == "Đã thanh toán"

        if hasattr(self, "rdbPaid"):
            self.rdbPaid.setChecked(is_paid)

        if hasattr(self, "rdbUnpaid"):
            self.rdbUnpaid.setChecked(not is_paid)

        self.update_payment_status_label()

    def update_payment_status_label(self):
        if hasattr(self, "lblPayStatus"):
            self.lblPayStatus.setText(self.get_selected_payment_status())

    def load_selected_delivery_order(self):
        selected_row = self.tableDeliveryOrder.currentRow()
        if selected_row < 0 or selected_row >= len(self.delivery_rows):
            self.clear_delivery_detail()
            return

        order = self.delivery_rows[selected_row]

        # KIỂM TRA ĐƠN ĐÃ BÀN GIAO CHƯA
        if order.get("NgayBanGiao") and order.get("LinkThuMucHinhAnh"):
            QMessageBox.information(
                self,
                "Đã bàn giao",
                f"Đơn {order.get('MaDH')} đã được bàn giao vào ngày {order.get('NgayBanGiao')}."
            )
            self.clear_delivery_detail()
            return

        self.selected_delivery_order = order

        customers = data_store.load_customers()
        customer_name_map = {c.get("MaKH"): c.get("HoTen", "") for c in customers}
        customer_phone_map = {c.get("MaKH"): c.get("SoDienThoai", "") for c in customers}

        self.txtOrderIDValue.setText(as_text(order.get("MaDH")))
        self.txtCusNameValue.setText(customer_name_map.get(order.get("MaKH"), "Ẩn danh"))
        self.txtCusPhone.setText(customer_phone_map.get(order.get("MaKH"), "Không có"))
        self.txtReceiveDateValue.setText(as_text(order.get("NgayNhan")))
        self.txtTotalValue.setText(money(as_int(order.get("TongTien"))))
        self.txtDriveLinkValue.setText(as_text(order.get("LinkThuMucHinhAnh") or order.get("drive_link", "")))

        payment_method = as_text(order.get("HinhThucThanhToan"))
        if payment_method:
            payment_index = self.cbPayment.findText(payment_method)
            if payment_index >= 0:
                self.cbPayment.setCurrentIndex(payment_index)

        payment_status = as_text(order.get("TrangThaiThanhToan"), "Chưa thanh toán")
        self.set_payment_radio_from_status(payment_status)

        is_locked = payment_status == "Đã thanh toán"
        for name in ("rdbPaid", "rdbUnpaid", "cbPayment", "btnSave"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setEnabled(not is_locked)

    def clear_delivery_detail(self):
        self.selected_delivery_order = None

        self.txtOrderIDValue.clear()
        self.txtCusNameValue.clear()
        self.txtCusPhone.clear()
        self.txtReceiveDateValue.clear()
        self.txtTotalValue.clear()
        self.txtDriveLinkValue.clear()

        # RESET RADIO BUTTON
        self.set_payment_radio_from_status("Chưa thanh toán")

        # RESET COMBOBOX
        if hasattr(self, "cbPayment"):
            self.cbPayment.setCurrentIndex(0)

        for name in ("rdbPaid", "rdbUnpaid", "cbPayment", "btnSave", "btnFinishDelivery", "btnUpdate_3"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.setEnabled(True)

    def choose_delivery_image_folder(self):
        if not self.selected_delivery_order:
            QMessageBox.warning(
                self,
                "Chưa chọn đơn",
                "Vui lòng chọn một đơn hàng cần chọn thư mục ảnh."
            )
            return

        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục ảnh")
        folder_path = self.sanitize_drive_links(folder)
        if not folder_path:
            return

        self.txtDriveLinkValue.setText(folder_path)
        self.save_delivery_image_folder(folder_path)

    def update_delivery_image_folder(self):
        folder_path = self.sanitize_drive_links(self.txtDriveLinkValue.text())
        if not folder_path:
            QMessageBox.warning(
                self,
                "Thiếu thư mục ảnh",
                "Vui lòng chọn thư mục ảnh hoặc nhập link ảnh trước khi lưu."
            )
            return
        self.save_delivery_image_folder(folder_path)

    def save_delivery_image_folder(self, folder_path):
        if not self.selected_delivery_order:
            QMessageBox.warning(
                self,
                "Chưa chọn đơn",
                "Vui lòng chọn một đơn hàng cần cập nhật thư mục ảnh."
            )
            return

        order_id = self.selected_delivery_order.get("MaDH")
        folder_path = self.sanitize_drive_links(folder_path)

        orders_data = load_orders()
        if not isinstance(orders_data, dict):
            orders_data = {"orders": []}
        orders = orders_data.get("orders", [])
        if not isinstance(orders, list):
            orders = []

        updated = False

        for order in orders:
            if not isinstance(order, dict):
                continue
            if order.get("MaDH") != order_id:
                continue

            # CẬP NHẬT LINK VÀO ĐƠN HÀNG
            order["LinkThuMucHinhAnh"] = folder_path
            # CẬP NHẬT CẢ drive_link ĐỂ ĐỒNG BỘ
            order["drive_link"] = folder_path
            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn hàng trong dữ liệu JSON.")
            return

        # LƯU DỮ LIỆU
        save_orders(orders_data)

        # CẬP NHẬT LẠI selected_delivery_order
        self.selected_delivery_order["LinkThuMucHinhAnh"] = folder_path
        self.selected_delivery_order["drive_link"] = folder_path

        QMessageBox.information(
            self,
            "Đã cập nhật thư mục ảnh",
            "Đã lưu link/thư mục ảnh tổng hợp cho đơn."
        )

        self.load_delivery_orders()
        self.load_my_orders()
        self.txtDriveLinkValue.setText(folder_path)

    def save_payment_info(self):
        if not self.selected_delivery_order:
            QMessageBox.warning(
                self,
                "Chưa chọn đơn",
                "Vui lòng chọn một đơn hàng cần lưu thanh toán."
            )
            return

        order_id = self.selected_delivery_order.get("MaDH")
        payment_method = self.get_selected_payment_method()
        payment_status = self.get_selected_payment_status()

        orders_data = load_orders()
        if not isinstance(orders_data, dict):
            orders_data = {"orders": []}
        orders = orders_data.get("orders", [])
        if not isinstance(orders, list):
            orders = []

        updated = False

        for order in orders:
            if not isinstance(order, dict):
                continue
            if order.get("MaDH") != order_id:
                continue

            order["HinhThucThanhToan"] = payment_method
            order["TrangThaiThanhToan"] = payment_status
            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn hàng trong dữ liệu JSON.")
            return

        save_orders(orders_data)

        # CẬP NHẬT selected_delivery_order
        self.selected_delivery_order["HinhThucThanhToan"] = payment_method
        self.selected_delivery_order["TrangThaiThanhToan"] = payment_status

        QMessageBox.information(
            self,
            "Đã lưu thanh toán",
            "Đã cập nhật phương thức và trạng thái thanh toán."
        )

        self.load_delivery_orders()
        self.load_my_orders()

    def save_delivery_info(self):
        self.save_payment_info()

    def finish_delivery_order(self):
        if not self.selected_delivery_order:
            QMessageBox.warning(
                self,
                "Chưa chọn đơn",
                "Vui lòng chọn một đơn hàng cần hoàn tất bàn giao."
            )
            return

        order_id = self.selected_delivery_order.get("MaDH")
        drive_link = self.sanitize_drive_links(self.txtDriveLinkValue.text())
        payment_method = self.get_selected_payment_method()
        payment_status = self.get_selected_payment_status()

        existing_link = self.first_delivery_link(self.selected_delivery_order)
        delivery_link = drive_link or existing_link

        if not delivery_link:
            QMessageBox.warning(
                self,
                "Thiếu link ảnh",
                "Vui lòng chọn thư mục ảnh hoặc nhập link ảnh trước khi bàn giao."
            )
            self.txtDriveLinkValue.setFocus()
            return

        if payment_status != "Đã thanh toán":
            QMessageBox.warning(
                self,
                "Chưa thanh toán",
                "Vui lòng xác nhận Đã thanh toán trước khi hoàn tất bàn giao."
            )
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận bàn giao",
            "Xác nhận đã gửi link ảnh cho khách và hoàn tất bàn giao?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        orders_data = load_orders()
        if not isinstance(orders_data, dict):
            orders_data = {"orders": []}
        orders = orders_data.get("orders", [])
        if not isinstance(orders, list):
            orders = []

        updated = False

        for order in orders:
            if not isinstance(order, dict):
                continue
            if order.get("MaDH") != order_id:
                continue

            # CẬP NHẬT TẤT CẢ THÔNG TIN
            order["LinkThuMucHinhAnh"] = delivery_link
            order["drive_link"] = delivery_link
            order["HinhThucThanhToan"] = payment_method
            order["TrangThaiThanhToan"] = payment_status
            order["TrangThaiDH"] = "Đã lưu kho"
            order["NgayBanGiao"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # <-- QUAN TRỌNG

            # CẬP NHẬT FILM TRONG ĐƠN
            films = order.get("films", [])
            if isinstance(films, list):
                for film in films:
                    if isinstance(film, dict):
                        if not film.get("LinkAnhChiTiet"):
                            film["LinkAnhChiTiet"] = delivery_link
                        if film.get("TrangThaiXuLy") != "Hoàn thành":
                            film["TrangThaiXuLy"] = "Hoàn thành"

            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn hàng trong dữ liệu JSON.")
            return

        # LƯU DỮ LIỆU
        save_orders(orders_data)

        # CẬP NHẬT selected_delivery_order
        self.selected_delivery_order["LinkThuMucHinhAnh"] = delivery_link
        self.selected_delivery_order["drive_link"] = delivery_link
        self.selected_delivery_order["HinhThucThanhToan"] = payment_method
        self.selected_delivery_order["TrangThaiThanhToan"] = payment_status
        self.selected_delivery_order["TrangThaiDH"] = "Đã lưu kho"
        self.selected_delivery_order["NgayBanGiao"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        QMessageBox.information(
            self,
            "Hoàn tất bàn giao",
            f"Đã bàn giao đơn {order_id} cho khách hàng."
        )

        self.selected_delivery_order = None
        self.load_delivery_orders()
        self.load_my_orders()
        self.clear_delivery_detail()

    def set_table_row(self, table, row: int, values: list):
        for column, value in enumerate(values):
            item = QTableWidgetItem(str(value))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(row, column, item)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(row, column, item)
        table.resizeRowToContents(row)

    def print_barcode_placeholder(self):
        if not self.temp_films:
            QMessageBox.information(
                self,
                "Chưa có mã vạch",
                "Hãy thêm cuộn film trước rồi mới in mã vạch."
            )
            return

        barcodes = [film.get("barcode", "") for film in self.temp_films]
        QMessageBox.information(
            self,
            "Mã vạch tạm",
            "\n".join(barcodes)
        )

    def showEvent(self, event):
        super().showEvent(event)
        for table in [self.tableWidget, self.tableFilm, self.tableOrders, self.tableQueue, self.tableDeliveryOrder]:
            if table is not None:
                header = table.horizontalHeader()
                if header is not None:
                    header.setStretchLastSection(True)
                    header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
                    if table == self.tableQueue:
                        table.setColumnWidth(0, 45)
                        table.setColumnWidth(1, 110)
                        table.setColumnWidth(2, 120)
                        table.setColumnWidth(3, 200)
                        table.setColumnWidth(4, 90)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        for table in [self.tableWidget, self.tableFilm, self.tableOrders, self.tableQueue, self.tableDeliveryOrder]:
            if table is not None:
                header = table.horizontalHeader()
                if header is not None:
                    header.setStretchLastSection(True)
                    header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def apply_voucher_to_order(self, voucher_code: str, discount_amount: int):
        self.current_voucher_code = voucher_code
        self.current_discount = discount_amount
        self.update_payment_summary(discount_amount)

    def update_payment_summary_from_order(self, order: dict):
        """Cập nhật thông tin thanh toán từ order"""
        tam_tinh = as_int(order.get("TamTinh", 0))
        giam_gia = as_int(order.get("GiamGia", 0))
        tong_tien = as_int(order.get("TongTien", 0))

        if hasattr(self, "lblSubTotalValue"):
            self.lblSubTotalValue.setText(money(tam_tinh))
        if hasattr(self, "lblDiscountValue"):
            self.lblDiscountValue.setText(money(giam_gia))
        if hasattr(self, "lblGrandTotalValue"):
            self.lblGrandTotalValue.setText(money(tong_tien))