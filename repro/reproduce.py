#!/usr/bin/env python3
"""Minimal CPU reproduction for the BTF invariance audit.

Inputs are two CSV tables only:
  inputs/fixture_96_distances.csv  (class, file, s, r1, r2)
  inputs/object_scores_603.csv     (class, file, S_raw, S_r33)

No point clouds, no GT point labels, no scorer, no NumPy, no GPU.
Run from any directory:
  python3 reproduce.py
Exit code 0 means every checked value matches expected_results.json.
"""
import csv
import itertools
import json
import math
import os
import sys
from collections import Counter, defaultdict

TOL = 1e-12
HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "inputs")
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import scale_sweep


def is_normal(filename):
    stem = filename.rsplit(".", 1)[0]
    parts = stem.split("_")
    return len(parts) > 1 and parts[1] == "good"


def object_score(s, r, temperature):
    return s * (1.0 - 1.0 / sum(math.exp((rj - s) / temperature) for rj in r))


def nearest_rank(values, q):
    ordered = sorted(values)
    k = max(1, math.ceil(q * len(ordered)))
    return ordered[k - 1]


def load_fixture():
    rows = []
    with open(os.path.join(INPUTS, "fixture_96_distances.csv"), newline="") as f:
        for row in csv.DictReader(f):
            rows.append({
                "class": row["class"],
                "file": row["file"],
                "s": float(row["s"]),
                "r": [float(row["r1"]), float(row["r2"])],
            })
    return rows


def load_scores():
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


def rule_pairs(fixture, rule):
    pairs = []
    for row in fixture:
        s, r = row["s"], row["r"]
        if rule == "max_nearest_neighbor":
            a = b = s
        elif rule == "fixed_temperature":
            a = b = object_score(s, r, math.sqrt(3.0))
        elif rule == "dimension_temperature":
            a = object_score(s, r, math.sqrt(3.0))
            b = object_score(s, r, math.sqrt(33.0))
        elif rule == "constant_scale_control":
            base = object_score(s, r, math.sqrt(3.0))
            a = base / math.sqrt(3.0)
            b = base / math.sqrt(33.0)
        else:
            raise ValueError(rule)
        pairs.append({"class": row["class"], "file": row["file"], "a": a, "b": b})
    return pairs


def count_order_changes(pairs):
    total = 0
    ambiguous = 0
    by_class = Counter()
    grouped = defaultdict(list)
    for pair in pairs:
        grouped[pair["class"]].append(pair)
    for cls, group in grouped.items():
        for x, y in itertools.combinations(group, 2):
            d_raw = x["a"] - y["a"]
            d_emb = x["b"] - y["b"]
            if (d_raw > TOL and d_emb < -TOL) or (d_raw < -TOL and d_emb > TOL):
                total += 1
                by_class[cls] += 1
            elif (abs(d_raw) <= TOL) != (abs(d_emb) <= TOL):
                ambiguous += 1
    return total, ambiguous, dict(by_class)


def score_change_counts(pairs):
    return {
        "decreases": sum(1 for p in pairs if p["b"] < p["a"] - TOL),
        "increases": sum(1 for p in pairs if p["b"] > p["a"] + TOL),
        "unchanged": sum(1 for p in pairs if abs(p["b"] - p["a"]) <= TOL),
    }


def operating_point(rows, threshold):
    normal = [r for r in rows if r["normal"]]
    defect = [r for r in rows if not r["normal"]]
    raw_n = [r["S_raw"] > threshold for r in normal]
    emb_n = [r["S_r33"] > threshold for r in normal]
    raw_d = [r["S_raw"] > threshold for r in defect]
    emb_d = [r["S_r33"] > threshold for r in defect]
    return {
        "n_normal": len(normal),
        "n_defect": len(defect),
        "defect_tp_raw": int(sum(raw_d)),
        "defect_tp_r33": int(sum(emb_d)),
        "defect_alarm_to_miss": int(sum(a and not b for a, b in zip(raw_d, emb_d))),
        "defect_miss_to_alarm": int(sum((not a) and b for a, b in zip(raw_d, emb_d))),
        "normal_false_alarm_to_no_alarm": int(sum(a and not b for a, b in zip(raw_n, emb_n))),
        "normal_no_alarm_to_false_alarm": int(sum((not a) and b for a, b in zip(raw_n, emb_n))),
        "raw_recall": (sum(raw_d) / len(raw_d)) if raw_d else 0.0,
        "r33_recall": (sum(emb_d) / len(emb_d)) if emb_d else 0.0,
    }


def calibrate(rows, q):
    by_class = defaultdict(list)
    for row in rows:
        by_class[row["class"]].append(row)

    class_points = {}
    for cls, group in by_class.items():
        threshold = nearest_rank([r["S_raw"] for r in group if r["normal"]], q)
        class_points[cls] = operating_point(group, threshold)
    class_specific = {
        "macro_recall_raw": sum(p["raw_recall"] for p in class_points.values()) / len(class_points),
        "macro_recall_r33": sum(p["r33_recall"] for p in class_points.values()) / len(class_points),
        "defect_tp_raw": sum(p["defect_tp_raw"] for p in class_points.values()),
        "defect_tp_r33": sum(p["defect_tp_r33"] for p in class_points.values()),
        "defect_alarm_to_miss": sum(p["defect_alarm_to_miss"] for p in class_points.values()),
        "defect_miss_to_alarm": sum(p["defect_miss_to_alarm"] for p in class_points.values()),
        "normal_false_alarm_to_no_alarm": sum(p["normal_false_alarm_to_no_alarm"] for p in class_points.values()),
        "normal_no_alarm_to_false_alarm": sum(p["normal_no_alarm_to_false_alarm"] for p in class_points.values()),
        "threshold_min": min(nearest_rank([r["S_raw"] for r in g if r["normal"]], q) for g in by_class.values()),
        "threshold_max": max(nearest_rank([r["S_raw"] for r in g if r["normal"]], q) for g in by_class.values()),
    }

    pooled_threshold = nearest_rank([r["S_raw"] for r in rows if r["normal"]], q)
    pooled_point = operating_point(rows, pooled_threshold)
    per_class_recall_raw = []
    per_class_recall_r33 = []
    for cls, group in by_class.items():
        point = operating_point(group, pooled_threshold)
        per_class_recall_raw.append(point["raw_recall"])
        per_class_recall_r33.append(point["r33_recall"])
    pooled = {
        "threshold": pooled_threshold,
        "macro_recall_raw": sum(per_class_recall_raw) / len(per_class_recall_raw),
        "macro_recall_r33": sum(per_class_recall_r33) / len(per_class_recall_r33),
        "defect_tp_raw": pooled_point["defect_tp_raw"],
        "defect_tp_r33": pooled_point["defect_tp_r33"],
        "defect_alarm_to_miss": pooled_point["defect_alarm_to_miss"],
        "defect_miss_to_alarm": pooled_point["defect_miss_to_alarm"],
        "normal_false_alarm_to_no_alarm": pooled_point["normal_false_alarm_to_no_alarm"],
        "normal_no_alarm_to_false_alarm": pooled_point["normal_no_alarm_to_false_alarm"],
    }
    return class_specific, pooled


def close(a, b, tol=1e-9):
    if isinstance(a, float) or isinstance(b, float):
        return abs(float(a) - float(b)) <= tol
    return a == b


def check(name, observed, expected, failures):
    if isinstance(expected, dict):
        for key, value in expected.items():
            if key in ("by_class",):
                continue
            if key not in observed:
                failures.append(f"{name}.{key}: missing")
                continue
            check(f"{name}.{key}", observed[key], value, failures)
        return
    if isinstance(expected, list):
        if observed != expected:
            failures.append(f"{name}: {observed!r} != {expected!r}")
        return
    if not close(observed, expected):
        failures.append(f"{name}: {observed!r} != {expected!r}")


def main():
    expected = json.load(open(os.path.join(HERE, "expected_results.json")))
    fixture = load_fixture()
    scores = load_scores()
    failures = []

    if len(fixture) != expected["fixture_scans"]:
        failures.append(f"fixture rows {len(fixture)} != {expected['fixture_scans']}")
    if len(scores) != expected["score_rows"]:
        failures.append(f"score rows {len(scores)} != {expected['score_rows']}")

    observed = {"rules": {}}
    for rule, recorded in expected["rules"].items():
        pairs = rule_pairs(fixture, rule)
        reversals, ambiguous, by_class = count_order_changes(pairs)
        observed["rules"][rule] = {
            "strict_reversals": reversals,
            "ambiguous_pairs": ambiguous,
            "by_class": by_class,
            **score_change_counts(pairs),
        }

    for q_name, q in (("q95", 0.95), ("q99", 0.99)):
        class_specific, pooled = calibrate(scores, q)
        observed[q_name] = {"class_specific": class_specific, "pooled": pooled}

    check("rules", observed["rules"], expected["rules"], failures)
    check("q95", observed["q95"], expected["q95"], failures)
    check("q99", observed["q99"], expected["q99"], failures)

    sweep_expected = expected.get("scale_sweep")
    sweep_grid = []
    if sweep_expected:
        sweep_rows = scale_sweep.load_fixture()
        sweep_grid = scale_sweep.sweep(sweep_rows)
        if len(sweep_grid) != sweep_expected["grid_points"]:
            failures.append(
                f"scale_sweep.grid_points: {len(sweep_grid)} != {sweep_expected['grid_points']}")
        for c_text, (want_total, want_nd) in sweep_expected["anchors"].items():
            got = scale_sweep.evaluate(sweep_rows, float(c_text))
            if got["total"] != want_total or got["normal_defect"] != want_nd:
                failures.append(
                    f"scale_sweep.c={c_text}: {got['total']}/{got['normal_defect']}"
                    f" != {want_total}/{want_nd}")
        peak = max(sweep_grid, key=lambda r: r["total"])
        if (peak["total"] != sweep_expected["peak"]["total"]
                or peak["normal_defect"] != sweep_expected["peak"]["normal_defect"]):
            failures.append(
                f"scale_sweep.peak: {peak['total']}/{peak['normal_defect']}"
                f" != {sweep_expected['peak']['total']}/{sweep_expected['peak']['normal_defect']}")
        min_gap = min(r["min_gap"] for r in sweep_grid)
        if min_gap < sweep_expected["min_pair_gap_floor"]:
            failures.append(f"scale_sweep.min_pair_gap: {min_gap:.3e} below floor")

    hold_expected = expected.get("holdout")
    holdout_summary = None
    if hold_expected:
        import holdout_transfer

        holdout_summary, _ = holdout_transfer.compute()
        mapping = {
            "q95_class_new_misses": ("q95_class", "new_misses"),
            "q95_pooled_new_misses": ("q95_pooled", "new_misses"),
            "q95_class_false_alarms_removed": ("q95_class", "false_alarms_removed"),
            "q95_pooled_false_alarms_removed": ("q95_pooled", "false_alarms_removed"),
        }
        for key, (group, stat_name) in mapping.items():
            for stat, want in hold_expected[key].items():
                got = holdout_summary[group][stat_name][stat]
                if not close(got, want):
                    failures.append(f"holdout.{key}.{stat}: {got!r} != {want!r}")
        for key, got in (("q95_class_raw_tp_median", holdout_summary["q95_class"]["raw_tp_median"]),
                         ("q95_pooled_raw_tp_median", holdout_summary["q95_pooled"]["raw_tp_median"]),
                         ("q95_paired_share_class_higher",
                          holdout_summary["q95_paired"]["share_class_higher"])):
            if not close(got, hold_expected[key]):
                failures.append(f"holdout.{key}: {got!r} != {hold_expected[key]!r}")

    groups = defaultdict(list)
    for row in fixture:
        groups[row["class"]].append(row)
    summary = {
        "fixture_scans": len(fixture),
        "within_class_pairs": sum(len(g) * (len(g) - 1) // 2 for g in groups.values()),
        "dimension_temperature_reversals": observed["rules"]["dimension_temperature"]["strict_reversals"],
        "q95_class_specific_defect_crossings": observed["q95"]["class_specific"]["defect_alarm_to_miss"],
        "q95_pooled_defect_crossings": observed["q95"]["pooled"]["defect_alarm_to_miss"],
        "q95_pooled_normal_crossings": observed["q95"]["pooled"]["normal_false_alarm_to_no_alarm"],
        "scale_sweep_peak_total": max(r["total"] for r in sweep_grid) if sweep_grid else None,
        "scale_sweep_peak_normal_defect": max(r["normal_defect"] for r in sweep_grid) if sweep_grid else None,
        "holdout_q95_class_new_misses_median": (
            holdout_summary["q95_class"]["new_misses"]["median"] if holdout_summary else None),
        "holdout_q95_pooled_new_misses_median": (
            holdout_summary["q95_pooled"]["new_misses"]["median"] if holdout_summary else None),
    }
    print(json.dumps(summary, indent=2))
    if failures:
        print("FAIL")
        for failure in failures:
            print(" -", failure)
        return 1
    print("PASS: all recorded values match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
