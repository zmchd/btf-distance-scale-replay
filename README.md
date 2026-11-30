# Distance Scale and Rank Reversals in a 3D Anomaly Scorer — replay package

Online Resource 2 of the manuscript *Distance Scale and Rank Reversals in a 3D Anomaly Scorer*, submitted to **Journal of Intelligent Manufacturing**.

Haodong Chen, Zaiwang Sun, Zeqi Song, Junsi Zhang, Zhenjie Yang (corresponding author, 784607618@qq.com)

College of Mechanical and Electrical Engineering, Yunnan Agricultural University, Kunming 650201, Yunnan, China

## What is in here

Everything needed to recompute the reported ranking and threshold comparisons from archived scalar records. No point clouds, no ground-truth labels, no scorer weights and no GPU code are included; the repository starts from the distances and object scores that the manuscript analyses.

| Path | Role |
|---|---|
| `supplementary/SUPPLEMENT_S1_per_class_metrics.csv` | Per-class Object AUROC and AP (Table S1 of Online Resource 1) |
| `supplementary/SUPPLEMENT_S2_fixture_scores.csv` | 96-scan fixture scores and distances (Tables S2, S3) |
| `supplementary/SUPPLEMENT_S3_reversal_pairs.csv` | Reversed pairs under the four rules (Table S3) |
| `supplementary/SUPPLEMENT_S4_threshold_calibration.csv` | q95/q99 calibration outcomes (Table S4) |
| `supplementary/SUPPLEMENT_S5_selection_sensitivity.csv` | Selection sensitivity (Table S5) |
| `repro/inputs/fixture_96_distances.csv` | 96 scans, 12 classes, columns `class,file,s,r1,r2` |
| `repro/inputs/object_scores_603.csv` | 603 Real3D-AD scan files, columns `class,file,S_raw,S_r33` |
| `repro/reproduce.py` | Recomputes Table 1 (four-rule matrix, 19/336 reversals) and Table 2 (threshold transfer) |
| `repro/scale_sweep.py` | Recomputes the distance-scale sweep behind Fig. 2, writes `repro/outputs/scale_sweep.csv` |
| `repro/make_figure_2.py` | Redraws Fig. 2 from the sweep table (needs matplotlib) |
| `repro/expected_results.json` | Recorded values used as assertions |
| `repro/cross_source/` | Replay for Table 3 and Fig. 4: archived distance tuples, split and object labels, adapter observations, `replay_cross_source.py`, `make_figure_4.py` |
| `repro/independent_check/` | Section 4.7 report, result and provenance record |

## Requirements

Python 3.8 or newer. The replay scripts use the standard library only; `make_figure_2.py` and `make_figure_4.py` additionally need matplotlib. No NumPy, no scikit-learn, no GPU.

## How to run

```
python repro/reproduce.py
python repro/scale_sweep.py
python repro/cross_source/replay_cross_source.py
```

Scripts read their inputs relative to their own location, so the working directory does not matter. Exit code 0 with `PASS: all recorded values match` means the archived values reproduce exactly. Expected output for `reproduce.py`:

```
fixture_scans                        96
within_class_pairs                  336
dimension_temperature_reversals      19
q95_class_specific_defect_crossings  19
q95_pooled_defect_crossings           0
q95_pooled_normal_crossings           2
scale_sweep_peak_total               57
scale_sweep_peak_normal_defect       33
```

## Where the records come from

The 3D data are public benchmarks: Real3D-AD (https://github.com/M-3LAB/Real3D-AD) and MVTec 3D-AD (https://www.mvtec.com/research-teaching/datasets/mvtec-3d-ad, CC BY-NC-SA 4.0; the subset used here was obtained from the OpenDataLab MVTEC_3D-AD mirror on ModelScope). The CSVs here are derived scalar records, not redistributed benchmark data.

## Licence

Code (`*.py`) is released under the MIT licence, see `LICENSE`. The derived tables (`*.csv`, `*.json`) are released under CC BY 4.0.

## Citation

If you use these records, please cite the manuscript; a `CITATION.cff` is included so that GitHub renders a citation block.
