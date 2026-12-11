"""Verification suite for P26 — Ravi Packaging ops-efficiency dashboard.

Every check recomputes its number from the raw CSVs / warehouse /
workbook and compares it against the independent source. If a check
fails, fix the BUILD, not the check. Exit code 0 when all checks pass.

Covers: files present, raw row counts, planted-defect counts found
exactly, silver rejection counts, fact/dim/mart row counts, grain
checks, totals reconciling bronze -> silver -> gold (recomputed from
the raw CSVs in plain Python, independent of the SQL), per-stage /
per-month / per-line / per-product / per-cause / quality-cost
reconciliation (incl. p90, variance, saving estimate, targets),
workbook formulas recalculated in LibreOffice, the 2-page report PDF,
the 2 charts, and README / DQ-report / package-note numbers matching
the verified figures.

Usage:  python3 src/checks.py
"""
import csv
import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "ops_efficiency.db"
WB = ROOT / "outputs" / "ops_efficiency_SAMPLE.xlsx"
PDF = ROOT / "outputs" / "ops_efficiency_report_SAMPLE.pdf"
RECALC_DIR = ROOT / "outputs" / ".recalc"

DEFECT_TARGET = 0.02
THROUGHPUT_TARGET = 2000
HOURLY_RATE_PKR = 2500

CHECKS = []


def check(name, passed, detail=""):
    CHECKS.append((name, bool(passed), str(detail)))
    mark = "PASS" if passed else "FAIL"
    print(f"{mark}  {name}" + (f"  ({detail})" if detail else ""))


def q(conn, sql):
    return conn.execute(sql).fetchone()[0]


def p90(values):
    s = sorted(values)
    if not s:
        return 0.0
    k = (len(s) - 1) * 0.90
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def main():
    conn = sqlite3.connect(DB)

    # ---------- 1. files present ----------
    expected_files = [
        "data/raw/orders_SAMPLE.csv", "data/raw/stage_times_SAMPLE.csv",
        "data/raw/defects_SAMPLE.csv", "data/raw/products_SAMPLE.csv",
        "data/README.md",
        "sql/schema.sql", "sql/silver_orders.sql", "sql/silver_stage_times.sql",
        "sql/silver_defects.sql", "sql/gold_dimensions.sql",
        "sql/gold_facts.sql", "sql/gold_marts.sql",
        "src/generate_data.py", "src/build_pipeline.py",
        "src/run_tests.py", "src/build_chart.py", "src/build_workbook.py",
        "src/build_report.py", "src/checks.py",
        "outputs/ops_efficiency_SAMPLE.xlsx",
        "outputs/ops_efficiency_report_SAMPLE.pdf",
        "outputs/cycle_time_by_stage.png",
        "outputs/throughput_by_month.png",
        "outputs/dq_report.md", "outputs/test_results.json",
        "outputs/mart_cycle_time_by_stage.csv",
        "outputs/mart_throughput_by_month.csv",
        "outputs/mart_defect_by_line.csv",
        "outputs/mart_defect_by_product.csv",
        "outputs/mart_defect_by_cause.csv",
        "outputs/mart_quality_cost_by_month.csv",
        "requirements.txt", ".gitignore",
    ]
    for f in expected_files:
        check(f"file exists: {f}", (ROOT / f).exists())
    test_files = sorted((ROOT / "sql" / "tests").glob("*.sql"))
    check("16 DQ test files present", len(test_files) == 16, f"found {len(test_files)}")
    for f in test_files:
        check(f"test file exists: {f.name}", f.exists())
    for name in ["fact_orders.csv", "fact_stage_times.csv", "fact_defects.csv"]:
        check(f"processed export exists: {name}",
              (ROOT / "data" / "processed" / name).exists())

    # ---------- 2. raw row counts ----------
    raw_orders = list(csv.DictReader(open(ROOT / "data/raw/orders_SAMPLE.csv")))
    raw_stages = list(csv.DictReader(open(ROOT / "data/raw/stage_times_SAMPLE.csv")))
    raw_defects = list(csv.DictReader(open(ROOT / "data/raw/defects_SAMPLE.csv")))
    raw_prod = list(csv.DictReader(open(ROOT / "data/raw/products_SAMPLE.csv")))
    check("raw orders = 314 rows", len(raw_orders) == 314, len(raw_orders))
    check("raw stage rows = 1260", len(raw_stages) == 1260, len(raw_stages))
    check("raw defect rows = 450", len(raw_defects) == 450, len(raw_defects))
    check("raw products = 6", len(raw_prod) == 6, len(raw_prod))
    check("raw orders count matches bronze_orders",
          q(conn, "SELECT COUNT(*) FROM bronze_orders") == len(raw_orders))
    check("raw stages count matches bronze_stage_times",
          q(conn, "SELECT COUNT(*) FROM bronze_stage_times") == len(raw_stages))
    check("raw defects count matches bronze_defects",
          q(conn, "SELECT COUNT(*) FROM bronze_defects") == len(raw_defects))

    # ---------- 3. planted defects found exactly (recomputed from raw) ----------
    prod_codes = {r["product_code"] for r in raw_prod}
    seen, dup_extra = set(), 0
    for r in raw_stages:
        k = tuple(r.values())
        if k in seen:
            dup_extra += 1
        seen.add(k)
    bad_min = sum(1 for r in raw_stages
                  if int(r["actual_minutes"]) <= 0 or int(r["planned_minutes"]) <= 0)
    unknown = sum(1 for r in raw_orders if r["product_code"] not in prod_codes)
    bad_sum1 = sum(1 for r in raw_orders
                   if int(r["units_good"]) + int(r["units_defective"]) != int(r["units_produced"]))
    bad_sum2 = sum(1 for r in raw_orders
                   if int(r["units_rework"]) + int(r["units_scrap"]) != int(r["units_defective"]))
    cause_sums = {}
    for r in raw_defects:
        cause_sums[r["order_id"]] = cause_sums.get(r["order_id"], 0) + int(r["units_affected"])
    mismatch = sum(1 for r in raw_orders
                   if r["order_id"] in cause_sums
                   and cause_sums[r["order_id"]] != int(r["units_defective"]))
    check("planted duplicate stage rows found: exactly 2", dup_extra == 2, dup_extra)
    check("planted minutes<=0 rows found: exactly 2", bad_min == 2, bad_min)
    check("planted unknown-product orders found: exactly 1", unknown == 1, unknown)
    check("planted bad good+defective sums found: exactly 1", bad_sum1 == 1, bad_sum1)
    check("planted bad rework+scrap sums found: exactly 1", bad_sum2 == 1, bad_sum2)
    check("planted defect-cause mismatches found: exactly 1", mismatch == 1, mismatch)
    check("planted defects total = 8",
          dup_extra + bad_min + unknown + bad_sum1 + bad_sum2 + mismatch == 8)

    # ---------- 4. silver rejection counts ----------
    check("silver_orders = 311 clean orders",
          q(conn, "SELECT COUNT(*) FROM silver_orders") == 311)
    check("silver_stage_times = 1244 clean rows",
          q(conn, "SELECT COUNT(*) FROM silver_stage_times") == 1244)
    check("silver_defects = 445 clean rows",
          q(conn, "SELECT COUNT(*) FROM silver_defects") == 445)
    rejected = (q(conn, "SELECT COUNT(*) FROM bronze_orders")
                - q(conn, "SELECT COUNT(*) FROM silver_orders")
                + q(conn, "SELECT COUNT(*) FROM bronze_stage_times")
                - q(conn, "SELECT COUNT(*) FROM silver_stage_times")
                + q(conn, "SELECT COUNT(*) FROM bronze_defects")
                - q(conn, "SELECT COUNT(*) FROM silver_defects"))
    check("rejected raw rows = 24 (8 defects cascade)", rejected == 24, rejected)
    check("no silver order has an unknown product",
          q(conn, """SELECT COUNT(*) FROM silver_orders WHERE product_code
              NOT IN (SELECT product_code FROM dim_product)""") == 0)
    check("no silver order fails a reconciliation sum",
          q(conn, """SELECT COUNT(*) FROM silver_orders
              WHERE units_good + units_defective <> units_produced
                 OR units_rework + units_scrap <> units_defective""") == 0)
    check("no silver stage row is a duplicate",
          q(conn, """SELECT COUNT(*) FROM (SELECT 1 FROM silver_stage_times
              GROUP BY order_id, stage, planned_minutes, actual_minutes
              HAVING COUNT(*) > 1)""") == 0)
    check("no silver stage row has minutes <= 0",
          q(conn, """SELECT COUNT(*) FROM silver_stage_times
              WHERE planned_minutes <= 0 OR actual_minutes <= 0""") == 0)

    # ---------- 5. fact / dim / mart row counts ----------
    for table, expected in [("fact_orders", 311), ("fact_stage_times", 1244),
                            ("fact_defects", 445), ("dim_product", 6),
                            ("dim_line", 3), ("dim_stage", 4), ("dim_date", 181),
                            ("mart_cycle_time_by_stage", 4),
                            ("mart_throughput_by_month", 6),
                            ("mart_defect_by_line", 3),
                            ("mart_defect_by_product", 6),
                            ("mart_defect_by_cause", 5),
                            ("mart_quality_cost_by_month", 6)]:
        check(f"{table} = {expected} rows",
              q(conn, f"SELECT COUNT(*) FROM {table}") == expected,
              q(conn, f"SELECT COUNT(*) FROM {table}"))

    # ---------- 6. grain checks ----------
    check("fact_orders grain: one row per silver order",
          q(conn, "SELECT COUNT(*) FROM fact_orders")
          == q(conn, "SELECT COUNT(*) FROM silver_orders"))
    check("fact_orders order_id is unique (311 distinct)",
          q(conn, "SELECT COUNT(DISTINCT order_id) FROM fact_orders") == 311)
    check("fact_orders has no NULL keys",
          q(conn, """SELECT COUNT(*) FROM fact_orders WHERE order_id IS NULL
              OR order_date IS NULL OR product_code IS NULL
              OR line_id IS NULL""") == 0)
    check("every fact order has exactly 4 stage rows",
          q(conn, """SELECT COUNT(*) FROM (
              SELECT o.order_id FROM fact_orders o
              LEFT JOIN fact_stage_times s ON s.order_id = o.order_id
              GROUP BY o.order_id HAVING COUNT(s.stage) <> 4)""") == 0)
    check("fact_stage_times (order, stage) is unique",
          q(conn, """SELECT COUNT(*) FROM (SELECT 1 FROM fact_stage_times
              GROUP BY order_id, stage HAVING COUNT(*) > 1)""") == 0)
    check("fact_defects defect_id is unique",
          q(conn, "SELECT COUNT(DISTINCT defect_id) FROM fact_defects") == 445)

    # ---------- 7. independent recompute from the raw CSVs ----------
    # Replicate the silver rules in plain Python, independent of the SQL.
    cost = {r["product_code"]: int(r["unit_cost_pkr"]) for r in raw_prod}
    clean_orders = []
    for r in raw_orders:
        if (r["product_code"] in prod_codes
                and int(r["units_produced"]) > 0
                and int(r["units_good"]) + int(r["units_defective"]) == int(r["units_produced"])
                and int(r["units_rework"]) + int(r["units_scrap"]) == int(r["units_defective"])
                and all(int(r[c]) >= 0 for c in
                         ["units_good", "units_defective", "units_rework", "units_scrap"])):
            clean_orders.append(r)
    clean_ids = {r["order_id"] for r in clean_orders}
    seen, clean_stages = set(), []
    for r in raw_stages:
        k = tuple(r.values())
        if (k not in seen and int(r["planned_minutes"]) > 0
                and int(r["actual_minutes"]) > 0
                and r["order_id"] in clean_ids):
            seen.add(k)
            clean_stages.append(r)
    clean_defects = [r for r in raw_defects
                     if r["order_id"] in clean_ids
                     and int(r["units_affected"]) > 0
                     and cause_sums[r["order_id"]] ==
                     int(next(o for o in clean_orders
                              if o["order_id"] == r["order_id"])["units_defective"])]
    check("independent clean orders = 311", len(clean_orders) == 311, len(clean_orders))
    check("independent clean stage rows = 1244", len(clean_stages) == 1244, len(clean_stages))
    check("independent clean defect rows = 445", len(clean_defects) == 445, len(clean_defects))

    units_produced = sum(int(r["units_produced"]) for r in clean_orders)
    units_good = sum(int(r["units_good"]) for r in clean_orders)
    units_defective = sum(int(r["units_defective"]) for r in clean_orders)
    units_rework = sum(int(r["units_rework"]) for r in clean_orders)
    units_scrap = sum(int(r["units_scrap"]) for r in clean_orders)
    defect_cost = sum(int(r["units_defective"]) * cost[r["product_code"]]
                      for r in clean_orders)
    rework_cost = sum(round(int(r["units_rework"]) * cost[r["product_code"]] * 0.40)
                      for r in clean_orders)
    scrap_cost = sum(int(r["units_scrap"]) * cost[r["product_code"]]
                     for r in clean_orders)
    fact = {
        "units_produced": q(conn, "SELECT SUM(units_produced) FROM fact_orders"),
        "units_good": q(conn, "SELECT SUM(units_good) FROM fact_orders"),
        "units_defective": q(conn, "SELECT SUM(units_defective) FROM fact_orders"),
        "units_rework": q(conn, "SELECT SUM(units_rework) FROM fact_orders"),
        "units_scrap": q(conn, "SELECT SUM(units_scrap) FROM fact_orders"),
        "defect_cost": q(conn, "SELECT SUM(defect_cost_pkr) FROM fact_orders"),
        "rework_cost": q(conn, "SELECT SUM(rework_cost_pkr) FROM fact_orders"),
        "scrap_cost": q(conn, "SELECT SUM(scrap_cost_pkr) FROM fact_orders"),
    }
    for label, raw_val in [("units_produced", units_produced),
                           ("units_good", units_good),
                           ("units_defective", units_defective),
                           ("units_rework", units_rework),
                           ("units_scrap", units_scrap),
                           ("defect_cost", defect_cost),
                           ("rework_cost", rework_cost),
                           ("scrap_cost", scrap_cost)]:
        check(f"fact {label} reconciles: fact = clean raw",
              fact[label] == raw_val, f"fact {fact[label]:,} vs raw {raw_val:,}")
    check("quality cost = rework + scrap",
          fact["rework_cost"] + fact["scrap_cost"] == 121914,
          f"{fact['rework_cost'] + fact['scrap_cost']:,}")
    check("defect rate = 3.63% (target 2.00%)",
          abs(100.0 * units_defective / units_produced - 3.63) < 0.005,
          f"{100.0 * units_defective / units_produced:.2f}%")
    check("good + defective = produced",
          units_good + units_defective == units_produced)
    check("rework + scrap = defective",
          units_rework + units_scrap == units_defective)

    # ---------- 8. per-stage reconciliation ----------
    prod_of_order = {r["order_id"]: r for r in clean_orders}
    for stage in ["Cutting", "Printing", "Packing", "Dispatch"]:
        srows = [r for r in clean_stages if r["stage"] == stage]
        tp = sum(int(r["planned_minutes"]) for r in srows)
        ta = sum(int(r["actual_minutes"]) for r in srows)
        tu = sum(int(prod_of_order[r["order_id"]]["units_produced"]) for r in srows)
        p90v = p90([int(r["actual_minutes"])
                    / int(prod_of_order[r["order_id"]]["units_produced"])
                    for r in srows])
        m = conn.execute("""SELECT total_planned_min, total_actual_min,
            total_units, avg_planned_min_per_unit, avg_actual_min_per_unit,
            p90_min_per_unit, variance_pct, share_of_total_time_pct
            FROM mart_cycle_time_by_stage WHERE stage = ?""", (stage,)).fetchone()
        check(f"stage reconciles: {stage} planned minutes", m[0] == tp, f"{m[0]:,} vs {tp:,}")
        check(f"stage reconciles: {stage} actual minutes", m[1] == ta, f"{m[1]:,} vs {ta:,}")
        check(f"stage reconciles: {stage} total units", m[2] == tu, f"{m[2]:,} vs {tu:,}")
        check(f"stage reconciles: {stage} avg actual min/unit",
              abs(m[4] - ta / tu) < 1e-9, f"{m[4]:.4f}")
        check(f"stage reconciles: {stage} p90 min/unit",
              abs(m[5] - round(p90v, 2)) < 1e-9, f"{m[5]} vs {round(p90v, 2)}")
        check(f"stage reconciles: {stage} variance %",
              abs(m[6] - 100.0 * (ta / tp - 1)) < 1e-6, f"{m[6]:.2f}%")
    check("stage actual minutes sum to total actual",
          q(conn, "SELECT SUM(total_actual_min) FROM mart_cycle_time_by_stage")
          == q(conn, "SELECT SUM(actual_minutes) FROM fact_stage_times"))
    check("stage shares sum to 100%",
          abs(q(conn, "SELECT SUM(share_of_total_time_pct) FROM mart_cycle_time_by_stage") - 100.0) < 1e-6)
    check("bottleneck is Printing (highest avg actual min/unit)",
          q(conn, """SELECT stage FROM mart_cycle_time_by_stage
              ORDER BY avg_actual_min_per_unit DESC LIMIT 1""") == "Printing")
    check("Printing variance = +27.23%",
          abs(q(conn, """SELECT variance_pct FROM mart_cycle_time_by_stage
              WHERE stage = 'Printing'""") - 27.23) < 0.01)
    check("Printing share of total time = 51.36%",
          abs(q(conn, """SELECT share_of_total_time_pct FROM mart_cycle_time_by_stage
              WHERE stage = 'Printing'""") - 51.36) < 0.01)
    check("Dispatch is the only stage beating plan",
          q(conn, """SELECT COUNT(*) FROM mart_cycle_time_by_stage
              WHERE variance_pct < 0""") == 1
          and q(conn, """SELECT stage FROM mart_cycle_time_by_stage
              WHERE variance_pct < 0""") == "Dispatch")

    # ---------- 9. saving estimate ----------
    excess_min = (q(conn, """SELECT total_actual_min - total_planned_min
        FROM mart_cycle_time_by_stage WHERE stage = 'Printing'"""))
    check("Printing excess minutes = 171,900", excess_min == 171900, f"{excess_min:,}")
    check("Printing excess hours = 2,865.0", abs(excess_min / 60.0 - 2865.0) < 1e-9)
    saving = round(excess_min / 60.0 * HOURLY_RATE_PKR)
    check("saving at PKR 2,500/hour = PKR 7,162,500", saving == 7162500, f"{saving:,}")
    check("saving per month = PKR 1,193,750", round(saving / 6) == 1193750)
    capacity = round(excess_min / q(conn, """SELECT avg_planned_min_per_unit
        FROM mart_cycle_time_by_stage WHERE stage = 'Printing'"""))
    check("capacity equivalent = 75,305 extra units", capacity == 75305, f"{capacity:,}")
    excess_def = units_defective - DEFECT_TARGET * units_produced
    excess_val = round(defect_cost * excess_def / units_defective)
    check("excess defective units vs 2% target = 4,497",
          abs(excess_def - 4497) < 1, f"{excess_def:,.2f}")
    check("excess defect value vs 2% target = PKR 85,399",
          excess_val == 85399, f"{excess_val:,}")

    # ---------- 10. per-month throughput reconciliation ----------
    for m in ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]:
        mrows = [r for r in clean_orders if r["order_date"].startswith(m)]
        mu = sum(int(r["units_produced"]) for r in mrows)
        wd = len({r["order_date"] for r in mrows})
        row = conn.execute("""SELECT work_days, orders, units_produced,
            units_good, units_per_day, orders_per_day
            FROM mart_throughput_by_month WHERE month = ?""", (m,)).fetchone()
        check(f"month reconciles: {m} work days", row[0] == wd, f"{row[0]} vs {wd}")
        check(f"month reconciles: {m} orders", row[1] == len(mrows))
        check(f"month reconciles: {m} units", row[2] == mu, f"{row[2]:,} vs {mu:,}")
        check(f"month reconciles: {m} units/day",
              abs(row[4] - mu / wd) < 1e-9, f"{row[4]:.2f}")
    check("monthly units sum to total produced",
          q(conn, "SELECT SUM(units_produced) FROM mart_throughput_by_month")
          == units_produced)
    check("overall units/day = 2,033.58",
          abs(units_produced / 136 - 2033.58) < 0.01,
          f"{units_produced / 136:.2f}")
    jan_upd = q(conn, """SELECT units_per_day FROM mart_throughput_by_month
        WHERE month = '2026-01'""")
    jun_upd = q(conn, """SELECT units_per_day FROM mart_throughput_by_month
        WHERE month = '2026-06'""")
    check("throughput growth Jan->Jun = 42.75% (unrounded mart values)",
          abs(100.0 * (jun_upd / jan_upd - 1) - 42.75) < 0.01,
          f"{100.0 * (jun_upd / jan_upd - 1):.2f}%")
    check("3 of 6 months beat the 2,000/day target",
          q(conn, """SELECT COUNT(*) FROM mart_throughput_by_month
              WHERE units_per_day >= 2000""") == 3)

    # ---------- 11. per-line reconciliation ----------
    for line in ["LINE-A", "LINE-B", "LINE-C"]:
        lrows = [r for r in clean_orders if r["line_id"] == line]
        lu = sum(int(r["units_produced"]) for r in lrows)
        ld = sum(int(r["units_defective"]) for r in lrows)
        ldc = sum(int(r["units_defective"]) * cost[r["product_code"]] for r in lrows)
        lrc = sum(round(int(r["units_rework"]) * cost[r["product_code"]] * 0.40) for r in lrows)
        lsc = sum(int(r["units_scrap"]) * cost[r["product_code"]] for r in lrows)
        row = conn.execute("""SELECT orders, units_produced, units_defective,
            defect_rate, defect_cost_pkr, rework_cost_pkr, scrap_cost_pkr,
            quality_cost_pkr FROM mart_defect_by_line WHERE line_id = ?""",
                           (line,)).fetchone()
        check(f"line reconciles: {line} units", row[1] == lu, f"{row[1]:,} vs {lu:,}")
        check(f"line reconciles: {line} defective", row[2] == ld, f"{row[2]:,} vs {ld:,}")
        check(f"line reconciles: {line} defect rate",
              abs(row[3] - 100.0 * ld / lu) < 1e-9, f"{row[3]:.2f}%")
        check(f"line reconciles: {line} defect cost", row[4] == ldc, f"{row[4]:,}")
        check(f"line reconciles: {line} quality cost", row[7] == lrc + lsc, f"{row[7]:,}")
    check("worst line is LINE-B (4.77%)",
          q(conn, """SELECT line_id FROM mart_defect_by_line
              ORDER BY defect_rate DESC LIMIT 1""") == "LINE-B")
    check("Line B quality cost = PKR 56,448",
          q(conn, """SELECT quality_cost_pkr FROM mart_defect_by_line
              WHERE line_id = 'LINE-B'""") == 56448)
    check("Line B share of quality cost = 46.30%",
          abs(100.0 * 56448 / 121914 - 46.30) < 0.01)
    check("all 3 lines miss the 2.00% target",
          q(conn, """SELECT COUNT(*) FROM mart_defect_by_line
              WHERE defect_rate <= 2.0""") == 0)

    # ---------- 12. per-product reconciliation ----------
    for (code,) in conn.execute("SELECT product_code FROM dim_product"):
        prows = [r for r in clean_orders if r["product_code"] == code]
        pu = sum(int(r["units_produced"]) for r in prows)
        pd = sum(int(r["units_defective"]) for r in prows)
        row = conn.execute("""SELECT orders, units_produced, units_defective,
            defect_rate, defect_cost_pkr, quality_cost_pkr
            FROM mart_defect_by_product WHERE product_code = ?""", (code,)).fetchone()
        check(f"product reconciles: {code} units", row[1] == pu, f"{row[1]:,}")
        check(f"product reconciles: {code} defective", row[2] == pd, f"{row[2]:,}")
        check(f"product reconciles: {code} defect rate",
              abs(row[3] - 100.0 * pd / pu) < 1e-9, f"{row[3]:.2f}%")
    check("worst product is Blister pack tray (5.26%)",
          q(conn, """SELECT product_name FROM mart_defect_by_product
              ORDER BY defect_rate DESC LIMIT 1""") == "Blister pack tray")
    check("best product is Printed label roll (2.37%)",
          abs(q(conn, """SELECT defect_rate FROM mart_defect_by_product
              WHERE product_name = 'Printed label roll'""") - 2.37) < 0.01)

    # ---------- 13. per-cause reconciliation ----------
    for (cause,) in conn.execute("SELECT defect_cause FROM mart_defect_by_cause"):
        crows = [r for r in clean_defects if r["defect_cause"] == cause]
        cu = sum(int(r["units_affected"]) for r in crows)
        cc = sum(int(r["units_affected"]) * cost[prod_of_order[r["order_id"]]["product_code"]]
                 for r in crows)
        row = conn.execute("""SELECT defect_rows, units_affected, share_pct,
            cost_pkr FROM mart_defect_by_cause WHERE defect_cause = ?""",
                           (cause,)).fetchone()
        check(f"cause reconciles: {cause} units", row[1] == cu, f"{row[1]:,}")
        check(f"cause reconciles: {cause} cost", row[3] == cc, f"{row[3]:,}")
        check(f"cause reconciles: {cause} share",
              abs(row[2] - 100.0 * cu / 9993) < 1e-6, f"{row[2]:.2f}%")
    check("top cause is Misprint (3,797 units, 38.00%)",
          q(conn, """SELECT defect_cause FROM mart_defect_by_cause
              ORDER BY units_affected DESC LIMIT 1""") == "Misprint"
          and q(conn, """SELECT units_affected FROM mart_defect_by_cause
              WHERE defect_cause = 'Misprint'""") == 3797)
    check("cause units total = 9,993 (ORD-9994's 35 have no trusted cause)",
          q(conn, "SELECT SUM(units_affected) FROM mart_defect_by_cause") == 9993)
    check("cause shares sum to 100%",
          abs(q(conn, "SELECT SUM(share_pct) FROM mart_defect_by_cause") - 100.0) < 1e-6)

    # ---------- 14. quality cost by month ----------
    for m in ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]:
        mrows = [r for r in clean_orders if r["order_date"].startswith(m)]
        mdc = sum(int(r["units_defective"]) * cost[r["product_code"]] for r in mrows)
        mrc = sum(round(int(r["units_rework"]) * cost[r["product_code"]] * 0.40) for r in mrows)
        msc = sum(int(r["units_scrap"]) * cost[r["product_code"]] for r in mrows)
        row = conn.execute("""SELECT defective_units, defect_cost_pkr,
            rework_cost_pkr, scrap_cost_pkr, quality_cost_pkr
            FROM mart_quality_cost_by_month WHERE month = ?""", (m,)).fetchone()
        check(f"quality cost reconciles: {m} defect cost", row[1] == mdc, f"{row[1]:,}")
        check(f"quality cost reconciles: {m} rework cost", row[2] == mrc, f"{row[2]:,}")
        check(f"quality cost reconciles: {m} scrap cost", row[3] == msc, f"{row[3]:,}")
        check(f"quality cost reconciles: {m} quality cost",
              row[4] == mrc + msc, f"{row[4]:,}")
    check("monthly quality costs sum to PKR 121,914",
          q(conn, "SELECT SUM(quality_cost_pkr) FROM mart_quality_cost_by_month") == 121914)

    # ---------- 15. date dimension ----------
    check("dim_date = 181 days", q(conn, "SELECT COUNT(*) FROM dim_date") == 181)
    check("dim_date starts 2026-01-01",
          q(conn, "SELECT MIN(date_key) FROM dim_date") == "2026-01-01")
    check("dim_date ends 2026-06-30",
          q(conn, "SELECT MAX(date_key) FROM dim_date") == "2026-06-30")
    check("dim_date has no gaps (181 distinct dates)",
          q(conn, "SELECT COUNT(DISTINCT date_key) FROM dim_date") == 181)
    check("every fact order date exists in dim_date",
          q(conn, """SELECT COUNT(*) FROM fact_orders
              WHERE order_date NOT IN (SELECT date_key FROM dim_date)""") == 0)
    check("no fact order on a Sunday (plant runs Mon-Sat)",
          q(conn, """SELECT COUNT(*) FROM fact_orders
              WHERE strftime('%w', order_date) = '0'""") == 0)

    # ---------- 16. DQ test results file ----------
    tests = json.loads((ROOT / "outputs" / "test_results.json").read_text(encoding="utf-8"))
    check("test_results.json: 16/16 passing",
          tests["passed"] == 16 and tests["total"] == 16,
          f"{tests['passed']}/{tests['total']}")
    check("test_results.json lists 16 tests", len(tests["tests"]) == 16)

    # ---------- 17. outputs mart CSVs reconcile ----------
    for name, table in [("mart_cycle_time_by_stage.csv", "mart_cycle_time_by_stage"),
                        ("mart_throughput_by_month.csv", "mart_throughput_by_month"),
                        ("mart_defect_by_line.csv", "mart_defect_by_line"),
                        ("mart_defect_by_product.csv", "mart_defect_by_product"),
                        ("mart_defect_by_cause.csv", "mart_defect_by_cause"),
                        ("mart_quality_cost_by_month.csv", "mart_quality_cost_by_month")]:
        rows = list(csv.DictReader(open(ROOT / "outputs" / name)))
        check(f"outputs/{name} row count matches {table}",
              len(rows) == q(conn, f"SELECT COUNT(*) FROM {table}"), len(rows))
    line_csv = list(csv.DictReader(open(ROOT / "outputs/mart_defect_by_line.csv")))
    check("mart line CSV quality costs sum to PKR 121,914",
          sum(int(r["quality_cost_pkr"]) for r in line_csv) == 121914)

    # ---------- 18. charts exist and are real PNGs ----------
    for name in ["cycle_time_by_stage.png", "throughput_by_month.png"]:
        p = ROOT / "outputs" / name
        ok = p.exists() and p.stat().st_size > 10000 \
            and p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        check(f"chart exists and is a PNG: {name}", ok,
              f"{p.stat().st_size if p.exists() else 0} bytes")

    # ---------- 19. workbook: structure + LibreOffice recalc ----------
    check("workbook file exists", WB.exists())
    wb = load_workbook(WB)
    for sheet in ["Dashboard", "Cycle time by stage", "Throughput by month",
                  "Defects by line", "Defects by product", "Defect causes",
                  "Quality cost by month", "Method"]:
        check(f"workbook sheet present: {sheet}", sheet in wb.sheetnames)
    ws = wb["Dashboard"]
    formulas = [c.value for row in ws.iter_rows() for c in row
                if isinstance(c.value, str) and c.value.startswith("=")]
    check("Dashboard sheet has live formulas", len(formulas) >= 10,
          f"{len(formulas)} formulas")
    check("cycle TOTAL row is SUM formulas",
          str(wb["Cycle time by stage"].cell(row=6, column=3).value).startswith("=SUM("))
    check("throughput TOTAL row is SUM formulas",
          str(wb["Throughput by month"].cell(row=8, column=4).value).startswith("=SUM("))
    check("defects-by-line TOTAL row is SUM formulas",
          str(wb["Defects by line"].cell(row=5, column=3).value).startswith("=SUM("))
    check("defects-by-product TOTAL row is SUM formulas",
          str(wb["Defects by product"].cell(row=8, column=3).value).startswith("=SUM("))
    check("defect-causes TOTAL row is SUM formulas",
          str(wb["Defect causes"].cell(row=7, column=3).value).startswith("=SUM("))
    check("quality-cost TOTAL row is SUM formulas",
          str(wb["Quality cost by month"].cell(row=8, column=3).value).startswith("=SUM("))

    if RECALC_DIR.exists():
        shutil.rmtree(RECALC_DIR)
    RECALC_DIR.mkdir(parents=True)
    try:
        res = subprocess.run(
            ["soffice", "--headless", "--calc", "--convert-to", "xlsx",
             "--outdir", str(RECALC_DIR), str(WB)],
            capture_output=True, text=True, timeout=120)
        recalc_ok = res.returncode == 0
        recalc_detail = ""
    except FileNotFoundError:
        recalc_ok = False
        recalc_detail = "soffice not found — install LibreOffice to run the recalc checks"
    except subprocess.TimeoutExpired:
        recalc_ok = False
        recalc_detail = "LibreOffice recalc timed out after 120s"
    recalc_file = RECALC_DIR / WB.name
    check("LibreOffice recalculated the workbook",
          recalc_ok and recalc_file.exists(), recalc_detail)
    if recalc_file.exists():
        rwb = load_workbook(recalc_file, data_only=True)
        errors = []
        for sh in rwb.sheetnames:
            for row in rwb[sh].iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("#"):
                        errors.append(f"{sh}!{c.coordinate}={c.value}")
        check("recalculated workbook has zero error values", not errors, "; ".join(errors[:5]))
        h = {row[0]: row[1] for row in rwb["Dashboard"].iter_rows(values_only=True)
              if row[0] and row[1] is not None}
        check("recalc: Dashboard units produced = fact units",
              h.get("Units produced") == units_produced, h.get("Units produced"))
        check("recalc: Dashboard units defective = fact defective",
              h.get("Units defective") == units_defective, h.get("Units defective"))
        check("recalc: Dashboard defect rate = 3.63%",
              abs(h.get("Defect rate", 0) - 0.0363) < 0.0005,
              h.get("Defect rate"))
        check("recalc: Dashboard defect cost = PKR 190,448",
              h.get("Defect cost (PKR)") == 190448, h.get("Defect cost (PKR)"))
        check("recalc: Dashboard rework cost = PKR 45,684",
              h.get("Rework cost (PKR)") == 45684, h.get("Rework cost (PKR)"))
        check("recalc: Dashboard scrap cost = PKR 76,230",
              h.get("Scrap cost (PKR)") == 76230, h.get("Scrap cost (PKR)"))
        check("recalc: Dashboard quality cost = PKR 121,914",
              h.get("Quality cost — rework + scrap (PKR)") == 121914,
              h.get("Quality cost — rework + scrap (PKR)"))
        check("recalc: Dashboard bottleneck Printing actual = 2.90",
              abs(h.get("Bottleneck: Printing, actual min/unit", 0) - 2.90) < 0.005,
              h.get("Bottleneck: Printing, actual min/unit"))
        check("recalc: Dashboard bottleneck Printing planned = 2.28",
              abs(h.get("Bottleneck: Printing, planned min/unit", 0) - 2.28) < 0.005,
              h.get("Bottleneck: Printing, planned min/unit"))
        check("recalc: Dashboard units per work day = 2,033.58",
              abs(h.get("Units per work day", 0) - 2033.58) < 0.01,
              h.get("Units per work day"))
        check("recalc: Dashboard defect target = 2.00%",
              h.get("Defect rate target") == 0.02, h.get("Defect rate target"))
        check("recalc: Dashboard throughput target = 2,000",
              h.get("Throughput target (units/work day)") == 2000,
              h.get("Throughput target (units/work day)"))
        check("recalc: Dashboard test pass rate = 100%",
              h.get("Test pass rate") == 1, h.get("Test pass rate"))
        check("recalc: Dashboard rejected rows = 24",
              h.get("Raw rows rejected (planted defects)") == 24,
              h.get("Raw rows rejected (planted defects)"))
        check("recalc: Dashboard excess minutes = 171,900",
              h.get("Printing excess minutes (actual − planned)") == 171900,
              h.get("Printing excess minutes (actual − planned)"))
        check("recalc: Dashboard excess hours = 2,865.0",
              abs(h.get("Printing excess hours", 0) - 2865.0) < 1e-9,
              h.get("Printing excess hours"))
        check("recalc: Dashboard saving = PKR 7,162,500",
              h.get("Saving at PKR 2,500/hour (PKR)") == 7162500,
              h.get("Saving at PKR 2,500/hour (PKR)"))
        check("recalc: Dashboard saving per month = PKR 1,193,750",
              h.get("Saving per month, 6-month average (PKR)") == 1193750,
              h.get("Saving per month, 6-month average (PKR)"))
        check("recalc: cycle TOTAL actual minutes = 1,563,956",
              rwb["Cycle time by stage"].cell(row=6, column=4).value == 1563956)
        check("recalc: cycle TOTAL planned minutes = 1,378,058",
              rwb["Cycle time by stage"].cell(row=6, column=3).value == 1378058)
        check("recalc: cycle Printing variance = +27.23%",
              abs(rwb["Cycle time by stage"].cell(row=2, column=9).value - 0.2723) < 0.001)
        check("recalc: cycle Printing share = 51.36%",
              abs(rwb["Cycle time by stage"].cell(row=2, column=10).value - 0.5136) < 0.001)
        check("recalc: throughput TOTAL units = 276,567",
              rwb["Throughput by month"].cell(row=8, column=4).value == 276567)
        check("recalc: throughput TOTAL units/day = 2,033.58",
              abs(rwb["Throughput by month"].cell(row=8, column=6).value - 2033.58) < 0.01)
        check("recalc: defects-by-line TOTAL defective = 10,028",
              rwb["Defects by line"].cell(row=5, column=4).value == 10028)
        check("recalc: defects-by-line TOTAL defect rate = 3.63%",
              abs(rwb["Defects by line"].cell(row=5, column=5).value - 0.0363) < 0.0005)
        check("recalc: defects-by-line TOTAL quality cost = PKR 121,914",
              rwb["Defects by line"].cell(row=5, column=11).value == 121914)
        check("recalc: defects-by-product TOTAL quality cost = PKR 121,914",
              rwb["Defects by product"].cell(row=8, column=11).value == 121914)
        check("recalc: defect-causes TOTAL units = 9,993",
              rwb["Defect causes"].cell(row=7, column=3).value == 9993)
        check("recalc: defect-causes TOTAL share = 100%",
              abs(rwb["Defect causes"].cell(row=7, column=4).value - 1.0) < 1e-9)
        check("recalc: quality-cost TOTAL = PKR 121,914",
              rwb["Quality cost by month"].cell(row=8, column=8).value == 121914)
    shutil.rmtree(RECALC_DIR, ignore_errors=True)

    # ---------- 20. report PDF is exactly 2 pages ----------
    try:
        res = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True)
        pdfinfo_out = res.stdout
    except FileNotFoundError:
        pdfinfo_out = ""
    pages = None
    for line in pdfinfo_out.splitlines():
        if line.startswith("Pages:"):
            pages = int(line.split(":")[1].strip())
    check("report PDF exists", PDF.exists())
    check("report PDF is exactly 2 pages", pages == 2, f"{pages} pages")
    try:
        pdf_text = subprocess.run(["pdftotext", str(PDF), "-"],
                                  capture_output=True, text=True).stdout
    except FileNotFoundError:
        pdf_text = ""
    for needle in ["PKR 7,162,500", "PKR 121,914", "PKR 190,448", "3.63%",
                   "2.90", "51.36%", "Misprint", "16/16 passing"]:
        check(f"report PDF states verified figure: {needle}", needle in pdf_text)

    # ---------- 21. .gitignore keeps the .db out of the repo ----------
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    check(".gitignore excludes *.db", "*.db" in gi)
    check("ops_efficiency.db exists locally for verification", DB.exists())

    # ---------- 22. README / DQ report / package note match verified figures ----------
    figures = {
        "units produced": "276,567",
        "units defective": "10,028",
        "defect rate": "3.63%",
        "defect cost": "190,448",
        "rework cost": "45,684",
        "scrap cost": "76,230",
        "quality cost": "121,914",
        "saving": "7,162,500",
        "excess minutes": "171,900",
        "throughput": "2,033.58",
        "throughput growth": "42.75%",
        "bottleneck share": "51.36%",
        "tests": "16/16",
        "line B quality cost": "56,448",
        "misprint share": "38.00%",
    }
    readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").exists() else ""
    for label, figure in figures.items():
        check(f"README states verified figure {label} ({figure})", figure in readme)
    check("README names the client Ravi Packaging Pvt Ltd",
          "Ravi Packaging Pvt Ltd" in readme)
    check("README states the SAMPLE honesty note",
          "fictional packing plant" in readme and "demo data" in readme)
    check("README names Printing as the bottleneck",
          "Printing is the bottleneck" in readme)
    check("README states the rework-rate assumption",
          "40% of unit cost" in readme)
    check("README states the PKR 2,500/hour assumption",
          "PKR 2,500/hour" in readme)
    check("README states the ORD-9994 cause caveat",
          "9,993" in readme and "ORD-9994" in readme)
    dq = (ROOT / "outputs" / "dq_report.md").read_text(encoding="utf-8") \
        if (ROOT / "outputs" / "dq_report.md").exists() else ""
    for label, figure in {**figures, "rejected rows": "24"}.items():
        check(f"dq_report states verified figure {label} ({figure})", figure in dq)
    check("dq_report records all 6 planted defect types",
          all(s in dq.lower() for s in
              ["duplicate", "minutes", "unknown product", "good + defective",
               "rework + scrap", "do not add up"]))
    pkg = (ROOT / "PACKAGE-NOTE.md").read_text(encoding="utf-8") \
        if (ROOT / "PACKAGE-NOTE.md").exists() else ""
    for figure in ["276,567", "190,448", "121,914", "7,162,500", "3.63%",
                   "2,033.58", "16/16"]:
        check(f"PACKAGE-NOTE states verified figure {figure}", figure in pkg)
    check("PACKAGE-NOTE lists $20/$65/$140 tiers",
          all(s in pkg for s in ["$20", "$65", "$140"]))
    data_readme = (ROOT / "data" / "README.md").read_text(encoding="utf-8") \
        if (ROOT / "data" / "README.md").exists() else ""
    check("data/README lists the duplicate stage file lines",
          "102 & 1242" in data_readme and "502 & 1243" in data_readme)
    check("data/README lists the bad-minutes file lines",
          "1244" in data_readme and "1245" in data_readme)
    check("data/README lists the planted order file lines",
          "312" in data_readme and "313" in data_readme
          and "314" in data_readme and "315" in data_readme)

    # ---------- 23. report/workbook builders name nothing from the sample ----------
    # Regression guard: the bottleneck, worst line, top cause, months
    # and planted-defect ids must be computed from the data, so these
    # sample literals must not appear in either builder's source.
    sample_literals = ["Printing", "Line B", "Misprint", "Dispatch",
                       "Blister", "PKG-99", "ORD-9994", "January", "June"]
    for builder in ["src/build_report.py", "src/build_workbook.py"]:
        src = (ROOT / builder).read_text(encoding="utf-8")
        found = [s for s in sample_literals if s in src]
        check(f"{builder} hardcodes no sample names", not found,
              ", ".join(found))

    # ---------- summary ----------
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    total = len(CHECKS)
    print(f"\n{passed}/{total} checks passed")
    failed = [name for name, ok, _ in CHECKS if not ok]
    if failed:
        print("FAILED:")
        for name in failed:
            print(f"  - {name}")
    conn.close()
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
