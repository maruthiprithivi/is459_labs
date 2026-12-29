"""Step 3 · ETL into a star schema (about 3 minutes)
Extract the raw files, Transform them (types, cleaning, flatten the nested
customer address), and Load a star schema into the curated zone as Parquet:

        dim_date      dim_product
              \\        /
               fact_sales
              /
        dim_customer

fact_sales is partitioned by day: one folder per date.

Run:  python labs/lesson04/step3_etl.py
"""
from pathlib import Path

import duckdb

from labs.needs import need

RAW = "data/lake/loading"
CUR = Path("data/lake/curated")


def main():
    need(f"{RAW}/source=shop_orders", 4, 1)
    CUR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.sql(f"""CREATE TABLE orders AS
        SELECT * FROM read_csv_auto('{RAW}/source=shop_orders/*/orders.csv', union_by_name=true, hive_partitioning=false)""")
    con.sql(f"CREATE TABLE products AS SELECT * FROM read_csv_auto('{RAW}/source=catalogue/products.csv')")
    con.sql(f"CREATE TABLE customers AS SELECT * FROM read_json_auto('{RAW}/source=app_customers/customers.jsonl')")

    con.sql("""CREATE TABLE dim_product AS
        SELECT row_number() OVER (ORDER BY product_id) AS product_key, product_id, name, category FROM products""")
    con.sql("""CREATE TABLE dim_customer AS
        SELECT row_number() OVER (ORDER BY customer_id) AS customer_key, customer_id,
               address.town AS town, address.region AS region, tier FROM customers""")
    con.sql("""CREATE TABLE dim_date AS
        SELECT DISTINCT CAST(strftime(CAST(order_time AS TIMESTAMP), '%Y%m%d') AS INTEGER) AS date_key,
               CAST(order_time AS DATE) AS date, dayname(CAST(order_time AS DATE)) AS weekday
        FROM orders""")
    con.sql("""CREATE TABLE fact_sales AS
        SELECT CAST(strftime(CAST(o.order_time AS TIMESTAMP), '%Y%m%d') AS INTEGER) AS date_key,
               p.product_key, c.customer_key, o.channel, o.quantity,
               round(o.quantity * o.unit_price, 2) AS revenue,
               CAST(o.order_time AS DATE) AS dt
        FROM orders o
        JOIN dim_product p USING (product_id)
        JOIN dim_customer c USING (customer_id)""")

    for t in ("dim_product", "dim_customer", "dim_date"):
        con.sql(f"COPY {t} TO '{CUR / t}.parquet' (FORMAT parquet)")
    con.sql(f"COPY fact_sales TO '{CUR / 'fact_sales'}' (FORMAT parquet, PARTITION_BY (dt), OVERWRITE_OR_IGNORE)")

    raw = con.sql("SELECT count(*) FROM orders").fetchall()[0][0]
    for t in ("fact_sales", "dim_product", "dim_customer", "dim_date"):
        n = con.sql(f"SELECT count(*) FROM {t}").fetchall()[0][0]
        print(f"   {t:<13} {n:>8,} rows")
    print(f"\nRaw orders read: {raw:,}. Curated star schema written to {CUR}/")
    print("Note: the day-7 voucher_code column was not loaded. Should it be? Who decides?")


if __name__ == "__main__":
    main()
