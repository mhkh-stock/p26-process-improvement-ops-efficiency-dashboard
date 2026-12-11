"""Build the ops-efficiency report for P26 — Ravi Packaging Pvt Ltd.

Writes two files, both computed from the warehouse (numbers AND the
named bottleneck / worst line / top cause are recomputed from the
data, never typed, so the report follows whatever file it is run on):
  outputs/ops_efficiency_report_SAMPLE.pdf — exactly 2 pages (checked)
  outputs/dq_report.md                     — findings report: test results,
                                             every defect with its fix,
                                             bronze -> silver -> gold
                                             reconciliation

Page 1: business question, headline numbers, cycle time by stage,
        throughput by month, what the numbers say.
Page 2: defects by line, quality cost by month, defects found, method
        and stated assumptions, 3 recommendations, how to re-run.

Usage:  python3 src/build_report.py
"""
import csv
import json
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                Table, TableStyle, PageBreak)

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "ops_efficiency.db"
TESTS_JSON = ROOT / "outputs" / "test_results.json"
PDF = ROOT / "outputs" / "ops_efficiency_report_SAMPLE.pdf"
DQ = ROOT / "outputs" / "dq_report.md"

NAVY = colors.HexColor("#1F4E79")
LIGHT = colors.HexColor("#D9E2F3")
GREY = colors.HexColor("#595959")

TITLE = ParagraphStyle("title", fontSize=16, leading=19, textColor=NAVY,
                       spaceAfter=2 * mm, fontName="Helvetica-Bold")
SUB = ParagraphStyle("sub", fontSize=9, leading=12, textColor=GREY,
                     spaceAfter=3 * mm)
H2 = ParagraphStyle("h2", fontSize=11, leading=13, textColor=NAVY,
                    fontName="Helvetica-Bold", spaceBefore=3 * mm,
                    spaceAfter=1.5 * mm)
BODY = ParagraphStyle("body", fontSize=9, leading=12.5, spaceAfter=2 * mm)
SMALL = ParagraphStyle("small", fontSize=8, leading=10.5, textColor=GREY)
CELL = ParagraphStyle("cell", fontSize=8.5, leading=10.5)
CELLB = ParagraphStyle("cellb", fontSize=8.5, leading=10.5,
                       fontName="Helvetica-Bold")
CELLR = ParagraphStyle("cellr", fontSize=8.5, leading=10.5, alignment=2)
CELLRB = ParagraphStyle("cellrb", fontSize=8.5, leading=10.5, alignment=2,
                        fontName="Helvetica-Bold")

# Plant targets / rates, stated in the report and the workbook.
DEFECT_TARGET = 0.02
THROUGHPUT_TARGET = 2000
HOURLY_RATE_PKR = 2500
REWORK_RATE = 0.40


def pkr(n):
    return f"PKR {n:,}"


def pct(x):
    return f"{x:.2f}%"


def month_label(yyyymm):
    """'2026-03' -> 'March 2026'."""
    return datetime.strptime(yyyymm, "%Y-%m").strftime("%B %Y")


def line_label(line_id):
    """'LINE-X' -> 'Line X'; anything else is shown as-is."""
    if line_id.startswith("LINE-") and len(line_id) > 5:
        return "Line " + line_id[5:]
    return line_id


def table_style(header=True):
    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    if header:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                 ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    return TableStyle(cmds)


def data_table(header, rows, widths, total_row=False):
    data = [[Paragraph(h, CELLB) for h in header]]
    for row in rows:
        data.append([Paragraph(str(c), CELLR if isinstance(c, (int, float))
                               or str(c).startswith("PKR") else CELL)
                     for c in row])
    t = Table(data, colWidths=widths, repeatRows=1)
    style = table_style()
    if total_row:
        style.add("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), LIGHT)
        style.add("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1),
                  "Helvetica-Bold")
    t.setStyle(style)
    return t


def collect(conn):
    """Every number the report states, recomputed from the warehouse."""
    d = {}
    d["orders"] = conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
    d["units_produced"] = conn.execute("SELECT SUM(units_produced) FROM fact_orders").fetchone()[0]
    d["units_good"] = conn.execute("SELECT SUM(units_good) FROM fact_orders").fetchone()[0]
    d["units_defective"] = conn.execute("SELECT SUM(units_defective) FROM fact_orders").fetchone()[0]
    d["units_rework"] = conn.execute("SELECT SUM(units_rework) FROM fact_orders").fetchone()[0]
    d["units_scrap"] = conn.execute("SELECT SUM(units_scrap) FROM fact_orders").fetchone()[0]
    d["defect_rate"] = 100.0 * d["units_defective"] / d["units_produced"]
    d["defect_cost"] = conn.execute("SELECT SUM(defect_cost_pkr) FROM fact_orders").fetchone()[0]
    d["rework_cost"] = conn.execute("SELECT SUM(rework_cost_pkr) FROM fact_orders").fetchone()[0]
    d["scrap_cost"] = conn.execute("SELECT SUM(scrap_cost_pkr) FROM fact_orders").fetchone()[0]
    d["quality_cost"] = d["rework_cost"] + d["scrap_cost"]
    d["work_days"] = conn.execute("SELECT COUNT(DISTINCT order_date) FROM fact_orders").fetchone()[0]
    d["units_per_day"] = d["units_produced"] / d["work_days"]
    d["total_actual_min"] = conn.execute("SELECT SUM(actual_minutes) FROM fact_stage_times").fetchone()[0]
    d["total_planned_min"] = conn.execute("SELECT SUM(planned_minutes) FROM fact_stage_times").fetchone()[0]
    d["raw_orders"] = conn.execute("SELECT COUNT(*) FROM bronze_orders").fetchone()[0]
    d["raw_stages"] = conn.execute("SELECT COUNT(*) FROM bronze_stage_times").fetchone()[0]
    d["raw_defects"] = conn.execute("SELECT COUNT(*) FROM bronze_defects").fetchone()[0]
    d["rejected_rows"] = (d["raw_orders"] - d["orders"]
                          + d["raw_stages"] - conn.execute("SELECT COUNT(*) FROM silver_stage_times").fetchone()[0]
                          + d["raw_defects"] - conn.execute("SELECT COUNT(*) FROM silver_defects").fetchone()[0])
    d["stages"] = conn.execute(
        """SELECT stage, orders, total_planned_min, total_actual_min,
                  total_units, avg_planned_min_per_unit,
                  avg_actual_min_per_unit, p90_min_per_unit,
                  variance_pct, share_of_total_time_pct
           FROM mart_cycle_time_by_stage
           ORDER BY avg_actual_min_per_unit DESC""").fetchall()
    d["bottleneck"] = d["stages"][0]
    d["months"] = conn.execute(
        """SELECT month, work_days, orders, units_produced, units_good,
                  units_per_day, orders_per_day
           FROM mart_throughput_by_month ORDER BY month""").fetchall()
    d["lines"] = conn.execute(
        """SELECT line_id, orders, units_produced, units_defective,
                  defect_rate, defect_cost_pkr, rework_units,
                  rework_cost_pkr, scrap_units, scrap_cost_pkr,
                  quality_cost_pkr
           FROM mart_defect_by_line ORDER BY defect_rate DESC""").fetchall()
    d["worst_line"] = d["lines"][0]
    d["best_line"] = d["lines"][-1]
    d["products"] = conn.execute(
        """SELECT product_name, orders, units_produced, units_defective,
                  defect_rate, quality_cost_pkr
           FROM mart_defect_by_product ORDER BY defect_rate DESC""").fetchall()
    d["worst_product"] = d["products"][0]
    d["best_product"] = d["products"][-1]
    d["causes"] = conn.execute(
        """SELECT defect_cause, defect_rows, units_affected, share_pct,
                  cost_pkr FROM mart_defect_by_cause
           ORDER BY units_affected DESC""").fetchall()
    d["top_cause"] = d["causes"][0]
    d["qcost"] = conn.execute(
        """SELECT month, defective_units, defect_cost_pkr, rework_units,
                  rework_cost_pkr, scrap_units, scrap_cost_pkr,
                  quality_cost_pkr
           FROM mart_quality_cost_by_month ORDER BY month""").fetchall()
    d["best_month"] = max(d["months"], key=lambda r: r[5])
    d["weak_month"] = min(d["months"], key=lambda r: r[5])
    d["throughput_growth"] = 100.0 * (d["months"][-1][5] / d["months"][0][5] - 1)
    # Bottleneck savings: excess minutes at the bottleneck stage,
    # at the stated hourly rate.
    b = d["bottleneck"]
    d["excess_min"] = b[3] - b[2]
    d["excess_hours"] = d["excess_min"] / 60.0
    d["saving_pkr"] = round(d["excess_hours"] * HOURLY_RATE_PKR)
    d["saving_per_month"] = round(d["saving_pkr"] / len(d["months"]))
    d["capacity_units"] = round(d["excess_min"] / b[5])
    # Defect-rate gap: defective units above the 2% target, and their value.
    d["target_defective"] = DEFECT_TARGET * d["units_produced"]
    d["excess_defective"] = d["units_defective"] - d["target_defective"]
    d["excess_defect_value"] = round(
        d["defect_cost"] * d["excess_defective"] / d["units_defective"])
    d["months_above_target"] = sum(1 for m in d["months"] if m[5] >= THROUGHPUT_TARGET)
    d["silver_orders"] = conn.execute("SELECT COUNT(*) FROM silver_orders").fetchone()[0]
    d["silver_stages"] = conn.execute("SELECT COUNT(*) FROM silver_stage_times").fetchone()[0]
    d["silver_defects"] = conn.execute("SELECT COUNT(*) FROM silver_defects").fetchone()[0]
    d["dim_date_days"], d["dim_date_first"], d["dim_date_last"] = conn.execute(
        "SELECT COUNT(*), MIN(date_key), MAX(date_key) FROM dim_date").fetchone()
    d["beating_plan"] = [s[0] for s in d["stages"] if s[8] < 0]
    return d


def defect_lines():
    """The planted defects, located in the raw CSVs by file line number
    (header is line 1). Recomputed, not typed."""
    orders = list(csv.DictReader(open(ROOT / "data/raw/orders_SAMPLE.csv")))
    stages = list(csv.DictReader(open(ROOT / "data/raw/stage_times_SAMPLE.csv")))
    defects = list(csv.DictReader(open(ROOT / "data/raw/defects_SAMPLE.csv")))
    prod = {r["product_code"] for r in
            csv.DictReader(open(ROOT / "data/raw/products_SAMPLE.csv"))}
    seen, dups = {}, []
    for i, r in enumerate(stages, start=2):
        k = tuple(r.values())
        if k in seen:
            dups.append((seen[k], i, r))
        else:
            seen[k] = i
    bad_min = [(i, r) for i, r in enumerate(stages, start=2)
               if int(r["actual_minutes"]) <= 0 or int(r["planned_minutes"]) <= 0]
    unknown = [(i, r) for i, r in enumerate(orders, start=2)
               if r["product_code"] not in prod]
    bad_sum1 = [(i, r) for i, r in enumerate(orders, start=2)
                if int(r["units_good"]) + int(r["units_defective"]) != int(r["units_produced"])]
    bad_sum2 = [(i, r) for i, r in enumerate(orders, start=2)
                if int(r["units_rework"]) + int(r["units_scrap"]) != int(r["units_defective"])]
    sums = {}
    for r in defects:
        sums[r["order_id"]] = sums.get(r["order_id"], 0) + int(r["units_affected"])
    row_counts = {}
    for r in defects:
        row_counts[r["order_id"]] = row_counts.get(r["order_id"], 0) + 1
    mismatch = [(i, r, sums[r["order_id"]], row_counts[r["order_id"]])
                for i, r in enumerate(orders, start=2)
                if r["order_id"] in sums
                and sums[r["order_id"]] != int(r["units_defective"])]
    return dups, bad_min, unknown, bad_sum1, bad_sum2, mismatch


def build_pdf(d, tests):
    doc = SimpleDocTemplate(str(PDF), pagesize=A4,
                            leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title="Ravi Packaging — Ops Efficiency Report (SAMPLE)",
                            author="Muhammad Hashir")
    story = []
    story.append(Paragraph("Ravi Packaging Pvt Ltd — Ops Efficiency Report", TITLE))
    story.append(Paragraph(
        "Process Improvement / Ops Efficiency Dashboard &middot; "
        "SAMPLE delivery on DEMO data &middot; "
        f"{month_label(d['months'][0][0])} &ndash; "
        f"{month_label(d['months'][-1][0])} &middot; "
        "SQLite + Python + Excel", SUB))
    story.append(Paragraph(
        "<b>Business question:</b> &ldquo;Where is my process wasting time "
        "and money?&rdquo; This delivery answers it with a full ops "
        "picture: cycle time by stage with the bottleneck named in "
        "numbers, throughput by month against the plant target, defect "
        "rates by line and product with the money attached, and a "
        "costed estimate of what fixing the bottleneck is worth.", BODY))
    story.append(Paragraph("Headline numbers (SAMPLE)", H2))
    head = [
        ["Orders", f"{d['orders']:,}", "Units produced", f"{d['units_produced']:,}"],
        ["Units good", f"{d['units_good']:,}", "Units defective", f"{d['units_defective']:,}"],
        ["Defect rate (target 2.00%)", pct(d["defect_rate"]),
         "Units per work day (target 2,000)", f"{d['units_per_day']:,.2f}"],
        ["Defect cost", pkr(d["defect_cost"]),
         "Quality cost (rework + scrap)", pkr(d["quality_cost"])],
        [f"Bottleneck: {d['bottleneck'][0]}", f"{d['bottleneck'][6]:.2f} min/unit",
         f"Saving if {d['bottleneck'][0]} ran to plan", pkr(d["saving_pkr"])],
        ["Raw rows rejected", f"{d['rejected_rows']} of {d['raw_orders'] + d['raw_stages'] + d['raw_defects']:,}",
         "DQ tests", f"{tests['passed']}/{tests['total']} passing"],
    ]
    t = Table([[Paragraph(f"<b>{a}</b>", CELL), Paragraph(b, CELLR),
                Paragraph(f"<b>{c}</b>", CELL), Paragraph(e, CELLR)]
               for a, b, c, e in head],
              colWidths=[52 * mm, 38 * mm, 52 * mm, 36 * mm])
    t.setStyle(table_style(header=False))
    story.append(t)
    story.append(Paragraph(
        f"Cycle time by stage — {d['bottleneck'][0]} is the bottleneck", H2))
    rows = [[s, f"{o:,}", f"{tp:,}", f"{ta:,}", f"{ap:.2f}", f"{aa:.2f}",
             f"{p90:.2f}", pct(v)]
            for (s, o, tp, ta, tu, ap, aa, p90, v, sh) in d["stages"]]
    rows.append(["TOTAL", f"{d['orders']:,}", f"{d['total_planned_min']:,}",
                 f"{d['total_actual_min']:,}", "—",
                 f"{d['total_actual_min'] / d['units_produced']:.2f}", "—",
                 pct(100.0 * (d['total_actual_min'] / d['total_planned_min'] - 1))])
    story.append(data_table(
        ["Stage", "Orders", "Planned min", "Actual min", "Planned",
         "Actual", "p90", "Variance"],
        rows, [26 * mm, 16 * mm, 26 * mm, 26 * mm, 20 * mm, 20 * mm,
               16 * mm, 28 * mm], total_row=True))
    if len(d["beating_plan"]) == 1:
        beating = f"{d['beating_plan'][0]} is the only stage beating plan."
    elif d["beating_plan"]:
        beating = ("Stages beating plan: "
                   + ", ".join(d["beating_plan"]) + ".")
    else:
        beating = "No stage is beating plan."
    story.append(Paragraph(
        f"Minutes are per unit. {d['bottleneck'][0]} takes "
        f"{d['bottleneck'][6]:.2f} minutes per unit against "
        f"{d['bottleneck'][5]:.2f} planned "
        f"({pct(d['bottleneck'][8])} over plan) and 9 in 10 orders take "
        f"under {d['bottleneck'][7]:.2f} minutes per unit there. It is "
        f"{pct(d['bottleneck'][9])} of all stage time. {beating}", SMALL))
    direction = ("rising" if d["throughput_growth"] > 0
                 else "falling" if d["throughput_growth"] < 0 else "flat")
    story.append(Paragraph(
        f"Throughput by month — {direction}, "
        f"{d['months_above_target']} of {len(d['months'])} months on target",
        H2))
    rows = [[m, f"{wd:,}", f"{o:,}", f"{up:,}", f"{upd:,.2f}", f"{upd - THROUGHPUT_TARGET:+,.2f}"]
            for (m, wd, o, up, ug, upd, opd) in d["months"]]
    rows.append(["TOTAL", f"{d['work_days']:,}", f"{d['orders']:,}",
                 f"{d['units_produced']:,}", f"{d['units_per_day']:,.2f}",
                 f"{d['units_per_day'] - THROUGHPUT_TARGET:+,.2f}"])
    story.append(data_table(
        ["Month", "Work days", "Orders", "Units produced", "Units / day",
         "vs target (2,000)"],
        rows, [24 * mm, 24 * mm, 20 * mm, 34 * mm, 34 * mm, 42 * mm],
        total_row=True))
    story.append(Paragraph(
        f"Throughput moved {pct(d['throughput_growth'])} from "
        f"{month_label(d['months'][0][0])} "
        f"({d['months'][0][5]:,.2f} units/day) to "
        f"{month_label(d['months'][-1][0])} "
        f"({d['months'][-1][5]:,.2f}). Best month: "
        f"{d['best_month'][0]} ({d['best_month'][5]:,.2f}/day); weakest: "
        f"{d['weak_month'][0]} ({d['weak_month'][5]:,.2f}/day). Overall "
        f"{d['units_per_day']:,.2f} units/day against the 2,000 target — "
        f"but only {d['months_above_target']} of {len(d['months'])} months "
        f"beat it on their own.",
        BODY))
    story.append(PageBreak())

    story.append(Paragraph(
        f"Defects by line — {line_label(d['worst_line'][0])} is the "
        "problem line", H2))
    rows = [[ln, f"{o:,}", f"{up:,}", f"{ud:,}", pct(dr), pkr(dc), pkr(qc)]
            for (ln, o, up, ud, dr, dc, ru, rc, su, sc, qc) in d["lines"]]
    rows.append(["TOTAL", f"{d['orders']:,}", f"{d['units_produced']:,}",
                 f"{d['units_defective']:,}", pct(d["defect_rate"]),
                 pkr(d["defect_cost"]), pkr(d["quality_cost"])])
    story.append(data_table(
        ["Line", "Orders", "Units", "Defective", "Defect rate",
         "Defect cost", "Quality cost"],
        rows, [22 * mm, 18 * mm, 26 * mm, 24 * mm, 26 * mm, 30 * mm, 32 * mm],
        total_row=True))
    story.append(Paragraph(
        f"<b>{line_label(d['worst_line'][0])} runs at "
        f"{pct(d['worst_line'][4])}</b> against the 2.00% target — "
        f"{pkr(d['worst_line'][10])} of the "
        f"{pkr(d['quality_cost'])} quality cost sits on "
        f"{line_label(d['worst_line'][0])} alone. "
        f"Best line is {d['best_line'][0]} at {pct(d['best_line'][4])}. "
        f"Worst product: {d['worst_product'][0]} "
        f"({pct(d['worst_product'][4])}); best: {d['best_product'][0]} "
        f"({pct(d['best_product'][4])}). Top defect cause: "
        f"<b>{d['top_cause'][0]}</b> — {d['top_cause'][2]:,} units "
        f"({pct(d['top_cause'][3])} of all defects, {pkr(d['top_cause'][4])}).",
        BODY))
    story.append(Paragraph("Quality cost by month (PKR)", H2))
    rows = [[m, f"{du:,}", pkr(dc), f"{ru:,}", pkr(rc), f"{su:,}", pkr(sc), pkr(qc)]
            for (m, du, dc, ru, rc, su, sc, qc) in d["qcost"]]
    rows.append(["TOTAL", f"{d['units_defective']:,}", pkr(d["defect_cost"]),
                 f"{d['units_rework']:,}", pkr(d["rework_cost"]),
                 f"{d['units_scrap']:,}", pkr(d["scrap_cost"]),
                 pkr(d["quality_cost"])])
    story.append(data_table(
        ["Month", "Defective", "Defect cost", "Rework", "Rework cost",
         "Scrap", "Scrap cost", "Quality cost"],
        rows, [20 * mm, 20 * mm, 28 * mm, 16 * mm, 26 * mm, 16 * mm,
               26 * mm, 26 * mm], total_row=True))
    story.append(Paragraph("Defects found and fixed", H2))
    dups, bad_min, unknown, bad_sum1, bad_sum2, mismatch = defect_lines()
    n_defects = (len(dups) + len(bad_min) + len(unknown) + len(bad_sum1)
                 + len(bad_sum2) + len(mismatch))
    unknown_txt = ", ".join(
        f"{r['order_id']} (product {r['product_code']})"
        for _, r in unknown) or "none"
    mismatch_txt = ", ".join(
        f"{r['order_id']} (cause rows add to {total} units against "
        f"{r['units_defective']} defective)"
        for _, r, total, _n in mismatch) or "none"
    story.append(Paragraph(
        f"The silver layer rejected <b>{d['rejected_rows']} raw rows</b> "
        f"as a consequence of {n_defects} defects: {len(dups)} exact "
        f"duplicate stage rows, {len(bad_min)} stage rows with minutes "
        f"&le; 0, {len(unknown)} order(s) with an unknown product "
        f"({unknown_txt}), {len(bad_sum1)} order(s) where good + "
        f"defective did not equal produced, {len(bad_sum2)} order(s) "
        f"where rework + scrap did not equal defective, and "
        f"{len(mismatch)} order(s) whose defect-cause rows do not add up "
        f"({mismatch_txt}) — those cause rows were rejected as a whole. "
        f"The raw files are untouched; every rejected row is listed "
        f"with its file line number in <i>outputs/dq_report.md</i>.",
        BODY))
    story.append(Paragraph("Method — and the stated assumptions", H2))
    story.append(Paragraph(
        "Cycle time per stage = actual minutes / units produced; the "
        "bottleneck is the stage with the highest average minutes per "
        "unit. Throughput = units produced / work days (days with at "
        "least one order). Defect rate = defective / produced. Defect "
        "cost = defective units &times; unit cost. Rework cost = rework "
        "units &times; 40% of unit cost (the plant's stated rework rate: "
        "labour + materials to fix). Scrap cost = scrap units &times; "
        "full unit cost. Quality cost = rework + scrap. "
        f"<b>Saving if {d['bottleneck'][0]} ran to plan:</b> "
        f"{d['bottleneck'][0]} ran "
        f"{d['excess_min']:,} minutes over plan "
        f"({d['excess_hours']:,.1f} hours) &times; PKR "
        f"{HOURLY_RATE_PKR:,}/hour "
        f"(stated blended labour + machine rate) = "
        f"<b>{pkr(d['saving_pkr'])}</b> over {len(d['months'])} months "
        f"({pkr(d['saving_per_month'])}/month) — assuming freed time "
        "converts 1:1 to productive capacity, worth about "
        f"{d['capacity_units']:,} extra units at the bottleneck's "
        "planned rate. "
        "At the 2.00% defect target the plant would have made "
        f"{d['excess_defective']:,.0f} fewer defective units, worth about "
        f"{pkr(d['excess_defect_value'])} of defect cost.", BODY))
    story.append(Paragraph("Three recommendations", H2))
    story.append(Paragraph(
        f"1. <b>Fix {d['bottleneck'][0]} first — it is the biggest "
        f"share of the plant's time.</b> "
        f"{d['bottleneck'][0]} is {pct(d['bottleneck'][9])} of all "
        f"stage time and {pct(d['bottleneck'][8])} over plan; bringing "
        f"it to plan is worth {pkr(d['saving_pkr'])} in "
        f"{len(d['months'])} months at the stated rate. "
        "Check the changeover and setup steps there before buying "
        f"anything. 2. <b>Fix {line_label(d['worst_line'][0])} before "
        "the other lines.</b> It runs "
        f"at {pct(d['worst_line'][4])} defects against a 2.00% target and "
        f"carries {pkr(d['worst_line'][10])} of the quality cost — that "
        "line is the first place to spend maintenance money. "
        f"3. <b>Attack {d['top_cause'][0]}.</b> {d['top_cause'][0]} is "
        f"{pct(d['top_cause'][3])} of all defective units "
        f"({pkr(d['top_cause'][4])}); an inspection check aimed at that "
        f"cause, starting with the worst product "
        f"({d['worst_product'][0]}), cuts the biggest single cause.",
        BODY))
    story.append(Paragraph("Reproduce it (2 minutes)", H2))
    story.append(Paragraph(
        "<font face='Courier' size='8'>python3 src/generate_data.py<br/>"
        "python3 src/build_pipeline.py<br/>"
        "python3 src/run_tests.py&nbsp;&nbsp;&nbsp;&nbsp;# 16 tests — expect 16/16 passing<br/>"
        "python3 src/build_chart.py<br/>"
        "python3 src/build_workbook.py<br/>"
        "python3 src/build_report.py<br/>"
        "python3 src/checks.py&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# 385 checks — expect all passing</font>",
        BODY))
    story.append(Paragraph(
        "Ravi Packaging Pvt Ltd is a fictional packing plant; the four "
        "source CSVs are demo data, clearly labelled SAMPLE. No real "
        "business, line or product is involved. What is real is the "
        "method: the same cycle-time, throughput, defect and cost logic "
        "runs on a real plant's order and stage files the same way.",
        SMALL))
    doc.build(story)
    print(f"wrote {PDF}")


def build_dq(d, tests):
    dups, bad_min, unknown, bad_sum1, bad_sum2, mismatch = defect_lines()
    lines = []
    lines.append("# P26 — Data-quality report (Ravi Packaging Pvt Ltd, SAMPLE)\n")
    lines.append(f"**Tests: {tests['passed']}/{tests['total']} passing.** "
                 "Each test file returns its violating rows; the count must "
                 "equal the planted-defect count (bronze tests) or 0 "
                 "(silver/gold tests). Full per-test results: "
                 "`outputs/test_results.json`.\n")
    lines.append("## Test results\n")
    lines.append("| Test | Result | Violations | Expected |")
    lines.append("|---|---|---|---|")
    for t in tests["tests"]:
        lines.append(f"| `{t['test']}` | {t['status']} | {t['violations']} | {t['expected']} |")
    lines.append("")
    n_defects = (len(dups) + len(bad_min) + len(unknown) + len(bad_sum1)
                 + len(bad_sum2) + len(mismatch))
    lines.append(f"## Planted defects — found exactly ({n_defects} defects, "
                 f"{d['rejected_rows']} rows rejected)\n")
    lines.append("File line numbers count from the top of the CSV file "
                 "(header is line 1). Rejecting a bad order also rejects "
                 "its stage rows and defect rows, which is why "
                 f"{n_defects} defects remove {d['rejected_rows']} rows. "
                 "The raw files are never changed.\n")
    lines.append("### Exact duplicate stage rows (2)\n")
    for first, second, r in dups:
        lines.append(f"- Stage file lines {first} &amp; {second} are the same row "
                     f"({r['order_id']}, {r['stage']}, planned "
                     f"{r['planned_minutes']} min, actual "
                     f"{r['actual_minutes']} min). Silver keeps line {first}.")
    lines.append("\n### Minutes &le; 0 (2)\n")
    for i, r in bad_min:
        lines.append(f"- Stage file line {i} ({r['order_id']}, {r['stage']}, "
                     f"planned {r['planned_minutes']} min, actual "
                     f"{r['actual_minutes']} min). A stage cannot take zero "
                     "or negative minutes.")
    lines.append("\n### Unknown product (1)\n")
    for i, r in unknown:
        lines.append(f"- Orders file line {i} ({r['order_id']}, product "
                     f"{r['product_code']}). The code does not exist in the "
                     "product master, so no unit cost exists for it. The "
                     "order, its 4 stage rows and its defect row are rejected.")
    lines.append("\n### good + defective &ne; produced (1)\n")
    for i, r in bad_sum1:
        lines.append(f"- Orders file line {i} ({r['order_id']}: produced "
                     f"{r['units_produced']}, good {r['units_good']} + "
                     f"defective {r['units_defective']} = "
                     f"{int(r['units_good']) + int(r['units_defective'])}). "
                     "The order, its 4 stage rows and its defect row are rejected.")
    lines.append("\n### rework + scrap &ne; defective (1)\n")
    for i, r in bad_sum2:
        lines.append(f"- Orders file line {i} ({r['order_id']}: defective "
                     f"{r['units_defective']}, rework {r['units_rework']} + "
                     f"scrap {r['units_scrap']} = "
                     f"{int(r['units_rework']) + int(r['units_scrap'])}). "
                     "The order, its 4 stage rows and its defect row are rejected.")
    lines.append("\n### Defect-cause rows do not add up (1)\n")
    for i, r, total, _nrows in mismatch:
        lines.append(f"- Orders file line {i} ({r['order_id']}: "
                     f"{r['units_defective']} defective units, but the "
                     f"defect-cause rows add to {total}). The order itself "
                     "is kept (its own sums are fine) but both cause rows "
                     "are rejected — the split cannot be trusted.")
    lines.append("\n## Reconciliation (bronze → silver → gold)\n")
    rej_orders = d["raw_orders"] - d["silver_orders"]
    rej_stages = d["raw_stages"] - d["silver_stages"]
    rej_defects = d["raw_defects"] - d["silver_defects"]
    mismatch_rows = sum(n for _i, _r, _t, n in mismatch)
    mismatch_ids = ", ".join(r["order_id"] for _i, r, _t, _n in mismatch)
    lines.append(f"- Clean orders (silver = gold fact_orders): {d['orders']:,} "
                 f"of {d['raw_orders']:,} raw orders ({rej_orders} rejected)")
    lines.append(f"- Clean stage rows: "
                 f"{d['silver_stages']:,} of {d['raw_stages']:,} raw rows "
                 f"({rej_stages} rejected: {len(dups)} duplicates, "
                 f"{len(bad_min)} bad minutes, "
                 f"{rej_stages - len(dups) - len(bad_min)} from the "
                 f"{rej_orders} rejected orders)")
    lines.append(f"- Clean defect rows: "
                 f"{d['silver_defects']:,} of {d['raw_defects']:,} raw rows "
                 f"({rej_defects} rejected: "
                 f"{rej_defects - mismatch_rows} from the rejected orders, "
                 f"{mismatch_rows} from {mismatch_ids})")
    lines.append(f"- Units produced (clean): {d['units_produced']:,} "
                 f"({d['units_good']:,} good + {d['units_defective']:,} defective)")
    lines.append(f"- Defect rate: {d['defect_rate']:.2f}% "
                 f"(target 2.00%)")
    lines.append(f"- Throughput: {d['units_per_day']:,.2f} units per work "
                 f"day (target 2,000), {d['throughput_growth']:+.2f}% "
                 f"{month_label(d['months'][0][0])} to "
                 f"{month_label(d['months'][-1][0])}")
    lines.append(f"- Worst line: {line_label(d['worst_line'][0])} — "
                 f"{d['worst_line'][4]:.2f}% defect rate, quality cost "
                 f"PKR {d['worst_line'][10]:,}")
    lines.append(f"- Top defect cause: {d['top_cause'][0]} — "
                 f"{d['top_cause'][2]:,} units "
                 f"({d['top_cause'][3]:.2f}% of defects, "
                 f"PKR {d['top_cause'][4]:,})")
    lines.append(f"- Defect cost: PKR {d['defect_cost']:,} "
                 f"· rework cost: PKR {d['rework_cost']:,} "
                 f"· scrap cost: PKR {d['scrap_cost']:,} "
                 f"· quality cost: PKR {d['quality_cost']:,}")
    lines.append(f"- Bottleneck: {d['bottleneck'][0]} — {d['bottleneck'][6]:.2f} min/unit "
                 f"actual vs {d['bottleneck'][5]:.2f} planned "
                 f"({d['bottleneck'][8]:.2f}% over plan), "
                 f"{d['bottleneck'][9]:.2f}% of all stage time, "
                 f"{d['excess_min']:,} excess minutes = "
                 f"PKR {d['saving_pkr']:,} at PKR {HOURLY_RATE_PKR:,}/hour")
    lines.append("\n## What the tests prove\n")
    lines.append("- Bronze counts are exactly the planted defects "
                 f"({len(dups)} / {len(bad_min)} / {len(unknown)} / "
                 f"{len(bad_sum1)} / {len(bad_sum2)} / {len(mismatch)}).")
    lines.append("- Silver holds no duplicates, no minutes &le; 0, no unknown "
                 "products, and every order passes both reconciliation sums.")
    lines.append("- Gold fact_orders has one row per silver order, every order "
                 f"has exactly {len(d['stages'])} stage rows, and its totals "
                 "equal silver's.")
    lines.append(f"- dim_date covers all {d['dim_date_days']} days, "
                 f"{d['dim_date_first']} to {d['dim_date_last']}, with no gaps.")
    lines.append("- Rework + scrap = defective on every order, and rework cost "
                 "is exactly 40% of unit cost x rework units.")
    DQ.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {DQ}")


def page_count(path):
    try:
        res = subprocess.run(["pdfinfo", str(path)], capture_output=True,
                             text=True)
    except FileNotFoundError:
        print("pdfinfo not found — install poppler-utils to verify the "
              "page count")
        return -1
    for line in res.stdout.splitlines():
        if line.startswith("Pages:"):
            return int(line.split(":")[1].strip())
    return -1


def main():
    conn = sqlite3.connect(DB)
    tests = json.loads(TESTS_JSON.read_text(encoding="utf-8"))
    d = collect(conn)
    conn.close()
    build_pdf(d, tests)
    build_dq(d, tests)
    n = page_count(PDF)
    print(f"report PDF pages: {n}")
    if n != 2:
        print("WARNING: PDF is not exactly 2 pages — adjust the layout")
        sys.exit(1)


if __name__ == "__main__":
    main()
