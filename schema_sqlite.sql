-- Bản SQLite của cùng ERD, để chạy demo/test ngay không cần cài MySQL.
CREATE TABLE IF NOT EXISTS users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    email    VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(45) NOT NULL,
    role     VARCHAR(45) NOT NULL DEFAULT 'user'
);

CREATE TABLE IF NOT EXISTS categories (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      VARCHAR(128)  NOT NULL,
    thumbnail VARCHAR(1024) NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        VARCHAR(128)  NOT NULL,
    description TEXT          NULL,
    price       DECIMAL(10,0) NULL,
    quantity    INT(11)       NOT NULL DEFAULT 0,
    `view`      INT(11)       NOT NULL DEFAULT 0,
    category_id INT(11)       NOT NULL REFERENCES categories (id),
    created_at  TIMESTAMP     NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    code       VARCHAR(1028) NOT NULL UNIQUE,
    status     VARCHAR(1028) NOT NULL DEFAULT 'pending',
    user_id    INT(11)       NOT NULL REFERENCES users (id),
    created_at TIMESTAMP     NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    quantity   INT(11)       NOT NULL,
    price      DECIMAL(10,0) NULL,
    order_id   INT(11)       NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
    product_id INT(11)       NOT NULL REFERENCES products (id)
);
