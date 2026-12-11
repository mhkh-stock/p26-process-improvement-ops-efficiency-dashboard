# P26 — Data-quality report (Ravi Packaging Pvt Ltd, SAMPLE)

**Tests: 16/16 passing.** Each test file returns its violating rows; the count must equal the planted-defect count (bronze tests) or 0 (silver/gold tests). Full per-test results: `outputs/test_results.json`.

## Test results

| Test | Result | Violations | Expected |
|---|---|---|---|
| `t01_bronze_duplicate_stage_rows.sql` | PASS | 2 | 2 |
| `t02_bronze_nonpositive_actual_minutes.sql` | PASS | 2 | 2 |
| `t03_bronze_unknown_product.sql` | PASS | 1 | 1 |
| `t04_bronze_bad_good_defective_sum.sql` | PASS | 1 | 1 |
| `t05_bronze_bad_rework_scrap_sum.sql` | PASS | 1 | 1 |
| `t06_bronze_defect_rows_mismatch.sql` | PASS | 1 | 1 |
| `t07_silver_no_unknown_product.sql` | PASS | 0 | 0 |
| `t08_silver_reconciliation_sums.sql` | PASS | 0 | 0 |
| `t09_silver_no_duplicate_stage_rows.sql` | PASS | 0 | 0 |
| `t10_silver_stage_times_valid.sql` | PASS | 0 | 0 |
| `t11_silver_defects_sum_match.sql` | PASS | 1 | 1 |
| `t12_fact_orders_grain.sql` | PASS | 0 | 0 |
| `t13_fact_stage_times_complete.sql` | PASS | 0 | 0 |
| `t14_fact_totals_reconcile.sql` | PASS | 0 | 0 |
| `t15_dim_date_coverage.sql` | PASS | 0 | 0 |
| `t16_fact_quality_cost_reconciles.sql` | PASS | 0 | 0 |

## Planted defects — found exactly (8 defects, 24 rows rejected)

File line numbers count from the top of the CSV file (header is line 1). Rejecting a bad order also rejects its stage rows and defect rows, which is why 8 defects remove 24 rows. The raw files are never changed.

### Exact duplicate stage rows (2)

- Stage file lines 102 &amp; 1242 are the same row (ORD-0026, Cutting, planned 1058 min, actual 1068 min). Silver keeps line 102.
- Stage file lines 502 &amp; 1243 are the same row (ORD-0126, Cutting, planned 343 min, actual 368 min). Silver keeps line 502.

### Minutes &le; 0 (2)

- Stage file line 1244 (ORD-0051, Cutting, planned 454 min, actual 0 min). A stage cannot take zero or negative minutes.
- Stage file line 1245 (ORD-0076, Cutting, planned 549 min, actual -15 min). A stage cannot take zero or negative minutes.

### Unknown product (1)

- Orders file line 312 (ORD-9991, product PKG-99). The code does not exist in the product master, so no unit cost exists for it. The order, its 4 stage rows and its defect row are rejected.

### good + defective &ne; produced (1)

- Orders file line 313 (ORD-9992: produced 590, good 560 + defective 20 = 580). The order, its 4 stage rows and its defect row are rejected.

### rework + scrap &ne; defective (1)

- Orders file line 314 (ORD-9993: defective 35, rework 15 + scrap 10 = 25). The order, its 4 stage rows and its defect row are rejected.

### Defect-cause rows do not add up (1)

- Orders file line 315 (ORD-9994: 35 defective units, but the defect-cause rows add to 40). The order itself is kept (its own sums are fine) but both cause rows are rejected — the split cannot be trusted.

## Reconciliation (bronze → silver → gold)

- Clean orders (silver = gold fact_orders): 311 of 314 raw orders (3 rejected)
- Clean stage rows: 1,244 of 1,260 raw rows (16 rejected: 2 duplicates, 2 bad minutes, 12 from the 3 rejected orders)
- Clean defect rows: 445 of 450 raw rows (5 rejected: 3 from the rejected orders, 2 from ORD-9994)
- Units produced (clean): 276,567 (266,539 good + 10,028 defective)
- Defect rate: 3.63% (target 2.00%)
- Throughput: 2,033.58 units per work day (target 2,000), +42.75% January 2026 to June 2026
- Worst line: Line B — 4.77% defect rate, quality cost PKR 56,448
- Top defect cause: Misprint — 3,797 units (38.00% of defects, PKR 72,299)
- Defect cost: PKR 190,448 · rework cost: PKR 45,684 · scrap cost: PKR 76,230 · quality cost: PKR 121,914
- Bottleneck: Printing — 2.90 min/unit actual vs 2.28 planned (27.23% over plan), 51.36% of all stage time, 171,900 excess minutes = PKR 7,162,500 at PKR 2,500/hour

## What the tests prove

- Bronze counts are exactly the planted defects (2 / 2 / 1 / 1 / 1 / 1).
- Silver holds no duplicates, no minutes &le; 0, no unknown products, and every order passes both reconciliation sums.
- Gold fact_orders has one row per silver order, every order has exactly 4 stage rows, and its totals equal silver's.
- dim_date covers all 181 days, 2026-01-01 to 2026-06-30, with no gaps.
- Rework + scrap = defective on every order, and rework cost is exactly 40% of unit cost x rework units.
