"""Generate scripted-expert demonstrations in the public simulator as a LeRobot v3 dataset.

Same schema as ``w3joe/reality-check-dataset`` (20 Hz; wrist/left/right 640x360; 7-D state;
action = next absolute joint positions + gripper command), so real and sim data train together.

Each (task, seed) is first planned headless (fast); only successful plans are replayed with
rendering and recorded (the simulator is deterministic for a seed and action sequence).

    MUJOCO_GL=egl python -m training.sim.generate --out /data/sim/shard0 --tasks all \
        --episodes-per-task 12 --shard 0 --num-shards 8 --profile wide
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import time
from pathlib import Path

import numpy as np

from rc_engine.tasks import variation
from rc_engine.tasks.tabletop import TabletopEnv

from .expert import Expert
from .tasks import all_task_ids, get_task

FPS = 20
JOINTS = ["shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint",
          "wrist_3_joint"]
VIDEO = {"dtype": "video", "shape": [360, 640, 3], "names": ["height", "width", "channels"]}
FEATURES = {
    "observation.state": {"dtype": "float32", "shape": [7], "names": JOINTS + ["gripper_opening"]},
    "observation.velocity": {"dtype": "float32", "shape": [6], "names": JOINTS},
    "action": {"dtype": "float32", "shape": [7], "names": JOINTS + ["gripper_opening"]},
    "next.done": {"dtype": "bool", "shape": [1], "names": None},
    "observation.images.left": VIDEO,
    "observation.images.right": VIDEO,
    "observation.images.wrist": VIDEO,
}

# Wider than public.json (RULES: "some judged repetitions vary the scene more than the public
# ranges"), inside the engine's own bounds (fixture ±6 cm / ±35°, camera ±5 cm, clutter ≤ 4).
WIDE = dict(light_azimuth_deg=60.0, light_elevation_deg=(45.0, 85.0), light_intensity=(0.6, 1.4),
            light_kelvin=(3800.0, 8000.0), ambient=(0.75, 1.25), table_tint=0.12, fixture_shade=0.10,
            part_shade=0.08, camera_pos_m=0.03, camera_rot_deg=3.0, fixture_xy_m=0.06,
            fixture_yaw_deg=25.0, clutter_max=3, clutter_touching=False)


def use_profile(name: str) -> None:
    if name == "public":
        return
    wide = dataclasses.replace(variation.PUBLIC, **WIDE)
    orig = variation.profile_named
    variation.profile_named = lambda n: wide if n == "public" else orig(n)


def record(env: TabletopEnv, seed: int, actions, writer, task_text: str) -> bool:
    env.render = True
    obs = env.reset(seed)
    frames, ok = [], False
    for act in actions:
        res = env.step(act)
        nxt = res.obs
        frames.append({
            "observation.state": np.array(list(obs.joint_pos) + [obs.gripper], dtype=np.float32),
            "observation.velocity": np.asarray(obs.joint_vel, dtype=np.float32),
            "action": np.array(list(nxt.joint_pos) + [act.gripper], dtype=np.float32),
            "next.done": np.array([res.done], dtype=bool),
            "observation.images.left": obs.images["left"],
            "observation.images.right": obs.images["right"],
            "observation.images.wrist": obs.images["wrist"],
            "task": task_text,
        })
        obs = nxt
        if res.done:
            ok = bool(res.success)
            break
    env.render = False
    if not ok:
        return False
    for f in frames:
        writer.add_frame(f)
    writer.save_episode()
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo-id", default="local/rc-sim")
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--episodes-per-task", type=int, default=10)
    ap.add_argument("--max-tries-factor", type=int, default=3)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--profile", choices=["public", "wide"], default="wide")
    ap.add_argument("--seed-base", type=int, default=100_000)
    args = ap.parse_args()

    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    use_profile(args.profile)
    tasks = all_task_ids() if args.tasks == "all" else args.tasks.split(",")
    out = Path(args.out)
    ds = LeRobotDataset.create(args.repo_id, FPS, FEATURES, root=out, robot_type="ur12e_robotiq_2f140",
                               use_videos=True, image_writer_threads=8)
    log = []
    for ti, task_id in enumerate(tasks):
        env = TabletopEnv(get_task(task_id))
        env.render = False
        kept, tries = 0, 0
        # Disjoint seeds per shard; seeds well above the practice seeds.
        seed = args.seed_base + ti * 10_000 + args.shard
        while kept < args.episodes_per_task and tries < args.episodes_per_task * args.max_tries_factor:
            t0 = time.time()
            env.reset(seed)
            text = env.spec.instruction
            trace = Expert(env, np.random.default_rng(seed)).run()
            rec = trace.success and record(env, seed, trace.actions, ds, text)
            log.append({"task_id": task_id, "seed": seed, "planned": trace.success, "recorded": bool(rec),
                        "steps": len(trace.actions), "reason": trace.reason, "instruction": text,
                        "seconds": round(time.time() - t0, 1)})
            print(json.dumps(log[-1]), flush=True)
            kept += int(bool(rec))
            tries += 1
            seed += args.num_shards
        env.close()
    ds.finalize()
    (out / "generation_log.jsonl").write_text("\n".join(json.dumps(r) for r in log) + "\n")


if __name__ == "__main__":
    main()
