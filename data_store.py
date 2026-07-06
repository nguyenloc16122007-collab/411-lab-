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
    path.parent.mkdir(parents=True,exist_ok=True)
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
        position = (
                as_text(employee.get("position"))
                or as_text(raw.get("ChucVu"))
        )

        raw.update({
            "MaNV": as_text(employee.get("id")),
            "TenNV": as_text(employee.get("name")),
            "ChucVu": position,
            "TenDangNhap": as_text(employee.get("username")),
            "MatKhau": as_text(employee.get("password")),
        })
        raw_staffs.append(raw)
    save_staffs(raw_staffs)


def customer_to_account(customer):
    return {
        "id": as_text(customer.get("MaKH")),
        "name": as_text(customer.get("HoTen")),
        "phone": as_text(customer.get("SoDienThoai")),
        "password": as_text(customer.get("MatKhau")),
        "email": as_text(customer.get("Email")),
        "address": as_text(customer.get("DiaChi")),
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
        "role": role,
        "position": position,
        "raw": staff,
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
    raw_customer["MatKhau"] = as_text(customer.get("password"))
    customers.append(raw_customer)
    save_customers(customers)
    return customer_to_account(raw_customer)

def load_orders():
    raw_orders = read_json(ORDERS_PATH, [])
    raw_films = read_json(FILMS_PATH, [])
    films_by_order = {}
    for film in raw_films:
        order_id = as_text(film.get("MaDH"))
        films_by_order.setdefault(order_id, []).append(dict(film))

    orders = []
    for order in raw_orders:
        order=dict(order)
        order["films"]=films_by_order.get(as_text(order.get("MaDH")), [])
        orders.append(order)
    return {"orders": orders}

def save_orders(data):
    orders = data.get("orders", []) if isinstance(data, dict) else []
    raw_orders = []
    raw_films = []

    for order in orders:
        order_id = as_text(order.get("MaDH"))
        raw_order = {k: v for k, v in order.items() if k != "films"}
        raw_orders.append(raw_order)

        for film in order.get("films", []):
            raw_film = dict(film)
            raw_film["MaDH"] = order_id
            raw_films.append(raw_film)

    write_json(ORDERS_PATH, raw_orders)
    write_json(FILMS_PATH, raw_films)

def generate_order_id():
    return next_id("DH", [order.get("MaDH") for order in read_json(ORDERS_PATH, [])])

def generate_film_id():
    return next_id("CTF", [film.get("MaChiTietFilm") for film in read_json(FILMS_PATH, [])])

def generate_barcode():
    return next_id("ROLL", [film.get("MaVachRoll") for film in read_json(FILMS_PATH, [])], width=6)