-- Schema MySQL đúng theo ERD. Chạy file này trong MySQL Workbench / mysql CLI.
CREATE DATABASE IF NOT EXISTS shop_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE shop_db;

CREATE TABLE IF NOT EXISTS users (
    id       INT(11)     NOT NULL AUTO_INCREMENT,
    email    VARCHAR(50) NOT NULL,
    password VARCHAR(45) NOT NULL,
    role     VARCHAR(45) NOT NULL DEFAULT 'user',
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS categories (
    id        INT(11)       NOT NULL AUTO_INCREMENT,
    name      VARCHAR(128)  NOT NULL,
    thumbnail VARCHAR(1024) NOT NULL,
    PRIMARY KEY (id)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS products (
    id          INT(11)       NOT NULL AUTO_INCREMENT,
    name        VARCHAR(128)  NOT NULL,
    description TEXT          NULL,
    price       DECIMAL(10,0) NULL,
    quantity    INT(11)       NOT NULL DEFAULT 0,
    `view`      INT(11)       NOT NULL DEFAULT 0,
    category_id INT(11)       NOT NULL,
    created_at  TIMESTAMP     NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_products_category (category_id),
    CONSTRAINT fk_products_category FOREIGN KEY (category_id)
        REFERENCES categories (id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS orders (
    id         INT(11)       NOT NULL AUTO_INCREMENT,
    code       VARCHAR(1028) NOT NULL,
    status     VARCHAR(1028) NOT NULL DEFAULT 'pending',
    user_id    INT(11)       NOT NULL,
    created_at TIMESTAMP     NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_orders_code (code),
    KEY idx_orders_user (user_id),
    CONSTRAINT fk_orders_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS order_items (
    id         INT(11)       NOT NULL AUTO_INCREMENT,
    quantity   INT(11)       NOT NULL,
    price      DECIMAL(10,0) NULL,
    order_id   INT(11)       NOT NULL,
    product_id INT(11)       NOT NULL,
    PRIMARY KEY (id),
    KEY idx_order_items_order (order_id),
    KEY idx_order_items_product (product_id),
    CONSTRAINT fk_order_items_order FOREIGN KEY (order_id)
        REFERENCES orders (id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product FOREIGN KEY (product_id)
        REFERENCES products (id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE = InnoDB;
