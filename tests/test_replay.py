"""Geometry and table consistency checks for the revision replay."""
import csv
import json
from pathlib import Path

import numpy as np
import pytest

from tools import replay_geometry
from rigreuse import audit
import budget
import geom


RESULTS = Path(__file__).resolve().parents[1] / "results"


def table(number):
    path = RESULTS / "manuscript" / "tables" / f"table_{number}.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_compose_original_extrinsic_after_target_to_lidar():
    lidar_from_target = np.eye(4)
    lidar_from_target[:3, 3] = [1, 0, 0]
    cam_from_lidar = np.eye(4)
    cam_from_lidar[:2, :2] = [[0, -1], [1, 0]]
    pose, = geom.aligned_source_poses([{"T_Ci_R": cam_from_lidar}], lidar_from_target)
    u, v, _, inside = geom.project(np.array([[0, 0, 5]]), 10, 10, 10, 10, 20, 20, pose)
    assert inside[0]
    assert (u[0], v[0]) == pytest.approx((10, 12))


def test_depth_threshold_changes_both_visibility_pools():
    points = np.array([[0, 0, 10], [0, 0, 10.8]])
    camera = dict(fx=10, fy=10, cx=10, cy=10, W=20, H=20)
    pose = np.eye(4)
    for tol, floor, expected in [(0.03, 0.25, 1), (0.05, 0.4, 2)]:
        options = dict(nx=4, ny=4, dil=0, tol=tol, floor=floor)
        counts, finest = budget.corpus_map(points, [camera], [pose], **options)
        score = budget.serve(points, [camera], [pose], camera, pose, counts, finest, **options)
        assert counts.sum() == expected
        assert score["n"] == expected
        assert score["Y"] == 1


def test_average_ranks_for_tied_measurements():
    x, y = [0, 0, 1], [0, 1, 2]
    stats = replay_geometry.association(x, y)
    assert stats["rho"] == pytest.approx(np.sqrt(3) / 2)
    assert audit.spearman(x, y) == pytest.approx(stats["rho"])
    assert stats["p"] == pytest.approx(2 / 3)
    assert audit.perm_p(x, y) == pytest.approx(stats["p"])


def test_table3_uses_common_grid_for_exclusion():
    record = json.loads((RESULTS / "replay_geometry.json").read_text())
    row, = [x for x in record["V"] if x["settings"]["nx"] == 320 and x["settings"]["ny"] == 180]
    rows = table(3)
    assert len(rows) == len(row["full"]) == len(row["excluded"]) == 7
    for published, full, excluded in zip(rows, row["full"], row["excluded"]):
        assert float(published["Y (%)"]) == pytest.approx(100 * full, abs=0.05)
        assert float(published["Yown (%)"]) == pytest.approx(100 * excluded, abs=0.05)
        assert float(published["Δ (%)"]) == pytest.approx(100 * (full-excluded), abs=0.05)


def test_table8_uses_matched_predictions_and_measured_errors():
    record = json.loads((RESULTS / "replay_geometry.json").read_text())
    measured = np.array(record["measured"])
    rows = table(8)
    assert len(rows) == len(record["R2"]) == 7
    for line, result in zip(rows, record["R2"]):
        config = result["settings"]
        assert line["Grid"] == f"{config['nx']}×{config['ny']}"
        assert int(line["Dilation"]) == config["dil"]
        assert float(line["Depth tol."]) == config["tol"]
        assert float(line["Floor (m)"]) == config["floor"]
        error = np.asarray(result["full"]) - measured
        assert float(line["MAE (pts)"]) == pytest.approx(100 * np.abs(error).mean(), abs=0.005)
        assert float(line["Bias (pts)"]) == pytest.approx(100 * error.mean(), abs=0.005)
        assert float(line["Spearman"]) == pytest.approx(audit.spearman(result["full"], measured), abs=0.005)
