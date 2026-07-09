import json
from pathlib import Path
from datetime import datetime, date

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "db_test"

CUSTOMERS_PATH = DB_DIR / "customers.json"
STAFFS_PATH = DB_DIR / "staffs.json"
SERVICES_PATH = DB_DIR / "dich_vu.json"
EXTRA_SERVICES_PATH = DB_DIR / "dich_vu_cong_them.json"
ORDERS_PATH = DB_DIR / "don_hang.json"
FILMS_PATH = DB_DIR / "chi_tiet_film.json"
VOUCHERS_PATH = DB_DIR / "voucher.json"
CHI_TIET_DVCT_PATH = DB_DIR / "chi_tiet_dv_cong_them.json"

# ==================== HÀM ĐỌC/GHI JSON ====================
def read_json(path: Path, default):
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default

def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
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

# ==================== CUSTOMERS ====================
def load_customers():
    return read_json(CUSTOMERS_PATH, [])

def save_customers(customers):
    write_json(CUSTOMERS_PATH, customers)

def add_customer(customer):
    customers = load_customers()
    customer_id = as_text(customer.get("MaKH")) or next_id("KH", [item.get("MaKH") for item in customers])
    raw_customer = {
        "MaKH": customer_id,
        "HoTen": as_text(customer.get("HoTen") or customer.get("name")),
        "SoDienThoai": as_text(customer.get("SoDienThoai") or customer.get("phone")),
        "Email": as_text(customer.get("Email") or customer.get("email")),
        "DiaChi": as_text(customer.get("DiaChi") or customer.get("address") or ""),
        "MatKhau": as_text(customer.get("MatKhau") or customer.get("password")),
    }
    customers.append(raw_customer)
    save_customers(customers)
    return raw_customer

# ==================== STAFFS ====================
def load_staffs():
    return read_json(STAFFS_PATH, [])

def save_staffs(staffs):
    write_json(STAFFS_PATH, staffs)

# ==================== SERVICES ====================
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

# ==================== EXTRA SERVICES ====================
def load_extra_services():
    return read_json(EXTRA_SERVICES_PATH, [])

def save_extra_services(extra_services):
    write_json(EXTRA_SERVICES_PATH, extra_services)

def load_sub_services():
    return load_extra_services()

# ==================== VOUCHERS ====================
def load_vouchers():
    return read_json(VOUCHERS_PATH, [])

def save_vouchers(vouchers):
    write_json(VOUCHERS_PATH, vouchers)

# ==================== ORDERS & FILMS ====================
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
            order_id = film.get("MaDH")
            if order_id:
                if order_id not in films_by_order:
                    films_by_order[order_id] = []
                films_by_order[order_id].append(film)

    orders = []
    for order in raw_orders:
        if isinstance(order, dict):
            order_copy = dict(order)
            order_id = order.get("MaDH")
            order_copy["films"] = films_by_order.get(order_id, [])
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

    for order in orders:
        if isinstance(order, dict):
            order_copy = {}
            for k, v in order.items():
                if k == "films":
                    continue
                if isinstance(v, datetime):
                    order_copy[k] = v.strftime("%Y-%m-%d %H:%M:%S")
                elif isinstance(v, date):
                    order_copy[k] = v.strftime("%Y-%m-%d")
                else:
                    order_copy[k] = v
            raw_orders.append(order_copy)

        films = order.get("films", [])
        if isinstance(films, list):
            for film in films:
                if isinstance(film, dict):
                    film_copy = {}
                    for k, v in film.items():
                        if isinstance(v, datetime):
                            film_copy[k] = v.strftime("%Y-%m-%d %H:%M:%S")
                        elif isinstance(v, date):
                            film_copy[k] = v.strftime("%Y-%m-%d")
                        else:
                            film_copy[k] = v
                    if not film_copy.get("MaDH") and order.get("MaDH"):
                        film_copy["MaDH"] = order.get("MaDH")
                    raw_films.append(film_copy)

    write_json(ORDERS_PATH, raw_orders)
    write_json(FILMS_PATH, raw_films)

# ==================== CHI_TIET_DV_CONG_THEM ====================
def load_chi_tiet_dvct():
    return read_json(CHI_TIET_DVCT_PATH, [])

def save_chi_tiet_dvct(chi_tiet_dvct_list):
    write_json(CHI_TIET_DVCT_PATH, chi_tiet_dvct_list)

def add_chi_tiet_dvct(ma_chi_tiet_film: str, ma_dvct: str):
    chi_tiet_list = load_chi_tiet_dvct()
    for item in chi_tiet_list:
        if item.get("MaChiTietFilm") == ma_chi_tiet_film and item.get("MaDVCT") == ma_dvct:
            return False
    chi_tiet_list.append({
        "MaChiTietFilm": ma_chi_tiet_film,
        "MaDVCT": ma_dvct
    })
    save_chi_tiet_dvct(chi_tiet_list)
    return True

def remove_chi_tiet_dvct(ma_chi_tiet_film: str, ma_dvct: str):
    chi_tiet_list = load_chi_tiet_dvct()
    chi_tiet_list = [
        item for item in chi_tiet_list
        if not (item.get("MaChiTietFilm") == ma_chi_tiet_film and item.get("MaDVCT") == ma_dvct)
    ]
    save_chi_tiet_dvct(chi_tiet_list)
    return True

def get_chi_tiet_dvct_by_film(ma_chi_tiet_film: str):
    chi_tiet_list = load_chi_tiet_dvct()
    return [
        item.get("MaDVCT") for item in chi_tiet_list
        if item.get("MaChiTietFilm") == ma_chi_tiet_film
    ]

# ==================== ID GENERATORS ====================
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

# ==================== FILMS HELPER ====================
def load_films():
    return read_json(FILMS_PATH, [])

def save_films(films):
    write_json(FILMS_PATH, films)

def get_films_by_order(order_id: str):
    all_films = load_films()
    return [film for film in all_films if isinstance(film, dict) and film.get("MaDH") == order_id]