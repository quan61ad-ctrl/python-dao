from typing import Optional

from app.dao.base_dao import BaseDAO
from app.models import Category


class CategoryDAO(BaseDAO[Category]):
    table = "categories"
    model = Category
    fields = ("name", "thumbnail")

    def find_by_name(self, name: str, conn=None) -> Optional[Category]:
        row = self._fetch_one(
            f"SELECT {self._select_columns} FROM `categories` WHERE `name` = ?",
            (name,), conn)
        return Category.from_row(row) if row else None
