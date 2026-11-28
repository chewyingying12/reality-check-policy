"""Merge the real dataset and sim shards into one LeRobot v3 dataset (same schema, 20 Hz).

    python -m training.data.merge --out /data/rc_mix --real w3joe/reality-check-dataset@v3.0 \
        --sim /data/sim/shard0 /data/sim/shard1 ...
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def _codec(root: Path) -> str:
    feats = json.loads((root / "meta" / "info.json").read_text())["features"]
    return next(f["info"]["video.codec"] for f in feats.values() if f["dtype"] == "video")


def reencode(root: Path, codec: str, work: Path) -> Path:
    """Copy a dataset and re-encode its videos so all merged datasets share one codec."""
    import av

    dst = work / root.name
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(root, dst, ignore=shutil.ignore_patterns("*.mp4"))
    lib = {"av1": "libsvtav1", "h264": "libx264"}[codec]
    for src in sorted(root.glob("videos/**/*.mp4")):
        out = dst / src.relative_to(root)
        out.parent.mkdir(parents=True, exist_ok=True)
        with av.open(str(src)) as fin, av.open(str(out), "w") as fout:
            ins = fin.streams.video[0]
            os_ = fout.add_stream(lib, rate=ins.average_rate,
                                  options={"g": "2", "crf": "30", "preset": "10"} if codec == "av1" else {"g": "2", "crf": "23"})
            os_.width, os_.height, os_.pix_fmt = ins.width, ins.height, "yuv420p"
            for frame in fin.decode(ins):
                fout.mux(os_.encode(frame.reformat(format="yuv420p")))
            fout.mux(os_.encode())
    info_p = dst / "meta" / "info.json"
    info = json.loads(info_p.read_text())
    for f in info["features"].values():
        if f["dtype"] == "video":
            f["info"]["video.codec"] = codec
    info_p.write_text(json.dumps(info, indent=4))
    print(f"re-encoded {root} -> {dst} ({codec})")
    return dst


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo-id", default="local/rc-mix")
    ap.add_argument("--real", default="w3joe/reality-check-dataset@v3.0", help="'' to skip")
    ap.add_argument("--sim", nargs="*", default=[])
    ap.add_argument("--work", default="/tmp/rc_reencode")
    ap.add_argument("--real-repeat", type=int, default=5, help="oversample real episodes N times")
    args = ap.parse_args()

    from huggingface_hub import snapshot_download
    from lerobot.datasets.aggregate import aggregate_datasets

    repo_ids, roots = [], []
    if args.real:
        repo, _, rev = args.real.partition("@")
        real_root = Path(args.real) if Path(args.real).is_dir() else \
            Path(snapshot_download(repo, repo_type="dataset", revision=rev or None))
        for k in range(max(1, args.real_repeat)):
            roots.append(real_root)
            repo_ids.append(f"{repo}-x{k}")
    for i, root in enumerate(args.sim):
        if (Path(root) / "meta" / "info.json").is_file():
            roots.append(Path(root))
            repo_ids.append(f"local/rc-sim-{i}")
    if roots:
        target = _codec(roots[-1])
        work = Path(args.work)
        done: dict[Path, Path] = {}
        for r in set(roots):
            done[r] = r if _codec(r) == target else reencode(r, target, work)
        roots = [done[r] for r in roots]
    aggregate_datasets(repo_ids, args.repo_id, roots=roots, aggr_root=Path(args.out))
    print(f"merged {len(roots)} datasets into {args.out}")


if __name__ == "__main__":
    main()
