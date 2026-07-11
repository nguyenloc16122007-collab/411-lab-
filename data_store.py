import pyodbc
from datetime import datetime
from db_config import DatabaseConfig


def as_text(value, default=""):
    if value is None:
        return default
    return str(value)


def as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def money(value):
    return f"{as_int(value):,}".replace(",", ".") + " đ"


class DatabaseManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._connection = None
        return cls._instance

    def get_connection(self):
        if self._connection is None:
            self._connection = DatabaseConfig.get_connection(trusted_connection=True)
        return self._connection

    def close(self):
        if self._connection is not None:
            try:
                self._connection.close()
            except:
                pass
            self._connection = None


_db = DatabaseManager()


def get_connection():
    return _db.get_connection()


def execute_query(query, params=None):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        conn.commit()
        return cursor
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        try:
            cursor.close()
        except:
            pass


def fetch_all(query, params=None):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        columns = [column[0] for column in cursor.description] if cursor.description else []
        rows = cursor.fetchall()
        return [dict(zip(columns, row)) for row in rows]
    except Exception as e:
        return []
    finally:
        try:
            cursor.close()
        except:
            pass


def fetch_one(query, params=None):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        row = cursor.fetchone()
        if row and cursor.description:
            columns = [column[0] for column in cursor.description]
            return dict(zip(columns, row))
        return None
    except Exception as e:
        return None
    finally:
        try:
            cursor.close()
        except:
            pass


def next_id(prefix, table, id_column, width=3):
    query = f"""
        SELECT MAX(CAST(SUBSTRING({id_column}, LEN('{prefix}') + 1, LEN({id_column})) AS INT)) 
        FROM {table} 
        WHERE {id_column} LIKE '{prefix}%'
    """
    result = fetch_one(query)
    max_num = 0
    if result:
        for value in result.values():
            if value is not None:
                max_num = value
    return f"{prefix}{max_num + 1:0{width}d}"


def load_customers():
    return fetch_all("SELECT * FROM KHACH_HANG ORDER BY MaKH")


def save_customers(customers):
    for customer in customers:
        query = """
            MERGE KHACH_HANG AS target
            USING (SELECT ? AS MaKH, ? AS HoTen, ? AS SoDienThoai, ? AS Email, ? AS MatKhau, ? AS DiaChi) AS source
            ON target.MaKH = source.MaKH
            WHEN MATCHED THEN
                UPDATE SET HoTen = source.HoTen, SoDienThoai = source.SoDienThoai, 
                           Email = source.Email, MatKhau = source.MatKhau, DiaChi = source.DiaChi
            WHEN NOT MATCHED THEN
                INSERT (MaKH, HoTen, SoDienThoai, Email, MatKhau, DiaChi)
                VALUES (source.MaKH, source.HoTen, source.SoDienThoai, source.Email, source.MatKhau, source.DiaChi);
        """
        execute_query(query, (
            customer.get("MaKH"),
            customer.get("HoTen"),
            customer.get("SoDienThoai"),
            customer.get("Email"),
            customer.get("MatKhau", ""),
            customer.get("DiaChi")
        ))


def add_customer(customer):
    customer_id = customer.get("MaKH") or next_id("KH", "KHACH_HANG", "MaKH")
    query = """
        INSERT INTO KHACH_HANG (MaKH, HoTen, SoDienThoai, Email, MatKhau, DiaChi)
        VALUES (?, ?, ?, ?, ?, ?)
    """
    execute_query(query, (
        customer_id,
        customer.get("HoTen") or customer.get("name"),
        customer.get("SoDienThoai") or customer.get("phone"),
        customer.get("Email") or customer.get("email"),
        customer.get("MatKhau") or customer.get("password", ""),
        customer.get("DiaChi") or customer.get("address")
    ))
    return customer_id


def load_staffs():
    return fetch_all("SELECT * FROM NHAN_VIEN ORDER BY MaNV")


def save_staffs(staffs):
    for staff in staffs:
        query = """
            MERGE NHAN_VIEN AS target
            USING (SELECT ? AS MaNV, ? AS TenNV, ? AS ChucVu, ? AS TenDangNhap, ? AS MatKhau) AS source
            ON target.MaNV = source.MaNV
            WHEN MATCHED THEN
                UPDATE SET TenNV = source.TenNV, ChucVu = source.ChucVu, 
                           TenDangNhap = source.TenDangNhap, MatKhau = source.MatKhau
            WHEN NOT MATCHED THEN
                INSERT (MaNV, TenNV, ChucVu, TenDangNhap, MatKhau)
                VALUES (source.MaNV, source.TenNV, source.ChucVu, source.TenDangNhap, source.MatKhau);
        """
        execute_query(query, (
            staff.get("MaNV"),
            staff.get("TenNV"),
            staff.get("ChucVu"),
            staff.get("TenDangNhap"),
            staff.get("MatKhau")
        ))


def load_services():
    services = fetch_all("SELECT * FROM DICH_VU ORDER BY MaDV")
    return {"services": services}


def save_services(services_data):
    if isinstance(services_data, dict):
        services = services_data.get("services", [])
    else:
        services = services_data

    current_ids = [s.get("MaDV") for s in services if s.get("MaDV")]

    if current_ids:
        placeholders = ",".join("?" * len(current_ids))
        delete_query = f"DELETE FROM DICH_VU WHERE MaDV NOT IN ({placeholders})"
        execute_query(delete_query, current_ids)
    else:
        execute_query("DELETE FROM DICH_VU")

    for service in services:
        query = """
            MERGE DICH_VU AS target
            USING (SELECT ? AS MaDV, ? AS TenDV, ? AS LoaiHoaChat, ? AS KhoFilm, ? AS GiaGoc) AS source
            ON target.MaDV = source.MaDV
            WHEN MATCHED THEN
                UPDATE SET TenDV = source.TenDV, LoaiHoaChat = source.LoaiHoaChat, 
                           KhoFilm = source.KhoFilm, GiaGoc = source.GiaGoc
            WHEN NOT MATCHED THEN
                INSERT (MaDV, TenDV, LoaiHoaChat, KhoFilm, GiaGoc)
                VALUES (source.MaDV, source.TenDV, source.LoaiHoaChat, source.KhoFilm, source.GiaGoc);
        """
        execute_query(query, (
            service.get("MaDV"),
            service.get("TenDV"),
            service.get("LoaiHoaChat"),
            service.get("KhoFilm"),
            service.get("GiaGoc", 0)
        ))

def load_extra_services():
    return fetch_all("SELECT * FROM DICH_VU_CONG_THEM ORDER BY MaDVCT")


def save_extra_services(extra_services):
    for service in extra_services:
        query = """
            MERGE DICH_VU_CONG_THEM AS target
            USING (SELECT ? AS MaDVCT, ? AS TenDVCT, ? AS GiaCongThem) AS source
            ON target.MaDVCT = source.MaDVCT
            WHEN MATCHED THEN
                UPDATE SET TenDVCT = source.TenDVCT, GiaCongThem = source.GiaCongThem
            WHEN NOT MATCHED THEN
                INSERT (MaDVCT, TenDVCT, GiaCongThem)
                VALUES (source.MaDVCT, source.TenDVCT, source.GiaCongThem);
        """
        execute_query(query, (
            service.get("MaDVCT"),
            service.get("TenDVCT"),
            service.get("GiaCongThem", 0)
        ))

def save_vouchers(vouchers):
    for voucher in vouchers:
        query = """
            MERGE VOUCHER AS target
            USING (SELECT ? AS MaVoucher, ? AS TenVoucher, ? AS LoaiGiamGia, ? AS GiaTriGiam,
                          ? AS NgayBatDau, ? AS NgayKetThuc, ? AS SoLuongDaSuDung, ? AS SoLuongSuDungToiDa) AS source
            ON target.MaVoucher = source.MaVoucher
            WHEN MATCHED THEN
                UPDATE SET TenVoucher = source.TenVoucher, LoaiGiamGia = source.LoaiGiamGia,
                           GiaTriGiam = source.GiaTriGiam, NgayBatDau = source.NgayBatDau,
                           NgayKetThuc = source.NgayKetThuc, SoLuongDaSuDung = source.SoLuongDaSuDung,
                           SoLuongSuDungToiDa = source.SoLuongSuDungToiDa
            WHEN NOT MATCHED THEN
                INSERT (MaVoucher, TenVoucher, LoaiGiamGia, GiaTriGiam, NgayBatDau, NgayKetThuc, SoLuongDaSuDung, SoLuongSuDungToiDa)
                VALUES (source.MaVoucher, source.TenVoucher, source.LoaiGiamGia, source.GiaTriGiam,
                        source.NgayBatDau, source.NgayKetThuc, source.SoLuongDaSuDung, source.SoLuongSuDungToiDa);
        """
        execute_query(query, (
            voucher.get("MaVoucher"),
            voucher.get("TenVoucher"),
            voucher.get("LoaiGiamGia"),
            voucher.get("GiaTriGiam", 0),
            voucher.get("NgayBatDau"),
            voucher.get("NgayKetThuc"),
            voucher.get("SoLuongDaSuDung", 0),
            voucher.get("SoLuongSuDungToiDa", 0)
        ))


def load_sub_services():
    return load_extra_services()


def load_vouchers():
    return fetch_all("SELECT * FROM VOUCHER ORDER BY MaVoucher")


def save_vouchers(vouchers):
    for voucher in vouchers:
        query = """
            MERGE VOUCHER AS target
            USING (SELECT ? AS MaVoucher, ? AS TenVoucher, ? AS LoaiGiamGia, ? AS GiaTriGiam,
                          ? AS NgayBatDau, ? AS NgayKetThuc, ? AS SoLuongDaSuDung, ? AS SoLuongSuDungToiDa) AS source
            ON target.MaVoucher = source.MaVoucher
            WHEN MATCHED THEN
                UPDATE SET TenVoucher = source.TenVoucher, LoaiGiamGia = source.LoaiGiamGia,
                           GiaTriGiam = source.GiaTriGiam, NgayBatDau = source.NgayBatDau,
                           NgayKetThuc = source.NgayKetThuc, SoLuongDaSuDung = source.SoLuongDaSuDung,
                           SoLuongSuDungToiDa = source.SoLuongSuDungToiDa
            WHEN NOT MATCHED THEN
                INSERT (MaVoucher, TenVoucher, LoaiGiamGia, GiaTriGiam, NgayBatDau, NgayKetThuc, SoLuongDaSuDung, SoLuongSuDungToiDa)
                VALUES (source.MaVoucher, source.TenVoucher, source.LoaiGiamGia, source.GiaTriGiam,
                        source.NgayBatDau, source.NgayKetThuc, source.SoLuongDaSuDung, source.SoLuongSuDungToiDa);
        """
        execute_query(query, (
            voucher.get("MaVoucher"),
            voucher.get("TenVoucher"),
            voucher.get("LoaiGiamGia"),
            voucher.get("GiaTriGiam", 0),
            voucher.get("NgayBatDau"),
            voucher.get("NgayKetThuc"),
            voucher.get("SoLuongDaSuDung", 0),
            voucher.get("SoLuongSuDungToiDa", 0)
        ))


def load_orders():
    orders = fetch_all("SELECT * FROM DON_HANG ORDER BY NgayNhan DESC")
    for order in orders:
        ma_dh = order.get("MaDH")
        films = fetch_all("SELECT * FROM CHI_TIET_FILM WHERE MaDH = ?", (ma_dh,))
        for film in films:
            ma_chi_tiet = film.get("MaChiTietFilm")
            extra_ids = fetch_all("SELECT MaDVCT FROM CHI_TIET_DV_CONG_THEM WHERE MaChiTietFilm = ?", (ma_chi_tiet,))
            film["extra_services"] = [e.get("MaDVCT") for e in extra_ids]
        order["films"] = films
    return {"orders": orders}


def save_orders(data):
    if isinstance(data, dict):
        orders = data.get("orders", [])
    else:
        orders = data

    for order in orders:
        query = """
            MERGE DON_HANG AS target
            USING (SELECT ? AS MaDH, ? AS MaKH, ? AS MaNV, ? AS HinhThucGuiFilm, ? AS NgayNhan,
                          ? AS NgayHoanThanh, ? AS NgayBanGiao, ? AS MaVoucher, ? AS TamTinh,
                          ? AS GiamGia, ? AS TongTien, ? AS TrangThaiThanhToan,
                          ? AS HinhThucThanhToan, ? AS LinkThuMucHinhAnh, ? AS TrangThaiDH) AS source
            ON target.MaDH = source.MaDH
            WHEN MATCHED THEN
                UPDATE SET MaKH = source.MaKH, MaNV = source.MaNV, HinhThucGuiFilm = source.HinhThucGuiFilm,
                           NgayNhan = source.NgayNhan, NgayHoanThanh = source.NgayHoanThanh,
                           NgayBanGiao = source.NgayBanGiao, MaVoucher = source.MaVoucher,
                           TamTinh = source.TamTinh, GiamGia = source.GiamGia, TongTien = source.TongTien,
                           TrangThaiThanhToan = source.TrangThaiThanhToan,
                           HinhThucThanhToan = source.HinhThucThanhToan,
                           LinkThuMucHinhAnh = source.LinkThuMucHinhAnh, TrangThaiDH = source.TrangThaiDH
            WHEN NOT MATCHED THEN
                INSERT (MaDH, MaKH, MaNV, HinhThucGuiFilm, NgayNhan, NgayHoanThanh, NgayBanGiao,
                        MaVoucher, TamTinh, GiamGia, TongTien, TrangThaiThanhToan,
                        HinhThucThanhToan, LinkThuMucHinhAnh, TrangThaiDH)
                VALUES (source.MaDH, source.MaKH, source.MaNV, source.HinhThucGuiFilm, source.NgayNhan,
                        source.NgayHoanThanh, source.NgayBanGiao, source.MaVoucher, source.TamTinh,
                        source.GiamGia, source.TongTien, source.TrangThaiThanhToan,
                        source.HinhThucThanhToan, source.LinkThuMucHinhAnh, source.TrangThaiDH);
        """
        execute_query(query, (
            order.get("MaDH"),
            order.get("MaKH"),
            order.get("MaNV"),
            order.get("HinhThucGuiFilm"),
            order.get("NgayNhan"),
            order.get("NgayHoanThanh"),
            order.get("NgayBanGiao"),
            order.get("MaVoucher"),
            order.get("TamTinh", 0),
            order.get("GiamGia", 0),
            order.get("TongTien", 0),
            order.get("TrangThaiThanhToan", "Chưa thanh toán"),
            order.get("HinhThucThanhToan"),
            order.get("LinkThuMucHinhAnh"),
            order.get("TrangThaiDH", "Chờ tiếp nhận")
        ))

        films = order.get("films", [])
        for film in films:
            query_film = """
                MERGE CHI_TIET_FILM AS target
                USING (SELECT ? AS MaChiTietFilm, ? AS MaDH, ? AS MaDV, ? AS TenFilm,
                              ? AS KieuFilm, ? AS MaVachRoll, ? AS PhuThu, ? AS ThanhTien,
                              ? AS TrangThaiXuLy, ? AS LinkAnhChiTiet, ? AS NhanAmBan) AS source
                ON target.MaChiTietFilm = source.MaChiTietFilm
                WHEN MATCHED THEN
                    UPDATE SET MaDH = source.MaDH, MaDV = source.MaDV, TenFilm = source.TenFilm,
                               KieuFilm = source.KieuFilm, MaVachRoll = source.MaVachRoll,
                               PhuThu = source.PhuThu, ThanhTien = source.ThanhTien,
                               TrangThaiXuLy = source.TrangThaiXuLy,
                               LinkAnhChiTiet = source.LinkAnhChiTiet, NhanAmBan = source.NhanAmBan
                WHEN NOT MATCHED THEN
                    INSERT (MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm, MaVachRoll,
                            PhuThu, ThanhTien, TrangThaiXuLy, LinkAnhChiTiet, NhanAmBan)
                    VALUES (source.MaChiTietFilm, source.MaDH, source.MaDV, source.TenFilm,
                            source.KieuFilm, source.MaVachRoll, source.PhuThu, source.ThanhTien,
                            source.TrangThaiXuLy, source.LinkAnhChiTiet, source.NhanAmBan);
            """
            execute_query(query_film, (
                film.get("MaChiTietFilm"),
                film.get("MaDH"),
                film.get("MaDV"),
                film.get("TenFilm"),
                film.get("KieuFilm"),
                film.get("MaVachRoll"),
                film.get("PhuThu", 0),
                film.get("ThanhTien", 0),
                film.get("TrangThaiXuLy", "Chờ tráng"),
                film.get("LinkAnhChiTiet"),
                film.get("NhanAmBan", 0)
            ))


def load_films():
    return fetch_all("SELECT * FROM CHI_TIET_FILM ORDER BY MaChiTietFilm")


def save_films(films):
    for film in films:
        query = """
            MERGE CHI_TIET_FILM AS target
            USING (SELECT ? AS MaChiTietFilm, ? AS MaDH, ? AS MaDV, ? AS TenFilm,
                          ? AS KieuFilm, ? AS MaVachRoll, ? AS PhuThu, ? AS ThanhTien,
                          ? AS TrangThaiXuLy, ? AS LinkAnhChiTiet, ? AS NhanAmBan) AS source
            ON target.MaChiTietFilm = source.MaChiTietFilm
            WHEN MATCHED THEN
                UPDATE SET MaDH = source.MaDH, MaDV = source.MaDV, TenFilm = source.TenFilm,
                           KieuFilm = source.KieuFilm, MaVachRoll = source.MaVachRoll,
                           PhuThu = source.PhuThu, ThanhTien = source.ThanhTien,
                           TrangThaiXuLy = source.TrangThaiXuLy,
                           LinkAnhChiTiet = source.LinkAnhChiTiet, NhanAmBan = source.NhanAmBan
            WHEN NOT MATCHED THEN
                INSERT (MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm, MaVachRoll,
                        PhuThu, ThanhTien, TrangThaiXuLy, LinkAnhChiTiet, NhanAmBan)
                VALUES (source.MaChiTietFilm, source.MaDH, source.MaDV, source.TenFilm,
                        source.KieuFilm, source.MaVachRoll, source.PhuThu, source.ThanhTien,
                        source.TrangThaiXuLy, source.LinkAnhChiTiet, source.NhanAmBan);
        """
        execute_query(query, (
            film.get("MaChiTietFilm"),
            film.get("MaDH"),
            film.get("MaDV"),
            film.get("TenFilm"),
            film.get("KieuFilm"),
            film.get("MaVachRoll"),
            film.get("PhuThu", 0),
            film.get("ThanhTien", 0),
            film.get("TrangThaiXuLy", "Chờ tráng"),
            film.get("LinkAnhChiTiet"),
            film.get("NhanAmBan", 0)
        ))


def get_films_by_order(order_id):
    return fetch_all("SELECT * FROM CHI_TIET_FILM WHERE MaDH = ?", (order_id,))


def load_chi_tiet_dvct():
    return fetch_all("SELECT * FROM CHI_TIET_DV_CONG_THEM")


def save_chi_tiet_dvct(chi_tiet_list):
    for item in chi_tiet_list:
        query = """
            IF NOT EXISTS (SELECT 1 FROM CHI_TIET_DV_CONG_THEM WHERE MaChiTietFilm = ? AND MaDVCT = ?)
            BEGIN
                INSERT INTO CHI_TIET_DV_CONG_THEM (MaChiTietFilm, MaDVCT)
                VALUES (?, ?)
            END
        """
        execute_query(query, (
            item.get("MaChiTietFilm"),
            item.get("MaDVCT"),
            item.get("MaChiTietFilm"),
            item.get("MaDVCT")
        ))


def add_chi_tiet_dvct(ma_chi_tiet_film, ma_dvct):
    check_query = "SELECT COUNT(*) FROM CHI_TIET_FILM WHERE MaChiTietFilm = ?"
    result = fetch_one(check_query, (ma_chi_tiet_film,))

    if result is None or list(result.values())[0] == 0:
        print(f"Film {ma_chi_tiet_film} không tồn tại, bỏ qua thêm DVCT")
        return False

    query = """
        IF NOT EXISTS (SELECT 1 FROM CHI_TIET_DV_CONG_THEM WHERE MaChiTietFilm = ? AND MaDVCT = ?)
        BEGIN
            INSERT INTO CHI_TIET_DV_CONG_THEM (MaChiTietFilm, MaDVCT)
            VALUES (?, ?)
        END
    """
    execute_query(query, (ma_chi_tiet_film, ma_dvct, ma_chi_tiet_film, ma_dvct))
    return True

def remove_chi_tiet_dvct(ma_chi_tiet_film, ma_dvct):
    query = "DELETE FROM CHI_TIET_DV_CONG_THEM WHERE MaChiTietFilm = ? AND MaDVCT = ?"
    execute_query(query, (ma_chi_tiet_film, ma_dvct))
    return True


def get_chi_tiet_dvct_by_film(ma_chi_tiet_film):
    results = fetch_all("SELECT MaDVCT FROM CHI_TIET_DV_CONG_THEM WHERE MaChiTietFilm = ?", (ma_chi_tiet_film,))
    return [r.get("MaDVCT") for r in results]


def generate_order_id():
    return next_id("DH", "DON_HANG", "MaDH")


def generate_film_id():
    return next_id("CTF", "CHI_TIET_FILM", "MaChiTietFilm")


def generate_barcode():
    return next_id("ROLL", "CHI_TIET_FILM", "MaVachRoll", width=6)