"""Scripted expert for Reality Check tabletop tasks, using the simulator's privileged state.

Pick: top-down grasp chosen from the part's kind and start pose. Place: the engine's own seated pose
for each goal (``TabletopEnv.seated_pose``), reached through the measured part-in-gripper transform,
over the part's symmetries. Moves are Cartesian, interpolated and solved with DLS IK, and sent as
clamped joint increments on the commanded target, exactly like a policy would.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import mujoco
import numpy as np

from rc_engine.schema import JointDelta

from .ik import IK, rot_err

DT = 0.05
MAX_INC = 0.05
DOWN = np.array([0.0, 0.0, -1.0])
TRANSPORT_Z = 0.27
OPEN, CLOSED = 1.0, 0.0
# The Robotiq pads sit ~0.081 m beyond `gripperframe` along +Z (pad half-length 0.033). Pinch near
# the lower pad edge so lying parts can be reached without driving the fingertips into the table.
PINCH = 0.100
FINGERTIP = 0.114
TABLE_CLEAR = 0.003


class PlanFailed(RuntimeError):
    pass


def quat2mat(q: np.ndarray) -> np.ndarray:
    m = np.empty(9)
    mujoco.mju_quat2Mat(m, np.asarray(q, float))
    return m.reshape(3, 3)


def rot_axis(axis: np.ndarray, ang: float) -> np.ndarray:
    q = np.empty(4)
    mujoco.mju_axisAngle2Quat(q, np.asarray(axis, float), ang)
    return quat2mat(q)


def slerp_rot(r0: np.ndarray, r1: np.ndarray, t: float) -> np.ndarray:
    v = rot_err(r0, r1)
    ang = np.linalg.norm(v)
    if ang < 1e-9:
        return r1.copy()
    return rot_axis(v / ang, ang * t) @ r0


def frame_from(y: np.ndarray, z: np.ndarray = DOWN) -> np.ndarray:
    """Gripper rotation with approach +Z = z and finger opening +Y ⟂ z, close to y."""
    z = z / np.linalg.norm(z)
    y = y - np.dot(y, z) * z
    if np.linalg.norm(y) < 1e-6:
        y = np.cross(z, [1.0, 0.0, 0.0])
    y = y / np.linalg.norm(y)
    return np.column_stack([np.cross(y, z), y, z])


@dataclass
class Trace:
    actions: list[JointDelta] = field(default_factory=list)
    success: bool = False
    done: bool = False
    score: float = 0.0
    reason: str = ""


class Expert:
    def __init__(self, env, rng: np.random.Generator | None = None,
                 speed: float = 0.30, rot_speed: float = 1.6, max_steps: int = 1150) -> None:
        self.env = env
        self.ik = IK(env.model, env.tip)
        self.rng = rng or np.random.default_rng(0)
        # Mild per-episode speed randomization gives the data some diversity.
        self.speed = speed * float(self.rng.uniform(0.8, 1.2))
        self.rot_speed = rot_speed
        self.max_steps = max_steps
        self.trace = Trace()
        self.grip = OPEN

    # ------------------------------------------------------------------ low level
    def _step(self, q_des: np.ndarray, grip: float) -> None:
        if self.trace.done:
            raise StopIteration
        if len(self.trace.actions) >= self.max_steps:
            raise PlanFailed("step budget")
        inc = np.clip(q_des - self.env.target, -MAX_INC, MAX_INC)
        act = JointDelta(values=tuple(float(x) for x in inc), gripper=float(grip))
        res = self.env.step(act)
        self.trace.actions.append(act)
        self.grip = grip
        if res.done:
            self.trace.done, self.trace.success, self.trace.score = True, bool(res.success), float(res.score)
            raise StopIteration

    def tcp_target(self) -> tuple[np.ndarray, np.ndarray]:
        return self.ik.fk(self.env.target)

    def move(self, pos: np.ndarray, rot: np.ndarray, grip: float | None = None, speed: float | None = None,
             settle: int = 2) -> None:
        grip = self.grip if grip is None else grip
        p0, r0 = self.tcp_target()
        dist = np.linalg.norm(pos - p0)
        ang = np.linalg.norm(rot_err(r0, rot))
        n = int(max(dist / ((speed or self.speed) * DT), ang / (self.rot_speed * DT), 1))
        q = self.env.target.copy()
        for i in range(1, n + 1):
            t = i / n
            t = 0.5 - 0.5 * math.cos(math.pi * t)  # smooth start/stop
            q, ok = self.ik.solve(q, p0 + t * (pos - p0), slerp_rot(r0, rot, t))
            if not ok and i == n:
                raise PlanFailed("ik")
            while np.max(np.abs(q - self.env.target)) > MAX_INC + 1e-9:
                self._step(q, grip)
            self._step(q, grip)
        for _ in range(settle):
            self._step(q, grip)

    def gripper(self, value: float, steps: int = 14) -> None:
        q = self.env.target.copy()
        for _ in range(steps):
            self._step(q, value)

    # ------------------------------------------------------------------ grasping
    def _grasp_pose(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        env = self.env
        part = env._parts[name].part
        pos, rot = env.part_pose(name)
        _, r_now = self.tcp_target()
        if part.shape == "bolt":
            pts = env.bolt_points(name)
            axis = pts["axis"]
            if abs(axis[2]) > 0.85:  # standing on its head: grip the shank from above
                g = pts["tip"] + 0.45 * (pts["under_head"] - pts["tip"])
                y = r_now[:, 1]
            else:  # lying or leaning: across the shank, between head and tip
                g = 0.5 * (pts["under_head"] + pts["tip"])
                y = np.cross(DOWN, axis)
        elif part.shape == "nut":
            g = pos.copy()
            ax = rot[:, 2]
            y = rot[:, 0] if abs(ax[2]) > 0.7 else ax  # lying: across flats; on edge: across faces
        else:  # washer: across the outer diameter
            g = pos.copy()
            y = r_now[:, 1]
        g[2] = max(g[2], TABLE_CLEAR + FINGERTIP - PINCH)
        r = frame_from(y)
        # Fingers are symmetric: take the yaw (±Y) closest to the current wrist.
        r_alt = frame_from(-r[:, 1])
        if np.linalg.norm(rot_err(r_now, r_alt)) < np.linalg.norm(rot_err(r_now, r)):
            r = r_alt
        return g - r[:, 2] * PINCH, r

    def pick(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        g, r = self._grasp_pose(name)
        self.move(g + [0, 0, 0.12], r, OPEN)
        self.move(g + [0, 0, 0.03], r, OPEN, speed=0.12)
        self.move(g, r, OPEN, speed=0.06, settle=4)
        self.gripper(CLOSED)
        self.move(g + [0, 0, 0.06], r, CLOSED, speed=0.10)
        p_tcp, r_tcp = self.ik.fk(self.env.data.qpos[:6].copy())
        p_part, r_part = self.env.part_pose(name)
        if p_part[2] < 0.025 and np.linalg.norm(p_part[:2] - p_tcp[:2]) > 0.05:
            raise PlanFailed("grasp missed")
        # Part pose in the gripper frame.
        return r_tcp.T @ (p_part - p_tcp), r_tcp.T @ r_part

    # ------------------------------------------------------------------ placing
    def _symmetries(self, name: str, seat_kind: str) -> list[np.ndarray]:
        shape = self.env._parts[name].part.shape
        if shape == "bolt":
            out = [rot_axis([1, 0, 0], math.radians(a)) for a in range(0, 360, 30)]
            if seat_kind == "tray":  # either end first
                out += [rot_axis([0, 0, 1], math.pi) @ s for s in out]
            return out
        if shape == "nut":
            base = [rot_axis([0, 0, 1], math.radians(a)) for a in range(0, 360, 60)]
            return base + [rot_axis([1, 0, 0], math.pi) @ s for s in base]
        return [rot_axis([0, 0, 1], math.radians(a)) for a in range(0, 360, 30)]

    def place(self, goal, slot: int, slots: int, in_hand: tuple[np.ndarray, np.ndarray]) -> None:
        env = self.env
        p_in, r_in = in_hand
        seat_kind = env.seats[goal.seat].kind if goal.seat else "on"
        p_des, q_des = env.seated_pose(goal, slot, slots)
        r_des = quat2mat(q_des)
        _, r_now = self.tcp_target()
        best = None
        for s in self._symmetries(goal.part, seat_kind):
            r_part = r_des @ s if self.env._parts[goal.part].part.shape != "bolt" or seat_kind != "tray" else s @ r_des
            r_g = r_part @ r_in.T
            cost = np.linalg.norm(rot_err(r_now, r_g)) + 3.0 * max(0.0, r_g[2, 2] + 0.2)
            if best is None or cost < best[0]:
                best = (cost, r_g)
        r_g = best[1]
        p_g = p_des - r_g @ p_in
        lift = 0.05 if seat_kind == "tray" else 0.035
        transport = max(TRANSPORT_Z, p_g[2] + 0.08)
        p_now, _ = self.tcp_target()
        self.move(np.array([p_now[0], p_now[1], transport]), r_now, CLOSED)
        self.move(np.array([p_g[0], p_g[1], transport]), r_g, CLOSED)
        self.move(p_g + [0, 0, lift + 0.04], r_g, CLOSED, speed=0.12)
        self.move(p_g + [0, 0, 0.004 if seat_kind != "tray" else lift], r_g, CLOSED, speed=0.05, settle=4)
        self.gripper(OPEN, steps=12)
        p_now, r_now = self.tcp_target()
        self.move(p_now + [0, 0, 0.10], r_now, OPEN, speed=0.15)

    # ------------------------------------------------------------------ episode
    def run(self) -> Trace:
        env = self.env
        slots = env._tray_slots()
        try:
            for goal in env.task.goals:
                in_hand = self.pick(goal.part)
                self.place(goal, *slots.get(goal.part, (0, 1)), in_hand)
            p_now, r_now = self.tcp_target()
            self.move(np.array([p_now[0], p_now[1], TRANSPORT_Z]), r_now, OPEN)
            for _ in range(20):
                self._step(env.target.copy(), OPEN)
            self.trace.reason = "no success"
        except StopIteration:
            self.trace.reason = "done"
        except PlanFailed as exc:
            self.trace.reason = str(exc)
        return self.trace
