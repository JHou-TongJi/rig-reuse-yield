"""Recompute the optical counts, signed pitch sweep and policy checks for the WEVJ revision."""
import csv
import json
import math
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


def optics():
    with (ROOT / "data/rig_source.csv").open(encoding="utf-8-sig", newline="") as stream:
        cameras = list(csv.DictReader(stream))
    angles = [1 / float(camera["fx"]) for camera in cameras]
    counts = {alpha: [sum(source <= alpha * target for source in angles) for target in angles]
              for alpha in (1., 1.05, 1.1, 1.25, 1.5, 2.)}
    return cameras, angles, counts


def pitch():
    record = load("pitch_local_x.json")
    for alpha in ("1.0", "1.25"):
        for angle in (-10, -5, -2, 0, 2, 5, 10):
            cameras = record[str(angle)][alpha]
            assert len(cameras) == 7
            yield alpha, angle, [100 * mean(cameras), *(100 * value for value in cameras)]


def check():
    cameras, angles, counts = optics()
    saved = load("rev14.json")["served_by_alpha"]
    for alpha, row in counts.items():
        assert row == saved[str(alpha)]
    screen = load("certificate.json")["cameras"]
    for i, (camera, target) in enumerate(zip(cameras, screen, strict=True)):
        assert camera["camera"] == target["name"]
        count = counts[1.25][i]
        assert count == target["served_by_alpha_eval"]
        passed = target["yaw_margin"] >= 10 and target["height_margin"] >= .2 and target["kmax_alpha"]["1.25"] >= 1.05
        expected = "ORPHANED" if count < 2 else "SERVABLE" if passed else "MARGINAL"
        assert expected == target["verdict"]
    print("Table 1, optical-axis sampling (degrees/pixel):", [round(math.degrees(t), 5) for t in angles])
    print("Table 8b, counts in source-table order:", counts)
    print("Table 11b: alpha, signed pitch (degrees), macro mean, seven target yields (%)")
    for alpha, angle, values in pitch():
        print(alpha, angle, *(f"{v:.2f}" for v in values))
    print("Table 14:", [r["verdict"] for r in screen])


if __name__ == "__main__":
    check()
