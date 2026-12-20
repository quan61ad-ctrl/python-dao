"""Test DAO bằng SQLite tạm: python -m unittest discover -s tests -v"""
import os
import tempfile
import unittest
from decimal import Decimal

# Trỏ DB vào file tạm TRƯỚC khi import app.db
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DB_ENGINE"] = "sqlite"
os.environ["DB_PATH"] = _tmp.name

from app.dao import CategoryDAO, OrderDAO, OrderItemDAO, ProductDAO, UserDAO
from app.db import Database
from app.models import Category, Order, OrderItem, Product, User


class TestDAO(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = Database()
        cls.db.init_schema()
        cls.users, cls.categories = UserDAO(cls.db), CategoryDAO(cls.db)
        cls.products, cls.orders = ProductDAO(cls.db), OrderDAO(cls.db)
        cls.items = OrderItemDAO(cls.db)

        cls.user = cls.users.create(User("a@example.com", "123456", "admin"))
        cls.cat = cls.categories.create(Category("Điện thoại", "phone.png"))
        cls.phone = cls.products.create(Product(
            name="iPhone 15", price=Decimal("19990000"), quantity=5,
            view=0, category_id=cls.cat.id))

    def test_crud_user(self):
        self.assertEqual(self.users.find_by_email("a@example.com").id, self.user.id)
        self.user.role = "user"
        self.assertTrue(self.users.update(self.user))
        self.assertEqual(self.users.find_by_id(self.user.id).role, "user")
        self.assertEqual(len(self.users.find_by_role("user")), 1)

    def test_product_queries(self):
        self.assertEqual(len(self.products.search_by_name("iPhone")), 1)
        self.assertTrue(self.products.increase_view(self.phone.id))
        self.assertEqual(self.products.find_by_id(self.phone.id).view, 1)
        # Trừ quá tồn kho phải thất bại và không đổi số lượng
        before = self.products.find_by_id(self.phone.id).quantity
        self.assertFalse(self.products.decrease_quantity(self.phone.id, 999))
        self.assertEqual(self.products.find_by_id(self.phone.id).quantity, before)

    def test_create_order_with_items(self):
        order = self.orders.create_with_items(
            Order(code="ORD-1", status="pending", user_id=self.user.id),
            [OrderItem(quantity=2, order_id=0, product_id=self.phone.id)])
        self.assertIsNotNone(order.id)
        self.assertEqual(self.products.find_by_id(self.phone.id).quantity,
                         self.phone.quantity - 2)
        self.assertEqual(self.items.total_amount(order.id), Decimal("39980000"))
        detail = self.orders.get_order_detail(order.id)
        self.assertEqual(detail[0]["product_name"], "iPhone 15")

    def test_order_rollback_when_out_of_stock(self):
        with self.assertRaises(ValueError):
            self.orders.create_with_items(
                Order(code="ORD-FAIL", status="pending", user_id=self.user.id),
                [OrderItem(quantity=999, order_id=0, product_id=self.phone.id)])
        # Đơn không được tạo, tồn kho giữ nguyên
        self.assertIsNone(self.orders.find_by_code("ORD-FAIL"))


if __name__ == "__main__":
    unittest.main()
