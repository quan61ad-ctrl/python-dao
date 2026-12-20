from typing import Optional

from app.dao.base_dao import BaseDAO
from app.models import User


class UserDAO(BaseDAO[User]):
    table = "users"
    model = User
    fields = ("email", "password", "role")

    def find_by_email(self, email: str, conn=None) -> Optional[User]:
        row = self._fetch_one(
            f"SELECT {self._select_columns} FROM `users` WHERE `email` = ?",
            (email,), conn)
        return User.from_row(row) if row else None

    def find_by_role(self, role: str, conn=None) -> list[User]:
        rows = self._fetch_all(
            f"SELECT {self._select_columns} FROM `users` WHERE `role` = ? ORDER BY `id`",
            (role,), conn)
        return [User.from_row(row) for row in rows]
