# UI Audit for ChatGPT

Ngay audit: 2026-07-03

Pham vi doc:
- Tat ca file `.ui` trong thu muc `ui`: `login.ui`, `register.ui`, `staff.ui`, `KhachHang.ui`, `DonGuiFilm.ui`, `admin.ui`.
- Controller lien quan: `login_window.py`, `register_window.py`, `staff_window.py`, `KhachHang_window.py`, `admin_window.py`.

Luu y quan trong:
- Bao cao nay chi review, khong thay doi layout, objectName, signal, file `.ui`, hay code controller.
- Project dang dung `uic.loadUi(...)`, nen `objectName` trong `.ui` la hop dong truc tiep voi Python. Redesign sai objectName se lam app loi runtime.

## 1) Danh sach file UI va vai tro tung man hinh

### `ui/login.ui`
- Vai tro: man hinh dang nhap khach hang/nhan vien/admin.
- Controller: `login_window.py`.
- Chuc nang UI chinh: nhap Email/SDT, mat khau, checkbox nhan vien/admin, nut dang nhap, nut sang dang ky, panel huong dan su dung dich vu.

### `ui/register.ui`
- Vai tro: man hinh dang ky tai khoan khach hang.
- Controller: `register_window.py`.
- Chuc nang UI chinh: nhap ho ten, SDT, email, mat khau, xac nhan mat khau, dong y dieu khoan, quay ve dang nhap, panel huong dan.

### `ui/staff.ui`
- Vai tro: man hinh nghiep vu nhan vien.
- Controller: `staff_window.py`.
- Chuc nang UI chinh: sidebar dieu huong, tiep nhan don, danh sach don cua toi, xu ly film, ban giao khach.
- Day la UI phu thuoc code nhieu nhat, can uu tien giu objectName.

### `ui/KhachHang.ui`
- Vai tro: man hinh khach hang gui film.
- Controller hien tai: `KhachHang_window.py` moi load UI va giu `current_user`; chua co controller nghiep vu day du.
- Chuc nang UI du kien: nhap thong tin khach, thong tin film, dich vu, voucher, hinh thuc gui film, nhan am ban, nut gui/huy, nav gui film/don gui film.

### `ui/DonGuiFilm.ui`
- Vai tro: man hinh danh sach/chi tiet don gui film cua khach hang.
- Controller hien tai: chua thay code Python load truc tiep file nay.
- Chuc nang UI du kien: thong ke tong cuon/cho gui/dang xu ly/hoan thanh, tim ma don, list don, chi tiet don, link anh, tai anh xuong.

### `ui/admin.ui`
- Vai tro: man hinh admin/quan tri.
- Controller: `admin_window.py` toi thieu, chi load `ui/admin.ui` va giu `current_user`.
- Chuc nang UI du kien: dashboard tong quan, quan ly nhan su, dich vu, dich vu cong them, voucher.

## 2) Cau truc tung man hinh

### `login.ui`
- MainWindow -> centralwidget -> layout chinh.
- Hai khoi noi dung lon:
  - `frame_auth_card`: logo, title, checkbox nhan vien/admin, input dang nhap, nut dang nhap/dang ky.
  - `frame_guide_card`: huong dan gui tai cua hang, gui qua ship, luu y.
- Widget chinh:
  - `lbl_logo`
  - `checkbox_nv_login`
  - `txt_kh_phone_login`
  - `txt_kh_password_login`
  - `btn_kh_login`
  - `btn_goto_register`

### `register.ui`
- MainWindow -> centralwidget -> `frameMain`.
- Hai cot noi dung:
  - `frameLeft`: form dang ky.
  - `frameRight`: huong dan su dung dich vu.
- Widget chinh:
  - `txt_kh_name`
  - `txt_kh_phone`
  - `txt_kh_email`
  - `txt_kh_password`
  - `txt_kh_password_confirm`
  - `btnRegister`
  - `radbut_policy`
  - `btnLogin`

### `staff.ui`
- MainWindow -> centralwidget.
- Sidebar:
  - `lblEmployee`
  - `btnReceive`
  - `btnOrders`
  - `btnProcess`
  - `btnDelivery`
  - `btnLogout`
- Noi dung chinh:
  - `stackedWidget`
  - `pageReceive`: tiep nhan don.
  - `pageMyOrders`: danh sach don cua toi.
  - `pageProcess`: xu ly film.
  - `pageDelivery`: ban giao khach.

`pageReceive`:
- Tim khach: `txtPhoneSearch`, `btnFindCustomer`, `lblCustomerSearchStatus`.
- Thong tin khach: `lblCustomerFullName`, `lblPhoneValue`, `lblVoucherValue`, `lblStatusValue`, `lblDeliveryValue`, `lblAddressValue`, `lblReceiveDateValue`.
- Bang don cho tiep nhan/da tiep nhan: `tableWidget`.
- Bang film tam: `tableFilm`.
- Tong tien: `lblSubTotalValue`, `lblDiscountValue`, `lblGrandTotalValue`.
- Hanh dong: `btnAddFilm`, `btnAdjust`, `btnDelete`, `btnReceiveOrder`, `btnPrintBarcode`, `pushButton_2`.

`pageMyOrders`:
- Filter: `txtSearchOrder`, `txtSearchPhone`, `comboBox`, `dateFrom`, `dateTo`, `btnSearch`, `btnRefresh`.
- Bang: `tableOrders`.
- Dem tong: `lblOrderCount`.

`pageProcess`:
- Filter: `txtSearchFilm`, `btnSearchFilm`, `btnRefresh_2`, `cboStatusFilter`.
- Queue: `tableQueue`.
- Chi tiet xu ly: `txtOrderID`, `txtBarcode`, `txtCUstomer`, `cbOrderStatus`, `txtReceiveDate`, `txtProcessDate`, `txtFilm`, `txtFilmType`, `txtService`, `txtSubService`, `txtDriveLink`, `txtTechnician`, `txtNote`, `cbProcessStatus`, `btnUpdate`, `btnFinishProcess`.

`pageDelivery`:
- Filter ban giao: `txtSearchOrders`, `btnSearchOrder`, `btnRefreshOrder`.
- Bang ban giao: `tableDeliveryOrder`.
- Chi tiet don: `txtOrderIDValue`, `txtCusNameValue`, `txtCusPhone`, `txtReceiveDateValue`, `txtTotalValue`, `txtDriveLinkValue`.
- Thanh toan/ban giao: `btnUpdate_3`, `cbPayment`, `lblPayStatus`, `rdbUnpaid`, `rdbPaid`, `btnFinishDelivery`, `btnSave`.

### `KhachHang.ui`
- MainWindow -> centralwidget -> `scrollArea`.
- Cac khoi chinh:
  - Huong dan gui film: `groupBox_5`.
  - Tong ket don hang: `groupBox_6`.
  - Thong tin khach hang: `groupBoxThongtinkhachhang`.
  - Ghi chu: `groupBoxGhichu`.
  - Danh sach/khung cuon film: `scrollAreaFilm`, `widgetCuonFilm1`.
  - Hinh thuc gui film: `groupBoxHinhThucGuiFilm`.
  - Nhan am ban: `groupBoxNhanAmBan`, `groupBoxHinhThucNhan`.
  - Top/nav button: `pushButtonDangNhap`, `pushButtonDangXuat`, `toolButtonGuiFilm`, `toolButtonDonGuiFilm`.
- Widget form chinh:
  - `lineEditHoVaTen`, `lineEditSoDienThoai`, `lineEditEmail`, `lineEditDiaChi`
  - `comboBoxDichVu`, `comboBoxLoaiFilm`, `spinBoxSoluong`
  - `checkBoxPush`, `checkBoxPull`, `checkBoxScan`, `checkBoxXuLyKhan`, `checkBoxKhong`
  - `lineEditVoucherGiamGia`, `pushButtonApDung`
  - `lineEditSoLoaiFilm`, `lineEditTongSoCuon`, `lineEditTamTinh`, `lineEditThanhTien`
  - `pushButtonThemCuonFilm`, `pushButtonGuiFilm`, `pushButtonHuy`

### `DonGuiFilm.ui`
- MainWindow -> centralwidget -> `scrollArea`.
- Cac khoi chinh:
  - Nav tren: `pushButtonDangNhap`, `pushButtonDangXuat`, `toolButtonGuiFilm`, `toolButtonDonGuiFilm`.
  - KPI/tong quan: `frameTongCuon`, `frameChoGui`, `frameDangXuLy`, `frameHoanThanh`.
  - Danh sach don: `widgetDanhSachDon`, `lineEditTimMaDon`, `listWidgetDanhSachDon`.
  - Chi tiet don hang: `widgetChiTietDonHang`, cac `lineEdit...`, `textEditGhiChu`, `lineEditLinkAnh`, `pushButtonTaiAnhXuong`.

### `admin.ui`
- MainWindow -> centralwidget.
- Sidebar:
  - `pushButtonOverview`
  - `pushButtonHR`
  - `pushButtonService`
  - `btnSubService`
  - `btnVoucher`
- Noi dung chinh:
  - `stackedWidget_main`
  - `pageOverview`: KPI, tim kiem dashboard, export/refresh, bang don gan day.
  - `pageHR`: filter nhan su, bang nhan su.
  - `pageService`: tim kiem dich vu, bang dich vu, form chi tiet dich vu.
  - `pageSubServices`: quan ly dich vu cong them.
  - `pageVouchers`: quan ly voucher.

## 3) ObjectName quan trong Python dang phu thuoc

### `login_window.py`
Bat buoc:
- `txt_kh_phone_login`
- `txt_kh_password_login`
- `btn_kh_login`
- `btn_goto_register`
- `checkbox_nv_login`

Dang duoc dung neu co:
- `lbl_logo`

Signal dang dung:
- `btn_kh_login.clicked -> handle_login`
- `btn_goto_register.clicked -> open_register`
- `txt_kh_phone_login.returnPressed -> handle_login`
- `txt_kh_password_login.returnPressed -> handle_login`

Luu y: code tao runtime `btn_toggle_password_login` ben trong `txt_kh_password_login`, khong co objectName trong `.ui`.

### `register_window.py`
Bat buoc:
- `txt_kh_name`
- `txt_kh_phone`
- `txt_kh_email`
- `txt_kh_password`
- `txt_kh_password_confirm`
- `btnRegister`
- `btnLogin`
- `radbut_policy`

Signal dang dung:
- `btnRegister.clicked -> handle_register`
- `btnLogin.clicked -> back_to_login`
- Cac input returnPressed -> `handle_register`

Luu y: code tao runtime `btn_toggle_password`, `btn_toggle_password_confirm`, khong co objectName trong `.ui`.

### `staff_window.py`
Bat buoc theo `check_required_objects`:
- Sidebar/nav: `lblEmployee`, `btnReceive`, `btnOrders`, `btnProcess`, `btnDelivery`, `btnLogout`, `stackedWidget`, `pageReceive`, `pageMyOrders`, `pageProcess`, `pageDelivery`.
- Tiep nhan: `txtPhoneSearch`, `btnFindCustomer`, `lblCustomerSearchStatus`, `lblCustomerFullName`, `lblPhoneValue`, `lblVoucherValue`, `lblStatusValue`, `lblDeliveryValue`, `lblAddressValue`, `lblReceiveDateValue`, `tableWidget`, `tableFilm`, `lblSubTotalValue`, `lblDiscountValue`, `lblGrandTotalValue`, `btnAddFilm`, `btnDelete`, `btnReceiveOrder`.
- Danh sach don: `txtSearchOrder`, `txtSearchPhone`, `comboBox`, `dateFrom`, `dateTo`, `btnSearch`, `btnRefresh`, `tableOrders`, `lblOrderCount`.
- Xu ly: `txtSearchFilm`, `btnSearchFilm`, `btnRefresh_2`, `cboStatusFilter`, `tableQueue`, `txtOrderID`, `txtBarcode`, `txtCUstomer`, `cbOrderStatus`, `txtReceiveDate`, `txtProcessDate`, `txtFilm`, `txtFilmType`, `txtService`, `txtSubService`, `txtDriveLink`, `txtTechnician`, `txtNote`, `cbProcessStatus`, `btnUpdate`, `btnFinishProcess`.
- Ban giao: `txtSearchOrders`, `btnSearchOrder`, `btnRefreshOrder`, `tableDeliveryOrder`, `txtOrderIDValue`, `txtCusNameValue`, `txtCusPhone`, `txtReceiveDateValue`, `txtTotalValue`, `txtDriveLinkValue`, `btnUpdate_3`, `cbPayment`, `btnFinishDelivery`, `btnSave`.

Dang duoc dung neu co:
- `btnAdjust`
- `pushButton_2`
- `btnPrintBarcode`
- `rdbPaid`
- `rdbUnpaid`
- `lblPayStatus`

Signal dang dung:
- Sidebar buttons -> doi page stackedWidget.
- `btnFindCustomer`, `txtPhoneSearch.returnPressed` -> tim khach.
- `btnAddFilm`, `btnDelete`, `btnReceiveOrder` -> flow tiep nhan.
- `btnSearch`, `btnRefresh` -> load don.
- `btnSearchFilm`, `btnRefresh_2`, `tableQueue.itemSelectionChanged`, `btnUpdate`, `btnFinishProcess` -> flow xu ly.
- `btnSearchOrder`, `btnRefreshOrder`, `txtSearchOrders.returnPressed`, `tableDeliveryOrder.itemSelectionChanged`, `btnUpdate_3`, `btnSave`, `btnFinishDelivery`, `rdbPaid`, `rdbUnpaid` -> flow ban giao.

### `KhachHang_window.py`
Dang phu thuoc:
- `scrollArea`
- `centralwidget`

Chua co controller nghiep vu cho cac widget form customer.

### `admin_window.py`
Dang phu thuoc:
- Chi load `ui/admin.ui`; chua phu thuoc objectName nghiep vu nao.
- Luu `current_user`, `current_admin_id`, `current_admin_username`.

## 4) Van de tham my hien tai

### Tong quan
- Phong cach dang bi pha tron giua nhieu man: login/register co dang card huong dan, staff la dashboard nghiep vu, customer la form dai, admin la dashboard KPI.
- Nhieu widget dung ten mac dinh hoac ten thieu y nghia (`label_2`, `widget`, `frame`, `groupBox_5`), gay kho bao tri nhung khong nen doi neu chua cap nhat code/doc.
- Spacing va alignment chua dong deu giua cac man. Mot so man co cam giac chen chat, dac biet `staff.ui`, `KhachHang.ui`, `admin.ui`.
- Nhieu text dai trong label/button co nguy co tran khi resize hoac man hinh nho.
- Mau sac co xu huong beige/nau, phu hop lab film, nhung chua thanh design system ro rang. Cung mot loai button/input co the style khac nhau giua man.
- Mot so man co nen/khung/card nhieu lop, co nguy co roi mat va thua vien.

### `login.ui`
- Diem tot: co card dang nhap va card huong dan ro.
- Van de:
  - Text huong dan nhieu, de lam man dang nhap nang va roi.
  - Button dang ky la cau dai, co the xau tren width nho.
  - Checkbox "Nhan vien/Admin" dang nam trong form login, de bi bo sot ve visual hierarchy.
  - Label "So dien thoai" nhung code cho phep Email/SDT; text UI nen dong bo noi dung sau nay.

### `register.ui`
- Diem tot: cau truc tuong tu login, de nhan dien.
- Van de:
  - Form dang ky va huong dan cung xuat hien, co the qua nhieu noi dung.
  - Radio policy dang dung nhu checkbox dong y dieu khoan, ve UX nen la checkbox.
  - Spacing giua input/button/radio can dong deu hon.

### `staff.ui`
- Diem tot: co sidebar va stacked pages ro, phu hop app nghiep vu.
- Van de:
  - Nhieu group/table/form tren mot page, can hierarchy manh hon.
  - Trang tiep nhan co qua nhieu khoi can bang mat: khach hang, danh sach, film, thanh toan, actions.
  - Button `btnUpdate_3` text la "Chon thu muc" nhung code hien dung de luu delivery info, gay lech UX.
  - Trang ban giao co radio thanh toan va label trang thai o gan nhau, can canh lai de nguoi dung hieu day la input.
  - Ten `txtCUstomer` co typo trong objectName; tuy khong nen doi vi code dang dung, nhung can ghi nho.
  - Mau/spacing table can chuan hoa: header, row height, selection color, border.

### `KhachHang.ui`
- Diem tot: day du thong tin gui film tu phia khach.
- Van de:
  - Man hinh qua dai va nhieu section; user co the kho biet nen bat dau tu dau.
  - Form thong tin khach, thong tin film, tong ket, voucher, gui/nhan am ban dang nam chung trong mot scroll dai.
  - Nhieu widget ten chung (`label_...`, `widget_...`) khien redesign bang code kho an toan.
  - Dich vu/loai film trong combo hien co ve noi dung chua khop hoan toan voi JSON services.
  - Cac checkbox Push/Pull/Scan/Xu ly khan/Khong co the gay mau thuan neu chon "Khong" cung cac dich vu khac.

### `DonGuiFilm.ui`
- Diem tot: co layout danh sach don + chi tiet, phu hop xem don.
- Van de:
  - Chua co controller, nen UI dang la prototype tinh.
  - KPI va chi tiet don co kha nhieu label/line, can visual grouping ro hon.
  - Nen thong nhat voi `KhachHang.ui` vi cung thuoc khu vuc customer.

### `admin.ui`
- Diem tot: co dashboard/page theo module quan tri.
- Van de:
  - KPI dang co so lieu tinh.
  - Sidebar text co icon emoji; co the khong dong nhat font/render tren moi may.
  - Service/subservice/voucher page co nhieu objectName gan nhau, can can than khi gan controller.
  - Mau sac dashboard nen giam do trang tri, uu tien tinh ro rang cho quan tri.

## 5) Loi UI co the gay hong code neu chinh sai

- Doi objectName trong `login.ui`, `register.ui`, `staff.ui` se gay `AttributeError` do controller dung `hasattr/check_required_objects` va truy cap truc tiep.
- Xoa `stackedWidget` hoac cac page `pageReceive`, `pageMyOrders`, `pageProcess`, `pageDelivery` se lam staff navigation hong.
- Doi widget class sai loai se gay loi method:
  - `QLineEdit` sang widget khac se mat `.text()`, `.setText()`, `.returnPressed`.
  - `QTextEdit` `txtNote` can `.toPlainText()` va `.setPlainText()`.
  - `QTableWidget` can `.setRowCount()`, `.insertRow()`, `.setItem()`.
  - `QComboBox` can `.currentText()`, `.findText()`, `.setCurrentIndex()`.
  - `QRadioButton` `rdbPaid/rdbUnpaid` can `.isChecked()`, `.setChecked()`, `.toggled`.
- Doi item text trong combo status ma khong doi code se lam filter/status update sai:
  - Don: `Đã tiếp nhận`, `Đang xử lý`, `Chờ bàn giao`, `Đã giao ảnh`.
  - Film: `Chờ tráng`, `Đang tráng`, `Đang scan`, `Hoàn thành`.
- Xoa `lblPayStatus`, `rdbPaid`, `rdbUnpaid` tuy code co `hasattr` mot phan, nhung se lam UX thanh toan thieu trang thai.
- Doi `txtCUstomer` thanh `txtCustomer` se lam code hong, vi code hien dang dung typo `txtCUstomer`.
- Doi `btnUpdate_3` objectName se lam nut luu/chon thu muc trong ban giao mat signal.
- Doi `scrollArea` trong `KhachHang.ui` se lam `KhachHang_window.py` khong auto fit scroll area.

## 6) De xuat phong cach thiet ke moi

Huong phu hop app lab film:
- Toi gian, sach, hien dai, co cam giac lab film/analog.
- Bang mau:
  - Nen chinh: off-white/ivory `#F7F3EC`.
  - Surface/card: warm white `#FFFDF8`.
  - Text chinh: gan den `#1F1A17`.
  - Text phu: nau xam `#6E625B`.
  - Accent: nau film `#6B4F3F` hoac amber tram `#B98245`.
  - Border: `#DED4C8`.
  - Success: xanh tram nhe; danger: do dat nhe, khong neon.
- Font:
  - Dung mot font sans-serif de doc tot: Segoe UI/macOS system equivalent.
  - Heading 18-24px, section heading 14-16px, body 12-13px trong staff/admin.
- Layout:
  - Staff/admin: workflow dense nhung co khoang tho, table ro, sidebar gon.
  - Customer: chia thanh tung section theo thu tu thao tac, giam text trang tri.
  - Login/register: giam noi dung huong dan qua dai, tap trung form.
- Component:
  - Button primary/secondary/destructive thong nhat.
  - Input height/thickness/border radius thong nhat.
  - Table header co nen nhat, row height on dinh, selection color ro.
  - Card/groupbox it vien hon, title ro hon.

## 7) De xuat chinh tung man hinh theo muc uu tien

### Uu tien P0 - An toan truoc khi redesign
- Lap danh sach objectName bi code dung va khoa khong doi.
- Tao stylesheet chung cho toan app hoac it nhat chung cho login/register/staff/customer/admin.
- Dong bo text status trong UI voi code.
- Kiem tra viewport/responsive co scroll cho man customer/staff.

### Uu tien P1 - `staff.ui`
- Lam sidebar gon, ro trang thai active page.
- Chuan hoa table: header, row height, alternating row, selection.
- Tiep nhan: tach visual ro 3 khoi: khach hang, film, thanh toan/actions.
- Xu ly: lam queue ben trai va detail ben phai ro hon.
- Ban giao: doi visual cua `rdbPaid/rdbUnpaid`, `cbPayment`, `txtDriveLinkValue` de flow thanh toan de hieu.
- Can nhac doi text button `btnUpdate_3` trong UI sau khi thong nhat nghiep vu, nhung giu objectName.

### Uu tien P1 - `login.ui` va `register.ui`
- Dong bo style form, input, button.
- Giam text huong dan trong first viewport.
- Sua label "So dien thoai" thanh "Email/SDT" neu chap nhan thay text, giu objectName.
- Doi visual radio policy thanh checkbox trong tuong lai neu chap nhan doi widget class va code.

### Uu tien P2 - `KhachHang.ui`
- Chia workflow thanh cac section ro: thong tin khach, film, dich vu, giao nhan, tong ket.
- Tong ket don nen sticky/ben phai neu desktop, hoac cuoi section neu mobile-like.
- Xu ly logic checkbox "Khong" voi dich vu cong them de tranh chon mau thuan.

### Uu tien P2 - `DonGuiFilm.ui`
- Thiet ke lai thanh master-detail ro: list don ben trai, detail/status timeline ben phai.
- Them visual status chips cho don.
- Chuan hoa voi `KhachHang.ui`.

### Uu tien P2 - `admin.ui`
- Giam emoji trong sidebar neu can tinh nhat quan.
- KPI nen lay style dashboard nghiep vu gon.
- Page quan ly service/subservice/voucher can table + detail form ro hon.

## 8) Nhung thu tuyet doi khong duoc doi khi redesign

Khong doi cac objectName da duoc Python dung:
- Login: `txt_kh_phone_login`, `txt_kh_password_login`, `btn_kh_login`, `btn_goto_register`, `checkbox_nv_login`, `lbl_logo`.
- Register: `txt_kh_name`, `txt_kh_phone`, `txt_kh_email`, `txt_kh_password`, `txt_kh_password_confirm`, `btnRegister`, `btnLogin`, `radbut_policy`.
- Staff navigation/pages: `lblEmployee`, `btnReceive`, `btnOrders`, `btnProcess`, `btnDelivery`, `btnLogout`, `stackedWidget`, `pageReceive`, `pageMyOrders`, `pageProcess`, `pageDelivery`.
- Staff receive: `txtPhoneSearch`, `btnFindCustomer`, `lblCustomerSearchStatus`, `lblCustomerFullName`, `lblPhoneValue`, `lblVoucherValue`, `lblStatusValue`, `lblDeliveryValue`, `lblAddressValue`, `lblReceiveDateValue`, `tableWidget`, `tableFilm`, `lblSubTotalValue`, `lblDiscountValue`, `lblGrandTotalValue`, `btnAddFilm`, `btnAdjust`, `btnDelete`, `btnReceiveOrder`, `btnPrintBarcode`, `pushButton_2`.
- Staff orders: `txtSearchOrder`, `txtSearchPhone`, `comboBox`, `dateFrom`, `dateTo`, `btnSearch`, `btnRefresh`, `tableOrders`, `lblOrderCount`.
- Staff process: `txtSearchFilm`, `btnSearchFilm`, `btnRefresh_2`, `cboStatusFilter`, `tableQueue`, `txtOrderID`, `txtBarcode`, `txtCUstomer`, `cbOrderStatus`, `txtReceiveDate`, `txtProcessDate`, `txtFilm`, `txtFilmType`, `txtService`, `txtSubService`, `txtDriveLink`, `txtTechnician`, `txtNote`, `cbProcessStatus`, `btnUpdate`, `btnFinishProcess`.
- Staff delivery: `txtSearchOrders`, `btnSearchOrder`, `btnRefreshOrder`, `tableDeliveryOrder`, `txtOrderIDValue`, `txtCusNameValue`, `txtCusPhone`, `txtReceiveDateValue`, `txtTotalValue`, `txtDriveLinkValue`, `btnUpdate_3`, `cbPayment`, `rdbUnpaid`, `rdbPaid`, `lblPayStatus`, `btnFinishDelivery`, `btnSave`.
- Customer current controller: `scrollArea`, `centralwidget`.

Khong doi widget class cua cac objectName tren neu code chua duoc cap nhat.

Khong doi text status combo neu khong cap nhat code:
- Order status official: `Đã tiếp nhận`, `Đang xử lý`, `Chờ bàn giao`, `Đã giao ảnh`.
- Film status official: `Chờ tráng`, `Đang tráng`, `Đang scan`, `Hoàn thành`.
- Payment status official: `Chưa thanh toán`, `Đã thanh toán`.

Khong xoa signal source widgets:
- Cac button/search/table selection/radio dang duoc `.connect(...)` trong controller.

## 9) De xuat cach sua UI an toan

### Cach an toan nhat: stylesheet truoc, layout sau
1. Tao mot stylesheet chung trong Python hoac file `.qss` rieng, ap dung vao `QApplication`.
2. Chuan hoa mau, font, input, button, table, groupbox bang selector class/widget/objectName.
3. Giu nguyen `.ui` truoc, test luong login/staff/customer/admin.
4. Sau khi style on dinh moi chinh layout `.ui`.

### Neu chinh `.ui` truc tiep
1. Backup file `.ui` truoc khi chinh.
2. Khong doi objectName.
3. Khong doi widget class cua objectName Python dang dung.
4. Chi doi text, sizePolicy, spacing, margin, stylesheet, alignment truoc.
5. Sau moi dot chinh, chay:
   - Parse XML file `.ui`.
   - Import controller Python.
   - Mo app va test flow lien quan.

### Quy trinh test sau redesign
- Login customer/staff/admin.
- Register customer.
- Staff: tiep nhan don, them film, tao don, loc don, cap nhat film, ban giao.
- Customer: mo man gui film, scroll/resize.
- Admin: mo dashboard admin.

## Ket luan

Project da co bo UI tuong doi day du cho lab film, nhung dang o trang thai prototype ket hop voi controller JSON test. Rủi ro lon nhat khi redesign la doi objectName/widget class lam code PyQt6 hong runtime. Huong nen lam la giu nguyen objectName, dong bo style bang stylesheet truoc, sau do moi can thiep layout tung man theo uu tien: `staff.ui`, `login/register`, `KhachHang.ui`, `DonGuiFilm.ui`, `admin.ui`.
