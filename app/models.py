"""Model = class Python thuần (dataclass), khớp 1-1 với các bảng trong ERD.

Không dùng ORM: model chỉ chứa dữ liệu, việc đọc/ghi DB nằm ở tầng DAO.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class User:
    email: str
    password: str
    role: str = "user"
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: dict) -> "User":
        return cls(id=row["id"], email=row["email"],
                   password=row["password"], role=row["role"])


@dataclass
class Category:
    name: str
    thumbnail: str
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: dict) -> "Category":
        return cls(id=row["id"], name=row["name"], thumbnail=row["thumbnail"])


@dataclass
class Product:
    name: str
    quantity: int
    view: int
    category_id: int
    description: Optional[str] = None
    price: Optional[Decimal] = None
    created_at: Optional[str] = None  # DB tự sinh (DEFAULT CURRENT_TIMESTAMP)
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: dict) -> "Product":
        price = Decimal(str(row["price"])) if row["price"] is not None else None
        return cls(id=row["id"], name=row["name"], description=row["description"],
                   price=price, quantity=row["quantity"], view=row["view"],
                   category_id=row["category_id"], created_at=row["created_at"])


@dataclass
class Order:
    code: str
    status: str
    user_id: int
    created_at: Optional[str] = None  # DB tự sinh
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: dict) -> "Order":
        return cls(id=row["id"], code=row["code"], status=row["status"],
                   user_id=row["user_id"], created_at=row["created_at"])


@dataclass
class OrderItem:
    quantity: int
    order_id: int
    product_id: int
    price: Optional[Decimal] = None  # giá tại thời điểm đặt hàng (snapshot)
    id: Optional[int] = None

    @classmethod
    def from_row(cls, row: dict) -> "OrderItem":
        price = Decimal(str(row["price"])) if row["price"] is not None else None
        return cls(id=row["id"], quantity=row["quantity"], price=price,
                   order_id=row["order_id"], product_id=row["product_id"])
