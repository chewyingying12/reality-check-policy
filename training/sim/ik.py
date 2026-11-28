"""Damped-least-squares IK for the simulator's UR12e ``gripperframe`` site (MuJoCo, world frame)."""
from __future__ import annotations

import mujoco
import numpy as np

ARM = 6


def rot_err(r_cur: np.ndarray, r_des: np.ndarray) -> np.ndarray:
    """Axis-angle vector rotating r_cur onto r_des, world frame."""
    q_cur, q_des, q_err = np.empty(4), np.empty(4), np.empty(4)
    mujoco.mju_mat2Quat(q_cur, r_cur.ravel())
    mujoco.mju_mat2Quat(q_des, r_des.ravel())
    neg = np.empty(4)
    mujoco.mju_negQuat(neg, q_cur)
    mujoco.mju_mulQuat(q_err, q_des, neg)
    v = np.empty(3)
    mujoco.mju_quat2Vel(v, q_err, 1.0)
    return v


class IK:
    def __init__(self, model: mujoco.MjModel, site: int) -> None:
        self.m = model
        self.d = mujoco.MjData(model)
        self.site = site
        self.jp = np.zeros((3, model.nv))
        self.jr = np.zeros((3, model.nv))
        self.lo = model.jnt_range[:ARM, 0].copy()
        self.hi = model.jnt_range[:ARM, 1].copy()

    def fk(self, q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        self.d.qpos[:ARM] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)
        return self.d.site_xpos[self.site].copy(), self.d.site_xmat[self.site].reshape(3, 3).copy()

    def solve(self, q0: np.ndarray, pos: np.ndarray, rot: np.ndarray, iters: int = 60,
              tol_p: float = 1e-3, tol_r: float = 1e-2, damping: float = 1e-3) -> tuple[np.ndarray, bool]:
        q = np.array(q0, dtype=float)
        for _ in range(iters):
            p, r = self.fk(q)
            err = np.concatenate([pos - p, rot_err(r, rot)])
            if np.linalg.norm(err[:3]) < tol_p and np.linalg.norm(err[3:]) < tol_r:
                return q, True
            mujoco.mj_jacSite(self.m, self.d, self.jp, self.jr, self.site)
            j = np.vstack([self.jp[:, :ARM], self.jr[:, :ARM]])
            dq = j.T @ np.linalg.solve(j @ j.T + damping * np.eye(6), err)
            n = np.max(np.abs(dq))
            if n > 0.2:
                dq *= 0.2 / n
            q = np.clip(q + dq, self.lo, self.hi)
        p, r = self.fk(q)
        ok = np.linalg.norm(pos - p) < 5 * tol_p and np.linalg.norm(rot_err(r, rot)) < 5 * tol_r
        return q, ok
