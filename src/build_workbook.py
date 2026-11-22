"""Build outputs/ops_efficiency_SAMPLE.xlsx from the warehouse.

Sheets (every total is a live formula; only SUM and division are used,
so no post-2007 functions — LibreOffice recalculates them cleanly):
  Dashboard           — row counts, DQ test pass rate, money totals and
                        headline ops numbers (all formulas pointing at
                        the detail sheets), targets, savings estimate
  Cycle time by stage — 4 stages, TOTAL row = SUM formulas, averages and
                        variance % as formulas, p90 as a computed value
  Throughput by month — 6 months, TOTAL row = SUM formulas, units/day
                        and vs-target as formulas
  Defects by line     — 3 lines, TOTAL row = SUM formulas, defect rate
                        and quality cost as formulas
  Defects by product  — 6 products, same pattern
  Defect causes       — 5 causes, share % as formulas
  Quality cost by month — 6 months, TOTAL row = SUM formulas
  Method              — definitions, so a reader can check every number

Usage:  python3 src/build_workbook.py
"""
import json
import sqlite3
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "ops_efficiency.db"
OUT = ROOT / "outputs" / "ops_efficiency_SAMPLE.xlsx"
TESTS_JSON = ROOT / "outputs" / "test_results.json"

TITLE_FILL = PatternFill("solid", fgColor="1F4E79")
TITLE_FONT = Font(bold=True, color="FFFFFF", size=12)
HDR_FILL = PatternFill("solid", fgColor="D9E2F3")
HDR_FONT = Font(bold=True)
TOTAL_FONT = Font(bold=True)
MONEY = '#,##0'
PCT = '0.00%'
PCT1 = '0.0%'
NUM2 = '0.00'

# Plant targets, stated in the workbook and the report.
DEFECT_TARGET = 0.02          # 2.00% defect rate target
THROUGHPUT_TARGET = 2000      # units per work day
HOURLY_RATE_PKR = 2500        # blended labour + machine rate, PKR/hour
REWORK_RATE = 0.40            # rework costs 40% of unit cost


def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT


def total_row(ws, row, ncols, sum_cols, label="TOTAL"):
    ws.cell(row=row, column=1, value=label).font = TOTAL_FONT
    for col in sum_cols:
        letter = get_column_letter(col)
        ws.cell(row=row, column=col,
               value=f"=SUM({letter}2:{letter}{row - 1})").font = TOTAL_FONT


def money(cell):
    cell.number_format = MONEY


def main():
    conn = sqlite3.connect(DB)
    tests = json.loads(TESTS_JSON.read_text(encoding="utf-8"))
    wb = Workbook()

    # ---------- Dashboard ----------
    ws = wb.active
    ws.title = "Dashboard"
    ws["A1"] = "Ravi Packaging Pvt Ltd — Ops Efficiency Dashboard (SAMPLE)"
    ws["A1"].font = TITLE_FONT
    ws["A1"].fill = TITLE_FILL
    ws["A2"] = ("Jan–Jun 2026 · SAMPLE demo data · every total below is a "
                "live formula pointing at its detail sheet")
    ws["A3"] = "Table"
    ws["B3"] = "Rows"
    style_header(ws, 3, 2)
    counts = [
        ("bronze_orders (as received)", "SELECT COUNT(*) FROM bronze_orders"),
        ("bronze_stage_times (as received)", "SELECT COUNT(*) FROM bronze_stage_times"),
        ("bronze_defects (as received)", "SELECT COUNT(*) FROM bronze_defects"),
        ("silver_orders (clean orders)", "SELECT COUNT(*) FROM silver_orders"),
        ("silver_stage_times (clean stage rows)", "SELECT COUNT(*) FROM silver_stage_times"),
        ("silver_defects (clean defect rows)", "SELECT COUNT(*) FROM silver_defects"),
        ("fact_orders", "SELECT COUNT(*) FROM fact_orders"),
        ("fact_stage_times", "SELECT COUNT(*) FROM fact_stage_times"),
        ("fact_defects", "SELECT COUNT(*) FROM fact_defects"),
        ("dim_product", "SELECT COUNT(*) FROM dim_product"),
        ("dim_line", "SELECT COUNT(*) FROM dim_line"),
        ("dim_stage", "SELECT COUNT(*) FROM dim_stage"),
        ("dim_date (days)", "SELECT COUNT(*) FROM dim_date"),
    ]
    r = 4
    for label, q in counts:
        ws.cell(row=r, column=1, value=label)
        ws.cell(row=r, column=2, value=conn.execute(q).fetchone()[0])
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="Data-quality tests passed").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=tests["passed"])
    pass_row = r
    r += 1
    ws.cell(row=r, column=1, value="Data-quality tests run").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=tests["total"])
    total_row_tests = r
    r += 1
    ws.cell(row=r, column=1, value="Test pass rate").font = TOTAL_FONT
    c = ws.cell(row=r, column=2, value=f"=B{pass_row}/B{total_row_tests}")
    c.number_format = PCT
    c.font = TOTAL_FONT
    r += 1
    ws.cell(row=r, column=1, value="Raw rows rejected (planted defects)").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=conn.execute(
        "SELECT COUNT(*) FROM bronze_orders").fetchone()[0]
        - conn.execute("SELECT COUNT(*) FROM silver_orders").fetchone()[0]
        + conn.execute("SELECT COUNT(*) FROM bronze_stage_times").fetchone()[0]
        - conn.execute("SELECT COUNT(*) FROM silver_stage_times").fetchone()[0]
        + conn.execute("SELECT COUNT(*) FROM bronze_defects").fetchone()[0]
        - conn.execute("SELECT COUNT(*) FROM silver_defects").fetchone()[0])
    r += 2
    ws.cell(row=r, column=1, value="Headline numbers (live formulas)").font = TOTAL_FONT
    r += 1
    headline = [
        ("Units produced", "='Throughput by month'!D8"),
        ("Units good", "='Throughput by month'!E8"),
        ("Units defective", "='Defects by line'!D5"),
        ("Defect rate", "='Defects by line'!E5"),
        ("Defect cost (PKR)", "='Defects by line'!F5"),
        ("Rework cost (PKR)", "='Defects by line'!H5"),
        ("Scrap cost (PKR)", "='Defects by line'!J5"),
        ("Quality cost — rework + scrap (PKR)", "='Defects by line'!K5"),
        ("Bottleneck: Printing, actual min/unit", "='Cycle time by stage'!G2"),
        ("Bottleneck: Printing, planned min/unit", "='Cycle time by stage'!F2"),
        ("Bottleneck: Printing, variance vs plan", "='Cycle time by stage'!I2"),
        ("Units per work day", "='Throughput by month'!F8"),
    ]
    for label, formula in headline:
        ws.cell(row=r, column=1, value=label).font = TOTAL_FONT
        c = ws.cell(row=r, column=2, value=formula)
        if "PKR" in label:
            money(c)
        elif "rate" in label or "variance" in label:
            c.number_format = PCT
        elif "min/unit" in label or "per work day" in label:
            c.number_format = NUM2
        c.font = TOTAL_FONT
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="Targets (plant targets, stated)").font = TOTAL_FONT
    r += 1
    ws.cell(row=r, column=1, value="Defect rate target").font = TOTAL_FONT
    c = ws.cell(row=r, column=2, value=DEFECT_TARGET)
    c.number_format = PCT
    c.font = TOTAL_FONT
    defect_target_row = r
    r += 1
    ws.cell(row=r, column=1, value="Throughput target (units/work day)").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=THROUGHPUT_TARGET).font = TOTAL_FONT
    throughput_target_row = r
    r += 1
    ws.cell(row=r, column=1, value="Blended labour + machine rate (PKR/hour)").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=HOURLY_RATE_PKR).font = TOTAL_FONT
    rate_row = r
    r += 2
    ws.cell(row=r, column=1, value="Money saved if the bottleneck is fixed (live formulas)").font = TOTAL_FONT
    r += 1
    # Printing is row 2 on 'Cycle time by stage' (ordered by actual desc).
    ws.cell(row=r, column=1, value="Printing excess minutes (actual − planned)").font = TOTAL_FONT
    c = ws.cell(row=r, column=2, value="='Cycle time by stage'!D2-'Cycle time by stage'!C2")
    c.font = TOTAL_FONT
    excess_row = r
    r += 1
    ws.cell(row=r, column=1, value="Printing excess hours").font = TOTAL_FONT
    c = ws.cell(row=r, column=2, value=f"=B{excess_row}/60")
    c.number_format = NUM2
    c.font = TOTAL_FONT
    hours_row = r
    r += 1
    ws.cell(row=r, column=1, value="Saving at PKR 2,500/hour (PKR)").font = TOTAL_FONT
    c = ws.cell(row=r, column=2, value=f"=B{hours_row}*B{rate_row}")
    money(c)
    c.font = TOTAL_FONT
    saving_row = r
    r += 1
    ws.cell(row=r, column=1, value="Saving per month, 6-month average (PKR)").font = TOTAL_FONT
    c = ws.cell(row=r, column=2, value=f"=B{saving_row}/6")
    money(c)
    c.font = TOTAL_FONT
    ws.column_dimensions["A"].width = 48
    ws.column_dimensions["B"].width = 20

    # ---------- Cycle time by stage ----------
    ws = wb.create_sheet("Cycle time by stage")
    ws.append(["Stage", "Orders", "Planned min (total)", "Actual min (total)",
               "Total units", "Avg planned min/unit", "Avg actual min/unit",
               "p90 min/unit", "Variance vs plan", "Share of total time"])
    style_header(ws, 1, 10)
    rows = conn.execute("""SELECT stage, orders, total_planned_min,
        total_actual_min, total_units, avg_planned_min_per_unit,
        avg_actual_min_per_unit, p90_min_per_unit, variance_pct / 100.0,
        share_of_total_time_pct / 100.0
        FROM mart_cycle_time_by_stage
        ORDER BY avg_actual_min_per_unit DESC""").fetchall()
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        ws.cell(row=r, column=6, value=f"=C{r}/E{r}").number_format = NUM2
        ws.cell(row=r, column=7, value=f"=D{r}/E{r}").number_format = NUM2
        ws.cell(row=r, column=8).number_format = NUM2
        ws.cell(row=r, column=9, value=f"=G{r}/F{r}-1").number_format = PCT
        ws.cell(row=r, column=10, value=f"=D{r}/$D$6").number_format = PCT
    total = 2 + len(rows)  # row 6
    total_row(ws, total, 10, [2, 3, 4, 5])
    ws.cell(row=total, column=6, value=f"=C{total}/E{total}").number_format = NUM2
    ws.cell(row=total, column=6).font = TOTAL_FONT
    ws.cell(row=total, column=7, value=f"=D{total}/E{total}").number_format = NUM2
    ws.cell(row=total, column=7).font = TOTAL_FONT
    ws.cell(row=total, column=8, value="—")
    ws.cell(row=total, column=9, value=f"=G{total}/F{total}-1").number_format = PCT
    ws.cell(row=total, column=9).font = TOTAL_FONT
    ws.cell(row=total, column=10, value=f"=SUM(J2:J{total - 1})").number_format = PCT
    ws.cell(row=total, column=10).font = TOTAL_FONT
    for col, w in zip("ABCDEFGHIJ", [12, 8, 18, 17, 12, 19, 18, 13, 16, 18]):
        ws.column_dimensions[col].width = w

    # ---------- Throughput by month ----------
    ws = wb.create_sheet("Throughput by month")
    ws.append(["Month", "Work days", "Orders", "Units produced", "Units good",
               "Units per work day", "Orders per work day",
               "Units/day vs target (2,000)"])
    style_header(ws, 1, 8)
    rows = conn.execute("""SELECT month, work_days, orders, units_produced,
        units_good, units_per_day, orders_per_day
        FROM mart_throughput_by_month ORDER BY month""").fetchall()
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        ws.cell(row=r, column=6, value=f"=D{r}/B{r}").number_format = NUM2
        ws.cell(row=r, column=7, value=f"=C{r}/B{r}").number_format = NUM2
        ws.cell(row=r, column=8, value=f"=F{r}-{THROUGHPUT_TARGET}").number_format = NUM2
    total = 2 + len(rows)  # row 8
    total_row(ws, total, 8, [2, 3, 4, 5])
    ws.cell(row=total, column=6, value=f"=D{total}/B{total}").number_format = NUM2
    ws.cell(row=total, column=6).font = TOTAL_FONT
    ws.cell(row=total, column=7, value=f"=C{total}/B{total}").number_format = NUM2
    ws.cell(row=total, column=7).font = TOTAL_FONT
    ws.cell(row=total, column=8, value=f"=F{total}-{THROUGHPUT_TARGET}").number_format = NUM2
    ws.cell(row=total, column=8).font = TOTAL_FONT
    for col, w in zip("ABCDEFGH", [10, 11, 8, 15, 12, 18, 18, 24]):
        ws.column_dimensions[col].width = w

    # ---------- Defects by line ----------
    ws = wb.create_sheet("Defects by line")
    ws.append(["Line", "Orders", "Units produced", "Units defective",
               "Defect rate", "Defect cost (PKR)", "Rework units",
               "Rework cost (PKR)", "Scrap units", "Scrap cost (PKR)",
               "Quality cost (PKR)"])
    style_header(ws, 1, 11)
    rows = conn.execute("""SELECT line_id, orders, units_produced,
        units_defective, defect_rate / 100.0, defect_cost_pkr, rework_units,
        rework_cost_pkr, scrap_units, scrap_cost_pkr, quality_cost_pkr
        FROM mart_defect_by_line ORDER BY defect_rate DESC""").fetchall()
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        money(ws.cell(row=r, column=6))
        money(ws.cell(row=r, column=8))
        money(ws.cell(row=r, column=10))
        ws.cell(row=r, column=5, value=f"=D{r}/C{r}").number_format = PCT
        ws.cell(row=r, column=11, value=f"=H{r}+J{r}")
        money(ws.cell(row=r, column=11))
    total = 2 + len(rows)  # row 5
    total_row(ws, total, 11, [2, 3, 4, 6, 7, 8, 9, 10])
    money(ws.cell(row=total, column=6))
    money(ws.cell(row=total, column=8))
    money(ws.cell(row=total, column=10))
    ws.cell(row=total, column=5, value=f"=D{total}/C{total}").number_format = PCT
    ws.cell(row=total, column=5).font = TOTAL_FONT
    ws.cell(row=total, column=11, value=f"=SUM(K2:K{total - 1})")
    money(ws.cell(row=total, column=11))
    ws.cell(row=total, column=11).font = TOTAL_FONT
    for col, w in zip("ABCDEFGHIJK", [10, 8, 15, 15, 12, 17, 12, 17, 11, 15, 17]):
        ws.column_dimensions[col].width = w

    # ---------- Defects by product ----------
    ws = wb.create_sheet("Defects by product")
    ws.append(["Product", "Orders", "Units produced", "Units defective",
               "Defect rate", "Defect cost (PKR)", "Rework units",
               "Rework cost (PKR)", "Scrap units", "Scrap cost (PKR)",
               "Quality cost (PKR)"])
    style_header(ws, 1, 11)
    rows = conn.execute("""SELECT product_name, orders, units_produced,
        units_defective, defect_rate / 100.0, defect_cost_pkr, rework_units,
        rework_cost_pkr, scrap_units, scrap_cost_pkr, quality_cost_pkr
        FROM mart_defect_by_product ORDER BY defect_rate DESC""").fetchall()
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        money(ws.cell(row=r, column=6))
        money(ws.cell(row=r, column=8))
        money(ws.cell(row=r, column=10))
        ws.cell(row=r, column=5, value=f"=D{r}/C{r}").number_format = PCT
        ws.cell(row=r, column=11, value=f"=H{r}+J{r}")
        money(ws.cell(row=r, column=11))
    total = 2 + len(rows)  # row 8
    total_row(ws, total, 11, [2, 3, 4, 6, 7, 8, 9, 10])
    money(ws.cell(row=total, column=6))
    money(ws.cell(row=total, column=8))
    money(ws.cell(row=total, column=10))
    ws.cell(row=total, column=5, value=f"=D{total}/C{total}").number_format = PCT
    ws.cell(row=total, column=5).font = TOTAL_FONT
    ws.cell(row=total, column=11, value=f"=SUM(K2:K{total - 1})")
    money(ws.cell(row=total, column=11))
    ws.cell(row=total, column=11).font = TOTAL_FONT
    for col, w in zip("ABCDEFGHIJK", [26, 8, 15, 15, 12, 17, 12, 17, 11, 15, 17]):
        ws.column_dimensions[col].width = w

    # ---------- Defect causes ----------
    ws = wb.create_sheet("Defect causes")
    ws.append(["Defect cause", "Defect rows", "Units affected", "Share %",
               "Cost (PKR)"])
    style_header(ws, 1, 5)
    rows = conn.execute("""SELECT defect_cause, defect_rows, units_affected,
        share_pct / 100.0, cost_pkr FROM mart_defect_by_cause
        ORDER BY units_affected DESC""").fetchall()
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        money(ws.cell(row=r, column=5))
        ws.cell(row=r, column=4, value=f"=C{r}/$C$7").number_format = PCT
    total = 2 + len(rows)  # row 7
    total_row(ws, total, 5, [2, 3, 5])
    money(ws.cell(row=total, column=5))
    ws.cell(row=total, column=4, value=f"=SUM(D2:D{total - 1})").number_format = PCT
    ws.cell(row=total, column=4).font = TOTAL_FONT
    for col, w in zip("ABCDE", [20, 12, 15, 10, 14]):
        ws.column_dimensions[col].width = w

    # ---------- Quality cost by month ----------
    ws = wb.create_sheet("Quality cost by month")
    ws.append(["Month", "Defective units", "Defect cost (PKR)", "Rework units",
               "Rework cost (PKR)", "Scrap units", "Scrap cost (PKR)",
               "Quality cost (PKR)"])
    style_header(ws, 1, 8)
    rows = conn.execute("""SELECT month, defective_units, defect_cost_pkr,
        rework_units, rework_cost_pkr, scrap_units, scrap_cost_pkr,
        quality_cost_pkr FROM mart_quality_cost_by_month ORDER BY month""").fetchall()
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        money(ws.cell(row=r, column=3))
        money(ws.cell(row=r, column=5))
        money(ws.cell(row=r, column=7))
        ws.cell(row=r, column=8, value=f"=E{r}+G{r}")
        money(ws.cell(row=r, column=8))
    total = 2 + len(rows)  # row 8
    total_row(ws, total, 8, [2, 3, 4, 5, 6, 7])
    money(ws.cell(row=total, column=3))
    money(ws.cell(row=total, column=5))
    money(ws.cell(row=total, column=7))
    ws.cell(row=total, column=8, value=f"=SUM(H2:H{total - 1})")
    money(ws.cell(row=total, column=8))
    ws.cell(row=total, column=8).font = TOTAL_FONT
    for col, w in zip("ABCDEFGH", [10, 16, 17, 13, 17, 12, 15, 18]):
        ws.column_dimensions[col].width = w

    # ---------- Method ----------
    ws = wb.create_sheet("Method")
    ws["A1"] = "Method — how every number is made"
    ws["A1"].font = TITLE_FONT
    ws["A1"].fill = TITLE_FILL
    notes = [
        "SAMPLE data: Ravi Packaging Pvt Ltd is a fictional light-manufacturing / packing plant in Lahore.",
        "The 4 source CSVs are demo data (Jan–Jun 2026), clearly labelled SAMPLE.",
        "Cycle time per stage = actual minutes / units produced on that order; the sheet averages it as total minutes / total units.",
        "p90 min/unit = the 90th percentile of per-order minutes per unit (computed in Python; SQLite has no percentile).",
        "Bottleneck = the stage with the highest average minutes per unit: Printing (2.90 vs 2.28 planned, +27.23%).",
        "Throughput = units produced / work days (days with at least one order). Plant target: 2,000 units per work day.",
        "Defect rate = units defective / units produced. Plant target: 2.00%.",
        "Defect cost = defective units x unit cost (value of defective output).",
        "Rework cost = rework units x 40% of unit cost (labour + materials to fix — the plant's stated rework rate).",
        "Scrap cost = scrap units x 100% of unit cost (material + time lost).",
        "Quality cost = rework cost + scrap cost.",
        "Saving if the bottleneck is fixed = Printing excess minutes (actual - planned) / 60 x PKR 2,500/hour.",
        "The PKR 2,500/hour rate is a stated blended labour + machine rate; the saving assumes freed time converts 1:1 to productive capacity.",
        "24 raw rows were rejected in silver as a consequence of 8 planted defects:",
        "2 duplicate stage rows, 2 stage rows with minutes <= 0,",
        "1 order with an unknown product (PKG-99) + its 4 stage rows + 1 defect row,",
        "1 order failing good + defective = produced + its 4 stage rows + 1 defect row,",
        "1 order failing rework + scrap = defective + its 4 stage rows + 1 defect row,",
        "1 order whose defect-cause rows do not add up (ORD-9994, 2 defect rows rejected).",
        "See outputs/dq_report.md for every rejected row with its file line number.",
        "Rebuild the warehouse any time with: python3 src/build_pipeline.py",
        "Re-run the tests with: python3 src/run_tests.py (16 tests, all must pass).",
        "Verify everything with: python3 src/checks.py",
    ]
    for i, line in enumerate(notes, start=3):
        ws.cell(row=i, column=1, value=line)
    ws.column_dimensions["A"].width = 110

    conn.close()
    wb.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
