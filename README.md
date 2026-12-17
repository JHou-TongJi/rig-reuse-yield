# Reuse yield and the lacing constraint

Calibration determines which directions overlap and which cameras meet a sampling threshold. Estimating surface support also requires scene geometry.

This repository accompanies the manuscript *A Geometric Bound on Camera-Corpus
Reuse for Re-Specified Camera Rigs of Unmanned Logistics Delivery Vehicles* (submitted to
**World Electric Vehicle Journal**).

---

## The problem

A new mount or lens changes which views a delivery vehicle needs. Whether earlier road recordings can supply these views depends on the available viewing directions, angular sampling and visibility of the scene. Calibration alone answers two preliminary questions.

1. Is every azimuth the new platform needs covered by **more than one** source
   camera? (`rigreuse.lacing`)
2. Does the corpus hold a lens at least as **sharp** as the sharpest the new
   platform installs? (`rigreuse.lacing.served_by`)

## Results

### Second revision (v1.4.0)

The [display index](docs/SUBMISSION_INDEX.md) links all 18 tables and the 26 redistributable figures in results/round2. Image panels from the operator are described there. The tables in results/manuscript are from an earlier draft.

Run the following from the repository root after installing requirements.txt.

    python tools/source_removal.py --export-dir rebuilt
    python tools/submission_tables.py
    python tools/check_submission.py
    python tools/figure_certificate.py
    python -m pytest -q

Both source-removal tables use the same sweep and poses in virtual control V. Each unsupported return belongs to one loss category. A return outside every other frustum incurs frame loss. A return within a frustum but invisible in every remaining view incurs depth loss. A visible return without an eligible source incurs sample loss. The rest contribute to yield.

| Table | Grid | Frame loss | Depth loss | Sample loss | Strict yield |
|---|---|---:|---:|---:|---:|
| 4 | 320 × 180 | 44.94% | 12.48% | 21.09% | 21.49% |
| 12 | 480 × 270 | 43.12% | 8.37% | 24.57% | 23.94% |

Each row averages the seven camera fractions equally. The two-cell dilation covers a smaller angular area on the finer grid. The earlier combined visibility loss in results/loco.json is now split into frame and depth. Integer counts for both grids are in results/source_removal_counts.json. With operator inputs, run python tools/source_removal.py --private-root PATH --output counts.json to repeat the projection. The optional output contains aggregate counts.

The export command rebuilds both CSV tables and their per-camera fractions. Compare the files in `rebuilt/` with [Table 4](results/round2/tables/table_4.csv), [Table 12](results/round2/tables/table_12.csv), [the 320 × 180 records](results/loco_320.json) and [the 480 × 270 records](results/loco.json). Table 4 sums losses before rounding. The two displayed totals for front-right and back-right can differ from the sum of the rounded terms by 0.1 percentage point.

Table 18 and Figure 29 use a floor of 95% of strict as-built yield. Yaw, height and the strict focal interval use α = 1.0. The upper focal test and optical source count for the verdict use α = 1.25. The figure shows signed changes. The table lists magnitudes for each direction. These are single-setting screens on one scene. Validating predictions on an installed rig requires paired measurements.

The KITTI check in Section 5.13 (Table 13 and Figure 25) uses 24 frames in both directions on one stereo pair. Its 48 cases quantify a mean paired gap of 24.7 percentage points. Economic savings and changes in driving performance were outside the measured outcomes.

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
| Same-name premium (archived mixed-grid mean) | 75.4 percentage points |
| Cameras with zero cross-camera yield | 2 of 7 |
| Cameras able to serve the telephoto | 1 of 7 (itself) |

The nearest two seams have 1.29° and 1.66° of overlap. The archived comparison uses the full corpus at 480 × 270 and the reduced corpus at 320 × 180. At a common 320 × 180 the mean premium is 74.3 points. The telephoto has only one eligible source at all tested optical thresholds.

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
