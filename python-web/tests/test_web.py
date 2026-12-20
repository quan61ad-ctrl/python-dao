"""Test ứng dụng Web bằng Flask test client (không cần mở trình duyệt)."""
import os
import tempfile
import unittest

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DB_ENGINE"] = "sqlite"
os.environ["DB_PATH"] = _tmp.name

from app.dao import CategoryDAO, OrderDAO, ProductDAO
from app.db import Database
from app.web import create_app


class TestWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # DB riêng, sạch, để dữ liệu mẫu được tạo và không lẫn với test DAO
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        os.environ["DB_PATH"] = tmp.name
        cls.db = Database()
        cls.app = create_app(db=cls.db, config={"TESTING": True, "CSRF_ENABLED": False})
        cls.client = cls.app.test_client()

    def test_dashboard_and_lists(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Quản lý Quan Store", res.get_data(as_text=True))
        for path in ("/products", "/categories", "/users", "/orders",
                     "/order-items", "/checkout"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        body = self.client.get("/products").get_data(as_text=True)
        self.assertIn("Áo thun basic", body)
        body = self.client.get("/products?q=sneaker").get_data(as_text=True)
        self.assertIn("Giày sneaker trắng", body)
        self.assertNotIn("Áo thun basic", body)

    def test_category_crud_via_web(self):
        categories = CategoryDAO(self.db)
        before = categories.count()
        res = self.client.post("/categories/new",
                               data={"name": "Tai nghe", "thumbnail": "hp.png"})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(categories.count(), before + 1)
        created = categories.find_by_name("Tai nghe")

        res = self.client.post(f"/categories/{created.id}/edit",
                               data={"name": "Tai nghe Bluetooth", "thumbnail": "hp.png"})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(categories.find_by_id(created.id).name, "Tai nghe Bluetooth")

        res = self.client.post(f"/categories/{created.id}/delete")
        self.assertEqual(res.status_code, 302)
        self.assertIsNone(categories.find_by_id(created.id))

    def test_checkout_creates_order_and_decreases_stock(self):
        products, orders = ProductDAO(self.db), OrderDAO(self.db)
        product = products.find_in_stock()[0]
        stock_before, orders_before = product.quantity, orders.count()
        res = self.client.post("/checkout", data={
            "user_id": "1", "code": "ORD-WEB-TEST", f"qty_{product.id}": "1"})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(orders.count(), orders_before + 1)
        self.assertEqual(products.find_by_id(product.id).quantity, stock_before - 1)

        order = orders.find_by_code("ORD-WEB-TEST")
        detail = self.client.get(f"/orders/{order.id}/detail")
        self.assertEqual(detail.status_code, 200)
        self.assertIn(product.name, detail.get_data(as_text=True))

    def test_csrf_protection(self):
        app = create_app(db=Database(), config={"TESTING": True})
        client = app.test_client()
        res = client.post("/categories/new",
                          data={"name": "X", "thumbnail": "x.png"})
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
