"""Dữ liệu mẫu cửa hàng thời trang, chỉ tạo khi database còn trống."""
from decimal import Decimal

from app.dao import CategoryDAO, OrderDAO, ProductDAO, UserDAO
from app.models import Category, Order, OrderItem, Product, User


def seed_if_empty(db) -> bool:
    categories, products = CategoryDAO(db), ProductDAO(db)
    users, orders = UserDAO(db), OrderDAO(db)
    if categories.count() > 0 or products.count() > 0:
        return False

    fashion = categories.create(Category(name="Thời trang", thumbnail="fashion.png"))
    shoes = categories.create(Category(name="Giày dép", thumbnail="shoes.png"))
    watches = categories.create(Category(name="Đồng hồ", thumbnail="watch.png"))

    shirt = products.create(Product(
        name="Áo thun basic", description="Cotton 100%, size M", price=Decimal("199000"),
        quantity=40, view=0, category_id=fashion.id))
    products.create(Product(
        name="Quần jean ống đứng", description="Size 30, màu xanh đậm",
        price=Decimal("499000"), quantity=25, view=0, category_id=fashion.id))
    sneaker = products.create(Product(
        name="Giày sneaker trắng", description="Size 42, đế êm", price=Decimal("899000"),
        quantity=15, view=0, category_id=shoes.id))
    products.create(Product(
        name="Đồng hồ dây da", description="Mặt 40mm, chống nước nhẹ",
        price=Decimal("1499000"), quantity=6, view=0, category_id=watches.id))

    users.create(User(email="admin@quanstore.local", password="123456", role="admin"))
    customer = users.create(User(email="khach@example.com", password="123456", role="user"))

    orders.create_with_items(
        Order(code="ORD-DEMO-001", status="pending", user_id=customer.id),
        [OrderItem(quantity=2, order_id=0, product_id=shirt.id),
         OrderItem(quantity=1, order_id=0, product_id=sneaker.id)])
    return True
