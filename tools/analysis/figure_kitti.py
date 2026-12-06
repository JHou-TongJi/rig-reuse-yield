#!/usr/bin/env python3
"""Figure for the external-rig validation (Section 5.12): predicted versus
photometric share across the 48 KITTI cases.

The figure has to carry the double conclusion the table cannot show at a
glance: the prediction orders the cases (the residual panel has slope) and it
sits systematically above the identity line by about 24.7 points, so the
ordering is real while the level does not transfer without that correction.
Because the offset is large and the predicted range narrow, a single scatter
compresses the cloud into one corner, which is why panel (b) plots the same 48
residuals on their own scale.

Style matches the rest of the figure set: DejaVu Sans, the manuscript palette,
400 dpi, 3.3 in wide.
"""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "figs"
D = json.loads((ROOT / "results" / "kitti_external.json").read_text())

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 6,
                     "axes.linewidth": 0.6, "savefig.dpi": 400,
                     "axes.spines.top": False, "axes.spines.right": False})
C1, C2, C3 = "#1f4e79", "#c0504d", "#7f7f7f"

rows = D["rows"]
pred = np.array([r["predicted"] for r in rows]) * 100
meas = np.array([r["measured_surface"] for r in rows]) * 100
drives = np.array([r["drive"] for r in rows])
res = meas - pred
bias = float(res.mean())

fig, (ax, bx) = plt.subplots(1, 2, figsize=(3.3, 1.65),
                             gridspec_kw={"width_ratios": [1, 1]})

# ---- (a) the cloud against the identity line
lo, hi = 45, 100
ax.plot([lo, hi], [lo, hi], ls="--", lw=0.7, color=C3)
for d in D["drives"]:
    m = drives == d
    ax.scatter(pred[m], meas[m], s=7, marker="o", color=C1, alpha=0.85,
               edgecolor="none", zorder=4)
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)
ax.set_xlabel("predicted share (%)", fontsize=6)
ax.set_ylabel("photometric share (%)", fontsize=6)
ax.tick_params(labelsize=5.5, length=2)
ax.text(0.97, 0.05, "(a)", transform=ax.transAxes, fontsize=6.5,
        ha="right", va="bottom")

# ---- (b) the same 48 cases as residuals, on their own scale
for d in D["drives"]:
    m = drives == d
    bx.scatter(pred[m], res[m], s=7, marker="o", color=C1, alpha=0.85,
               edgecolor="none", zorder=4)
k, b = np.polyfit(pred, res, 1)
xs = np.array([pred.min() - 1, pred.max() + 1])
bx.plot(xs, k * xs + b, lw=0.9, color=C2)
bx.axhline(bias, lw=0.7, ls=":", color=C3)
bx.axhline(0, lw=0.5, color="#333333")
bx.text(0.03, 0.86, "dotted: mean $-$%.1f pts\nred: least-squares fit" % abs(bias),
        transform=bx.transAxes, fontsize=4.4, color="#333333", ha="left", va="top",
        linespacing=1.3)
bx.set_xlim(86, 99)
bx.set_ylim(-33, 2)
bx.set_xlabel("predicted share (%)", fontsize=6)
bx.set_ylabel("photometric $-$ predicted (pts)", fontsize=6)
bx.tick_params(labelsize=5.5, length=2)
bx.text(0.97, 0.05, "(b)", transform=bx.transAxes, fontsize=6.5,
        ha="right", va="bottom")

fig.subplots_adjust(left=0.11, right=0.985, bottom=0.19, top=0.96, wspace=0.42)
OUT.mkdir(exist_ok=True)
print("size before save", fig.get_size_inches())
fig.savefig(OUT / "fig_kitti.png")
plt.close(fig)

L = D["layers"]
print("bias %.2f points; residual slope %.2f pt per point" % (bias, k))
print("pearson %.3f spearman %.3f" % (L["pearson_surface"], L["spearman_surface"]))
print("wrote", OUT / "fig_kitti.png")
