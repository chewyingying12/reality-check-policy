"""Extra training tasks for the sim generator: every kit part, every seat kind, size-based phrasing.

Hidden tasks "use only parts from the package, including parts no public task uses" and "may tell
parts apart by size alone" (RULES.md). These definitions use the engine's own task schema
(``TableTask.from_json``) so the simulator builds and scores them exactly like public tasks.
"""
from __future__ import annotations

import itertools
from functools import lru_cache

from rc_engine.tasks.tabletop import TASKS, TableTask

BOLTS = {"m16": "bolt_m16x50", "m24": "bolt_m24x70", "m30": "bolt_m30x100"}
NUTS = {"m24": "nut_m24", "m30": "nut_m30", "m36": "nut_m36"}
WASHER = "washer_m33"
SMALL_CLUTTER = [{"part": p} for p in ("nut_m12", "nut_m20", "washer_m12", "washer_m20")]
SPAWN_A = {"xy": [0.68, -0.17], "jitter": [0.045, 0.03]}
SPAWN_B = {"xy": [0.68, -0.41], "jitter": [0.045, 0.02]}
SPAWN_C = {"xy": [0.88, -0.06], "jitter": [0.03, 0.03]}
# Two-part (target + decoy) layouts: the public bolt_and_nut regions, spread a little further apart.
SPAWN_T = {"xy": [0.70, -0.11], "jitter": [0.045, 0.02]}
SPAWN_D = {"xy": [0.70, -0.34], "jitter": [0.045, 0.02]}


def _spawn(base: dict, kind: str) -> dict:
    s = dict(base, yaw_deg=0, yaw_jitter_deg=180 if kind == "bolt" else 30)
    if kind == "bolt":
        s["pose"] = {"lying": 6, "standing": 2, "leaning": 2}
    elif kind == "nut":
        s["pose"] = {"lying": 7, "on_edge": 3}
    return s


def _tray(kind: str, part: str, tid: str) -> dict:
    noun = kind
    return {
        "task_id": tid, "kind": "tabletop", "visibility": "public",
        "instructions": [f"Pick up the {noun} and place it in the tray.", f"Put the {noun} in the tray.",
                         f"Move the {noun} to the tray.", f"Drop the {noun} into the tray.",
                         f"Set the {noun} down in the tray."],
        "parts": [{"id": kind, "part": part, "spawn": _spawn(SPAWN_A, kind)}],
        "goals": [{"part": kind, "seat": "tray"}], "clutter": SMALL_CLUTTER,
    }


def _seat(kind: str, size: str, other: str | None, tid: str) -> dict:
    """One bolt into its hole or one nut into its pocket, optionally with a differently sized decoy."""
    part = (BOLTS if kind == "bolt" else NUTS)[size]
    seat = f"bore_{size}" if kind == "bolt" else f"hex_{size}"
    where = "the hole that matches its size" if kind == "bolt" else "the hex pocket that matches its size"
    verb = "Insert" if kind == "bolt" else "Seat"
    parts = [{"id": "target", "part": part, "spawn": _spawn(SPAWN_A if other is None else SPAWN_T, kind)}]
    decoys = []
    if other is None:
        names = [f"the {kind}"]
    else:
        bigger = int(size[1:]) > int(other[1:])
        adj = ("larger", "bigger") if bigger else ("smaller",)
        if kind == "bolt":
            adj = adj + (("longer",) if bigger else ("shorter",))
        names = [f"the {a} {kind}" for a in adj] + [f"the {a} of the two {kind}s" for a in adj[:1]]
        parts.append({"id": "decoy", "part": (BOLTS if kind == "bolt" else NUTS)[other],
                      "spawn": dict(SPAWN_D, yaw_deg=0, yaw_jitter_deg=30)})
        holes = [f"bore_{s}" for s in BOLTS] if kind == "bolt" else [f"hex_{s}" for s in NUTS]
        decoys = [{"part": "decoy", "not_in": holes}]
    pool = []
    for n in names:
        pool += [f"{verb} {n} into {where}.", f"Put {n} in {where}.", f"{verb} {n} in its matching "
                 + ("hole." if kind == "bolt" else "hex pocket.")]
    entry = {"task_id": tid, "kind": "tabletop", "visibility": "public", "instructions": pool,
             "parts": parts, "goals": [{"part": "target", "seat": seat}], "clutter": SMALL_CLUTTER}
    if decoys:
        entry["decoys"] = decoys
        entry["spawn_swap"] = True
    return entry


def _bolt_and_nut(bsize: str, nsize: str, tid: str) -> dict:
    return {
        "task_id": tid, "kind": "tabletop", "visibility": "public",
        "instructions": ["Insert the bolt into the hole that matches its size, then seat the nut in the hex pocket "
                         "that matches its size.",
                         "Put the bolt in its matching hole and the nut in its matching hex pocket.",
                         "Seat the nut in its hex pocket and the bolt in its hole."],
        "parts": [{"id": "bolt", "part": BOLTS[bsize], "spawn": _spawn(SPAWN_A, "bolt")},
                  {"id": "nut", "part": NUTS[nsize], "spawn": _spawn(SPAWN_C, "nut")}],
        "goals": [{"part": "bolt", "seat": f"bore_{bsize}"}, {"part": "nut", "seat": f"hex_{nsize}"}],
        "clutter": SMALL_CLUTTER,
    }


def task_defs() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for s, p in BOLTS.items():
        out[f"x_bolt_{s}_tray"] = _tray("bolt", p, f"x_bolt_{s}_tray")
    for s, p in NUTS.items():
        out[f"x_nut_{s}_tray"] = _tray("nut", p, f"x_nut_{s}_tray")
    out["x_washer_tray"] = _tray("washer", WASHER, "x_washer_tray")
    for kind, sizes in (("bolt", BOLTS), ("nut", NUTS)):
        for s in sizes:
            out[f"x_{kind}_{s}_seat"] = _seat(kind, s, None, f"x_{kind}_{s}_seat")
        for s, o in itertools.permutations(sizes, 2):
            out[f"x_{kind}_{s}_seat_vs_{o}"] = _seat(kind, s, o, f"x_{kind}_{s}_seat_vs_{o}")
    for b, n in itertools.product(BOLTS, NUTS):
        out[f"x_bolt_{b}_nut_{n}"] = _bolt_and_nut(b, n, f"x_bolt_{b}_nut_{n}")
    return out


@lru_cache(maxsize=None)
def get_task(task_id: str) -> TableTask:
    if task_id in TASKS:
        return TASKS[task_id]
    return TableTask.from_json(task_defs()[task_id], default_visibility="public")


def all_task_ids() -> list[str]:
    return list(TASKS) + list(task_defs())
