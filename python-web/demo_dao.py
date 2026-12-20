"""Demo chạy thử toàn bộ DAO: python demo_dao.py

Mặc định dùng SQLite (demo.db) nên chạy ngay không cần cài gì.
Muốn chạy với MySQL: import schema_mysql.sql, copy .env.example thành .env
và sửa thông tin kết nối, rồi chạy lại file này.
"""
import time
from decimal import Decimal

from app.dao import CategoryDAO, OrderDAO, OrderItemDAO, ProductDAO, UserDAO
from app.db import Database
from app.models import Category, Order, OrderItem, Product, User


def main() -> None:
    db = Database()
    if db.engine == "sqlite":
        db.init_schema()

    users, categories = UserDAO(db), CategoryDAO(db)
    products, orders, items = ProductDAO(db), OrderDAO(db), OrderItemDAO(db)

    suffix = int(time.time())  # tránh trùng email/code khi chạy demo nhiều lần

    # 1. Tạo user + category + product
    user = users.create(User(email=f"bao{suffix}@example.com",
                             password="123456", role="admin"))
    print("User:", user)
    print("Tìm theo email:", users.find_by_email(user.email))

    category = categories.create(Category(name="Điện thoại", thumbnail="phone.png"))
    phone = products.create(Product(
        name="iPhone 15", description="Bản 128GB", price=Decimal("19990000"),
        quantity=10, view=0, category_id=category.id))
    case = products.create(Product(
        name="Ốp lưng iPhone 15", description=None, price=Decimal("199000"),
        quantity=50, view=0, category_id=category.id))
    print("Products:", products.find_by_category(category.id))
    print("Tìm 'ốp':", products.search_by_name("Ốp"))

    products.increase_view(phone.id)
    print("View sau khi tăng:", products.find_by_id(phone.id).view)

    # 2. Đặt hàng: tạo đơn + dòng hàng + trừ tồn kho trong 1 transaction
    order = orders.create_with_items(
        Order(code=f"ORD-{suffix}", status="pending", user_id=user.id),
        [OrderItem(quantity=1, order_id=0, product_id=phone.id),
         OrderItem(quantity=2, order_id=0, product_id=case.id)],
    )
    print("Order:", orders.find_by_code(order.code))
    print("Chi tiết đơn:", orders.get_order_detail(order.id))
    print("Tổng tiền:", items.total_amount(order.id))
    print("Tồn kho iPhone còn:", products.find_by_id(phone.id).quantity)

    # 3. Đặt quá tồn kho -> lỗi và rollback, không tạo đơn dở dang
    try:
        orders.create_with_items(
            Order(code=f"ORD-FAIL-{suffix}", status="pending", user_id=user.id),
            [OrderItem(quantity=999, order_id=0, product_id=phone.id)],
        )
    except ValueError as e:
        print("Đặt hàng thất bại (đúng kỳ vọng):", e)
    print("Đơn lỗi có tồn tại không:", orders.find_by_code(f"ORD-FAIL-{suffix}"))

    # 4. Cập nhật trạng thái + liệt kê
    orders.update_status(order.id, "shipped")
    print("Đơn của user:", orders.find_by_user(user.id))
    print("Tổng số product:", products.count())


if __name__ == "__main__":
    main()
