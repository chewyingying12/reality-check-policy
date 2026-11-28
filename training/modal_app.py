"""Modal pipeline: sim data -> merge -> (FLUX re-time) -> train -> export. Nothing is pushed anywhere.

    modal run training/modal_app.py::gen --shards 48 --episodes-per-task 3
    modal run training/modal_app.py::merge
    modal run training/modal_app.py::droid15
    modal run training/modal_app.py::train_xvla --steps 8000 --batch-size 32       # --steps 200 = smoke test
    modal run training/modal_app.py::train_flux --steps 10000
    modal run training/modal_app.py::export --backend xvla --run xvla_main
    modal volume get rc-data exports/xvla_main ./snapshot_xvla                      # then selftest locally

Data and checkpoints live in the Modal volume ``rc-data``. FLUX weights are gated: create a Modal
secret ``huggingface`` with HF_TOKEN from an account that accepted the FLUX licences.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
PF = HERE.parent  # policy_finetune/
ENGINE = PF.parent / "reality-check-practice" / "engine"
DATA = "/data"
app = modal.App("rc-policy-finetune")
vol = modal.Volume.from_name("rc-data", create_if_missing=True)
# Gated FLUX weights: Modal secret "huggingface" with HF_TOKEN.
HF = [modal.Secret.from_name("huggingface", required_keys=["HF_TOKEN"])]

sim_image = (
    # Ubuntu 22.04's Mesa (23.x) OSMesa renders the engine headless; Debian trixie's segfaulted.
    modal.Image.from_registry("ubuntu:22.04", add_python="3.12")
    .apt_install("libosmesa6", "libegl1", "libgl1", "libglib2.0-0", "ffmpeg", "ca-certificates")
    # CPU torch: the CUDA wheel's triton segfaults on import in a GPU-less container.
    .pip_install("torch==2.13.0", "torchvision==0.28.0", index_url="https://download.pytorch.org/whl/cpu")
    .pip_install("lerobot[dataset]==0.7.0", "mujoco==4.0.1", "pillow", "torch==2.13.0", "torchvision==0.28.0",
                 extra_index_url="https://download.pytorch.org/whl/cpu")
    .add_local_dir(ENGINE, "/opt/engine", copy=True, ignore=[".venv", "**/__pycache__"])
    .run_commands("pip install --no-deps -e /opt/engine")
    .env({"MUJOCO_GL": "osmesa", "PYOPENGL_PLATFORM": "osmesa", "PYTHONPATH": "/opt/pf",
          "PYTHONFAULTHANDLER": "1", "DEBIAN_FRONTEND": "noninteractive"})
    .add_local_dir(PF, "/opt/pf", ignore=["**/__pycache__", "outputs", "snapshot*"])
)

train_base = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("ffmpeg", "git")
    .pip_install("torch==2.13.0+cu130", "torchvision==0.28.0+cu130", "numpy>=2.0,<2.3",
                 index_url="https://download.pytorch.org/whl/cu130")
    .pip_install("torchcodec==0.13.0+cpu", index_url="https://download.pytorch.org/whl/cpu")
    .pip_install("lerobot[training,flux3,xvla,peft]==0.7.0", "torch==2.13.0+cu130", "torchvision==0.28.0+cu130",
                 extra_index_url="https://download.pytorch.org/whl/cu130")
    .pip_install("natten==0.21.7+torch2130cu130", find_links="https://whl.natten.org")
    .env({"PYTHONPATH": "/opt/pf", "HF_HOME": f"{DATA}/hf"})
)
train_image = train_base.add_local_dir(PF, "/opt/pf", ignore=["**/__pycache__", "outputs", "snapshot*"])

BUNDLE = PF.parent / "reality-check-practice"
# Checkpoint eval: public engine + practice runner + our policy server in one GPU container.
eval_image = (
    train_base.apt_install("libosmesa6", "libegl1", "libgl1", "libglib2.0-0")
    .pip_install("mujoco==4.0.1", "httpx==0.28.1", "pillow")
    .add_local_dir(ENGINE, "/opt/engine", copy=True, ignore=[".venv", "**/__pycache__"])
    .add_local_dir(BUNDLE / "checks" / "rc_checks", "/opt/rc_checks", copy=True, ignore=[".venv", "**/__pycache__"])
    .run_commands("pip install --no-deps -e /opt/engine -e /opt/rc_checks")
    .env({"MUJOCO_GL": "osmesa", "PYOPENGL_PLATFORM": "osmesa"})
    .add_local_dir(BUNDLE / "runner", "/opt/runner", ignore=[".venv", "**/__pycache__", "tests"])
    .add_local_dir(PF, "/opt/pf", ignore=["**/__pycache__", "outputs", "snapshot*"])
)


# xvla-base camera slots (image, image2: 256 px; image3: 224 px). Kept in sync with export_weights.XVLA_CAMERAS.
XVLA_RENAME = json.dumps({"observation.images.left": "observation.images.image",
                          "observation.images.right": "observation.images.image2",
                          "observation.images.wrist": "observation.images.image3"})


# DROID checkpoint camera slots. Kept in sync with export_weights.FLUX_CAMERAS.
FLUX_RENAME = json.dumps({"observation.images.wrist": "observation.images.wrist_image_left",
                          "observation.images.left": "observation.images.exterior_image_1_left",
                          "observation.images.right": "observation.images.exterior_image_2_left"})


def _dataset_args(dataset: str) -> list[str]:
    """A volume path (local LeRobot root) or a Hub id ``repo[@revision]``."""
    if dataset.startswith("/"):
        return [f"--dataset.repo_id=local/{Path(dataset).name}", f"--dataset.root={dataset}"]
    repo, _, rev = dataset.partition("@")
    return [f"--dataset.repo_id={repo}"] + ([f"--dataset.revision={rev}"] if rev else [])


def _run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------- sim data
@app.function(image=sim_image, volumes={DATA: vol}, cpu=4, memory=8192, timeout=4 * 3600,
              retries=modal.Retries(max_retries=2))
def gen_shard(shard: int, num_shards: int, episodes_per_task: int, tasks: str, profile: str,
              prefix: str = "sim", seed_base: int = 100_000) -> str:
    import shutil

    vol.reload()
    out = Path(f"{DATA}/{prefix}/shard{shard:03d}")
    if (out / "DONE").exists():
        return f"{out} (done)"
    tmp = Path(f"/tmp/{prefix}_shard{shard:03d}")  # build locally so a preempted retry starts clean
    shutil.rmtree(tmp, ignore_errors=True)
    _run(["python", "-m", "training.sim.generate", "--out", str(tmp), "--tasks", tasks, "--shard", str(shard),
          "--num-shards", str(num_shards), "--episodes-per-task", str(episodes_per_task), "--profile", profile,
          "--seed-base", str(seed_base)])
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(tmp, out)
    (out / "DONE").write_text("ok")
    vol.commit()
    return str(out)


@app.local_entrypoint()
def gen(shards: int = 48, episodes_per_task: int = 3, tasks: str = "all", profile: str = "wide",
        prefix: str = "sim", seed_base: int = 100_000):
    outs = gen_shard.map(range(shards), kwargs={"num_shards": shards, "episodes_per_task": episodes_per_task,
                                                "tasks": tasks, "profile": profile, "prefix": prefix,
                                                "seed_base": seed_base}, return_exceptions=True)
    for o in outs:
        print(o if isinstance(o, str) else f"FAILED {o!r}")


@app.function(image=sim_image, volumes={DATA: vol}, cpu=8, memory=32768, timeout=3 * 3600, secrets=HF)
def merge_remote(sim_glob: str, out: str, real: str, real_repeat: int) -> None:
    vol.reload()
    shards = sorted(str(p) for p in Path(DATA).glob(sim_glob) if (p / "DONE").exists())
    print(f"merging {len(shards)} shards + real={real!r} x{real_repeat}")
    _run(["python", "-m", "training.data.merge", "--out", out, "--real", real,
          "--real-repeat", str(real_repeat), "--sim", *shards])
    vol.commit()


@app.local_entrypoint()
def merge(sim_glob: str = "sim/shard*", out: str = f"{DATA}/rc_mix",
          real: str = "w3joe/reality-check-dataset@v3.0", real_repeat: int = 5):
    merge_remote.remote(sim_glob, out, real, real_repeat)


@app.function(image=sim_image, volumes={DATA: vol}, cpu=4, memory=16384, timeout=4 * 3600, secrets=HF,
              retries=modal.Retries(max_retries=2))
def droid15_shard(src: str, out: str, key_map: str) -> str:
    """Convert one dataset (a sim shard, or `hf:repo@rev`) to DROID 15 Hz / 8-D; one container per shard."""
    import shutil

    vol.reload()
    dst = Path(out)
    if (dst / "DONE").exists():
        return f"{dst} (done)"
    if src.startswith("hf:"):
        from huggingface_hub import snapshot_download

        repo, _, rev = src[3:].partition("@")
        src = snapshot_download(repo, repo_type="dataset", revision=rev or None)
    tmp = Path(f"/tmp/d15_{dst.name}")
    shutil.rmtree(tmp, ignore_errors=True)
    _run(["python", "-m", "training.data.to_droid15", "--src", src, "--out", str(tmp), "--key-map", key_map])
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(tmp, dst)
    (dst / "DONE").write_text("ok")
    vol.commit()
    return str(dst)


@app.function(image=sim_image, volumes={DATA: vol}, timeout=600)
def list_done(glob: str) -> list[str]:
    vol.reload()
    return sorted(str(p) for p in Path(DATA).glob(glob) if (p / "DONE").exists())


@app.local_entrypoint()
def droid15(sim_glob: str = "sim/shard*", out_prefix: str = "d15",
            real: str = "w3joe/reality-check-dataset@v3.0", key_map: str = "{}"):
    jobs = [(p, f"{DATA}/{out_prefix}/{p.split('/')[-2]}_{p.split('/')[-1]}") for p in list_done.remote(sim_glob)]
    if real:
        jobs.append((f"hf:{real}", f"{DATA}/{out_prefix}/real"))
    print(f"converting {len(jobs)} datasets")
    for o in droid15_shard.starmap([(s, o, key_map) for s, o in jobs], return_exceptions=True):
        print(o if isinstance(o, str) else f"FAILED {o!r}")


# ---------------------------------------------------------------- training
@app.function(image=train_image, gpu="H100", volumes={DATA: vol}, secrets=HF, cpu=16,
              memory=65536, timeout=8 * 3600)
def train_xvla_remote(run: str, dataset: str, steps: int, batch_size: int, lr: float, init: str = "lerobot/xvla-base",
                      save_freq: int = 0, extra: str = "") -> None:
    vol.reload()
    out = f"{DATA}/runs/{run}"
    _run(["lerobot-train", *_dataset_args(dataset), "--dataset.image_transforms.enable=true",
          f"--rename_map={XVLA_RENAME}",
          f"--policy.path={init}", "--policy.dtype=bfloat16", "--policy.action_mode=auto",
          "--policy.chunk_size=32", "--policy.n_action_steps=16",
          "--policy.freeze_vision_encoder=false", "--policy.freeze_language_encoder=false",
          "--policy.train_policy_transformer=true", "--policy.train_soft_prompts=true",
          f"--policy.optimizer_lr={lr}", f"--policy.scheduler_decay_steps={steps}",
          f"--policy.scheduler_warmup_steps={min(1000, steps // 10)}",
          "--policy.device=cuda", "--policy.push_to_hub=false",
          f"--steps={steps}", f"--batch_size={batch_size}", f"--save_freq={save_freq or max(steps // 4, 100)}",
          "--ema.type=constant", "--ema.decay=0.999", "--num_workers=12", "--log_freq=50", f"--output_dir={out}", f"--job_name={run}", *extra.split()])
    vol.commit()


@app.local_entrypoint()
def train_xvla(run: str = "xvla_main", dataset: str = f"{DATA}/rc_mix", steps: int = 8000,
               batch_size: int = 32, lr: float = 1e-4, init: str = "lerobot/xvla-base", save_freq: int = 0,
               extra: str = ""):
    train_xvla_remote.remote(run, dataset, steps, batch_size, lr, init, save_freq, extra)


@app.function(image=train_image, gpu="H100", volumes={DATA: vol}, secrets=HF, cpu=16,
              memory=131072, timeout=24 * 3600)
def train_flux_remote(run: str, dataset: str, steps: int, batch_size: int, rename_map: str,
                      init: str = "black-forest-labs/flux-3-action-droid", save_freq: int = 0,
                      extra: str = "", launcher: tuple[str, ...] = ("lerobot-train",)) -> None:
    vol.reload()
    out = f"{DATA}/runs/{run}"
    _run([*launcher, "--config_path=/opt/pf/training/configs/flux3_lora.json",
          f"--policy.path={init}", "--policy.device=cuda",
          *_dataset_args(dataset), "--policy.augment=true", f"--rename_map={rename_map}",
          f"--steps={steps}", f"--save_freq={save_freq or max(steps // 4, 100)}", f"--batch_size={batch_size}", f"--output_dir={out}", f"--job_name={run}", *extra.split()])
    vol.commit()


@app.function(image=train_image, gpu="H100:4", volumes={DATA: vol}, secrets=HF, cpu=32,
              memory=262144, timeout=24 * 3600)
def train_flux4_remote(run: str, dataset: str, steps: int, batch_size: int, rename_map: str,
                       init: str = "black-forest-labs/flux-3-action-droid", save_freq: int = 0,
                       extra: str = "") -> None:
    train_flux_remote.local(run, dataset, steps, batch_size, rename_map, init, save_freq, extra,
                            ("accelerate", "launch", "--num_processes=4", "--multi_gpu",
                             "-m", "lerobot.scripts.lerobot_train"))


@app.local_entrypoint()
def train_flux4(run: str = "flux4", dataset: str = f"{DATA}/rc_mix_droid15", steps: int = 10000,
                batch_size: int = 2, init: str = "black-forest-labs/flux-3-action-droid",
                save_freq: int = 0, extra: str = ""):
    train_flux4_remote.remote(run, dataset, steps, batch_size, FLUX_RENAME, init, save_freq, extra)


@app.local_entrypoint()
def train_flux(run: str = "flux_main", dataset: str = f"{DATA}/rc_mix_droid15", steps: int = 10000,
               batch_size: int = 2, rename_map: str = FLUX_RENAME,
               init: str = "black-forest-labs/flux-3-action-droid", save_freq: int = 0, extra: str = ""):
    train_flux_remote.remote(run, dataset, steps, batch_size, rename_map, init, save_freq, extra)


@app.function(image=train_image, volumes={DATA: vol}, secrets=HF, timeout=600)
def inspect_flux_remote() -> str:
    from huggingface_hub import hf_hub_download

    out = {}
    for repo in ("black-forest-labs/flux-3-action-droid", "black-forest-labs/flux-3-action-base"):
        for name in ("config.json", "LICENSE.md"):
            try:
                out[f"{repo}/{name}"] = Path(hf_hub_download(repo, name)).read_text()[:20000]
            except Exception as exc:  # noqa: BLE001
                out[f"{repo}/{name}"] = f"ERROR {exc}"
    return json.dumps(out, indent=1)


@app.local_entrypoint()
def inspect_flux(save: str = "flux_inspect.json"):
    Path(save).write_text(inspect_flux_remote.remote())
    print(f"wrote {save}")


@app.function(image=train_image, gpu="H100", volumes={DATA: vol}, secrets=HF, memory=131072, timeout=3600)
def flux_smoke_remote(variant: str, steps: int) -> str:
    """Download the DROID checkpoint, load it like the judged runtime and time predict_action_chunk."""
    import time

    import torch
    from huggingface_hub import snapshot_download
    from lerobot.configs.policies import PreTrainedConfig
    from lerobot.policies.factory import make_pre_post_processors
    from lerobot.policies.flux3.modeling_flux3 import Flux3Policy

    os.environ.setdefault("F3_NATTEN_BACKEND", "flex-fna")
    pattern = [f"{variant}/*"] if variant else ["*.json", "model.safetensors", "LICENSE.md"]
    root = Path(snapshot_download("black-forest-labs/flux-3-action-droid", allow_patterns=pattern))
    path = root / variant if variant else root
    vol.commit()
    cfg = PreTrainedConfig.from_pretrained(str(path))
    cfg.device = "cuda"
    cfg.num_inference_steps = steps
    t0 = time.time()
    policy = Flux3Policy.from_pretrained(str(path), config=cfg).to("cuda").eval()
    pre, post = make_pre_post_processors(policy.config, pretrained_path=str(path),
                                         preprocessor_overrides={"device_processor": {"device": "cuda"}})
    vol.commit()
    load_s = time.time() - t0
    frame = {"observation.state": torch.zeros(8), "task": "Pick up the bolt and place it in the tray."}
    for k in policy.config.image_features:
        frame[k] = torch.rand(3, 360, 640)
    times = []
    for _ in range(4):
        torch.cuda.synchronize(); t = time.time()
        with torch.inference_mode():
            out = post(policy.predict_action_chunk(pre(dict(frame))))
        torch.cuda.synchronize(); times.append(time.time() - t)
    return json.dumps({"variant": variant or "root", "steps": steps, "load_s": round(load_s, 1),
                       "act_s": [round(x, 3) for x in times], "out_shape": list(out.shape),
                       "mem_gb": round(torch.cuda.max_memory_allocated() / 2**30, 1),
                       "sample": out.reshape(-1, out.shape[-1])[0].tolist()})


@app.local_entrypoint()
def flux_smoke(variant: str = "", steps: int = 4):
    print(flux_smoke_remote.remote(variant, steps))


# ---------------------------------------------------------------- checkpoint eval
@app.function(image=eval_image, gpu="H100", volumes={DATA: vol}, secrets=HF, cpu=8, memory=131072,
              timeout=3 * 3600)
def eval_remote(backend: str, run: str, ckpt: str, tasks: str, seeds: str, max_steps: int) -> str:
    """Export one checkpoint, serve it with rc_sdk, and score it on the public engine with the practice runner."""
    import socket
    import time

    vol.reload()
    src = f"{DATA}/runs/{run}/checkpoints/{ckpt}/pretrained_model"
    weights = "/tmp/weights"
    _run(["python", "-m", "training.export_weights", "--backend", backend, "--ckpt", src, "--out", weights])
    env = {**os.environ, "RC_WEIGHTS_DIR": weights}
    procs = [subprocess.Popen(["python", "-m", "rc_engine", "--port", "8090", "--tasks", tasks], cwd="/opt/engine",
                              env=env),
             subprocess.Popen(["python", "-m", "rc_sdk", "--manifest", "manifest.json"], cwd="/opt/pf",
                              env={**env, "PYTHONPATH": "/opt/pf:/opt/pf/rc_sdk"})]
    try:
        for port in (8090, 8080):
            for _ in range(600):
                try:
                    socket.create_connection(("127.0.0.1", port), 1).close()
                    break
                except OSError:
                    time.sleep(1)
        cmd = ["python", "-m", "rc_runner.practice", "--engine", "http://127.0.0.1:8090",
               "--policy", "http://127.0.0.1:8080", "--tasks", tasks, "--seeds", seeds, "--judged",
               "--ready-timeout", "1800", "--act-timeout", "60"]
        if max_steps:
            cmd += ["--max-steps", str(max_steps)]
        res = subprocess.run(cmd, cwd="/opt/runner", env={**env, "PYTHONPATH": "/opt/runner"},
                             capture_output=True, text=True)
        print(res.stderr[-4000:])
        out = Path(f"{DATA}/evals/{run}/{ckpt}__{tasks.replace(',', '+')}__{seeds}.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(res.stdout)
        vol.commit()
        return res.stdout.strip().splitlines()[-1] if res.stdout.strip() else f"no score (rc={res.returncode})"
    finally:
        for p in procs:
            p.terminate()


@app.local_entrypoint()
def eval_ckpt(backend: str = "xvla", run: str = "xvla_main", ckpts: str = "last",
              tasks: str = "bolt_to_tray,bolt_and_nut_to_fixture", seeds: str = "0-1", max_steps: int = 0):
    """One container per (checkpoint, task, seed) so a checkpoint is scored in about one episode's time."""
    lo, _, hi = seeds.partition("-")
    seed_list = [str(x) for x in range(int(lo), int(hi or lo) + 1)]
    jobs = [(c, t, sd) for c in ckpts.split(",") for t in tasks.split(",") for sd in seed_list]
    outs = eval_remote.starmap([(backend, run, c, t, sd, max_steps) for c, t, sd in jobs], return_exceptions=True)
    per: dict[str, list] = {}
    for (c, t, sd), o in zip(jobs, outs):
        try:
            ep = json.loads(o.split(": ", 1)[-1] if not o.lstrip().startswith("{") else o)["episodes"][0]
        except Exception:
            print(f"{run}/{c} {t} seed {sd}: {o}")
            continue
        per.setdefault(c, []).append(ep)
        print(f"{run}/{c} {t} seed {sd}: success={ep['success']} score={ep['score']:.2f} "
              f"act={ep['act']['total_s']:.1f}s")
    for c, eps in per.items():
        mean = sum(e["score"] for e in eps) / len(eps)
        succ = sum(bool(e["success"]) for e in eps)
        print(f"SUMMARY {run}/{c}: mean {mean:.2f} pts, {succ}/{len(eps)} success, "
              f"max act {max(e['act']['total_s'] for e in eps):.1f}s")


# ---------------------------------------------------------------- export
@app.function(image=train_image, gpu="H100", volumes={DATA: vol}, secrets=HF, memory=131072,
              timeout=2 * 3600)
def export_remote(backend: str, run: str, ckpt: str, n_exec: int) -> str:
    vol.reload()
    src = f"{DATA}/runs/{run}/checkpoints/{ckpt}/pretrained_model"
    out = f"{DATA}/exports/{run}"
    _run(["python", "-m", "training.export_weights", "--backend", backend, "--ckpt", src, "--out", out,
          "--n-exec", str(n_exec)])
    vol.commit()
    return out


@app.function(image=train_image, gpu="H100", volumes={DATA: vol}, secrets=HF, cpu=8, memory=65536, timeout=3600)
def offline_check_remote(backend: str, run: str, ckpt: str, data_glob: str, n: int) -> str:
    """Held-out action error through the exact runtime backend: predicted 16-step joint targets vs recorded actions."""
    import random

    import numpy as np
    import torch
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    sys.path.insert(0, "/opt/pf")
    import importlib

    vol.reload()
    src = f"{DATA}/runs/{run}/checkpoints/{ckpt}/pretrained_model"
    weights = "/tmp/weights"
    _run(["python", "-m", "training.export_weights", "--backend", backend, "--ckpt", src, "--out", weights])
    cfg = json.loads((Path(weights) / "rc_policy.json").read_text())
    mod, cls = {"xvla": ("policy.backends.xvla", "XVLABackend"),
                "flux3": ("policy.backends.flux3", "Flux3Backend")}[cfg["backend"]]
    be = getattr(importlib.import_module(mod), cls)(Path(weights), cfg)
    be.load()
    roots = sorted(str(p) for p in Path(DATA).glob(data_glob) if (p / "DONE").exists())[:4]
    rng = random.Random(0)
    err, hold, rows = [], [], []
    for root in roots:
        ds = LeRobotDataset(repo_id="local/" + Path(root).name, root=root)
        ep_idx = ds.hf_dataset["episode_index"]
        for _ in range(max(1, n // len(roots))):
            i = rng.randrange(len(ds) - 16)
            if ep_idx[i + 15] != ep_idx[i]:
                continue
            fr = ds[i]
            imgs = {v: (fr[f"observation.images.{v}"].permute(1, 2, 0).numpy() * 255).astype(np.uint8)
                    for v in ("wrist", "left", "right")}
            state = fr["observation.state"].numpy()
            j, g, _ = be.predict(imgs, None, state, state[:6].astype(np.float64), fr["task"], "x",
                                 type("E", (), {"episode_id": f"{root}:{i}"})())
            gt = torch.stack([ds[i + k]["action"] for k in range(16)]).numpy()
            err.append(np.abs(j[:16] - gt[:, :6]).mean(0))
            hold.append(np.abs(state[:6][None] - gt[:, :6]).mean(0))
            rows.append(f"{fr['task'][:50]!r} pred0={np.round(j[0], 3).tolist()} gt0={np.round(gt[0, :6], 3).tolist()} "
                        f"grip pred={np.round(g[:16:5], 2).tolist()} gt={np.round(gt[:16:5, 6], 2).tolist()}")
    e, h = np.mean(err, 0), np.mean(hold, 0)
    return "\n".join(rows[:6] + [f"n={len(err)} joint MAE (rad) model={np.round(e, 4).tolist()} mean={e.mean():.4f}",
                                  f"hold-still baseline MAE={np.round(h, 4).tolist()} mean={h.mean():.4f}"])


@app.local_entrypoint()
def offline_check(backend: str = "xvla", run: str = "xvla_mix2", ckpt: str = "002000",
                  data_glob: str = "sim2/shard*", n: int = 40):
    print(offline_check_remote.remote(backend, run, ckpt, data_glob, n))


@app.local_entrypoint()
def export(backend: str = "xvla", run: str = "xvla_main", ckpt: str = "last", n_exec: int = 16):
    print(export_remote.remote(backend, run, ckpt, n_exec))


@app.function(image=train_image, volumes={DATA: vol}, secrets=HF, cpu=4, memory=16384, timeout=3600)
def hf_upload_remote(folder: str, repo_id: str, private: bool, message: str) -> str:
    from huggingface_hub import HfApi

    vol.reload()
    api = HfApi()
    api.create_repo(repo_id, repo_type="model", private=private, exist_ok=True)
    api.upload_folder(folder_path=folder, repo_id=repo_id, repo_type="model", commit_message=message)
    return f"https://huggingface.co/{repo_id}"


@app.local_entrypoint()
def hf_upload(backend: str, run: str, ckpt: str, repo_id: str, private: bool = True, n_exec: int = 16):
    folder = export_remote.remote(backend, run, ckpt, n_exec)
    print(hf_upload_remote.remote(folder, repo_id, private, f"{run} checkpoint {ckpt}"))
