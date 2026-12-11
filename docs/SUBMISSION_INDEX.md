# WEVJ major revision: numbered displays

The tables contain the final displayed values and units. Use the underlying records and commands in the last column to audit the calculations. The published numerical graphics are exported from the final manuscript. Image-based fieldwork panels are identified separately. All paths are relative to the repository root.

## Tables

| Table | Displayed values | Inputs and calculation |
|---|---|---|
| 1 | [CSV](../submission/tables/table_1.csv) | data/rig_source.csv; tools/submission_tables.py (optical scales and counts); rigreuse/lacing.py (directional shares) |
| 2 | [CSV](../submission/tables/table_2.csv) | rigreuse/design_map.py and rigreuse/lacing.py (uniform-ring equations; pixel spacings are field averages) |
| 3 | [CSV](../submission/tables/table_3.csv) | results/yield_reference.json; results/replay_geometry.json (V); data/coverage.csv (measured R1/R2). Use the manuscript’s mixed-grid convention for the displayed premium. |
| 4 | [CSV](../submission/tables/table_4.csv) | results/anyres.json; results/results.json (solo and serve); results/figure_inputs/virtual_plot_totals.json. The excluded-source decomposition uses V. |
| 5 | [CSV](../submission/tables/table_5.csv) | data/audit/rig_frame40/current_rig_report.json; results/ext_results.json (sources_R2). Raw-candidate fractions can overlap. |
| 6 | [CSV](../submission/tables/table_6.csv) | data/audit/shifted_pose_21/report_21_cases.json; results/numbers.json (bands, cases_all) |
| 7 | [CSV](../submission/tables/table_7.csv) | results/ext_results.json (per_camera_21, disocclusion_slopes); results/numbers.json (percam21) |
| 8 | [CSV](../submission/tables/table_8.csv) | results/replay_geometry.json (R2, seven settings); tools/check_submission.py |
| 8b | [CSV](../submission/tables/table_8b.csv) | data/rig_source.csv; tools/submission_tables.py (unrounded reciprocal focal length, six optical thresholds) |
| 9 | [CSV](../submission/tables/table_9.csv) | data/audit/coverage_80frame/; results/ext_results.json (series80_stats) |
| 10 | [CSV](../submission/tables/table_10.csv) | results/figure_inputs/virtual_plot_totals.json (range_counts_target_by_band); tools/derive_figure_inputs.py with operator inputs |
| 10b | [CSV](../submission/tables/table_10b.csv) | results/loco.json; tools/analysis/reproduce_revision.py (geometric source removal); results/heldout_rgb.json supplies the separate image experiment |
| 10c | [CSV](../submission/tables/table_10c.csv) | results/kitti_external.json; tools/check_submission.py (48 directed pairs), tools/analysis/kitti_external.py with KITTI inputs |
| 11 | [CSV](../submission/tables/table_11.csv) | results/respec_results.json (yaw); results/numbers.json (yaw_half) |
| 11b | [CSV](../submission/tables/table_11b.csv) | results/pitch_local_x.json; tools/submission_tables.py (all per-target values and both means); tools/revision_checks.py --pitch-private-root PATH to repeat from source geometry |
| 12 | [CSV](../submission/tables/table_12.csv) | results/robust_results.json (cliff); results/numbers.json (cliff) |
| 13 | [CSV](../submission/tables/table_13.csv) | results/relace_bounded.json, results/numbers.json (relace_b); tools/revision_checks.py verifies retained layouts |
| 14 | [CSV](../submission/tables/table_14.csv) | results/certificate.json; results/rev14.json (served_by_alpha); tools/submission_tables.py checks the policy at α = 1.25 |

## Figures

“Redraw N” means run `python tools/rebuild_existing_figures.py --figures N --output-dir rebuilt` with the historical renderer number N. This reconstructs plots from aggregates and may change typography. The first column uses the current manuscript numbering, including the new KITTI Figure 25. Use the exact published graphic for layout or pixel comparison.

| Figure | Display | Inputs and calculation |
|---|---|---|
| 1 | [Published graphic](../submission/figures/figure_01.png) | Relative mount coordinates in results/figure_inputs/virtual_plot_totals.json and calibrated bearings in data/rig_source.csv; redraw 1. |
| 2 | [Published graphic](../submission/figures/figure_02.png) | data/rig_source.csv; redraw 2. |
| 3 | [Published graphic](../submission/figures/figure_03.png) | results/ext_results.json (lidar, lidar_range_cdf, lidar_support); redraw 3. |
| 4 | Image panels in article | Photographs of the motivating platform in the article. Raw photographic inputs are operator-controlled. R1/R2 are virtual configurations. |
| 5 | [Published graphic](../submission/figures/figure_05.png) | Method schematic, Sections 3.2–3.6. Redraw 5 provides a schematic of the stages. |
| 6 | [Published graphic](../submission/figures/figure_06.png) | data/rig_source.csv; results/results.json (lacing, gaps); redraw 6. |
| 7 | [Published graphic](../submission/figures/figure_07.png) | results/robust_results.json (mc and mc_summary); redraw 7. |
| 8 | [Published graphic](../submission/figures/figure_08.png) | rigreuse/design_map.py and the uniform-ring HFOV/W spacing. Redraw 8. |
| 9 | [Published graphic](../submission/figures/figure_09.png) | results/yield_reference.json, results/replay_geometry.json (V), data/coverage.csv. The paper uses mixed-grid differences; plot_replay.py illustrates the separate common-grid check. |
| 10 | [Published graphic](../submission/figures/figure_10.png) | results/figure_inputs/virtual_plot_totals.json (directional_runs); redraw 10. |
| 11 | [Published graphic](../submission/figures/figure_11.png) | results/mounting_figure11.json contains all 7 levels; results/angular_check.json independently scores 3. Redraw 11 repeats the simulation and plots the two panels. |
| 12 | [Published graphic](../submission/figures/figure_12.png) | results/ext_results.json (sources_R2 and source_budget_R2); data/audit/rig_frame40/; redraw 12. |
| 13 | [Published graphic](../submission/figures/figure_13.png) | results/ext_results.json (kernel_vs_pipeline); data/audit/rig_frame40/current_rig_report.json and per-source geometry. tools/plot_replay.py provides the coordinate-matched comparison. |
| 14 | [Published graphic](../submission/figures/figure_14.png) | results/ext_results.json (orphan_vs_pipeline and no_obs_share_of_unknown); redraw 14. |
| 15 | Image panels in article | Operator RGB/depth, provenance and reason-map preview panels in the article. data/audit/rig_frame40/ supplies aggregate coverage and source records; public aggregates cannot reconstruct the photographs. |
| 16 | [Published graphic](../submission/figures/figure_16.png) | results/ext_results.json (cases21, disocclusion_fit and gate_vs_kernel); redraw 16. |
| 17 | Image panels in article | Operator rendered images for seven cameras × three bands appear in the article. data/audit/shifted_pose_21/ contains their case measurements; tools/plot_audit_panels.py provides aggregate visualizations. |
| 18 | Image panels in article | Operator images and risk masks in the article. data/audit/shifted_pose_21/ and results/ext_results.json (per_camera_21) supply numerical risk and coverage; the overlay requires the original image. |
| 19 | [Published graphic](../submission/figures/figure_19.png) | results/replay_geometry.json (matched R2 and measured); python tools/analysis/figs_r2.py. |
| 20 | [Published graphic](../submission/figures/figure_20.png) | results/replay_geometry.json (seven matched R2 settings); python tools/analysis/figs_r2.py. |
| 21 | [Published graphic](../submission/figures/figure_21.png) | data/audit/coverage_80frame/, data/audit/temporal_24_43/ and results/ext_results.json; redraw 21. |
| 22 | [Published graphic](../submission/figures/figure_22.png) | results/figure_inputs/virtual_plot_totals.json (pairwise_any_target_by_source, pairwise_strict_target_by_source); redraw 22. |
| 23 | [Published graphic](../submission/figures/figure_23.png) | results/figure_inputs/virtual_plot_totals.json (drop_one_source_loss, greedy_source_order_and_yield); redraw 23. |
| 24 | [Published graphic](../submission/figures/figure_24.png) | results/figure_inputs/virtual_plot_totals.json (range_counts_target_by_band); redraw 24. |
| 25 | [Published graphic](../submission/figures/figure_25.png) | results/kitti_external.json; python tools/analysis/figure_kitti.py (48 directed comparisons and their signed residuals). |
| 26 | [Published graphic](../submission/figures/figure_26.png) | results/respec_results.json (yaw, focal and height); redraw 25. |
| 27 | [Published graphic](../submission/figures/figure_27.png) | results/robust_results.json (cliff); redraw 26. |
| 28 | [Published graphic](../submission/figures/figure_28.png) | results/relace_bounded.json, results/numbers.json (relace_b), results/angular_check.json; redraw 27. |
| 29 | [Published graphic](../submission/figures/figure_29.png) | results/certificate.json and results/replay_screen.json (V); redraw 28 for a model-based margin display. |
| 30 | [Published graphic](../submission/figures/figure_30.png) | results/figure_inputs/virtual_plot_totals.json (joint_yaw_focal_V); redraw 29. |
