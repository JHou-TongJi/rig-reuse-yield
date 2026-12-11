# Reuse yield and the lacing constraint

Exact, calibration-only analysis of how much of a camera's view a recorded
multi-camera corpus can still evidence after a vehicle's sensor rig is
re-specified — and the geometry that sets that limit before any data is
collected.

This repository accompanies the manuscript *A Geometric Bound on Camera-Corpus
Reuse for Re-Specified Camera Rigs of Unmanned Logistics Delivery Vehicles* (submitted to
**World Electric Vehicle Journal**).

---

## The problem

A low-speed unmanned logistics delivery vehicle is re-specified: cameras move, lenses change,
rasters change. The camera corpus collected on the previous platform no longer
matches. Reprojecting it is the usual response, but reprojection can only
deliver what the corpus geometrically contains — and that ceiling is set by the
rig, not by the algorithm or the scene.

Two questions decide it, and both are answerable from the calibration file
alone, before any driving:

1. Is every azimuth the new platform needs covered by **more than one** source
   camera? (`rigreuse.lacing`)
2. Does the corpus hold a lens at least as **sharp** as the sharpest the new
   platform installs? (`rigreuse.lacing.served_by`)

## Results

### Major-revision analyses (reviewer round 1)

For the current numbered displays, see [the submission index](docs/SUBMISSION_INDEX.md). Table 11b uses the camera-local horizontal-axis sweep in results/pitch_local_x.json. Its strict macro means are 86.87%, 96.92% and 82.64% at −10°, 0° and +10°. Run:

    python tools/analysis/reproduce_revision.py

- `results/loco.json` — leave-one-camera-out yield (Table 10b): rig mean 23.9%
  at alpha=1.0 (24.2% at 1.25) versus 96.9% with the same-name source; the
  front-narrow telephoto and the back camera fall to 0.0%.
- `results/rev14.json` — alpha sensitivity of the served-by count, Table 8b
  (all four surround cameras have seven eligible sources by alpha = 1.05), the by-range breakdown, and
  the re-lacing scene-dependent yield cost (96.92% -> 96.30% at +-10 deg).
- `results/certificate.json` — the feasibility certificate, Table 14, at
  alpha_eval = 1.25: 2 servable, 4 marginal, 1 orphaned (front-narrow, height
  margin 0.099 m < 0.2 m).
- `results/kitti_external.json` — the external-rig validation, Section 5.12 and
  Table 10c. The framework is run unchanged on the KITTI raw colour stereo pair
  (2011_09_26, drives 0005/0013/0091, 48 camera cases), a vehicle and a
  calibration it was not fitted to. The angular footprints overlap completely.
  Geometric and photometric shares are 93.4% and 68.6% of target-visible returns; over the raster overlap the same
  photometric check gives 73.2% and an overstatement of 20.2 points instead of
  24.7. The geometric prediction ranks the 48 cases at Pearson 0.78 and
  Spearman 0.72 on the surface denominator. That bias is stable across seven
  visibility-parameter settings. Reproduce with

      python tools/analysis/kitti_external.py --root /path/to/kitti --output out.json

  Raw KITTI inputs are available from the benchmark under its own licence. `tests/test_external.py` checks the released summary
  without needing the archive.

### Results on the reference rig

A seven-camera rig on a low-speed logistics platform, from per-frame
calibration. All values below are reproduced by `python -m rigreuse` from the
two CSVs in `data/`.

| Quantity | Value |
|---|---|
| Cross-camera share, per camera | 23.5 % – 100 % (mean 58.9 %) |
| Azimuth observed by exactly one camera | 229.6° of 360° |
| Azimuthal field held vs. ring size | 503.4° for a 360° ring (factor 1.40) |
| Camera-equivalents of independent coverage | 3.2 of 7 cameras |
| Same-name premium (mean) | 75.4 percentage points |
| Cameras with zero cross-camera yield | 3 of 7 |
| Cameras able to serve the telephoto | 1 of 7 (itself) |

Three findings:

- **The ring is unevenly laced.** Consecutive cameras are separated by 81.8° and
  80.6° against a uniform baseline of 51.4°, so two azimuth bands carry no
  cross-camera support at any range. Meanwhile two cameras are 0.3° apart with
  one frustum entirely inside the other and are fully duplicated.
- **The same-name premium dominates reported coverage.** On a re-posed copy of
  the same rig, 75.4 points of the reported coverage exist only because the
  camera being reconstructed was itself in the input. That is what a platform
  change removes.
- **A focal-length rule orphans the telephoto.** A target camera can be served
  only by corpus cameras at least as fine. The rig's f = 7340 px camera is
  served by itself alone, and no baseline, model or completion method can
  change that.

## Validation against a reprojection audit

`data/audit/` holds the derived, already-public artefacts of a reprojection
audit run on the same logged sequence (poses and calibration withheld).
`python -m rigreuse.audit` reproduces the validation numbers of Section 5:

| Check | Value |
|---|---|
| Shifted-pose cases (3 bands × 7 cameras), mean observed coverage | 98.24 % |
| Cross-camera (multiview-only) share of each delivered frame | 0.79 – 1.49 % |
| Kernel share vs rigid-rig candidates, four surround cameras | r = 0.992 |
| Hole fraction vs induced parallax, per-camera log-log slope | 1.03 (0.80 – 1.27) |
| Back-left coverage over frames 24–43 | 94.42 % ± 0.44 |
| Telephoto, worst camera over 80 key frames | 93.85 % mean, worst in 100 % of frames |

## Re-specification

`python -m rigreuse.relace` re-places the five surround cameras within ±10°, ±20°
and ±30° of their mounts to maximise the worst cross-camera share:
23.5 % → 36.3 % / 48.3 % / 52.3 %, no hardware change.

## Reproduce

```bash
git clone https://github.com/JHou-TongJi/rig-reuse-yield
cd rig-reuse-yield
pip install -r requirements.txt
python -m rigreuse          # lacing analysis -> results/
python -m pytest tests -q   # kernel identities, audit data, re-lacing, external rig
```

No scene, no point cloud and no rendering are required for any number in the
table above. `make check` runs the tests, both entry points and the number
rebuild in one step; `docs/DEPLOYMENT.md` covers installation in more detail,
and `docs/RELEASE.md` is the tag-and-publish checklist.

## What is exact and what is not

This is the most important thing to know about the package.

`rigreuse.lacing` computes cross-camera redundancy as an interval union on
(azimuth, field of view). It is an **identity**, not a fit: it reproduces the
measured per-camera values to 4 × 10⁻⁵ and is exact for any rig.

`rigreuse.yield_` computes reuse yield against a LiDAR sweep. It reproduces the
**level** of measured coverage (MAE 2.13 points on matched rig R2) but **not the
ranking** across cameras (Spearman −0.14). The manuscript reports this failure in
Section 5.6 and rests no conclusion on the ranking. Use the scene-dependent term
on a whole rig, never to choose between cameras.

## Data

`data/rig_source.csv` and `data/coverage.csv` are derived quantities: per-camera
focal length, raster, field of view, azimuth and elevation, plus measured
geometry coverage under two target rig configurations.

The underlying road-collection imagery, LiDAR point clouds and manufacturer
calibration files are **not redistributed**; they are used under a challenge
data-use agreement. `docs/REPRODUCING.md` explains how to point the package at
a local copy to regenerate the yield analysis.

## Layout

```
rigreuse/
  lacing.py     exact cross-camera redundancy and the focal-length rule
  relace.py     bounded re-lacing optimiser (Section 6.4)
  audit.py      validation against the audit artefacts (Section 5)
  reuse.py      reuse-yield decomposition helpers
  yield_.py     sweep-based yield (needs local data)
  rig.py        rig and coverage readers
  analyse.py    the two analyses and their output records
  design_map.py the reach-redundancy-resolution trade-off
data/           derived rig table, measured coverage, data/audit/ artefacts
figs/           manuscript figures, regenerated by tools/make_figs.py
results/        lacing.csv, lacing_report.json, the manuscript's numbers
tests/          kernel identities, audit reproduction, re-lacing
tools/analysis/ full sweep-based analysis scripts (need private inputs)
docs/           METHOD, REPRODUCING, DATA, DEPLOYMENT, RELEASE
```

Release files: `CITATION.cff`, `CONTRIBUTING.md`, `Dockerfile`,
`environment.yml`, `Makefile`, `docs/PUSHING.md` (push, tag and DOI steps) (`make check` runs everything CI runs) and
`.github/workflows/ci.yml`.

## Related work

The reprojection pipeline and provenance audit that this analysis bounds:
<https://github.com/JHou-TongJi/cross-rig-provenance-nvs>

## Citation

```bibtex
@article{hou2026reuseyield,
  title   = {A Geometric Bound on Camera-Corpus Reuse for Re-Specified Camera
             Rigs of Unmanned Logistics Delivery Vehicles},
  author  = {Hou, Jue and Huang, He and Zhou, Yufei},
  journal = {World Electric Vehicle Journal},
  year    = {2026},
  note    = {Manuscript submitted for review}
}
```

## License

Apache-2.0. See `LICENSE`.

## Release-branch material merged into this tree

`main` now also carries the material that was developed on the revision branch:

- `docs/REPLAY.md` — the final geometry conventions, the V/R2 distinction, the
  raw-input commands and the corrected Tables 3 and 8.
- `docs/VALIDATION.md` — inputs, frame selection and commands for the
  independent KITTI stereo test and the generated remount pairs.
- `tools/heldout_rgb.py`, `results/heldout_rgb.json` — the source-withheld RGB
  transfer. Under strict sampling the seven-camera mean is 26.7% of occupied
  target pixels and 2.50% of the full 960 x 540 raster. The denominators are
  pixels, not LiDAR returns, so these are not interchangeable with the
  LiDAR-surface shares; both are stated with their denominator.
- `tools/revision_checks.py`, `results/pitch_local_x.json`,
  `results/angular_check.json`, `results/aligned_design.json` — local-axis pitch
  sweep, direction-only layout checks, and the matched design margins.
- `docs/R1.md` — experiment definitions, figure and table inventory, private
  input requirements and code provenance.

Under coordinate-matched R2 the agreement with measured coverage is a mean
absolute error of 2.13 percentage points and a Spearman correlation of -0.14;
the 2.15 and +0.14 that earlier drafts quoted belong to the virtual mount
control V and are labelled as such wherever they are retained.
