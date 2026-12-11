# Rebuilding the manuscript plots

For submission numbering, see [the current index](../../docs/SUBMISSION_INDEX.md). The entries below use historical figure numbers.

From the repository root, run `python tools/rebuild_existing_figures.py --output-dir rebuilt_figures`. The command draws the following 21 figures from numerical inputs without reading manuscript PNGs or operator files. For a subset, add e.g. `--figures 10 11 22`. The revision plots for Figures 9, 13, 19 and 20 have their own entry point, `tools/plot_replay.py`.

| Figure | Numerical source and plotted quantity |
|---|---|
| 1 | Rounded relative mount offsets in `virtual_plot_totals.json`, released azimuths and horizontal fields from `results.json`. The planar origin is the mount centroid and the offsets are rounded to 0.1 m. The body is schematic. |
| 2 | Public azimuths and horizontal fields. Shared bearings and single-camera sectors are computed on the circle. |
| 3 | `ext_results.json` provides the planar-range CDF, counts per 1° below 20 m and camera returns per native megapixel and per steradian. |
| 5 | Schematic of the numbered equations, scene estimator, audit and redesign steps. |
| 6 | Public azimuths and fields. Interval endpoints partition the circle for cumulative multiplicity; `results.json` supplies the camera shares. |
| 7 | `robust_results.json` contains 3,280 simulated ring records and studied-rig summary statistics. |
| 8 | For n = 4 through 12, w = 360(1 + ρ)/n and union share = 2ρ/(1 + ρ) for 0 ≤ ρ ≤ 1. The plotted native width is 1,920 pixels. |
| 10 | `directional_runs` stores the number of directional frusta on a half-degree grid across ±45° elevation, without individual frustum masks. Each row lists pairs of the first azimuth column and its count; the final run ends at column 720. Row zero is −45° and column zero is −180°. |
| 11 | Full-circle endpoint integration on the public calibration and an independent Gaussian yaw error per camera. The 20,000-draw simulations at 0.5°, 1° and 2° use seed 2041 and the draw order of `angular_check.json`; the script checks the three reported hole counts. Additional levels continue the same random stream. The lower and upper edges of the band are percentiles of the minimum share across simulated rigs. |
| 12 | `ext_results.json:sources_R2` gives accepted current coverage and total accepted coverage. Their difference is added geometry; the remaining image fraction is uncovered. |
| 14 | `ext_results.json:sources_R2` provides per-reason unknown fractions and SE(3) domains. `results.json:rig` supplies the field-averaged angular intervals. |
| 16 | The 21 case-level parallax and observed-coverage records and the saved pooled and per-camera fit coefficients in `ext_results.json`. |
| 21 | `ext_results.json` provides the frame sequence, left-rear 20-frame supplement and archived 95% moving-block intervals. |
| 22 | `pairwise_any_target_by_source` and `pairwise_strict_target_by_source` in `virtual_plot_totals.json` provide each source's fraction of the target-visible V returns. Array rows are targets; figure rows are sources. |
| 23 | Mean yield is averaged over all seven V targets after removing a source; the forward greedy curve selects the next source with the largest resulting mean. Both results are stored in `virtual_plot_totals.json`. |
| 24 | For each camera and planar range band, `range_counts_target_by_band` gives [target-visible returns, strict full-source hits, strict six-source hits]. Bands with fewer than 50 target-visible returns are omitted. |
| 25 | `respec_results.json` supplies the individual one-camera V yaw, focal and height sweeps. |
| 26 | `robust_results.json:cliff` supplies the per-camera V focal sweeps under four sampling tolerances. Each plotted value is an unweighted camera mean. |
| 27 | `relace_bounded.json` supplies the three locally searched layouts and their seven camera shares; `robust_results.json:relace` supplies the original shares. |
| 28 | `replay_screen.json:V` supplies the yaw, strict focal and height intervals and the mixed-policy verdict. The focal axis plots k − 1. |
| 29 | `joint_yaw_focal_V` contains the means over seven V targets for each of seven target yaws, six focal multipliers and two optical tolerances. Source poses stay fixed. |

With authorized access to the original workspace export, `python tools/derive_figure_inputs.py --private-root PATH --output virtual_plot_totals_recomputed.json` regenerates the aggregate inputs to Figures 1, 10, 22–24 and 29. These records contain neither original images nor single-return coordinates. Replay checks include the 2,269 camera-return observations in the 0–5 m band and the Table 10 percentages for the four other range bands, within their printed 0.1-point rounding. The zero-yaw, unit-focal cell of Figure 29 agrees with the default V mean in `replay_geometry.json`.
