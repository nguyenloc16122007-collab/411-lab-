import data_store

def test_connection():
    try:
        # Kiểm tra kết nối và đọc dữ liệu
        customers = data_store.load_customers()
        print(f"✅ Kết nối thành công! Có {len(customers)} khách hàng.")

        staffs = data_store.load_staffs()
        print(f"✅ Có {len(staffs)} nhân viên.")

        services = data_store.load_services()
        if isinstance(services, dict):
            services_list = services.get("services", [])
        else:
            services_list = services
        print(f"✅ Có {len(services_list)} dịch vụ.")

        orders_data = data_store.load_orders()
        orders = orders_data.get("orders", []) if isinstance(orders_data, dict) else []
        print(f"✅ Có {len(orders)} đơn hàng.")

        print("\n🎉 Hệ thống đã sẵn sàng! Dữ liệu đang được lưu trên SQL Server.")
        return True

    except Exception as e:
        print(f"❌ Lỗi kết nối: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_connection()