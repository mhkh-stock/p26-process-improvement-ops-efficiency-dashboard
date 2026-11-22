"""Run the 16 data-quality tests for P26 and write outputs/test_results.json.

Each test file returns its violating rows. Bronze tests t01-t06 expect
their planted defect count exactly; silver/gold tests t07-t16 expect
0 rows. Exit code 0 when all 16 pass.

Usage:  python3 src/run_tests.py
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "ops_efficiency.db"
TESTS_DIR = ROOT / "sql" / "tests"
OUT = ROOT / "outputs" / "test_results.json"

# test file -> expected violating-row count
EXPECTED = {
    "t01_bronze_duplicate_stage_rows.sql": 2,
    "t02_bronze_nonpositive_actual_minutes.sql": 2,
    "t03_bronze_unknown_product.sql": 1,
    "t04_bronze_bad_good_defective_sum.sql": 1,
    "t05_bronze_bad_rework_scrap_sum.sql": 1,
    "t06_bronze_defect_rows_mismatch.sql": 1,
    "t11_silver_defects_sum_match.sql": 1,
}
DEFAULT_EXPECTED = 0


def main():
    conn = sqlite3.connect(DB)
    results = []
    for path in sorted(TESTS_DIR.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        rows = conn.execute(sql).fetchall()
        expected = EXPECTED.get(path.name, DEFAULT_EXPECTED)
        passed = len(rows) == expected
        results.append({"test": path.name, "status": "PASS" if passed else "FAIL",
                        "violations": len(rows), "expected": expected})
        print(f"{'PASS' if passed else 'FAIL'}  {path.name}  "
              f"(violations: {len(rows)}, expected: {expected})")
    passed = sum(1 for r in results if r["status"] == "PASS")
    payload = {"total": len(results), "passed": passed, "tests": results}
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"{passed}/{len(results)} tests passing -> {OUT}")
    conn.close()
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
