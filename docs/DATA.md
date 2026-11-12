# Data

## What is in `data/`

| File | Content | Origin |
|---|---|---|
| `rig_source.csv` | one row per camera: `fx, fy, width, height, cx, cy, hfov_deg, vfov_deg, yaw_deg, elev_deg` | derived from the per-frame calibration of sequence `2026-05-22-10-25-21` |
| `coverage.csv` | measured geometry coverage of each camera under target rigs R1 and R2 | derived measurements |
| `audit/*` | per-source candidate coverage, unknown-reason counts, SE(3) domains, 21 shifted-pose cases, a 20-frame and an 80-frame coverage series, and the hole-free audit | derived records of a reprojection audit run on the same sequence |

Every file is a **derived quantity**. None of them contains an image, a point
cloud, a camera intrinsic matrix in its raw form, or a manufacturer calibration
file.

## What is not redistributed

The road-collection imagery, the LiDAR point clouds and the raw calibration
files belong to the platform operator and are used under a challenge data-use
agreement. No derived file in the repository can be inverted to recover them:
the quality metrics are aggregate ratios, and the audit records are per-pixel
class counts after projection.

`docs/REPRODUCING.md` explains how to point the analysis at a local copy of the
private inputs.

## Licence of the data

The derived tables and audit records in `data/` are released under the same
Apache-2.0 terms as the code. If you reuse them, cite the manuscript (see
`CITATION.cff`).
