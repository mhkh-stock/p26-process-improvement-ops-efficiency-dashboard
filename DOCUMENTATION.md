# P26 — Process Improvement / Ops Efficiency Dashboard: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer small factories and packing plants: take the order sheets and stage timings the plant already keeps, and answer in numbers where the process wastes time and money.

This document explains the whole project in order. It covers the problem, the data, the build, the calculations, the checks, and the limits. Every number in this document comes from the code or the sample data in this repo. I checked each number before writing it.

One warning first. The plant in this sample, "Ravi Packaging Pvt Ltd", is fictional. All four source files are SAMPLE data. I generated them with a script in this repo. No real business, line, or product is involved. The method is the real product here. The numbers only prove that the method works.

## 1. Overview

This project turns four plain CSV files into an ops-efficiency dashboard for a packing plant.

The inputs are the files a plant already has: production orders, stage timings for each order, defect-cause rows, and a product master with unit costs. The outputs are:

- An Excel workbook with 8 sheets. The Dashboard sheet carries the headline numbers as live formulas. The detail sheets show cycle time by stage, throughput by month, defects by line, defects by product, defect causes, and quality cost by month.
- A 2-page PDF report with the headline numbers, the stage and month tables, the defect tables, the method, and 3 recommendations.
- Two charts: planned vs actual minutes per unit by stage, and units per work day by month against the plant target.
- A data-quality report in markdown, a machine-readable test results file, six mart CSV files, and three fact-table CSV files.
- A SQLite warehouse built in three layers: bronze, silver, and gold. Sixteen SQL data-quality tests run against it.

The sample covers 6 months, Thursday 1 January to Tuesday 30 June 2026, which is 181 days. There are 311 clean orders, 3 production lines, 4 stages, and 6 products.

The key design choice is that bad rows are rejected, never silently fixed. The raw files hold 8 planted defects. The silver layer rejects the rows that fail its guards, and the data-quality report lists every rejected row with its file line number. The raw files are never changed.

The second design choice is that the same logic exists three ways, and the three must agree. The SQL in `sql/`, the workbook's live formulas, and the report PDF all carry the same headline numbers. `src/checks.py` runs 385 checks across all of them, including a LibreOffice recalculation of the workbook. A mistake in any one path shows up as a failure.

Every number in the outputs is recomputed from the data by the scripts. The bottleneck, the worst line, the worst product, and the top defect cause are named from the data, never typed. The plant name in the workbook and report titles, and the targets and rates, are written into the scripts for the sample. Section 12 states that plainly.

The tools are plain on purpose:

- Python 3.12 with openpyxl 3.1.2 for the workbook, reportlab 5.0.1 for the PDF, and matplotlib 3.8.4 for the charts, pinned in `requirements.txt`.
- SQLite through Python's built-in `sqlite3` module. No database server.
- SQL files for every layer of the warehouse and every test, so a client can read the logic without reading Python.

There is no server, no paid service, and no external API in this project.

## 2. Business problem

A packing plant runs on order sheets and stopwatch notes. The owner knows the plant feels slow and wasteful. The owner cannot say which stage is the bottleneck, whether the defect rate is under control, or what rework and scrap cost in rupees each month.

So money gets spent in the wrong place. A new machine is bought for a stage that was never the bottleneck. Maintenance money goes to the line that complains loudest, not the line with the worst defect rate. The defect cause that costs the most stays unnamed because nobody adds the cause rows up.

The business question behind this project is:

> "Where is my process wasting time and money?"

That gave me five requirements for the build:

1. **Name the bottleneck in numbers.** Cycle time per stage, actual against plan, with a p90 so one bad order cannot hide the pattern.
2. **Show throughput against target.** Units per work day by month, so a good average cannot hide two weak months.
3. **Put money on defects.** Defect rate by line and by product, with defect cost, rework cost, scrap cost, and quality cost in rupees.
4. **Rank the defect causes.** Which cause makes the most defective units, and what it costs.
5. **Price the fix.** What the bottleneck's excess time is worth at a stated hourly rate, with the assumption written next to the number.

One more requirement sits under all five: the plant must be able to trust the numbers. That is why the build rejects bad rows in the open, runs 16 data-quality tests, and reconciles every total from the raw files to the warehouse to the workbook.

## 3. What it delivers

The deliverables are a live Excel workbook and a 2-page PDF report, backed by two charts, a data-quality report, a test results file, six mart CSVs, three fact CSVs, and the SQLite warehouse.

An honest note on where the files live. The workbook, the PDF, the two chart images, and the database are binary files. They are built by the scripts and they exist in my local copy, but they are not committed to this GitHub repo. The repo carries the raw data, the processed fact CSVs, the mart CSVs, the markdown report, the test results, and every script needed to rebuild the rest. Section 10 gives the rebuild steps, and section 13 lists exactly what is in the repo and what is local-only.

**The Excel workbook** (`outputs/ops_efficiency_SAMPLE.xlsx`, built locally) has 8 sheets: Dashboard, Cycle time by stage, Throughput by month, Defects by line, Defects by product, Defect causes, Quality cost by month, and Method. Every total, rate, and headline number is a live formula. Only SUM and division are used, so the workbook recalculates cleanly in Excel and LibreOffice.

**The PDF report** (`outputs/ops_efficiency_report_SAMPLE.pdf`, built locally, 2 pages, A4) carries, in order: the business question, the headline numbers, cycle time by stage, throughput by month, defects by line, quality cost by month, the defects found, the method with its stated assumptions, 3 recommendations, and the re-run commands.

**The charts** (`outputs/cycle_time_by_stage.png` and `outputs/throughput_by_month.png`, built locally) show planned vs actual minutes per unit by stage with the variance labelled, and units per work day by month against the 2,000 target line.

The headline numbers on the sample are:

- 311 clean orders on 136 work days. 276,567 units produced: 266,539 good and 10,028 defective.
- Defect rate 3.63% against the plant's 2.00% target.
- Defect cost PKR 190,448. Rework cost PKR 45,684 on 5,997 units. Scrap cost PKR 76,230 on 4,031 units. Quality cost PKR 121,914.
- Throughput 2,033.58 units per work day against a 2,000 target, up 42.75% from January (1,664.71) to June (2,376.36).
- Bottleneck: Printing, at 2.90 minutes per unit actual against 2.28 planned, which is 27.23% over plan. Printing is 51.36% of all stage time.
- Saving if Printing ran to plan: PKR 7,162,500 over 6 months, at the stated rate of PKR 2,500 per hour.
- Worst line: Line B, at a 4.77% defect rate and PKR 56,448 of quality cost. Worst product: Blister pack tray, at 5.26%. Top defect cause: Misprint, 3,797 units, 38.00% of all defects, PKR 72,299.
- 16 of 16 data-quality tests passing. 8 planted defects found exactly, and 24 raw rows rejected.

Section 11 gives the full tables behind these numbers.

## 4. Data

All data in this repo is SAMPLE data for the fictional Ravi Packaging Pvt Ltd, a light-manufacturing and packing plant in Lahore. I generated it with `src/generate_data.py` using seed 20261122, so the same files regenerate exactly. The period is Thursday 1 January to Tuesday 30 June 2026: 181 calendar days, of which 136 days carry at least one clean order.

There are four source files in `data/raw/`.

**`orders_SAMPLE.csv` — 314 rows.** One row per production order. Columns: `order_id`, `order_date`, `product_code`, `line_id`, `units_ordered`, `units_produced`, `units_good`, `units_defective`, `units_rework`, and `units_scrap`. Of the 314 rows, 311 are clean and 3 are planted bad orders. Clean orders run from 2 January to 30 June 2026, Monday to Saturday, with no Sundays.

**`stage_times_SAMPLE.csv` — 1,260 rows.** One row per order and stage. Columns: `order_id`, `stage`, `planned_minutes`, and `actual_minutes`. The 4 stages are Cutting, Printing, Packing, and Dispatch. Every clean order has exactly 4 stage rows, which makes 1,244 clean rows. The other 16 rows are planted defects or belong to rejected orders.

**`defects_SAMPLE.csv` — 450 rows.** One row per order and defect cause. Columns: `defect_id`, `order_id`, `defect_cause`, and `units_affected`. The 5 causes are Misprint, Seal failure, Wrong label, Cut misalignment, and Material damage. For a clean order, the cause rows add up to exactly its defective units. 445 rows are clean.

**`products_SAMPLE.csv` — 6 rows.** The product master. Columns: `product_code`, `product_name`, `category`, `unit_cost_pkr`, and `unit_price_pkr`. The products are Printed carton (500 ml) at PKR 18 unit cost, Corrugated box (medium) at PKR 42, Paper carry bag at PKR 12, Printed label roll at PKR 8, Flexible pouch (250 g) at PKR 15, and Blister pack tray at PKR 22. All money math uses the unit cost. The unit price is reference only.

The sample has a shape by design, and I state it plainly. Printing is the bottleneck by design: its actual times run 10 to 45% over plan, against 0 to 12% at the other stages. Line B runs older machines: its defect rate is about 1.5 times the base rate and its printing runs about 8% slower. Orders per month rise from 42 in January to 61 generated orders in June, plus 1 kept planted order in June, so throughput rises month on month. That rise is the sample's own pattern, not a finding about any real market.

The raw files also hold 8 planted defects, so the tests have something real to catch:

- 2 exact duplicate stage rows (stage file lines 102 and 1242, and lines 502 and 1243).
- 2 stage rows with actual minutes of 0 and −15 (lines 1244 and 1245).
- 1 order with an unknown product, ORD-9991 with product PKG-99 (orders file line 312).
- 1 order where good plus defective does not equal produced, ORD-9992 (line 313).
- 1 order where rework plus scrap does not equal defective, ORD-9993 (line 314).
- 1 order whose defect-cause rows add to 40 units against 35 defective, ORD-9994 (line 315). This order is kept, because its own sums are fine. Only its 2 cause rows are rejected.

Rejecting a bad order also rejects its 4 stage rows and its defect rows. That is why 8 defects remove 24 raw rows in total: 3 orders, 16 stage rows, and 5 defect rows. `data/README.md` is the data dictionary. It lists every column, every planted defect with its file line number, and the known quirks.

One quirk matters for reading the results. February has only 19 work days in this sample, because its orders cluster on fewer days. Its units per day (2,157.32) looks high next to January's 24 work days, while the month totals are close: 40,989 units against 39,953.

## 5. Architecture / pipeline

The pipeline has six steps. Each step is one script or one group of SQL files, and each step can be re-run on its own.

1. **Generate (sample only).** `src/generate_data.py` writes the four SAMPLE CSVs in `data/raw/`. On a real client file this step is skipped. The client's four exports go into `data/raw/` with the same columns and the same file names.
2. **Build the warehouse.** `src/build_pipeline.py` loads the CSVs into bronze tables exactly as received, runs the silver cleaning models, then builds the gold dimensions, facts, and six marts. It fills the date dimension and the p90 cycle times in Python, because SQLite has no percentile function. It exports the three fact tables to `data/processed/` and the six marts to `outputs/` as CSVs. The database is `data/processed/ops_efficiency.db`. It is never committed. The `.gitignore` keeps every `.db` file out of the repo.
3. **Test.** `src/run_tests.py` runs the 16 SQL tests in `sql/tests/` against the warehouse. Each test returns its violating rows. Bronze tests must return exactly the planted defect count. Silver and gold tests must return 0 rows, with one documented exception. Results go to `outputs/test_results.json`.
4. **Chart.** `src/build_chart.py` reads the marts and writes the two PNG charts. No number is typed into the chart script.
5. **Workbook.** `src/build_workbook.py` reads the warehouse and the test results and writes the 8-sheet workbook. The counts of stages, months, lines, and causes come from the warehouse, so every Dashboard formula points at the real TOTAL row.
6. **Report.** `src/build_report.py` reads the warehouse and the test results and writes the 2-page PDF and `outputs/dq_report.md`. It fails with a warning if the PDF is not exactly 2 pages.

`src/checks.py` then verifies all of it. It recomputes the numbers from the raw CSVs in plain Python, independent of the SQL, and compares them against the warehouse, the mart CSVs, the workbook after a LibreOffice recalculation, the PDF, and the figures stated in the README, the data-quality report, and the package note.

The flow in one picture:

```text
4 CSV files ──▶ bronze tables (314 / 1,260 / 450 / 6 rows)
                     │  24 rows rejected by the silver guards
                     ▼
                silver models ──▶ gold facts and dimensions
                     ▼
                6 marts ──▶ workbook, PDF report, 2 charts
                     ▲
        16 SQL tests + 385 checks verify every step
```

## 6. Database design

The warehouse is one SQLite file with three layers. The DDL is in `sql/schema.sql`. The silver models are in `sql/silver_orders.sql`, `sql/silver_stage_times.sql`, and `sql/silver_defects.sql`. The gold models are in `sql/gold_dimensions.sql`, `sql/gold_facts.sql`, and `sql/gold_marts.sql`.

**Bronze** holds the files exactly as received, with no keys and no constraints: `bronze_orders` (314 rows), `bronze_stage_times` (1,260 rows), `bronze_defects` (450 rows), and `bronze_products` (6 rows). Bronze exists so every rejection can be traced back to the file as it arrived.

**Silver** holds the clean rows: `silver_orders` (311 rows), `silver_stage_times` (1,244 rows), and `silver_defects` (445 rows). Each silver model is a `CREATE TABLE AS SELECT` with its guards in the `WHERE` clause. Section 7 lists the guards.

**Gold** is a small star schema plus six marts.

The dimensions are:

- `dim_product` — 6 rows, one per product, keyed by `product_code`. It carries the name, category, unit cost, and unit price from the product master. A product with no orders still appears here, because the dimension comes from the master, not from the orders.
- `dim_line` — 3 rows, keyed by `line_id`. The lines are read from the clean orders themselves, so a client's own lines appear without editing the SQL. The line name is set equal to the line id.
- `dim_stage` — 4 rows, keyed by `stage`. It carries the stage order, taken from the order stages first appear in the stage file, and the planned minutes per unit averaged over clean orders.
- `dim_date` — 181 rows, one per day from 1 January to 30 June 2026, keyed by `date_key`. It carries the month and the weekday. The build script fills every day of the months the orders span, so there are no gaps.

The facts are:

- `fact_orders` — 311 rows, one per clean order, keyed by `order_id`. It carries the date, product, line, the six unit counts, and three money columns: defect cost, rework cost, and scrap cost, all in whole rupees.
- `fact_stage_times` — 1,244 rows, one per order and stage, keyed by the pair (`order_id`, `stage`). It carries planned and actual minutes.
- `fact_defects` — 445 rows, one per clean defect-cause row, keyed by `defect_id`. It carries the order, the cause, and the units affected.

The six marts are the tables the dashboard reads: `mart_cycle_time_by_stage` (4 rows), `mart_throughput_by_month` (6 rows), `mart_defect_by_line` (3 rows), `mart_defect_by_product` (6 rows), `mart_defect_by_cause` (5 rows), and `mart_quality_cost_by_month` (6 rows). Each mart is also exported to `outputs/` as a CSV with the same name.

Keys are declared as primary keys in the gold layer. There are no declared foreign keys. The relationships are held by the build order and proven by the tests: every fact order joins to a product, every order has its stage rows, and every order date exists in `dim_date`.

## 7. Transformation & analysis logic

### The silver guards

A row that fails any guard is rejected. It is never silently fixed, and the raw files are never changed.

`silver_orders` keeps an order only when all of these hold: the product code exists in the product master; units produced is above 0; no unit count is negative; good plus defective equals produced; and rework plus scrap equals defective. This rejects ORD-9991, ORD-9992, and ORD-9993.

`silver_stage_times` keeps a stage row only when it is not an exact duplicate of an earlier row, planned and actual minutes are both above 0, and its order is a clean order. The first copy of a duplicate is kept. This rejects the 2 duplicates, the 2 bad-minutes rows, and the 12 stage rows of the 3 rejected orders.

`silver_defects` keeps a defect row only when its order is a clean order, units affected is above 0, and the order's cause rows add up to exactly its defective units. An order whose cause rows do not add up loses its whole cause split, because the split cannot be trusted. This rejects the 3 defect rows of the rejected orders and both cause rows of ORD-9994.

### The money rules

The economics are stated plainly, in the SQL comments, the README, the workbook Method sheet, and the report:

- Defect cost = defective units × unit cost. This is the value of the defective output.
- Rework cost = rework units × 40% of unit cost, rounded to whole rupees per order. The 40% is the plant's stated rework rate for labour and materials to fix a unit. It is not a measured cost.
- Scrap cost = scrap units × full unit cost.
- Quality cost = rework cost + scrap cost.

### Cycle time and the bottleneck

Cycle time per stage is actual minutes divided by units produced. The mart averages it as total actual minutes divided by total units for that stage, and does the same for planned minutes. Variance is actual divided by planned, minus 1, as a percentage. Share of total time is the stage's actual minutes divided by all actual stage minutes.

The p90 is the 90th percentile of per-order minutes per unit at that stage, with linear interpolation. Nine in ten orders take under the p90 time. SQLite has no percentile function, so `src/build_pipeline.py` computes the p90 in Python and rounds it to 2 decimals in the mart.

The bottleneck is the stage with the highest average actual minutes per unit. On the sample that is Printing. The report and workbook find it by sorting the mart, so the name follows the data.

### Throughput and defect rate

Throughput is units produced divided by work days. A work day is a day with at least one clean order. The mart groups orders by month and counts distinct order dates as work days. Units per day and orders per day follow from that. The plant target is 2,000 units per work day.

Defect rate is defective units divided by units produced, as a percentage. The plant target is 2.00%. The line, product, and overall rates all use the same formula on their own totals. They are never averages of per-order rates.

Defect causes are grouped from `fact_defects`. Share is the cause's units divided by all clean cause units. Cause cost is units affected × the unit cost of the order's product, summed per cause.

### The saving estimate

The saving is the bottleneck's excess minutes, actual minus planned, divided by 60 to get hours, times the stated blended labour and machine rate of PKR 2,500 per hour. On the sample: 171,900 excess minutes is 2,865.0 hours, and 2,865.0 × 2,500 is PKR 7,162,500 over 6 months, or PKR 1,193,750 per month. The report also states the freed time as about 75,305 extra units at Printing's planned rate.

Two assumptions sit inside that number, and both are written next to it wherever it appears. The PKR 2,500 rate is a stated assumption, not a measured cost. And the saving assumes freed time converts 1 to 1 into productive capacity. In the workbook the rate is an input cell, so changing it recalculates the saving.

The report makes one more comparison. At the 2.00% defect target the plant would have made about 4,497 fewer defective units, worth about PKR 85,399 of defect cost. That figure spreads the defect cost evenly over defective units. It is an estimate, and the report words it as one.

### The three recommendations

The report ends with 3 recommendations. Their names and numbers are computed from the data: fix the bottleneck stage first, fix the worst line before the other lines, and attack the top defect cause, starting with the worst product. The action wording, such as checking changeover steps or spending maintenance money first on that line, is fixed template text. The data says where the problem is. It does not prove which floor action fixes it, and section 12 says so.

## 8. Outputs

**Workbook** (`outputs/ops_efficiency_SAMPLE.xlsx`, built locally, 8 sheets):

- *Dashboard* — row counts for bronze, silver, fact, and dimension tables; data-quality tests passed, run, and pass rate as a formula; raw rows rejected; the headline numbers as live formulas pointing at the detail sheets; the targets and the hourly rate; and the saving estimate as live formulas. The counts and test numbers are values written at build time. The headline numbers, pass rate, and saving are formulas.
- *Cycle time by stage* — one row per stage, slowest first: orders, planned and actual minutes, total units, average planned and actual minutes per unit as formulas, p90, variance as a formula, and share of total time as a formula. The TOTAL row sums with SUM formulas.
- *Throughput by month* — one row per month: work days, orders, units produced, units good, units per work day as a formula, orders per work day as a formula, and units per day against the 2,000 target as a formula.
- *Defects by line* — one row per line, worst defect rate first: orders, units, defective units, defect rate as a formula, defect cost, rework units and cost, scrap units and cost, and quality cost as a formula.
- *Defects by product* — the same columns, one row per product, worst defect rate first.
- *Defect causes* — one row per cause, most units first: defect rows, units affected, share as a formula, and cost.
- *Quality cost by month* — one row per month: defective units, defect cost, rework units and cost, scrap units and cost, and quality cost as a formula.
- *Method* — every definition, the stated rates and targets, the planted-defect breakdown recomputed from the raw files, and the re-run commands.

**Report PDF** (`outputs/ops_efficiency_report_SAMPLE.pdf`, built locally, 2 pages). Page 1: the business question, headline numbers, cycle time by stage, throughput by month, and what the numbers say. Page 2: defects by line, quality cost by month, defects found and fixed, method and stated assumptions, 3 recommendations, and how to re-run. The last line states that the plant is fictional and the data is SAMPLE.

**Charts** (built locally). `cycle_time_by_stage.png` shows planned and actual minutes per unit side by side for each stage, with the variance labelled. `throughput_by_month.png` shows units per work day by month with the 2,000 target as a dashed line.

**Data-quality report** (`outputs/dq_report.md`, in this repo). The 16 test results in a table, every planted defect with its file line number and its fix, the bronze to silver to gold reconciliation, and a short list of what the tests prove.

**Test results** (`outputs/test_results.json`, in this repo). The same 16 results in machine-readable form: total, passed, and one entry per test with violations and expected count.

**Mart CSVs** (in this repo). The six marts as CSV files in `outputs/`, exported by the pipeline: cycle time by stage, throughput by month, defect by line, defect by product, defect by cause, and quality cost by month.

**Fact CSVs** (in this repo). The three fact tables as CSV files in `data/processed/`: `fact_orders.csv` (311 rows), `fact_stage_times.csv` (1,244 rows), and `fact_defects.csv` (445 rows).

**Warehouse** (`data/processed/ops_efficiency.db`, built locally, never committed). The full bronze, silver, and gold layers, ready for a client to query.

**Package note** (`PACKAGE-NOTE.md`, in this repo). The service offer behind the sample: what the client gets, the three price tiers, what is not included, and the proof numbers from this sample.

## 9. Data-quality checks

There are two layers of checks. The 16 SQL tests prove the warehouse is clean and reconciled. The 385 checks in `src/checks.py` prove the warehouse, workbook, report, charts, and stated figures all agree with an independent recompute from the raw files.

**The 16 SQL tests** live in `sql/tests/`, one file each. Each test returns its violating rows. `src/run_tests.py` compares the row count with the expected count and writes `outputs/test_results.json`. All 16 pass on the sample.

The bronze tests, t01 to t06, prove the planted defects are found exactly: 2 duplicate stage rows, 2 rows with minutes at or below 0, 1 unknown product, 1 bad good-plus-defective sum, 1 bad rework-plus-scrap sum, and 1 defect-cause mismatch. If a defect were missed, or a clean row flagged, the count would move and the test would fail.

The silver tests, t07 to t11, prove the cleaning worked: no unknown product, both reconciliation sums hold on every order, no duplicate stage rows, all minutes above 0 with every stage row on a clean order. Test t11 has one expected row: ORD-9994, whose cause rows were rejected as a whole, so its 35 defective units have no cause split in silver. That exception is documented in the test file itself.

The gold tests, t12 to t16, prove the star schema holds together: one fact row per clean order with no null keys, exactly 4 stage rows per order, fact totals equal to silver totals with defect cost equal to defective units times unit cost, `dim_date` covering all 181 days with no gaps and every order date present, and rework plus scrap equal to defective with rework cost exactly 40% of unit cost times rework units on every order.

**The 385 checks** in `src/checks.py` run in 23 groups. In short, they prove:

- Every expected file exists, including all 16 test files and the three processed fact CSVs.
- Raw row counts are 314, 1,260, 450, and 6, and the planted defects recomputed from the raw files are exactly 2, 2, 1, 1, 1, and 1.
- Silver rejection counts are 3 orders, 16 stage rows, and 5 defect rows, for 24 rejected rows in total.
- Fact, dimension, and mart row counts match, and the grains hold: one row per order, per order and stage, per defect row, per stage, per month, per line, per product, and per cause.
- Totals recomputed from the raw CSVs in plain Python, independent of the SQL, match the warehouse: units, defect rate, all four money totals, work days, and throughput.
- Each mart reconciles row by row against the recompute: per stage including p90, variance, and share; per month; per line; per product; per cause; and quality cost per month.
- The saving estimate reconciles: 171,900 excess minutes, 2,865.0 hours, PKR 7,162,500 at PKR 2,500 per hour.
- `dim_date` covers 181 days with no gaps.
- The test results file says 16 of 16 passing, and the mart CSVs in `outputs/` match the warehouse.
- Both charts exist and are real PNG files.
- The workbook has all 8 sheets, its TOTAL rows are SUM formulas, and after a LibreOffice recalculation every Dashboard headline matches the recompute with zero error values.
- The report PDF is exactly 2 pages.
- The `.gitignore` keeps the database out of the repo.
- The figures stated in the README, the data-quality report, and the package note match the verified numbers.
- The report and workbook builders hardcode no sample names: words like the bottleneck stage, the worst line, and the top cause must not appear in their source, so those names provably come from the data.

I ran the full suite on this copy and on a clean copy rebuilt from the repo files. Both runs pass 385 of 385 checks, and the 16 SQL tests pass 16 of 16 in both.

## 10. How to run / reproduce

From a fresh clone, in 5 steps. Python 3.12 is the version the pinned requirements were verified on. LibreOffice is needed for the workbook recalculation checks in step 5, and `pdfinfo` from poppler-utils is used to count the report pages.

1. Install the pinned packages:

   ```bash
   pip install -r requirements.txt
   ```

2. Rebuild the SAMPLE files. On a real client file, skip this command and instead put the client's four CSV exports in `data/raw/` under the same file names, with the same columns, including the client's product list in `products_SAMPLE.csv`:

   ```bash
   python3 src/generate_data.py
   ```

3. Build the warehouse and run the data-quality tests. Expect 16 of 16 tests passing:

   ```bash
   python3 src/build_pipeline.py
   python3 src/run_tests.py
   ```

4. Build the charts, the workbook, and the report. Expect the report to print that the PDF is 2 pages:

   ```bash
   python3 src/build_chart.py
   python3 src/build_workbook.py
   python3 src/build_report.py
   ```

5. Verify everything. Expect 385 of 385 checks passing:

   ```bash
   python3 src/checks.py
   ```

One warning on step 2. `src/generate_data.py` overwrites the four files in `data/raw/`. Never run it after putting a client's real exports there. It would replace the client's files with the sample.

## 11. Results

All results below are the SAMPLE plant, Ravi Packaging Pvt Ltd, January to June 2026. They prove the method. They are not findings about any real plant.

**The plant in one line.** 311 clean orders on 136 work days produced 276,567 units: 266,539 good and 10,028 defective. The defect rate is 3.63% against the 2.00% target. Defect cost is PKR 190,448. Rework cost is PKR 45,684 on 5,997 units, scrap cost is PKR 76,230 on 4,031 units, and quality cost is PKR 121,914.

**Cycle time by stage** (minutes per unit):

| Stage | Orders | Planned min | Actual min | Planned | Actual | p90 | Variance |
|---|---|---|---|---|---|---|---|
| Printing | 311 | 631,326 | 803,226 | 2.28 | 2.90 | 3.82 | +27.23% |
| Packing | 311 | 331,882 | 343,132 | 1.20 | 1.24 | 1.32 | +3.39% |
| Cutting | 311 | 248,909 | 256,211 | 0.90 | 0.93 | 0.98 | +2.93% |
| Dispatch | 311 | 165,941 | 161,387 | 0.60 | 0.58 | 0.62 | −2.74% |
| **TOTAL** | **311** | **1,378,058** | **1,563,956** | **4.98** | **5.65** | — | **+13.49%** |

Printing is the bottleneck by a wide margin. It takes 2.90 minutes per unit against 2.28 planned, it is 51.36% of all stage time, and 9 in 10 orders take under 3.82 minutes per unit there. Dispatch is the only stage beating plan. Bringing Printing to plan frees 171,900 minutes, which is 2,865.0 hours, worth PKR 7,162,500 at the stated PKR 2,500 per hour, or about 75,305 extra units at Printing's planned rate.

**Throughput by month** (units per work day, target 2,000):

| Month | Work days | Orders | Units produced | Units / day | vs target |
|---|---|---|---|---|---|
| 2026-01 | 24 | 42 | 39,953 | 1,664.71 | −335.29 |
| 2026-02 | 19 | 45 | 40,989 | 2,157.32 | +157.32 |
| 2026-03 | 21 | 50 | 36,074 | 1,717.81 | −282.19 |
| 2026-04 | 25 | 54 | 49,874 | 1,994.96 | −5.04 |
| 2026-05 | 22 | 58 | 50,268 | 2,284.91 | +284.91 |
| 2026-06 | 25 | 62 | 59,409 | 2,376.36 | +376.36 |
| **TOTAL** | **136** | **311** | **276,567** | **2,033.58** | **+33.58** |

Throughput rose 42.75% from January to June. June is the best month and January the weakest by units per day. The plant beats the 2,000 target overall, but only 3 of the 6 months beat it on their own. The average hides the weak months, which is why the report shows the month table and not only the average. February's high units per day comes with only 19 work days, as section 4 explains.

**Defects by line:**

| Line | Orders | Units | Defective | Defect rate | Defect cost | Quality cost |
|---|---|---|---|---|---|---|
| LINE-B | 109 | 96,654 | 4,607 | 4.77% | PKR 88,109 | PKR 56,448 |
| LINE-C | 110 | 96,050 | 3,032 | 3.16% | PKR 59,677 | PKR 37,951 |
| LINE-A | 92 | 83,863 | 2,389 | 2.85% | PKR 42,662 | PKR 27,515 |
| **TOTAL** | **311** | **276,567** | **10,028** | **3.63%** | **PKR 190,448** | **PKR 121,914** |

Every line misses the 2.00% target. Line B carries 46.30% of the quality cost on about a third of the orders. In the sample that is because Line B was generated with older machines. On a real file, the same table tells the owner which line to look at first.

**Defects by product.** Blister pack tray is the worst product at 5.26% defective (1,552 of 29,484 units, PKR 21,629 quality cost). Flexible pouch (250 g) is next at 4.50%, then Printed carton (500 ml) at 4.35%. Printed label roll is the best at 2.37%. The most quality cost sits on Corrugated box (medium), PKR 36,951, because its unit cost of PKR 42 is the highest. Worst rate and worst money are not the same product, and the workbook shows both.

**Defect causes:**

| Cause | Defect rows | Units affected | Share | Cost |
|---|---|---|---|---|
| Misprint | 165 | 3,797 | 38.00% | PKR 72,299 |
| Seal failure | 94 | 2,058 | 20.59% | PKR 38,383 |
| Cut misalignment | 66 | 1,640 | 16.41% | PKR 29,157 |
| Wrong label | 62 | 1,339 | 13.40% | PKR 25,464 |
| Material damage | 58 | 1,159 | 11.60% | PKR 24,515 |
| **TOTAL** | **445** | **9,993** | **100.00%** | **PKR 189,818** |

The cause total is 9,993 units, not 10,028. ORD-9994's 35 defective units have no trusted cause split, because its cause rows were rejected. Misprint alone is 38.00% of all defective units with a trusted cause.

**Quality cost by month** runs from PKR 15,732 in January to PKR 24,866 in May, with June at PKR 21,982. The monthly defect cost runs from PKR 24,589 in January to PKR 38,602 in May. The full month table is in the workbook and in `outputs/mart_quality_cost_by_month.csv`.

**The 3 recommendations** the report makes from these numbers are: fix Printing first, because it is half the plant's time and 27.23% over plan; fix Line B before the other lines, because it runs at 4.77% defects and carries PKR 56,448 of the quality cost; and attack Misprint, the biggest single cause at 38.00% of defects, starting with the worst product, Blister pack tray.

## 12. Limitations & honest notes

- **The client and the data are fictional.** Ravi Packaging Pvt Ltd does not exist. The bottleneck, the weak line, and the rising throughput were built into the sample generator. The results prove the method finds them. They say nothing about any real plant or market.
- **The saving is an estimate with stated assumptions.** PKR 2,500 per hour is a stated blended rate, not a measured cost. The saving assumes freed bottleneck time converts 1 to 1 into productive capacity. A real plant may not sell the extra units, and another stage may become the next bottleneck.
- **Rework at 40% of unit cost is a stated rate.** So is scrap at 100%. A client with measured rework costs should replace the 40% in `sql/gold_facts.sql` and in the workbook and report scripts, where the rate is repeated.
- **Targets and rates are written into the scripts.** The 2.00% defect target, the 2,000 units per day target, the PKR 2,500 hourly rate, and the 40% rework rate appear in the workbook builder, the report builder, the chart builder, and the checks. Changing the rate cell in the workbook recalculates the saving, but the label next to it still says PKR 2,500 per hour. The defect and throughput target cells on the Dashboard are shown for reading. The detail-sheet formulas use the target written into the builder, not those cells.
- **The plant name is written into the titles.** The workbook Dashboard title and the report title say Ravi Packaging Pvt Ltd. The bottleneck, worst line, worst product, top cause, and period are computed from the data. The name is not. A client delivery needs the name changed in the two builder scripts.
- **The tests and checks are fitted to this sample.** The expected violation counts in `src/run_tests.py`, the exactly-4-stages test t13, the 181-days test t15, and the figures in `src/checks.py` all describe this sample. The pipeline itself reads lines, stages, months, and products from the data. But a client file with a different period, a different number of stages, or no planted defects would fail some tests and checks until their expected values are updated. The report also states the check count, 385, as fixed text.
- **Cause totals do not cover every defective unit.** When an order's cause rows do not add up, the whole split is rejected. On the sample that leaves 35 of 10,028 defective units with no cause. The cause shares are shares of the 9,993 trusted units.
- **Throughput counts only days with orders.** A work day is a day with at least one clean order. A plant that ran a day with no orders recorded would look faster than it was. February's 19 work days show how much this definition moves a month.
- **Some bad rows are not guarded.** The silver guards do not check the order date format, do not compare units ordered with units produced, and accept any line id. A defect row for an order that does not exist is dropped without a report line. Two stage rows for the same order and stage with different minutes both pass silver, and the gold primary key then stops the build. The same applies to a duplicated order id or product code. The build fails loudly in those cases. It does not clean them.
- **No foreign keys are declared.** Gold primary keys are declared. Relationships between facts and dimensions are proven by tests, not enforced by the database.
- **The recommendations name where, not how.** The data proves which stage, line, product, and cause carry the problem. The suggested floor actions in the report are template wording. This project does not do a time-and-motion study, and it does not talk to plant staff.
- **It is a re-run pack, not a live dashboard.** Next month's files mean running the build again. Nothing updates itself, and nothing connects to plant software.
- **One README figure is wrong.** The README defect-cause table states Seal failure cost as PKR 38,385. The warehouse, the mart CSV, and my recompute all say PKR 38,383, and the README table total of PKR 189,818 matches the correct figure. This document uses PKR 38,383. I have not changed the README in this pass.

## 13. File structure

Files marked "in this repo" are committed to GitHub. Files marked "built locally" are produced by the scripts and are not committed. The database is kept out by `.gitignore`. The workbook, PDF, and chart images are binary deliverables that rebuild from the scripts.

```text
README.md                  Project overview, method, headline tables,
                           reproduce steps (in this repo)
DOCUMENTATION.md           This document (in this repo)
PACKAGE-NOTE.md            Service offer: tiers, scope, proof numbers
                           (in this repo)
LICENSE                    Copyright notice, all rights reserved
                           (in this repo)
requirements.txt           Pinned openpyxl, reportlab, matplotlib
                           (in this repo)
.gitignore                 Keeps *.db, the recalc scratch folder,
                           and __pycache__ out of the repo
                           (in this repo)

data/
  README.md                Data dictionary, planted defects,
                           known quirks (in this repo)
  raw/
    orders_SAMPLE.csv      314 order rows (in this repo)
    stage_times_SAMPLE.csv 1,260 stage rows (in this repo)
    defects_SAMPLE.csv     450 defect-cause rows (in this repo)
    products_SAMPLE.csv    6 products (in this repo)
  processed/
    fact_orders.csv        311 clean orders with money columns
                           (in this repo)
    fact_stage_times.csv   1,244 clean stage rows (in this repo)
    fact_defects.csv       445 clean defect rows (in this repo)
    ops_efficiency.db      SQLite warehouse (built locally)

sql/
  schema.sql               Bronze tables and gold star-schema DDL
  silver_orders.sql        Clean orders and their guards
  silver_stage_times.sql   Clean stage rows and their guards
  silver_defects.sql       Clean defect rows and their guards
  gold_dimensions.sql      dim_product, dim_line, dim_stage
  gold_facts.sql           fact_orders, fact_stage_times,
                           fact_defects, with the money rules
  gold_marts.sql           The six dashboard marts
  tests/                   16 data-quality tests, t01 to t16
                           (all SQL in this repo)

src/
  generate_data.py         Makes the SAMPLE files, seed 20261122
  build_pipeline.py        Bronze to silver to gold, exports CSVs
  run_tests.py             Runs the 16 tests, writes test results
  build_chart.py           Builds the 2 charts
  build_workbook.py        Builds the 8-sheet workbook
  build_report.py          Builds the 2-page PDF and dq_report.md
  checks.py                385 verification checks
                           (all scripts in this repo)

outputs/
  ops_efficiency_SAMPLE.xlsx        8-sheet workbook (built locally)
  ops_efficiency_report_SAMPLE.pdf  2-page report (built locally)
  cycle_time_by_stage.png           Stage chart (built locally)
  throughput_by_month.png           Throughput chart (built locally)
  dq_report.md                      Data-quality report
                                    (in this repo)
  test_results.json                 16 test results (in this repo)
  mart_cycle_time_by_stage.csv      4 rows (in this repo)
  mart_throughput_by_month.csv      6 rows (in this repo)
  mart_defect_by_line.csv           3 rows (in this repo)
  mart_defect_by_product.csv        6 rows (in this repo)
  mart_defect_by_cause.csv          5 rows (in this repo)
  mart_quality_cost_by_month.csv    6 rows (in this repo)
```

I am Muhammad Hashir. I built this project to show one thing clearly: a plant's own order and stage files, cleaned in the open and checked three ways, can name the bottleneck, the weak line, and the top defect cause, and put a rupee figure on each. The sample plant is fictional. The method is ready for a real plant's files.
