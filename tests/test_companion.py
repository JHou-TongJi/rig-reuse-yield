"""The companion artefacts must reproduce the numbers the manuscript quotes."""
import pytest

from rigreuse import companion as C


def test_reference_paper_aggregates():
    import json
    d = json.load(open(C.C / "shifted_pose_21/report_21_cases.json", encoding="utf-8-sig"))
    obs = [d[b][n]["original_2px_coverage"] for b in C.BAND_MID for n in d[b]]
    gate = [d[b][n]["gate_filled_fraction_of_hole"] for b in C.BAND_MID for n in d[b]]
    locked = [d[b][n]["locked_pixels_modified"] for b in C.BAND_MID for n in d[b]]
    assert len(obs) == 21
    assert sum(obs) / 21 == pytest.approx(0.9824, abs=5e-5)
    assert sum(gate) / 21 == pytest.approx(0.4490, abs=5e-5)
    assert max(locked) == 0


def test_cross_camera_channel_is_small():
    k = C.kernel_vs_pipeline()
    lo, hi = k["mv_only_range"]
    assert 0.007 < lo < hi < 0.016


def test_surround_kernel_tracks_rigid_multiview():
    assert C.kernel_vs_pipeline()["surround_pearson"] > 0.95


def test_holes_scale_linearly_with_parallax_within_camera():
    s = C.shifted_pose()
    assert 0.9 < s["slope_mean"] < 1.15


def test_temporal_series():
    t = C.temporal20()
    assert t["n"] == 20
    assert t["mean"] == pytest.approx(0.9442, abs=5e-4)
    assert t["sd"] == pytest.approx(0.0044, abs=5e-4)


def test_telephoto_worst_over_80_frames():
    s = C.series80()
    assert min(s, key=lambda n: s[n]["mean"]) == "CAM_FRONT_NARROW"
