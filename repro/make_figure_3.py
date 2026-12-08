#!/usr/bin/env python3
"""Figure 3: held-out threshold transfer over 1,000 splits."""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs")

rows = list(csv.DictReader(open(os.path.join(OUT, "holdout_transfer.csv"))))
q = [r for r in rows if r["q"] == "q95"]
series = {
    "Class-specific q95": [int(r["new_misses"]) for r in q if r["policy"] == "class"],
    "Pooled q95": [int(r["new_misses"]) for r in q if r["policy"] == "pooled"],
}
fa = {
    "Class-specific q95": [int(r["false_alarms_removed"]) for r in q if r["policy"] == "class"],
    "Pooled q95": [int(r["false_alarms_removed"]) for r in q if r["policy"] == "pooled"],
}
colors = {"Class-specific q95": "#2f7f7a", "Pooled q95": "#7b3f45"}


def ecdf(values, xs):
    n = len(values)
    return [sum(1 for v in values if v <= x) / n for x in xs]


fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.1))

for ax, data, label, limit in ((axes[0], series, "New misses per draw", 28),
                              (axes[1], fa, "False alarms removed per draw", 17)):
    xs = list(range(limit))
    for name, values in data.items():
        ax.step(xs, ecdf(values, xs), where="post", color=colors[name],
                linewidth=2.0, label=name)
    ax.set_xlabel(label, fontsize=8.5)
    ax.set_ylabel("Fraction of draws", fontsize=8.5)
    ax.set_ylim(0, 1.02)
    ax.set_xlim(-0.5, limit - 0.5)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, alpha=0.25, linewidth=0.6)
    ax.set_axisbelow(True)

axes[0].annotate("median 15", xy=(15, 0.5), xytext=(17.2, 0.30), fontsize=7.5,
                 arrowprops=dict(arrowstyle="->", linewidth=0.7, color="#444444"))
axes[0].annotate("median 0", xy=(0, 0.646), xytext=(2.4, 0.86), fontsize=7.5,
                 arrowprops=dict(arrowstyle="->", linewidth=0.7, color="#444444"))
axes[0].set_title("A", loc="left", fontsize=9, fontweight="bold")
axes[1].set_title("B", loc="left", fontsize=9, fontweight="bold")
axes[0].legend(fontsize=7.0, frameon=False, loc="lower right")

fig.tight_layout()
fig.savefig(os.path.join(OUT, "Figure_3_holdout.png"), dpi=300)
fig.savefig(os.path.join(OUT, "Figure_3_holdout.pdf"))
print("saved Figure_3_holdout.png/pdf", os.path.getsize(
    os.path.join(OUT, "Figure_3_holdout.png")))


