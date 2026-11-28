"""Common LeRobot loading/inference for the backends. Everything loads from the /weights snapshot."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np


class LeRobotBackend:
    """Loads ``<weights>/<path>`` with LeRobot and predicts an absolute action chunk.

    Subclasses map our observation to the checkpoint's state/camera layout and back.
    """

    uses_goal = False
    policy_cls_path = ""  # "module:Class"

    def __init__(self, root: Path, cfg: dict[str, Any]) -> None:
        self.root = Path(root)
        self.cfg = cfg
        self.path = self.root / cfg["path"]
        self.episode_id: str | None = None

    # -- hooks
    def config_overrides(self, config) -> None:
        pass

    def processor_overrides(self) -> dict[str, dict]:
        return {}

    def to_state(self, state: np.ndarray, target: np.ndarray) -> np.ndarray:
        return state

    def from_action(self, act: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return act[:, :6], act[:, 6]

    @property
    def fps(self) -> float:
        return float(self.cfg.get("fps", 20.0))

    # -- lifecycle
    def load(self) -> None:
        import importlib

        import torch
        from lerobot.configs.policies import PreTrainedConfig
        from lerobot.policies.factory import make_pre_post_processors

        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        mod, cls = self.policy_cls_path.split(":")
        policy_cls = getattr(importlib.import_module(mod), cls)
        config = PreTrainedConfig.from_pretrained(str(self.path))
        config.device = self.device
        self.config_overrides(config)
        self.policy = policy_cls.from_pretrained(str(self.path), config=config)
        self.policy.to(self.device).eval()
        overrides = {"device_processor": {"device": self.device}}
        overrides.update(self.processor_overrides())
        self.pre, self.post = make_pre_post_processors(self.policy.config, pretrained_path=str(self.path),
                                                       preprocessor_overrides=overrides)
        self.camera_keys = self._camera_keys()
        self._warmup()

    def _camera_keys(self) -> dict[str, str]:
        if self.cfg.get("camera_keys"):
            return dict(self.cfg["camera_keys"])
        keys = list(self.policy.config.image_features)
        mapping = {}
        for view in ("wrist", "left", "right"):
            match = [k for k in keys if view in k.split(".")[-1]]
            if not match:
                raise ValueError(f"checkpoint has no camera for view {view!r}: {keys}")
            mapping[view] = match[0]
        return mapping

    def _warmup(self) -> None:
        img = np.zeros((360, 640, 3), np.uint8)
        state = np.zeros(7, np.float32)
        for _ in range(int(self.cfg.get("warmup", 2))):
            self.predict({v: img for v in ("wrist", "left", "right")}, None, state, np.zeros(6),
                         "warmup", "warmup", None)
        self.episode_id = None

    def _frame(self, images: dict[str, np.ndarray], state: np.ndarray, instruction: str) -> dict[str, Any]:
        torch = self.torch
        frame: dict[str, Any] = {"observation.state": torch.from_numpy(np.asarray(state, np.float32)),
                                 "task": instruction}
        for view, key in self.camera_keys.items():
            frame[key] = torch.from_numpy(images[view]).permute(2, 0, 1).float().div_(255.0)
        return frame

    def predict(self, images, goal, state, target, instruction, task_id, episode):
        torch = self.torch
        ep_id = getattr(episode, "episode_id", None)
        if ep_id != self.episode_id:
            self.episode_id = ep_id
            self.policy.reset()
            for pipe in (self.pre, self.post):
                if hasattr(pipe, "reset"):
                    pipe.reset()
        batch = self.pre(self._frame(images, self.to_state(state, target), instruction))
        with torch.inference_mode():
            chunk = self.policy.predict_action_chunk(batch)
            chunk = self.post(chunk)
        act = chunk.detach().float().cpu().numpy().reshape(-1, chunk.shape[-1])
        joints, gripper = self.from_action(act)
        return joints.astype(np.float64), gripper.astype(np.float64), self.fps
