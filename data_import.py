import json
from pathlib import Path
from datetime import datetime
import data_store

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "db_test"


def read_json(path, default):
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def import_data():
    customers = read_json(DB_DIR / "customers.json", [])
    staffs = read_json(DB_DIR / "staffs.json", [])
    services = read_json(DB_DIR / "dich_vu.json", [])
    extra_services = read_json(DB_DIR / "dich_vu_cong_them.json", [])
    vouchers = read_json(DB_DIR / "voucher.json", [])
    orders = read_json(DB_DIR / "don_hang.json", [])
    films = read_json(DB_DIR / "chi_tiet_film.json", [])
    film_extra = read_json(DB_DIR / "chi_tiet_dv_cong_them.json", [])

    print("Importing customers...")
    for customer in customers:
        try:
            query = """
                INSERT INTO KHACH_HANG (MaKH, HoTen, SoDienThoai, Email, MatKhau, DiaChi)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            data_store.execute_query(query, (
                customer.get("MaKH"),
                customer.get("HoTen"),
                customer.get("SoDienThoai"),
                customer.get("Email"),
                customer.get("MatKhau", ""),
                customer.get("DiaChi")
            ))
        except Exception as e:
            print(f"Error importing customer {customer.get('MaKH')}: {e}")

    print("Importing staffs...")
    for staff in staffs:
        try:
            query = """
                INSERT INTO NHAN_VIEN (MaNV, TenNV, ChucVu, TenDangNhap, MatKhau)
                VALUES (?, ?, ?, ?, ?)
            """
            data_store.execute_query(query, (
                staff.get("MaNV"),
                staff.get("TenNV"),
                staff.get("ChucVu"),
                staff.get("TenDangNhap"),
                staff.get("MatKhau")
            ))
        except Exception as e:
            print(f"Error importing staff {staff.get('MaNV')}: {e}")

    print("Importing services...")
    for service in services:
        try:
            query = """
                INSERT INTO DICH_VU (MaDV, TenDV, LoaiHoaChat, KhoFilm, GiaGoc)
                VALUES (?, ?, ?, ?, ?)
            """
            data_store.execute_query(query, (
                service.get("MaDV"),
                service.get("TenDV"),
                service.get("LoaiHoaChat"),
                service.get("KhoFilm"),
                service.get("GiaGoc")
            ))
        except Exception as e:
            print(f"Error importing service {service.get('MaDV')}: {e}")

    print("Importing extra services...")
    for extra in extra_services:
        try:
            query = """
                INSERT INTO DICH_VU_CONG_THEM (MaDVCT, TenDVCT, GiaCongThem)
                VALUES (?, ?, ?)
            """
            data_store.execute_query(query, (
                extra.get("MaDVCT"),
                extra.get("TenDVCT"),
                extra.get("GiaCongThem")
            ))
        except Exception as e:
            print(f"Error importing extra service {extra.get('MaDVCT')}: {e}")

    print("Importing vouchers...")
    for voucher in vouchers:
        try:
            query = """
                INSERT INTO VOUCHER (MaVoucher, TenVoucher, LoaiGiamGia, GiaTriGiam, 
                    NgayBatDau, NgayKetThuc, SoLuongDaSuDung, SoLuongSuDungToiDa)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
            data_store.execute_query(query, (
                voucher.get("MaVoucher"),
                voucher.get("TenVoucher"),
                voucher.get("LoaiGiamGia"),
                voucher.get("GiaTriGiam"),
                voucher.get("NgayBatDau"),
                voucher.get("NgayKetThuc"),
                voucher.get("SoLuongDaSuDung", 0),
                voucher.get("SoLuongSuDungToiDa")
            ))
        except Exception as e:
            print(f"Error importing voucher {voucher.get('MaVoucher')}: {e}")

    print("Importing orders...")
    for order in orders:
        try:
            query = """
                INSERT INTO DON_HANG (MaDH, MaKH, MaNV, HinhThucGuiFilm, NgayNhan, 
                    NgayHoanThanh, NgayBanGiao, MaVoucher, TamTinh, GiamGia, TongTien,
                    TrangThaiThanhToan, HinhThucThanhToan, LinkThuMucHinhAnh, TrangThaiDH)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            data_store.execute_query(query, (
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
        except Exception as e:
            print(f"Error importing order {order.get('MaDH')}: {e}")

    print("Importing films...")
    for film in films:
        try:
            query = """
                INSERT INTO CHI_TIET_FILM (MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm, 
                    MaVachRoll, PhuThu, ThanhTien, TrangThaiXuLy, LinkAnhChiTiet, NhanAmBan)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            data_store.execute_query(query, (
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
        except Exception as e:
            print(f"Error importing film {film.get('MaChiTietFilm')}: {e}")

    print("Importing film extra services...")

    film_ids = set()
    for film in films:
        film_ids.add(film.get("MaChiTietFilm"))

    extra_service_ids = set()
    for extra in extra_services:
        extra_service_ids.add(extra.get("MaDVCT"))

    valid_items = []
    for item in film_extra:
        ma_chi_tiet = item.get("MaChiTietFilm")
        ma_dvct = item.get("MaDVCT")
        if ma_chi_tiet in film_ids and ma_dvct in extra_service_ids:
            valid_items.append(item)
        else:
            print(f"Skipping invalid film extra: MaChiTietFilm={ma_chi_tiet}, MaDVCT={ma_dvct}")

    for item in valid_items:
        try:
            query = """
                INSERT INTO CHI_TIET_DV_CONG_THEM (MaChiTietFilm, MaDVCT)
                VALUES (?, ?)
            """
            data_store.execute_query(query, (
                item.get("MaChiTietFilm"),
                item.get("MaDVCT")
            ))
        except Exception as e:
            print(f"Error importing film extra {item.get('MaChiTietFilm')}-{item.get('MaDVCT')}: {e}")

    print("Import completed successfully!")


if __name__ == "__main__":
    import_data()