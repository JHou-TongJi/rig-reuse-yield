# Reproducing the yield analysis

The lacing analysis in the README table needs only `data/*.csv` and runs
anywhere:

```bash
python -m rigreuse
```

The sweep-based yield additionally needs two inputs that are **not
redistributed**, because they are part of the challenge data-use agreement:

- `target_pointcloud_R.npy` — the delivered target-frame sweep, N × 3 float32,
  metres, `x` forward / `y` left / `z` up
- `extrinsics.npz` — per-camera 4 × 4 `T_Ci_R`, camera-from-world

Point `RIGREUSE_DATA` at a directory holding both:

```bash
export RIGREUSE_DATA=/path/to/private/data
python -m rigreuse --yield
```

## What is in the shipped data

`data/rig_source.csv` carries the derived per-camera quantities the analysis
needs — `fx`, `fy`, raster, `cx`, `cy`, horizontal and vertical field of view,
azimuth, elevation. These are computed from the calibration and are sufficient
for every exact result.

`data/coverage.csv` carries measured geometry coverage under the two target rig
configurations, at the audit frame, for comparison in manuscript Table 2.

## Reference values

`results/yield_reference.json` holds the yield values the manuscript reports, so
a reader can compare a local run against them without the private data.

## Regenerating the figures

```bash
python tools/make_figs.py       # reads results/results.json, writes figs/
```

Requires matplotlib. Figures are regenerated from `results/results.json`, never
edited by hand.

## Regenerating the manuscript numbers

```bash
python tools/paper_results.py   # writes results/results.json
```

Every number in the manuscript is read from that file by the typesetting
script; none is typed into the text.
