"""No-model backend: holds the commanded target with the gripper open. For self-tests and dry runs."""
from __future__ import annotations

import numpy as np


class HoldBackend:
    uses_goal = False

    def __init__(self, root, cfg) -> None:
        self.cfg = cfg

    def load(self) -> None:
        pass

    def predict(self, images, goal, state, target, instruction, task_id, episode):
        n = int(self.cfg.get("n_exec", 16))
        return np.repeat(target[None], n, 0), np.ones(n), 20.0
