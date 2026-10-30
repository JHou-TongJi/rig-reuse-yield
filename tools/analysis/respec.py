"""
respec.py -- re-specification sweeps: what yield does the ORIGINAL corpus give
to a target camera that has been re-mounted, re-lensed or raised?

Corpus C = the seven source cameras at their source pose (T_Ci_L).
Target j = camera j at its R pose, then modified by one design lever:

  yaw     rotate the camera about the vehicle z axis by d_yaw (re-mounting)
  focal   scale fx, fy by k (k > 1 narrower lens, k < 1 wider lens)
  height  raise the camera centre by dh metres (taller platform)

For each, Y = served fraction of the target's visible sweep surface, split into
frame loss (no corpus frustum reaches it) and sample loss (reached only by
coarser cameras).  Writes respec_results.json.
"""
import os
import json
import sys

import numpy as np

sys.path.insert(0, os.environ.get("RIGREUSE_WORK", "."))
import budget
from geom import CAM_ORDER, load_cloud, load_rig_transforms, load_source_rig

BASE = os.environ.get("RIGREUSE_WORK", ".")
P = load_cloud()
cams = load_source_rig()
rigs = load_rig_transforms()
TL = [rigs[n][0] for n in CAM_ORDER]
TR = [rigs[n][1] for n in CAM_ORDER]
mu, finest = budget.corpus_map(P, cams, TL)


def rz(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]])


def moved(T, d_yaw=0.0, dh=0.0):
    Rcw, t = T[:3, :3], T[:3, 3]
    C = -Rcw.T @ t
    Rwc = Rz = rz(d_yaw) @ Rcw.T
    Rcw2 = Rwc.T
    C2 = C + np.array([0, 0, dh])
    T2 = np.eye(4)
    T2[:3, :3] = Rcw2
    T2[:3, 3] = -Rcw2 @ C2
    return T2


def lens(c, k):
    c2 = dict(c)
    c2["fx"] = c["fx"] * k
    c2["fy"] = c["fy"] * k
    return c2


def score(j, T, c=None, alpha=1.0):
    c = c or cams[j]
    d = budget.serve(P, cams, TL, c, T, mu, finest, alpha=alpha)
    return dict(Y=d["Y"], frame=d["frame_loss"], sample=d["sample_loss"], n=d["n"])


OUT = {}

# ------------------------------------------------------------------ yaw sweep
yaws = [-60, -45, -30, -20, -10, -5, 0, 5, 10, 20, 30, 45, 60]
OUT["yaw"] = {"deg": yaws, "cams": {}}
for j, n in enumerate(CAM_ORDER):
    OUT["yaw"]["cams"][n] = [score(j, moved(TR[j], d_yaw=d)) for d in yaws]
    print("yaw", n, " ".join(f"{d:+d}:{s['Y']*100:5.1f}" for d, s in zip(yaws, OUT["yaw"]["cams"][n])))

# ---------------------------------------------------------------- focal sweep
ks = [0.5, 0.67, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0, 3.0]
OUT["focal"] = {"k": ks, "cams": {}}
for j, n in enumerate(CAM_ORDER):
    OUT["focal"]["cams"][n] = [score(j, TR[j], lens(cams[j], k)) for k in ks]
    print("foc", n, " ".join(f"{k}:{s['Y']*100:5.1f}/{s['sample']*100:4.1f}" for k, s in zip(ks, OUT["focal"]["cams"][n])))

# --------------------------------------------------------------- height sweep
dhs = [-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.5]
OUT["height"] = {"dh": dhs, "cams": {}}
for j, n in enumerate(CAM_ORDER):
    OUT["height"]["cams"][n] = [score(j, moved(TR[j], dh=h)) for h in dhs]
    print("hgt", n, " ".join(f"{h:+.1f}:{s['Y']*100:5.1f}" for h, s in zip(dhs, OUT["height"]["cams"][n])))

# -------------------------------------------- adequacy tolerance alpha sweep
alphas = [1.0, 1.25, 1.5, 2.0, 3.0, 6.0]
OUT["alpha"] = {"alpha": alphas, "cams": {}}
for j, n in enumerate(CAM_ORDER):
    OUT["alpha"]["cams"][n] = [score(j, TR[j], alpha=a) for a in alphas]

json.dump(OUT, open(f"{BASE}/respec_results.json", "w"), indent=1)
print("written")
