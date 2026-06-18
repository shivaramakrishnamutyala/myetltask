# E-Commerce Sales ETL Pipeline

A Python ETL pipeline that extracts raw orders and product data from two source schemas, transforms and enriches them, then loads the results into an analytics schema — all on a single local PostgreSQL instance using schemas.

---

## Architecture

```
orders_db (source)   ──┐
                        ├──► etl_pipeline.py ──► analytics_db (target)
products_db (source) ──┘
```

All three "databases" are schemas on a single PostgreSQL instance:

| Schema         | Role     | Contains                                        |
|----------------|----------|-------------------------------------------------|
| `orders_db`    | Source 1 | Raw customer orders                             |
| `products_db`  | Source 2 | Product catalog with pricing                    |
| `analytics_db` | Target   | `sales_summary` + `customer_totals` tables      |

---

## Project Structure

```
my-etl-task/
├── setup.sql        ← Creates schemas, tables, and seeds source data
├── etl_pipeline.py  ← The ETL script (extract, transform, load + all bonuses)
├── requirements.txt ← Python dependencies
└── README.md
```

---

## Prerequisites

- Python 3.8+
- PostgreSQL (local install or Docker)
- pip

---

## Setup

### 1. Start PostgreSQL

**Option A — Docker:**
```bash
docker run --name pg-etl -e POSTGRES_PASSWORD=password -p 5432:5432 -d postgres
```

**Option B — Local install:**
Download from [postgresql.org/download](https://www.postgresql.org/download/) and start via pgAdmin or the terminal.

---

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

---

### 3. Create schemas and seed data

Run `setup.sql` against your PostgreSQL instance:

```bash
psql -U postgres -d postgres -f setup.sql
```

Or open it in pgAdmin and execute it there.

This creates:
- `orders_db.orders` — 5 sample orders (completed / pending / cancelled)
- `products_db.products` — 3 products with pricing
- `analytics_db.sales_summary` — target table for enriched order rows
- `analytics_db.customer_totals` — target table for per-customer aggregates

> The pipeline also auto-creates any missing analytics tables and constraints at runtime, so re-running is always safe.

---

### 4. Configure the connection

Open `etl_pipeline.py` and update the connection block if needed:

```python
conn = psycopg2.connect(
    host='localhost', port=5432,
    dbname='postgres',       # the db where schemas were created
    user='postgres',
    password='your_password'
)
```

---

### 5. Run the pipeline

```bash
python etl_pipeline.py
```

**Expected output:**
```
==================================================
ETL PIPELINE — RUN SUMMARY
==================================================
[Extract]   Orders pulled (completed):   3
[Extract]   Products pulled:             3
[Transform] Rows transformed:            3
[Transform] Rows skipped (no product):   0
[Load]      Rows → sales_summary:        3
[Load]      Rows → customer_totals:      2
==================================================
Customer spend breakdown:
  Alice        orders=2  total=$94.48
  Bob          orders=1  total=$25.99
==================================================
```

---

## Verify the Results

### sales_summary

```sql
SELECT * FROM analytics_db.sales_summary;
```

Expected 3 rows (only `completed` orders):

| order_id | customer_name | product_name      | category    | quantity | unit_price | total_amount | order_month |
|----------|---------------|-------------------|-------------|----------|------------|--------------|-------------|
| 1        | Alice         | Wireless Mouse    | Electronics | 2        | 25.99      | 51.98        | 2024-01     |
| 3        | Alice         | Notebook (Pack 5) | Stationery  | 5        | 8.50       | 42.50        | 2024-01     |
| 5        | Bob           | Wireless Mouse    | Electronics | 1        | 25.99      | 25.99        | 2024-01     |

### customer_totals

```sql
SELECT * FROM analytics_db.customer_totals;
```

| customer_name | total_spend | order_count |
|---------------|-------------|-------------|
| Alice         | 94.48       | 2           |
| Bob           | 25.99       | 1           |

---

## Pipeline Logic

### Extract
- Reads only `completed` orders from `orders_db.orders`
- Reads all products from `products_db.products` into a `dict` keyed by `product_id` for fast lookup

### Transform
- Joins each order to its product on `product_id`
- Skips orders with no matching product (counted and reported)
- Calculates `total_amount = quantity × unit_price`
- Derives `order_month` from `order_date` formatted as `YYYY-MM`
- Aggregates `total_spend` and `order_count` per customer in Python

### Load
- Auto-creates `analytics_db.customer_totals` if it doesn't exist (`CREATE TABLE IF NOT EXISTS`)
- Auto-applies `UNIQUE` constraint on `sales_summary.order_id` if missing
- Bulk-inserts into `sales_summary` using `cursor.executemany()`
- Upserts into `customer_totals` using `ON CONFLICT (customer_name) DO UPDATE`

---

## Bonus Challenges

### Bonus 1 — Idempotency
Re-running the script never creates duplicate rows:
- `sales_summary` — `ON CONFLICT (order_id) DO NOTHING` skips already-loaded orders
- `customer_totals` — `ON CONFLICT (customer_name) DO UPDATE` refreshes totals in place
- Both constraints are auto-applied at runtime if not already present

### Bonus 2 — Logging
Every run prints a structured summary covering rows extracted from each source, rows skipped due to missing product matches, and rows loaded into each target table — followed by a per-customer spend breakdown.

### Bonus 3 — Aggregation
`analytics_db.customer_totals` stores the total spend and completed order count per customer, computed in Python during the transform step and loaded via upsert. The table is auto-created at runtime if it doesn't exist, so no manual DB setup is needed.
