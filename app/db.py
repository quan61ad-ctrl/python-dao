"""Kết nối database tự viết, không ORM.

Hỗ trợ 2 engine dùng chung một bộ DAO:
- sqlite (mặc định): chạy thử ngay, không cần cài gì thêm (thư viện chuẩn).
- mysql: đúng với ERD MySQL Workbench, chỉ cần driver mysql-connector-python
  để kết nối, toàn bộ câu SQL vẫn tự viết tay.

Cấu hình qua biến môi trường hoặc file .env (xem .env.example).
"""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Đọc file .env đơn giản (KEY=value), không ghi đè biến đã có sẵn."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


class Database:
    def __init__(self, engine: str | None = None):
        self.engine = (engine or os.getenv("DB_ENGINE", "sqlite")).lower()
        if self.engine not in ("sqlite", "mysql"):
            raise ValueError(f"DB_ENGINE không hỗ trợ: {self.engine}")

    # ---- kết nối -------------------------------------------------------
    def _raw_connect(self):
        if self.engine == "sqlite":
            path = os.getenv("DB_PATH", str(ROOT / "demo.db"))
            conn = sqlite3.connect(path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            return conn
        # MySQL: import tại chỗ để chạy sqlite không cần cài driver
        import mysql.connector

        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "shop_db"),
            autocommit=False,
        )

    @contextmanager
    def connect(self):
        """Mở kết nối, tự đóng khi xong. Không tự commit."""
        conn = self._raw_connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self):
        """Chạy nhiều câu lệnh trong 1 transaction: lỗi là rollback toàn bộ."""
        with self.connect() as conn:
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    # ---- tiện ích cho DAO ----------------------------------------------
    def prepare(self, sql: str) -> str:
        """DAO viết placeholder '?' cho dễ đọc; MySQL dùng '%s' nên đổi tại đây."""
        return sql.replace("?", "%s") if self.engine == "mysql" else sql

    def adapt_params(self, params: tuple) -> tuple:
        """SQLite không nhận Decimal trực tiếp nên chuyển thành str
        (cột DECIMAL có affinity NUMERIC nên vẫn lưu dạng số)."""
        if self.engine != "sqlite":
            return params
        from decimal import Decimal

        return tuple(str(p) if isinstance(p, Decimal) else p for p in params)

    def cursor(self, conn):
        # MySQL cần dictionary=True để row là dict giống sqlite3.Row
        return conn.cursor(dictionary=True) if self.engine == "mysql" else conn.cursor()

    def init_schema(self) -> None:
        """Tạo bảng từ file schema tương ứng với engine (chỉ dùng cho sqlite demo/test)."""
        schema = ROOT / f"schema_{self.engine}.sql"
        sql = schema.read_text(encoding="utf-8")
        with self.connect() as conn:
            if self.engine == "sqlite":
                conn.executescript(sql)
            else:
                cur = conn.cursor()
                for statement in sql.split(";"):
                    if statement.strip():
                        cur.execute(statement)
                cur.close()
            conn.commit()
