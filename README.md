# python-dao

Bản DAO (Data Access Object) Python **tự viết bằng SQL thuần, không dùng ORM**
(không SQLAlchemy, không Django ORM...), theo mô hình 5 bảng:

`users` · `categories` · `products` · `orders` · `order_items`

Quan hệ: 1 user có nhiều orders · 1 order có nhiều order_items ·
1 product thuộc 1 category và xuất hiện trong nhiều order_items.

## Cấu trúc

```
python-dao/
├── main.py                  # demo chạy thử toàn bộ DAO
├── schema_mysql.sql         # tạo bảng MySQL đúng theo ERD
├── schema_sqlite.sql        # bản SQLite để chạy demo/test ngay
├── requirements.txt         # chỉ cần khi chạy MySQL (driver, không phải ORM)
├── .env.example             # mẫu cấu hình kết nối
├── app/
│   ├── db.py                # kết nối DB + transaction, tự viết
│   ├── models.py            # dataclass thuần: User, Category, Product, Order, OrderItem
│   └── dao/
│       ├── base_dao.py      # CRUD dùng chung: create/update/delete/find_by_id/find_all/count
│       ├── user_dao.py      # + find_by_email, find_by_role
│       ├── category_dao.py  # + find_by_name
│       ├── product_dao.py   # + find_by_category, search_by_name, increase_view, decrease_quantity
│       ├── order_dao.py     # + find_by_code/user/status, create_with_items (transaction), get_order_detail (JOIN)
│       └── order_item_dao.py# + find_by_order/product, total_amount
└── tests/test_dao.py
```

## Chạy thử ngay (SQLite, không cần cài gì)

```bash
python main.py
python -m unittest discover -s tests -v
```

## Chạy với MySQL

1. Import `schema_mysql.sql` vào MySQL (Workbench hoặc `mysql -u root -p < schema_mysql.sql`).
2. Cài driver kết nối: `pip install -r requirements.txt`
3. Copy `.env.example` thành `.env`, sửa `DB_USER` / `DB_PASSWORD` / `DB_NAME`.
4. Chạy `python main.py` — cùng một bộ DAO, chỉ đổi engine.

## Ví dụ dùng

```python
from decimal import Decimal
from app.db import Database
from app.dao import ProductDAO, OrderDAO
from app.models import Order, OrderItem

db = Database()                      # đọc cấu hình từ .env / biến môi trường
products = ProductDAO(db)

for p in products.search_by_name("iphone"):
    print(p.id, p.name, p.price)

# Tạo đơn + dòng hàng + trừ tồn kho trong cùng 1 transaction,
# thiếu hàng là rollback toàn bộ:
orders = OrderDAO(db)
order = orders.create_with_items(
    Order(code="ORD-001", status="pending", user_id=1),
    [OrderItem(quantity=2, order_id=0, product_id=1)],
)
print(orders.get_order_detail(order.id))
```

## Ghi chú

- Mọi câu SQL đều dùng tham số hóa (`?` / `%s`) nên chống được SQL injection;
  tên bảng/cột chỉ lấy từ khai báo cố định trong code.
- `price` dùng `Decimal` cho khớp `DECIMAL(10,0)`, tránh sai số của `float`.
- Cột `view` là từ khóa của MySQL nên trong SQL luôn viết là `` `view` ``.
- Theo ERD, `users.password` là `VARCHAR(45)`: đủ cho bài tập, nhưng nếu làm
  thật nên đổi thành `VARCHAR(255)` và lưu mật khẩu đã băm (bcrypt/argon2),
  không lưu mật khẩu gốc.
- `orders.code` và `users.email` được đặt `UNIQUE` để tránh trùng dữ liệu.
