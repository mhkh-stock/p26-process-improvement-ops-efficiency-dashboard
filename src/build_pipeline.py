"""Build the P26 ops-efficiency warehouse: bronze -> silver -> gold.

Loads the SAMPLE CSVs into bronze, runs the silver cleaning models and
the gold star schema + marts, fills dim_date (every day from the first
day of the earliest order month to the last day of the latest — 181
days, Jan-Jun 2026, on the sample) and the p90 cycle time per stage
(SQLite has no percentile function), then exports the fact tables and
marts as CSVs.

Usage:  python3 src/build_pipeline.py
"""
import calendar
import csv
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "ops_efficiency.db"
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"


def load_csv(conn, table, path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0].keys())
    conn.executemany(
        f"INSERT INTO {table} ({', '.join(cols)}) "
        f"VALUES ({', '.join('?' * len(cols))})",
        [[r[c] for c in cols] for r in rows])
    return len(rows)


def run_sql(conn, path):
    conn.executescript(Path(path).read_text(encoding="utf-8"))


def p90(values):
    """90th percentile, linear interpolation (same method as numpy default)."""
    s = sorted(values)
    if not s:
        return 0.0
    k = (len(s) - 1) * 0.90
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def export_csv(conn, table, path):
    cur = conn.execute(f"SELECT * FROM {table}")
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    return len(rows)


def main():
    if DB.exists():
        DB.unlink()
    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)

    run_sql(conn, ROOT / "sql" / "schema.sql")
    counts = {}
    counts["bronze_orders"] = load_csv(conn, "bronze_orders", RAW / "orders_SAMPLE.csv")
    counts["bronze_stage_times"] = load_csv(conn, "bronze_stage_times", RAW / "stage_times_SAMPLE.csv")
    counts["bronze_defects"] = load_csv(conn, "bronze_defects", RAW / "defects_SAMPLE.csv")
    counts["bronze_products"] = load_csv(conn, "bronze_products", RAW / "products_SAMPLE.csv")
    run_sql(conn, ROOT / "sql" / "silver_orders.sql")
    run_sql(conn, ROOT / "sql" / "silver_stage_times.sql")
    run_sql(conn, ROOT / "sql" / "silver_defects.sql")
    run_sql(conn, ROOT / "sql" / "gold_dimensions.sql")

    # dim_date: every day of the months the orders span
    first, last = conn.execute(
        "SELECT MIN(order_date), MAX(order_date) FROM silver_orders").fetchone()
    fy, fm = int(first[:4]), int(first[5:7])
    ly, lm = int(last[:4]), int(last[5:7])
    d = date(fy, fm, 1)
    end = date(ly, lm, calendar.monthrange(ly, lm)[1])
    while d <= end:
        conn.execute("INSERT INTO dim_date VALUES (?, ?, ?)",
                     (d.isoformat(), d.strftime("%Y-%m"), d.weekday()))
        d += timedelta(days=1)

    run_sql(conn, ROOT / "sql" / "gold_facts.sql")
    run_sql(conn, ROOT / "sql" / "gold_marts.sql")

    # p90 cycle time per stage (minutes per unit, per order)
    for (stage,) in conn.execute("SELECT stage FROM dim_stage ORDER BY stage_order"):
        vals = [a / u for (a, u) in conn.execute(
            """SELECT s.actual_minutes, o.units_produced
               FROM fact_stage_times s JOIN fact_orders o
               ON o.order_id = s.order_id WHERE s.stage = ?""", (stage,))]
        conn.execute("UPDATE mart_cycle_time_by_stage SET p90_min_per_unit = ? "
                     "WHERE stage = ?", (round(p90(vals), 2), stage))
    conn.commit()

    for table in ["fact_orders", "fact_stage_times", "fact_defects"]:
        n = export_csv(conn, table, PROCESSED / f"{table}.csv")
        print(f"{table}: {n} rows -> data/processed/{table}.csv")
    for table in ["mart_cycle_time_by_stage", "mart_throughput_by_month",
                  "mart_defect_by_line", "mart_defect_by_product",
                  "mart_defect_by_cause", "mart_quality_cost_by_month"]:
        n = export_csv(conn, table, OUT / f"{table}.csv")
        print(f"{table}: {n} rows -> outputs/{table}.csv")

    for table in ["bronze_orders", "silver_orders", "silver_stage_times",
                  "silver_defects", "fact_orders", "fact_stage_times",
                  "fact_defects", "dim_product", "dim_line", "dim_stage",
                  "dim_date"]:
        n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {n}")
    conn.close()
    print(f"wrote {DB}")


if __name__ == "__main__":
    main()
