# Cross-source scalar replay

Run python replay_cross_source.py. It uses the Python standard library and checks the counts, per-category scale summaries, and sensitivity curves against expected_cross_source.json.

Inputs contain archived distance tuples and object labels without scan identifiers. The Real3D-AD fixture labels were associated by filename after label-free sampling. The MVTec subset retains validation and test split identifiers, with labels derived from directory groups. The adapter observations document the recorded matched-temperature, nearest-reference, and point-retention checks. The scalar replay does not run the point-cloud adapter.

The replay divides scaled scores by the input multiplier before tie classification. The native tolerance cross-check compares 1e-12 with 1e-15. The common-grid calculation selects a separate multiplier per category. The uniform 1,000-fold calculation uses a single multiplier for all MVTec categories.

Run python make_figure_5.py with ReportLab to regenerate Fig. 5 of the manuscript as a vector PDF from the replay summary.

