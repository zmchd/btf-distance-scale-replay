#!/usr/bin/env python3
"""Held-out threshold-transfer check for the audited object rule.

The in-sample analysis in the main text estimates a threshold and evaluates it
on the same normal scans.  This script separates the two roles.

Protocol, fixed before running:
  * within each class, the normal scan files are shuffled and split 50/50;
  * the first half estimates the 95th-percentile threshold (nearest rank);
  * the second half and every defect scan of the class form the evaluation set;
  * defect scans never enter threshold estimation;
  * the same numeric threshold is applied to the 3-D and 33-D arms;
  * the split is repeated 1,000 times with a fixed seed.

Two policies are compared on identical splits: a class-specific threshold and a
single pooled threshold estimated from all normal scans in the first halves.

Standard library only.  Reads inputs/object_scores_603.csv.
"""
import csv
import json
import math
import os
import random
import statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "inputs")
OUTPUTS = os.path.join(HERE, "outputs")

SEED = 20261207
DRAWS = 1000
QUANTILES = (0.95, 0.99)


def is_normal(filename):
    stem = filename.rsplit(".", 1)[0]
    parts = stem.split("_")
    return len(parts) > 1 and parts[1] == "good"


def load():
    rows = []
    with open(os.path.join(INPUTS, "object_scores_603.csv"), newline="") as f:
        for row in csv.DictReader(f):
            rows.append({
                "class": row["class"],
                "file": row["file"],
                "S_raw": float(row["S_raw"]),
                "S_r33": float(row["S_r33"]),
                "normal": is_normal(row["file"]),
            })
    return rows


def nearest_rank(values, q):
    ordered = sorted(values)
    k = max(1, math.ceil(q * len(ordered)))
    return ordered[k - 1]


def tally(evaluation, threshold_of_class, pooled_threshold, q_name, policy):
    out = {
        "q": q_name,
        "policy": policy,
        "new_misses": 0,
        "recovered": 0,
        "false_alarms_removed": 0,
        "new_false_alarms": 0,
        "raw_tp": 0,
        "r33_tp": 0,
        "defect_scans": 0,
        "normal_scans": 0,
    }
    for row in evaluation:
        t = threshold_of_class[row["class"]] if policy == "class" else pooled_threshold
        before = row["S_raw"] > t
        after = row["S_r33"] > t
        if row["normal"]:
            out["normal_scans"] += 1
            out["false_alarms_removed"] += int(before and not after)
            out["new_false_alarms"] += int((not before) and after)
        else:
            out["defect_scans"] += 1
            out["raw_tp"] += int(before)
            out["r33_tp"] += int(after)
            out["new_misses"] += int(before and not after)
            out["recovered"] += int((not before) and after)
    return out


def summarize(values):
    ordered = sorted(values)
    n = len(ordered)

    def pct(p):
        return ordered[min(n - 1, int(round(p * (n - 1))))]

    return {
        "median": statistics.median(ordered),
        "p05": pct(0.05),
        "p95": pct(0.95),
        "min": ordered[0],
        "max": ordered[-1],
        "mean": round(sum(ordered) / n, 3),
        "share_zero": round(sum(1 for v in ordered if v == 0) / n, 4),
    }


def compute(draws=DRAWS, seed=SEED):
    rows = load()
    by_class = defaultdict(list)
    for row in rows:
        by_class[row["class"]].append(row)

    n_normal = sum(1 for r in rows if r["normal"])
    n_defect = len(rows) - n_normal

    rng = random.Random(seed)
    draws_out = []
    for _ in range(draws):
        estimate, evaluation = [], []
        for cls in sorted(by_class):
            group = by_class[cls]
            normals = [r for r in group if r["normal"]]
            defects = [r for r in group if not r["normal"]]
            rng.shuffle(normals)
            half = len(normals) // 2
            estimate.extend(normals[:half])
            evaluation.extend(normals[half:])
            evaluation.extend(defects)
        thresholds = {}
        for q in QUANTILES:
            by_class_est = defaultdict(list)
            for r in estimate:
                by_class_est[r["class"]].append(r["S_raw"])
            class_thresholds = {c: nearest_rank(v, q) for c, v in by_class_est.items()}
            pooled_threshold = nearest_rank([r["S_raw"] for r in estimate], q)
            for policy, th, pooled in (("class", class_thresholds, pooled_threshold),
                                       ("pooled", None, pooled_threshold)):
                record = tally(evaluation, th, pooled, f"q{int(q * 100)}", policy)
                record["evaluation_normal"] = sum(1 for r in evaluation if r["normal"])
                record["evaluation_defect"] = sum(1 for r in evaluation if not r["normal"])
                draws_out.append(record)

    keys = ("new_misses", "false_alarms_removed", "new_false_alarms", "recovered")
    summary = {}
    for q in QUANTILES:
        qn = f"q{int(q * 100)}"
        for policy in ("class", "pooled"):
            subset = [d for d in draws_out if d["q"] == qn and d["policy"] == policy]
            summary[f"{qn}_{policy}"] = {
                k: summarize([d[k] for d in subset]) for k in keys
            }
            summary[f"{qn}_{policy}"]["defect_scans_median"] = statistics.median(
                d["defect_scans"] for d in subset)
            summary[f"{qn}_{policy}"]["normal_scans_median"] = statistics.median(
                d["normal_scans"] for d in subset)
            summary[f"{qn}_{policy}"]["raw_tp_median"] = statistics.median(
                d["raw_tp"] for d in subset)
            summary[f"{qn}_{policy}"]["r33_tp_median"] = statistics.median(
                d["r33_tp"] for d in subset)

    for q in QUANTILES:
        qn = f"q{int(q * 100)}"
        cls = [d for d in draws_out if d["q"] == qn and d["policy"] == "class"]
        pooled = [d for d in draws_out if d["q"] == qn and d["policy"] == "pooled"]
        diffs = [a["new_misses"] - b["new_misses"] for a, b in zip(cls, pooled)]
        summary[f"{qn}_paired"] = {
            "median_difference_class_minus_pooled": statistics.median(diffs),
            "share_class_higher": round(sum(1 for d in diffs if d > 0) / len(diffs), 4),
            "share_equal": round(sum(1 for d in diffs if d == 0) / len(diffs), 4),
        }

    summary["protocol"] = {
        "seed": seed,
        "draws": draws,
        "split": "normal scans split 50/50 within each class; defects never in estimation",
        "total_scans": len(rows),
        "total_normal": n_normal,
        "total_defect": n_defect,
        "classes": len(by_class),
        "threshold_rule": "nearest rank on raw 3-D normal scores",
    }

    return summary, draws_out


def main():
    summary, draws_out = compute()
    os.makedirs(OUTPUTS, exist_ok=True)
    with open(os.path.join(OUTPUTS, "holdout_transfer.json"), "w") as f:
        json.dump(summary, f, indent=2)
    fields = ["q", "policy", "new_misses", "recovered", "false_alarms_removed",
              "new_false_alarms", "raw_tp", "r33_tp", "defect_scans", "normal_scans"]
    with open(os.path.join(OUTPUTS, "holdout_transfer.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(draws_out)

    for q in QUANTILES:
        qn = f"q{int(q * 100)}"
        for policy in ("class", "pooled"):
            s = summary[f"{qn}_{policy}"]
            m = s["new_misses"]
            r = s["false_alarms_removed"]
            print(f"{qn} {policy:6s} misses median {m['median']:>4} "
                  f"[{m['p05']}-{m['p95']}] range {m['min']}-{m['max']} "
                  f"zero {m['share_zero'] * 100:5.1f}% | FA removed median {r['median']} "
                  f"[{r['p05']}-{r['p95']}]")
        p = summary[f"{qn}_paired"]
        print(f"      paired: class>pooled in {p['share_class_higher'] * 100:.1f}% of draws, "
              f"median difference {p['median_difference_class_minus_pooled']}")
    print("written outputs/holdout_transfer.json and .csv")


if __name__ == "__main__":
    main()

