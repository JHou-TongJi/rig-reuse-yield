"""Regression checks for held-out selection, optical gating and error denominators."""
import json
from pathlib import Path

import numpy as np

from tools.heldout_rgb import evaluate
from tools.revision_checks import ring_audit

ROOT = Path(__file__).resolve().parents[1]


def example():
    folder = ROOT/"data/synthetic"
    cams = json.loads((folder/"cameras.json").read_text())
    for c in cams:
        c["image"] = folder/c["image"]
    return np.load(folder/"points.npy"), cams


def test_translated_views_recover_plane_without_colour_error():
    points, cameras = example()
    rows = evaluate(points, cameras)
    assert len(rows) == 9
    assert all(r["anchors"] == r["supported"] == 960 for r in rows)
    assert all(r["pixels"] == 1536 and r["rgb_mae"] == 0 for r in rows)


def test_camera_cannot_supply_its_own_image():
    points,cameras = example()
    [r] = evaluate(points,cameras[:1],modes=(None,))
    assert r["anchors"] == 960 and r["supported"] == 0
    assert r["channels"] == 0 and r["rgb_mae"] is None


def test_ineligible_sources_do_not_supply_a_strict_target():
    points,cameras = example()
    cameras[0]["K"][0] *= 1.1
    free,strict,relaxed = evaluate(points,cameras)[:3]
    assert strict["supported"] == 0
    assert relaxed["supported"] == free["supported"] > 0


def test_checked_rings_close_and_match_reported_shares():
    import csv
    with (ROOT/"data/rig_source.csv").open() as f:
        fov = np.array([float(r["hfov_deg"]) for r in csv.DictReader(f)])
    data=json.loads((ROOT/"results/numbers.json").read_text())["relace_b"]
    for bound,expected in zip(("10","20","30"),(0.3634,0.4833,0.5229)):
        gap,worst=ring_audit(np.array(data[bound]["az"]),fov)
        assert gap == 0 and abs(worst-expected)<0.0001
