@echo off
title 411+ Lab - Setup Database
color 0A

echo ========================================
echo   411+ Lab - Cau hinh va nap du lieu
echo ========================================
echo.

echo Kiem tra ket noi SQL Server...
echo.
python -c "from sql_config import test_connection" 2>nul
if errorlevel 1 (
    echo [!] Chua cai Python hoac thieu package!
    echo.
    echo Dang cai dat cac package can thiet...
    echo.
    pip install pyodbc
    echo.
)

echo.
echo NAP DU LIEU MAU VAO SQL SERVER
echo ================================
echo.
python -c "from migrate_data import migrate_all_data"

echo.
echo ========================================
echo   HOAN TAT! He thong san sang su dung.
echo ========================================
echo.
pause