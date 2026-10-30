"""The two analyses, and the table/record they produce.

  analyse.lacing_report()   needs only data/rig_source.csv  (exact)
  analyse.yield_report()    needs data/rig_source.csv +
                            data/target_pointcloud_R.npy     (approximate)

Run `python -m rigreuse` to write results/report.json and results/*.csv.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from . import lacing as L
from .config import CAM_ORDER, DATA, OUT
from .rig import load, load_coverage


def lacing_report(rig=None, cov=None) -> dict:
    """Everything derivable from calibration geometry alone."""
    rig = rig or load()
    az, fov = rig.yaw, rig.hfov
    shares = L.all_shares(az, fov)
    theta = rig.theta
    gaps = [dict(a=rig.names[g["i"]], b=rig.names[g["j"]], gap=g["gap"],
                 overlap=max(0.0, (rig.hfov[g["i"]] + rig.hfov[g["j"]]) / 2 - g["gap"]))
            for g in L.gaps(az)]

    # same-name premium of the geometry: share with vs without own mount
    out = dict(
        cameras=[],
        mean_share=float(shares.mean()),
        share_spread=float(shares.max() - shares.min()),
        sum_fov=float(fov.sum()),
        mean_fov=float(fov.mean()),
        redundancy_factor=float(fov.sum() / 360.0),
        uniform_gap=float(360.0 / len(rig)),
        # azimuth observed by exactly one camera
        single_covered=float(sum(fov[i] * (1 - shares[i]) for i in range(len(rig)))),
        gaps=gaps,
        fov_for_union={f"{s:.2f}": float(L.fov_for_union(s, len(rig)))
                       for s in (0.25, 0.50, 0.75, 0.90)},
    )
    for i, n in enumerate(rig.names):
        out["cameras"].append(dict(
            name=n, fx=float(rig.fx[i]), W=int(rig.W[i]), H=int(rig.H[i]),
            hfov=float(fov[i]), theta=float(theta[i]),
            yaw=float(az[i]), elev=float(rig.elev[i]),
            share=float(shares[i]),
            unshared_deg=float(fov[i] * (1 - shares[i])),
            served_by=L.served_by(theta, i),
        ))
    if cov:
        for r in out["cameras"]:
            r["cov_R1"] = cov["R1"].get(r["name"])
            r["cov_R2"] = cov["R2"].get(r["name"])
    return out


def yield_report() -> dict:
    """The scene-dependent complement: reuse yield from the delivered sweep.

    This needs the target-frame sweep plus the per-frame camera extrinsics,
    neither of which is redistributed.  See docs/REPRODUCING.md for how to point
    the package at a local copy; results/yield_reference.json holds the values
    the manuscript reports so that they can be compared without the data.
    """
    from .yield_ import yield_table
    return yield_table()


def write_csvs(rep: dict):
    p = OUT / "lacing.csv"
    with open(p, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["camera", "fx", "raster", "hfov_deg", "theta_deg_per_px",
                    "yaw_deg", "cross_camera_share", "unshared_deg", "served_by"])
        for c in rep["cameras"]:
            w.writerow([c["name"], f'{c["fx"]:.1f}', f'{c["W"]}x{c["H"]}',
                        f'{c["hfov"]:.2f}', f'{c["theta"]:.5f}', f'{c["yaw"]:.2f}',
                        f'{c["share"]:.4f}', f'{c["unshared_deg"]:.2f}', c["served_by"]])
    return p


def main():
    rig = load()
    cov = load_coverage()
    rep = lacing_report(rig, cov)
    (OUT / "lacing_report.json").write_text(json.dumps(rep, indent=1))
    p = write_csvs(rep)
    print(f"cameras: {len(rep['cameras'])}")
    print(f"mean cross-camera share: {rep['mean_share']:.4f} "
          f"(spread {rep['share_spread']:.3f})")
    print(f"field held: {rep['sum_fov']:.1f} deg for a 360 deg ring "
          f"(factor {rep['redundancy_factor']:.2f})")
    print(f"azimuth seen by exactly one camera: {rep['single_covered']:.1f} deg")
    print(f"wrote {p}")
