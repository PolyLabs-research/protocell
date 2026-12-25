"""After the reading of stage 19, in none of its plan (docs/prereg/stage19.md §10): what do the hunters that evolved do with the dial?

Parts:
  ``motion``  on the reference, pools 1 to 8 of each world (seed 95): the way each hunter makes in a tick and the headway it makes over
              a minute, its spin, its beat and what its swimming costs, how fast it closes on its nearest prey; and how much its
              keeper's three working neurons move about.
  ``held``    is the keeper more than a setting? Each hunter with a dial as it is, and with its keeper's dial, its valves, or all three
              held at the averages ``motion`` found; on the compiled pool, 50 pools a world (seed 1905).
  ``prey``    the same question of the light-eater whose two parts fit one another (18121, D150), among the hunter it got away from: as it
              is, and with its valves held at the averages stage 18's look found; on the same 50 pools a world.
  ``meets``   the three hunters of this stage among every light-eater there is, on D150's pools (24 a world, seed 77).
  ``read``    prints what they left.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage19_after --part motion --workers 2
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage18, stage18_parts, stage19, stage19_look
from experiments.stage1 import bootstrap_ci
from protocell import cell, fastpool, keeper
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.pool import EATEN
from protocell.tables import write_csv
from protocell.world import sample_starts

LAG = 60  # ticks: a minute
NEWBORN = 25.0  # R a tick: with the dial at its most a body makes at most 20, so a longer step is a newborn's place
MOTION_POOLS = (1, 8)
HELD_EACH, HELD_SEED, BOOTSTRAP_SEED = 50, 1905, 1906
WORKING = {"food": 0, "dial": keeper.THROTTLE, "other": keeper.FORAGER - 1}  # the keeper's neurons that do something
WITH_DIAL = (stage19_look.GROWN, stage19_look.BOLTED)
AS_IT_IS, DIAL_HELD, VALVES_HELD, ALL_HELD = "as it is", "its dial held", "its valves held", "all three held"
HELD = {AS_IT_IS: (), DIAL_HELD: ("dial",), VALVES_HELD: ("food", "other"), ALL_HELD: ("food", "dial", "other")}


def hunter_of(cfg: Config, who: str, out: Path) -> np.ndarray:
    return stage19.start_genome(cfg, stage19_look.GROWN) if who == stage19_look.BEGAN else stage19.by_hand(cfg) if who == stage19_look.HAND else stage19_look.champion(cfg, who, out)


def rules_for(who: str) -> Any:
    return stage19.TWIN if who in (stage19_look.BEGAN, stage19_look.TWIN) else stage19.DIAL


class Motion:
    """How one hunter a pool moves, summed over its ticks."""

    def __init__(self, cfg: Config, eaters: int, most: float) -> None:
        self.cfg, self.n, self.most = cfg, eaters, most
        self.trail: List[Any] = []  # the hunters' and the prey's places over the last LAG ticks
        self.age: Optional[np.ndarray] = None
        self.sums = {k: 0.0 for k in ("ticks", "way", "way_n", "headway", "headway_n", "spin", "beat", "cost", "closing", "closing_n", "prey_way", "prey_way_n")}
        self.m = {k: np.zeros(3) for k in WORKING}  # each working neuron's output: how many, the sum, the sum of squares

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        on, h, turn = np.asarray(s["going"]), s["hunter_pos"].copy(), s["hunter_heading"].copy()
        prey, born = s["pos"].reshape(len(on), self.n, 2).copy(), s["dead"].reshape(len(on), self.n).copy()
        out, p = s["hunters"].output, s["hunters"].params
        beat, dial = out[:, :self.cfg.n_wall].mean(axis=1), keeper.throttle(out[:, p.valve + keeper.THROTTLE], self.most) if self.most != 1.0 else np.ones(len(on))
        self.sums["ticks"] += on.sum()
        self.sums["beat"] += beat[on].sum()
        self.sums["cost"] += (1.0 + self.cfg.c1 / self.cfg.c0 * beat * dial * dial)[on].sum()  # in what lying still costs
        for k, j in WORKING.items():
            x = out[on, p.valve + j]
            self.m[k] += np.array([on.sum(), x.sum(), (x * x).sum()])
        if self.trail:
            h0, turn0, prey0 = self.trail[-1]
            step = np.hypot(*(h - h0).T)
            same = step < NEWBORN
            self.age = np.where(same, self.age + 1, 0)
            m = on & same
            self.sums["way"] += step[m].sum()
            self.sums["way_n"] += m.sum()
            self.sums["spin"] += np.abs((turn - turn0 + np.pi) % (2.0 * np.pi) - np.pi)[m].sum()
            d0 = np.sqrt(((prey0 - h0[:, None]) ** 2).sum(axis=2))
            j = d0.argmin(axis=1)
            row = np.arange(len(on))
            near = m & (d0[row, j] >= 100.0) & (d0[row, j] < 1000.0) & ~born[row, j]
            d1 = np.sqrt(((prey[row, j] - h) ** 2).sum(axis=1))
            self.sums["closing"] += (d0[row, j] - d1)[near].sum()
            self.sums["closing_n"] += near.sum()
            self.sums["prey_way"] += np.hypot(*(prey[row, j] - prey0[row, j]).T)[near].sum()
            self.sums["prey_way_n"] += near.sum()
            if len(self.trail) >= LAG:
                m = on & (self.age >= LAG)
                self.sums["headway"] += (np.hypot(*(h - self.trail[-LAG][0]).T) / LAG)[m].sum()
                self.sums["headway_n"] += m.sum()
        else:
            self.age = np.zeros(len(on))
        self.trail.append((h, turn, prey))
        if len(self.trail) > LAG:
            self.trail.pop(0)



def motion_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    world, who, quick, out, t0 = job["world"], job["who"], job["quick"], job["out"], time.time()
    cfg, rules = stage19.world(world, quick, out), rules_for(who)
    lo, hi = (1, 2) if quick else MOTION_POOLS
    starts = sample_starts(cfg, "cave", hi, stage19_look.SEED).take(range(lo - 1, hi))
    watch = Motion(cfg, rules.eaters, rules.sprint)
    stage19.on_the_reference(cfg, starts, rules, hunter_of(cfg, who, out), out, stage19_look.SEED, observe=watch)
    print(f"{time.time() - t0:7.0f}s motion: {world}, {who}", flush=True)
    return {"world": world, "who": who, "sums": {k: float(v) for k, v in watch.sums.items()}, "outputs": {k: v.tolist() for k, v in watch.m.items()}}


def told_motion(results: Sequence[Mapping[str, Any]], who: str) -> Dict[str, Any]:
    mine = [r for r in results if r["who"] == who]
    s = {k: sum(r["sums"][k] for r in mine) for k in mine[0]["sums"]}
    m = {k: np.sum([r["outputs"][k] for r in mine], axis=0) for k in WORKING}
    return {"way": s["way"] / s["way_n"], "headway": s["headway"] / s["headway_n"], "spin": s["spin"] / s["way_n"], "beat": s["beat"] / s["ticks"], "cost": s["cost"] / s["ticks"], "closing": s["closing"] / max(1.0, s["closing_n"]),
            "prey_way": s["prey_way"] / max(1.0, s["prey_way_n"]), "outputs": {k: {"mean": v[1] / v[0], "spread": float(np.sqrt(max(0.0, v[2] / v[0] - (v[1] / v[0]) ** 2)))} for k, v in m.items()}}


def held(cfg: Config, genome: np.ndarray, outputs: Mapping[str, Mapping[str, float]], which: Sequence[str]) -> np.ndarray:
    """A hunter with some of its keeper's working neurons held at an output: deaf, with a bias that gives it."""
    g, at, f, s = np.array(genome), keeper.layout(cfg, stage19.MODE).blocks["forager"].start, keeper.FORAGER, keeper.FORAGER_SIGNALS
    for k in which:
        j, m = WORKING[k], float(np.clip(outputs[k]["mean"], 1e-9, 1.0 - 1e-9))
        g[at + j * f:at + (j + 1) * f] = 0.0  # what it hears of the others
        g[at + f * f + j] = np.log(m / (1.0 - m))
        g[at + f * f + 2 * f + j * s:at + f * f + 2 * f + (j + 1) * s] = 0.0  # and of the body
    return g


def held_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, each, t0 = job["world"], job["quick"], job["out"], 2 if job["quick"] else HELD_EACH, time.time()
    cfg = stage19.world(world, quick, out)
    names = [(who, how) for who in WITH_DIAL for how in HELD]
    genomes = np.array([held(cfg, hunter_of(cfg, who, out), job["outputs"][who], HELD[how]) for who, how in names])
    starts, rows, mine, theirs = sample_starts(cfg, "cave", each, HELD_SEED), [], cell.decode(cfg, stage19.MODE, genomes), stage19.opponents(cfg, out)
    for i in range(each):
        r, _ = fastpool.run_pools(cfg, starts, i, stage19.DIAL, theirs, mine, [fastpool.Team(0, k) for k in range(len(names))], seed=HELD_SEED)
        rows += [{"world": world, "pool": int(starts.index[i]), "who": who, "how": how, "score": float(r.hunter_fitness[k, 0]), "lived": int(r.hunter_survived[k, 0])} for k, (who, how) in enumerate(names)]
    print(f"{time.time() - t0:7.0f}s held, {world}", flush=True)
    return rows


def prey_outputs() -> Dict[str, Dict[str, float]]:
    """The light-eater's average valves in stage 18's look (100 pools, among the hunter it got away from), as the outputs that give them."""
    results = json.loads((stage18_parts.DEFAULT_OUT / "eaters-2" / "look.json").read_text())["results"]
    use = [r["use"] for r in results if r["cell"] == "eaters-grown" and r["hunted"]]
    total = lambda k: float(np.sum([u[k] for u in use]))  # noqa: E731
    return {"food": {"mean": (3.0 - total("food") / total("ticks")) / 4.0}, "other": {"mean": (total("other") / total("ticks") + 2.0) / 4.0}}  # the valves are 3 - 4m and 4m - 2


def prey_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, each, t0 = job["world"], job["quick"], job["out"], 2 if job["quick"] else HELD_EACH, time.time()
    cfg = stage19.world(world, quick, out)
    genome, hows = stage19.genome_of("prey", out), {AS_IT_IS: (), VALVES_HELD: ("food", "other")}
    mine = cell.decode(cfg, stage19.MODE, np.array([held(cfg, genome, prey_outputs(), which) for which in hows.values()]))
    starts, rows, hunter = sample_starts(cfg, "cave", each, HELD_SEED), [], cell.decode(cfg, stage19.MODE, stage19.genome_of("hunter", out)[None])
    for i in range(each):
        r, _ = fastpool.run_pools(cfg, starts, i, stage19.TWIN, mine, hunter, [fastpool.Team(k, 0) for k in range(len(hows))], seed=HELD_SEED)
        rows += [{"world": world, "pool": int(starts.index[i]), "how": how, "score": float(r.eater_fitness[k].mean()), "eaten": float((r.eater_cause[k] == EATEN).mean()), "hunter_lived": int(r.hunter_survived[k, 0])} for k, how in enumerate(hows)]
    print(f"{time.time() - t0:7.0f}s the light-eater held, {world}", flush=True)
    return rows


def meets_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, each, t0 = job["world"], job["quick"], job["out"], 2 if job["quick"] else stage18_parts.EACH, time.time()
    cfg = stage19.world(world, quick, out)
    eaters, starts, rows = stage18_parts.eaters_there_are(cfg, stage18.DEFAULT_OUT), sample_starts(cfg, "cave", each, stage18_parts.SEED), []
    prey = cell.decode(cfg, stage19.MODE, np.array(list(eaters.values())))
    for who in stage19.ARMS:
        mine = cell.decode(cfg, stage19.MODE, hunter_of(cfg, who, out)[None])
        for i in range(each):
            r, _ = fastpool.run_pools(cfg, starts, i, rules_for(who), prey, mine, [fastpool.Team(e, 0) for e in range(len(eaters))], seed=stage18_parts.SEED)
            rows += [{"world": world, "pool": int(starts.index[i]), "hunter": who, "eater": name, "score": float(r.hunter_fitness[e, 0]), "lived": int(r.hunter_survived[e, 0]), "eaters": float(r.eater_fitness[e].mean())} for e, name in enumerate(eaters)]
    print(f"{time.time() - t0:7.0f}s meets, {world}", flush=True)
    return rows


def go(part: str, out_root: Path, workers: int, quick: bool) -> Path:
    out, t0 = out_root / "after" / part, time.time()
    seeds = {"motion": stage19_look.SEED, "held": HELD_SEED, "prey": HELD_SEED, "meets": stage18_parts.SEED}
    manifest = build_manifest(protocol=f"stage19/after-{part}", settings={"lag": LAG, "motion_pools": list(MOTION_POOLS), "held_each": HELD_EACH, "quick": quick}, seeds=[seeds[part]], extra={"out": str(out)})
    jobs = [{"world": w, "quick": quick, "out": out_root} for w in stage19.TRAINED]
    if part == "motion":
        jobs = [{**j, "who": who} for who in stage19_look.WHO for j in jobs]
    if part == "held":
        results = json.loads((out_root / "after" / "motion" / "motion.json").read_text())
        jobs = [{**j, "outputs": {who: told_motion(results, who)["outputs"] for who in WITH_DIAL}} for j in jobs]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        done = list(ex.map({"motion": motion_job, "held": held_job, "prey": prey_job, "meets": meets_job}[part], jobs))
    out.mkdir(parents=True, exist_ok=True)
    if part == "motion":
        (out / "motion.json").write_text(json.dumps(done) + "\n")
    else:
        rows = [r for rs in done for r in rs]
        write_csv(out / "per_pool.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


def read(out_root: Path, quick: bool) -> Dict[str, Any]:
    results, told = json.loads((out_root / "after" / "motion" / "motion.json").read_text()), {}
    told["motion"] = {who: told_motion(results, who) for who in stage19_look.WHO}
    for who, v in told["motion"].items():
        print(f"{who:36s} way {v['way']:.2f} R a tick, headway over a minute {v['headway']:.2f}, spin {v['spin']:.3f} rad, beat {v['beat']:.2f}, cost {v['cost']:.2f} of lying still; closes {v['closing']:+.2f} R a tick on prey 100 to 1,000 R off, which makes {v['prey_way']:.2f}; "
              + "; ".join(f"{k} {x['mean']:.3f} +- {x['spread']:.3f}" for k, x in v["outputs"].items()))
    rows = list(csv.DictReader((out_root / "after" / "held" / "per_pool.csv").open()))
    told["held"] = {}
    for a, who in enumerate(WITH_DIAL):
        f = {how: np.array([float(r["score"]) for r in rows if r["who"] == who and r["how"] == how]) for how in HELD}
        for b, how in enumerate(HELD):
            less = bootstrap_ci(f[how] - f[AS_IT_IS], 10 * a + b, 200 if quick else 10_000, seed=BOOTSTRAP_SEED)
            v = told["held"].setdefault(who, {})[how] = {"score": float(f[how].mean()), "lived": float(np.mean([int(r["lived"]) for r in rows if r["who"] == who and r["how"] == how])), "less_as_it_is": dict(zip(("mean", "low", "high"), less))}
            print(f"{who:12s} {how:18s} {v['score']:.3f}, {v['lived']:.0%} live; less as it is {less[0]:+.3f} [{less[1]:+.3f}, {less[2]:+.3f}]")
    rows = list(csv.DictReader((out_root / "after" / "prey" / "per_pool.csv").open()))
    f = {how: {k: np.array([float(r[k]) for r in rows if r["how"] == how]) for k in ("score", "eaten", "hunter_lived")} for how in (AS_IT_IS, VALVES_HELD)}
    less = bootstrap_ci(f[VALVES_HELD]["score"] - f[AS_IT_IS]["score"], 30, 200 if quick else 10_000, seed=BOOTSTRAP_SEED)
    told["prey"] = {**{how: {k: float(x.mean()) for k, x in v.items()} for how, v in f.items()}, "held_less_as_it_is": dict(zip(("mean", "low", "high"), less)), "outputs": prey_outputs()}
    print("the light-eater 18121 " + "; ".join(f"{how} {v['score'].mean():.3f}, {v['eaten'].mean():.0%} eaten, {v['hunter_lived'].mean():.0%} of the hunter's lives last" for how, v in f.items()) + f"; held less as it is {less[0]:+.3f} [{less[1]:+.3f}, {less[2]:+.3f}]")
    rows = list(csv.DictReader((out_root / "after" / "meets" / "per_pool.csv").open()))
    told["meets"] = {}
    for who in stage19.ARMS:
        for eater in dict.fromkeys(r["eater"] for r in rows):
            m = [r for r in rows if r["hunter"] == who and r["eater"] == eater]
            told["meets"].setdefault(who, {})[eater] = {k: float(np.mean([float(r[k]) for r in m])) for k in ("score", "lived", "eaters")}
        print(f"{who:12s} " + "; ".join(f"{e}: light-eaters {v['eaters']:.3f}, {v['lived']:.0%} of its lives last" for e, v in told["meets"][who].items()))
    (out_root / "after" / "summary.json").write_text(json.dumps(told, indent=1) + "\n")
    return told


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=["motion", "held", "prey", "meets", "read"])
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=stage19.DEFAULT_OUT)
    args = parser.parse_args(argv)
    return read(args.out, args.quick) if args.part == "read" else go(args.part, args.out, args.workers, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
