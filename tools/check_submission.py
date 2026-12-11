"""Recompute the paired comparisons reported in the WEVJ submission."""
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

records = Path(__file__).resolve().parents[1] / "results"
r2 = json.loads((records / "replay_geometry.json").read_text(encoding="utf-8"))
reference = dict(nx=480, ny=270, dil=2, tol=0.05, floor=0.40)
row, = (entry for entry in r2["R2"] if entry["settings"] == reference)
predicted = np.asarray(row["full"])
measured = np.asarray(r2["measured"])
assert predicted.shape == measured.shape == (7,)
mae = 100 * np.abs(predicted - measured).mean()
rho = spearmanr(predicted, measured).statistic
lower, upper = r2["rank_ci"]
print(f"Matched R2, 7 cameras: MAE {mae:.2f} pp, Spearman {rho:.2f}, saved 95% CI [{lower:.2f}, {upper:.2f}]")

print("Table 8. Matched R2 sensitivity across visibility settings")
for entry in r2["R2"]:
    coverage = np.asarray(entry["full"])
    mae = 100 * np.abs(coverage - measured).mean()
    rho = spearmanr(coverage, measured).statistic
    np.testing.assert_allclose([mae, rho], [100 * entry["mae"], entry["rho"]])
    print(f"  {entry['settings']}  MAE {mae:.2f} pp, Spearman {rho:.2f}")

cases = json.loads((records / "kitti_external.json").read_text(encoding="utf-8"))["rows"]
assert len({(r["drive"], r["frame"], r["target"]) for r in cases}) == len(cases) == 48
geometric = np.array([r["predicted"] for r in cases]) * 100
photometric = np.array([r["measured_surface"] for r in cases]) * 100
residual = photometric - geometric
rho = spearmanr(geometric, photometric).statistic
print(f"KITTI, 48 directed cases: geometric {geometric.mean():.1f}%, photometric {photometric.mean():.1f}%, "
      f"mean signed residual {residual.mean():.1f} pp, Spearman {rho:.2f}")
