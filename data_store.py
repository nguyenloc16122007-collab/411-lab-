import json
from pathlib import Path
import sql_sync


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

def load_customers():
    return read_json(CUSTOMERS_PATH, [])

def save_customers(customers):
    write_json(CUSTOMERS_PATH, customers)
    if customers and isinstance(customers, list):
        try:
            sql_sync.sync_new_customer(customers[-1])
        except Exception as e:
            print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Khách hàng: {e}")

def load_staffs():
    return read_json(STAFFS_PATH, [])

def save_staffs(staffs):
    write_json(STAFFS_PATH, staffs)
    if staffs and isinstance(staffs, list):
        try:
            sql_sync.sync_new_staff(staffs[-1])
        except Exception as e:
            print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Nhân Viên: {e}")

def load_services():
    data = read_json(SERVICES_PATH, [])
    if isinstance(data, list):
        return {"services": data}
    return data

def save_services(services):
    if isinstance(services, dict):
        services_list = services.get("services", [])
    else:
        services_list = services

    write_json(SERVICES_PATH, services_list)
    try:
        sql_sync.sync_new_service(services_list[-1] if services_list else {})
    except Exception as e:
        print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Dịch vụ: {e}")

def load_extra_services():
    return read_json(EXTRA_SERVICES_PATH, [])

def save_extra_services(extra_services):
    write_json(EXTRA_SERVICES_PATH, extra_services)
    if extra_services and isinstance(extra_services, list):
        try:
            sql_sync.sync_new_extra_service(extra_services[-1])
        except Exception as e:
            print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Dịch vụ cộng thêm: {e}")

def load_sub_services():
    return load_extra_services()

def load_vouchers():
    return read_json(VOUCHERS_PATH, [])

def save_vouchers(vouchers):
    write_json(VOUCHERS_PATH, vouchers)

def load_accounts():
    return {"employees": load_staffs()}

def save_accounts(data):
    employees = data.get("employees", []) if isinstance(data, dict) else []
    raw_staffs = []
    for employee in employees:
        if isinstance(employee, dict):
            raw_staffs.append({
                "MaNV": as_text(employee.get("MaNV") or employee.get("id")),
                "TenNV": as_text(employee.get("TenNV") or employee.get("name")),
                "TenDangNhap": as_text(employee.get("TenDangNhap") or employee.get("username")),
                "MatKhau": as_text(employee.get("MatKhau") or employee.get("password")),
                "ChucVu": as_text(employee.get("ChucVu") or employee.get("role") or "Nhân viên tiếp nhận"),
            })
    save_staffs(raw_staffs)

def add_customer(customer):
    customers = load_customers()
    customer_id = as_text(customer.get("MaKH")) or next_id("KH", [item.get("MaKH") for item in customers])
    raw_customer = {
        "MaKH": customer_id,
        "HoTen": as_text(customer.get("HoTen") or customer.get("name")),
        "SoDienThoai": as_text(customer.get("SoDienThoai") or customer.get("phone")),
        "Email": as_text(customer.get("Email") or customer.get("email")),
        "DiaChi": as_text(customer.get("DiaChi") or customer.get("address") or ""),  # <-- THÊM
        "MatKhau": as_text(customer.get("MatKhau") or customer.get("password")),
    }
    customers.append(raw_customer)
    save_customers(customers)
    return raw_customer

def load_orders():
    raw_orders = read_json(ORDERS_PATH, [])
    raw_films = read_json(FILMS_PATH, [])
    if not isinstance(raw_orders, list):
        raw_orders = []
    if not isinstance(raw_films, list):
        raw_films = []

    films_by_order = {}
    for film in raw_films:
        if isinstance(film, dict):
            order_id = as_text(film.get("MaDH"))
            if order_id not in films_by_order:
                films_by_order[order_id] = []
            films_by_order[order_id].append(film)

    orders = []
    for order in raw_orders:
        if isinstance(order, dict):
            order_copy = dict(order)
            order_copy["films"] = films_by_order.get(as_text(order.get("MaDH")), [])
            orders.append(order_copy)
    return {"orders": orders}

def save_orders(data):
    if isinstance(data, dict):
        orders = data.get("orders", [])
    else:
        orders = data
    if not isinstance(orders, list):
        orders = []
    raw_orders = []
    raw_films = []

    extra_service_records = []

    for order in orders:
        if isinstance(order, dict):
            order_copy = {k: v for k, v in order.items() if k != "films"}
            raw_orders.append(order_copy)
        for film in order.get("films", []):
            if isinstance(film, dict):
                film_copy = dict(film)
                raw_films.append(film_copy)
                extra_ids = film_copy.get("MaDVCTs", [])
                for extra_id in extra_ids:
                    if extra_id:
                        extra_service_records.append({
                            "MaChiTietFilm": film_copy.get("MaChiTietFilm"),
                            "MaDVCT": extra_id
                        })

    write_json(ORDERS_PATH, raw_orders)
    write_json(FILMS_PATH, raw_films)
    try:
        sql_sync.sync_orders_and_films(raw_orders, raw_films)
    except Exception as e:
        print(f"⚠️ [SQL SYNC ERROR] Lỗi đồng bộ Đơn Hàng/Film: {e}")

def generate_order_id():
    orders = read_json(ORDERS_PATH, [])
    return next_id("DH", [order.get("MaDH") for order in orders if isinstance(order, dict)])

def generate_film_id():
    films = read_json(FILMS_PATH, [])
    return next_id("CTF", [film.get("MaChiTietFilm") for film in films if isinstance(film, dict)])

def generate_barcode():
    films = read_json(FILMS_PATH, [])
    return next_id("ROLL", [film.get("MaVachRoll") for film in films if isinstance(film, dict)], width=6)

def next_id(prefix, values, width=3):
    max_number = 0
    for value in values:
        text = as_text(value)
        if text.startswith(prefix) and text[len(prefix):].isdigit():
            max_number = max(max_number, int(text[len(prefix):]))
    return f"{prefix}{max_number + 1:0{width}d}"