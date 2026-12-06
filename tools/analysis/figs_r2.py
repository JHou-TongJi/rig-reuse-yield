#!/usr/bin/env python3
"""Regenerate manuscript Figures 19 and 20 on the matched R2 configuration.

The earlier versions of these two figures were drawn from the virtual mount
control V, which applies the archived target-view matrix directly to the
exported cloud.  The manuscript now reports the matched R2 configuration, where
the prediction is recomputed on the mounts the pipeline actually measured, so
the figures have to be redrawn from the same record as Table 8: the replay
geometry file, with the depth tolerances applied symmetrically to target and
sources.

Style is kept identical to the rest of the figure set: same sizes, same colours,
same typographic settings as tools/make_figs.py and make_figs2.py.
"""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
OUT = ROOT / "figs"
OUT.mkdir(exist_ok=True)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                     "axes.linewidth": 0.7, "savefig.dpi": 400,
                     "axes.spines.top": False, "axes.spines.right": False})
C1, C2, C3 = "#1f4e79", "#c0504d", "#7f7f7f"

D = json.loads((RES / "replay_geometry.json").read_text())
names = D["names"]
measured = np.array(D["measured"])

# the default setting is the first row of each list
R2 = [x for x in D["R2"] if x["settings"] == dict(nx=480, ny=270, dil=2,
                                                  tol=0.05, floor=0.40)][0]
full = np.array(R2["full"])

# ------------------------------------------------- Fig. 19: yield vs coverage
fig, ax = plt.subplots(figsize=(3.3, 2.9))
short = {"CAM_BACK_LEFT": "Back left", "CAM_FRONT_LEFT": "Front left",
         "CAM_FRONT_RIGHT": "Front right", "CAM_BACK_RIGHT": "Back right",
         "CAM_BACK": "Back", "CAM_FRONT_WIDE": "Front wide",
         "CAM_FRONT_NARROW": "Front narrow"}
for r, y in zip(names, full):
    narrow = r == "CAM_FRONT_NARROW"
    ax.scatter(0, 0)  # keep colour cycle stable
    ax.scatter(0, 0)
    ax.scatter(list(measured)[names.index(r)] * 100, y * 100, s=26,
               color=C2 if narrow else C1, zorder=4)
lo, hi = 89, 101
ax.plot([lo, hi], [lo, hi], ls="--", lw=0.8, color=C3)
ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
ax.set_xlabel("measured coverage, rig R2 (%)", fontsize=7)
ax.set_ylabel("predicted yield $Y$ (%)", fontsize=7)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "fig19_r2.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------- Fig. 20: parameter sensitivity
rows = [x for x in D["R2"]]
fig, ax = plt.subplots(figsize=(4.6, 2.4))
labs = [f"{x['settings']['nx']}×{x['settings']['ny']}\n"
        f"d{x['settings']['dil']} τ{x['settings']['tol']:.2f}\n"
        f"f{x['settings']['floor']:.2f}" for x in rows]
xpos = np.arange(len(rows))
ax.bar(xpos - 0.2, [x["mae"] * 100 for x in rows], 0.4, color=C1, label="MAE vs R2 (pts)")
ax2 = ax.twinx()
ax2.bar(xpos + 0.2, [x["rho"] for x in rows], 0.4, color=C2, label="Spearman")
ax2.spines["right"].set_visible(True)
ax.set_xticks(xpos); ax.set_xticklabels(labs, fontsize=5)
ax.set_ylabel("MAE (pts)", color=C1); ax2.set_ylabel("Spearman", color=C2)
ax2.set_ylim(-0.5, 1.0)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "fig20_r2.png", bbox_inches="tight")
plt.close(fig)

print("wrote", OUT / "fig19_r2.png")
print("wrote", OUT / "fig20_r2.png")
