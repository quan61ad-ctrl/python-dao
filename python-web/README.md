# python-web — Quan Store Web (Flask + HTML/CSS + DAO tự viết)

Ứng dụng Web quản lý bán hàng (eShop) viết bằng **Flask** kết hợp **HTML/CSS**
(template Jinja2), chạy trên **tầng DAO tự viết bằng SQL thuần, không ORM**
kế thừa từ repo [quan61ad-ctrl/python-dao](https://github.com/quan61ad-ctrl/python-dao).

Mô hình dữ liệu 5 bảng: `users` · `categories` · `products` · `orders` · `order_items`.

## Chạy ứng dụng

```bash
pip install -r requirements.txt
python main.py
```

Sau đó mở trình duyệt vào **http://127.0.0.1:5000**

Mặc định dùng SQLite (`demo.db`) và tự tạo dữ liệu mẫu khi database còn trống.

## Tính năng

- **Trang chủ (dashboard)**: thống kê số lượng từng bảng, đơn hàng gần đây,
  cảnh báo sản phẩm sắp hết hàng.
- **CRUD đầy đủ** cho Sản phẩm, Danh mục, Người dùng, Đơn hàng, Chi tiết đơn:
  danh sách + tìm kiếm, thêm mới, sửa, xóa (có hỏi xác nhận). Khóa ngoại
  chọn từ danh sách thả xuống, dữ liệu nhập được kiểm tra phía server,
  form POST có chống CSRF.
- **Chi tiết đơn hàng**: xem các dòng hàng, tổng tiền, đổi trạng thái đơn.
- **Tạo đơn hàng** (`/checkout`): chọn khách, nhập số lượng từng sản phẩm,
  tạo đơn + dòng hàng + trừ tồn kho trong cùng 1 transaction
  (`OrderDAO.create_with_items`).

## Cấu trúc

```
python-web/
├── main.py                  # chạy web: python main.py -> http://127.0.0.1:5000
├── demo_dao.py              # demo DAO ở console (từ repo python-dao)
├── schema_mysql.sql / schema_sqlite.sql
├── requirements.txt         # Flask (+ driver MySQL nếu dùng)
├── .env.example
├── app/
│   ├── db.py                # kết nối DB + transaction (từ python-dao)
│   ├── models.py            # dataclass: User, Category, Product, Order, OrderItem
│   ├── dao/                 # tầng DAO tự viết (từ python-dao)
│   ├── seed.py              # dữ liệu mẫu khi DB trống
│   └── web/                 # ứng dụng Flask
│       ├── __init__.py      # create_app(): route dashboard/CRUD/checkout
│       ├── templates/       # base, dashboard, list, form, order_detail, checkout, 404
│       └── static/style.css
└── tests/
    ├── test_dao.py          # test tầng DAO
    └── test_web.py          # test web bằng Flask test client
```

Route Flask chỉ gọi các class DAO để đọc/ghi, không chứa câu SQL nào.

## Chạy với MySQL

1. Import `schema_mysql.sql` vào MySQL.
2. Copy `.env.example` thành `.env`, sửa `DB_USER` / `DB_PASSWORD` / `DB_NAME`
   (đặt `DB_ENGINE=mysql`).
3. `pip install -r requirements.txt` rồi `python main.py`

## Test

```bash
python -m unittest discover -s tests -v
```
