import pyodbc

class DatabaseConfig:
    SERVER = r"DESKTOP-6VJE586\SQLEXPRESS"
    DATABASE = "411plusLAB"
    DRIVER = "{ODBC Driver 17 for SQL Server}"

    @classmethod
    def get_connection_string(cls, trusted_connection=True, username=None, password=None):
        if trusted_connection:
            return f"DRIVER={cls.DRIVER};SERVER={cls.SERVER};DATABASE={cls.DATABASE};Trusted_Connection=yes;"
        else:
            return f"DRIVER={cls.DRIVER};SERVER={cls.SERVER};DATABASE={cls.DATABASE};UID={username};PWD={password};"

    @classmethod
    def get_connection(cls, trusted_connection=True, username=None, password=None):
        conn_str = cls.get_connection_string(trusted_connection, username, password)
        return pyodbc.connect(conn_str)