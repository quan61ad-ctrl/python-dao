from typing import Optional

from app.dao.base_dao import BaseDAO
from app.dao.order_item_dao import OrderItemDAO
from app.dao.product_dao import ProductDAO
from app.models import Order, OrderItem


class OrderDAO(BaseDAO[Order]):
    table = "orders"
    model = Order
    fields = ("code", "status", "user_id")
    readonly_fields = ("created_at",)

    def find_by_code(self, code: str, conn=None) -> Optional[Order]:
        row = self._fetch_one(
            f"SELECT {self._select_columns} FROM `orders` WHERE `code` = ?",
            (code,), conn)
        return Order.from_row(row) if row else None

    def find_by_user(self, user_id: int, conn=None) -> list[Order]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `orders` "
            "WHERE `user_id` = ? ORDER BY `id` DESC",
            (user_id,), conn)
        return [Order.from_row(row) for row in rows]

    def find_by_status(self, status: str, conn=None) -> list[Order]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `orders` "
            "WHERE `status` = ? ORDER BY `id` DESC",
            (status,), conn)
        return [Order.from_row(row) for row in rows]

    def update_status(self, order_id: int, status: str, conn=None) -> bool:
        _, rowcount = self._execute(
            "UPDATE `orders` SET `status` = ? WHERE `id` = ?",
            (status, order_id), conn)
        return rowcount > 0

    def create_with_items(self, order: Order, items: list[OrderItem]) -> Order:
        """Tạo đơn + các dòng hàng + trừ tồn kho trong CÙNG 1 transaction.

        Nếu bất kỳ sản phẩm nào không đủ hàng, toàn bộ bị rollback:
        không có đơn dở dang, tồn kho không bị trừ oan.
        Giá của từng dòng được chốt theo giá sản phẩm lúc đặt (nếu chưa truyền).
        """
        if not items:
            raise ValueError("Đơn hàng phải có ít nhất 1 sản phẩm")

        product_dao = ProductDAO(self.db)
        item_dao = OrderItemDAO(self.db)

        with self.db.transaction() as conn:
            # 1. Kiểm tra tồn kho trước khi ghi bất cứ thứ gì
            for item in items:
                if item.quantity <= 0:
                    raise ValueError("Số lượng phải lớn hơn 0")
                product = product_dao.find_by_id(item.product_id, conn)
                if product is None:
                    raise ValueError(f"Không tồn tại sản phẩm id={item.product_id}")
                if product.quantity < item.quantity:
                    raise ValueError(
                        f"Sản phẩm '{product.name}' chỉ còn {product.quantity}, "
                        f"không đủ {item.quantity}")
                if item.price is None:
                    item.price = product.price

            # 2. Ghi đơn, ghi từng dòng hàng, trừ tồn kho
            self.create(order, conn)
            for item in items:
                item.order_id = order.id
                item_dao.create(item, conn)
                ok = product_dao.decrease_quantity(item.product_id, item.quantity, conn)
                if not ok:  # phòng trường hợp hàng bị trừ mất giữa chừng
                    raise ValueError(f"Sản phẩm id={item.product_id} không đủ hàng")
        return order

    def get_order_detail(self, order_id: int, conn=None) -> list[dict]:
        """Chi tiết đơn: JOIN orders + order_items + products."""
        return self._fetch_all(
            "SELECT o.`code`, o.`status`, o.`created_at`, "
            "p.`name` AS product_name, oi.`quantity`, oi.`price`, "
            "(oi.`quantity` * oi.`price`) AS subtotal "
            "FROM `orders` o "
            "JOIN `order_items` oi ON oi.`order_id` = o.`id` "
            "JOIN `products` p ON p.`id` = oi.`product_id` "
            "WHERE o.`id` = ? ORDER BY oi.`id`",
            (order_id,), conn)
