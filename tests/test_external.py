"""Checks on the external-rig validation (Section 5.12, Table 10c).

These tests do not need the KITTI archive, which is not redistributed. They
check the released summary for internal consistency and for the properties the
manuscript claims about it, so that a change to the analysis that broke one of
those claims would fail the suite.
"""
import json
from pathlib import Path

import pytest

RESULTS = Path(__file__).resolve().parents[1] / "results" / "kitti_external.json"


@pytest.fixture(scope="module")
def report():
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_case_count(report):
    assert report["summary"]["n"] == len(report["rows"])
    assert report["summary"]["n"] == 48


def test_three_tiers_nest_in_every_case(report):
    """Kernel >= geometry >= photometry, case by case, not merely on average."""
    for row in report["rows"]:
        assert 0.0 <= row["measured"] <= row["predicted"] <= 1.0


def test_layer_means_match_the_manuscript(report):
    layers = report["layers"]
    assert layers["kernel_share"] == pytest.approx(1.0)
    assert layers["geometry_mean"] == pytest.approx(0.934, abs=5e-4)
    assert layers["photometric_mean"] == pytest.approx(0.732, abs=5e-4)
    assert layers["nested_all_cases"] is True


def test_warp_beats_same_pixel_reuse(report):
    """The photometric test would be vacuous if the warp were no better than copying."""
    s = report["summary"]
    assert s["warp_mae"] < s["direct_mae"]
    assert s["warp_beats_direct"] == pytest.approx(0.377, abs=5e-3)


def test_agreement_is_positive_but_not_perfect(report):
    layers = report["layers"]
    assert 0.4 < layers["pearson_geom_vs_photo"] < 0.9
    assert 0.4 < layers["spearman_geom_vs_photo"] < 0.9


def test_robustness_never_closes_the_gap(report):
    """Every visibility setting keeps the nesting and a positive bias."""
    for name, row in report["robustness"].items():
        assert row["bias"] > 0.10, name
        assert row["measured"] < row["predicted"], name


def test_baseline_matches_kitti_stereo(report):
    """The KITTI colour stereo baseline is 0.537 m in the published calibration."""
    assert report["summary"]["baseline_m"] == pytest.approx(0.533, abs=5e-3)
