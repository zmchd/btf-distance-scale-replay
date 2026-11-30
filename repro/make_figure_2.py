#!/usr/bin/env python3
"""Render Figure 2 (distance-scale sweep) from the sweep table.

Reads outputs/scale_sweep.csv, which scale_sweep.py writes.  Kept separate
from the computation so that the reproduction path stays standard-library
only.
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "outputs", "scale_sweep.csv")
OUT_PDF = os.path.join(HERE, "outputs", "Figure_2_scale_sweep.pdf")
OUT_PNG = os.path.join(HERE, "outputs", "Figure_2_scale_sweep.png")

BLUE = "#1f4e79"
RED = "#a33b2e"
GREY = "#666666"
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 10,
    "axes.linewidth": 0.8,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "pdf.fonttype": 42,
})


def load():
    with open(TABLE, newline="") as f:
        return [{
            "c": float(r["c"]),
            "total": int(r["total"]),
            "nd": int(r["normal_defect"]),
            "ratio": float(r["mean_ratio"]),
        } for r in csv.DictReader(f)]


def main():
    rows = load()
    c = [r["c"] for r in rows]
    total = [r["total"] for r in rows]
    nd = [r["nd"] for r in rows]
    ratio = [r["ratio"] for r in rows]
    anchors = [0.001, 0.01, 0.1, 1.0, 10.0, 100.0, 1000.0]
    lookup = {round(r["c"], 6): r for r in rows}
    amap = [(a, lookup[round(a, 6)]) for a in anchors if round(a, 6) in lookup]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.1))

    ax1.plot(c, total, color=BLUE, lw=1.4, zorder=3)
    ax1.plot(c, nd, color=RED, lw=1.2, ls="--", zorder=3)
    ax1.plot([p["c"] for _, p in amap], [p["total"] for _, p in amap],
             "o", color=BLUE, ms=3.6, zorder=4)
    ax1.plot([p["c"] for _, p in amap], [p["nd"] for _, p in amap],
             "s", color=RED, ms=3.4, zorder=4)
    ax1.axvline(1.0, color=GREY, lw=0.8, ls=":", zorder=2)
    ax1.annotate("archived operating point", xy=(1.0, 19), xytext=(2.2, 43),
                 fontsize=8, color=GREY, ha="left", va="bottom",
                 arrowprops=dict(arrowstyle="-", lw=0.6, color=GREY,
                                 shrinkA=1, shrinkB=2))
    ax1.set_xscale("log")
    ax1.set_xlim(1e-3, 1e3)
    ax1.set_ylim(0, 62)
    ax1.set_xlabel("distance scale $c$")
    ax1.set_ylabel("within-class reversals")
    ax1.set_title("A", loc="left", fontweight="bold", fontsize=10)
    ax1.legend(["all pairs (336)", "normal\u2013defect pairs"],
               frameon=True, facecolor="white", edgecolor="none", framealpha=1.0,
               loc="lower right", handlelength=2.2,
               bbox_to_anchor=(1.0, 0.02))
    ax1.spines[["top", "right"]].set_visible(False)

    ax2.plot(c, ratio, color=BLUE, lw=1.4, zorder=3)
    ax2.axvline(1.0, color=GREY, lw=0.8, ls=":", zorder=2)
    ax2.set_xscale("log")
    ax2.set_xlim(1e-3, 1e3)
    ax2.set_ylim(0.83, 1.005)
    ax2.set_xlabel("distance scale $c$")
    ax2.set_ylabel("mean $S(\\sqrt{33})/S(\\sqrt{3})$")
    ax2.set_title("B", loc="left", fontweight="bold", fontsize=10)
    ax2.text(0.00115, 0.9770, "gaps $\\ll T$", fontsize=8, color=GREY, ha="left")
    ax2.text(950, 0.9770, "gaps $\\gg T$", fontsize=8, color=GREY, ha="right")
    ax2.spines[["top", "right"]].set_visible(False)

    fig.tight_layout(pad=0.4)
    fig.savefig(OUT_PDF)
    fig.savefig(OUT_PNG, dpi=300)
    print("written:", OUT_PDF)
    print("written:", OUT_PNG)


if __name__ == "__main__":
    main()
