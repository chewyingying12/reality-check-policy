"""Reality Check policy entry point (manifest: ``policy.rc_policy:RCPolicy``).

``/weights/rc_policy.json`` selects the backend and its settings, for example::

    {"backend": "flux3", "path": "flux3/policy", "n_exec": 16}
    {"backend": "xvla",  "path": "xvla/policy",  "n_exec": 16}

Backends return absolute joint targets (T, 6) and gripper opening (T,) at their own control rate;
this class resamples to 20 Hz, converts them to joint deltas against the tracked commanded target
and returns an ``action_chunk``.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from rc_sdk.policy import Policy

from .common import CONTROL_HZ, MAX_CHUNK, TargetTracker, build_chunk, decode_views, resample


def weights_dir() -> Path:
    return Path(os.environ.get("RC_WEIGHTS_DIR") or "/weights")


def _make_backend(name: str):
    if name == "flux3":
        from .backends.flux3 import Flux3Backend
        return Flux3Backend
    if name == "xvla":
        from .backends.xvla import XVLABackend
        return XVLABackend
    if name == "hold":
        from .backends.hold import HoldBackend
        return HoldBackend
    raise ValueError(f"unknown backend {name!r}")


class RCPolicy(Policy):
    def load(self) -> None:
        root = weights_dir()
        cfg_path = root / "rc_policy.json"
        if not cfg_path.is_file():
            raise FileNotFoundError(f"{cfg_path} missing: the weights snapshot must contain rc_policy.json")
        self.cfg = json.loads(cfg_path.read_text())
        self.n_exec = int(self.cfg.get("n_exec", MAX_CHUNK))
        backend_cls = _make_backend(self.cfg["backend"])
        t0 = time.time()
        self.backend = backend_cls(root, self.cfg)
        self.backend.load()
        print(f"[rc_policy] {self.cfg['backend']} loaded in {time.time() - t0:.1f}s", flush=True)
        self.tracker = TargetTracker()

    def act(self, obs: dict[str, Any]) -> dict[str, Any]:
        key = (obs["episode_id"], int(obs["step"]))
        if key in self.tracker.memo:
            return self.tracker.memo[key]
        proprio = obs["proprio"]
        ep = self.tracker.begin(obs["episode_id"], int(obs["step"]), proprio["joint_pos"])
        images = decode_views(obs["images"])
        goal = decode_views(obs["goal"]) if self.backend.uses_goal else None
        state = np.asarray(list(proprio["joint_pos"]) + [proprio["gripper"]], dtype=np.float32)
        joints, gripper, hz = self.backend.predict(
            images=images, goal=goal, state=state, target=ep.target.copy(),
            instruction=obs["instruction"], task_id=obs["task_id"], episode=ep)
        need = min(self.n_exec, MAX_CHUNK)
        traj = resample(np.concatenate([joints, gripper[:, None]], axis=1), hz, CONTROL_HZ, need)
        actions, applied = build_chunk(ep.target, traj[:, :6], traj[:, 6], need)
        self.tracker.commit(ep, applied, actions[-1]["gripper"])
        out = actions[0] if len(actions) == 1 else {"type": "action_chunk", "actions": actions}
        self.tracker.memo[key] = out
        return out
