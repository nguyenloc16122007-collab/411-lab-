import json
from pathlib import Path
from connectSQL.sql_config import get_connection

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "db_test"


def sync_table_from_json(json_path: Path, table_name: str, columns: list, key_column: str):
    """Đồng bộ 1 bảng từ JSON lên SQL Server"""
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"⚠️ Không tìm thấy file: {json_path}")
        return False

    if not data:
        return True

    conn = get_connection()
    if not conn:
        return False

    cursor = conn.cursor()

    try:
        # Lấy danh sách key hiện có trong SQL
        cursor.execute(f"SELECT {key_column} FROM {table_name}")
        existing_keys = {row[0] for row in cursor.fetchall()}

        # Tạo placeholders
        placeholders = ', '.join(['?' for _ in columns])
        columns_str = ', '.join(columns)

        inserted = 0
        updated = 0

        for item in data:
            values = [item.get(col) for col in columns]
            key_value = item.get(key_column)

            if key_value in existing_keys:
                # UPDATE
                set_clause = ', '.join([f"{col} = ?" for col in columns])
                cursor.execute(
                    f"UPDATE {table_name} SET {set_clause} WHERE {key_column} = ?",
                    values + [key_value]
                )
                updated += 1
            else:
                # INSERT
                cursor.execute(
                    f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders})",
                    values
                )
                inserted += 1

        conn.commit()
        print(f"✅ {table_name}: Thêm mới {inserted}, Cập nhật {updated}")
        return True

    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi đồng bộ {table_name}: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


# ==================== CÁC HÀM ĐỒNG BỘ CỤ THỂ ====================

def sync_customer(customer):
    """Đồng bộ 1 khách hàng mới lên SQL"""
    conn = get_connection()
    if not conn:
        return False

    cursor = conn.cursor()
    try:
        cursor.execute("""
            IF EXISTS (SELECT 1 FROM KHACH_HANG WHERE MaKH = ?)
                UPDATE KHACH_HANG SET HoTen=?, SoDienThoai=?, Email=?, MatKhau=?, DiaChi=?
                WHERE MaKH = ?
            ELSE
                INSERT INTO KHACH_HANG (MaKH, HoTen, SoDienThoai, Email, MatKhau, DiaChi)
                VALUES (?, ?, ?, ?, ?, ?)
        """, (
            customer.get("MaKH"), customer.get("HoTen", ""), customer.get("SoDienThoai", ""),
            customer.get("Email", ""), customer.get("MatKhau", ""), customer.get("DiaChi", ""),
            customer.get("MaKH"),
            customer.get("MaKH"), customer.get("HoTen", ""), customer.get("SoDienThoai", ""),
            customer.get("Email", ""), customer.get("MatKhau", ""), customer.get("DiaChi", "")
        ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi đồng bộ khách hàng: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def sync_staff(staff):
    """Đồng bộ 1 nhân viên mới lên SQL"""
    conn = get_connection()
    if not conn:
        return False

    cursor = conn.cursor()
    try:
        cursor.execute("""
            IF EXISTS (SELECT 1 FROM NHAN_VIEN WHERE MaNV = ?)
                UPDATE NHAN_VIEN SET TenNV=?, ChucVu=?, TenDangNhap=?, MatKhau=?
                WHERE MaNV = ?
            ELSE
                INSERT INTO NHAN_VIEN (MaNV, TenNV, ChucVu, TenDangNhap, MatKhau)
                VALUES (?, ?, ?, ?, ?)
        """, (
            staff.get("MaNV"), staff.get("TenNV", ""), staff.get("ChucVu", ""),
            staff.get("TenDangNhap", ""), staff.get("MatKhau", ""), staff.get("MaNV"),
            staff.get("MaNV"), staff.get("TenNV", ""), staff.get("ChucVu", ""),
            staff.get("TenDangNhap", ""), staff.get("MatKhau", "")
        ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi đồng bộ nhân viên: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def sync_service(service):
    """Đồng bộ 1 dịch vụ mới lên SQL"""
    conn = get_connection()
    if not conn:
        return False

    cursor = conn.cursor()
    try:
        cursor.execute("""
            IF EXISTS (SELECT 1 FROM DICH_VU WHERE MaDV = ?)
                UPDATE DICH_VU SET TenDV=?, LoaiHoaChat=?, KhoFilm=?, GiaGoc=?
                WHERE MaDV = ?
            ELSE
                INSERT INTO DICH_VU (MaDV, TenDV, LoaiHoaChat, KhoFilm, GiaGoc)
                VALUES (?, ?, ?, ?, ?)
        """, (
            service.get("MaDV"), service.get("TenDV", ""), service.get("LoaiHoaChat", ""),
            service.get("KhoFilm", ""), service.get("GiaGoc", 0), service.get("MaDV"),
            service.get("MaDV"), service.get("TenDV", ""), service.get("LoaiHoaChat", ""),
            service.get("KhoFilm", ""), service.get("GiaGoc", 0)
        ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi đồng bộ dịch vụ: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def sync_extra_service(extra_service):
    """Đồng bộ 1 dịch vụ cộng thêm mới lên SQL"""
    conn = get_connection()
    if not conn:
        return False

    cursor = conn.cursor()
    try:
        cursor.execute("""
            IF EXISTS (SELECT 1 FROM DICH_VU_CONG_THEM WHERE MaDVCT = ?)
                UPDATE DICH_VU_CONG_THEM SET TenDVCT=?, GiaCongThem=?
                WHERE MaDVCT = ?
            ELSE
                INSERT INTO DICH_VU_CONG_THEM (MaDVCT, TenDVCT, GiaCongThem)
                VALUES (?, ?, ?)
        """, (
            extra_service.get("MaDVCT"), extra_service.get("TenDVCT", ""), extra_service.get("GiaCongThem", 0),
            extra_service.get("MaDVCT"),
            extra_service.get("MaDVCT"), extra_service.get("TenDVCT", ""), extra_service.get("GiaCongThem", 0)
        ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi đồng bộ dịch vụ cộng thêm: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def sync_orders_and_films(orders, films):
    """Đồng bộ đơn hàng và film lên SQL"""
    conn = get_connection()
    if not conn:
        return False

    cursor = conn.cursor()
    try:
        # Đồng bộ đơn hàng
        for order in orders:
            cursor.execute("""
                IF EXISTS (SELECT 1 FROM DON_HANG WHERE MaDH = ?)
                    UPDATE DON_HANG SET MaKH=?, MaNV=?, HinhThucGuiFilm=?, NgayNhan=?,
                        NgayHoanThanh=?, NgayBanGiao=?, MaVoucher=?, TamTinh=?, GiamGia=?,
                        TongTien=?, TrangThaiThanhToan=?, HinhThucThanhToan=?,
                        LinkThuMucHinhAnh=?, TrangThaiDH=?
                    WHERE MaDH = ?
                ELSE
                    INSERT INTO DON_HANG (MaDH, MaKH, MaNV, HinhThucGuiFilm, NgayNhan,
                        NgayHoanThanh, NgayBanGiao, MaVoucher, TamTinh, GiamGia,
                        TongTien, TrangThaiThanhToan, HinhThucThanhToan,
                        LinkThuMucHinhAnh, TrangThaiDH)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order.get("MaKH"), order.get("MaNV"), order.get("HinhThucGuiFilm", "Gửi tại lab"),
                order.get("NgayNhan"), order.get("NgayHoanThanh"), order.get("NgayBanGiao"),
                order.get("MaVoucher"), order.get("TamTinh", 0), order.get("GiamGia", 0),
                order.get("TongTien", 0), order.get("TrangThaiThanhToan", "Chưa thanh toán"),
                order.get("HinhThucThanhToan"), order.get("LinkThuMucHinhAnh"),
                order.get("TrangThaiDH", "Chờ tiếp nhận"), order.get("MaDH"),
                order.get("MaDH"), order.get("MaKH"), order.get("MaNV"),
                order.get("HinhThucGuiFilm", "Gửi tại lab"), order.get("NgayNhan"),
                order.get("NgayHoanThanh"), order.get("NgayBanGiao"), order.get("MaVoucher"),
                order.get("TamTinh", 0), order.get("GiamGia", 0), order.get("TongTien", 0),
                order.get("TrangThaiThanhToan", "Chưa thanh toán"), order.get("HinhThucThanhToan"),
                order.get("LinkThuMucHinhAnh"), order.get("TrangThaiDH", "Chờ tiếp nhận")
            ))

        # Đồng bộ film
        for film in films:
            cursor.execute("""
                IF EXISTS (SELECT 1 FROM CHI_TIET_FILM WHERE MaChiTietFilm = ?)
                    UPDATE CHI_TIET_FILM SET MaDH=?, MaDV=?, TenFilm=?, KieuFilm=?,
                        MaVachRoll=?, PhuThu=?, ThanhTien=?, TrangThaiXuLy=?,
                        LinkAnhChiTiet=?, NhanAmBan=?
                    WHERE MaChiTietFilm = ?
                ELSE
                    INSERT INTO CHI_TIET_FILM (MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm,
                        MaVachRoll, PhuThu, ThanhTien, TrangThaiXuLy, LinkAnhChiTiet, NhanAmBan)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                film.get("MaDH"), film.get("MaDV"), film.get("TenFilm", ""),
                film.get("KieuFilm", ""), film.get("MaVachRoll"), film.get("PhuThu", 0),
                film.get("ThanhTien", 0), film.get("TrangThaiXuLy", "Chờ tráng"),
                film.get("LinkAnhChiTiet"), film.get("NhanAmBan", 0), film.get("MaChiTietFilm"),
                film.get("MaChiTietFilm"), film.get("MaDH"), film.get("MaDV"),
                film.get("TenFilm", ""), film.get("KieuFilm", ""), film.get("MaVachRoll"),
                film.get("PhuThu", 0), film.get("ThanhTien", 0),
                film.get("TrangThaiXuLy", "Chờ tráng"), film.get("LinkAnhChiTiet"),
                film.get("NhanAmBan", 0)
            ))

        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi đồng bộ đơn hàng/film: {e}")
        return False
    finally:
        cursor.close()
        conn.close()