"""X-VLA-0.9B fine-tuned on the Reality Check dataset (7-D absolute joints + gripper, 20 Hz)."""
from __future__ import annotations

from .lerobot_base import LeRobotBackend


class XVLABackend(LeRobotBackend):
    policy_cls_path = "lerobot.policies.xvla.modeling_xvla:XVLAPolicy"

    def config_overrides(self, config) -> None:
        tok = self.root / self.cfg.get("tokenizer", "xvla/tokenizer")
        if tok.is_dir():
            config.tokenizer_name = str(tok)
        if "num_denoising_steps" in self.cfg:
            config.num_denoising_steps = int(self.cfg["num_denoising_steps"])

    def processor_overrides(self) -> dict[str, dict]:
        tok = self.root / self.cfg.get("tokenizer", "xvla/tokenizer")
        return {"tokenizer_processor": {"tokenizer_name": str(tok)}} if tok.is_dir() else {}
