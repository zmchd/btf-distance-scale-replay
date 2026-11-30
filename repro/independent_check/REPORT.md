# Independent Scoring-Rule Runtime Check: Amazon PatchCore

Date: 2026-11-23 (Asia/Shanghai)
Tag: `SYNTHETIC_TENSOR_RUNTIME_CHECK_OF_SCORING_RULE`
Status: rule-level runtime check on synthetic tensors. Not a dataset benchmark result.

## 1. Question

The manuscript's audited scorer changes object scores under an exact isometric
re-embedding because its aggregation temperature increases with the square root
of ambient dimension. Does an
independently implemented, distance-only object rule stay invariant under the
same intervention?

This check exercises the public Amazon Science PatchCore scoring path, not a
reimplementation of the audited BTF rule.

## 2. Code under test

Source: `https://github.com/amazon-science/patchcore-inspection` (main tarball,
SHA-256 `e8b7d47c795613121e76fd25cddf187ef1924d38c4c7799ba51dc7f769ccd152`).

| File | SHA-256 | Relevant line |
|---|---|---|
| `src/patchcore/common.py` | `e18e05d976f029ecad1fe786c270fdb8d6f2f1bf69d466f22f90704154e7fe7d` | 349: `anomaly_scores = np.mean(query_distances, axis=-1)` |
| `src/patchcore/patchcore.py` | `70cb638cd78692159e4a210424b37763558e8af8969109ef3d83765c351f3027` | 319: `x = torch.max(x, dim=-1).values` |

Thus the object rule is: for each patch, average the squared-L2 distances to its
`k` nearest reference vectors; then take the maximum over patches.

`faiss` is not installed in this environment. A numpy `IndexFlatL2` shim supplies
squared-L2 distances with float32 semantics so that `patchcore.common.FaissNN`
and `NearestNeighbourScorer` run unmodified. The shim is a backend substitute,
not part of the claim.

## 3. Design

- Reference bank: 2,048 vectors; queries: 256 scans x 8 patches = 2,048 vectors.
- Seeds: 5. `k` in {1, 3, 9}.
- Embedding: `Q in R^(33x3)` with `Q^T Q = I_3`; both bank and queries mapped by `x -> x Q^T`.
- Arms: 3-D vs 33-D.
- Primary statistic: maximum absolute difference between the two arms' object scores.
- Sensitivity control: divide squared distances by `d` in the PatchCore test path
  (`mean(dist / d)`). A pipeline that cannot detect this
  control would make the invariance result uninformative.
- Contrast: the audited BTF rule on the same synthetic Euclidean distances, with
  `T = sqrt(3)` vs `T = sqrt(33)`.

## 4. Results

### 4.1 Amazon PatchCore rule is invariant

| Statistic | Value |
|---|---:|
| Maximum absolute score difference, float64 rule | `1.07e-14` |
| Neighbour-index sets identical, float64 | 15/15 configurations |
| Maximum absolute score difference, float32 NumPy backend | `9.54e-6` |
| Maximum relative score difference, float32 NumPy backend | `6.81e-5` |
| Neighbour-index set mismatches, float32 | 2 of 30,720 queries (0.0065%) |

Object scores in the float32 runs range up to about 3.9. Two queries near distance ties have different neighbor sets. In float64 the rule is invariant to
`1.1e-14` and the neighbour sets are exact in every configuration.

### 4.2 Sensitivity control

Dividing the squared distances by `d` produces a ratio of `0.090903` to `0.090914`,
i.e. `1/11`, with minimum absolute change `0.478`. The harness therefore detects
dimension coupling when it is present.

### 4.3 BTF rule contrast on the same distances

On the same synthetic Euclidean distances, the audited rule lowers the object
score in all 1,280 scans. The ratio of object scores at `T = sqrt(33)` to those at `T = sqrt(3)` ranges from
`0.84473` to `0.99987`, consistent with the dataset-level direction.

## 5. Interpretation and boundary

Supported: the invariance outcome is rule-dependent. A public distance-only
object rule is invariant under the exact isometric embedding at numerical
precision, while the audited `sqrt(d)` rule is not, and the check is sensitive
enough to detect a dimension-coupled variant.

Not supported: an end-to-end cross-implementation or cross-dataset claim. This
check uses synthetic tensors, no images, no point clouds, no labels, no trained
backbone, and no dataset evaluation. It exercises the aggregation arithmetic,
not the full PatchCore pipeline. The BTF arm is a scalar replay on the same
synthetic distances, not a native run.

No GPU was used. No point-cloud payload or label was read.
