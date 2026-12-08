# Minimal CPU reproduction for the BTF invariance audit

This directory is self-contained. It contains no point clouds, no GT point labels, no scorer, no NumPy, and no GPU code. It reproduces the three central checks from saved scalar records:

1. the four-rule matrix on 96 scans from 12 classes, including **19/336** strict within-class pair reversals for the dimension-temperature rule;
2. the threshold calibration at q95 and q99, including **19** class-specific q95 defect crossings and **0** pooled q95 defect crossings, with **2** normal scans moving from false alarm to no alarm under the pooled q95 rule; and
3. the distance-scale sweep, whose reversal count rises from at most one below `c=0.03` to a peak of **57** near `c=126` and falls back to **13** at `c=1000`.

## Contents

| Path | Role |
|---|---|
| `inputs/fixture_96_distances.csv` | 96 scans, columns `class,file,s,r1,r2` |
| `inputs/object_scores_603.csv` | 603 scan files, columns `class,file,S_raw,S_r33` |
| `reproduce.py` | pure-stdlib recomputation and assertion entry point |
| `scale_sweep.py` | pure-stdlib distance-scale sweep, writes `outputs/scale_sweep.csv` |
| `make_figure_2.py` | renders Figure 2 from the sweep table (needs matplotlib) |
| `holdout_transfer.py` | 1,000 held-out splits for Table 3 and Figure 3, writes `outputs/holdout_transfer.csv` and `.json` |
| `make_figure_3.py` | renders Figure 3 from the held-out table (needs matplotlib) |
| `outputs/scale_sweep.csv` | 61-point sweep, columns `c,total,normal_defect,normal_normal,defect_defect,mean_ratio,min_gap` |
| `outputs/Figure_2_scale_sweep.pdf` | vector figure used in the manuscript |
| `outputs/holdout_transfer.csv` | per-draw counts for both threshold policies |
| `outputs/Figure_3_holdout.pdf` | vector figure used in the manuscript |
| `expected_results.json` | recorded values extracted from the frozen analysis records |
| `README.md` | this file |

## Command

From any directory:

```bash
python3 /path/to/repro/reproduce.py
python3 /path/to/repro/holdout_transfer.py    # rewrites outputs/holdout_transfer.csv and .json
```

The script reads its inputs relative to its own location, so the working directory does not matter. Exit code 0 and `PASS: all recorded values match` indicate success.

## Expected output

```json
{
  "fixture_scans": 96,
  "within_class_pairs": 336,
  "dimension_temperature_reversals": 19,
  "q95_class_specific_defect_crossings": 19,
  "q95_pooled_defect_crossings": 0,
  "q95_pooled_normal_crossings": 2,
  "scale_sweep_peak_total": 57,
  "scale_sweep_peak_normal_defect": 33,
  "holdout_q95_class_new_misses_median": 15.0,
  "holdout_q95_pooled_new_misses_median": 0.0
}
PASS: all recorded values match
```

## What is recomputed

- Object score: `S(T) = s * (1 - 1 / sum_j exp((r_j - s) / T))`, with the two included neighbours in `r1,r2`.
- Four rules: maximum nearest-neighbour distance; fixed temperature `T=sqrt(3)`; dimension temperature (`T=sqrt(3)` raw, `T=sqrt(33)` embedded); constant scale control (`S(sqrt3)/sqrt(3)` versus `S(sqrt3)/sqrt(33)`).
- Strict reversal: one arm's score difference exceeds `1e-12` and the other falls below `-1e-12`.
- Thresholds: nearest-rank quantile. Class-specific q95/q99 uses each class's raw normal scores; pooled q95/q99 uses one threshold from all raw normal scores. The same numeric threshold is applied to both arms without recalibration.
- Distance-scale sweep: every saved distance is multiplied by `c` over 61 log-spaced values from `1e-3` to `1e3`, and the strict reversal count is recomputed at each. Because the rule depends on the distances only through `(r_j - s)/T`, this is equivalent to sweeping the temperature. The sweep also records the smallest absolute pair gap, to show that the zero counts at both ends are not tie artefacts (`min_gap` stays above `2e-9`, three orders above the tie tolerance).
- Held-out transfer: within each class the 302 normal scan files are shuffled and split in half; the first half estimates the threshold and the second half plus all 301 defect files form the evaluation set. Defects never enter estimation. Both a class-specific and a pooled q95 threshold are applied unchanged to the raw and 33D arms over 1,000 draws with seed 20261207. `reproduce.py` asserts the recorded medians (15 class-specific, 0 pooled) and the 5th–95th percentile bounds; the per-draw table is `outputs/holdout_transfer.csv`.

## Label policy

`object_scores_603.csv` contains no label column. The script derives the post hoc normal/defect distinction only from the filename suffix (`_good`), and only for counting threshold crossings. Filename labels are not used in the four-rule matrix, in score computation, or in threshold selection. The 603 units are de-variant scan files, not 603 independent physical items.

## Input provenance

| Source record | SHA-256 |
|---|---|
| `FIXTURE_ALL12.json` | `a9f7f9824d91abac2b3f43e66c50f50efd06eb05a56c1f168ee08ce1e4357db7` |
| `OBJECT_MECHANISM_603.csv` | `632cb77c299068bfd32463c220ba3dcfc7f36285d007dfc6229a8afc27b3a874` |
| `OBJECT_RULE_MATRIX_20261122.json` | `21c8725a2cf121a7711e5d352a9c18ee1df3b1dd6f588edaace22f62efa784bd` |
| `POOLED_VS_CLASS_THRESHOLD.json` | `531c91f737bc93e1f5ce8bdf2594dca0e71b154455d1f2d9d36d13e290f7d1b4` |

`expected_results.json` stores the recorded values and the same source hashes.

## Scope

This is a replay from saved scalar distances. It does not rerun the scorer or the point-cloud pipeline. End-to-end reproduction from point clouds requires the original Real3D-AD data and the audited BTF baseline environment. Status tag: `ADAPTER_RESULT_NOT_OFFICIAL_SCORE` for object results; `LABEL_FREE_FIXTURE_NOT_OFFICIAL_SCORE` for the 96-scan fixture; `DESCRIPTIVE_IN_SAMPLE_NOT_DEPLOYMENT_CALIBRATION` for threshold results.
