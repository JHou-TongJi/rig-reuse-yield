# Full analysis scripts

These regenerate `results/*.json` and every figure from the private inputs
(the delivered target-frame LiDAR sweep and per-frame extrinsics), which are
not redistributed. Set

    RIGREUSE_PAPER   directory laid out like the data provider's package
    RIGREUSE_WORK    scratch directory for intermediate JSON and figures
    RIGREUSE_SAMPLES the companion release's data/samples directory

and run, in order:

    python geom.py            # (library)
    python ext_analyses.py    # Section 5 validation against companion artefacts
    python respec.py          # Section 6.1-6.3 yaw / lens / height sweeps
    python robust.py          # sensitivity, bootstrap, Monte Carlo, cliff
    python collect_numbers.py # numbers.json, the single source of manuscript values
    python make_figs2.py      # figures

Without the private inputs, use the released outputs in `results/` and the
calibration-only package `rigreuse`, which reproduces Sections 4.1-4.3 and 6.4
exactly.
