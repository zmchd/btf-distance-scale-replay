
import argparse
from collections import defaultdict, Counter
from itertools import combinations
import csv
import json
from math import exp, fsum, isclose, sqrt
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
GRID = (0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0)
T3, T33 = sqrt(3), sqrt(33)

def load_rows(path):
    groups = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            groups[r["category"]].append({
                "split": r["split"], "label": r["label"], "s": float(r["s"]),
                "r": (float(r["r1"]), float(r["r2"])),
            })
    return dict(groups)

def score(s, distances, temperature, factor):
    # Divide the scaled output by factor. This preserves strict order and
    # gives the tie tolerance the same units across the scale sweep.
    gaps = [(d - s) * factor / temperature for d in distances]
    peak = max(gaps)
    return s * (1 - exp(-peak) / fsum(exp(g - peak) for g in gaps))

def evaluate(groups, scales, tol, keep_by_class=False):
    totals = Counter()
    by_class = {}
    for cat, scans in groups.items():
        factor = scales[cat]
        scored = [(r["label"], score(r["s"], r["r"], T3, factor),
                   score(r["s"], r["r"], T33, factor)) for r in scans]
        rs = Counter(dict(all_pairs=0, normal_defect_pairs=0, reversals=0,
                          normal_defect_reversals=0, normal_to_defect_order=0,
                          defect_to_normal_order=0))
        for (la, a3, a33), (lb, b3, b33) in combinations(scored, 2):
            rs["all_pairs"] += 1
            cross = la != lb
            rs["normal_defect_pairs"] += cross
            d3, d33 = a3-b3, a33-b33
            if (d3 > tol and d33 < -tol) or (d3 < -tol and d33 > tol):
                rs["reversals"] += 1
                if cross:
                    rs["normal_defect_reversals"] += 1
                    improved = (d33 > 0) == (la == "defect")
                    key = "normal_to_defect_order" if improved else "defect_to_normal_order"
                    rs[key] += 1
        totals.update(rs)
        if keep_by_class:
            by_class[cat] = dict(rs)
    return {"total": dict(totals), "by_class": by_class} if keep_by_class else dict(totals)

def position(group):
    s3 = [score(r["s"], r["r"], T3, 1) for r in group]
    s33 = [score(r["s"], r["r"], T33, 1) for r in group]
    return {
        "n": len(group),
        "q": median(r["r"][0] - r["s"] for r in group) / T3,
        "relative_mean_score_pct": 100 * (fsum(s33) / fsum(s3) - 1),
    }

def matches(observed, expected):
    if isinstance(expected, dict):
        return observed.keys() == expected.keys() and all(matches(observed[k], v) for k,v in expected.items())
    if isinstance(expected, list):
        return len(observed) == len(expected) and all(matches(a,b) for a,b in zip(observed,expected))
    if isinstance(expected, float):
        return isclose(observed, expected, rel_tol=1e-12, abs_tol=1e-14)
    return observed == expected

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-expected", action="store_true")
    args = parser.parse_args()
    sources = {name: load_rows(HERE / f"{name}_tuples.csv") for name in ("mvtec", "real3d")}
    result = {}
    for name, groups in sources.items():
        cat_pos = {cls: position(g) for cls, g in groups.items()}
        overall = position([row for g in groups.values() for row in g])
        native = evaluate(groups, dict.fromkeys(groups, 1), 1e-12, keep_by_class=True)
        scaled = evaluate(groups, dict.fromkeys(groups, 1000), 1e-12, keep_by_class=True)
        q_curve = []
        for q in GRID:
            scales = {cls: q / info["q"] for cls, info in cat_pos.items()}
            q_curve.append({"q": q, **evaluate(groups, scales, 1e-12)})
        native_tol = evaluate(groups, dict.fromkeys(groups, 1), 1e-15)
        raw_gap_ranges = [q["q"] for q in cat_pos.values()]
        result[name] = {
            "split_counts": dict(Counter(f'{row["split"]}/{row["label"]}' 
                                         for group in groups.values() for row in group)),
            "positions": cat_pos, "overall": overall, 
            "native": native, "native_1e-15": native_tol,
            "uniform_1000": scaled, "q_after_uniform_1000": [1000*min(raw_gap_ranges),
                                                               1000*max(raw_gap_ranges)],
            "curve": q_curve,
        }
    expected_path = HERE / "expected_cross_source.json"
    if args.write_expected:
        with expected_path.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    else:
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        if not matches(result, expected):
            raise SystemExit("FAIL: archived cross-source summary differs")
        print("PASS: archived cross-source replay matches all recorded values")
    for name, data in result.items():
        print(name, data["split_counts"], "native", data["native"]["total"],
              "native tol=1e-15", data["native_1e-15"],
              "uniform x1000", data["uniform_1000"]["total"],
              "q=0.1", data["curve"][6])

if __name__ == "__main__":
    main()
