from rigreuse.rig import load, load_coverage


def test_seven_cameras():
    r = load()
    assert len(r) == 7


def test_theta_ordering():
    r = load()
    th = r.theta
    # the telephoto must be the sharpest, the surrounds the coarsest
    assert th.min() == th[r.names.index("CAM_FRONT_NARROW")]
    assert th.max() == th[r.names.index("CAM_BACK_LEFT")]


def test_coverage_has_both_rigs():
    c = load_coverage()
    assert set(c) == {"R1", "R2"}
    assert len(c["R1"]) == 7 and len(c["R2"]) == 7
    assert all(0 < v <= 1 for v in c["R1"].values())
