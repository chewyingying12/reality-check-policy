# Reality Check: fine-tuned policy (FLUX 3 Action primary, X-VLA backup)

Self-contained policy repository and training pipeline for the Reality Check UR12e challenge,
started from `reality-check-practice/starter/`. **Local only: nothing here has been pushed or
uploaded.**

## Plan (agreed)

| | Primary | Backup |
|---|---|---|
| Model | FLUX 3 Action, DROID checkpoint + LoRA (LeRobot `flux3`) | X-VLA-0.9B full fine-tune (LeRobot `xvla`) |
| Why | Video-pretrained world-action model (robust to rooms, lighting, cameras); Qwen3-VL text encoder for size/position phrasing; DROID uses the same 3 cameras | Apache-2.0, cross-embodiment soft prompts, small and fast |
| Data | real (93 ep) + scripted sim, re-timed to 15 Hz / 8 ch | real + sim, 20 Hz / 7 ch |
| Budget | ~3–4 h on 1×H100 (default LoRA recipe) | ~2–3 h on 1×H100 |
| Open risk | FLUX Kommunity licence must allow a public, ungated re-upload (SUBMIT.md) | weaker language grounding |

The hidden tasks (75% of the score) use unseen parts, size-based phrasing, wider scene variation and
decoys, while the demos are real-arm footage scored in simulation. The main lever is therefore data:
a scripted expert in the public simulator records successful demos across every kit part and seat
kind with variation wider than the public ranges (`training/sim/`).

## Layout

| Path | What it is |
|---|---|
| `manifest.json` | `policy.rc_policy:RCPolicy`, schema v3 |
| `policy/rc_policy.py` | Entry point: reads `/weights/rc_policy.json`, picks a backend, returns 16-action chunks |
| `policy/common.py` | JPEG decode, commanded-target tracking (docs/api.md), clamped delta chunks, resampling |
| `policy/backends/` | `flux3.py`, `xvla.py` (LeRobot, offline from `/weights`), `hold.py` (no-model self-test) |
| `training/sim/` | `ik.py` (DLS IK), `expert.py` (scripted pick/place), `tasks.py` (36 tasks incl. unseen parts), `generate.py` (LeRobot v3 writer) |
| `training/data/` | `merge.py` (real + sim shards), `to_droid15.py` (20 Hz/7 ch → 15 Hz/8 ch for FLUX DROID) |
| `training/configs/flux3_lora.json` | LeRobot's FLUX LoRA preset (rank 32, EMA, eval split 20%) |
| `training/modal_app.py` | Modal stages: `gen`, `merge`, `droid15`, `train_xvla`, `train_flux`, `inspect_flux`, `export` |
| `training/export_weights.py` | Builds the `/weights` snapshot: checkpoint, encoders/tokenizer, licences, `rc_policy.json` |
| `scripts/selftest.py`, `rc_sdk/` | Unchanged from the starter |
| `tests/` | Unit tests for target tracking, chunking and resampling |

## Action handling

Models predict absolute joint positions (the dataset's `action` = next joint positions; FLUX DROID
outputs absolute commands at 15 Hz). `RCPolicy` resamples to 20 Hz, then builds increments against
the commanded target it tracks from its own previous chunks (start at `HOME_Q`, add each clamped
increment), clamps each to ±0.05 rad and the joint limits, and returns 16 actions per call
(75 calls per repetition, ≤1.2 s each within the 90 s budget). If the measured joints drift more
than 0.25 rad from the tracked target (contact, speed scaling) it re-anchors on them.

## Pipeline

```sh
# 0. local checks
python -m pytest -q tests
python3 scripts/selftest.py --weights /tmp/w_hold      # {"backend": "hold"} → ALL PASS

# 1. sim demos (CPU, OSMesa), ~80 s per recorded episode; 48 shards × 36 tasks × 3 episodes
modal run training/modal_app.py::gen --shards 48 --episodes-per-task 3
# 2. merge with the real dataset
modal run training/modal_app.py::merge
# 3a. X-VLA (smoke test with --steps 200 first to measure s/step)
modal run training/modal_app.py::train_xvla --steps 8000 --batch-size 32
# 3b. FLUX (needs Modal secret "huggingface" with an HF_TOKEN that accepted the FLUX licences)
RC_HF_SECRET=1 modal run training/modal_app.py::inspect_flux       # config + licence text
modal run training/modal_app.py::droid15 --key-map '{...}'         # keys from the DROID config
RC_HF_SECRET=1 modal run training/modal_app.py::train_flux --steps 10000 --rename-map '{...}'
# 4. export an offline snapshot and test it
modal run training/modal_app.py::export --backend xvla --run xvla_main
modal volume get rc-data exports/xvla_main ./snapshot_xvla
python3 scripts/selftest.py --weights ./snapshot_xvla               # must end ALL PASS
# 5. practice in the judged image (reality-check-practice/contestants/PRACTICE.md), then — only with
#    the team's approval — upload the snapshot to a public, ungated HF repo and submit.
```

## Status and known gaps

- Expert success in sim (6 seeds/task): tray tasks 65–100%, nut→pocket ~65%, bolt→hole 35–65%,
  bolt+nut 15–50%. Only successful episodes are recorded.
- FLUX: DROID `config.json` (camera keys, `n_obs_steps`, chunk size) and the licence are unread until an
  HF token with FLUX access is available. History checkpoints (`n_obs_steps > 1`) get history padded
  from the current observation at each call.
- Inference latency and memory of each backend must be measured in practice on the judged image.
- Goal images are not used yet (possible extra camera inputs later).
