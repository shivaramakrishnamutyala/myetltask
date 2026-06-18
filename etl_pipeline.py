import psycopg2
import psycopg2.extras

conn = psycopg2.connect(
    host='localhost', port=5432,
    dbname='my-etl-task',
    user='postgres', password='Srk1550!#'
)
cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

# EXTRACT

cursor.execute("SELECT * FROM orders_db.orders WHERE status = 'completed'")
orders = cursor.fetchall()

cursor.execute('SELECT * FROM products_db.products')
all_products = cursor.fetchall()
products = {row['product_id']: row for row in all_products}

# TRANSFORM

transformed = []
skipped = 0

for order in orders:
    product = products.get(order['product_id'])
    if not product:
        skipped += 1
        continue  
    total_amount = order['quantity'] * product['unit_price']
    order_month  = order['order_date'].strftime('%Y-%m')

    transformed.append((
        order['order_id'],
        order['customer_name'],
        product['product_name'],
        product['category'],
        order['quantity'],
        product['unit_price'],
        total_amount,
        order['order_date'],
        order_month,
        order['status']
    ))

# aggregate total spend and order count per customer
customer_totals = {}
for row in transformed:
    name         = row[1]   # customer_name
    total_amount = row[6]   # total_amount
    if name not in customer_totals:
        customer_totals[name] = {'total_spend': 0, 'order_count': 0}
    customer_totals[name]['total_spend']  += total_amount
    customer_totals[name]['order_count']  += 1

customer_totals_rows = [
    (name, data['total_spend'], data['order_count'])
    for name, data in customer_totals.items()
]

# LOAD

#  ensure customer_totals table exists 
cursor.execute("""
    CREATE TABLE IF NOT EXISTS analytics_db.customer_totals (
        customer_name TEXT PRIMARY KEY,
        total_spend   NUMERIC(10,2),
        order_count   INT
    )
""")
conn.commit()

# ---ensure UNIQUE constraint exists on sales_summary.order_id ---
cursor.execute("""
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conrelid = 'analytics_db.sales_summary'::regclass
              AND contype = 'u'
        ) THEN
            ALTER TABLE analytics_db.sales_summary
                ADD CONSTRAINT sales_summary_order_id_unique UNIQUE (order_id);
        END IF;
    END$$;
""")
conn.commit()

# Insert into sales_summary (idempotent — skips rows with duplicate order_id)
insert_sales = """
    INSERT INTO analytics_db.sales_summary (
        order_id, customer_name, product_name, category,
        quantity, unit_price, total_amount, order_date, order_month, status
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (order_id) DO NOTHING
"""
cursor.executemany(insert_sales, transformed)

# --- insert into customer_totals (upsert to stay idempotent) ---
insert_totals = """
    INSERT INTO analytics_db.customer_totals (customer_name, total_spend, order_count)
    VALUES (%s, %s, %s)
    ON CONFLICT (customer_name)
    DO UPDATE SET
        total_spend = EXCLUDED.total_spend,
        order_count = EXCLUDED.order_count
"""
cursor.executemany(insert_totals, customer_totals_rows)

conn.commit()
cursor.close()
conn.close()
# Pipeline summary log
print('=' * 50)
print('ETL PIPELINE — RUN SUMMARY')
print('=' * 50)
print(f'[Extract]   Orders pulled (completed):   {len(orders)}')
print(f'[Extract]   Products pulled:             {len(all_products)}')
print(f'[Transform] Rows transformed:            {len(transformed)}')
print(f'[Transform] Rows skipped (no product):   {skipped}')
print(f'[Load]      Rows → sales_summary:        {len(transformed)}')
print(f'[Load]      Rows → customer_totals:      {len(customer_totals_rows)}')
print('=' * 50)
print('Customer spend breakdown:')
for name, data in sorted(customer_totals.items()):
    print(f'  {name:<12} orders={data["order_count"]}  total=${data["total_spend"]:.2f}')
print('=' * 50)
