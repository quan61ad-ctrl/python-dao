"""Ứng dụng Web eShop bằng Flask + HTML/CSS, chạy trên tầng DAO tự viết.

Route chỉ gọi các class DAO (UserDAO, ProductDAO, ...) để đọc/ghi dữ liệu,
không chứa câu SQL nào và không dùng ORM.
"""
import os
import secrets
import time
from decimal import Decimal, InvalidOperation

from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)

from app.dao import (CategoryDAO, OrderDAO, OrderItemDAO, ProductDAO, UserDAO)
from app.db import Database
from app.models import Category, Order, OrderItem, Product, User
from app.seed import seed_if_empty

ORDER_STATUSES = ("pending", "confirmed", "shipped", "delivered", "cancelled")


def create_app(db: Database | None = None, config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "eshop-dev-secret-key"),
        CSRF_ENABLED=True,
    )
    if config:
        app.config.update(config)

    db = db or Database()
    if db.engine == "sqlite":
        db.init_schema()
        seed_if_empty(db)
    app.config["DB_ENGINE"] = db.engine

    daos = {
        "users": UserDAO(db),
        "categories": CategoryDAO(db),
        "products": ProductDAO(db),
        "orders": OrderDAO(db),
        "order_items": OrderItemDAO(db),
    }

    # Khai báo dùng chung cho CRUD của từng bảng: cột hiển thị + trường form.
    # kind: text | int | decimal | password | choice | fk
    resources = {
        "products": dict(
            title="Sản phẩm", icon="📦", dao=daos["products"], model=Product,
            search_attr="name",
            columns=[("id", "ID"), ("name", "Tên sản phẩm"), ("price", "Giá bán"),
                     ("quantity", "Tồn kho"), ("view", "Lượt xem"),
                     ("category_id", "Danh mục"), ("description", "Mô tả"),
                     ("created_at", "Ngày tạo")],
            fields=[
                dict(name="name", label="Tên sản phẩm"),
                dict(name="category_id", label="Danh mục", kind="fk",
                     fk=lambda: [(c.id, c.name) for c in daos["categories"].find_all()]),
                dict(name="price", label="Giá bán (đ)", kind="decimal", required=False),
                dict(name="quantity", label="Số lượng tồn", kind="int", default="0"),
                dict(name="view", label="Lượt xem", kind="int", default="0"),
                dict(name="description", label="Mô tả", required=False),
            ]),
        "categories": dict(
            title="Danh mục", icon="🗂️", dao=daos["categories"], model=Category,
            search_attr="name",
            columns=[("id", "ID"), ("name", "Tên danh mục"), ("thumbnail", "Thumbnail")],
            fields=[dict(name="name", label="Tên danh mục"),
                    dict(name="thumbnail", label="Ảnh đại diện (thumbnail)")]),
        "users": dict(
            title="Người dùng", icon="👤", dao=daos["users"], model=User,
            search_attr="email",
            columns=[("id", "ID"), ("email", "Email"), ("password", "Mật khẩu"),
                     ("role", "Vai trò")],
            fields=[dict(name="email", label="Email"),
                    dict(name="password", label="Mật khẩu", kind="password"),
                    dict(name="role", label="Vai trò", kind="choice",
                         choices=("admin", "staff", "user"), default="user")]),
        "orders": dict(
            title="Đơn hàng", icon="🧾", dao=daos["orders"], model=Order,
            search_attr="code",
            columns=[("id", "ID"), ("code", "Mã đơn"), ("status", "Trạng thái"),
                     ("user_id", "Khách hàng"), ("created_at", "Ngày tạo")],
            fields=[dict(name="code", label="Mã đơn"),
                    dict(name="status", label="Trạng thái", kind="choice",
                         choices=ORDER_STATUSES, default="pending"),
                    dict(name="user_id", label="Khách hàng", kind="fk",
                         fk=lambda: [(u.id, u.email) for u in daos["users"].find_all()])]),
        "order-items": dict(
            title="Chi tiết đơn", icon="📋", dao=daos["order_items"], model=OrderItem,
            search_attr=None,
            columns=[("id", "ID"), ("order_id", "Đơn hàng"), ("product_id", "Sản phẩm"),
                     ("quantity", "Số lượng"), ("price", "Đơn giá")],
            fields=[dict(name="order_id", label="Đơn hàng", kind="fk",
                         fk=lambda: [(o.id, o.code) for o in daos["orders"].find_all()]),
                    dict(name="product_id", label="Sản phẩm", kind="fk",
                         fk=lambda: [(p.id, p.name) for p in daos["products"].find_all()]),
                    dict(name="quantity", label="Số lượng", kind="int", default="1"),
                    dict(name="price", label="Đơn giá (đ)", kind="decimal", required=False)]),
    }

    # ---- CSRF đơn giản bằng token trong session ---------------------------
    @app.before_request
    def csrf_protect():
        if not app.config["CSRF_ENABLED"]:
            return
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        if request.method == "POST":
            if request.form.get("csrf_token") != session["csrf_token"]:
                abort(400, "CSRF token không hợp lệ")

    @app.context_processor
    def inject_globals():
        return dict(csrf_token=session.get("csrf_token", ""),
                    resources=resources, db_engine=db.engine)

    @app.template_filter("money")
    def money(value):
        if value is None or value == "":
            return ""
        return f"{Decimal(str(value)):,.0f} đ"

    # ---- trang chủ / dashboard ---------------------------------------------
    @app.route("/")
    def dashboard():
        stats = {key: dao.count() for key, dao in daos.items()}
        low_stock = [p for p in daos["products"].find_all() if p.quantity <= 5]
        recent_orders = daos["orders"].find_all(order_by="-id", limit=5)
        return render_template("dashboard.html", stats=stats,
                               low_stock=low_stock, recent_orders=recent_orders)

    # ---- CRUD dùng chung -----------------------------------------------------
    def get_resource(name):
        if name not in resources:
            abort(404)
        return resources[name]

    def parse_form(res):
        """Đọc + kiểm tra form, trả dict cho model. Lỗi -> ValueError."""
        data = {}
        for field in res["fields"]:
            raw = request.form.get(field["name"], "").strip()
            kind = field.get("kind", "text")
            if not raw:
                if field.get("required", True):
                    raise ValueError(f"Vui lòng nhập '{field['label']}'")
                data[field["name"]] = None
                continue
            if kind == "int":
                try:
                    value = int(raw)
                except ValueError:
                    raise ValueError(f"'{field['label']}' phải là số nguyên")
                if value < 0:
                    raise ValueError(f"'{field['label']}' không được âm")
                data[field["name"]] = value
            elif kind == "decimal":
                try:
                    value = Decimal(raw.replace(",", "").replace(" ", ""))
                except InvalidOperation:
                    raise ValueError(f"'{field['label']}' phải là số tiền hợp lệ")
                if value < 0:
                    raise ValueError(f"'{field['label']}' không được âm")
                data[field["name"]] = value
            elif kind == "fk":
                try:
                    data[field["name"]] = int(raw)
                except ValueError:
                    raise ValueError(f"Vui lòng chọn '{field['label']}'")
            else:
                data[field["name"]] = raw
        return data

    def form_values(res, obj=None):
        values = {}
        for field in res["fields"]:
            if obj is not None:
                value = getattr(obj, field["name"], "")
                values[field["name"]] = "" if value is None else str(value)
            else:
                values[field["name"]] = request.form.get(
                    field["name"], field.get("default", ""))
        return values

    @app.route("/<resource>")
    def list_items(resource):
        res = get_resource(resource)
        keyword = request.args.get("q", "").strip().lower()
        rows = res["dao"].find_all()
        if keyword and res["search_attr"]:
            rows = [r for r in rows
                    if keyword in str(getattr(r, res["search_attr"], "")).lower()]
        return render_template("list.html", resource=resource, res=res,
                               rows=rows, keyword=keyword)

    @app.route("/<resource>/new", methods=["GET", "POST"])
    def create_item(resource):
        res = get_resource(resource)
        if request.method == "POST":
            try:
                obj = res["dao"].create(res["model"](**parse_form(res)))
            except Exception as e:
                flash(str(e), "error")
            else:
                flash(f"Đã thêm {res['title'].lower()} id={obj.id}", "success")
                return redirect(url_for("list_items", resource=resource))
        return render_template("form.html", resource=resource, res=res,
                               values=form_values(res), editing=None)

    @app.route("/<resource>/<int:item_id>/edit", methods=["GET", "POST"])
    def edit_item(resource, item_id):
        res = get_resource(resource)
        obj = res["dao"].find_by_id(item_id)
        if obj is None:
            abort(404)
        if request.method == "POST":
            try:
                res["dao"].update(res["model"](id=item_id, **parse_form(res)))
            except Exception as e:
                flash(str(e), "error")
            else:
                flash(f"Đã cập nhật {res['title'].lower()} id={item_id}", "success")
                return redirect(url_for("list_items", resource=resource))
            return render_template("form.html", resource=resource, res=res,
                                   values=form_values(res), editing=obj)
        return render_template("form.html", resource=resource, res=res,
                               values=form_values(res, obj), editing=obj)

    @app.route("/<resource>/<int:item_id>/delete", methods=["POST"])
    def delete_item(resource, item_id):
        res = get_resource(resource)
        try:
            res["dao"].delete(item_id)
        except Exception:
            flash("Không xóa được: bản ghi đang được dữ liệu khác tham chiếu.", "error")
        else:
            flash(f"Đã xóa {res['title'].lower()} id={item_id}", "success")
        return redirect(url_for("list_items", resource=resource))

    # ---- chi tiết đơn + tạo đơn nhanh ---------------------------------------
    @app.route("/orders/<int:order_id>/detail")
    def order_detail(order_id):
        order = daos["orders"].find_by_id(order_id)
        if order is None:
            abort(404)
        detail = daos["orders"].get_order_detail(order_id)
        total = daos["order_items"].total_amount(order_id)
        return render_template("order_detail.html", order=order, detail=detail,
                               total=total, statuses=ORDER_STATUSES)

    @app.route("/orders/<int:order_id>/status", methods=["POST"])
    def order_status(order_id):
        status = request.form.get("status", "")
        if status in ORDER_STATUSES:
            daos["orders"].update_status(order_id, status)
            flash(f"Đã đổi trạng thái đơn sang '{status}'", "success")
        return redirect(url_for("order_detail", order_id=order_id))

    @app.route("/checkout", methods=["GET", "POST"])
    def checkout():
        if request.method == "POST":
            try:
                user_id = int(request.form.get("user_id", ""))
            except ValueError:
                flash("Hãy chọn khách hàng", "error")
                return redirect(url_for("checkout"))
            items = []
            for product in daos["products"].find_all():
                raw = request.form.get(f"qty_{product.id}", "").strip()
                if not raw:
                    continue
                try:
                    quantity = int(raw)
                except ValueError:
                    flash(f"Số lượng của '{product.name}' không hợp lệ", "error")
                    return redirect(url_for("checkout"))
                if quantity > 0:
                    items.append(OrderItem(quantity=quantity, order_id=0,
                                           product_id=product.id, price=product.price))
            code = request.form.get("code", "").strip() or f"ORD-{int(time.time())}"
            try:
                order = daos["orders"].create_with_items(
                    Order(code=code, status="pending", user_id=user_id), items)
            except Exception as e:
                flash(str(e), "error")
                return redirect(url_for("checkout"))
            flash(f"Đã tạo đơn hàng {order.code}", "success")
            return redirect(url_for("order_detail", order_id=order.id))
        return render_template(
            "checkout.html", users=daos["users"].find_all(),
            products=daos["products"].find_in_stock(),
            default_code=f"ORD-{int(time.time())}")

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("404.html"), 404

    return app
