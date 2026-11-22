"""Build the two charts for P26 from the warehouse (never typed numbers).

  outputs/cycle_time_by_stage.png — planned vs actual minutes per unit
      by stage, with the variance % labelled (Printing is the bottleneck)
  outputs/throughput_by_month.png — units per work day by month with the
      2,000 units/day plant target as a dashed line

Usage:  python3 src/build_chart.py
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "ops_efficiency.db"
OUT = ROOT / "outputs"

NAVY = "#1F4E79"
BLUE = "#2E75B6"
ORANGE = "#ED7D31"
GREY = "#7F7F7F"
TARGET_UNITS_PER_DAY = 2000


def main():
    conn = sqlite3.connect(DB)
    stages = conn.execute(
        """SELECT stage, avg_planned_min_per_unit, avg_actual_min_per_unit,
                  variance_pct FROM mart_cycle_time_by_stage
           ORDER BY avg_actual_min_per_unit DESC""").fetchall()
    months = conn.execute(
        """SELECT month, units_per_day FROM mart_throughput_by_month
           ORDER BY month""").fetchall()
    conn.close()

    # ---------- chart 1: cycle time by stage ----------
    names = [s[0] for s in stages]
    planned = [s[1] for s in stages]
    actual = [s[2] for s in stages]
    var = [s[3] for s in stages]
    x = range(len(names))
    fig, ax = plt.subplots(figsize=(8, 4.2))
    w = 0.36
    ax.bar([i - w / 2 for i in x], planned, w, label="Planned (min/unit)",
           color=BLUE)
    ax.bar([i + w / 2 for i in x], actual, w, label="Actual (min/unit)",
           color=ORANGE)
    for i, (a, v) in enumerate(zip(actual, var)):
        ax.text(i + w / 2, a + 0.08, f"{a:.2f}\n({v:+.1f}%)",
                ha="center", va="bottom", fontsize=9)
    for i, p in enumerate(planned):
        ax.text(i - w / 2, p + 0.08, f"{p:.2f}", ha="center", va="bottom",
                fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels(names)
    ax.set_ylabel("Minutes per unit")
    ax.set_title("Cycle time by stage — actual vs planned (min per unit)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "cycle_time_by_stage.png", dpi=150)
    plt.close(fig)

    # ---------- chart 2: throughput by month ----------
    labels = [m[0] for m in months]
    upd = [m[1] for m in months]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bars = ax.bar(labels, upd, color=NAVY)
    for b, v in zip(bars, upd):
        ax.text(b.get_x() + b.get_width() / 2, v + 40, f"{v:,.0f}",
                ha="center", va="bottom", fontsize=9)
    ax.axhline(TARGET_UNITS_PER_DAY, color=ORANGE, linestyle="--",
               label=f"Plant target: {TARGET_UNITS_PER_DAY:,} units/day")
    ax.set_ylabel("Units per work day")
    ax.set_title("Throughput — units per work day by month")
    ax.legend(frameon=False)
    ax.set_ylim(0, max(upd) * 1.18)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "throughput_by_month.png", dpi=150)
    plt.close(fig)
    print("wrote outputs/cycle_time_by_stage.png")
    print("wrote outputs/throughput_by_month.png")


if __name__ == "__main__":
    main()
