"""Re-time a Reality Check LeRobot dataset to the FLUX 3 Action DROID contract.

DROID checkpoint: 15 Hz, 3 cameras (wrist, left, right at 360x640), 8 state/action channels
(7 joint positions + gripper *closed* fraction), absolute joint commands. Our UR12e has 6 joints:
channel 6 is zero-padded; the gripper is flipped (1 - opening). Frames are resampled on a 15 Hz
grid: images nearest-in-time, state linearly interpolated, action = the next 15 Hz state (the
same "next absolute joint position" semantics as the 20 Hz source) with the gripper command kept.

    python -m training.data.to_droid15 --src /data/rc_mix --out /data/rc_mix_droid15 \
        [--key-map '{"observation.images.wrist":"observation.images.wrist_left"}']
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

SRC_FPS, DST_FPS = 20, 15
NAMES = ["joint_0", "joint_1", "joint_2", "joint_3", "joint_4", "joint_5", "joint_6_pad", "gripper_closed"]
VIDEO = {"dtype": "video", "shape": [360, 640, 3], "names": ["height", "width", "channels"]}


def to8(v7: np.ndarray) -> np.ndarray:
    v7 = np.atleast_2d(v7)
    return np.concatenate([v7[:, :6], np.zeros((len(v7), 1)), 1.0 - v7[:, 6:7]], axis=1).astype(np.float32)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo-id", default="local/rc-droid15")
    ap.add_argument("--key-map", default="{}", help="JSON: source feature key -> checkpoint key")
    ap.add_argument("--max-episodes", type=int, default=0)
    args = ap.parse_args()

    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    key_map = json.loads(args.key_map)
    k = lambda name: key_map.get(name, name)  # noqa: E731
    src = LeRobotDataset("local/src", root=Path(args.src))
    cams = ["observation.images.wrist", "observation.images.left", "observation.images.right"]
    features = {k("observation.state"): {"dtype": "float32", "shape": [8], "names": NAMES},
                k("action"): {"dtype": "float32", "shape": [8], "names": NAMES}}
    features.update({k(c): VIDEO for c in cams})
    dst = LeRobotDataset.create(args.repo_id, DST_FPS, features, root=Path(args.out),
                                robot_type="ur12e_robotiq_2f140_droid8", use_videos=True,
                                image_writer_threads=8)
    meta = src.meta
    n_eps = meta.total_episodes if not args.max_episodes else min(args.max_episodes, meta.total_episodes)
    for ep in range(n_eps):
        lo = int(meta.episodes["dataset_from_index"][ep])
        hi = int(meta.episodes["dataset_to_index"][ep])
        n = hi - lo
        tgrid = np.arange(0, (n - 1) / SRC_FPS, 1.0 / DST_FPS)
        if len(tgrid) < 3:
            continue
        rows = src.hf_dataset.select(range(lo, hi))
        state = np.stack([np.asarray(r) for r in rows["observation.state"]])
        action = np.stack([np.asarray(r) for r in rows["action"]])
        tsrc = np.arange(n) / SRC_FPS
        s15 = np.stack([np.interp(tgrid, tsrc, state[:, d]) for d in range(7)], 1)
        a15 = np.empty_like(s15)
        a15[:-1, :6] = s15[1:, :6]
        a15[-1, :6] = action[-1, :6]
        a15[:, 6] = np.interp(tgrid, tsrc, action[:, 6])
        task = src.meta.tasks.index[int(rows["task_index"][0])]
        for i, t in enumerate(tgrid):
            j = lo + int(round(t * SRC_FPS))
            item = src[min(j, hi - 1)]
            frame = {k("observation.state"): to8(s15[i])[0], k("action"): to8(a15[i])[0], "task": task}
            for c in cams:
                img = item[c]  # CHW float [0, 1]
                frame[k(c)] = (img.permute(1, 2, 0).numpy() * 255.0).round().astype(np.uint8)
            dst.add_frame(frame)
        dst.save_episode()
        print(f"episode {ep}: {n} -> {len(tgrid)} frames", flush=True)
    dst.finalize()


if __name__ == "__main__":
    main()
