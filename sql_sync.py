import pyodbc
from datetime import datetime

# Cấu hình kết nối Windows Authentication khớp với Server của bạn
SQL_CONN_STR = (
    r"DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=DESKTOP-6VJE586\SQLEXPRESS;"
    r"DATABASE=411plus;"
    r"Trusted_Connection=yes;"
)


def get_sql_connection():
    """Tự động kết nối SQL Server với cơ chế Driver dự phòng"""
    try:
        return pyodbc.connect(SQL_CONN_STR)
    except pyodbc.Error as e:
        if "IM002" in str(e):
            fallback_str = (
                r"DRIVER={SQL Server};"
                r"SERVER=DESKTOP-6VJE586\SQLEXPRESS;"
                r"DATABASE=411plus;"
                r"Trusted_Connection=yes;"
            )
            return pyodbc.connect(fallback_str)
        raise e


def clean_val(val):
    """Chuyển chuỗi rỗng thành None để đẩy vào SQL thành NULL"""
    if val is None or str(val).strip() == "":
        return None
    return str(val)


def sync_new_customer(c):
    """Đồng bộ 1 khách hàng mới sang SQL"""
    try:
        conn = get_sql_connection()
        cursor = conn.cursor()
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM KHACH_HANG WHERE MaKH = ?)
            INSERT INTO KHACH_HANG (MaKH, HoTen, SoDienThoai, Email, MatKhau, DiaChi) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, c['MaKH'], c['MaKH'], c['HoTen'], c['SoDienThoai'], clean_val(c.get('Email')), c['MatKhau'],
                       clean_val(c.get('DiaChi')))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Khách Hàng: {e}")


def sync_new_staff(s):
    """Đồng bộ 1 nhân viên mới sang SQL"""
    try:
        conn = get_sql_connection()
        cursor = conn.cursor()
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM NHAN_VIEN WHERE MaNV = ?)
            INSERT INTO NHAN_VIEN (MaNV, TenNV, ChucVu, TenDangNhap, MatKhau) 
            VALUES (?, ?, ?, ?, ?)
        """, s['MaNV'], s['MaNV'], s['TenNV'], s['ChucVu'], s['TenDangNhap'], s['MatKhau'])
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Nhân Viên: {e}")


def sync_orders_and_films(raw_orders, raw_films):
    """Đồng bộ danh sách đơn hàng và cuộn phim mới sang SQL"""
    try:
        conn = get_sql_connection()
        cursor = conn.cursor()

        # Đồng bộ các Đơn hàng chưa có trong SQL
        for o in raw_orders:
            cursor.execute("SELECT 1 FROM DON_HANG WHERE MaDH = ?", o['MaDH'])
            if not cursor.fetchone():
                ngay_tao = clean_val(o.get('NgayTaoDon'))
                if not ngay_tao:
                    ngay_tao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                cursor.execute("""
                    INSERT INTO DON_HANG (MaDH, MaKH, MaNV, HinhThucGuiFilm, NgayTaoDon, NgayNhan, NgayHoanThanh, MaVoucher, TongTien, TrangThaiThanhToan, HinhThucThanhToan, LinkThuMucHinhAnh, TrangThaiDH, GhiChu)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                               o['MaDH'], o['MaKH'], clean_val(o.get('MaNV')), o['HinhThucGuiFilm'],
                               ngay_tao, clean_val(o.get('NgayNhan')), clean_val(o.get('NgayHoanThanh')),
                               clean_val(o.get('MaVoucher')), o['TongTien'], o['TrangThaiThanhToan'],
                               clean_val(o.get('HinhThucThanhToan')), clean_val(o.get('LinkThuMucHinhAnh')),
                               o['TrangThaiDH'], clean_val(o.get('GhiChu'))
                               )

        # Đồng bộ các Chi tiết cuộn Film chưa có trong SQL
        for f in raw_films:
            cursor.execute("SELECT 1 FROM CHI_TIET_FILM WHERE MaChiTietFilm = ?", f['MaChiTietFilm'])
            if not cursor.fetchone():
                # Kiểm tra ràng buộc khóa ngoại trước khi chèn để bảo vệ hệ thống không bị crash
                cursor.execute("SELECT 1 FROM DON_HANG WHERE MaDH = ?", f['MaDH'])
                order_exists = cursor.fetchone()
                cursor.execute("SELECT 1 FROM DICH_VU WHERE MaDV = ?", f['MaDV'])
                service_exists = cursor.fetchone()

                if order_exists and service_exists:
                    cursor.execute("""
                        INSERT INTO CHI_TIET_FILM (MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm, MaVachRoll, PhuThu, ThanhTien, TrangThaiXuLy, LinkAnhChiTiet, NhanAmBan)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                                   f['MaChiTietFilm'], f['MaDH'], f['MaDV'], f['TenFilm'], f['KieuFilm'],
                                   f['MaVachRoll'], f.get('PhuThu', 0), f['ThanhTien'], f['TrangThaiXuLy'],
                                   clean_val(f.get('LinkAnhChiTiet')), 1 if f.get('NhanAmBan') else 0
                                   )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Đơn Hàng/Film: {e}")
def sync_new_service(s):
    """Đồng bộ 1 dịch vụ gốc mới sang SQL"""
    try:
        conn = get_sql_connection()
        cursor = conn.cursor()
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM DICH_VU WHERE MaDV = ?)
            INSERT INTO DICH_VU (MaDV, TenDV, LoaiHoaChat, KhoFilm, GiaGoc) 
            VALUES (?, ?, ?, ?, ?)
        """, s['MaDV'], s['MaDV'], s['TenDV'], s['LoaiHoaChat'], s['KhoFilm'], s['GiaGoc'])
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Dịch Vụ Gốc: {e}")

def sync_new_extra_service(es):
    """Đồng bộ 1 dịch vụ cộng thêm mới sang SQL"""
    try:
        conn = get_sql_connection()
        cursor = conn.cursor()
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM DICH_VU_CONG_THEM WHERE MaDVCT = ?)
            INSERT INTO DICH_VU_CONG_THEM (MaDVCT, TenDVCT, GiaCongThem) 
            VALUES (?, ?, ?)
        """, es['MaDVCT'], es['MaDVCT'], es['TenDVCT'], es['GiaCongThem'])
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Dịch Vụ Cộng Thêm: {e}")