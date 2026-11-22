# P26 — Package Note (Fiverr-ready)

**Gig title:** I will build you a process improvement dashboard that finds your bottleneck and prices it in rupees

**What the client gets:** an ops-efficiency dashboard built from
their own order and stage files — cycle time by production stage
with the bottleneck named in numbers (average + p90 vs plan),
throughput by month against their target, defect rates by line and
product with the money attached (defect cost, rework cost, scrap
cost), the top defect causes ranked, a costed estimate of what
fixing the bottleneck is worth (excess hours × their labour +
machine rate, assumption stated plainly), 16 data-quality tests
that catch duplicates, impossible minutes, unknown products and
rows that do not add up, a reconciliation report proving the money
agrees from raw files to warehouse to workbook, a live Excel
dashboard workbook (every total a formula), two charts, and a
2-page report they can hand to the plant owner. Delivered as a
GitHub repo they can re-run on next month's files themselves.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on demo data for a fictional packing plant — the skill and
the method are real, the client history is not faked. The saving
estimate uses the plant's stated blended labour + machine rate
(PKR 2,500/hour in the sample) and assumes freed time converts 1:1
to productive capacity; on a real file the client gives their own
rate and the workbook recalculates.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | The dashboard on up to 4 source files (orders, stage times, defects, products): cycle time by stage + throughput by month, the 16 data-quality tests with a pass/fail report, the live Excel workbook with formulas |
| Standard | $65 | 4 days | Everything in Basic + defect rates by line and product with rework/scrap/quality cost in PKR, the top defect causes ranked, the bottleneck saving estimate with the assumption stated, the 2-page report PDF, the reconciliation proof (raw → warehouse → workbook to the rupee) |
| Premium | $140 | 6 days | Everything in Standard + up to 6 source files (extra files: a second line, a second plant, or a shift file), target-vs-actual tracking on every metric (cycle time, defect rate, throughput), the 2 charts, a second dashboard run on their next month's files to prove it re-runs, a 1-page owner guide (how to add a product, a line, a stage — and how to re-run the build), 1 revision round |

**What's NOT included:** running their plant or talking to their
staff (they send their own order and stage exports — quoted
separately if they need the exports pulled from their software);
changing their prices or unit costs (this service shows them what
their own files say — the costs use the unit costs they give);
a live dashboard that updates itself (this service is a warehouse +
a workbook they re-run — a live dashboard is a different gig);
time-and-motion study on the shop floor (this service works from
their files — a floor study is quoted separately); cleaning years
of back-files (quoted separately by file count).

**Delivery time note:** counts from the day the client uploads
their 4 CSV exports (same columns as the sample), not from order
placement.

**Proof this service works:** this repo's SAMPLE — Ravi Packaging
Pvt Ltd (fictional Lahore packing plant), 311 orders over 6 months,
276,567 units produced, defect rate 3.63% against a 2.00% target,
defect cost PKR 190,448, quality cost PKR 121,914 (rework PKR
45,684 + scrap PKR 76,230), throughput 2,033.58 units per work day
against a 2,000 target (up 42.75% January to June), bottleneck
Printing at 2.90 minutes per unit against 2.28 planned (+27.23%,
51.36% of all stage time), saving if Printing ran to plan
PKR 7,162,500 over 6 months, worst line Line B at 4.77% defects,
top cause Misprint at 38.00% of defects, 8 planted defects found
exactly (24 raw rows rejected), 16/16 data-quality tests passing,
100+ automated checks passing including a LibreOffice recalculation
of the workbook with zero error values and a verified 2-page report
PDF, and 3 recommendations the owner can act on — fix Printing,
fix Line B, attack Misprint.
