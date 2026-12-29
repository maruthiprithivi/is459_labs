"""Step 2 · Crawl the lake and build a data catalogue (about 2 minutes)
An AWS Glue crawler opens files, infers each column's type and writes a table
into the Glue Data Catalog. Ours does the same with DuckDB and writes
data/lake/catalog.json. It also compares files of the same table and flags
schema drift.

Run:  python labs/lesson04/step2_crawl.py
"""
import json
from pathlib import Path

import duckdb

from labs.needs import need

LAKE = Path("data/lake/loading")


def describe(path):
    fn = "read_json_auto" if path.suffix == ".jsonl" else "read_csv_auto"
    rows = duckdb.sql(f"DESCRIBE SELECT * FROM {fn}('{path}')").fetchall()
    count = duckdb.sql(f"SELECT count(*) FROM {fn}('{path}')").fetchall()[0][0]
    return {r[0]: r[1] for r in rows}, count


def main():
    need(LAKE / "source=shop_orders", 4, 1)
    catalog = {}
    for source in sorted(LAKE.glob("source=*")):
        table = source.name.split("=", 1)[1]
        files = sorted(p for p in source.rglob("*") if p.suffix in (".csv", ".jsonl"))
        schemas, rows = [], 0
        for f in files:
            cols, n = describe(f)
            schemas.append((f, cols))
            rows += n
        base = schemas[0][1]
        drift = []
        for f, cols in schemas[1:]:
            added = sorted(set(cols) - set(base))
            if added:
                drift.append({"file": str(f), "new_columns": added})
        catalog[table] = {"files": len(files), "rows": rows, "columns": base, "drift": drift}

    Path("data/lake/catalog.json").write_text(json.dumps(catalog, indent=2))
    for table, t in catalog.items():
        print(f"\nTable {table}: {t['files']} file(s), {t['rows']:,} rows")
        for col, typ in t["columns"].items():
            print(f"   {col:<14} {typ}")
        for d in t["drift"]:
            print(f"   ! SCHEMA DRIFT in {d['file']}: new column(s) {', '.join(d['new_columns'])}")
    print("\nCatalogue written to data/lake/catalog.json")


if __name__ == "__main__":
    main()
