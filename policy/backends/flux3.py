"""FLUX 3 Action (DROID checkpoint + our LoRA, merged) through LeRobot's ``flux3`` policy.

The DROID contract is 3 cameras (wrist/left/right 360x640), 8 state/action channels (7 joints +
gripper *closed* fraction) at 15 Hz. Our UR12e has 6 joints: channel 6 is padded with zero, and
the gripper is flipped (1 - opening). ``training/data/to_droid15.py`` applies the same mapping to the
training data.
"""
from __future__ import annotations

import os

import numpy as np

from .lerobot_base import LeRobotBackend


class Flux3Backend(LeRobotBackend):
    policy_cls_path = "lerobot.policies.flux3.modeling_flux3:Flux3Policy"

    def config_overrides(self, config) -> None:
        # KSI-030: the judged image ships NATTEN with the PyTorch flex-fna backend only.
        os.environ.setdefault("F3_NATTEN_BACKEND", self.cfg.get("natten_backend", "flex-fna"))
        config.video_vae_id = str(self.root / self.cfg.get("video_vae", "flux3/video_vae.safetensors"))
        config.text_encoder_id = str(self.root / self.cfg.get("text_encoder", "flux3/text_encoder"))
        config.trunk_weights = None
        config.attn_mode = "torch"
        config.compile_model = bool(self.cfg.get("compile", False))
        for key in ("num_inference_steps", "sampler", "guidance_scale"):
            if key in self.cfg:
                setattr(config, key, self.cfg[key])

    @property
    def fps(self) -> float:
        return float(self.policy.config.fps)

    def to_state(self, state: np.ndarray, target: np.ndarray) -> np.ndarray:
        return np.concatenate([state[:6], [0.0], [1.0 - state[6]]]).astype(np.float32)

    def from_action(self, act: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return act[:, :6], 1.0 - act[:, 7]

    def _frame(self, images, state, instruction):
        frame = super()._frame(images, state, instruction)
        n_obs = int(getattr(self.policy.config, "n_obs_steps", 1))
        if n_obs > 1:  # history checkpoints: the processor pads history from the first observation
            pass
        return frame
