import pyodbc
from pathlib import Path
import json

# ===> SỬA LẠI: THÊM \\ VÀO SERVER <===
SERVER = 'DESKTOP-6VJE586\\SQLEXPRESS'  # <=== THÊM \\ (2 dấu gạch chéo)
DATABASE = '411plusLAB'
USE_WINDOWS_AUTH = True

# NẾU DÙNG SQL AUTHENTICATION, ĐIỀN USERNAME VÀ PASSWORD
SQL_USERNAME = 'sa'
SQL_PASSWORD = 'your_password'

# ==================== HÀM KẾT NỐI ====================
def get_connection_string():
    """Tạo chuỗi kết nối SQL Server"""
    if USE_WINDOWS_AUTH:
        return f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
    else:
        return f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};UID={SQL_USERNAME};PWD={SQL_PASSWORD};'

def get_connection():
    """Tạo và trả về kết nối SQL Server"""
    try:
        conn = pyodbc.connect(get_connection_string(), timeout=30)
        return conn
    except Exception as e:
        print(f"LOI ket noi SQL Server: {e}")
        return None

def test_connection():
    """Kiểm tra kết nối SQL Server"""
    try:
        conn = get_connection()
        if conn:
            print("Ket noi SQL Server thanh cong!")
            conn.close()
            return True
        return False
    except Exception as e:
        print(f"LOI: {e}")
        return False

# ==================== HÀM NẠP JSON ====================
def load_json_to_sql_table(json_file_path: Path, table_name: str, columns: list, clear_table: bool = True):
    """Nạp dữ liệu từ JSON vào bảng SQL"""
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Khong tim thay file: {json_file_path}")
        return False
    except Exception as e:
        print(f"Loi doc file {json_file_path}: {e}")
        return False

    if not data:
        print(f"File {json_file_path} trong")
        return False

    conn = get_connection()
    if not conn:
        return False

    cursor = conn.cursor()
    try:
        if clear_table:
            cursor.execute(f"DELETE FROM {table_name}")

        placeholders = ', '.join(['?' for _ in columns])
        columns_str = ', '.join(columns)

        for item in data:
            values = []
            for col in columns:
                val = item.get(col)
                # xu ly gia tri rong
                if val == "" and col not in ["MaVoucher", "MaNV", "HinhThucThanhToan", "LinkThuMucHinhAnh"]:
                    val = None
                values.append(val)
            cursor.execute(f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders})", values)

        conn.commit()
        print(f"Da nap {len(data)} ban ghi vao bang {table_name}")
        return True

    except Exception as e:
        conn.rollback()
        print(f"Loi khi nap du lieu vao {table_name}: {e}")
        return False
    finally:
        cursor.close()
        conn.close()