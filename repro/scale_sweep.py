#!/usr/bin/env python3
"""Distance-scale sweep for the audited object rule.

The rule depends on the saved distances only through the dimensionless
ratio (r_j - s) / T.  Multiplying every distance by c is therefore
identical to dividing T by c, so the within-class reversal count is a
function of the distance scale and not of the dataset as such.

Standard library only.  Reads the archived 96-scan tuple table and writes
a sweep table.  Labels are read from the filename and are used only to
split pairs by type after scoring.
"""
import csv
import itertools
import math
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "inputs")
OUTPUTS = os.path.join(HERE, "outputs")
T3, T33 = math.sqrt(3.0), math.sqrt(33.0)
TOL = 1e-12

# 61 log-spaced points covering six orders of magnitude, plus the anchors
# quoted in the manuscript.  The grid is fixed so the table is reproducible.
GRID = [10.0 ** (-3.0 + 6.0 * i / 60.0) for i in range(61)]
ANCHORS = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 1000.0]


def load_fixture(path=None):
    path = path or os.path.join(INPUTS, "fixture_96_distances.csv")
    rows = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            stem = row["file"].rsplit(".", 1)[0]
            normal = stem.split("_")[1] == "good"
            rows.append({
                "class": row["class"],
                "file": row["file"],
                "normal": normal,
                "s": float(row["s"]),
                "r": [float(row["r1"]), float(row["r2"])],
            })
    return rows


def object_score(s, r, temperature):
    return s * (1.0 - 1.0 / sum(math.exp((rj - s) / temperature) for rj in r))


def pair_type(a, b):
    if a == b:
        return "normal_normal" if a else "defect_defect"
    return "normal_defect"


def evaluate(rows, c):
    """Score both arms at scale c and count strict within-class reversals."""
    scored = []
    for row in rows:
        s = c * row["s"]
        r = [c * x for x in row["r"]]
        scored.append({
            "class": row["class"],
            "normal": row["normal"],
            "a": object_score(s, r, T3),
            "b": object_score(s, r, T33),
        })
    by_class = defaultdict(list)
    for row in scored:
        by_class[row["class"]].append(row)

    counts = Counter()
    min_gap = float("inf")
    for group in by_class.values():
        for x, y in itertools.combinations(group, 2):
            d_raw, d_emb = x["a"] - y["a"], x["b"] - y["b"]
            min_gap = min(min_gap, abs(d_raw), abs(d_emb))
            if (d_raw > TOL and d_emb < -TOL) or (d_raw < -TOL and d_emb > TOL):
                counts[pair_type(x["normal"], y["normal"])] += 1
    ratios = [row["b"] / row["a"] for row in scored]
    return {
        "c": c,
        "total": sum(counts.values()),
        "normal_defect": counts["normal_defect"],
        "normal_normal": counts["normal_normal"],
        "defect_defect": counts["defect_defect"],
        "mean_ratio": sum(ratios) / len(ratios),
        "min_gap": min_gap,
    }


def sweep(rows, grid=GRID):
    return [evaluate(rows, c) for c in grid]


def main():
    rows = load_fixture()
    os.makedirs(OUTPUTS, exist_ok=True)
    out = os.path.join(OUTPUTS, "scale_sweep.csv")
    result = sweep(rows)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(result[0].keys()))
        w.writeheader()
        w.writerows(result)

    peak = max(result, key=lambda r: r["total"])
    print(f"scans={len(rows)} grid={len(result)} points")
    print(f"peak total={peak['total']} normal-defect={peak['normal_defect']} at c={peak['c']:.4g}")
    print(f"operating point c=1 -> {evaluate(rows, 1.0)['total']} total, "
          f"{evaluate(rows, 1.0)['normal_defect']} normal-defect")
    print(f"min pair gap across grid = {min(r['min_gap'] for r in result):.3e} (TOL={TOL:g})")
    print(f"written: {out}")
    print()
    print(f"{'c':>8} {'total':>6} {'norm-def':>9} {'ratio':>8}")
    for c in ANCHORS:
        r = evaluate(rows, c)
        print(f"{c:>8g} {r['total']:>6} {r['normal_defect']:>9} {r['mean_ratio']:>8.5f}")


if __name__ == "__main__":
    main()
