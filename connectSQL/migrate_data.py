import sys
from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DB_TEST_DIR = PROJECT_DIR / "db_test"

sys.path.insert(0, str(BASE_DIR))

from sql_config import load_json_to_sql_table, test_connection, get_connection


def migrate_all_data():
    print("=" * 50)
    print("BAT DAU NAP DU LIEU TU JSON VAO SQL SERVER")
    print("=" * 50)

    if not test_connection():
        print("Khong the ket noi den SQL Server. Dung qua trinh.")
        return False

    # 1. cac bang khong co foreign key
    mappings = [
        ("customers.json", "KHACH_HANG", ["MaKH", "HoTen", "SoDienThoai", "Email", "MatKhau", "DiaChi"]),
        ("staffs.json", "NHAN_VIEN", ["MaNV", "TenNV", "ChucVu", "TenDangNhap", "MatKhau"]),
        ("dich_vu.json", "DICH_VU", ["MaDV", "TenDV", "LoaiHoaChat", "KhoFilm", "GiaGoc"]),
        ("dich_vu_cong_them.json", "DICH_VU_CONG_THEM", ["MaDVCT", "TenDVCT", "GiaCongThem"]),
        ("voucher.json", "VOUCHER", ["MaVoucher", "TenVoucher", "LoaiGiamGia", "GiaTriGiam", "NgayBatDau", "NgayKetThuc", "SoLuongDaSuDung", "SoLuongSuDungToiDa"]),
    ]

    success = 0
    for json_file, table_name, columns in mappings:
        print(f"Dang nap: {json_file} -> {table_name}")
        if load_json_to_sql_table(DB_TEST_DIR / json_file, table_name, columns, clear_table=True):
            success += 1

    # 2. nap don hang va film
    print("\nDang nap: don_hang.json -> DON_HANG")
    print("Dang nap: chi_tiet_film.json -> CHI_TIET_FILM")

    try:
        with open(DB_TEST_DIR / "don_hang.json", 'r', encoding='utf-8') as f:
            orders = json.load(f)
        with open(DB_TEST_DIR / "chi_tiet_film.json", 'r', encoding='utf-8') as f:
            films = json.load(f)

        conn = get_connection()
        if conn:
            cursor = conn.cursor()

            # xoa du lieu cu
            cursor.execute("delete from CHI_TIET_DV_CONG_THEM")
            cursor.execute("delete from CHI_TIET_FILM")
            cursor.execute("delete from DON_HANG")

            # lay danh sach nhan vien hop le
            cursor.execute("select MaNV from NHAN_VIEN")
            valid_staffs = [row[0] for row in cursor.fetchall()]

            # lay danh sach voucher hop le
            cursor.execute("select MaVoucher from VOUCHER")
            valid_vouchers = [row[0] for row in cursor.fetchall()]

            # insert DON_HANG
            for order in orders:
                # xu ly MaNV
                ma_nv = order.get("MaNV")
                if ma_nv == "" or ma_nv is None:
                    ma_nv = None
                elif ma_nv not in valid_staffs:
                    print(f"Canh bao: Nhan vien '{ma_nv}' khong ton tai, chuyen thanh NULL cho don {order.get('MaDH')}")
                    ma_nv = None

                # xu ly MaVoucher
                ma_voucher = order.get("MaVoucher")
                if ma_voucher == "" or ma_voucher is None:
                    ma_voucher = None
                elif ma_voucher not in valid_vouchers:
                    print(f"Canh bao: Voucher '{ma_voucher}' khong ton tai, chuyen thanh NULL cho don {order.get('MaDH')}")
                    ma_voucher = None

                # xu ly HinhThucThanhToan
                hinh_thuc_thanh_toan = order.get("HinhThucThanhToan")
                if hinh_thuc_thanh_toan == "" or hinh_thuc_thanh_toan is None:
                    hinh_thuc_thanh_toan = None

                # xu ly NgayNhan
                ngay_nhan = order.get("NgayNhan")
                if ngay_nhan == "" or ngay_nhan is None:
                    ngay_nhan = order.get("NgayTaoDon") or "2026-01-01 00:00:00"

                cursor.execute("""
                    insert into DON_HANG (
                        MaDH, MaKH, MaNV, HinhThucGuiFilm, NgayNhan,
                        NgayHoanThanh, NgayBanGiao, MaVoucher, TamTinh, GiamGia,
                        TongTien, TrangThaiThanhToan, HinhThucThanhToan,
                        LinkThuMucHinhAnh, TrangThaiDH
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    order.get("MaDH"),
                    order.get("MaKH"),
                    ma_nv,
                    order.get("HinhThucGuiFilm", "Gửi tại lab"),
                    ngay_nhan,
                    order.get("NgayHoanThanh"),
                    order.get("NgayBanGiao"),
                    ma_voucher,
                    order.get("TamTinh", 0),
                    order.get("GiamGia", 0),
                    order.get("TongTien", 0),
                    order.get("TrangThaiThanhToan", "Chưa thanh toán"),
                    hinh_thuc_thanh_toan,
                    order.get("LinkThuMucHinhAnh"),
                    order.get("TrangThaiDH", "Chờ tiếp nhận")
                ))

            # insert CHI_TIET_FILM
            for film in films:
                cursor.execute("""
                    insert into CHI_TIET_FILM (
                        MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm,
                        MaVachRoll, PhuThu, ThanhTien, TrangThaiXuLy,
                        LinkAnhChiTiet, NhanAmBan
                    ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    film.get("MaChiTietFilm"),
                    film.get("MaDH"),
                    film.get("MaDV"),
                    film.get("TenFilm", ""),
                    film.get("KieuFilm", ""),
                    film.get("MaVachRoll"),
                    film.get("PhuThu", 0),
                    film.get("ThanhTien", 0),
                    film.get("TrangThaiXuLy", "Chờ tráng"),
                    film.get("LinkAnhChiTiet"),
                    film.get("NhanAmBan", 0)
                ))

            conn.commit()
            print("Da nap DON_HANG va CHI_TIET_FILM thanh cong!")
            success += 2
            cursor.close()
            conn.close()
    except Exception as e:
        print(f"Loi khi nap don hang/film: {e}")
        import traceback
        traceback.print_exc()
        return False

    # 3. nap CHI_TIET_DV_CONG_THEM sau cung
    print("\nDang nap: chi_tiet_dv_cong_them.json -> CHI_TIET_DV_CONG_THEM")

    try:
        with open(DB_TEST_DIR / "chi_tiet_dv_cong_them.json", 'r', encoding='utf-8') as f:
            dvct_data = json.load(f)

        conn = get_connection()
        if conn:
            cursor = conn.cursor()

            # xoa du lieu cu
            cursor.execute("delete from CHI_TIET_DV_CONG_THEM")

            valid_count = 0
            for item in dvct_data:
                ma_film = item.get("MaChiTietFilm")
                # kiem tra film ton tai
                cursor.execute("select count(*) from CHI_TIET_FILM where MaChiTietFilm = ?", ma_film)
                count = cursor.fetchone()[0]

                if count > 0:
                    cursor.execute(
                        "insert into CHI_TIET_DV_CONG_THEM (MaChiTietFilm, MaDVCT) values (?, ?)",
                        (ma_film, item.get("MaDVCT"))
                    )
                    valid_count += 1
                else:
                    print(f"Bo qua: Film {ma_film} khong ton tai")

            conn.commit()
            cursor.close()
            conn.close()
            print(f"Da nap {valid_count} ban ghi vao CHI_TIET_DV_CONG_THEM")
            success += 1
    except Exception as e:
        print(f"Loi khi nap CHI_TIET_DV_CONG_THEM: {e}")

    print("\n" + "=" * 50)
    print(f"HOAN TAT! Da nap {success}/8 bang du lieu.")
    print("=" * 50)
    return True


if __name__ == "__main__":
    migrate_all_data()