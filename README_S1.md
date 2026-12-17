# Reproducing the second WEVJ revision (v1.4.0)

This guide retains its original filename for existing links. Run the examples from the repository root. See the [display index](docs/SUBMISSION_INDEX.md) for all current table and figure numbers.

### Reproduce the reported comparisons

Use Python 3.10 or later. Run the following commands from the repository root. The checks and plots below read the included derived records.

```sh
python -m pip install -r requirements.txt
python tools/source_removal.py --export-dir rebuilt
python tools/check_submission.py
python tools/submission_tables.py
python -m pytest -q
python tools/analysis/reproduce_revision.py
python tools/analysis/figs_r2.py
python tools/analysis/figure_kitti.py
```

| Manuscript result | Input and output |
|---|---|
| §1.3 and §5.6, matched R2, Table 8 and Figures 19–20 | The seven measured camera coverages, matched predictions, parameter sweep and paired bootstrap interval are in results/replay_geometry.json. The default setting is 480 × 270, a two-cell dilation, a 5% relative depth tolerance and a 0.40 m absolute floor. The plotting script writes figs/fig19_r2.png and figs/fig20_r2.png. |
| §4.5 and §5.12, Tables 4 and 12 | The integer counts in results/source_removal_counts.json generate table_4.csv and table_12.csv. The matching fraction files are results/loco_320.json (320 × 180) and results/loco.json (480 × 270). Both distinguish frame, depth and sample losses. results/heldout_rgb.json contains the separate source-withheld RGB scoring record. Under strict sampling the seven-camera mean coverage is 26.72% of occupied target pixels and 2.50% of the full target raster. See docs/REPLAY.md for the sampling rules. |
| §5.13, Table 13 and Figure 25 | results/kitti_external.json contains 48 directed cases across three drives. The paired fields predicted and measured_surface use the same target-visible LiDAR denominator. The script writes figs/fig_kitti.png. Panel (a) uses those pairs for the rank correlation. Panel (b) shows the signed residual, measured_surface minus predicted, in percentage points. |
| §6.6, Table 18 and Figure 29 | results/replay_screen.json gives the signed intervals in V. results/certificate.json records per-camera intervals and verdicts for the 95% quality floor. results/pitch_local_x.json gives the signed local-axis pitch sweep. results/rev14.json contains the tolerance sweep and the scene-dependent re-lacing results. |
| Calibration and synthetic examples | data/synthetic/README.md and docs/REPLAY.md describe the example inputs and the comparison between the virtual control V and coordinate-matched R2. |

check_submission.py calculates the default matched-R2 MAE and Spearman correlation from seven pairs and reads the paired bootstrap interval from the saved record. It also calculates the geometric mean, photometric mean, mean signed residual and Spearman correlation from the 48 KITTI pairs. The manuscript reports 2.13 percentage points and −0.14 [−1.00, +0.76] for matched R2. For KITTI, it reports 93.4% geometric, 68.6% photometric, a signed residual of −24.7 points and Spearman 0.72.

### Inputs and scope

The package includes the analysis code, derived and synthetic records, and figure scripts. Running the KITTI pipeline from raw inputs requires the synchronized rectified data, calibration and scans described in tools/analysis/README.md. Supply the input directory to the command below. The logistics operator retains its original road images, calibration and point clouds.

```sh
python tools/analysis/kitti_external.py --root /path/to/kitti --output kitti_recomputed.json
```

The displayed tables are in results/round2/tables. The pitch sweep corresponds to Table 15. Run `python tools/figure_certificate.py` to redraw Figure 29 from the stored intervals. Figures 4, 15, 17 and 18 contain operator imagery and remain in the manuscript. The other 26 figures are in results/round2/figures. The older inventory in results/manuscript refers to an earlier draft.
