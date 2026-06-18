-- Source 1: orders_db schema
CREATE SCHEMA IF NOT EXISTS orders_db;

CREATE TABLE IF NOT EXISTS orders_db.orders (
    order_id      SERIAL PRIMARY KEY,
    customer_name TEXT,
    product_id    INT,
    quantity      INT,
    order_date    DATE,
    status        TEXT  -- 'completed', 'pending', 'cancelled'
);

INSERT INTO orders_db.orders (customer_name, product_id, quantity, order_date, status)
VALUES
    ('Alice',   101, 2, '2024-01-10', 'completed'),
    ('Bob',     102, 1, '2024-01-11', 'cancelled'),
    ('Alice',   103, 5, '2024-01-12', 'completed'),
    ('Charlie', 101, 3, '2024-01-13', 'pending'),
    ('Bob',     101, 1, '2024-01-14', 'completed');

-- Source 2: products_db schema
CREATE SCHEMA IF NOT EXISTS products_db;

CREATE TABLE IF NOT EXISTS products_db.products (
    product_id   INT PRIMARY KEY,
    product_name TEXT,
    category     TEXT,
    unit_price   NUMERIC(10,2)
);

INSERT INTO products_db.products VALUES
    (101, 'Wireless Mouse',    'Electronics', 25.99),
    (102, 'Desk Lamp',         'Furniture',   45.00),
    (103, 'Notebook (Pack 5)', 'Stationery',   8.50);

-- Target: analytics_db schema
CREATE SCHEMA IF NOT EXISTS analytics_db;

CREATE TABLE IF NOT EXISTS analytics_db.sales_summary (
    order_id      INT UNIQUE,   -- UNIQUE enables idempotent re-runs
    customer_name TEXT,
    product_name  TEXT,
    category      TEXT,
    quantity      INT,
    unit_price    NUMERIC(10,2),
    total_amount  NUMERIC(10,2),  -- quantity * unit_price
    order_date    DATE,
    order_month   TEXT,           -- e.g. '2024-01'
    status        TEXT
);

--  aggregated spend per customer
CREATE TABLE IF NOT EXISTS analytics_db.customer_totals (
    customer_name TEXT PRIMARY KEY,
    total_spend   NUMERIC(10,2),  -- sum of total_amount across completed orders
    order_count   INT             -- number of completed orders
);
