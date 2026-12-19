# 411 LAB | Quản lý tráng và scan phim

Ứng dụng desktop giúp một lab ảnh theo dõi từng cuộn phim từ lúc nhận đơn đến khi giao ảnh. Khách hàng có thể gửi nhiều cuộn trong cùng một đơn, chọn dịch vụ riêng cho từng cuộn và thanh toán theo đơn.

**Đồ án nhóm** · Python · PyQt6 · SQL Server · pyodbc

[Quy trình](#quy-trình-xử-lý) · [Dữ liệu](#mô-hình-dữ-liệu) · [Cài đặt](#cài-đặt) · [Hướng dẫn chi tiết](HUONGDANCAIDAT.txt)

## Bài toán vận hành

Một khách gửi hai cuộn phim. Cuộn thứ nhất đã scan xong, cuộn thứ hai còn đang tráng. Nhân viên cần biết cuộn nào còn việc phải làm, khi nào có thể giao cả đơn và khoản tiền nào được tính vào doanh thu.

411 LAB theo dõi tiến độ **từng cuộn**, còn trạng thái thanh toán và bàn giao thuộc về **đơn hàng**. Nhờ đó, nhân viên có thể cập nhật một cuộn mà vẫn giữ đơn ở trạng thái đang xử lý.

| Vai trò | Thao tác chính | Mã nguồn |
| --- | --- | --- |
| Khách hàng | Tạo đơn gửi phim, chọn dịch vụ cho từng cuộn | [KhachHang_window.py](KhachHang_window.py) |
| Nhân viên | Tiếp nhận đơn, cập nhật tiến độ, ghi nhận thanh toán và bàn giao ảnh | [staff_window.py](staff_window.py) |
| Quản trị viên | Quản lý khách hàng, nhân viên, dịch vụ, voucher và theo dõi doanh thu | [admin_window.py](admin_window.py) |

## Quy trình xử lý

Mỗi cuộn đi qua bốn trạng thái theo thứ tự **Chờ tráng → Đang tráng → Đang scan → Hoàn thành**.

```mermaid
flowchart TD
    A["Chờ tiếp nhận"] -->|Nhân viên nhận đơn| B["Đang xử lý"]
    B --> C["Cập nhật trạng thái từng cuộn"]
    C --> D{"Mọi cuộn đã hoàn thành?"}
    D -->|Chưa| C
    D -->|Rồi| E["Đã hoàn thành"]
    E --> F{"Có nguồn ảnh và đã thanh toán?"}
    F -->|Chưa| G["Bổ sung ảnh hoặc cập nhật thanh toán"]
    G --> F
    F -->|Có| H["Nhân viên xác nhận đã gửi ảnh"]
    H --> I["Đã lưu kho"]
```

**Đã hoàn thành** nghĩa là lab đã xử lý xong phim. Để bàn giao, nhân viên phải chọn thư mục ảnh hoặc nhập liên kết, kiểm tra thanh toán và xác nhận đã gửi ảnh cho khách.

### Tình huống kiểm thử

| Tình huống | Kết quả mong đợi |
| --- | --- |
| Một trong hai cuộn vẫn đang scan | Đơn vẫn ở trạng thái Đang xử lý |
| Tất cả cuộn đã hoàn thành, có liên kết ảnh nhưng chưa thanh toán | Ứng dụng yêu cầu xác nhận thanh toán trước khi bàn giao |
| Đã thanh toán nhưng chưa chọn thư mục hoặc nhập liên kết ảnh | Ứng dụng yêu cầu bổ sung nguồn ảnh |
| Đủ điều kiện và nhân viên xác nhận đã giao ảnh | Đơn chuyển sang Đã lưu kho |
| Đơn đã hủy nhưng vẫn có dấu hiệu đã thanh toán | Đơn được loại khỏi doanh thu đã thu |

## Mô hình dữ liệu

Sơ đồ rút gọn thể hiện 8 bảng và 7 quan hệ khóa ngoại trong [kịch bản SQL](HUONGDANCAIDAT.txt). Nhãn trên mỗi đường nối là tên cột khóa ngoại ở bảng phía bên phải của quan hệ.

```mermaid
erDiagram
    KHACH_HANG ||--o{ DON_HANG : MaKH
    NHAN_VIEN |o--o{ DON_HANG : MaNV
    VOUCHER |o--o{ DON_HANG : MaVoucher
    DON_HANG ||--o{ CHI_TIET_FILM : MaDH
    DICH_VU ||--o{ CHI_TIET_FILM : MaDV
    CHI_TIET_FILM ||--o{ CHI_TIET_DV_CONG_THEM : MaChiTietFilm
    DICH_VU_CONG_THEM ||--o{ CHI_TIET_DV_CONG_THEM : MaDVCT
```

- Một đơn luôn gắn với một khách hàng. Đơn mới có thể chưa có nhân viên tiếp nhận hoặc không dùng voucher.
- Mỗi cuộn có một dịch vụ chính. Bảng `CHI_TIET_DV_CONG_THEM` liên kết cuộn phim với các dịch vụ bổ sung.
- Hàm `paid_revenue` trong [admin_window.py](admin_window.py) cộng `TongTien` của các đơn **đã thanh toán** và **chưa bị hủy**. Khi phân tích theo dịch vụ, cần tránh cộng lặp tổng tiền nếu một đơn xuất hiện trên nhiều dòng sau khi nối bảng.

## Đóng góp của Nguyễn Bá Nguyên Lộc

Trong đồ án nhóm, [@nguyenloc16122007-collab](https://github.com/nguyenloc16122007-collab) cập nhật luồng xử lý đơn hàng và cách hiển thị chi tiết đơn. Phần trình bày tập trung vào tiến độ xử lý từng cuộn và điều kiện bàn giao ảnh cho khách.

[Xem lịch sử đóng góp](https://github.com/nguyenloc16122007-collab/411-lab-/commits/main/?author=nguyenloc16122007-collab)

## Cài đặt

Môi trường tham khảo trên Windows gồm Python 3.10 trở lên, SQL Server 2019 trở lên, SQL Server Management Studio (SSMS) và ODBC Driver 17 for SQL Server.

### 1. Tải mã nguồn và cài thư viện

Chạy trong PowerShell tại thư mục muốn lưu dự án.

```powershell
git clone https://github.com/nguyenloc16122007-collab/411-lab-.git
cd 411-lab-
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Khởi tạo cơ sở dữ liệu

1. Mở SSMS và kết nối với SQL Server cục bộ. Dùng cơ sở dữ liệu thử nghiệm mới để tránh ảnh hưởng đến dữ liệu hiện có.
2. Làm theo [HUONGDANCAIDAT.txt](HUONGDANCAIDAT.txt) để tạo `411plusLAB`, chọn đúng database và chạy phần tạo bảng theo thứ tự trong tài liệu.
3. Trong [db_config.py](db_config.py), đổi `SERVER` thành tên máy chủ SQL Server của bạn. Kiểm tra `DATABASE` và `DRIVER` khớp với cấu hình đã cài. Giữ thông tin đăng nhập riêng trên máy.

### 3. Chạy ứng dụng

```powershell
.\.venv\Scripts\python.exe main.py
```

Nếu gặp lỗi kết nối, kiểm tra tên instance trong SSMS, trạng thái dịch vụ SQL Server và phiên bản ODBC Driver. Phần truy xuất dữ liệu nằm trong [data_store.py](data_store.py).
