"""Check calibration, holdout denominators and independent ray visibility."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from simulated_remount import generate


def test_kitti_pair_counts_and_calibrated_transfer():
    data=json.loads((ROOT/"results/kitti_stereo.json").read_text())
    rows=data["rows"]
    assert .52 < data["baseline_m"] < .55
    assert len({(r["drive"],r["frame"],r["target"]) for r in rows}) == len(rows) == 48
    for r in rows:
        assert 0 < r["supported"] <= r["anchors"] < r["raster"]
        assert 0 < r["proxy_supported"] <= r["proxy_target"]
        assert r["absolute_error"] < r["same_pixel_error"]


def test_generated_remount_oracle_and_optics(tmp_path):
    rows=generate(tmp_path)
    stored=json.loads((ROOT/"data/simulated_remount/summary.json").read_text())
    assert rows==stored
    by_case={(r["target"],r["alpha"]):r for r in rows}
    identity=by_case["identity",1.]
    assert identity["anchors"]==identity["oracle_count"]==identity["estimated_count"]
    assert identity["rgb_mae"]==0
    for r in rows:
        assert r["estimated_count"]-r["oracle_count"]==r["false_positive"]-r["false_negative"]
    strict=by_case["translation_yaw_lens",1.]
    relaxed=by_case["translation_yaw_lens",1.25]
    assert strict["estimated_count"]==0 and strict["rgb_mae"] is None
    assert relaxed["false_positive"]>relaxed["false_negative"]>0
    mask=np.array(Image.open(tmp_path/"translation_yaw_visible.png"))
    assert set(np.unique(mask))=={0,255}
