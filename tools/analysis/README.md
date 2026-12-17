# Full analysis scripts

These regenerate `results/*.json` and every figure from the private inputs
(the delivered target-frame LiDAR sweep and per-frame extrinsics), which are
not redistributed. Set

    RIGREUSE_PAPER   directory laid out like the data provider's package
    RIGREUSE_WORK    scratch directory for intermediate JSON and figures
    RIGREUSE_SAMPLES the audit release's data/samples directory

and run, in order:

    python geom.py            # (library)
    python ext_analyses.py    # Section 5 validation against the audit records
    python respec.py          # Section 6.1-6.3 yaw / lens / height sweeps
    python robust.py          # sensitivity, bootstrap, Monte Carlo, cliff
    python rev14.py           # Section 5.9-5.11: pitch, alpha, by-range, re-lacing,
                              #   LOCO (results/rev14.json, results/loco.json)
    python collect_numbers.py # numbers.json, the single source of manuscript values
    python make_figs2.py      # figures

Without the private inputs, use the released outputs in `results/` and the
calibration-only package `rigreuse`, which reproduces Sections 4.1-4.3 and 6.4
exactly.

## Revision results added in the major revision

Run `python tools/source_removal.py` to reconstruct the two grid-specific loss partitions from the aggregate counts. The optional `--private-root` argument enables projection from the operator files. In `results/loco.json` the frame and depth columns now record distinct events. The strict and relaxed yields average 23.9% and 24.2% on the 480 × 270 grid.

`results/rev14.json` — four blocks:

    served_by_alpha   served-by count per camera at alpha = 1.0 to 2.0
    theta_gaps        nearest-resolution neighbour and rank order per camera
    pitch             per-alpha sweep; Table 15 uses the equivalent per-angle record results/pitch_local_x.json (local horizontal axis)
    by_range          single-source fraction per target in four range bands
    relace_yield      scene-dependent yield under azimuth re-lacing at 10/20/30 deg

`results/certificate.json` — the feasibility certificate of Section 6.5 at
`alpha_eval = 1.25`: two servable (front-left, back-right), four marginal,
one orphaned (front-narrow). Every camera carries its three lever margins and
its verdict.

## Reproducing the revision tables

    python tools/analysis/reproduce_revision.py

prints Table 12 (LOCO), Table 9 (alpha sensitivity), Table 15 (pitch
sweep), the by-range table and the re-lacing yield line, reading only
`results/loco.json`, `results/rev14.json` and `results/certificate.json`.

## External-rig validation (Section 5.13, Table 13)

    python tools/analysis/kitti_external.py --root /path/to/kitti --output results/kitti_external.json

Runs the framework unchanged on the KITTI raw colour stereo pair, which is a
different vehicle at a different site with a calibration published by a
different group. For every case the target camera's own image is withheld, so
the corpus is a genuine one-camera corpus, and three tiers are reported: the
exact kernel share, the sweep-based geometric share after the visibility and
occlusion test, and the image-level photometric share.

The photometric criterion is relative and needs no threshold: a pixel counts as
evidenced only when the geometric warp from the other camera beats copying that
pixel in place. Pass `--skip-robustness` to omit the seven visibility-parameter
settings.

The KITTI archive is not redistributed with this repository. Point `--root` at
a local copy in the standard layout (`2011_09_26/calib_cam_to_cam.txt` and
`2011_09_26/2011_09_26_drive_*/`). `tests/test_external.py` checks the released
summary without needing the archive.
