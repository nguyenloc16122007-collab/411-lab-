import json
import pyodbc
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "db_test"

# Cấu hình kết nối Windows Authentication khớp với Server của bạn
SQL_CONN_STR = (
    r"DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=DESKTOP-6VJE586\SQLEXPRESS;"
    r"DATABASE=411plus;"
    r"Trusted_Connection=yes;"
)

# Tự động kiểm tra và chuyển đổi Driver dự phòng nếu máy chưa cài Driver 17
try:
    conn = pyodbc.connect(SQL_CONN_STR)
except pyodbc.Error as e:
    if "IM002" in str(e):
        print("⚠️ Không tìm thấy ODBC Driver 17. Tự động chuyển sang Driver mặc định {SQL Server}...")
        SQL_CONN_STR = (
            r"DRIVER={SQL Server};"
            r"SERVER=DESKTOP-6VJE586\SQLEXPRESS;"
            r"DATABASE=411plus;"
            r"Trusted_Connection=yes;"
        )
        conn = pyodbc.connect(SQL_CONN_STR)
    else:
        raise e


def read_json(path: Path):
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def clean_val(val):
    """Chuyển chuỗi rỗng thành None (để lưu vào SQL là NULL)"""
    if val is None or str(val).strip() == "":
        return None
    return str(val)


def clean_date_created(val):
    """Tự động điền ngày hiện tại nếu ngày tạo đơn trong JSON bị thiếu hoặc rỗng"""
    if val is None or str(val).strip() == "":
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return str(val)


def migrate():
    cursor = conn.cursor()
    print("🚀 Bắt đầu quá trình nạp dữ liệu cũ từ JSON vào SQL Server...")

    try:
        # 1. NẠP BẢNG KHÁCH HÀNG
        customers = read_json(DB_DIR / "customers.json")
        print(f"- Đang nạp {len(customers)} khách hàng...")
        for c in customers:
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM KHACH_HANG WHERE MaKH = ?)
                INSERT INTO KHACH_HANG (MaKH, HoTen, SoDienThoai, Email, MatKhau, DiaChi) 
                VALUES (?, ?, ?, ?, ?, ?)
            """, c['MaKH'], c['MaKH'], c['HoTen'], c['SoDienThoai'], clean_val(c.get('Email')), c['MatKhau'],
                           clean_val(c.get('DiaChi')))

        # 2. NẠP BẢNG NHÂN VIÊN
        staffs = read_json(DB_DIR / "staffs.json")
        print(f"- Đang nạp {len(staffs)} nhân viên...")
        for s in staffs:
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM NHAN_VIEN WHERE MaNV = ?)
                INSERT INTO NHAN_VIEN (MaNV, TenNV, ChucVu, TenDangNhap, MatKhau) 
                VALUES (?, ?, ?, ?, ?)
            """, s['MaNV'], s['MaNV'], s['TenNV'], s['ChucVu'], s['TenDangNhap'], s['MatKhau'])

        # 3. NẠP BẢNG DỊCH VỤ
        services = read_json(DB_DIR / "dich_vu.json")
        print(f"- Đang nạp {len(services)} dịch vụ gốc...")
        for s in services:
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM DICH_VU WHERE MaDV = ?)
                INSERT INTO DICH_VU (MaDV, TenDV, LoaiHoaChat, KhoFilm, GiaGoc) 
                VALUES (?, ?, ?, ?, ?)
            """, s['MaDV'], s['MaDV'], s['TenDV'], s['LoaiHoaChat'], s['KhoFilm'], s['GiaGoc'])

        # 4. NẠP BẢNG DỊCH VỤ CỘNG THÊM
        extra_services = read_json(DB_DIR / "dich_vu_cong_them.json")
        print(f"- Đang nạp {len(extra_services)} dịch vụ cộng thêm...")
        for es in extra_services:
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM DICH_VU_CONG_THEM WHERE MaDVCT = ?)
                INSERT INTO DICH_VU_CONG_THEM (MaDVCT, TenDVCT, GiaCongThem) 
                VALUES (?, ?, ?)
            """, es['MaDVCT'], es['MaDVCT'], es['TenDVCT'], es['GiaCongThem'])

        # 5. NẠP BẢNG VOUCHER
        vouchers = read_json(DB_DIR / "voucher.json")
        print(f"- Đang nạp {len(vouchers)} mã giảm giá Voucher...")
        for v in vouchers:
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM VOUCHER WHERE MaVoucher = ?)
                INSERT INTO VOUCHER (MaVoucher, TenVoucher, LoaiGiamGia, GiaTriGiam, NgayBatDau, NgayKetThuc, SoLuongDaSuDung, SoLuongSuDungToiDa) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, v['MaVoucher'], v['MaVoucher'], v['TenVoucher'], v['LoaiGiamGia'], v['GiaTriGiam'],
                           clean_val(v.get('NgayBatDau')), clean_val(v.get('NgayKetThuc')), v.get('SoLuongDaSuDung', 0),
                           v.get('SoLuongSuDungToiDa', 0))

        # 6. NẠP BẢNG ĐƠN HÀNG
        orders = read_json(DB_DIR / "don_hang.json")
        print(f"- Đang nạp {len(orders)} đơn hàng...")
        for o in orders:
            ngay_tao = clean_date_created(o.get('NgayTaoDon'))
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM DON_HANG WHERE MaDH = ?)
                INSERT INTO DON_HANG (MaDH, MaKH, MaNV, HinhThucGuiFilm, NgayTaoDon, NgayNhan, NgayHoanThanh, MaVoucher, TongTien, TrangThaiThanhToan, HinhThucThanhToan, LinkThuMucHinhAnh, TrangThaiDH, GhiChu)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                           o['MaDH'], o['MaDH'], o['MaKH'], clean_val(o.get('MaNV')), o['HinhThucGuiFilm'],
                           ngay_tao, clean_val(o.get('NgayNhan')), clean_val(o.get('NgayHoanThanh')),
                           clean_val(o.get('MaVoucher')), o['TongTien'], o['TrangThaiThanhToan'],
                           clean_val(o.get('HinhThucThanhToan')), clean_val(o.get('LinkThuMucHinhAnh')),
                           o['TrangThaiDH'], clean_val(o.get('GhiChu'))
                           )

        # 7. NẠP BẢNG CHI TIẾT FILM (Bổ sung kiểm tra hộ chiếu khóa ngoại)
        films = read_json(DB_DIR / "chi_tiet_film.json")
        print(f"- Đang kiểm tra và nạp {len(films)} chi tiết cuộn film...")

        skipped_count = 0
        inserted_count = 0

        for f in films:
            # Bước quan trọng nhất: Kiểm tra xem MaDH và MaDV của cuộn film này thực sự có tồn tại trong SQL hay không
            cursor.execute("SELECT 1 FROM DON_HANG WHERE MaDH = ?", f['MaDH'])
            order_exists = cursor.fetchone()

            cursor.execute("SELECT 1 FROM DICH_VU WHERE MaDV = ?", f['MaDV'])
            service_exists = cursor.fetchone()

            if not order_exists or not service_exists:
                # Nếu không tìm thấy Đơn hàng hoặc Dịch vụ tương ứng, bỏ qua để tránh sập app
                skipped_count += 1
                continue

            # Nếu hợp lệ, tiến hành nạp vào database
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM CHI_TIET_FILM WHERE MaChiTietFilm = ?)
                INSERT INTO CHI_TIET_FILM (MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm, MaVachRoll, PhuThu, ThanhTien, TrangThaiXuLy, LinkAnhChiTiet, NhanAmBan)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                           f['MaChiTietFilm'], f['MaChiTietFilm'], f['MaDH'], f['MaDV'], f['TenFilm'], f['KieuFilm'],
                           f['MaVachRoll'], f.get('PhuThu', 0), f['ThanhTien'], f['TrangThaiXuLy'],
                           clean_val(f.get('LinkAnhChiTiet')), 1 if f.get('NhanAmBan') else 0
                           )
            inserted_count += 1

        conn.commit()
        print(f"✅ Đã nạp thành công {inserted_count} cuộn film hợp lệ.")
        if skipped_count > 0:
            print(
                f"⚠️ Đã tự động bỏ qua {skipped_count} cuộn film lỗi (không tìm thấy Đơn hàng/Dịch vụ tương ứng trong hệ thống).")

        print("🎉 [THÀNH CÔNG RỰC RỠ]: Toàn bộ dữ liệu sạch đã được nạp gọn gàng vào SQL Server!")
    except Exception as ex:
        conn.rollback()
        print(f"❌ [LỖI MIGRATION]: {ex}")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    migrate()