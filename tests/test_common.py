import numpy as np

from policy.common import HOME_Q, MAX_JOINT_DELTA, TargetTracker, build_chunk, resample


def test_build_chunk_clamps_and_tracks():
    goal = HOME_Q + np.array([0.3, -0.02, 0, 0, 0, 0])
    acts, applied = build_chunk(HOME_Q, np.repeat(goal[None], 16, 0), np.zeros(16), 16)
    assert len(acts) == 16
    assert all(abs(v) <= MAX_JOINT_DELTA + 1e-12 for a in acts for v in a["values"])
    reached = HOME_Q + np.sum(applied, 0)
    assert np.allclose(reached, goal)


def test_tracker_applies_previous_chunk():
    tr = TargetTracker()
    ep = tr.begin("e1", 0, HOME_Q)
    acts, applied = build_chunk(ep.target, np.repeat((HOME_Q + 0.04)[None], 16, 0), np.ones(16), 16)
    tr.commit(ep, applied, 1.0)
    ep = tr.begin("e1", 16, HOME_Q + 0.04)
    assert np.allclose(ep.target, HOME_Q + 0.04)
    ep = tr.begin("e2", 0, HOME_Q)  # new episode resets to home
    assert np.allclose(ep.target, HOME_Q)


def test_resample_15_to_20():
    a = np.arange(32, dtype=float)[:, None]  # row k = time (k+1)/15
    out = resample(a, 15.0, 20.0, 16)
    assert out.shape == (16, 1)
    assert np.isclose(out[2, 0], (3 / 20) * 15 - 1)
