"""Chạy ứng dụng Web eShop:  python main.py

Sau đó mở trình duyệt vào http://127.0.0.1:5000
Mặc định dùng SQLite + dữ liệu mẫu; đổi sang MySQL qua file .env.
"""
import os

from app.web import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    print(f"eShop đang chạy tại http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port)
