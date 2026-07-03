# CODEX WORK SUMMARY

Ngày tổng hợp: 2026-07-03

## 1) File đã tạo mới

- `admin_window.py`: controller tối thiểu cho màn admin, load `ui/admin.ui` và giữ `current_user`.
- `styles/app.qss`: stylesheet chung cho toàn app, tone ivory/off-white, nâu film, chữ gần đen, có override contrast.
- `UI_AUDIT_FOR_CHATGPT.md`: báo cáo audit toàn bộ UI và các objectName Python đang phụ thuộc.
- `CODEX_WORK_SUMMARY.md`: báo cáo tổng hợp hiện tại.
- `.gitignore`: bỏ qua môi trường ảo, cache, IDE, build output, log, env.

## 2) File đã sửa

- `main.py`
- `login_window.py`
- `KhachHang_window.py`
- `staff_window.py`
- `db_test/orders.json`
- `ui/staff.ui`
- `ui/login.ui`
- `ui/register.ui`

Không sửa thêm `register_window.py`, `ui/KhachHang.ui`, `ui/DonGuiFilm.ui`, `ui/admin.ui`, `db_test/accounts.json`, `db_test/services.json` trong các bước fix gần đây.

## 3) Lỗi đã fix

- Chuẩn hóa `db_test/orders.json` về schema đúng:
  - Từ object đơn hàng trực tiếp sang `{ "orders": [...] }`.
  - Giữ lại dữ liệu cũ `DH001`.
- Sửa/bổ sung dữ liệu mẫu trong `orders.json`:
  - Bổ sung `customer_name`, `customer_phone`, `customer_email`, `customer_address`, `staff_name`, `completed_at`, `delivered_at`, `payment_method`, `delivery_type`, `voucher`, `discount`.
  - Bổ sung cho film `service_name`, `extra_service_names`.
- Sửa mojibake/status tiếng Việt trong dữ liệu đọc bằng UTF-8:
  - `Đã tiếp nhận`
  - `Chưa thanh toán`
  - `Tại lab`
  - `Chờ tráng`
- Gia cố `staff_window.py` khi đọc JSON:
  - Thêm helper `as_text`, `as_int`, `as_list`, `order_films`, `film_extra_service_names`.
  - Tránh lỗi khi field thiếu/null/sai kiểu ở các field như `price`, `barcode`, `service_name`, `extra_service_names`, `customer_phone`, `total`, `drive_link`, `note`.
- Sửa luồng customer login:
  - Không load trực tiếp `ui/KhachHang.ui`.
  - Dùng `KhachHangWindow(self.current_user)`.
  - `KhachHangWindow` giữ `current_user`, `current_customer_id`, `current_customer_phone`.
- Sửa luồng admin login:
  - Tạo `AdminWindow`.
  - Không load raw `admin.ui` trong `login_window.py`.
  - Không fallback admin sang `staff.ui`.
- Sửa flow bàn giao trong staff:
  - `rdbPaid` / `rdbUnpaid` thật sự cập nhật `payment_status`.
  - `btnSave` lưu `drive_link`, `payment_method`, `payment_status`.
  - `btnFinishDelivery` cập nhật `status`, `payment_status`, `delivered_at`, `drive_link`, `payment_method`.
- Đồng bộ trạng thái đơn/film:
  - Đơn chính thức: `Đã tiếp nhận`, `Đang xử lý`, `Chờ bàn giao`, `Đã giao ảnh`.
  - Film chính thức: `Chờ tráng`, `Đang tráng`, `Đang scan`, `Hoàn thành`.
  - `staff_window.py` dùng `Chờ bàn giao` thay vì `Đã hoàn thành` cho đơn chờ bàn giao.

## 4) UI đã chỉnh

### Styles chung

- Tạo `styles/app.qss`.
- `main.py` load `styles/app.qss` vào `QApplication`.
- Style các widget phổ biến:
  - `QWidget`, `QMainWindow`, `QDialog`, `QFrame`
  - `QLabel`
  - `QLineEdit`, `QTextEdit`, `QPlainTextEdit`
  - `QComboBox`, dropdown/list item
  - `QSpinBox`, `QDateEdit`
  - `QPushButton`
  - `QRadioButton`, `QCheckBox`
  - `QGroupBox`
  - `QTableWidget`, `QTableView`, `QHeaderView`
  - `QAbstractItemView`, selected row
  - `QScrollArea`, `QTabWidget`
- Palette chính:
  - Text chính `#1F1A17`
  - Text phụ `#6E625B`
  - Nền chính `#F7F3EC`
  - Card/input `#FFFDF8`
  - Border `#DED4C8`
  - Selection background `#6B4F3F`
  - Selection text `#FFFFFF`
- Thêm override contrast cuối `app.qss` để tránh chữ chìm ở light/dark mode Windows.

### `ui/staff.ui`

- Thêm block `SAFE STAFF UI POLISH OVERRIDES`.
- Sidebar:
  - Nền tối hơn.
  - Button sidebar gọn hơn, hover/pressed/checked rõ hơn.
  - Width giảm nhẹ: minimum `168`, maximum `180`.
- Page title rõ hơn.
- GroupBox/card nền trắng ấm, border nhẹ hơn.
- Input/combobox/date/textedit rõ contrast hơn.
- Button:
  - Primary cho `btnReceiveOrder`, `btnUpdate`, `btnFinishProcess`, `btnFinishDelivery`, `btnSave`.
  - Secondary outline cho search/refresh/find customer.
  - Danger cho `btnDelete`.
- Table:
  - Header sáng, chữ gần đen.
  - Selected row nền nâu film, chữ trắng.
  - Alternate row dễ đọc hơn.
- Giữ nguyên objectName, widget class, page, status text.

### `ui/login.ui`

- Thêm block `SAFE LOGIN POLISH OVERRIDES`.
- Đồng bộ form đăng nhập với tone ivory/off-white/nâu film.
- Card auth và guide rõ hơn.
- Input/button/link button dễ đọc hơn.
- Text hướng dẫn giảm độ nặng thị giác.
- Đổi text hiển thị:
  - `Số điện thoại:` -> `Email/SĐT:`
  - Placeholder `Nhập SĐT` -> `Nhập email hoặc SĐT`
- Không đổi objectName.

### `ui/register.ui`

- Thêm block `SAFE REGISTER POLISH OVERRIDES`.
- Đồng bộ visual với login/staff.
- Input/button/radio policy rõ hơn.
- Text hướng dẫn dùng màu phụ nhẹ hơn.
- Giữ label `Số điện thoại` vì code đăng ký validate phone.
- Không đổi objectName.

### Customer window

- Không sửa `ui/KhachHang.ui`.
- Sửa `KhachHang_window.py` để cửa sổ không mở theo geometry rất lớn của `.ui`.
- Cửa sổ customer giờ resize theo màn hình hiện tại, căn giữa, có scroll ngang/dọc khi cần.

## 5) Ảnh hưởng theo khu vực

### Login

- Customer mở `KhachHangWindow(self.current_user)`.
- Staff mở `StaffWindow(self.current_user)`.
- Admin mở `AdminWindow(self.current_user)`.
- UI login sạch hơn, đồng bộ hơn, label Email/SĐT khớp logic đăng nhập.

### Register

- Logic không đổi.
- UI register sạch hơn, input/button rõ hơn.
- Vẫn validate phone như cũ.

### Customer

- Window giữ được user hiện tại để sau này lọc theo `customer_id` hoặc `phone`.
- Cửa sổ không còn bung quá lớn làm mất nội dung; dùng scroll để xem toàn bộ.
- Chưa làm controller khách hàng đầy đủ.

### Staff

- Đọc/ghi order an toàn hơn.
- Trạng thái đơn/film đồng bộ hơn.
- Bàn giao ghi đúng `payment_status`, `payment_method`, `drive_link`, `delivered_at`.
- UI staff rõ hơn: sidebar, table, button, groupbox.

### Admin

- Có controller riêng `AdminWindow`.
- Không còn fallback sang giao diện staff.
- Chưa làm nghiệp vụ admin.

### `orders.json`

- Schema đúng `{ "orders": [...] }`.
- Dữ liệu mẫu có đủ field quan trọng cho staff.
- Status mẫu hiện đúng: `Đã tiếp nhận`, film `Chờ tráng`.

### `styles`

- Có stylesheet chung `styles/app.qss`.
- `main.py` load stylesheet khi chạy app.

## 6) Rủi ro còn lại

- Project trước đó không có git nên không có baseline gốc để diff chính xác.
- UI `.ui` có nhiều absolute geometry, đặc biệt `KhachHang.ui`, nên responsive vẫn hạn chế.
- `KhachHang.ui` và `DonGuiFilm.ui` vẫn chủ yếu là prototype, chưa có controller nghiệp vụ đầy đủ.
- `admin.ui` mới có controller load UI, chưa có xử lý nút/page.
- JSON vẫn không có lock/atomic transaction; nhiều cửa sổ cùng ghi có thể gây mất dữ liệu.
- Một số text terminal PowerShell có thể hiển thị mojibake dù Python đọc UTF-8 đúng.
- UI đã chỉnh bằng stylesheet cục bộ và QSS chung, cần test thực tế trên Windows light/dark mode.

## 7) Checklist test thủ công

- Chạy app bằng `python main.py`.
- Đăng nhập customer:
  - Mở `KhachHangWindow`.
  - Cửa sổ vừa màn hình, có scroll xem được toàn bộ nội dung.
  - `current_user`, `current_customer_id`, `current_customer_phone` được giữ.
- Đăng nhập staff:
  - Mở `StaffWindow`.
  - Sidebar/table/button hiển thị rõ.
  - Tìm/tạo khách.
  - Thêm film.
  - Tạo đơn.
  - Lọc đơn theo `Đã tiếp nhận`.
  - Cập nhật film `Chờ tráng` -> `Đang tráng` -> `Đang scan` -> `Hoàn thành`.
  - Khi tất cả film hoàn thành, order chuyển sang `Chờ bàn giao`.
  - Bàn giao order, test `rdbPaid` và `rdbUnpaid`.
  - Kiểm tra `orders.json` sau lưu/bàn giao.
- Đăng nhập admin:
  - Mở `AdminWindow`, không vào staff.
- Đăng ký customer:
  - Validate phone/email/password như cũ.
  - UI không bị chữ chìm.
- Kiểm tra light/dark mode Windows:
  - Input text/placeholder.
  - Combobox dropdown.
  - Table cell/header/selected row.
  - Disabled/read-only field.
  - Sidebar buttons.

## 8) Việc nên làm tiếp theo

- Tách module đọc/ghi JSON dùng chung cho accounts/orders/services.
- Thêm validation/migration schema JSON rõ ràng.
- Thêm test tự động cho:
  - Login/register.
  - Tạo order.
  - Update film status.
  - Delivery/payment.
- Làm controller khách hàng thật:
  - Gửi film.
  - Xem đơn theo `customer_id` hoặc `phone`.
- Làm controller `DonGuiFilm.ui`.
- Làm controller admin:
  - Dashboard.
  - Quản lý nhân sự.
  - Quản lý dịch vụ/phụ phí/voucher.
- Cân nhắc chuyển JSON sang SQLite để tránh lỗi ghi đè và dễ query.
- Tiếp tục cải thiện responsive layout của `KhachHang.ui`, ưu tiên chuyển bớt absolute geometry sang layout Qt khi có thời gian.
