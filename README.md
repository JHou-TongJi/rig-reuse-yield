# Camera-corpus reuse after rig redesign

Reference code and derived records for *Camera-Corpus Reuse after Rig Redesign on an Unmanned Logistics Vehicle: Exact Azimuthal Overlap and a Single-Sequence Reprojection Study*. The calibration-only analysis measures common azimuthal directions. Scene yield counts eligible LiDAR returns. The frame-40 holdout measures RGB transferred from other cameras to a withheld image.

## Reproduce the revision

The [experimental replay](docs/REPLAY.md) supplies the final geometry conventions, Table D1, raw-input commands and corrected Tables 3 and 8. Under coordinate-matched R2, mean absolute error is 2.13 percentage points and Spearman correlation is −0.14.

From the repository root, use Python 3.10 or newer and run:

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m rigreuse
python tools/revision_checks.py
python tools/heldout_rgb.py
python tools/analysis/reproduce_revision.py
```

The synthetic example includes images, pinhole calibration and a textured plane. The held-out camera supplies ground truth only after six-source selection in the real experiment. The example uses two available sources per target. The archived real results include all seven folds under three optical settings, with both pixel denominators and unrounded error sums.

At the strict setting, the seven-fold mean is 26.7% of occupied target pixels and 2.50% of the full 960 × 540 raster. At frame 40, the archived dense audit retained each target’s own stream. Its high coverage and the sparse holdout have different denominators and source pools.

See [the R1 reproduction guide](docs/R1.md) for the experiment definitions, figure and table inventory, private input requirements and code provenance. [The companion reprojection pipeline](https://github.com/JHou-TongJi/cross-rig-provenance-nvs) describes the original audit. The operator retains the underlying road imagery, LiDAR and complete calibration. Software is distributed under the repository’s Apache-2.0 license.
