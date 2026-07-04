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
    return as_list(order.get("films"))


def film_extra_service_names(film: dict) -> list:
    names = []

    for name in as_list(film.get("extra_service_names")):
        text = as_text(name).strip()

        if text:
            names.append(text)

    if not names:
        extra_ids = as_list(
            film.get("extra_service_ids")
            or film.get("sub_service_ids")
            or film.get("extra_services")
            or film.get("sub_services")
            or film.get("service_extras")
            or film.get("MaDVCTs")
            or film.get("MaDVCT")
        )
        if extra_ids:
            extra_services = load_services().get("extra_services", [])
            extra_by_id = {as_text(service.get("id")): as_text(service.get("name")) for service in extra_services}
            for extra_id in extra_ids:
                extra_name = extra_by_id.get(as_text(extra_id))
                if extra_name:
                    names.append(extra_name)

    return names


def load_accounts() -> dict:
    return data_store.load_accounts()


def save_accounts(data: dict):
    # Account writes are now handled through customers.json/staffs.json.
    return None


def load_services() -> dict:
    return data_store.load_services()


def normalize_orders_data(data) -> dict:
    if isinstance(data, dict) and isinstance(data.get("orders"), list):
        return data

    if isinstance(data, dict) and data.get("id"):
        return {"orders": [data]}

    if isinstance(data, list):
        return {"orders": data}

    return {"orders": []}


def load_orders() -> dict:
    return data_store.load_orders()


def save_orders(data: dict):
    data_store.save_orders(normalize_orders_data(data))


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
    accounts = load_accounts()

    for customer in accounts.get("customers", []):
        if str(customer.get("phone", "")).strip() == phone.strip():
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
            "id": generate_customer_id(),
            "name": name,
            "phone": phone,
            "email": email,
            "address": address,
            "password_hash": "",
            "role": "customer"
        }

        self.accept()


class AddFilmDialog(QDialog):
    def __init__(self, parent=None, film_data: dict | None = None):
        super().__init__(parent)

        self.original_film_data = film_data or {}
        self.setWindowTitle("Sửa cuộn film" if film_data else "Thêm cuộn film")
        self.film_data = None

        services_data = load_services()
        self.services = services_data.get("services", [])
        self.extra_services = services_data.get("extra_services", [])

        self.txtFilmName = QLineEdit()
        self.cboFilmType = QComboBox()
        self.cboService = QComboBox()
        self.chkNegative = QCheckBox("Khách nhận lại âm bản")

        self.cboFilmType.addItems(["35mm", "120", "110"])

        for service in self.services:
            service_text = (
                f"{service.get('name')} - "
                f"{service.get('film_type')} - "
                f"{money(int(service.get('price', 0)))}"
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

        for extra_service in self.extra_services:
            checkbox = QCheckBox(
                f"{extra_service.get('name')} - {money(int(extra_service.get('price', 0)))}"
            )
            checkbox.setProperty("extra_service", extra_service)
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

        self.txtFilmName.setText(as_text(self.original_film_data.get("film_name")))

        film_type_index = self.cboFilmType.findText(as_text(self.original_film_data.get("film_type")))
        if film_type_index >= 0:
            self.cboFilmType.setCurrentIndex(film_type_index)

        service_id = as_text(self.original_film_data.get("service_id"))
        for index in range(self.cboService.count()):
            service = self.cboService.itemData(index)
            if service and as_text(service.get("id")) == service_id:
                self.cboService.setCurrentIndex(index)
                break

        selected_extra_ids = set(as_list(self.original_film_data.get("extra_service_ids")))
        selected_extra_names = set(film_extra_service_names(self.original_film_data))
        for checkbox in self.extra_checkboxes:
            extra_service = checkbox.property("extra_service")
            extra_id = as_text(extra_service.get("id")) if extra_service else ""
            extra_name = as_text(extra_service.get("name")) if extra_service else ""
            checkbox.setChecked(extra_id in selected_extra_ids or extra_name in selected_extra_names)

        self.chkNegative.setChecked(bool(self.original_film_data.get("receive_negative")))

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

        service_price = int(service.get("price", 0))
        extra_total = sum(int(extra.get("price", 0)) for extra in selected_extra_services)
        total_price = service_price + extra_total

        self.film_data = {
            "id": as_text(self.original_film_data.get("id")) or generate_film_id(),
            "barcode": as_text(self.original_film_data.get("barcode")) or generate_barcode(),
            "film_name": film_name,
            "film_type": self.cboFilmType.currentText(),
            "service_id": service.get("id"),
            "service_name": service.get("name"),
            "extra_service_ids": [extra.get("id") for extra in selected_extra_services],
            "extra_service_names": [extra.get("name") for extra in selected_extra_services],
            "receive_negative": self.chkNegative.isChecked(),
            "status": as_text(self.original_film_data.get("status")) or "Chờ tráng",
            "drive_link": as_text(self.original_film_data.get("drive_link")),
            "note": as_text(self.original_film_data.get("note")),
            "price": total_price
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
        self.temp_films = []
        self.processing_rows = []
        self.selected_processing_film = None
        self.receive_order_rows = []
        self.delivery_rows = []
        self.my_order_rows = []
        self.selected_delivery_order = None
        self.next_window = None

        self.check_required_objects()
        self.setup_ui()
        self.connect_events()
        self.setup_receive_datetime_timer()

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
            "lblReceiveDateValue",
            "tableWidget",
            "tableFilm",
            "lblSubTotalValue",
            "lblDiscountValue",
            "lblGrandTotalValue",
            "btnAddFilm",
            "btnDelete",
            "btnReceiveOrder",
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
        staff_name = self.current_user.get("name", "Nhân viên")
        self.lblEmployee.setText(staff_name)

        self.dateFrom.setDate(QDate.currentDate().addMonths(-1))
        self.dateTo.setDate(QDate.currentDate())
        self.ensure_status_options()
        self.setup_order_date_filters()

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

        self.tableWidget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tableWidget.customContextMenuRequested.connect(self.show_receive_order_context_menu)
        self.setup_receive_waiting_order_actions()
        self.setup_delivery_action_labels()

        self.set_readonly_fields()
        self.reset_receive_form()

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

    def setup_receive_datetime_timer(self):
        self.receive_datetime_timer = QTimer(self)
        self.receive_datetime_timer.setInterval(1000)
        self.receive_datetime_timer.timeout.connect(self.update_receive_datetime_label)
        self.receive_datetime_timer.start()

    def update_receive_datetime_label(self):
        if not hasattr(self, "lblReceiveDateValue"):
            return

        if self.current_customer:
            self.lblReceiveDateValue.setText(datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
            return

        self.lblReceiveDateValue.setText("")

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

        self.btnAddFilm.clicked.connect(self.add_film)
        self.btnDelete.clicked.connect(self.delete_selected_film)
        self.btnReceiveOrder.clicked.connect(self.create_order)

        if hasattr(self, "btnAdjust"):
            self.btnAdjust.clicked.connect(self.edit_selected_film)

        if hasattr(self, "pushButton_2"):
            self.pushButton_2.clicked.connect(self.load_receive_waiting_orders)

        if hasattr(self, "btnPrintBarcode"):
            self.btnPrintBarcode.clicked.connect(self.print_barcode_placeholder)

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

        self.lblCustomerFullName.setText(self.current_customer.get("name", ""))
        self.lblPhoneValue.setText(self.current_customer.get("phone", ""))
        self.lblVoucherValue.setText("Không có")
        self.lblStatusValue.setText("Đang tạo đơn")
        self.lblDeliveryValue.setText("Tại lab")
        self.lblAddressValue.setText(self.current_customer.get("address", ""))
        self.update_receive_datetime_label()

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
            self.temp_films.append(dialog.film_data)
            self.render_temp_film_table()
            self.update_payment_summary()

    def edit_selected_film(self):
        selected_row = self.tableFilm.currentRow()

        if selected_row < 0 or selected_row >= len(self.temp_films):
            QMessageBox.warning(self, "Chưa chọn cuộn", "Vui lòng chọn cuộn film cần sửa.")
            return

        dialog = AddFilmDialog(self, self.temp_films[selected_row])

        if dialog.exec():
            self.temp_films[selected_row] = dialog.film_data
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
        self.tableFilm.setRowCount(0)

        for index, film in enumerate(self.temp_films):
            row = self.tableFilm.rowCount()
            self.tableFilm.insertRow(row)

            extra_text = ", ".join(film_extra_service_names(film)) or "Không"
            negative_text = "Có" if film.get("receive_negative") else "Không"

            values = [
                str(index + 1),
                as_text(film.get("film_name")),
                as_text(film.get("film_type")),
                as_text(film.get("service_name")),
                extra_text,
                negative_text,
                as_text(film.get("barcode")),
                money(as_int(film.get("price"))),
            ]

            self.set_table_row(self.tableFilm, row, values)

        self.tableFilm.resizeColumnsToContents()

    def update_payment_summary(self):
        subtotal = sum(as_int(film.get("price")) for film in self.temp_films)
        discount = 0
        grand_total = subtotal - discount

        self.lblSubTotalValue.setText(money(subtotal))
        self.lblDiscountValue.setText(money(discount))
        self.lblGrandTotalValue.setText(money(grand_total))

    def create_order(self):
        if not self.current_customer:
            QMessageBox.warning(self, "Không thể tạo đơn", "Chưa có khách hàng.")
            return

        if not self.temp_films:
            QMessageBox.warning(self, "Không thể tạo đơn", "Chưa có cuộn film nào.")
            return

        try:
            accounts = load_accounts()
            existing_customer = find_customer_by_phone(self.current_customer.get("phone", ""))

            if existing_customer is None:
                add_customer_to_json(self.current_customer)

            order_id = generate_order_id()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            total = sum(as_int(film.get("price")) for film in self.temp_films)

            new_order = {
                "id": order_id,
                "customer_id": self.current_customer.get("id"),
                "customer_name": self.current_customer.get("name"),
                "customer_phone": self.current_customer.get("phone"),
                "customer_email": self.current_customer.get("email", ""),
                "customer_address": self.current_customer.get("address", ""),
                "staff_id": self.current_user.get("id"),
                "staff_name": self.current_user.get("name"),
                "created_at": now,
                "received_at": now,
                "completed_at": "",
                "delivered_at": "",
                "source": "staff_counter",
                "status": "Đang xử lý",
                "payment_status": "Chưa thanh toán",
                "payment_method": "",
                "delivery_type": "Tại lab",
                "voucher": "",
                "subtotal": total,
                "discount": 0,
                "total": total,
                "drive_link": "",
                "note": "",
                "films": self.temp_films
            }

            orders_data = load_orders()
            orders_data["orders"].append(new_order)
            save_orders(orders_data)

            QMessageBox.information(
                self,
                "Tạo đơn thành công",
                f"Đã tạo đơn {order_id}."
            )

            self.reset_receive_form()
            self.load_receive_waiting_orders()
            self.load_my_orders()
            self.load_processing_films()

        except Exception as error:
            QMessageBox.critical(self, "Lỗi tạo đơn", str(error))

    def reset_receive_form(self):
        self.current_customer = None
        self.temp_films = []

        self.txtPhoneSearch.clear()
        self.lblCustomerSearchStatus.setText("Chưa tra cứu khách hàng.")

        self.lblCustomerFullName.setText("")
        self.lblPhoneValue.setText("")
        self.lblVoucherValue.setText("")
        self.lblStatusValue.setText("")
        self.lblDeliveryValue.setText("")
        self.lblAddressValue.setText("")
        self.lblReceiveDateValue.setText("")

        self.render_temp_film_table()
        self.update_payment_summary()

    def load_receive_waiting_orders(self):
        orders_data = load_orders()
        orders = orders_data["orders"]

        receive_orders = []

        for order in orders:
            status = as_text(order.get("status"))
            staff_id = as_text(order.get("staff_id"))

            if status == "Chờ tiếp nhận" and not staff_id:
                receive_orders.append(order)

        self.receive_order_rows = receive_orders

        self.tableWidget.setRowCount(0)

        for order in receive_orders:
            row = self.tableWidget.rowCount()
            self.tableWidget.insertRow(row)

            source_text = "Online" if order.get("source") == "customer_online" else as_text(order.get("delivery_type"))

            values = [
                as_text(order.get("id")),
                as_text(order.get("customer_name")),
                as_text(order.get("customer_phone")),
                as_text(order.get("created_at")),
                str(len(order_films(order))),
                source_text,
            ]

            self.set_table_row(self.tableWidget, row, values)

        self.tableWidget.resizeColumnsToContents()

    def confirm_receive_online_order(self, row: int, column: int = 0):
        if row < 0 or row >= len(self.receive_order_rows):
            return

        selected_order = self.receive_order_rows[row]

        if selected_order.get("status") != "Chờ tiếp nhận" or as_text(selected_order.get("staff_id")):
            self.show_order_summary(selected_order, "Đơn đã tiếp nhận")
            return

        reply = QMessageBox.question(
            self,
            "Xác nhận tiếp nhận",
            f"Xác nhận lab đã nhận film cho đơn {as_text(selected_order.get('id'))}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        orders_data = load_orders()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        updated = False

        for order in orders_data["orders"]:
            if order.get("id") != selected_order.get("id"):
                continue

            if as_text(order.get("staff_id")):
                QMessageBox.warning(self, "Đã được tiếp nhận", "Đơn này đã được nhân viên khác tiếp nhận.")
                return

            order["staff_id"] = self.current_user.get("id")
            order["staff_name"] = self.current_user.get("name")
            order["received_at"] = now
            order["status"] = "Đang xử lý"
            order["source"] = as_text(order.get("source"), "customer_online")
            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn cần tiếp nhận.")
            return

        save_orders(orders_data)
        QMessageBox.information(self, "Đã tiếp nhận", f"Đã tiếp nhận đơn {as_text(selected_order.get('id'))} và chuyển sang Đang xử lý.")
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
        orders_data = load_orders()
        orders = orders_data["orders"]

        keyword_order = self.txtSearchOrder.text().strip().lower()
        keyword_phone = self.txtSearchPhone.text().strip().lower()
        status_filter = self.comboBox.currentText()

        date_from = self.dateFrom.date().toPyDate()
        date_to = self.dateTo.date().toPyDate()

        filtered_orders = []

        for order in orders:
            if order.get("staff_id") != self.current_user.get("id"):
                continue

            if keyword_order and keyword_order not in as_text(order.get("id")).lower():
                continue

            if keyword_phone and keyword_phone not in as_text(order.get("customer_phone")).lower():
                continue

            if status_filter != "Tất cả" and order.get("status") != status_filter:
                continue

            try:
                created_date = datetime.strptime(
                    as_text(order.get("created_at")),
                    "%Y-%m-%d %H:%M:%S"
                ).date()
            except ValueError:
                created_date = None

            if created_date:
                if created_date < date_from or created_date > date_to:
                    continue

            filtered_orders.append(order)

        self.my_order_rows = filtered_orders
        self.tableOrders.setRowCount(0)

        for index, order in enumerate(filtered_orders):
            row = self.tableOrders.rowCount()
            self.tableOrders.insertRow(row)

            values = [
                str(index + 1),
                as_text(order.get("id")),
                as_text(order.get("customer_name")),
                as_text(order.get("customer_phone")),
                as_text(order.get("created_at")),
                as_text(order.get("delivery_type")),
                str(len(order_films(order))),
                money(as_int(order.get("total"))),
                as_text(order.get("payment_status")),
                as_text(order.get("status")),
            ]

            self.set_table_row(self.tableOrders, row, values)

        self.lblOrderCount.setText(f"Tổng số đơn: {len(filtered_orders)}")
        self.tableOrders.resizeColumnsToContents()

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
        films = order_films(order)
        film_lines = []

        for index, film in enumerate(films, start=1):
            extra_text = ", ".join(film_extra_service_names(film)) or "Không"
            negative_text = "Có" if film.get("receive_negative") else "Không"
            film_lines.append(
                "\n".join([
                    f"{index}. {as_text(film.get('film_name'))}",
                    f"   Mã vạch: {as_text(film.get('barcode'))}",
                    f"   Kiểu film: {as_text(film.get('film_type'))}",
                    f"   Dịch vụ: {as_text(film.get('service_name'))}",
                    f"   DV thêm: {extra_text}",
                    f"   Âm bản: {negative_text}",
                    f"   Trạng thái film: {as_text(film.get('status'))}",
                    f"   Giá: {money(as_int(film.get('price')))}",
                ])
            )

        detail_text = "\n".join([
            f"Mã đơn: {as_text(order.get('id'))}",
            f"Khách hàng: {as_text(order.get('customer_name'))}",
            f"SĐT: {as_text(order.get('customer_phone'))}",
            f"Email: {as_text(order.get('customer_email'))}",
            f"Địa chỉ: {as_text(order.get('customer_address'))}",
            f"Ngày tạo: {as_text(order.get('created_at'))}",
            f"Ngày lab tiếp nhận: {as_text(order.get('received_at'))}",
            f"Nguồn đơn: {as_text(order.get('source'))}",
            f"Hình thức: {as_text(order.get('delivery_type'))}",
            f"Trạng thái đơn: {as_text(order.get('status'))}",
            f"Thanh toán: {as_text(order.get('payment_status'))}",
            f"Tạm tính: {money(as_int(order.get('subtotal'), sum(as_int(film.get('price')) for film in films)))}",
            f"Giảm giá: {money(as_int(order.get('discount')))}",
            f"Tổng thanh toán: {money(as_int(order.get('total')))}",
            f"Ghi chú: {as_text(order.get('note'))}",
            "",
            "Danh sách film:",
            "\n\n".join(film_lines) if film_lines else "Không có cuộn film.",
        ])

        summary_text = f"Đơn {as_text(order.get('id'))} - {as_text(order.get('customer_name'))}"
        dialog = OrderDetailDialog(self, title, summary_text, detail_text)
        dialog.exec()

    def load_processing_films(self):
        orders_data = load_orders()
        orders = orders_data["orders"]

        keyword = self.txtSearchFilm.text().strip().lower()
        status_filter = self.cboStatusFilter.currentText()

        self.processing_rows = []

        for order in orders:
            if order.get("staff_id") != self.current_user.get("id"):
                continue

            for film in order_films(order):
                if film.get("status") == "Hoàn thành":
                    continue

                if status_filter != "Tất cả" and film.get("status") != status_filter:
                    continue

                searchable = " ".join([
                    as_text(order.get("id")),
                    as_text(film.get("barcode")),
                    as_text(film.get("film_name")),
                ]).lower()

                if keyword and keyword not in searchable:
                    continue

                self.processing_rows.append({
                    "order": order,
                    "film": film
                })

        self.tableQueue.setRowCount(0)

        for index, item in enumerate(self.processing_rows):
            order = item["order"]
            film = item["film"]

            row = self.tableQueue.rowCount()
            self.tableQueue.insertRow(row)

            values = [
                str(index + 1),
                as_text(order.get("id")),
                as_text(film.get("barcode")),
                as_text(film.get("film_name")),
                as_text(film.get("film_type")),
                as_text(film.get("status")),
            ]

            self.set_table_row(self.tableQueue, row, values)

        self.tableQueue.resizeColumnsToContents()
        self.clear_processing_detail()

    def load_selected_processing_film(self):
        selected_row = self.tableQueue.currentRow()

        if selected_row < 0 or selected_row >= len(self.processing_rows):
            return

        self.selected_processing_film = self.processing_rows[selected_row]

        order = self.selected_processing_film["order"]
        film = self.selected_processing_film["film"]

        self.txtOrderID.setText(as_text(order.get("id")))
        self.txtBarcode.setText(as_text(film.get("barcode")))
        self.txtCUstomer.setText(as_text(order.get("customer_name")))
        self.txtReceiveDate.setText(as_text(order.get("created_at")))
        self.txtProcessDate.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        self.txtFilm.setText(as_text(film.get("film_name")))
        self.txtFilmType.setText(as_text(film.get("film_type")))
        self.txtService.setText(as_text(film.get("service_name")))
        self.txtSubService.setText(", ".join(film_extra_service_names(film)) or "Không")

        self.txtDriveLink.setText(as_text(film.get("drive_link")))
        self.txtNote.setPlainText(as_text(film.get("note")))
        self.txtTechnician.setText(self.current_user.get("name", ""))

        order_status_index = self.cbOrderStatus.findText(as_text(order.get("status")))
        if order_status_index >= 0:
            self.cbOrderStatus.setCurrentIndex(order_status_index)

        film_status_index = self.cbProcessStatus.findText(as_text(film.get("status")))
        if film_status_index >= 0:
            self.cbProcessStatus.setCurrentIndex(film_status_index)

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
        self.txtTechnician.clear()
        self.txtNote.clear()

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

        order_id = self.selected_processing_film["order"].get("id")
        film_id = self.selected_processing_film["film"].get("id")
        current_status = as_text(self.selected_processing_film["film"].get("status"))

        new_status = self.cbProcessStatus.currentText()
        drive_link = self.txtDriveLink.text().strip()
        note = self.txtNote.toPlainText().strip()

        if not self.is_valid_film_status_transition(current_status, new_status):
            QMessageBox.warning(
                self,
                "Trạng thái không hợp lệ",
                "Không thể chuyển trạng thái film sai thứ tự.\n"
                "Quy trình hợp lệ: Chờ tráng -> Đang tráng -> Đang scan -> Hoàn thành."
            )
            status_index = self.cbProcessStatus.findText(current_status)
            if status_index >= 0:
                self.cbProcessStatus.setCurrentIndex(status_index)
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

        for order in orders:
            if order.get("id") != order_id:
                continue

            if order.get("staff_id") != self.current_user.get("id"):
                QMessageBox.warning(
                    self,
                    "Không có quyền",
                    "Bạn chỉ được thao tác trên đơn do chính mình tiếp nhận."
                )
                return

            for film in order_films(order):
                if film.get("id") == film_id:
                    film["status"] = new_status
                    film["drive_link"] = drive_link
                    film["note"] = note

            all_completed = all(
                film.get("status") == "Hoàn thành"
                for film in order_films(order)
            )

            if all_completed:
                order["status"] = "Đã hoàn thành"
                order["completed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                order["drive_link"] = self.collect_order_drive_links(order)
            else:
                if order.get("status") in ["Chờ tiếp nhận", "Đang xử lý"]:
                    order["status"] = "Đang xử lý"

            break

        save_orders(orders_data)

        QMessageBox.information(self, "Cập nhật thành công", "Đã cập nhật cuộn film.")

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

        for film in order_films(order):
            drive_link = as_text(film.get("drive_link")).strip()

            if drive_link:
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
        orders = orders_data["orders"]

        keyword = self.txtSearchOrders.text().strip().lower()
        self.delivery_rows = []

        for order in orders:
            if order.get("staff_id") != self.current_user.get("id"):
                continue

            if order.get("status") not in ["Đã hoàn thành", "Đã lưu kho"]:
                continue

            searchable = " ".join([
                as_text(order.get("id")),
                as_text(order.get("customer_name")),
                as_text(order.get("customer_phone")),
            ]).lower()

            if keyword and keyword not in searchable:
                continue

            self.delivery_rows.append(order)

        self.tableDeliveryOrder.setRowCount(0)

        for order in self.delivery_rows:
            row = self.tableDeliveryOrder.rowCount()
            self.tableDeliveryOrder.insertRow(row)

            values = [
                as_text(order.get("id")),
                as_text(order.get("customer_name")),
                as_text(order.get("customer_phone")),
                as_text(order.get("created_at")),
                money(as_int(order.get("total"))),
                as_text(order.get("payment_status"), "Chưa thanh toán"),
            ]

            self.set_table_row(self.tableDeliveryOrder, row, values)

        self.tableDeliveryOrder.resizeColumnsToContents()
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
            return

        order = self.delivery_rows[selected_row]
        self.selected_delivery_order = order

        self.txtOrderIDValue.setText(as_text(order.get("id")))
        self.txtCusNameValue.setText(as_text(order.get("customer_name")))
        self.txtCusPhone.setText(as_text(order.get("customer_phone")))
        self.txtReceiveDateValue.setText(as_text(order.get("created_at")))
        self.txtTotalValue.setText(money(as_int(order.get("total"))))
        self.txtDriveLinkValue.setText(as_text(order.get("drive_link")))

        payment_method = as_text(order.get("payment_method"))

        if payment_method:
            payment_index = self.cbPayment.findText(payment_method)

            if payment_index >= 0:
                self.cbPayment.setCurrentIndex(payment_index)

        self.set_payment_radio_from_status(as_text(order.get("payment_status"), "Chưa thanh toán"))

    def clear_delivery_detail(self):
        self.selected_delivery_order = None

        self.txtOrderIDValue.clear()
        self.txtCusNameValue.clear()
        self.txtCusPhone.clear()
        self.txtReceiveDateValue.clear()
        self.txtTotalValue.clear()
        self.txtDriveLinkValue.clear()

        self.set_payment_radio_from_status("Chưa thanh toán")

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

        order_id = self.selected_delivery_order.get("id")
        folder_path = self.sanitize_drive_links(folder_path)

        orders_data = load_orders()
        orders = orders_data["orders"]

        updated = False

        for order in orders:
            if order.get("id") != order_id:
                continue

            if order.get("staff_id") != self.current_user.get("id"):
                QMessageBox.warning(
                    self,
                    "Không có quyền",
                    "Bạn chỉ được thao tác trên đơn do chính mình tiếp nhận."
                )
                return

            order["drive_link"] = folder_path
            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn hàng trong dữ liệu JSON.")
            return

        save_orders(orders_data)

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

        order_id = self.selected_delivery_order.get("id")
        payment_method = self.get_selected_payment_method()
        payment_status = self.get_selected_payment_status()

        orders_data = load_orders()
        orders = orders_data["orders"]

        updated = False

        for order in orders:
            if order.get("id") != order_id:
                continue

            if order.get("staff_id") != self.current_user.get("id"):
                QMessageBox.warning(
                    self,
                    "Không có quyền",
                    "Bạn chỉ được thao tác trên đơn do chính mình tiếp nhận."
                )
                return

            order["payment_method"] = payment_method
            order["payment_status"] = payment_status
            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn hàng trong dữ liệu JSON.")
            return

        save_orders(orders_data)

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

        order_id = self.selected_delivery_order.get("id")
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
        orders = orders_data["orders"]

        updated = False

        for order in orders:
            if order.get("id") != order_id:
                continue

            if order.get("staff_id") != self.current_user.get("id"):
                QMessageBox.warning(
                    self,
                    "Không có quyền",
                    "Bạn chỉ được thao tác trên đơn do chính mình tiếp nhận."
                )
                return

            order["drive_link"] = delivery_link
            order["payment_method"] = payment_method
            order["payment_status"] = payment_status
            order["status"] = "Đã lưu kho"
            order["delivered_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            updated = True
            break

        if not updated:
            QMessageBox.warning(self, "Không tìm thấy đơn", "Không tìm thấy đơn hàng trong dữ liệu JSON.")
            return

        save_orders(orders_data)

        QMessageBox.information(
            self,
            "Hoàn tất bàn giao",
            f"Đã bàn giao đơn {order_id} cho khách hàng."
        )

        self.load_delivery_orders()
        self.load_my_orders()

    def set_table_row(self, table, row: int, values: list):
        for column, value in enumerate(values):
            item = QTableWidgetItem(str(value))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(row, column, item)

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
