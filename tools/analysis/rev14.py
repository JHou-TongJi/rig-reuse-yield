"""rev14.py -- numbers for the revision: alpha-sensitivity of the served-by count,
pitch sweep, single-camera coverage by range, and the effect of re-lacing on the
scene-dependent yield."""
import argparse
import json, sys
from pathlib import Path
import numpy as np
RESULTS = Path(__file__).resolve().parents[2] / "results"
import budget
from geom import CAM_ORDER, load_cloud, load_rig_transforms, load_source_rig, project
def moved(T, d_yaw):
    a = np.radians(d_yaw)
    rot = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    centre = -T[:3,:3].T @ T[:3,3]
    pose = T.copy()
    pose[:3,:3] = T[:3,:3] @ rot.T
    pose[:3,3] = -pose[:3,:3] @ centre
    return pose

P = load_cloud(); cams = load_source_rig(); rigs = load_rig_transforms()
TL = [rigs[n][0] for n in CAM_ORDER]; TR = [rigs[n][1] for n in CAM_ORDER]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--aligned", action="store_true", help="use original source camera projections on R-frame points")
parser.add_argument("--output", type=Path)
args = parser.parse_args()
if args.aligned:
    import geom
    report = Path(geom.PAPER) / "04_生成结果/generated_images/L4-SE/current_rig/current_rig_report.json"
    H = np.array(json.loads(report.read_text(encoding="utf-8-sig"))["report"]["T_L_R_view"])
    TL = geom.aligned_source_poses(cams, H)
OUT = {}

# ---- 1. served-by count vs alpha, with the theta gaps that decide it
th = [1.0 / c["fx"] for c in cams]
served = {}
for a in (1.0, 1.05, 1.1, 1.25, 1.5, 2.0):
    served[str(a)] = [sum(1 for t in th if t <= a * th[j]) for j in range(7)]
OUT["theta"] = th
OUT["served_by_alpha"] = served
gaps = {}
for j in range(7):
    others = sorted(((abs(t - th[j]), i) for i, t in enumerate(th) if i != j))
    gaps[CAM_ORDER[j]] = dict(nearest_rad_per_px=others[0][0], nearest=others[0][1],
                              rank=[i for d, i in others][:6])
OUT["theta_gaps"] = {k: {kk: (CAM_ORDER[vv] if kk == "nearest" else vv) for kk, vv in v.items()}
                     for k, v in gaps.items()}

# ---- 2. pitch sweep (R1 asks for it)
mu, finest = budget.corpus_map(P, cams, TL)
def pitch_T(T, deg):
    a = np.radians(deg)
    R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    T2 = T.copy()
    T2[:3,:] = R.T @ T[:3,:]
    return T2
pitch = {}
for a in (1.0, 1.25):
    rows = []
    for d in (-10, -5, -2, 0, 2, 5, 10):
        ys = [budget.serve(P, cams, TL, cams[j], pitch_T(TR[j], d), mu, finest, alpha=a)["Y"]
              for j in range(7)]
        rows.append((d, float(np.mean(ys)), ys))
    pitch[str(a)] = rows
OUT["pitch"] = pitch

# ---- 3. how many cameras see each surface point, by range band
Vt = []
for j in range(7):
    u, v, z, inbox, g = budget._bins(P, cams[j], TR[j], 480, 270, 2)
    bu = np.clip(np.nan_to_num(u / cams[j]["W"] * 480), 0, 479).astype(int)
    bv = np.clip(np.nan_to_num(v / cams[j]["H"] * 270), 0, 269).astype(int)
    ref = g[bv * 480 + bu]
    Vt.append(inbox & np.isfinite(ref) & (z <= ref * 1.05 + 0.40))
r = np.linalg.norm(P[:, :2], axis=1)
bands = [(0, 5), (5, 10), (10, 20), (20, 40)]
rows = []
for lo, hi in bands:
    sel = (r >= lo) & (r < hi)
    seen = sel & (mu >= 1)
    one = sel & (mu == 1)
    rows.append(dict(lo=lo, hi=hi, n=int(seen.sum()),
                     single=float((one.sum()) / max(seen.sum(), 1)),
                     ge2=float(((sel & (mu >= 2)).sum()) / max(seen.sum(), 1))))
OUT["by_range"] = rows
# the same restricted to what a target sees (spatially co-located, so indicative)
rows2 = []
for j in range(7):
    m = Vt[j]; rr = []
    for lo, hi in bands:
        sel = m & (r >= lo) & (r < hi)
        k = int(sel.sum())
        rr.append(dict(lo=lo, hi=hi, n=k,
                       single=float((sel & (mu == 1)).sum() / k) if k else None))
    rows2.append(rr)
OUT["by_range_target"] = {CAM_ORDER[j]: rows2[j] for j in range(7)}

# ---- 4. re-lacing the corpus: effect on the scene-dependent yield
relace = json.load(open(RESULTS / "numbers.json"))["relace_b"]
res = {}
for b, d in relace.items():
    az = np.array(d["az"])              # absolute azimuths (deg) of the seven cameras
    newTL = []
    for j in range(7):
        Rcw = TL[j][:3, :3]
        axis = Rcw.T @ np.array([0.0, 0.0, 1.0])   # optical axis is +z in camera frame
        cur = np.degrees(np.arctan2(axis[1], axis[0])) % 360
        dpsi = ((az[j] - cur + 180) % 360) - 180
        newTL.append(moved(TL[j], d_yaw=dpsi))
    m2, f2 = budget.corpus_map(P, cams, newTL)
    ys = [budget.serve(P, cams, newTL, cams[j], TR[j], m2, f2)["Y"] for j in range(7)]
    res[b] = dict(mean=float(np.mean(ys)), per=[float(y) for y in ys])
base = [budget.serve(P, cams, TL, cams[j], TR[j], mu, finest)["Y"] for j in range(7)]
res["as-built"] = dict(mean=float(np.mean(base)), per=[float(y) for y in base])
OUT["relace_yield"] = res

json.dump(OUT, open(args.output or RESULTS / ("aligned_design.json" if args.aligned else "rev14.json"), "w"), indent=1)
print("ok")
