"""After the reading of stage 20, in none of its plan (docs/prereg/stage20.md §10): what did the light-eaters that evolved learn?

Parts, on the compiled pool:
  ``smelled``  the two that can hide, with their scent as ever and all else as they evolved with it: is it the hiding that does it? And the
               same on both engines: the judging pools again, whose lives on the reference are in ``look/look.json``.
  ``meets``    the three champions among every hunter there is, on the pools D150 and D153 used for that (24 a world, seed 77).
  ``kernels``  the two that can hide on both compiled kernels, the exact one, which is the reference's arithmetic, and the searches' fast one:
               does the fast one lean, for either of them? 100 pools a world (seed 7210).
  ``read``     prints what they left, and from ``look/look.json`` how much of its time each light-eater has the hunter near.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage20_after --part meets --workers 2
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage18, stage18_parts, stage19, stage19_look, stage20, stage20_look
from experiments.stage1 import bootstrap_ci
from protocell import cell, fastpool
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.tables import write_csv
from protocell.world import sample_starts

BOOTSTRAP_SEED, KERNELS_EACH, KERNELS_SEED = 7209, 100, 7210
HIDING = (stage20_look.GROWN, stage20_look.BOLTED)


def smelled_job(j: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, t0, rows = j["world"], j["quick"], j["out"], time.time(), []
    cfg = stage20.world(world, quick, out)
    mine, hunter = stage20_look.join([stage20.decoded(cfg, stage20_look.champion(cfg, who, out)) for who in HIDING]), stage20.opponents(cfg, out)
    n = 2 if quick else stage20_look.POOLS[1]
    starts = sample_starts(cfg, "cave", n, stage20_look.SEED)
    for scent, rules in (("hushed", stage20.HIDE), ("as ever", dataclasses.replace(stage20.HIDE, hush=0.0))):
        for i in range(n):
            r, _ = fastpool.run_pools(cfg, starts, i, rules, mine, hunter, [fastpool.Team(k, 0) for k in range(len(HIDING))], seed=stage20_look.SEED)
            rows += [{"world": world, "pool": int(starts.index[i]), "who": who, "scent": scent, "score": float(r.eater_fitness[k].mean()), "eaten": float((r.eater_cause[k] == stage20.pool.EATEN).mean()), "hunter_lived": int(r.hunter_survived[k, 0]),
                      "catches_a_day": float(r.catches[k] / (r.ticks[k] / cfg.day_ticks))} for k, who in enumerate(HIDING)]
    print(f"{time.time() - t0:7.0f}s smelled, {world}", flush=True)
    return rows


def hunters_there_are(cfg: Any) -> Dict[str, Any]:
    """Every hunter evolved so far, and the one they began from: its rules' dial, and its network."""
    old = {name: (stage18.SECOND_RULES, g) for name, g in stage18_parts.hunters_there_are(cfg, stage18.DEFAULT_OUT).items()}
    new = {f"{arm} {stage19.seed_for(arm, 1)}": (stage19.parts_of(arm)[0], stage19_look.champion(stage19.world("home", False), arm, stage19.DEFAULT_OUT)) for arm in stage19.ARMS}
    return {name: (rules, cell.decode(cfg, stage20.FIVE, np.asarray(g)[None])) for name, (rules, g) in {**old, **new}.items()}


def meets_job(j: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, t0, rows, each = j["world"], j["quick"], j["out"], time.time(), [], 2 if j["quick"] else stage18_parts.EACH
    cfg = stage20.world(world, quick, out)
    starts = sample_starts(cfg, "cave", each, stage18_parts.SEED)
    for name, (theirs, hunter) in hunters_there_are(cfg).items():
        for who in stage20.ARMS:
            p, rules = stage20.decoded(cfg, stage20_look.champion(cfg, who, out)), dataclasses.replace(theirs, hush=stage20.parts_of(who)[0].hush, dash=stage20.parts_of(who)[0].dash)
            for i in range(each):
                r, _ = fastpool.run_pools(cfg, starts, i, rules, p, hunter, [fastpool.Team(0, 0)], seed=stage18_parts.SEED)
                rows.append({"world": world, "pool": int(starts.index[i]), "hunter": name, "eater": who, "score": float(r.eater_fitness[0].mean()), "eaten": float((r.eater_cause[0] == stage20.pool.EATEN).mean()), "hunter_lived": int(r.hunter_survived[0, 0])})
    print(f"{time.time() - t0:7.0f}s meets, {world}", flush=True)
    return rows


def kernels_job(j: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, t0, rows, each = j["world"], j["quick"], j["out"], time.time(), [], 2 if j["quick"] else KERNELS_EACH
    cfg = stage20.world(world, quick, out)
    mine, hunter = stage20_look.join([stage20.decoded(cfg, stage20_look.champion(cfg, who, out)) for who in HIDING]), stage20.opponents(cfg, out)
    starts = sample_starts(cfg, "cave", each, KERNELS_SEED)
    for i in range(j["part"], each, 2):
        for exact in (True, False):
            r, _ = fastpool.run_pools(cfg, starts, i, stage20.HIDE, mine, hunter, [fastpool.Team(k, 0) for k in range(len(HIDING))], seed=KERNELS_SEED, strict=exact)
            rows += [{"world": world, "pool": int(starts.index[i]), "who": who, "kernel": "exact" if exact else "fast", "score": float(r.eater_fitness[k].mean())} for k, who in enumerate(HIDING)]
    print(f"{time.time() - t0:7.0f}s kernels, {world}", flush=True)
    return rows


def go(part: str, out_root: Path, workers: int, quick: bool) -> Path:
    out, t0 = out_root / "after" / part, time.time()
    manifest = build_manifest(protocol=f"stage20/after-{part}", settings={"quick": quick, "engine": "the compiled pool (protocell/fastpool.py)"}, seeds=[{"smelled": stage20_look.SEED, "meets": stage18_parts.SEED, "kernels": KERNELS_SEED}[part]], extra={"out": str(out)})
    jobs = [{"world": w, "quick": quick, "out": out_root, "part": k} for k in (range(2) if part == "kernels" else (0,)) for w in stage20.TRAINED]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = [r for rs in ex.map({"smelled": smelled_job, "meets": meets_job, "kernels": kernels_job}[part], jobs) for r in rs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


def read(out_root: Path, quick: bool) -> Dict[str, Any]:
    n, told = 200 if quick else 10_000, {"smelled": {}, "engines": {}, "meets": {}, "time": {}}
    look = json.loads((out_root / "look" / "look.json").read_text())["results"]
    rows = list(csv.DictReader((out_root / "after" / "smelled" / "per_pool.csv").open()))
    for a, who in enumerate(HIDING):
        for scent in ("hushed", "as ever"):
            m = [r for r in rows if r["who"] == who and r["scent"] == scent]
            v = told["smelled"].setdefault(who, {})[scent] = {k: float(np.mean([float(r[k]) for r in m])) for k in ("score", "eaten", "hunter_lived", "catches_a_day")}
            print(f"{who:12s} its scent {scent:8s} {v['score']:.3f}, {v['eaten']:.0%} eaten, {v['hunter_lived']:.0%} of the hunter's lives last, {v['catches_a_day']:.1f} catches a day")
        fast = {(r["world"], int(r["pool"])): float(r["score"]) for r in rows if r["who"] == who and r["scent"] == "hushed"}
        ref = {(r["world"], row["pool"]): row["score"] for r in look if r["who"] == who and r["hunted"] for row in r["rows"]}
        d = np.array([fast[k] - ref[k] for k in sorted(ref)])
        told["engines"][who] = dict(zip(("mean", "low", "high"), bootstrap_ci(d, a, n, seed=BOOTSTRAP_SEED)))
        print(f"{who:12s} on the same pools, the compiled pool less the reference: {told['engines'][who]['mean']:+.3f} [{told['engines'][who]['low']:+.3f}, {told['engines'][who]['high']:+.3f}]")
    rows = list(csv.DictReader((out_root / "after" / "meets" / "per_pool.csv").open()))
    for hunter in dict.fromkeys(r["hunter"] for r in rows):
        for who in stage20.ARMS:
            m = [r for r in rows if r["hunter"] == hunter and r["eater"] == who]
            told["meets"].setdefault(hunter, {})[who] = {k: float(np.mean([float(r[k]) for r in m])) for k in ("score", "eaten", "hunter_lived")}
        print(f"{hunter:22s} " + "; ".join(f"{who}: {v['score']:.3f}, {v['eaten']:.0%} eaten, {v['hunter_lived']:.0%} of its lives last" for who, v in told["meets"][hunter].items()))
    for who in stage20_look.WHO:
        t = np.sum([np.sum(r["use"]["ticks"], axis=0) for r in look if r["who"] == who and r["hunted"]], axis=0)
        told["time"][who] = (t / t.sum()).tolist()
        print(f"{who:46s} its time with the hunter within 400 R {t[:3].sum() / t.sum():.1%}, within 1,000 R {t[:5].sum() / t.sum():.1%}")
    rows = list(csv.DictReader((out_root / "after" / "kernels" / "per_pool.csv").open()))
    s = {(who, k): np.array([float(r["score"]) for r in sorted((r for r in rows if r["who"] == who and r["kernel"] == k), key=lambda r: (r["world"], int(r["pool"])))]) for who in HIDING for k in ("exact", "fast")}
    told["kernels"] = {**{f"{who}, fast less exact": dict(zip(("mean", "low", "high"), bootstrap_ci(s[who, "fast"] - s[who, "exact"], 10 + a, n, seed=BOOTSTRAP_SEED))) for a, who in enumerate(HIDING)},
                       **{f"grown less bolted, on the {k} one": dict(zip(("mean", "low", "high"), bootstrap_ci(s[HIDING[0], k] - s[HIDING[1], k], 12 + a, n, seed=BOOTSTRAP_SEED))) for a, k in enumerate(("exact", "fast"))}}
    for name, v in told["kernels"].items():
        print(f"{name}, {len(s[HIDING[0], 'exact'])} pools: {v['mean']:+.4f} [{v['low']:+.4f}, {v['high']:+.4f}]")
    (out_root / "after" / "summary.json").write_text(json.dumps(told, indent=1) + "\n")
    return told


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=["smelled", "meets", "kernels", "read"])
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=stage20.DEFAULT_OUT)
    args = parser.parse_args(argv)
    return read(args.out, args.quick) if args.part == "read" else go(args.part, args.out, args.workers, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
