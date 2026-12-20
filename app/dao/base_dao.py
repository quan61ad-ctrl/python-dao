"""BaseDAO: CRUD dùng chung cho mọi bảng, SQL viết tay + tham số hóa.

Mọi giá trị đều truyền qua placeholder '?' (parameterized query) nên
không bị SQL injection. Tên bảng/cột lấy từ khai báo cố định trong code,
không bao giờ lấy từ dữ liệu người dùng.
"""
from contextlib import contextmanager
from typing import Generic, Optional, TypeVar

from app.db import Database

T = TypeVar("T")


class BaseDAO(Generic[T]):
    table: str = ""
    model = None
    fields: tuple = ()            # cột được ghi khi INSERT/UPDATE
    readonly_fields: tuple = ()   # cột chỉ đọc (vd: created_at do DB sinh)

    def __init__(self, db: Database):
        self.db = db

    # ---- hạ tầng chạy SQL ----------------------------------------------
    @contextmanager
    def _connection(self, conn):
        """Dùng lại conn của transaction nếu được truyền vào, không thì tự mở."""
        if conn is not None:
            yield conn, False
        else:
            with self.db.connect() as own_conn:
                yield own_conn, True

    def _fetch_all(self, sql: str, params: tuple = (), conn=None) -> list[dict]:
        with self._connection(conn) as (c, _):
            cur = self.db.cursor(c)
            try:
                cur.execute(self.db.prepare(sql), self.db.adapt_params(params))
                return [dict(row) for row in cur.fetchall()]
            finally:
                cur.close()

    def _fetch_one(self, sql: str, params: tuple = (), conn=None) -> Optional[dict]:
        rows = self._fetch_all(sql, params, conn)
        return rows[0] if rows else None

    def _execute(self, sql: str, params: tuple = (), conn=None):
        """Chạy INSERT/UPDATE/DELETE, trả về (lastrowid, rowcount).

        Nếu tự mở kết nối thì commit luôn; nếu nằm trong transaction
        (conn được truyền vào) thì để transaction quyết định commit/rollback.
        """
        with self._connection(conn) as (c, is_own):
            cur = self.db.cursor(c)
            try:
                cur.execute(self.db.prepare(sql), self.db.adapt_params(params))
                result = (cur.lastrowid, cur.rowcount)
            finally:
                cur.close()
            if is_own:
                c.commit()
            return result

    # ---- CRUD cơ bản -----------------------------------------------------
    @property
    def _select_columns(self) -> str:
        cols = ("id",) + self.fields + self.readonly_fields
        return ", ".join(f"`{col}`" for col in cols)

    def create(self, obj: T, conn=None) -> T:
        cols = ", ".join(f"`{f}`" for f in self.fields)
        marks = ", ".join("?" for _ in self.fields)
        sql = f"INSERT INTO `{self.table}` ({cols}) VALUES ({marks})"
        params = tuple(getattr(obj, f) for f in self.fields)
        last_id, _ = self._execute(sql, params, conn)
        obj.id = last_id
        return obj

    def update(self, obj: T, conn=None) -> bool:
        if obj.id is None:
            raise ValueError("update() cần obj.id")
        assignments = ", ".join(f"`{f}` = ?" for f in self.fields)
        sql = f"UPDATE `{self.table}` SET {assignments} WHERE `id` = ?"
        params = tuple(getattr(obj, f) for f in self.fields) + (obj.id,)
        _, rowcount = self._execute(sql, params, conn)
        return rowcount > 0

    def delete(self, obj_id: int, conn=None) -> bool:
        _, rowcount = self._execute(
            f"DELETE FROM `{self.table}` WHERE `id` = ?", (obj_id,), conn)
        return rowcount > 0

    def find_by_id(self, obj_id: int, conn=None) -> Optional[T]:
        row = self._fetch_one(
            f"SELECT {self._select_columns} FROM `{self.table}` WHERE `id` = ?",
            (obj_id,), conn)
        return self.model.from_row(row) if row else None

    def find_all(self, order_by: str = "id", limit: int | None = None,
                 offset: int = 0, conn=None) -> list[T]:
        # order_by phải nằm trong danh sách cột hợp lệ, tránh chèn SQL lạ.
        # Thêm dấu '-' ở đầu để sắp xếp giảm dần, vd: order_by="-created_at"
        direction = "DESC" if order_by.startswith("-") else "ASC"
        column = order_by.lstrip("-")
        valid = ("id",) + self.fields + self.readonly_fields
        if column not in valid:
            raise ValueError(f"Không thể sắp xếp theo cột: {order_by}")
        sql = (f"SELECT {self._select_columns} FROM `{self.table}` "
               f"ORDER BY `{column}` {direction}")
        params: tuple = ()
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            params = (limit, offset)
        rows = self._fetch_all(sql, params, conn)
        return [self.model.from_row(row) for row in rows]

    def count(self, conn=None) -> int:
        row = self._fetch_one(f"SELECT COUNT(*) AS total FROM `{self.table}`", (), conn)
        return row["total"]
