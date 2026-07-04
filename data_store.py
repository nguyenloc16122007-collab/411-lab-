import hashlib
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "db_test"

CUSTOMERS_PATH = DB_DIR / "customers.json"
STAFFS_PATH = DB_DIR / "staffs.json"
SERVICES_PATH = DB_DIR / "dich_vu.json"
EXTRA_SERVICES_PATH = DB_DIR / "dich_vu_cong_them.json"
ORDERS_PATH = DB_DIR / "don_hang.json"
FILMS_PATH = DB_DIR / "chi_tiet_film.json"
VOUCHERS_PATH = DB_DIR / "voucher.json"


def read_json(path: Path, default):
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, data):
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def as_text(value, default=""):
    if value is None:
        return default
    return str(value)


def as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def as_list(value):
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [item.strip() for item in str(value).split(",") if item.strip()]


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def first_list_value(item, keys):
    for key in keys:
        values = as_list(item.get(key))
        if values:
            return values
    return []


def date_to_datetime(value):
    text = as_text(value)
    if not text:
        return ""
    if len(text) == 10:
        return f"{text} 00:00:00"
    return text


def datetime_to_date(value):
    text = as_text(value)
    return text[:10] if text else None


def datetime_to_storage(value):
    text = as_text(value)
    return text or None


def load_customers():
    return read_json(CUSTOMERS_PATH, [])


def save_customers(customers):
    write_json(CUSTOMERS_PATH, customers)


def load_staffs():
    return read_json(STAFFS_PATH, [])


def save_staffs(staffs):
    write_json(STAFFS_PATH, staffs)


def load_services():
    services = []
    for service in read_json(SERVICES_PATH, []):
        services.append({
            "id": as_text(service.get("MaDV")),
            "name": as_text(service.get("TenDV")),
            "chemical_type": as_text(service.get("LoaiHoaChat")),
            "film_type": as_text(service.get("KhoFilm")),
            "price": as_int(service.get("GiaGoc")),
            "estimated_time": as_text(service.get("ThoiGianDuKien")),
            "status": as_text(service.get("TrangThai")) or "active",
            "raw": service,
        })
    return {"services": services, "extra_services": load_extra_services()["extra_services"]}


def save_services(services_data):
    raw_services = []
    for service in services_data.get("services", []):
        raw_services.append({
            "MaDV": as_text(service.get("id")),
            "TenDV": as_text(service.get("name")),
            "LoaiHoaChat": as_text(service.get("chemical_type")),
            "KhoFilm": as_text(service.get("film_type")),
            "GiaGoc": as_int(service.get("price")),
            "ThoiGianDuKien": as_text(service.get("estimated_time")),
            "TrangThai": as_text(service.get("status")) or "active",
        })
    write_json(SERVICES_PATH, raw_services)


def load_extra_services():
    extra_services = []
    for service in read_json(EXTRA_SERVICES_PATH, []):
        extra_services.append({
            "id": as_text(service.get("MaDVCT")),
            "name": as_text(service.get("TenDVCT")),
            "price": as_int(service.get("GiaCongThem")),
            "raw": service,
        })
    return {"extra_services": extra_services}


def load_vouchers():
    return read_json(VOUCHERS_PATH, [])


def save_vouchers(vouchers):
    write_json(VOUCHERS_PATH, vouchers)


def save_accounts(data):
    employees = data.get("employees", []) if isinstance(data, dict) else []
    raw_staffs = []
    for employee in employees:
        raw = dict(employee.get("raw") or {})
        role = as_text(employee.get("role"))
        position = as_text(employee.get("position"))
        if not position:
            position = "Quản trị viên" if role == "admin" else "Nhân viên"
        password_hash = as_text(employee.get("password_hash"))
        legacy_password = as_text(employee.get("password"))
        if not password_hash and legacy_password:
            password_hash = hash_password(legacy_password)

        raw.update({
            "MaNV": as_text(employee.get("id")),
            "TenNV": as_text(employee.get("name")),
            "ChucVu": position,
            "TenDangNhap": as_text(employee.get("username")),
        })
        if password_hash:
            raw["password_hash"] = password_hash
            raw.pop("MatKhau", None)
        elif legacy_password:
            raw["MatKhau"] = legacy_password
        if employee.get("phone"):
            raw["SoDienThoai"] = as_text(employee.get("phone"))
        if employee.get("email"):
            raw["Email"] = as_text(employee.get("email"))
        if employee.get("status"):
            raw["TrangThai"] = as_text(employee.get("status"))
        raw_staffs.append(raw)
    save_staffs(raw_staffs)


def customer_to_account(customer):
    return {
        "id": as_text(customer.get("MaKH")),
        "name": as_text(customer.get("HoTen")),
        "phone": as_text(customer.get("SoDienThoai")),
        "email": as_text(customer.get("Email")),
        "address": as_text(customer.get("DiaChi")),
        "password_hash": as_text(customer.get("password_hash")),
        "role": "customer",
        "raw": customer,
    }


def staff_to_account(staff):
    position = as_text(staff.get("ChucVu"))
    username = as_text(staff.get("TenDangNhap"))
    position_key = position.lower()
    username_key = username.lower()
    role = "admin" if (
        "quản trị" in position_key
        or "admin" in position_key
        or username_key.startswith("quantri")
        or username_key.startswith("admin")
    ) else "staff"
    return {
        "id": as_text(staff.get("MaNV")),
        "name": as_text(staff.get("TenNV")),
        "username": username,
        "password": as_text(staff.get("MatKhau")),
        "password_hash": as_text(staff.get("password_hash")),
        "phone": as_text(staff.get("SoDienThoai")),
        "email": as_text(staff.get("Email")),
        "status": as_text(staff.get("TrangThai")) or "active",
        "role": role,
        "position": position,
        "raw": staff,
    }


def load_accounts():
    return {
        "customers": [customer_to_account(customer) for customer in load_customers()],
        "employees": [staff_to_account(staff) for staff in load_staffs()],
    }


def next_id(prefix, values, width=3):
    max_number = 0
    for value in values:
        text = as_text(value)
        if text.startswith(prefix) and text[len(prefix):].isdigit():
            max_number = max(max_number, int(text[len(prefix):]))
    return f"{prefix}{max_number + 1:0{width}d}"


def add_customer(customer):
    customers = load_customers()
    customer_id = as_text(customer.get("id")) or next_id("KH", [item.get("MaKH") for item in customers])
    raw_customer = {
        "MaKH": customer_id,
        "HoTen": as_text(customer.get("name")),
        "SoDienThoai": as_text(customer.get("phone")),
        "Email": as_text(customer.get("email")),
        "DiaChi": as_text(customer.get("address")),
    }
    if customer.get("password_hash"):
        raw_customer["password_hash"] = customer.get("password_hash")
    customers.append(raw_customer)
    save_customers(customers)
    return customer_to_account(raw_customer)


def build_lookup(items, key):
    return {as_text(item.get(key)): item for item in items}


def normalize_order_status(status):
    status_map = {
        "Chờ lab tiếp nhận": "Chờ tiếp nhận",
        "Chờ bàn giao": "Đã hoàn thành",
        "Đã tiếp nhận": "Đang xử lý",
        "Đã giao ảnh": "Đã lưu kho",
    }
    return status_map.get(as_text(status), as_text(status))


def load_orders():
    raw_orders = read_json(ORDERS_PATH, [])
    raw_films = read_json(FILMS_PATH, [])
    customers_by_id = build_lookup(load_customers(), "MaKH")
    staffs_by_id = build_lookup(load_staffs(), "MaNV")
    services_by_id = build_lookup(read_json(SERVICES_PATH, []), "MaDV")
    extra_services_by_id = {
        as_text(service.get("id")): service
        for service in load_extra_services().get("extra_services", [])
    }

    films_by_order = {}
    for film in raw_films:
        order_id = as_text(film.get("MaDH"))
        service = services_by_id.get(as_text(film.get("MaDV")), {})
        extra_service_ids = first_list_value(film, [
            "extra_service_ids",
            "sub_service_ids",
            "extra_services",
            "sub_services",
            "service_extras",
            "MaDVCTs",
            "MaDVCT",
            "DichVuCongThemIds",
        ])
        extra_service_names = first_list_value(film, [
            "extra_service_names",
            "sub_service_names",
            "TenDVCTs",
            "TenDVCT",
            "DichVuCongThemNames",
        ])
        if not extra_service_names and extra_service_ids:
            extra_service_names = [
                as_text(extra_services_by_id.get(as_text(extra_id), {}).get("name"))
                for extra_id in extra_service_ids
            ]
        films_by_order.setdefault(order_id, []).append({
            "id": as_text(film.get("MaChiTietFilm")),
            "barcode": as_text(film.get("MaVachRoll")),
            "film_name": as_text(film.get("TenFilm")),
            "film_type": as_text(film.get("KieuFilm")),
            "service_id": as_text(film.get("MaDV")),
            "service_name": as_text(service.get("TenDV")) or as_text(film.get("MaDV")),
            "extra_service_ids": [as_text(extra_id) for extra_id in extra_service_ids if as_text(extra_id)],
            "extra_service_names": [as_text(name) for name in extra_service_names if as_text(name)],
            "receive_negative": bool(as_int(film.get("NhanAmBan"))),
            "status": as_text(film.get("TrangThaiXuLy")),
            "drive_link": as_text(film.get("LinkAnhChiTiet")),
            "note": "",
            "price": as_int(film.get("ThanhTien")),
            "surcharge": as_int(film.get("PhuThu")),
        })

    orders = []
    for order in raw_orders:
        customer = customers_by_id.get(as_text(order.get("MaKH")), {})
        staff_id = as_text(order.get("MaNV"))
        staff = staffs_by_id.get(staff_id, {})
        status = normalize_order_status(order.get("TrangThaiDH"))
        if staff_id and status == "Chờ tiếp nhận":
            status = "Đang xử lý"
        source = "customer_online" if status == "Chờ tiếp nhận" and not staff_id else "staff_counter"
        films = films_by_order.get(as_text(order.get("MaDH")), [])
        subtotal = as_int(order.get("TamTinh"))
        discount = as_int(order.get("GiamGia"))
        total = as_int(order.get("TongTien"))
        film_total = sum(as_int(film.get("price")) for film in films)
        if subtotal <= 0:
            subtotal = film_total if film_total > 0 else total
        if discount <= 0 and as_text(order.get("MaVoucher")) and subtotal > total:
            discount = subtotal - total

        orders.append({
            "id": as_text(order.get("MaDH")),
            "customer_id": as_text(order.get("MaKH")),
            "customer_name": as_text(customer.get("HoTen")),
            "customer_phone": as_text(customer.get("SoDienThoai")),
            "customer_email": as_text(customer.get("Email")),
            "customer_address": as_text(customer.get("DiaChi")),
            "staff_id": staff_id,
            "staff_name": as_text(staff.get("TenNV")),
            "created_at": date_to_datetime(order.get("NgayNhan")),
            "received_at": date_to_datetime(order.get("NgayNhan")) if staff_id else "",
            "completed_at": date_to_datetime(order.get("NgayHoanThanh")),
            "delivered_at": date_to_datetime(order.get("NgayBanGiao") or order.get("delivered_at")),
            "source": source,
            "status": status,
            "payment_status": as_text(order.get("TrangThaiThanhToan")),
            "payment_method": as_text(order.get("HinhThucThanhToan")),
            "delivery_type": as_text(order.get("HinhThucGuiFilm")),
            "voucher": as_text(order.get("MaVoucher")),
            "subtotal": subtotal,
            "discount": discount,
            "total": total,
            "drive_link": as_text(order.get("LinkThuMucHinhAnh")),
            "note": "",
            "films": films,
        })
    return {"orders": orders}


def save_orders(data):
    orders = data.get("orders", []) if isinstance(data, dict) else []
    raw_orders = []
    raw_films = []

    for order in orders:
        order_id = as_text(order.get("id"))
        staff_id = as_text(order.get("staff_id"))
        status = normalize_order_status(order.get("status"))
        if staff_id and status == "Chờ tiếp nhận":
            status = "Đang xử lý"
        raw_orders.append({
            "MaDH": order_id,
            "MaKH": as_text(order.get("customer_id")),
            "MaNV": staff_id or None,
            "HinhThucGuiFilm": as_text(order.get("delivery_type")) or "Gửi tại lab",
            "NgayNhan": datetime_to_storage(order.get("received_at") or order.get("created_at")),
            "NgayHoanThanh": datetime_to_date(order.get("completed_at")),
            "NgayBanGiao": datetime_to_storage(order.get("delivered_at")),
            "MaVoucher": as_text(order.get("voucher")) or None,
            "TamTinh": as_int(order.get("subtotal")) or sum(as_int(film.get("price")) for film in order.get("films", [])),
            "GiamGia": as_int(order.get("discount")),
            "TongTien": as_int(order.get("total")),
            "TrangThaiThanhToan": as_text(order.get("payment_status")) or "Chưa thanh toán",
            "HinhThucThanhToan": as_text(order.get("payment_method")) or None,
            "LinkThuMucHinhAnh": as_text(order.get("drive_link")) or None,
            "TrangThaiDH": status,
        })

        for film in order.get("films", []):
            extra_service_ids = as_list(
                film.get("extra_service_ids")
                or film.get("sub_service_ids")
                or film.get("extra_services")
                or film.get("sub_services")
                or film.get("service_extras")
            )
            extra_service_names = as_list(
                film.get("extra_service_names")
                or film.get("sub_service_names")
            )
            raw_films.append({
                "MaChiTietFilm": as_text(film.get("id")),
                "MaDH": order_id,
                "MaDV": as_text(film.get("service_id")),
                "TenFilm": as_text(film.get("film_name")),
                "KieuFilm": as_text(film.get("film_type")),
                "MaVachRoll": as_text(film.get("barcode")),
                "PhuThu": as_int(film.get("surcharge")),
                "ThanhTien": as_int(film.get("price")),
                "TrangThaiXuLy": as_text(film.get("status")),
                "LinkAnhChiTiet": as_text(film.get("drive_link")) or None,
                "NhanAmBan": 1 if film.get("receive_negative") else 0,
                "MaDVCTs": [as_text(extra_id) for extra_id in extra_service_ids if as_text(extra_id)],
                "TenDVCTs": [as_text(name) for name in extra_service_names if as_text(name)],
            })

    write_json(ORDERS_PATH, raw_orders)
    write_json(FILMS_PATH, raw_films)


def generate_order_id():
    return next_id("DH", [order.get("MaDH") for order in read_json(ORDERS_PATH, [])])


def generate_film_id():
    return next_id("CTF", [film.get("MaChiTietFilm") for film in read_json(FILMS_PATH, [])])


def generate_barcode():
    return next_id("ROLL", [film.get("MaVachRoll") for film in read_json(FILMS_PATH, [])], width=6)
