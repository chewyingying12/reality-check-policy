"""Shared, model-agnostic helpers: JPEG decoding, commanded-target tracking and chunk building.

The arm follows a commanded joint target that the observation does not include (docs/api.md,
"How actions move the arm"). Models predict absolute joint positions; we turn them into
``joint_delta`` increments relative to the tracked target, clamped exactly as the runner does.
"""
from __future__ import annotations

import base64
import io
from dataclasses import dataclass, field
from typing import Any, Sequence

import numpy as np

HOME_Q = np.array([-2.932028, -1.278959, -2.076159, -1.365526, 1.570474, 0.615173307])
MAX_JOINT_DELTA = 0.05
JOINT_LIMIT = np.array([6.28319, 6.28319, 2.792526803190927, 6.28319, 6.28319, 6.28319])
MAX_CHUNK = 16
CONTROL_HZ = 20.0
CAMERA_VIEWS = ("wrist", "left", "right")
# Re-anchor the tracked target on the measured joints when they disagree by more than this
# (contact, or a step the simulator scaled for TCP/elbow speed).
RESYNC_RAD = 0.25


def decode_jpeg(payload: str) -> np.ndarray:
    """Base64 JPEG -> HxWx3 uint8 RGB."""
    from PIL import Image

    with Image.open(io.BytesIO(base64.b64decode(payload))) as img:
        return np.asarray(img.convert("RGB"), dtype=np.uint8)


def decode_views(views: dict[str, str]) -> dict[str, np.ndarray]:
    return {v: decode_jpeg(views[v]) for v in CAMERA_VIEWS}


def clamp_step(target: np.ndarray, delta: np.ndarray) -> np.ndarray:
    """The increment the runner would actually add (per-step clamp, then joint-target limits)."""
    delta = np.clip(delta, -MAX_JOINT_DELTA, MAX_JOINT_DELTA)
    return np.clip(target + delta, -JOINT_LIMIT, JOINT_LIMIT) - target


def resample(actions: np.ndarray, src_hz: float, dst_hz: float, n_out: int) -> np.ndarray:
    """Linearly resample a (T, D) chunk whose row k is the command for time (k+1)/src_hz."""
    if abs(src_hz - dst_hz) < 1e-6:
        return actions[:n_out]
    t_src = (np.arange(len(actions)) + 1) / src_hz
    t_dst = (np.arange(n_out) + 1) / dst_hz
    t_dst = np.minimum(t_dst, t_src[-1])
    return np.stack([np.interp(t_dst, t_src, actions[:, d]) for d in range(actions.shape[1])], axis=1)


def build_chunk(target: np.ndarray, abs_joints: np.ndarray, gripper: np.ndarray,
                n_exec: int) -> tuple[list[dict[str, Any]], list[np.ndarray]]:
    """Absolute joint targets (T, 6) + gripper (T,) -> up to ``n_exec`` joint_delta actions.

    Returns the actions and the increments the runner will apply, for target tracking.
    """
    n = max(1, min(n_exec, MAX_CHUNK, len(abs_joints)))
    actions, applied = [], []
    t = target.copy()
    for k in range(n):
        inc = clamp_step(t, abs_joints[k] - t)
        t = t + inc
        applied.append(inc)
        actions.append({"type": "joint_delta",
                        "values": [float(x) for x in inc],
                        "gripper": float(np.clip(gripper[k], 0.0, 1.0))})
    return actions, applied


@dataclass
class EpisodeState:
    episode_id: str
    target: np.ndarray = field(default_factory=lambda: HOME_Q.copy())
    last_step: int = 0
    pending: list[np.ndarray] = field(default_factory=list)  # increments of the last returned chunk
    gripper: float = 1.0
    history: list[dict[str, Any]] = field(default_factory=list)  # per-call memory for history models


class TargetTracker:
    """Reconstructs the commanded target from the chunks this policy returned."""

    def __init__(self) -> None:
        self.ep: EpisodeState | None = None
        self.memo: dict[tuple[str, int], dict[str, Any]] = {}

    def begin(self, episode_id: str, step: int, joint_pos: Sequence[float]) -> EpisodeState:
        if self.ep is None or self.ep.episode_id != episode_id or step == 0 or step < self.ep.last_step:
            self.ep = EpisodeState(episode_id)
            self.memo.clear()
            if step != 0:  # joined mid-episode: best estimate is the measured pose
                self.ep.target = np.asarray(joint_pos, dtype=float).copy()
        ep = self.ep
        applied = min(max(step - ep.last_step, 0), len(ep.pending))
        for inc in ep.pending[:applied]:
            ep.target = ep.target + inc
        ep.pending = []
        ep.last_step = step
        measured = np.asarray(joint_pos, dtype=float)
        if np.max(np.abs(ep.target - measured)) > RESYNC_RAD:
            ep.target = measured.copy()
        return ep

    def commit(self, ep: EpisodeState, applied: list[np.ndarray], gripper: float) -> None:
        ep.pending = applied
        ep.gripper = gripper
