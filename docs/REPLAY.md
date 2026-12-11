# Experimental replay for the revised manuscript

The primary against-measurement comparison uses the seven cameras of frame 40, the exported cloud of 313,196 returns and the recorded R2 mounts. The estimator averages fractions of visible LiDAR returns per camera. The archived dense reference averages fractions of image pixels per camera. Agreement between these percentages is descriptive. The seven cameras belong to one vehicle and one sequence.

## Geometry and corrected results

Let H be the archived matrix `T_L_R_view`. For a point in the exported target frame, its original LiDAR coordinates are X_L = H X_R (homogeneous columns). The original source projection therefore uses E_i H, where E_i is the native LiDAR-to-camera extrinsic. The target uses `T_Ci_R_view`. Applying the archived target-view matrix `T_Ci_L_view` directly to X_R defines the virtual mount control V. The earlier scene sweeps used this control. The revised manuscript identifies it wherever the historical design sweeps are retained.

| Quantity | Earlier calculation | Final manuscript calculation |
|---|---|---|
| Agreement with measured R2, default grid | V mean 96.92%, MAE 2.15 points, Spearman +0.14 | Matched R2 mean 97.81%, measured 96.66%, MAE 2.13 points, bias +1.15 points, Spearman −0.14. Constant measured-mean comparator MAE 2.49 points. |
| Rank uncertainty across seven cameras | Historical routines could assign different ranks to ties | Average ranks, all 5,040 permutations, two-sided p = 0.78254. Paired bootstrap 95% interval [−1.00, +0.76], seed 7, 20,000 draws with at least three distinct cameras retained for the interval. |
| Tightest depth threshold, Table 8 | Source-only change in V yielded MAE 9.02 points | Applying relative tolerance 0.03 and floor 0.25 m on both sides gives 2.06 points in V and 3.29 points in R2. Across all seven R2 settings MAE spans 2.00–3.29 points and Spearman spans −0.32 to +0.71. |
| Corresponding-source contribution, Table 3 | Mixed 480 × 270 and 320 × 180 estimates gave 75.43 points | Both V estimates use 320 × 180. Mean full-minus-excluded yield is 74.33 points. Table 4 gives the excluded-source loss decomposition. |
| Lens change and screening | Virtual design sweep | At 1.05× target focal length, R2 averages 23.5% under strict sampling and 97.8% under 1.25× sampling tolerance. Both configurations classify the same two cameras as servable, four as marginal and one as orphaned. Individual design margins differ. |
| Source-withheld RGB, Table C1 | Seven camera holdouts, three optical policies | Every archived count and error sum matched the run on the original JPEGs. Under strict sampling the seven-camera mean is 26.72% of occupied target pixels and 2.50% of all target pixels. |

## Which records to use

- `results/replay_geometry.json` contains per-camera matched and virtual full/excluded estimates, seven symmetric tolerance settings, rank uncertainty and the component associations. Use both V grids for the published mixed-grid Table 3 difference and V at 320 × 180 for its common-grid check, R2 for Table 8, and the default R2 row for Table D1.
- `results/replay_screen.json` gives both sets of interpolation curves, margins and verdicts. Table 14 describes V. Table D1 provides the corresponding matched R2 margins. `results/aligned_design.json` contains the additional matched design calculations.
- `results/heldout_rgb.json`, `pitch_local_x.json` and `angular_check.json` record the seven-way transfer, the local-axis virtual-control pitch sweep, and the direction-only layout and mounting checks. Each of the three yaw-error levels used 20,000 draws. Independent endpoint rescoring of the retained ±10°, ±20° and ±30° layouts gives minimum shared fractions of 36.34%, 48.33% and 52.29%.
- `results/manuscript/inventory.csv` indexes the final tables and public plots. Older files such as `robust_results.json`, `results.json`, `numbers.json`, `yield_reference.json`, `respec_results.json` and `rev14.json` retain historical analyses and design inputs. For the revised Tables 3, 8 and D1, use the replay records above.
- `data/audit/` supplies the archived dense measurements. The 21 shifted-pose cases, the 20-frame series, and the available six-camera 80-frame series were re-aggregated from saved reports. End-to-end dense rendering would require the original seven 3DGS models, full sequence caches and pipeline entry point. The logistics replay includes one vehicle. Section 5.12 separately tests an independently calibrated KITTI rig and generated remount pairs; see [VALIDATION.md](VALIDATION.md).

## Run from a checkout

Install the dependencies with `python -m pip install -r requirements.txt`. The following commands use public inputs.

```sh
python -m pytest -q
python -m rigreuse.audit
python tools/heldout_rgb.py
python tools/revision_checks.py
python tools/analysis/reproduce_revision.py
python tools/plot_replay.py
```

The last command regenerates manuscript Figures 9, 13, 19 and 20 in `results/manuscript/figures`. For the original private inputs, set the PowerShell variable below to the operator workspace containing the numbered data and export directories. Run the commands from the repository root. Output JSON files use new names for comparison with the published records.

```powershell
$env:RIGREUSE_PAPER = 'D:\operator\paper08'
python tools/heldout_rgb.py --private-root "$env:RIGREUSE_PAPER" --output heldout_recomputed.json
python tools/revision_checks.py --pitch-private-root "$env:RIGREUSE_PAPER" --output pitch_recomputed.json
python tools/replay_geometry.py --private-root "$env:RIGREUSE_PAPER" --output geometry_recomputed.json
python tools/replay_screen.py --private-root "$env:RIGREUSE_PAPER" --output screen_recomputed.json
python tools/analysis/rev14.py --aligned --output design_recomputed.json
```

The three geometry/design commands were run against the operator export and their parsed JSON matched the committed records exactly. The release includes derived results and a synthetic RGB example. Access to road images, full calibration and the exported cloud is controlled by the operator.
