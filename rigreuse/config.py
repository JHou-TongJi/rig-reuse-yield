"""Path resolution for the package.

The analysis runs against a local copy of the corpus artefacts.  Set
RIGREUSE_DATA to the directory that holds them; the layout expected is

    <data>/rig_source.csv          derived rig table (shipped in data/)
    <data>/coverage.csv            measured coverage, rigs R1 and R2 (shipped)
    <data>/target_pointcloud_R.npy the delivered target-frame sweep

The sweep is not redistributed: the source sequence is used under a challenge
data-use agreement.  See README for how to obtain it.  Everything in
results/results.json that does not require the sweep is reproducible from the
two CSVs alone.
"""
import os
from pathlib import Path

PKG = Path(__file__).resolve().parent
ROOT = PKG.parent
DATA = Path(os.environ.get("RIGREUSE_DATA", ROOT / "data"))
OUT = Path(os.environ.get("RIGREUSE_OUT", ROOT / "results"))
OUT.mkdir(parents=True, exist_ok=True)
FIG = Path(os.environ.get("RIGREUSE_FIG", ROOT / "figs"))
FIG.mkdir(parents=True, exist_ok=True)

CAM_ORDER = ["CAM_BACK_LEFT", "CAM_FRONT_LEFT", "CAM_FRONT_RIGHT",
             "CAM_BACK_RIGHT", "CAM_BACK", "CAM_FRONT_WIDE", "CAM_FRONT_NARROW"]


def require_sweep():
    p = DATA / "target_pointcloud_R.npy"
    if not p.exists():
        raise SystemExit(
            f"target sweep not found at {p}\n"
            "Set RIGREUSE_DATA to a directory containing it, or run the "
            "CSV-only analyses (lacing kernel, design map) which need no sweep."
        )
    return p
