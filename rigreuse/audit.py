"""Validation against a reprojection audit (manuscript Section 5).

Reads only the derived, already-released artefacts in data/audit/:

  rig_frame40/current_rig_report.json   per-source candidate coverage, unknown
                                        reasons, SE(3) domains, rig-MV guard (R2)
  shifted_pose_21/report_21_cases.json  3 bands x 7 cameras
  temporal_24_43/*.json                 20 frames, CAM_BACK_LEFT, R1
  coverage_80frame/*.csv                80 frames, six cameras
  hole_free/e21_hole_free_eval.json     display-completion audit, R1
"""
from __future__ import annotations

import csv
import itertools
import glob
import json
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

from . import lacing as L
from .config import CAM_ORDER, DATA
from .rig import load

C = DATA / "audit"
BAND_MID = {"mixed_5_10cm": 0.075, "mixed_10_20cm": 0.15, "mixed_20_50cm": 0.35}
WIDE_RASTER = ("CAM_FRONT_WIDE", "CAM_FRONT_NARROW")   # 3840 px native


def spearman(a, b) -> float:
    return float(np.corrcoef(rankdata(np.round(a,12)), rankdata(np.round(b,12)))[0,1])


def perm_p(a, b, n=20000, seed=20261030) -> float:
    # Only the seven-camera case is enumerated; larger samples retain Monte Carlo.
    x=rankdata(np.round(a,12))
    y=rankdata(np.round(b,12))
    x=x-x.mean()
    y=y-y.mean()
    observed=abs(x @ y)
    if len(y)<=7:
        null=np.array(list(itertools.permutations(y))) @ x
        return float(np.mean(np.abs(null)>=observed-1.e-12))
    rng=np.random.default_rng(seed)
    hits=sum(abs(x @ rng.permutation(y))>=observed-1.e-12 for _ in range(n))
    return (hits+1)/(n+1)


def rig_frame40() -> dict:
    d = json.load(open(C / "rig_frame40/current_rig_report.json", encoding="utf-8-sig"))["report"]
    rows = {}
    for r in d["rows"]:
        c, g = r["candidate_coverage"], r["rig_multiview_guard"]
        tot = r["unknown_reason_regions"]["full"]["pixels"]
        rows[r["camera"]] = dict(
            coverage=r["coverage"], current=c["current_accepted"],
            multiview_raw=c["multiview_raw"], rigmv_raw=c["rig_multiview_raw"],
            mv_only=r["multiview_only_coverage"], rigmv_only=r["rig_multiview_only_coverage"],
            guard_acc_rate=g["accepted_components"] / g["candidate_components"],
            no_observation=r["unknown_reason_counts"]["NO_OBSERVATION"] / tot,
            rotation_dominant=r["se3_information_domain"]["fractions"]["ROTATION_DOMINANT_FINITE"],
            visual_only=r["se3_information_domain"]["fractions"]["VISUAL_ONLY_UNKNOWN"],
        )
    return rows


def kernel_vs_pipeline(rig=None) -> dict:
    """Section 5.2: kernel share vs the pipeline's rigid-rig guard acceptance."""
    rig = rig or load()
    share = dict(zip(rig.names, L.all_shares(rig.yaw, rig.hfov)))
    rows = rig_frame40()
    s = [share[n] for n in CAM_ORDER]
    acc = [rows[n]["guard_acc_rate"] for n in CAM_ORDER]
    surround = ["CAM_BACK_LEFT", "CAM_FRONT_LEFT", "CAM_FRONT_RIGHT", "CAM_BACK_RIGHT"]
    return dict(
        pearson=float(np.corrcoef(s, acc)[0, 1]), spearman=spearman(s, acc), p_perm=perm_p(s, acc),
        surround_pearson=float(np.corrcoef([share[n] for n in surround],
                                           [rows[n]["rigmv_raw"] for n in surround])[0, 1]),
        mv_only_range=(min(r["mv_only"] for r in rows.values()),
                       max(r["mv_only"] for r in rows.values())),
    )


def shifted_pose(z_med=11.45) -> dict:
    """Section 5.4: hole fraction vs induced parallax f*d/z."""
    rig = load()
    fx = dict(zip(rig.names, rig.fx))
    d = json.load(open(C / "shifted_pose_21/report_21_cases.json", encoding="utf-8-sig"))
    X, Y, cams = [], [], []
    for band, mid in BAND_MID.items():
        for n in CAM_ORDER:
            c = d[band][n]
            f_eval = fx[n] * (0.5 if n in WIDE_RASTER else 1.0)   # 1920-px evaluation raster
            X.append(np.log(f_eval * mid / z_med))
            Y.append(np.log(max(1 - c["original_2px_coverage"], 1e-5)))
            cams.append(n)
    X, Y = np.array(X), np.array(Y)
    A = np.column_stack([X, np.ones_like(X)])
    coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
    slopes = {}
    for n in CAM_ORDER:
        m = np.array([c == n for c in cams])
        slopes[n] = float(np.polyfit(X[m], Y[m], 1)[0])
    return dict(exponent=float(coef[0]), slopes=slopes,
                slope_mean=float(np.mean(list(slopes.values()))))


def series80() -> dict:
    out = {}
    for f in sorted(glob.glob(str(C / "coverage_80frame/*.csv"))):
        v = np.array([float(r["geometry_coverage"]) for r in csv.DictReader(open(f))])
        out[Path(f).stem] = dict(n=len(v), mean=float(v.mean()), sd=float(v.std(ddof=1)),
                                 min=float(v.min()))
    return out


def temporal20() -> dict:
    v = []
    for f in sorted(glob.glob(str(C / "temporal_24_43/*.json"))):
        v.append(json.load(open(f, encoding="utf-8-sig"))["report"]["reconstruction_coverage"])
    v = np.array(v)
    return dict(n=len(v), mean=float(v.mean()), sd=float(v.std()), spread=float(v.max() - v.min()))


def main():
    k = kernel_vs_pipeline()
    s = shifted_pose()
    print(f"kernel share ~ guard acceptance: r={k['pearson']:+.2f} rho={k['spearman']:+.2f} "
          f"p={k['p_perm']:.2f}; surround r={k['surround_pearson']:.3f}")
    print(f"multiview-only coverage {k['mv_only_range'][0]*100:.2f}-{k['mv_only_range'][1]*100:.2f}% of frame")
    print(f"hole ~ parallax: pooled exponent {s['exponent']:.2f}, per-camera slope mean {s['slope_mean']:.2f}")
    t = temporal20()
    print(f"20-frame back-left: {t['mean']*100:.2f}% +/- {t['sd']*100:.2f}")
    for n, v in series80().items():
        print(f"80-frame {n:18s} {v['mean']*100:.2f}% sd {v['sd']*100:.2f}")


if __name__ == "__main__":
    main()
