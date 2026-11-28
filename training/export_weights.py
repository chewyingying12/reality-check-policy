"""Assemble an offline ``/weights`` snapshot from a training checkpoint (nothing is uploaded).

Layout (the repo root becomes /weights at judging):
    rc_policy.json                    backend selection read by policy/rc_policy.py
    xvla/policy/, xvla/tokenizer/     (backend xvla)
    flux3/policy/, flux3/text_encoder/, flux3/video_vae.safetensors   (backend flux3)
    LICENSES/                         original licence and attribution files
    README.md                         model card

    python -m training.export_weights --backend xvla \
        --ckpt /data/runs/xvla/checkpoints/last/pretrained_model --out /data/exports/xvla_v1
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

SKIP = {"optimizer_state.safetensors", "optimizer_param_groups.json", "rng_state.safetensors",
        "scheduler_state.json", "training_step.json", "train_config.json"}
XVLA_CAMERAS = {"left": "observation.images.image", "right": "observation.images.image2",
                "wrist": "observation.images.image3"}
FLUX_CAMERAS = {"wrist": "observation.images.wrist_image_left", "left": "observation.images.exterior_image_1_left",
                "right": "observation.images.exterior_image_2_left"}
FLUX_BASE = "black-forest-labs/flux-3-action-base"
FLUX_DROID = "black-forest-labs/flux-3-action-droid"


def copy_ckpt(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.is_dir():  # processor artifacts (e.g. tokenizer/) referenced by policy_preprocessor.json
            shutil.copytree(f, dst / f.name, dirs_exist_ok=True)
        elif f.name not in SKIP:
            shutil.copy2(f, dst / f.name)


def export_xvla(ckpt: Path, out: Path) -> dict:
    from transformers import AutoTokenizer

    copy_ckpt(ckpt, out / "xvla" / "policy")
    cfg = json.loads((ckpt / "config.json").read_text())
    tok_name = cfg.get("tokenizer_name", "facebook/bart-large")
    AutoTokenizer.from_pretrained(tok_name).save_pretrained(out / "xvla" / "tokenizer")
    lic = out / "LICENSES"
    lic.mkdir(exist_ok=True)
    (lic / "X-VLA.txt").write_text("X-VLA (lerobot/xvla-base, 2toINF/X-VLA-Pt): Apache License 2.0.\n"
                                   "https://www.apache.org/licenses/LICENSE-2.0\n")
    (lic / "bart-large-tokenizer.txt").write_text(f"Tokenizer {tok_name}: MIT License (facebook/bart-large).\n")
    return {"backend": "xvla", "path": "xvla/policy", "tokenizer": "xvla/tokenizer", "n_exec": 16, "fps": 20,
            "camera_keys": XVLA_CAMERAS}


def export_flux3(ckpt: Path, out: Path) -> dict:
    import torch
    from huggingface_hub import hf_hub_download, snapshot_download

    dst = out / "flux3" / "policy"
    if (ckpt / "adapter_config.json").is_file():
        from peft import PeftConfig, PeftModel

        from lerobot.policies.flux3.modeling_flux3 import Flux3Policy

        pcfg = PeftConfig.from_pretrained(str(ckpt))
        base = Flux3Policy.from_pretrained(pcfg.base_model_name_or_path)
        merged = PeftModel.from_pretrained(base, str(ckpt)).merge_and_unload()
        merged.config.use_peft = False
        merged.to(torch.bfloat16).save_pretrained(str(dst))
        for f in ckpt.iterdir():  # saved processors and their normalization stats
            if f.name.startswith("policy_") and f.is_file():
                shutil.copy2(f, dst / f.name)
    else:
        copy_ckpt(ckpt, dst)
    enc = Path(snapshot_download(FLUX_BASE, allow_patterns=["text_encoder/*", "video_vae.safetensors",
                                                             "LICENSE.md", "README.md"]))
    shutil.copytree(enc / "text_encoder", out / "flux3" / "text_encoder", dirs_exist_ok=True)
    shutil.copy2(enc / "video_vae.safetensors", out / "flux3" / "video_vae.safetensors")
    lic = out / "LICENSES"
    lic.mkdir(exist_ok=True)
    shutil.copy2(enc / "LICENSE.md", lic / "FLUX-3-Action-LICENSE.md")
    try:
        shutil.copy2(hf_hub_download(FLUX_DROID, "LICENSE.md"), lic / "FLUX-3-Action-DROID-LICENSE.md")
    except Exception as exc:  # noqa: BLE001
        print(f"warning: DROID licence not copied: {exc}")
    return {"backend": "flux3", "path": "flux3/policy", "video_vae": "flux3/video_vae.safetensors",
            "text_encoder": "flux3/text_encoder", "n_exec": 16, "natten_backend": "flex-fna",
            "camera_keys": FLUX_CAMERAS}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["xvla", "flux3"], required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-exec", type=int, default=16)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = (export_xvla if args.backend == "xvla" else export_flux3)(Path(args.ckpt), out)
    cfg["n_exec"] = args.n_exec
    (out / "rc_policy.json").write_text(json.dumps(cfg, indent=2) + "\n")
    (out / "README.md").write_text(
        f"# Reality Check policy weights ({args.backend})\n\nMounted at `/weights` by the judged runner; "
        "loaded by `policy/rc_policy.py`. Fine-tuned on w3joe/reality-check-dataset (MIT) plus "
        "scripted-expert simulator demonstrations. Original licences in `LICENSES/`.\n")
    total = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"snapshot at {out}: {total / 2**30:.2f} GiB")


if __name__ == "__main__":
    main()
