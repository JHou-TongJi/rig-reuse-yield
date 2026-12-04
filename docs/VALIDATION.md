# Independent stereo measurements and simulated remounts

## KITTI raw, measured stereo pairs

We used the synchronized, rectified colour cameras and Velodyne scans of the KITTI vehicle. Drives 0005, 0013 and 0091 on 2011-09-26 each contribute frame indices 0, 10, …, 70. Each frame supplies two directed tests. Depth comes from the contemporaneous scan. The target image is used only for colour scoring. All frames use the same independent KITTI calibration. Adjacent frames and reverse directions on the same drive share scene content. [KITTI raw dataset and licensing](https://www.cvlibs.net/datasets/kitti/raw_data.php)

The transform to rectified camera j is obtained by composing the published Velodyne-to-camera-0 transform, rectification rotation and the offset recovered from the rectified projection matrix. The Euclidean distance between colour camera centres is 0.5327 m. Both rectified views have the same horizontal focal length; both pass the strict gate. No parameters were fitted on these drives.

The 480 × 270 return estimator uses two-bin dilation and the original depth tolerance (0.05 relative plus 0.40 m). A separate sparse image-transfer evaluation uses the nearest return per native target and source pixel. For the same accepted targets, the control reads the opposite image at the target pixel coordinates without applying parallax. RGB errors are 8-bit per-channel mean absolute differences. Aggregates below are arithmetic means of the directed frame scores.

| Drive | Directed tests | Predicted return yield (%) | Supported anchors (%) | Supported raster (%) | Projected RGB MAE | Same-pixel RGB MAE |
|---|---:|---:|---:|---:|---:|---:|
| 0005 | 16 | 91.75 | 97.78 | 4.25 | 16.46 | 33.86 |
| 0013 | 16 | 94.63 | 97.70 | 3.77 | 13.62 | 32.19 |
| 0091 | 16 | 94.46 | 97.60 | 4.12 | 12.05 | 32.06 |
| All | 48 | 93.61 | 97.69 | 4.05 | 14.04 | 32.71 |

Point yield and anchored image support have different denominators. The KITTI experiment tests transfer between two physically observed positions on a second vehicle. The logistic vehicle's seven-camera certificate and the effects of physically rebuilding that vehicle require separate measurements.

From the repository root, run the following command. The downloader fetches the specified official archive members by HTTP range, verifies the ZIP checksums and caches the input files locally. The raw KITTI images, scans and calibration are excluded from this repository. If you already have these synchronized raw drives, use their parent directory and omit `--download`.

```sh
python tools/kitti_stereo.py --download --root /path/to/kitti --output kitti_recomputed.json
```

## Generated before/after data with analytic truth

`data/simulated_remount/` contains textured source/target PNGs, scene and calibration parameters, target-frame pixel indices, world-coordinate return arrays and exact source-visibility masks. Four fronto-parallel planes include foreground occluders. Depth and surfaces are in metres; world axes point right, down and forward. Source pose is fixed. The target changes by (0.45, −0.30, 0.10) m, then adds 8° yaw and a 5% focal increase. The identity pose is a control. Each 320 × 180 target contributes 6,912 sampled pixels (NumPy seed 20261204). Exact masks intersect the continuous source ray with all surfaces. The proxy sees only the sparse target-visible samples. Each generated image is a simulation.

| Target and optical gate | Exact supported anchors | Estimated supported | False positives | False negatives |
|---|---:|---:|---:|---:|
| Identity, strict | 6,912 | 6,912 | 0 | 0 |
| Translation, strict | 5,894 | 6,519 | 641 | 16 |
| Translation and yaw, strict | 4,935 | 5,542 | 658 | 51 |
| Translation, yaw and focal increase, strict | 0 | 0 | 0 | 0 |
| Same lens change, α = 1.25 | 5,081 | 5,683 | 683 | 81 |

With sparse target-visible samples, some source-side occluders are missing; returns can also compete for the same source pixel. The two errors are counted separately. The visibility PNGs encode geometric support before optical gating. RGB error is undefined for a row with zero support.

```sh
python tools/simulated_remount.py --output regenerated_pairs
python -m pytest -q
```

## Figures in the revision

From the repository root, run `python tools/rebuild_manuscript_figures.py`. The inputs in the checkout suffice for the full set of 29 figures. Figures 4, 15, 17 and 18 show the two virtual module translations and aggregate audit measurements. The new displays replace the earlier photographs and montage panels. Rebuilding these plots from released derived records is distinct from rerunning the upstream proprietary dense reconstruction.
