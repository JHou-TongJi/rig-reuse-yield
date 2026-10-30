"""The lacing kernel is a closed-form identity, so it admits exact tests."""
import numpy as np
import pytest

from rigreuse import lacing as L
from rigreuse.rig import load, load_coverage


def test_uniform_ring_matches_closed_form():
    """A uniform ring gives sigma = min(1, 2rho/(1+rho)): the union over BOTH
    adjacent neighbours.  (One neighbour alone contributes rho/(1+rho).)"""
    for n in (4, 5, 6, 7, 8, 10):
        for rho in (0.0, 0.1, 0.3, 0.6):
            w = 360.0 * (1 + rho) / n
            az = np.arange(n) * 360.0 / n
            fov = np.full(n, w)
            sh = L.all_shares(az, fov)
            want = min(1.0, 2 * rho / (1 + rho))
            assert np.allclose(sh, want, atol=1e-12), (n, rho, sh)


def test_single_neighbour_share():
    """Serving set restricted to one neighbour recovers rho/(1+rho)."""
    n, rho = 7, 0.4
    w = 360.0 * (1 + rho) / n
    az = np.arange(n) * 360.0 / n
    fov = np.full(n, w)
    # keep only the next camera clockwise as a possible server
    share = L.share(az, fov, 0, exclude=[j for j in range(n) if j not in (0, 1)])
    assert share == pytest.approx(rho / (1 + rho), abs=1e-12)


def test_share_is_bounded():
    rng = np.random.default_rng(0)
    for _ in range(200):
        n = rng.integers(3, 10)
        az = rng.uniform(0, 360, n)
        fov = rng.uniform(10, 120, n)
        sh = L.all_shares(az, fov)
        assert np.all(sh >= -1e-12) and np.all(sh <= 1 + 1e-12)


def test_identical_cameras_are_fully_shared():
    az = np.array([10.0, 10.0])
    fov = np.array([80.0, 80.0])
    assert L.share(az, fov, 0) == pytest.approx(1.0)


def test_opposed_cameras_are_not_shared():
    az = np.array([0.0, 180.0])
    fov = np.array([60.0, 60.0])
    assert L.share(az, fov, 0) == pytest.approx(0.0)


def test_wraps_across_zero():
    """A union that straddles 0 deg must not lose the wrapped arc."""
    az = np.array([350.0, 10.0])
    fov = np.array([40.0, 40.0])
    # camera 0 covers [330, 370]; camera 1 covers [-10, 50] = [350, 410].
    # Their overlap is [350, 370], i.e. 20 of camera 0's 40 degrees.
    assert L.share(az, fov, 0) == pytest.approx(20.0 / 40.0)


def test_measured_rig_redundancy_matches_shipped_report():
    """The shipped rig must reproduce the values in the manuscript."""
    rig = load()
    sh = L.all_shares(rig.yaw, rig.hfov)
    assert sh.mean() == pytest.approx(0.5885, abs=5e-4)
    assert sh.max() - sh.min() == pytest.approx(0.765, abs=5e-3)


def test_adequacy_is_monotone():
    theta = np.array([0.043, 0.028, 0.023, 0.0076])
    assert L.served_by(theta, 0) == 4
    assert L.served_by(theta, 1) == 3
    assert L.served_by(theta, 2) == 2
    assert L.served_by(theta, 3) == 1


def test_fov_for_union_inverts_uniform_share():
    for s in (0.2, 0.5, 0.75):
        w = L.fov_for_union(s, 7)
        rho = 7 * w / 360 - 1
        assert 2 * rho / (1 + rho) == pytest.approx(s, abs=1e-12)


def test_gaps_sum_to_360():
    rig = load()
    g = L.gaps(rig.yaw)
    assert sum(x["gap"] for x in g) == pytest.approx(360.0, abs=1e-9)


def test_bounded_relacing_improves_worst_camera():
    from rigreuse.relace import relace
    r = relace(10, starts=60)
    assert r["min"] > r["min_as_built"] + 0.10
    assert abs(r["move"]).max() <= 10 + 1e-9
