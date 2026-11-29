"""How a circle climbs, part D (docs/prereg/circle.md §6; D84, D86): a turn resolved by its direction.

    .venv/bin/python -W error::RuntimeWarning -m experiments.circle_phase
    .venv/bin/python -m experiments.circle_phase --quick --out /tmp/cph   # the smoke test: not a result

D75 found the circling generalists faster while the light they feel rises, at the same body turning per distance, and
concluded that this makes their circles climb. It does not (D84): a path that turns by a fixed amount per distance is
the same circle at any speed. Here every moving daylight tick of a cell is placed by the direction it travels relative
to the light (its heading plus the direction of its cilia's pull in the body's frame, less the bearing of the light's
source), in twelve sectors, and for each sector: the share of ticks spent there, the progress toward the light a tick,
the speed, the body's turning (from the total beat), and, over the tick that follows, the turning of the pull's
direction in the body's frame and of the path. The climb is the mean progress. It splits exactly into a speed part (the
sectors' progress if every sector were held equally long) and a dwell part (the rest: the time spent in each). For a
path of fixed curvature the dwell part cancels the speed part.

The cells: D61's five circling generalists, and two forms of B9 as checks (one that circles, and stage 9's setting at
home, which does not). The worlds: home and the spot, 60 fresh starts each at seed 84, on the reference, one process.
Read on the ticks in transit (more than a falloff length from the source) and on all of them. Writes
docs/data/circle/phase/. The plan and predictions are in docs/prereg/circle.md §6, written before this ran.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import circle_read, stage8, stage9
from protocell.cell import decode
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import simulate
from protocell.tables import write_csv
from protocell.world import Starts, daylight, mouth_position, node_angles, sample_starts

SEED = 84  # fresh
STARTS = 60
SECTORS = 12  # of 30 degrees, by the direction of travel relative to the light
MOVING = circle_read.MOVING  # a tick counts when the cell's speed is above this share of full speed, as in part A
WORLDS = ("home", "spot")
B9_FORMS: Dict[str, Dict[str, float]] = {
    "B9 circling": {"alpha": 0.5, "base": 0.5, "gain": 5.0, "tau": 20.0, "steer": 0.0},  # loops; its speed swings without stopping
    "B9 at home": {"alpha": 0.0, "base": 0.5, "gain": 40.0, "tau": 20.0, "steer": 0.0},  # stage 9's setting at home: it does not loop
}
CIRCLING = "B9 circling"
TOWARD, AWAY = math.radians(60.0), math.radians(120.0)  # heading for the light: within 60 degrees; away: beyond 120
SUBSETS = ("all", "transit")  # every moving daylight tick; those more than a falloff length from the source
SUMS = ("ticks", "progress", "speed", "body", "wall", "next", "pull", "path")
DEFAULT_OUT = circle_read.DEFAULT_OUT / "phase"


def wrap(a: np.ndarray) -> np.ndarray:
    """An angle in [-pi, pi)."""
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def pull(cfg: Config, beats: np.ndarray, cos: np.ndarray, sin: np.ndarray) -> Any:
    """From the beats ``(P, N)`` and the cosines and sines of each node's pull direction in the body's frame (its angle
    plus the cilium angle): the speed as a share of ``v_max`` and the direction of the pull in the body's frame, as
    ``protocell.motion.cilia_motion`` makes the velocity."""
    px = (math.pi / cfg.n_wall) * (beats * cos).sum(axis=1)
    py = (math.pi / cfg.n_wall) * (beats * sin).sum(axis=1)
    return np.hypot(px, py), np.arctan2(py, px)


class Recorder:
    """The observer. Each tick, for every cell alive, in daylight and moving: the sector of its direction of travel
    relative to the light, and into that sector its progress toward the light, its speed, its body's turning, and
    whether the pool's edge stopped it; and, for the tick before when that one counted too, the turning of the pull and
    of the path since. A cell that turns clockwise (a negative cilium angle) is mirrored, so every body turns the same
    way."""

    def __init__(self, cfg: Config, starts: Starts, alpha: Any) -> None:
        n = len(starts)
        self.cfg = cfg
        self.alpha = np.broadcast_to(np.asarray(alpha, dtype=np.float64), (n,)).copy()
        self.sign = np.where(np.sin(self.alpha) < 0.0, -1.0, 1.0)
        angle = node_angles(cfg)[None, :] + self.alpha[:, None]
        self.cos, self.sin = np.cos(angle), np.sin(angle)
        self.pos, self.heading = starts.pos.copy(), starts.heading.copy()  # the pose each tick begins with
        self.sums = {k: np.zeros((len(SUBSETS), SECTORS)) for k in SUMS}
        self.last: Optional[tuple] = None

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        cfg = self.cfg
        share, psi = pull(cfg, s["beats"], self.cos, self.sin)
        chi = self.heading + psi  # the direction of travel in the world, before the pool's edge
        to = mouth_position(cfg, s["time"]) - self.pos
        phi = wrap(chi - np.arctan2(to[:, 1], to[:, 0])) * self.sign  # 0: heading for the light
        speed = cfg.v_max * share
        body = cfg.omega_max * s["beats"].mean(axis=1) * np.sin(self.alpha) * self.sign
        keep = s["active"] & (daylight(cfg, s["time"]) > 0.0) & (share > MOVING)
        sector = np.minimum(((phi + math.pi) / (2.0 * math.pi / SECTORS)).astype(np.intp), SECTORS - 1)
        transit = np.hypot(to[:, 0], to[:, 1]) > cfg.cave_falloff
        ahead = self.pos + speed[:, None] * np.stack([np.cos(chi), np.sin(chi)], axis=1)
        wall = (np.hypot(ahead[:, 0], ahead[:, 1]) > cfg.clamp_radius).astype(np.float64)
        progress = speed * np.cos(phi)
        for i, subset in enumerate((np.ones_like(keep), transit)):
            m = keep & subset
            w = sector[m]
            self.sums["ticks"][i] += np.bincount(w, minlength=SECTORS)
            for name, value in (("progress", progress), ("speed", speed), ("body", body), ("wall", wall)):
                self.sums[name][i] += np.bincount(w, weights=value[m], minlength=SECTORS)
        if self.last is not None:
            kept0, sector0, transit0, chi0, psi0 = self.last
            both = kept0 & keep
            dpath, dpull = wrap(chi - chi0) * self.sign, wrap(psi - psi0) * self.sign
            for i, subset in enumerate((np.ones_like(keep), transit0)):
                m = both & subset
                w = sector0[m]
                self.sums["next"][i] += np.bincount(w, minlength=SECTORS)
                self.sums["pull"][i] += np.bincount(w, weights=dpull[m], minlength=SECTORS)
                self.sums["path"][i] += np.bincount(w, weights=dpath[m], minlength=SECTORS)
        self.last = (keep.copy(), sector.copy(), transit.copy(), chi.copy(), psi.copy())
        self.pos, self.heading = s["pos"].copy(), s["heading"].copy()


def over(num: np.ndarray, den: np.ndarray) -> np.ndarray:
    """num / den where den is above 0, else 0."""
    out = np.zeros_like(num, dtype=np.float64)
    np.divide(num, den, out=out, where=den > 0)
    return out


def split(share: np.ndarray, progress: np.ndarray) -> Dict[str, float]:
    """The climb (the mean progress toward the light a tick), and its two parts: what the sectors' progress would give
    if every sector that was visited were held equally long (speed), and the rest (dwell). They sum to the climb."""
    visited = share > 0
    climb = float((share * progress).sum())
    speed_part = float(progress[visited].mean()) if visited.any() else 0.0
    return {"climb": climb, "speed_part": speed_part, "dwell_part": climb - speed_part}


def cancelled(parts: Mapping[str, float]) -> float:
    """The share of the speed part that the dwell part cancels (above 1: more than all of it; below 0: it adds)."""
    if parts["speed_part"] > 0.0:
        return -parts["dwell_part"] / parts["speed_part"]
    return 0.0 if parts["dwell_part"] >= 0.0 else math.inf


def read(sums: Mapping[str, np.ndarray]) -> Dict[str, Any]:
    """Each subset's sectors and what is read from them."""
    centres = (np.arange(SECTORS) + 0.5) * (2.0 * math.pi / SECTORS) - math.pi
    toward, away = np.abs(centres) < TOWARD, np.abs(centres) > AWAY
    out: Dict[str, Any] = {}
    for i, name in enumerate(SUBSETS):
        ticks, nxt = sums["ticks"][i], sums["next"][i]
        total = float(ticks.sum())
        if total == 0.0:
            out[name] = None
            continue
        share = ticks / total
        sectors = {"centre_deg": np.degrees(centres).round(1).tolist(), "share": share.tolist(), "progress": over(sums["progress"][i], ticks).tolist(),
                   "speed": over(sums["speed"][i], ticks).tolist(), "body": over(sums["body"][i], ticks).tolist(),
                   "pull": over(sums["pull"][i], nxt).tolist(), "path": over(sums["path"][i], nxt).tolist()}
        parts = split(share, np.asarray(sectors["progress"]))

        def mean(key: str, den: np.ndarray, which: np.ndarray) -> float:
            return float(sums[key][i][which].sum() / den[which].sum()) if den[which].sum() > 0 else math.nan

        sides = {side: {"share": float(share[which].sum()), "speed": mean("speed", ticks, which), "body": mean("body", ticks, which),
                        "pull": mean("pull", nxt, which), "path": mean("path", nxt, which)} for side, which in (("toward", toward), ("away", away))}
        out[name] = {"ticks": int(total), "at_the_wall": float(sums["wall"][i].sum() / total), "sectors": sectors, **parts, "cancelled": cancelled(parts),
                     "toward": sides["toward"], "away": sides["away"],
                     "speed_ratio": sides["toward"]["speed"] / sides["away"]["speed"] if sides["away"]["speed"] else math.nan,
                     "path_ratio": sides["toward"]["path"] / sides["away"]["path"] if sides["away"]["path"] else math.nan,
                     "body_ratio": sides["toward"]["body"] / sides["away"]["body"] if sides["away"]["body"] else math.nan}
    return out


def cells(cfg: Config, quick: bool) -> Dict[str, Dict[str, Any]]:
    """Each cell's controller spec for one start, and its cilium angle."""
    out: Dict[str, Dict[str, Any]] = {}
    for name, g in circle_read.genomes().items():
        out[name] = {"genome": g, "alpha": float(decode(cfg, stage8.MODE, g[None]).alpha[0])}
    for name, s in B9_FORMS.items():
        out[name] = {"b9": dict(s), "alpha": s["alpha"]}
    if quick:  # the smoke test: one generalist and the circling rule
        keep = (next(iter(circle_read.genomes())), CIRCLING)
        out = {k: out[k] for k in keep}
    return out


def run_one(cfg: Config, starts: Starts, cell: Mapping[str, Any]) -> Dict[str, Any]:
    n = len(starts)
    if "genome" in cell:
        spec: Dict[str, Any] = {"controller": "network", "mode": stage8.MODE, "genomes": np.repeat(cell["genome"][None], n, axis=0)}
    else:
        spec = {"controller": "circlesurge", "rest_below": cfg.rest_below, "floor": stage9.FLOOR, **cell["b9"]}
    recorder = Recorder(cfg, starts, cell["alpha"])
    r = simulate(cfg, starts, spec, seed=SEED, cell_ids=[NOISE_CELL_ID] * n, observe=recorder)
    return {"alpha": float(cell["alpha"]), "fitness": float(np.mean(r.fitness)), "survival": float(np.mean(r.survived)), **read(recorder.sums)}


def predictions(result: Mapping[str, Mapping[str, Any]], five: Sequence[str]) -> List[Dict[str, Any]]:
    """The predictions of docs/prereg/circle.md §6, written before this was built or run. At home they are read on the
    ticks in transit; under the spot on every moving daylight tick."""
    home = {c: result["home"][c]["transit"] for c in result["home"]}
    b9 = home.get(CIRCLING)
    mine = [c for c in five if c in home and home[c] is not None]
    climbing = [c for c in mine if home[c]["climb"] > 0.0]
    less_than_half = [c for c in mine if home[c]["climb"] > 0.0 and home[c]["cancelled"] < 0.5]
    path_slower = [c for c in mine if home[c]["path_ratio"] < home[c]["speed_ratio"]]
    pull_against = [c for c in mine if home[c]["toward"]["pull"] < home[c]["away"]["pull"]]
    spot = {c: result["spot"][c]["all"] for c in five if c in result.get("spot", {}) and result["spot"][c]["all"] is not None}
    spot_ok = [c for c in spot if spot[c]["climb"] > 0.0 and spot[c]["cancelled"] < 0.5]
    n = len(five)
    p = [
        (1, "the circling B9 does not climb: at home its climb is within 0.05 R a tick of zero and its dwell part cancels at least 80% of its speed part",
         b9 is not None and abs(b9["climb"]) <= 0.05 and b9["cancelled"] >= 0.8, None if b9 is None else {k: b9[k] for k in ("climb", "speed_part", "dwell_part", "cancelled")}),
        (2, "at home each of the five generalists climbs, and for at least 4 the dwell part cancels less than half of the speed part",
         len(climbing) == n and len(less_than_half) >= min(4, n), {c: {k: home[c][k] for k in ("climb", "speed_part", "dwell_part", "cancelled")} for c in mine}),
        (3, "for at least 4 of the five at home, the path's turning heading for the light over that heading away is smaller than the same ratio of the speeds",
         len(path_slower) >= min(4, n), {c: {"path_ratio": home[c]["path_ratio"], "speed_ratio": home[c]["speed_ratio"], "body_ratio": home[c]["body_ratio"]} for c in mine}),
        (4, "for at least 3 of the five at home, the pull's direction turns against the body's turning more while heading for the light than while heading away",
         len(pull_against) >= min(3, n), {c: {"toward": home[c]["toward"]["pull"], "away": home[c]["away"]["pull"]} for c in mine}),
        (5, "under the spot, for at least 4 of the five, the cell closes on the light and the dwell part cancels less than half of the speed part",
         len(spot_ok) >= min(4, n), {c: {k: spot[c][k] for k in ("climb", "speed_part", "dwell_part", "cancelled")} for c in spot}),
    ]
    return [{"number": k, "text": t, "holds": bool(h), "values": v} for k, t, h, v in p]


def main(argv: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--quick", action="store_true", help="the smoke test (short days, four starts, two cells): not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:6.0f}s {msg}", flush=True)

    names = list(cells(stage8.world(WORLDS[0], args.quick), args.quick))
    manifest = build_manifest(protocol="circle/phase", settings={"cells": names, "worlds": list(WORLDS), "starts": 4 if args.quick else STARTS, "sectors": SECTORS,
                                                                "moving": MOVING, "b9": B9_FORMS, "toward_deg": 60, "away_deg": 120, "quick": args.quick},
                              seeds=[SEED], extra={"out": str(args.out)})
    result: Dict[str, Dict[str, Any]] = {}
    rows: List[Dict[str, Any]] = []
    for w in WORLDS:
        cfg = stage8.world(w, args.quick)
        starts = sample_starts(cfg, "cave", 4 if args.quick else STARTS, SEED)
        mine = cells(cfg, args.quick)
        result[w] = {}
        for name, cell in mine.items():
            r = run_one(cfg, starts, cell)
            result[w][name] = r
            for subset in SUBSETS:
                s = r[subset]
                if s is None:
                    continue
                for k in range(SECTORS):
                    rows.append({"world": w, "cell": name, "subset": subset, "centre_deg": s["sectors"]["centre_deg"][k],
                                 **{q: s["sectors"][q][k] for q in ("share", "progress", "speed", "body", "pull", "path")}})
            a = r["transit"] or {}
            log(f"{w} {name}: fitness {r['fitness']:.3f}; in transit: climb {a.get('climb', math.nan):+.3f} R a tick = speed part {a.get('speed_part', math.nan):+.3f} "
                f"+ dwell part {a.get('dwell_part', math.nan):+.3f}; toward over away: speed x{a.get('speed_ratio', math.nan):.2f}, path turning x{a.get('path_ratio', math.nan):.2f}, "
                f"body turning x{a.get('body_ratio', math.nan):.2f}")
    five = [c for c in names if c not in B9_FORMS]
    summary = {"result": result, "predictions": predictions(result, five), "quick": args.quick}
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "sectors.csv", ("world", "cell", "subset", "centre_deg", "share", "progress", "speed", "body", "pull", "path"), rows)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=float) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(args.out / "manifest.json", manifest)
    for q in summary["predictions"]:
        log(f"prediction {q['number']}: {'holds' if q['holds'] else 'FAILS'}: {q['text']}")
    return summary


if __name__ == "__main__":
    main(sys.argv[1:])
