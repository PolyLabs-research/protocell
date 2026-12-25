"""The pilots judged on pools of their own (docs/prereg/stage18.md §13 to §15): pools 1 to 25 of the trained worlds (seed 95), which
no search, no choice and no test uses, on the reference shared pool.

``--side hunters`` (§13, §14): the start hunter and both pilot champions among the two evolved light-eaters: how they do, how fast each
swims and where its valves stand by how near its nearest prey is, and what it catches of each light-eater.
``--side eaters`` (§15, the light-eaters' turn): the evolved light-eater both arms went on from and both champions, among the hunter
that makes a living and with no hunter at all: how they do, how they end, what becomes of the hunter, and how fast each swims and
where its valves stand by how near the hunter is.

Parts:
  ``live``  the pools, under the rules of the replicate named (1: the first; 11: the owner's second).
  ``read``  the marks and predictions of amendment A3 (hunters) or A4 (light-eaters), the second rules' only.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage18_look --side eaters --part live --replicate 11 --workers 2
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage10b_test as test
from experiments import stage17_look as look
from experiments import stage18
from experiments.stage18_test import Use
from experiments.stage1 import bootstrap_ci
from protocell import cell, keeper, pool
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.poolsearch import met
from protocell.sim import BURNT, STARVED
from protocell.world import sample_starts

POOLS = (1, 25)
EDGES = np.array([0.0, 100.0, 200.0, 400.0, 600.0, 1000.0, 2000.0, 5000.0, np.inf])  # R: how near the nearest light-eater is
START, ARMS = "the start hunter", ("hunters-bolted", "hunters-grown")
FAST_WITHIN = 400.0
BOOTSTRAP_SEED, RESAMPLES = 182, 10_000
DEFAULT_OUT = stage18.DEFAULT_OUT / "pilot-look"
NEWBORN = 12.0  # R a tick: a body makes at most 10, so a longer step is a newborn's place


class Hunt:
    """The hunters' way a tick, their beat and their valves, summed by how near the nearest light-eater is when the tick begins."""

    def __init__(self, eaters: int) -> None:
        self.n, self.before, self.longest = eaters, None, NEWBORN
        self.sums = {k: np.zeros(len(EDGES) - 1) for k in ("ticks", "beat", "food", "other", "moves", "way")}

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        on, h = np.asarray(s["going"]), s["hunter_pos"]
        prey = s["pos"].reshape(len(on), self.n, 2)
        if self.before is not None:
            pos, place, was_on = self.before
            way = np.hypot(*(h - pos).T)
            m = was_on & on & (way < self.longest)
            np.add.at(self.sums["moves"], place[m], 1.0)
            np.add.at(self.sums["way"], place[m], way[m])
        place = np.searchsorted(EDGES, np.sqrt(((prey - h[:, None]) ** 2).sum(axis=2)).min(axis=1), side="right") - 1
        out, p = s["hunters"].output, s["hunters"].params
        np.add.at(self.sums["ticks"], place[on], 1.0)
        np.add.at(self.sums["beat"], place[on], out[on, :16].mean(axis=1))
        if p.valve2 is not None:
            np.add.at(self.sums["food"], place[on], keeper.valve(out[on, p.valve]))
            np.add.at(self.sums["other"], place[on], keeper.valve_other(out[on, p.valve2]))
        self.before = (h.copy(), place, on.copy())


def live_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One hunter in one world."""
    world, arm, replicate, quick, t0 = job["world"], job["arm"], job["replicate"], job["quick"], time.time()
    cfg, rules = test.test_world(world, "grown", quick), stage18.rules_of(replicate)
    lo, hi = (1, 2) if quick else POOLS
    starts = sample_starts(cfg, "cave", hi, test.TEST_SEED).take(range(lo - 1, hi))
    n = len(starts)
    if arm is None:
        hunters: Any = look.hunters(np.full(n, pool.SMELL))
    else:
        genome = np.asarray(json.loads((job["runs"] / stage18.run_dir(arm, replicate) / "champion.json").read_text())["genome"], dtype=np.float64)

        def hunters(c: Any, p: int) -> pool.Forager:
            c = stage18.world(world, quick)  # with the finished swimmer, for the bolted arm
            return pool.Forager(c, cell.decode(c, stage18.parts_of(arm)[2], np.repeat(genome[None], p, axis=0)))
    watch = Hunt(rules.eaters)
    r = pool.simulate_pools(cfg, starts, rules, stage18.evolved_prey(starts, rules.eaters, job["runs"]), hunters, seed=test.TEST_SEED, observe=watch)
    print(f"{time.time() - t0:7.0f}s {world}, {arm or START}", flush=True)
    return {"world": world, "hunter": arm or START, "sums": {k: v.tolist() for k, v in watch.sums.items()},
            "rows": [{"pool": int(starts.index[i]), "prey": met(starts.index[i], len(stage18.prey(job["runs"])["cells"])), "score": float(r.hunter_fitness[i, 0]), "lived": int(r.hunter_survived[i, 0]),
                      "death": int(r.hunter_death[i, 0]), "catches": int(r.catches[i]), "days": float(r.ticks[i] / cfg.day_ticks), "eaten_reserve": float(r.eaten_reserve[i]),
                      "eaters": float(r.eater_fitness[i].mean()), "eaten": float((r.eater_cause[i] == pool.EATEN).mean())} for i in range(n)]}


def live(out_root: Path, replicate: int, workers: int, quick: bool, runs: Path = stage18.DEFAULT_OUT) -> Path:
    out, t0 = out_root / ("hunters-2" if stage18.second(replicate) else "hunters-1"), time.time()
    manifest = build_manifest(protocol="stage18/look", settings={"replicate": replicate, "rules": stage18.rules_of(replicate).__dict__, "pools": list(POOLS), "hunters": [START, *ARMS],
                                                                 "engine": "the reference (protocell.pool)", "quick": quick}, seeds=[test.TEST_SEED], extra={"out": str(out)})
    jobs = [{"world": w, "arm": a, "replicate": replicate, "quick": quick, "runs": runs} for a in (None, *ARMS) for w in test.TRAINED]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        results = list(ex.map(live_job, jobs))
    out.mkdir(parents=True, exist_ok=True)
    (out / "look.json").write_text(json.dumps({"edges": [float(e) if np.isfinite(e) else None for e in EDGES], "results": results}) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


def of(results: Sequence[Mapping[str, Any]], hunter: str) -> Tuple[Dict[str, np.ndarray], Dict[str, np.ndarray]]:
    """A hunter's pools, each column by world and pool, and its summed use."""
    mine = sorted((r for r in results if r["hunter"] == hunter), key=lambda r: test.TRAINED.index(r["world"]))
    keys = mine[0]["rows"][0].keys()
    return {k: np.array([[row[k] for row in r["rows"]] for r in mine], dtype=float) for k in keys}, {k: np.sum([r["sums"][k] for r in mine], axis=0) for k in mine[0]["sums"]}


def read(out_root: Path, quick: bool) -> Dict[str, Any]:
    """Amendment A3's marks and predictions."""
    resamples = 200 if quick else RESAMPLES
    results = json.loads((out_root / "hunters-2" / "look.json").read_text())["results"]
    near = int(np.searchsorted(EDGES, FAST_WITHIN))
    cells: Dict[str, Any] = {}
    data = {h: of(results, h) for h in (START, *ARMS)}
    for key, (h, (c, use)) in enumerate(data.items()):
        less = bootstrap_ci((c["score"] - data[START][0]["score"]).ravel(), key, resamples, seed=BOOTSTRAP_SEED)
        cells[h] = {"score": float(c["score"].mean()), "by_world": dict(zip(test.TRAINED, map(float, c["score"].mean(axis=1)))), "lived": float(c["lived"].mean()), "less_start": dict(zip(("mean", "low", "high"), less)),
                    "catches_a_day": float((c["catches"] / c["days"]).mean()), "of_each": [float((c["catches"] / c["days"])[c["prey"] == k].mean()) for k in np.unique(c["prey"])],
                    "meal": float(c["eaten_reserve"].sum() / max(1.0, c["catches"].sum())), "eaters": float(c["eaters"].mean()), "eaten": float(c["eaten"].mean()),
                    "way_near": float(use["way"][:near].sum() / max(1.0, use["moves"][:near].sum())), "way": (use["way"] / np.maximum(use["moves"], 1.0)).tolist(),
                    "food": (use["food"] / np.maximum(use["ticks"], 1.0)).tolist(), "other": (use["other"] / np.maximum(use["ticks"], 1.0)).tolist(), "beat": (use["beat"] / np.maximum(use["ticks"], 1.0)).tolist()}
        cells[h]["works"], cells[h]["makes_a_living"] = bool(less[1] > 0), bool(cells[h]["lived"] >= stage18.LIVING)
    b, g = (cells[a] for a in ARMS)
    apart = bootstrap_ci((data[ARMS[1]][0]["score"] - data[ARMS[0]][0]["score"]).ravel(), 10, resamples, seed=BOOTSTRAP_SEED)
    better = max(ARMS, key=lambda a: cells[a]["score"])
    predictions = [(1, "both work: each beats the start hunter, the interval above 0", b["works"] and g["works"]),
                   (2, "at least one makes a living", b["makes_a_living"] or g["makes_a_living"]),
                   (3, "the bolted one is ahead of the grown one, the interval clear of 0", apart[2] < 0),
                   (4, "within 400 R of its prey the grown one makes at least 1.1 times the bolted one's way a tick", g["way_near"] >= 1.1 * b["way_near"]),
                   (5, "against the better of the two the light-eaters still score at least 0.20", cells[better]["eaters"] >= 0.20)]
    out = {"cells": cells, "grown_less_bolted": dict(zip(("mean", "low", "high"), apart)), "better": better, "predictions": [{"number": n, "text": t, "holds": bool(x)} for n, t, x in predictions]}
    (out_root / "hunters-2" / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for h, v in cells.items():
        print(f"{h:16s} {v['score']:.3f} " + " ".join(f"{w} {x:.3f}" for w, x in v["by_world"].items()) + f"; {v['lived']:.0%} live; less the start hunter {v['less_start']['mean']:+.3f} [{v['less_start']['low']:+.3f}, {v['less_start']['high']:+.3f}]; "
              f"{v['catches_a_day']:.1f} catches a day (" + ", ".join(f"{x:.1f}" for x in v["of_each"]) + f"), meals of {v['meal']:.2f}; the light-eaters {v['eaters']:.3f}, {v['eaten']:.0%} eaten")
        print("    way a tick by its nearest prey " + ", ".join(f"{int(lo)}-{'' if np.isinf(hi) else int(hi)}: {x:.2f}" for lo, hi, x in zip(EDGES[:-1], EDGES[1:], v["way"])) + f"; within 400 R {v['way_near']:.2f}")
        print("    valves, food " + " ".join(f"{x:+.2f}" for x in v["food"]) + "; other " + " ".join(f"{x:+.2f}" for x in v["other"]) + "; beat " + " ".join(f"{x:.2f}" for x in v["beat"]), flush=True)
    print(f"grown less bolted {apart[0]:+.3f} [{apart[1]:+.3f}, {apart[2]:+.3f}]")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


# --- the light-eaters' turn (amendment A4) ------------------------------------------------------------------------------------

BEGAN, EATER_ARMS = "the light-eater they began as", ("eaters-bolted", "eaters-grown")


def eaters_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One light-eater in one world, among the evolved hunter or with none."""
    world, arm, replicate, quick, hunted, runs, t0 = job["world"], job["arm"], job["replicate"], job["quick"], job["hunted"], job["runs"], time.time()
    cfg, rules = test.test_world(world, "grown", quick), stage18.rules_of(replicate)
    rules = rules if hunted else dataclasses.replace(rules, hunters=0)
    lo, hi = (1, 2) if quick else POOLS
    starts = sample_starts(cfg, "cave", hi, test.TEST_SEED).take(range(lo - 1, hi))
    if arm is None:
        genome = stage18.start_genome(stage18.world(world, quick), "eaters-grown", replicate, runs)
    else:
        genome = stage18.as_grown(stage18.world(world, quick), arm, np.asarray(json.loads((runs / stage18.run_dir(arm, replicate) / "champion.json").read_text())["genome"], dtype=np.float64))
    use = Use(cfg, starts, rules.eaters, rules.hunters) if hunted else None
    r = pool.simulate_pools(cfg, starts, rules, lambda c, p: pool.Forager(c, cell.decode(c, "k-forage-grown", np.repeat(genome[None], p, axis=0))), stage18.evolved_hunters(runs) if hunted else None,
                            seed=test.TEST_SEED, observe=use)
    print(f"{time.time() - t0:7.0f}s {world}, {arm or BEGAN}{'' if hunted else ', no hunter'}", flush=True)
    ends = lambda k, i: float((r.eater_cause[i] == k).mean())  # noqa: E731
    return {"world": world, "cell": arm or BEGAN, "hunted": hunted, "use": None if use is None else use.told(),
            "rows": [{"pool": int(starts.index[i]), "score": float(r.eater_fitness[i].mean()), "lived": float(r.eater_survived[i].mean()), "eaten": ends(pool.EATEN, i), "burnt": ends(BURNT, i), "starved": ends(STARVED, i),
                      "hunter": float(r.hunter_fitness[i, 0]) if hunted else -1.0, "hunter_lived": int(r.hunter_survived[i, 0]) if hunted else -1, "catches": int(r.catches[i]), "days": float(r.ticks[i] / cfg.day_ticks)}
                     for i in range(len(starts))]}


def live_eaters(out_root: Path, replicate: int, workers: int, quick: bool, runs: Path = stage18.DEFAULT_OUT) -> Path:
    if not stage18.second(replicate):
        raise SystemExit("the light-eaters' turn is the second rules'")
    out, t0 = out_root / "eaters-2", time.time()
    manifest = build_manifest(protocol="stage18/look-eaters", settings={"replicate": replicate, "rules": stage18.rules_of(replicate).__dict__, "pools": list(POOLS), "cells": [BEGAN, *EATER_ARMS],
                                                                        "met": [[c["arm"], c["seed"]] for c in stage18.predator(runs)["cells"]], "engine": "the reference (protocell.pool)", "quick": quick},
                              seeds=[test.TEST_SEED], extra={"out": str(out)})
    jobs = [{"world": w, "arm": a, "replicate": replicate, "quick": quick, "hunted": h, "runs": runs} for h in (True, False) for a in (None, *EATER_ARMS) for w in test.TRAINED]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        results = list(ex.map(eaters_job, jobs))
    out.mkdir(parents=True, exist_ok=True)
    (out / "look.json").write_text(json.dumps({"edges": [float(e) if np.isfinite(e) else None for e in EDGES], "results": results}) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


def read_eaters(out_root: Path, quick: bool) -> Dict[str, Any]:
    """Amendment A4's marks and predictions."""
    resamples = 200 if quick else RESAMPLES
    results = json.loads((out_root / "eaters-2" / "look.json").read_text())["results"]
    near = int(np.searchsorted(EDGES, FAST_WITHIN))

    def rows_of(name: str, hunted: bool) -> Dict[str, np.ndarray]:
        mine = sorted((r for r in results if r["cell"] == name and r["hunted"] == hunted), key=lambda r: test.TRAINED.index(r["world"]))
        return {k: np.array([[row[k] for row in r["rows"]] for r in mine], dtype=float) for k in mine[0]["rows"][0]}

    def use_of(name: str) -> Dict[str, np.ndarray]:
        return {k: np.sum([np.sum(r["use"][k], axis=0) for r in results if r["cell"] == name and r["hunted"]], axis=0) for k in ("ticks", "food", "other", "moves", "way")}

    began, cells = rows_of(BEGAN, True), {}
    for key, name in enumerate((BEGAN, *EATER_ARMS)):
        c, alone, use = rows_of(name, True), rows_of(name, False), use_of(name)
        less = bootstrap_ci((c["score"] - began["score"]).ravel(), 20 + key, resamples, seed=BOOTSTRAP_SEED)
        per = lambda k, of_: (use[k] / np.maximum(use[of_], 1.0)).tolist()  # noqa: E731, B023
        cells[name] = {**{k: float(c[k].mean()) for k in ("score", "lived", "eaten", "burnt", "starved", "hunter", "hunter_lived")}, "by_world": dict(zip(test.TRAINED, map(float, c["score"].mean(axis=1)))),
                       "less_began": dict(zip(("mean", "low", "high"), less)), "catches_a_day": float((c["catches"] / c["days"]).mean()), "alone": float(alone["score"].mean()), "alone_lived": float(alone["lived"].mean()),
                       "way_near": float(use["way"][:near].sum() / max(1.0, use["moves"][:near].sum())), "way": per("way", "moves"), "food": per("food", "ticks"), "other": per("other", "ticks"),
                       "works": bool(less[1] > 0), "gets_away": bool(c["hunter_lived"].mean() < stage18.LIVING)}
    b, g = (cells[a] for a in EATER_ARMS)
    apart = bootstrap_ci((rows_of(EATER_ARMS[1], True)["score"] - rows_of(EATER_ARMS[0], True)["score"]).ravel(), 30, resamples, seed=BOOTSTRAP_SEED)
    predictions = [(1, "both work: each beats the light-eater it began as, the interval above 0", b["works"] and g["works"]),
                   (2, "the grown one is ahead of the bolted one, the interval clear of 0", apart[1] > 0),
                   (3, "with the hunter within 400 R the grown one makes at least 1.2 times the bolted one's way a tick", g["way_near"] >= 1.2 * b["way_near"]),
                   (4, "the grown one gets away and the bolted one does not: under half of the hunter's lives last against the one, and at least half against the other", g["gets_away"] and not b["gets_away"]),
                   (5, "the grown one scores at least 0.25", g["score"] >= 0.25)]
    out = {"cells": cells, "grown_less_bolted": dict(zip(("mean", "low", "high"), apart)), "predictions": [{"number": n, "text": t, "holds": bool(x)} for n, t, x in predictions]}
    (out_root / "eaters-2" / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for name, v in cells.items():
        print(f"{name:30s} {v['score']:.3f} " + " ".join(f"{w} {x:.3f}" for w, x in v["by_world"].items()) + f"; less what it began as {v['less_began']['mean']:+.3f} [{v['less_began']['low']:+.3f}, {v['less_began']['high']:+.3f}]; "
              f"{v['lived']:.0%} live, {v['eaten']:.0%} eaten, {v['burnt']:.0%} burnt, {v['starved']:.0%} starved; {v['catches_a_day']:.1f} catches a day, the hunter {v['hunter']:.3f}, {v['hunter_lived']:.0%} live; with no hunter {v['alone']:.3f}")
        print("    way a tick by the hunter's distance " + ", ".join(f"{int(lo)}-{'' if np.isinf(hi) else int(hi)}: {x:.2f}" for lo, hi, x in zip(EDGES[:-1], EDGES[1:], v["way"])) + f"; within 400 R {v['way_near']:.2f}")
        print("    valves, food " + " ".join(f"{x:+.2f}" for x in v["food"]) + "; other " + " ".join(f"{x:+.2f}" for x in v["other"]), flush=True)
    print(f"grown less bolted {apart[0]:+.3f} [{apart[1]:+.3f}, {apart[2]:+.3f}]")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=["live", "read"])
    parser.add_argument("--side", choices=["hunters", "eaters"], default="hunters")
    parser.add_argument("--replicate", type=int, default=11)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.side == "eaters":
        return read_eaters(args.out, args.quick) if args.part == "read" else live_eaters(args.out, args.replicate, args.workers, args.quick)
    return read(args.out, args.quick) if args.part == "read" else live(args.out, args.replicate, args.workers, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
