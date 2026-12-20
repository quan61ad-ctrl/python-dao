from app.dao.base_dao import BaseDAO
from app.models import Product


class ProductDAO(BaseDAO[Product]):
    table = "products"
    model = Product
    fields = ("name", "description", "price", "quantity", "view", "category_id")
    readonly_fields = ("created_at",)

    def find_by_category(self, category_id: int, conn=None) -> list[Product]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `products` "
            "WHERE `category_id` = ? ORDER BY `id`",
            (category_id,), conn)
        return [Product.from_row(row) for row in rows]

    def search_by_name(self, keyword: str, conn=None) -> list[Product]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `products` "
            "WHERE `name` LIKE ? ORDER BY `id`",
            (f"%{keyword}%",), conn)
        return [Product.from_row(row) for row in rows]

    def find_in_stock(self, conn=None) -> list[Product]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `products` "
            "WHERE `quantity` > 0 ORDER BY `id`",
            (), conn)
        return [Product.from_row(row) for row in rows]

    def increase_view(self, product_id: int, conn=None) -> bool:
        """Tăng lượt xem lên 1 (cộng ngay trong SQL, tránh đọc-rồi-ghi)."""
        _, rowcount = self._execute(
            "UPDATE `products` SET `view` = `view` + 1 WHERE `id` = ?",
            (product_id,), conn)
        return rowcount > 0

    def decrease_quantity(self, product_id: int, amount: int, conn=None) -> bool:
        """Trừ tồn kho, chỉ trừ khi còn đủ hàng. Trả False nếu không đủ."""
        _, rowcount = self._execute(
            "UPDATE `products` SET `quantity` = `quantity` - ? "
            "WHERE `id` = ? AND `quantity` >= ?",
            (amount, product_id, amount), conn)
        return rowcount > 0
