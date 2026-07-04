# QA Review Report - He thong quan ly lab film

Ngay review: 2026-07-04

Pham vi: review/test tinh va smoke test offscreen cho project PyQt6 quan ly dich vu trang va scan film. Khong sua code, khong doi objectName, khong thay doi JSON.

## A. Tong quan

- App khong co loi import/load UI nghiem trong: AST OK 8 file, XML OK 6 file, import OK toan bo.
- Smoke test offscreen tao duoc: `LoginWindow`, `RegisterWindow`, `StaffWindow`, `KhachHangWindow`, `DonGuiFilmWindow`, `AdminWindow`.
- Uoc luong he thong chay duoc khoang 65-70% theo nghiep vu lab film.
- Luong on nhat: Admin xem du lieu, CRUD danh muc/nhan su co ban, Staff xem/tao/cap nhat don, Customer tao don online.
- Luong rui ro nhieu nhat: luu JSON qua `data_store.save_orders()`, tinh tien/discount/DV cong them, phan quyen nhan vien/admin, ban giao am ban.
- Khong thay loi lam app khong chay, nhung co loi sai/mat du lieu nghiep vu khi luu lai don.

## B. Bang chuc nang

| Nhom | Chuc nang | Trang thai | File lien quan | Mo ta | Uu tien |
|---|---|---:|---|---|---|
| Login | Dang nhap customer/staff/admin | OK mot phan | `login_window.py` | Chay duoc, nhung staff/admin con plain password | High |
| Phan quyen | Route theo role | OK mot phan | `login_window.py` | Staff khong vao admin qua UI login, nhung `AdminWindow` khong tu guard role | Medium |
| Customer | Tao don online | OK mot phan | `KhachHang_window.py` | Tao don `Cho tiep nhan`, co voucher, nhieu cuon | High |
| Customer | Don gui film cua toi | OK | `DonGuiFilm_window.py` | Load duoc don theo customer | Medium |
| Staff | Tiep nhan online | OK | `staff_window.py` | Chi hien don `Cho tiep nhan` chua co staff | Medium |
| Staff | Tao don tai quay | OK mot phan | `staff_window.py` | Tao duoc don + cuon, nhung chua co voucher/phu thu ro | Medium |
| Staff | Xu ly film | OK mot phan | `staff_window.py` | Cap nhat trang thai, tu hoan thanh don; chua chan sai thu tu | High |
| Staff | Ban giao/thanh toan | Loi mot phan | `staff_window.py`, `data_store.py` | `delivered_at` set trong code nhung khong luu JSON | High |
| Admin | HR CRUD | OK mot phan | `admin_window.py` | Co them/sua/xoa/lock, filter mapping on | Medium |
| Admin | Customer CRUD | Thieu | `admin_window.py`, `ui/admin.ui` | Chua co trang CRUD khach hang | Medium |
| Admin | Service/Extra/Voucher CRUD | OK mot phan | `admin_window.py` | Co CRUD, nhung lien ket DVCT-cuon chua co schema rieng | High |
| Excel | Xuat bao cao | OK mot phan | `admin_window.py` | Co openpyxl, nhung report phu thuoc du lieu da mat discount/extras | Medium |
| JSON | Schema/lien ket | Loi mot phan | `data_store.py`, `db_test/*.json` | Khong trung ID, khong mo coi; nhung mat field khi save | Critical |
| UI/UX | Load UI, sidebar/table | OK | `ui/*.ui`, controllers | Smoke test OK; offscreen co warning font Qt | Low |

## C. Danh sach loi chi tiet

### BUG-001 - Critical

- File lien quan: `data_store.py`
- Vi tri/ham: `save_orders()`
- Cach tai hien: tao don online co voucher/DV cong them/ghi chu/hinh thuc nhan am ban, sau do goi `data_store.save_orders(data_store.load_orders())`.
- Nguyen nhan co kha nang cao: `save_orders()` chi ghi `don_hang.json` va `chi_tiet_film.json` voi field co ban; bo mat `discount`, `note`, `delivered_at`, `negative_delivery_type`, `extra_service_ids`, `extra_service_names`.
- Huong sua de xuat: mo rong schema JSON hoac them file lien ket `CHI_TIET_DV_CONG_THEM`, nhung van giu JSON hien tai.

### BUG-002 - High

- File lien quan: `login_window.py`, `data_store.py`
- Vi tri/ham: `handle_login()`, `staff_to_account()`
- Cach tai hien: dang nhap `tiepnhan01 / tn@001`.
- Nguyen nhan co kha nang cao: staff/admin dung `MatKhau` plain text; login chap nhan ca hash va plain password.
- Huong sua de xuat: migrate staff password sang hash, van ho tro fallback tam trong giai doan chuyen doi.

### BUG-003 - High

- File lien quan: `staff_window.py`, `data_store.py`
- Vi tri/ham: `finish_delivery_order()`, `save_orders()`
- Cach tai hien: hoan tat ban giao; code set `order["delivered_at"]`, nhung JSON khong co field luu tuong ung.
- Nguyen nhan co kha nang cao: `save_orders()` khong map `delivered_at`.
- Huong sua de xuat: them field ngay ban giao vao JSON, vi du `NgayBanGiao`.

### BUG-004 - High

- File lien quan: `staff_window.py`
- Vi tri/ham: `update_current_film()`
- Cach tai hien: chon cuon dang `Cho trang`, doi thang sang `Hoan thanh`.
- Nguyen nhan co kha nang cao: combo status cho phep moi trang thai, khong validate chuoi `Cho trang -> Dang trang -> Dang scan -> Hoan thanh`.
- Huong sua de xuat: them validate transition hoac xac nhan override.

### BUG-005 - High

- File lien quan: `db_test/don_hang.json`, `db_test/chi_tiet_film.json`
- Cach tai hien: audit JSON.
- Ket qua: 23/32 don co `TongTien` khac tong `ThanhTien` cac cuon. Nhieu truong hop co voucher/huy nen co the hop ly, nhung JSON khong luu `GiamGia` ro rang.
- Huong sua de xuat: them field `GiamGia`/`TongTruocGiam` hoac chuan hoa cach tinh.

### BUG-006 - Medium

- File lien quan: `KhachHang_window.py`
- Vi tri/ham: `create_order()`
- Cach tai hien: chon gui/nhan am ban noi thanh/tinh khac nhung de trong dia chi.
- Nguyen nhan co kha nang cao: chi bat buoc ho ten + SDT, chua bat buoc dia chi khi ship/nhan am ban tai nha.
- Huong sua de xuat: validate `lineEditDiaChi` theo radio giao/nhan.

### BUG-007 - Medium

- File lien quan: `staff_window.py`
- Vi tri/ham: `print_barcode_placeholder()`
- Cach tai hien: bam "Xem ma vach tam".
- Nguyen nhan co kha nang cao: chi popup text, chua in/preview barcode that.
- Huong sua de xuat: tao dialog preview/print barcode hoac xuat PDF/anh.

### BUG-008 - Medium

- File lien quan: `admin_window.py`, `ui/admin.ui`
- Khu vuc: Admin features
- Cach tai hien: tim chuc nang CRUD khach hang/quan ly don toan he thong rieng.
- Nguyen nhan co kha nang cao: Admin hien co dashboard/HR/service/DVCT/voucher, chua co module khach hang va don hang day du.
- Huong sua de xuat: them page khach hang, page don hang hoac mo rong dashboard order table.

### BUG-009 - Medium

- File lien quan: `db_test/don_hang.json`
- Cach tai hien: audit ngay voi current date `2026-07-04`.
- Ket qua: nhieu don co `NgayNhan` tuong lai nhu `2026-07-23`, `2026-07-31`.
- Nguyen nhan co kha nang cao: du lieu test sinh sai thoi gian.
- Huong sua de xuat: chinh seed data hoac danh dau ro la du lieu gia lap tuong lai.

### BUG-010 - Low

- Moi truong test: Qt offscreen
- Ket qua: `QFontDatabase: Cannot find font directory...`
- Nguyen nhan co kha nang cao: moi truong PyQt6/offscreen thieu font dir.
- Huong sua de xuat: khong phai loi app chinh; chi can luu y khi dong goi.

## D. Danh sach chuc nang con thieu

| Chuc nang | Vai tro bi anh huong | File nen them/sua | ObjectName lien quan neu co | Do kho |
|---|---|---|---|---|
| CRUD khach hang trong Admin | Admin | `admin_window.py`, `ui/admin.ui` | chua co page/table ro | Vua |
| Quan ly don hang toan he thong | Admin | `admin_window.py`, `ui/admin.ui` | `table_recent_orders` hien chi dashboard | Vua |
| Schema DV cong them theo tung cuon | Staff/Customer/Admin | `data_store.py`, JSON moi hoac field moi | khong phu thuoc UI | Kho |
| Luu ngay ban giao | Staff | `data_store.py`, `staff_window.py` | `btnFinishDelivery` | De |
| Validate trang thai film theo thu tu | Staff/KTV | `staff_window.py` | `cbProcessStatus` | Vua |
| Bat buoc dia chi khi ship | Customer/Staff | `KhachHang_window.py`, `staff_window.py` | `lineEditDiaChi`, radio ship | De |
| Barcode that | Staff | `staff_window.py` | `btnPrintBarcode` | Vua |
| Bao cao doanh thu theo thoi gian | Admin | `admin_window.py` | `btn_export_excel` | Vua |

## E. Checklist test thu cong

Tai khoan goi y:

- Customer: `0901234501 / 123456` hoac `minhanh01@gmail.com / 123456`
- Staff: `tiepnhan01 / tn@001`
- Admin: `quantri01` va mat khau trong `db_test/staffs.json`

Checklist:

- Login customer -> mo man khach -> them 2 cuon -> ap voucher `VC001` -> gui film. Ky vong: don moi `Cho tiep nhan`, chua co staff.
- Login staff `tiepnhan01` -> bang "Don hang cho tiep nhan" -> double click don online -> xac nhan. Ky vong: don bien khoi bang cho, vao "Don hang cua toi" va "Xu ly Film".
- Staff cap nhat tung film: `Cho trang -> Dang trang -> Dang scan -> Hoan thanh`, nhap link. Ky vong: khi tat ca film hoan thanh, don thanh `Da hoan thanh`.
- Staff ban giao: chon don hoan thanh -> nhap link tong -> chon thanh toan -> hoan tat. Ky vong hien tai: UI bao thanh cong; can kiem tra JSON vi `delivered_at` chua duoc luu.
- Admin -> Quan ly nhan su -> filter role -> chon dong -> sua/xoa. Ky vong: dung row sau filter.
- Admin -> Quan ly dich vu/DVCT/Voucher -> them/sua/xoa voi gia am. Ky vong: gia am bi chan.
- Admin -> Xuat Excel. Ky vong: tao du sheet, nhung can kiem tra tong tien vi discount chua luu ro.

## F. Goi y thu tu sua

1. `data_store.save_orders()` lam mat field nghiep vu: extras, discount, note, delivered_at, negative delivery.
2. Migrate mat khau staff/admin sang hash.
3. Validate phan quyen/status account inactive trong login va/hoac AdminWindow.
4. Chuan hoa tinh tien: `TongTien`, discount, voucher, tong cuon.
5. Validate trang thai film theo chuoi nghiep vu.
6. Luu ban giao/thanh toan/am ban day du.
7. Bo sung Admin CRUD khach hang + quan ly don hang.
8. Hoan thien barcode/print.
9. Don du lieu test tuong lai va trang thai `Da huy`.
10. Polish UI con lai sau khi nghiep vu on.

## G. Goi y commit message

- `Fix critical JSON persistence and authentication risks`
- `Complete order, film roll, pricing, and delivery workflow validation`
- `Polish admin and staff UX with full management coverage`

## Lenh da chay

- AST check: `main.py`, `login_window.py`, `register_window.py`, `staff_window.py`, `KhachHang_window.py`, `DonGuiFilm_window.py`, `admin_window.py`, `data_store.py`
- XML parse: tat ca file `.ui` trong `ui/`
- Import check: tat ca controller chinh
- Smoke test Qt offscreen: tao du 6 window chinh
- JSON audit: dem record, check trung ID/barcode, check lien ket mo coi, check trang thai, check tong tien

