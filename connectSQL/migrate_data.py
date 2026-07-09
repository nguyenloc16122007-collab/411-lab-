# migrate_data.py
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "db_test"

import sys

sys.path.insert(0, str(BASE_DIR / "connectSQL"))
from sql_config import get_connection, test_connection


def clear_all_data(cursor):
    """Xóa dữ liệu theo đúng thứ tự (con trước, cha sau)"""
    print("\n📦 Đang xóa dữ liệu cũ...")

    cursor.execute("DELETE FROM CHI_TIET_DV_CONG_THEM")
    cursor.execute("DELETE FROM CHI_TIET_FILM")
    cursor.execute("DELETE FROM DON_HANG")
    cursor.execute("DELETE FROM VOUCHER")
    cursor.execute("DELETE FROM DICH_VU_CONG_THEM")
    cursor.execute("DELETE FROM DICH_VU")
    cursor.execute("DELETE FROM NHAN_VIEN")
    cursor.execute("DELETE FROM KHACH_HANG")

    print("✅ Đã xóa sạch dữ liệu cũ")
    return True


def migrate_all():
    """Migrate toàn bộ dữ liệu từ JSON lên SQL Server"""
    print("=" * 60)
    print("🚀 MIGRATE DỮ LIỆU LÊN SQL SERVER")
    print("=" * 60)
    print(f"📁 Thư mục JSON: {DB_DIR}")

    if not test_connection():
        print("❌ Không kết nối được SQL Server!")
        return False

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Xóa dữ liệu cũ
        clear_all_data(cursor)
        conn.commit()

        # ==================== 1. KHACH_HANG ====================
        print("\n📦 Đang nạp KHACH_HANG...")
        with open(DB_DIR / "customers.json", 'r', encoding='utf-8') as f:
            customers = json.load(f)
        for c in customers:
            cursor.execute("""
                INSERT INTO KHACH_HANG (MaKH, HoTen, SoDienThoai, Email, MatKhau, DiaChi)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                c.get('MaKH', ''), c.get('HoTen', ''), c.get('SoDienThoai', ''),
                c.get('Email', ''), c.get('MatKhau', ''), c.get('DiaChi', '')
            ))
        conn.commit()
        print(f"✅ Đã nạp {len(customers)} khách hàng")

        # ==================== 2. NHAN_VIEN ====================
        print("\n📦 Đang nạp NHAN_VIEN...")
        with open(DB_DIR / "staffs.json", 'r', encoding='utf-8') as f:
            staffs = json.load(f)
        for s in staffs:
            cursor.execute("""
                INSERT INTO NHAN_VIEN (MaNV, TenNV, ChucVu, TenDangNhap, MatKhau)
                VALUES (?, ?, ?, ?, ?)
            """, (
                s.get('MaNV', ''), s.get('TenNV', ''), s.get('ChucVu', 'Nhân viên tiếp nhận'),
                s.get('TenDangNhap', ''), s.get('MatKhau', '')
            ))
        conn.commit()
        print(f"✅ Đã nạp {len(staffs)} nhân viên")

        # ==================== 3. DICH_VU ====================
        print("\n📦 Đang nạp DICH_VU...")
        with open(DB_DIR / "dich_vu.json", 'r', encoding='utf-8') as f:
            services = json.load(f)

        # Lưu danh sách MaDV hợp lệ
        valid_service_ids = []
        for s in services:
            ma_dv = s.get('MaDV', '')
            if ma_dv:
                valid_service_ids.append(ma_dv)
                cursor.execute("""
                    INSERT INTO DICH_VU (MaDV, TenDV, LoaiHoaChat, KhoFilm, GiaGoc)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    ma_dv,
                    s.get('TenDV', ''),
                    s.get('LoaiHoaChat', ''),
                    s.get('KhoFilm', ''),
                    s.get('GiaGoc', 0)
                ))
        conn.commit()
        print(f"✅ Đã nạp {len(services)} dịch vụ")
        print(f"📌 Danh sách MaDV hợp lệ: {valid_service_ids}")

        # ==================== 4. DICH_VU_CONG_THEM ====================
        print("\n📦 Đang nạp DICH_VU_CONG_THEM...")
        with open(DB_DIR / "dich_vu_cong_them.json", 'r', encoding='utf-8') as f:
            extras = json.load(f)

        valid_extra_ids = []
        for e in extras:
            ma_dvct = e.get('MaDVCT', '')
            if ma_dvct:
                valid_extra_ids.append(ma_dvct)
                cursor.execute("""
                    INSERT INTO DICH_VU_CONG_THEM (MaDVCT, TenDVCT, GiaCongThem)
                    VALUES (?, ?, ?)
                """, (
                    ma_dvct,
                    e.get('TenDVCT', ''),
                    e.get('GiaCongThem', 0)
                ))
        conn.commit()
        print(f"✅ Đã nạp {len(extras)} dịch vụ cộng thêm")

        # ==================== 5. VOUCHER ====================
        print("\n📦 Đang nạp VOUCHER...")
        with open(DB_DIR / "voucher.json", 'r', encoding='utf-8') as f:
            vouchers = json.load(f)

        voucher_codes = []
        for v in vouchers:
            ma_voucher = v.get('MaVoucher', '')
            if ma_voucher:
                voucher_codes.append(ma_voucher)
                cursor.execute("""
                    INSERT INTO VOUCHER (MaVoucher, TenVoucher, LoaiGiamGia, GiaTriGiam, 
                                         NgayBatDau, NgayKetThuc, SoLuongDaSuDung, SoLuongSuDungToiDa)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ma_voucher,
                    v.get('TenVoucher', ''),
                    v.get('LoaiGiamGia', 'Phần trăm'),
                    v.get('GiaTriGiam', 0),
                    v.get('NgayBatDau', '2024-01-01'),
                    v.get('NgayKetThuc', '2025-12-31'),
                    v.get('SoLuongDaSuDung', 0),
                    v.get('SoLuongSuDungToiDa', 100)
                ))
        conn.commit()
        print(f"✅ Đã nạp {len(vouchers)} voucher")

        # ==================== 6. DON_HANG ====================
        print("\n📦 Đang nạp DON_HANG...")
        with open(DB_DIR / "don_hang.json", 'r', encoding='utf-8') as f:
            orders = json.load(f)

        # Lấy danh sách MaKH hợp lệ
        cursor.execute("SELECT MaKH FROM KHACH_HANG")
        valid_customer_ids = [row[0] for row in cursor.fetchall()]

        # Lấy danh sách MaNV hợp lệ
        cursor.execute("SELECT MaNV FROM NHAN_VIEN")
        valid_staff_ids = [row[0] for row in cursor.fetchall()]

        skipped_orders = 0
        for o in orders:
            ma_kh = o.get('MaKH', '')
            ma_nv = o.get('MaNV', '')
            ma_voucher = o.get('MaVoucher')

            # KIỂM TRA KHÁCH HÀNG
            if ma_kh and ma_kh not in valid_customer_ids:
                print(f"⚠️ Khách hàng '{ma_kh}' không tồn tại, bỏ qua đơn {o.get('MaDH')}")
                skipped_orders += 1
                continue

            # KIỂM TRA NHÂN VIÊN
            if ma_nv and ma_nv not in valid_staff_ids:
                print(f"⚠️ Nhân viên '{ma_nv}' không tồn tại, set NULL cho đơn {o.get('MaDH')}")
                ma_nv = None

            # KIỂM TRA VOUCHER
            if ma_voucher and ma_voucher not in voucher_codes:
                print(f"⚠️ Voucher '{ma_voucher}' không tồn tại, set NULL cho đơn {o.get('MaDH')}")
                ma_voucher = None

            try:
                cursor.execute("""
                    INSERT INTO DON_HANG (MaDH, MaKH, MaNV, HinhThucGuiFilm, NgayNhan,
                                         NgayHoanThanh, NgayBanGiao, MaVoucher, TamTinh, GiamGia,
                                         TongTien, TrangThaiThanhToan, HinhThucThanhToan,
                                         LinkThuMucHinhAnh, TrangThaiDH)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    o.get('MaDH', ''), ma_kh, ma_nv,
                    o.get('HinhThucGuiFilm', 'Gửi tại lab'), o.get('NgayNhan', ''),
                    o.get('NgayHoanThanh', None), o.get('NgayBanGiao', None),
                    ma_voucher, o.get('TamTinh', 0), o.get('GiamGia', 0),
                    o.get('TongTien', 0), o.get('TrangThaiThanhToan', 'Chưa thanh toán'),
                    o.get('HinhThucThanhToan', None), o.get('LinkThuMucHinhAnh', None),
                    o.get('TrangThaiDH', 'Chờ tiếp nhận')
                ))
            except Exception as e:
                print(f"❌ Lỗi insert đơn {o.get('MaDH')}: {e}")
                skipped_orders += 1

        conn.commit()
        print(f"✅ Đã nạp {len(orders) - skipped_orders} đơn hàng (bỏ qua {skipped_orders} đơn bị lỗi)")

        # ==================== 7. CHI_TIET_FILM ====================
        print("\n📦 Đang nạp CHI_TIET_FILM...")
        with open(DB_DIR / "chi_tiet_film.json", 'r', encoding='utf-8') as f:
            films = json.load(f)

        # Lấy danh sách MaDH hợp lệ từ DON_HANG
        cursor.execute("SELECT MaDH FROM DON_HANG")
        valid_order_ids = [row[0] for row in cursor.fetchall()]

        skipped_films = 0
        for f in films:
            ma_dh = f.get('MaDH', '')
            ma_dv = f.get('MaDV', '')

            # KIỂM TRA ĐƠN HÀNG
            if ma_dh not in valid_order_ids:
                print(f"⚠️ Đơn hàng '{ma_dh}' không tồn tại, bỏ qua film {f.get('MaChiTietFilm')}")
                skipped_films += 1
                continue

            # KIỂM TRA DỊCH VỤ
            if ma_dv not in valid_service_ids:
                print(f"⚠️ Dịch vụ '{ma_dv}' không tồn tại, bỏ qua film {f.get('MaChiTietFilm')}")
                skipped_films += 1
                continue

            try:
                cursor.execute("""
                    INSERT INTO CHI_TIET_FILM (MaChiTietFilm, MaDH, MaDV, TenFilm, KieuFilm,
                                              MaVachRoll, PhuThu, ThanhTien, TrangThaiXuLy,
                                              LinkAnhChiTiet, NhanAmBan)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    f.get('MaChiTietFilm', ''), ma_dh, ma_dv,
                    f.get('TenFilm', ''), f.get('KieuFilm', ''), f.get('MaVachRoll', ''),
                    f.get('PhuThu', 0), f.get('ThanhTien', 0), f.get('TrangThaiXuLy', 'Chờ tráng'),
                    f.get('LinkAnhChiTiet', None), f.get('NhanAmBan', 0)
                ))
            except Exception as e:
                print(f"❌ Lỗi insert film {f.get('MaChiTietFilm')}: {e}")
                skipped_films += 1

        conn.commit()
        print(f"✅ Đã nạp {len(films) - skipped_films} film (bỏ qua {skipped_films} film bị lỗi)")

        # ==================== 8. CHI_TIET_DV_CONG_THEM ====================
        print("\n📦 Đang nạp CHI_TIET_DV_CONG_THEM...")
        dvct_path = DB_DIR / "chi_tiet_dv_cong_them.json"
        if dvct_path.exists():
            with open(dvct_path, 'r', encoding='utf-8') as f:
                dvct_list = json.load(f)

            # Lấy danh sách MaChiTietFilm hợp lệ
            cursor.execute("SELECT MaChiTietFilm FROM CHI_TIET_FILM")
            valid_film_ids = [row[0] for row in cursor.fetchall()]

            skipped_dvct = 0
            for d in dvct_list:
                ma_film = d.get('MaChiTietFilm', '')
                ma_dvct = d.get('MaDVCT', '')

                if ma_film not in valid_film_ids:
                    print(f"⚠️ Film '{ma_film}' không tồn tại, bỏ qua DVCT {ma_dvct}")
                    skipped_dvct += 1
                    continue
                if ma_dvct not in valid_extra_ids:
                    print(f"⚠️ DVCT '{ma_dvct}' không tồn tại, bỏ qua cho film {ma_film}")
                    skipped_dvct += 1
                    continue

                try:
                    cursor.execute("""
                        INSERT INTO CHI_TIET_DV_CONG_THEM (MaChiTietFilm, MaDVCT)
                        VALUES (?, ?)
                    """, (ma_film, ma_dvct))
                except Exception as e:
                    print(f"❌ Lỗi insert DVCT: {e}")
                    skipped_dvct += 1

            conn.commit()
            print(f"✅ Đã nạp {len(dvct_list) - skipped_dvct} chi tiết DVCT (bỏ qua {skipped_dvct} bị lỗi)")
        else:
            print("⚠️ Không tìm thấy chi_tiet_dv_cong_them.json - Bỏ qua")

        print("\n" + "=" * 60)
        print("✅ MIGRATE HOÀN TẤT!")
        print("=" * 60)

        # Thống kê
        cursor.execute("""
            SELECT 
                (SELECT COUNT(*) FROM KHACH_HANG) as customers,
                (SELECT COUNT(*) FROM NHAN_VIEN) as staffs,
                (SELECT COUNT(*) FROM DICH_VU) as services,
                (SELECT COUNT(*) FROM DICH_VU_CONG_THEM) as extra,
                (SELECT COUNT(*) FROM VOUCHER) as vouchers,
                (SELECT COUNT(*) FROM DON_HANG) as orders,
                (SELECT COUNT(*) FROM CHI_TIET_FILM) as films,
                (SELECT COUNT(*) FROM CHI_TIET_DV_CONG_THEM) as dvct
        """)
        row = cursor.fetchone()
        print("\n📊 THỐNG KÊ DỮ LIỆU TRONG SQL:")
        print(f"   Khách hàng: {row[0]}")
        print(f"   Nhân viên: {row[1]}")
        print(f"   Dịch vụ: {row[2]}")
        print(f"   DV cộng thêm: {row[3]}")
        print(f"   Voucher: {row[4]}")
        print(f"   Đơn hàng: {row[5]}")
        print(f"   Film: {row[6]}")
        print(f"   Chi tiết DVCT: {row[7]}")

        return True

    except Exception as e:
        conn.rollback()
        print(f"❌ Lỗi: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    migrate_all()