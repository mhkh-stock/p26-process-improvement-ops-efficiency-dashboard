"""Generate the SAMPLE source files for P26 — Ravi Packaging Pvt Ltd (SAMPLE client).

Seeded (seed 20261122) so the same files regenerate exactly.
Writes data/raw/products_SAMPLE.csv, orders_SAMPLE.csv,
stage_times_SAMPLE.csv, defects_SAMPLE.csv.

The plant: a fictional light-manufacturing / packing plant in Lahore,
Jan-Jun 2026 (181 days). Four stages per order: Cutting -> Printing ->
Packing -> Dispatch. Printing is the bottleneck by design (actual times
run 10-45% over plan); Line B runs older machines (higher defect rate,
slower printing). Throughput rises month on month.

The raw files deliberately contain 8 planted defects so the data-quality
tests have something real to catch (recorded in data/README.md):
  * 2 exact duplicate stage-time rows
  * 2 stage rows with actual_minutes <= 0
  * 1 order with an unknown product (PKG-99)
  * 1 order where units_good + units_defective != units_produced
  * 1 order where units_rework + units_scrap != units_defective
  * 1 order whose defect rows sum to more than its units_defective
Valid orders: 310 generated + 4 planted bad = 314 raw rows; 311 clean
after silver (ORD-9994 is kept — only its defect-cause rows are rejected).
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261122
rng = random.Random(SEED)

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

# code, name, category, unit_cost_pkr, unit_price_pkr, base_defect_rate,
# print multiplier (how print-heavy the product is), units range per order
PRODUCTS = [
    ("PKG-01", "Printed carton (500 ml)", "Cartons", 18, 26, 0.035, 1.2, (300, 1500)),
    ("PKG-02", "Corrugated box (medium)", "Boxes", 42, 58, 0.030, 1.0, (200, 1200)),
    ("PKG-03", "Paper carry bag", "Bags", 12, 18, 0.025, 0.8, (500, 2000)),
    ("PKG-04", "Printed label roll", "Labels", 8, 13, 0.020, 0.6, (500, 2000)),
    ("PKG-05", "Flexible pouch (250 g)", "Pouches", 15, 22, 0.040, 1.1, (300, 1500)),
    ("PKG-06", "Blister pack tray", "Trays", 22, 31, 0.045, 1.0, (200, 1000)),
]

LINES = [
    ("LINE-A", "Line A — main line", 0.90, 1.00),
    ("LINE-B", "Line B — older machines", 1.50, 1.08),
    ("LINE-C", "Line C — new line", 1.00, 1.00),
]
# line_id, line_name, defect multiplier, printing-time multiplier

# stage, minutes per unit (planned), actual-time factor range
STAGES = [
    ("Cutting", 0.9, (0.95, 1.10)),
    ("Printing", 2.4, (1.10, 1.45)),
    ("Packing", 1.2, (0.95, 1.12)),
    ("Dispatch", 0.6, (0.90, 1.05)),
]

DEFECT_CAUSES = [
    ("Misprint", 0.38),
    ("Seal failure", 0.22),
    ("Wrong label", 0.15),
    ("Cut misalignment", 0.13),
    ("Material damage", 0.12),
]

# orders per month — throughput rises Jan -> Jun
MONTH_ORDERS = [(1, 42), (2, 45), (3, 50), (4, 54), (5, 58), (6, 61)]


def pick_cause():
    r = rng.random()
    acc = 0.0
    for cause, w in DEFECT_CAUSES:
        acc += w
        if r <= acc:
            return cause
    return DEFECT_CAUSES[-1][0]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    prod_by_code = {p[0]: p for p in PRODUCTS}
    line_by_id = {l[0]: l for l in LINES}

    with open(RAW / "products_SAMPLE.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_code", "product_name", "category",
                    "unit_cost_pkr", "unit_price_pkr"])
        for code, name, cat, cost, price, *_ in PRODUCTS:
            w.writerow([code, name, cat, cost, price])

    orders, stages, defects = [], [], []
    order_no = 0
    defect_no = 0
    for month, n_orders in MONTH_ORDERS:
        days_in_month = (date(2026, month + 1, 1) - date(2026, month, 1)).days \
            if month < 6 else 30
        for _ in range(n_orders):
            order_no += 1
            order_id = f"ORD-{order_no:04d}"
            day = rng.randint(1, days_in_month)
            order_date = date(2026, month, day)
            # weekdays only (plant runs Mon-Sat; keep Sundays out)
            while order_date.weekday() == 6:
                day = rng.randint(1, days_in_month)
                order_date = date(2026, month, day)
            code, name, cat, cost, price, base_dr, pmult, (lo, hi) = \
                PRODUCTS[rng.randrange(len(PRODUCTS))]
            line_id, line_name, dr_mult, print_mult = LINES[rng.randrange(len(LINES))]
            units_ordered = rng.randint(lo, hi)
            units_produced = round(units_ordered * rng.uniform(0.98, 1.00))
            dr = base_dr * dr_mult * rng.uniform(0.8, 1.25)
            units_defective = round(units_produced * dr)
            units_good = units_produced - units_defective
            rework_share = rng.uniform(0.50, 0.70)
            units_rework = round(units_defective * rework_share)
            units_scrap = units_defective - units_rework
            orders.append([order_id, order_date.isoformat(), code, line_id,
                           units_ordered, units_produced, units_good,
                           units_defective, units_rework, units_scrap])
            # stage times
            for stage, per_unit, (flo, fhi) in STAGES:
                mult = pmult if stage == "Printing" else 1.0
                if stage == "Printing":
                    mult *= print_mult
                planned = max(5, round(units_produced * per_unit * mult))
                factor = rng.uniform(flo, fhi)
                actual = max(5, round(planned * factor))
                stages.append([order_id, stage, planned, actual])
            # defect-cause rows (only when there are defects)
            if units_defective > 0:
                remaining = units_defective
                n_causes = 1 if rng.random() < 0.6 else 2
                for i in range(n_causes):
                    defect_no += 1
                    if i == n_causes - 1:
                        units = remaining
                    else:
                        units = max(1, round(remaining * rng.uniform(0.5, 0.8)))
                        remaining -= units
                    defects.append([f"DEF-{defect_no:04d}", order_id,
                                    pick_cause(), units])

    # ---- plant the 8 defects (documented in data/README.md) ----
    # 1-2. two exact duplicate stage rows
    stages.append(list(stages[100]))
    stages.append(list(stages[500]))
    # 3. a stage row with actual_minutes = 0
    bad = list(stages[200]); bad[3] = 0
    stages.append(bad)
    # 4. a stage row with actual_minutes = -15
    bad = list(stages[300]); bad[3] = -15
    stages.append(bad)
    # 5. an order with an unknown product PKG-99
    orders.append(["ORD-9991", "2026-03-14", "PKG-99", "LINE-A",
                   800, 790, 760, 30, 18, 12])
    stages.append(["ORD-9991", "Cutting", 711, 720])
    stages.append(["ORD-9991", "Printing", 1896, 2100])
    stages.append(["ORD-9991", "Packing", 948, 960])
    stages.append(["ORD-9991", "Dispatch", 474, 470])
    defects.append(["DEF-9991", "ORD-9991", "Misprint", 30])
    # 6. an order where good + defective != produced (off by 10)
    orders.append(["ORD-9992", "2026-04-09", "PKG-02", "LINE-B",
                   600, 590, 560, 20, 12, 8])  # 560 + 20 = 580 != 590
    stages.append(["ORD-9992", "Cutting", 531, 540])
    stages.append(["ORD-9992", "Printing", 1416, 1700])
    stages.append(["ORD-9992", "Packing", 708, 720])
    stages.append(["ORD-9992", "Dispatch", 354, 350])
    defects.append(["DEF-9992", "ORD-9992", "Seal failure", 20])
    # 7. an order where rework + scrap != defective
    orders.append(["ORD-9993", "2026-05-20", "PKG-05", "LINE-C",
                   900, 890, 855, 35, 15, 10])  # 15 + 10 = 25 != 35
    stages.append(["ORD-9993", "Cutting", 801, 810])
    stages.append(["ORD-9993", "Printing", 2136, 2500])
    stages.append(["ORD-9993", "Packing", 1068, 1080])
    stages.append(["ORD-9993", "Dispatch", 534, 530])
    defects.append(["DEF-9993", "ORD-9993", "Wrong label", 35])
    # 8. an order whose defect rows sum to MORE than its defective units
    orders.append(["ORD-9994", "2026-06-11", "PKG-01", "LINE-A",
                   1000, 990, 955, 35, 22, 13])
    stages.append(["ORD-9994", "Cutting", 891, 900])
    stages.append(["ORD-9994", "Printing", 2376, 2800])
    stages.append(["ORD-9994", "Packing", 1188, 1200])
    stages.append(["ORD-9994", "Dispatch", 594, 590])
    defects.append(["DEF-9994", "ORD-9994", "Misprint", 25])
    defects.append(["DEF-9995", "ORD-9994", "Cut misalignment", 15])  # 25+15=40 != 35

    with open(RAW / "orders_SAMPLE.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "order_date", "product_code", "line_id",
                    "units_ordered", "units_produced", "units_good",
                    "units_defective", "units_rework", "units_scrap"])
        w.writerows(orders)
    with open(RAW / "stage_times_SAMPLE.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "stage", "planned_minutes", "actual_minutes"])
        w.writerows(stages)
    with open(RAW / "defects_SAMPLE.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["defect_id", "order_id", "defect_cause", "units_affected"])
        w.writerows(defects)

    print(f"orders: {len(orders)} rows (310 valid + 4 planted bad)")
    print(f"stage_times: {len(stages)} rows")
    print(f"defects: {len(defects)} rows")
    print(f"products: {len(PRODUCTS)}")


if __name__ == "__main__":
    main()
