from decimal import Decimal

from app.dao.base_dao import BaseDAO
from app.models import OrderItem


class OrderItemDAO(BaseDAO[OrderItem]):
    table = "order_items"
    model = OrderItem
    fields = ("quantity", "price", "order_id", "product_id")

    def find_by_order(self, order_id: int, conn=None) -> list[OrderItem]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `order_items` "
            "WHERE `order_id` = ? ORDER BY `id`",
            (order_id,), conn)
        return [OrderItem.from_row(row) for row in rows]

    def find_by_product(self, product_id: int, conn=None) -> list[OrderItem]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `order_items` "
            "WHERE `product_id` = ? ORDER BY `id`",
            (product_id,), conn)
        return [OrderItem.from_row(row) for row in rows]

    def total_amount(self, order_id: int, conn=None) -> Decimal:
        """Tổng tiền của một đơn = SUM(quantity * price)."""
        row = self._fetch_one(
            "SELECT COALESCE(SUM(`quantity` * `price`), 0) AS total "
            "FROM `order_items` WHERE `order_id` = ?",
            (order_id,), conn)
        return Decimal(str(row["total"]))
