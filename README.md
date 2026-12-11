# P26 — Process Improvement / Ops Efficiency Dashboard

**Client (SAMPLE):** Ravi Packaging Pvt Ltd — fictional
light-manufacturing / packing plant, Lahore, 6 months (Thu 2026-01-01 →
Tue 2026-06-30, 181 days) · **Status: SAMPLE delivery on DEMO data**
**Tools:** SQL (SQLite) · Python · Excel (live formulas) · reportlab
**Deliverable:** `outputs/ops_efficiency_SAMPLE.xlsx` +
`outputs/ops_efficiency_report_SAMPLE.pdf` — an ops-efficiency
dashboard built from the plant's own order and stage files

> ⚠️ **What this is and is not.** Ravi Packaging Pvt Ltd is a
> fictional packing plant and the four source CSVs are demo data,
> generated to show the method. No real business, line or product is
> involved. What is real is the method: the same cycle-time,
> throughput, defect-rate and cost logic runs on a real plant's order
> and stage files the same way, and every number — and every named
> bottleneck, worst line and top cause — in the report and workbook
> is recomputed from the data, never typed.

## Business question it answers

> "Where is my process wasting time and money?"

A packing plant running on order sheets and stopwatch notes cannot
answer that: nobody knows which stage is the bottleneck, whether the
defect rate is actually under control, or what the rework and scrap
are costing in rupees. This delivery answers it with a warehouse
(orders, stage times and defect causes in a star schema), 16
data-quality tests that all pass, and a dashboard workbook whose
totals are live formulas — so the plant manager can see the bottleneck,
the trend and the money on one page, and trust all three.

## The method (plainly stated)

**Cycle time per stage = actual minutes / units produced.** The
bottleneck is the stage with the highest average minutes per unit.
**Throughput = units produced / work days** (days with at least one
order). **Defect rate = defective units / units produced**, against
the plant's 2.00% target. **Defect cost = defective units × unit
cost** (the value of defective output). **Rework cost = rework units
× 40% of unit cost** — the plant's stated rework rate (labour +
materials to fix). **Scrap cost = scrap units × full unit cost.**
**Quality cost = rework cost + scrap cost.**

**Saving if the bottleneck is fixed:** Printing ran 171,900 minutes
over plan (2,865.0 hours) × PKR 2,500/hour (stated blended labour +
machine rate) = **PKR 7,162,500** over 6 months (PKR 1,193,750/month),
assuming freed time converts 1:1 to productive capacity — worth about
75,305 extra units at Printing's planned rate. The PKR 2,500/hour
rate is a stated assumption, not a measured cost; change the rate in
the workbook and the saving recalculates.

**The 8 planted defects:** 2 duplicate stage rows, 2 stage rows with
minutes ≤ 0, 1 order with an unknown product (PKG-99), 1 order where
good + defective did not equal produced, 1 order where rework + scrap
did not equal defective, and 1 order (ORD-9994) whose defect-cause
rows added to 40 units against 35 defective. Rejecting a bad order
also rejects its stage and defect rows, so 8 defects remove 24 raw
rows — see `outputs/dq_report.md` for every rejected row with its
file line number. The raw files are untouched.

**Limits, stated upfront:** the defect-cause split for ORD-9994 is
rejected as a whole (its rows do not add up), so the cause totals
cover 9,993 of the 10,028 defective units — 35 units have no trusted
cause. February has only 19 work days in this sample (orders cluster
on fewer days), so its units/day looks high next to January's 24.
June is the best month and March the weakest in this sample — that is
the sample's own pattern, not a finding about the real market.

## What is inside

| File | What it does |
|---|---|
| `outputs/ops_efficiency_SAMPLE.xlsx` | The deliverable: Dashboard (headline numbers + saving estimate, all live formulas) + Cycle time by stage + Throughput by month + Defects by line + Defects by product + Defect causes + Quality cost by month + Method |
| `outputs/ops_efficiency_report_SAMPLE.pdf` | 2-page report: question, headline numbers, tables, method, recommendations |
| `outputs/cycle_time_by_stage.png` | Chart: planned vs actual minutes per unit by stage |
| `outputs/throughput_by_month.png` | Chart: units per work day by month vs the 2,000 target |
| `outputs/dq_report.md` | Findings report: 16/16 test results, every defect with its fix, reconciliation |
| `outputs/test_results.json` | Machine-readable test results (16 tests) |
| `outputs/mart_*.csv` | The six gold marts as CSVs (cycle time, throughput, defects by line/product/cause, quality cost) |
| `data/raw/orders_SAMPLE.csv` | The order file: 314 rows, 311 clean + 3 planted bad orders |
| `data/raw/stage_times_SAMPLE.csv` | Stage timings: 1,260 rows (4 stages × 311 orders + 16 planted) |
| `data/raw/defects_SAMPLE.csv` | Defect-cause rows: 450 rows |
| `data/raw/products_SAMPLE.csv` | The product master: 6 products |
| `data/processed/ops_efficiency.db` | The built warehouse (SQLite — generated locally by `src/build_pipeline.py`; NOT stored in the repo, rebuilds from the scripts) |
| `data/processed/fact_*.csv` | The fact tables as CSVs (orders, stage times, defects) |
| `data/README.md` | Data dictionary + planted defects + known quirks |
| `sql/schema.sql` | Bronze landing tables + gold star-schema DDL |
| `sql/silver_*.sql` | Silver models (cleaning + rejection guards) |
| `sql/gold_dimensions.sql`, `gold_facts.sql`, `gold_marts.sql` | Gold models (dimensions + facts + 6 marts) |
| `sql/tests/` | 16 data-quality test queries (bronze counts, silver guards, gold grain, reconciliation) |
| `src/generate_data.py` | Makes the SAMPLE files (seed 20261122; NOT run on a real client file) |
| `src/build_pipeline.py` | Runs bronze → silver → gold into `ops_efficiency.db`, prints row counts |
| `src/run_tests.py` | Runs all 16 tests, prints PASS/FAIL per test + summary |
| `src/build_chart.py` | Builds the 2 charts from the warehouse |
| `src/build_workbook.py` | Builds the workbook: 8 sheets, live formulas |
| `src/build_report.py` | Builds the 2-page report PDF + `dq_report.md` |
| `src/checks.py` | Verification suite — 385 checks, all passing (incl. LibreOffice recalc) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4` (Python 3.12) |

## How it fits together

```
Client files (orders, stage times, defects, products) ──▶ bronze_* tables
   (314 / 1,260 / 450 / 6 rows in the demo)        (24 rows rejected)
                                                        ▼
                                           silver_* models ──▶ fact_orders
                                           gold_dimensions ──▶ dim_* (4 dims)
                                                        ▼
                              mart_cycle_time_by_stage + mart_throughput_by_month
                              mart_defect_by_line/product/cause + mart_quality_cost_by_month
                                                        ▼
                     src/build_workbook.py ──▶ ops_efficiency_SAMPLE.xlsx
                     src/build_report.py   ──▶ ops_efficiency_report_SAMPLE.pdf
                     src/build_chart.py    ──▶ 2 charts
                        ▲ src/checks.py verifies all of it (385 checks)
```

## Headline numbers (SAMPLE — Ravi Packaging Pvt Ltd, 6 months)

- **311 clean orders · 136 work days · 276,567 units produced** ·
  **266,539 good · 10,028 defective** · **defect rate 3.63%**
  (target 2.00%)
- **Defect cost PKR 190,448** · **rework PKR 45,684** (5,997 units) ·
  **scrap PKR 76,230** (4,031 units) · **quality cost PKR 121,914**
- **Throughput 2,033.58 units per work day** (target 2,000) — up
  42.75% from January (1,664.71) to June (2,376.36)
- **Bottleneck: Printing — 2.90 min/unit actual vs 2.28 planned
  (+27.23%)**, p90 3.82, 51.36% of all stage time
- **Saving if Printing ran to plan: PKR 7,162,500** over 6 months
  (2,865.0 excess hours × PKR 2,500/hour, stated rate)
- **16/16 data-quality tests passing** · **8 planted defects found
  exactly** (24 raw rows rejected)
- **Worst line: Line B (4.77% defect rate, PKR 56,448 quality cost)**;
  worst product: Blister pack tray (5.26%); top cause: Misprint
  (3,797 units, 38.00% of defects, PKR 72,299)

## Cycle time by stage (minutes per unit)

| Stage | Orders | Planned min | Actual min | Planned | Actual | p90 | Variance |
|---|---|---|---|---|---|---|---|
| Printing | 311 | 631,326 | 803,226 | 2.28 | 2.90 | 3.82 | +27.23% |
| Packing | 311 | 331,882 | 343,132 | 1.20 | 1.24 | 1.32 | +3.39% |
| Cutting | 311 | 248,909 | 256,211 | 0.90 | 0.93 | 0.98 | +2.93% |
| Dispatch | 311 | 165,941 | 161,387 | 0.60 | 0.58 | 0.62 | −2.74% |
| **TOTAL** | **311** | **1,378,058** | **1,563,956** | **4.98** | **5.65** | — | **+13.49%** |

Printing is the bottleneck by a wide margin: it takes 2.90 minutes
per unit against 2.28 planned, and 9 in 10 orders take under 3.82
minutes per unit there. It is 51.36% of all stage time. Dispatch is
the only stage beating plan (−2.74%).

## Throughput by month (units per work day, target 2,000)

| Month | Work days | Orders | Units produced | Units / day | vs target |
|---|---|---|---|---|---|
| 2026-01 | 24 | 42 | 39,953 | 1,664.71 | −335.29 |
| 2026-02 | 19 | 45 | 40,989 | 2,157.32 | +157.32 |
| 2026-03 | 21 | 50 | 36,074 | 1,717.81 | −282.19 |
| 2026-04 | 25 | 54 | 49,874 | 1,994.96 | −5.04 |
| 2026-05 | 22 | 58 | 50,268 | 2,284.91 | +284.91 |
| 2026-06 | 25 | 62 | 59,409 | 2,376.36 | +376.36 |
| **TOTAL** | **136** | **311** | **276,567** | **2,033.58** | **+33.58** |

Throughput rose 42.75% from January to June. Overall the plant beats
its 2,000 units/day target — but only 3 of 6 months did on their own,
so the average hides two weak months (January, March).

## Defects by line

| Line | Orders | Units | Defective | Defect rate | Defect cost | Quality cost |
|---|---|---|---|---|---|---|
| LINE-B | 109 | 96,654 | 4,607 | 4.77% | PKR 88,109 | PKR 56,448 |
| LINE-C | 110 | 96,050 | 3,032 | 3.16% | PKR 59,677 | PKR 37,951 |
| LINE-A | 92 | 83,863 | 2,389 | 2.85% | PKR 42,662 | PKR 27,515 |
| **TOTAL** | **311** | **276,567** | **10,028** | **3.63%** | **PKR 190,448** | **PKR 121,914** |

Every line misses the 2.00% target. Line B carries 46.30% of the
quality cost on roughly a third of the orders — the older machines
are the first place to spend maintenance money.

## Defect causes

| Cause | Defect rows | Units affected | Share | Cost |
|---|---|---|---|---|
| Misprint | 165 | 3,797 | 38.00% | PKR 72,299 |
| Seal failure | 94 | 2,058 | 20.59% | PKR 38,385 |
| Cut misalignment | 66 | 1,640 | 16.41% | PKR 29,157 |
| Wrong label | 62 | 1,339 | 13.40% | PKR 25,464 |
| Material damage | 58 | 1,159 | 11.60% | PKR 24,515 |
| **TOTAL** | **445** | **9,993** | **100.00%** | **PKR 189,818** |

The cause total is 9,993 units, not 10,028: ORD-9994's 35 defective
units have no trusted cause split (its cause rows were rejected —
see the method note above). Misprint alone is 38.00% of all defects.

## The three recommendations (from the data, not from a template)

1. **Fix Printing first — it is half the plant's time.** Printing
   is 51.36% of all stage time and 27.23% over plan; bringing it to
   plan is worth PKR 7,162,500 in 6 months at the stated PKR
   2,500/hour rate. Check the plate changeover and ink-drying steps
   before buying anything.
2. **Fix Line B before the other lines.** It runs at 4.77% defects
   against a 2.00% target and carries PKR 56,448 of the PKR 121,914
   quality cost — the older machines are the first place to spend
   maintenance money.
3. **Attack Misprint.** Misprint is 38.00% of all defective units
   (PKR 72,299); a pre-press proof check on the worst products
   (blister trays, pouches, cartons) cuts the biggest single cause.

## Same logic, three ways — and they must agree

The headline numbers exist in three forms: the SQL in `sql/`, the
workbook's formulas, and the report PDF. `src/checks.py` runs all
three against the raw files and compares them — a mistake in any one
shows up as a failure. The workbook's formulas were also
recalculated in LibreOffice: every total matches the recompute
exactly, with zero error values.

## Reproduce it (2 minutes)

First time only: `pip install -r requirements.txt`

```bash
python3 src/generate_data.py    # rebuild the SAMPLE files (seed 20261122)
python3 src/build_pipeline.py   # bronze → silver → gold → data/processed/ops_efficiency.db
python3 src/run_tests.py        # 16 tests — expect 16/16 passing
python3 src/build_chart.py      # 2 charts
python3 src/build_workbook.py   # outputs/ops_efficiency_SAMPLE.xlsx
python3 src/build_report.py     # outputs/ops_efficiency_report_SAMPLE.pdf (2 pages) + dq_report.md
python3 src/checks.py           # 385 checks — expect all passing
```

On a real client file, replace the four CSVs in `data/raw/` with the
client's exports (same columns) and skip `generate_data.py` — add the
client's product list to `data/raw/products_SAMPLE.csv` (same columns)
and everything downstream runs unchanged. The `.db` file is never
committed; it rebuilds from the scripts.
