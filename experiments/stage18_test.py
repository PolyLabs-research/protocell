"""Stage 18's test, Part I: the light-eaters (docs/prereg/stage18.md §5-§7), on the reference shared pool (``protocell.pool``).

The ten champions among the hunter they were evolved against, beside the cell they started from and that cell with stage 17's
exact alarm, on the same pools: numbered by stage 10b's starts 51 to 150 in the four trained worlds (seed 95) and by stage
10e's starts 51 to 100 in the five held-back worlds (seed 97). So every comparison is paired by pool.

Parts:
  ``cells``     everyone in the trained worlds, 100 pools each; on the first 50, both valves and the speed by how near the
                hunter is.
  ``alone``     the champions and the start cell with no hunter in the pool, on the first 50.
  ``held``      everyone in the held-back worlds, 50 pools each.
  ``changes``   the champions on the first 50, with one thing changed: the keeper told that no hunter is near; the other's
                valve held shut; the food's valve held as it would be without the hunter.
  ``swimmers``  the grown arm's swimmers alone, without harm or hunter, beside the finished swimmer.
  ``all``       the five through one pool of processes (the pod's way).
  ``read``      E1, E2, T3, K3, the ten predictions and the tables.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage18_test --part all --workers 16
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage8, stage10b, stage10e, stage15, stage18
from experiments import stage10b_test as test
from experiments import stage17_look as look
from experiments.stage1 import bootstrap_ci
from protocell import cell, keeper, pool
from protocell.cell import Params, sigmoid
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.pool import Forager, simulate_pools
from protocell.sim import simulate
from protocell.tables import write_csv
from protocell.world import Starts, daylight, mouth_position, sample_starts

TRAINED, HELD = test.TRAINED, stage10e.HELD
ARMS = tuple(a for a in stage18.ARMS if stage18.parts_of(a)[0] == stage18.EATERS)
BOLTED, GROWN = ARMS
START, ALARM = "start cell", "start cell with the alarm"
FIRST, SECOND = (51, 100), (101, 150)  # the pools; the held-back worlds and the readings use the first fifty
EDGES = (0.0, 100.0, 200.0, 400.0, 600.0, 1000.0, 2000.0, 5000.0, np.inf)  # R: how near the hunter is
NOT_TOLD, OTHER_SHUT, FOOD_KEPT = "told no hunter is near", "the other's valve shut", "the food's valve as without the hunter"
CHANGES = (NOT_TOLD, OTHER_SHUT, FOOD_KEPT)
KEEPS = 0.02  # K3: a champion keeps its life without a hunter when it is within this of the start cell
CROSSING = 1500.0  # R from the light: a swimmer farther than this is crossing the pool
BOOTSTRAP_SEED, RESAMPLES = 181, 10_000
PARTS = ("cells", "alone", "held", "changes", "swimmers")
DEFAULT_OUT = Path("docs/data/stage18/test")


# --- the cells ---------------------------------------------------------------------------------------------------------------

def champions(runs_root: Path, partial: bool = False) -> Dict[str, Dict[str, Any]]:
    """Both arms' champions, named "<arm> <seed>", each at the plan's length (§4): a run that went on past it gives the champion
    it then had."""
    summary = runs_root / "pilot-summary.json"
    length = json.loads(summary.read_text())["length"] if summary.exists() else None
    out: Dict[str, Dict[str, Any]] = {}
    for arm in ARMS:
        for r in range(1, stage18.RUNS + 1):
            d = runs_root / stage18.run_dir(arm, r)
            if not (d / "champion.json").exists():
                continue
            ran = int(json.loads((d / "manifest.json").read_text())["settings"]["cma"]["generations"])
            path = d / (f"champion-at-{length}.json" if length is not None and ran > length else "champion.json")
            out[f"{arm} {stage18.seed_for(arm, r)}"] = {"arm": arm, "genome": json.loads(path.read_text())["genome"], "from": path.name}
    if len(out) != len(ARMS) * stage18.RUNS and not partial:
        raise SystemExit(f"not every run is in: {sorted(out)}")
    return out


class NotTold(Forager):
    """The keeper told that no hunter is near; what the wall reads of its scent is untouched."""

    def smell(self, true: np.ndarray, sensed: np.ndarray) -> None:
        super().smell(true, sensed)
        self.nearness = np.zeros_like(self.nearness)


class OtherShut(Forager):
    """The other sense's valve held shut."""

    def told(self, drive: np.ndarray) -> np.ndarray:
        return drive


class FoodKept(Forager):
    """The food's valve set by a second copy of the keeper, which lives the same body but is told that no hunter is near."""

    def __init__(self, cfg: Config, params: Params) -> None:
        super().__init__(cfg, params)
        k = slice(params.valve, None)
        self.k_W, self.k_bias, self.k_tau, self.k_body = params.W[:, k, k], params.bias[:, k], params.tau[:, k], params.body[:, k]
        self.k_y = np.zeros_like(self.k_bias)
        self.k_out = sigmoid(self.k_y + self.k_bias)

    def begin(self, rows: np.ndarray) -> None:
        super().begin(rows)
        self.k_y[rows] = 0.0
        self.k_out[rows] = sigmoid(self.k_y[rows] + self.k_bias[rows])

    def relative_input(self, sensed: np.ndarray) -> np.ndarray:
        self.raw = super().relative_input(sensed)
        return self.raw

    def told(self, drive: np.ndarray) -> np.ndarray:
        food = keeper.valve(self.k_out[:, 0])
        energy, damage = self.state
        felt = self.k_body[:, :, 0] * energy[:, None] + self.k_body[:, :, 1] * damage[:, None]
        self.k_y = self.k_y + (-self.k_y + np.einsum("pij,pj->pi", self.k_W, self.k_out) + felt) / self.k_tau
        self.k_out = sigmoid(self.k_y + self.k_bias)
        return super().told(self.raw * food[:, None])


KINDS = {None: Forager, NOT_TOLD: NotTold, OTHER_SHUT: OtherShut, FOOD_KEPT: FoodKept}


def eaters_of(name: str, who: Optional[Mapping[str, Any]], change: Optional[str], cells: int) -> Any:
    """What ``simulate_pools`` builds the light-eaters with."""
    if who is None:  # the start cell, alone or with stage 17's alarm: that look's own light-eaters
        alarm = name == ALARM
        return look.light_eaters(look.champion(stage15.DEFAULT_OUT), np.full(cells, pool.FLEE if alarm else pool.NONE), np.full(cells, look.level_at(400.0) if alarm else 0.0))
    _, wiring, mode = stage18.parts_of(who["arm"])
    genome, seeker = np.asarray(who["genome"], dtype=np.float64), tuple(stage10b.reference_genome().tolist())

    def make(c: Config, p: int) -> Forager:
        c = c.but(seeker=seeker) if wiring in keeper.FROZEN else c
        return KINDS[change](c, cell.decode(c, mode, np.repeat(genome[None], p, axis=0)))
    return make


class Use:
    """Both valves and the speed, summed over the light-eaters' ticks by how near the hunter is (``EDGES``), by day and by night
    apart. A valve is counted with the distance it is set at; a tick's way with the distance the tick began at."""

    def __init__(self, cfg: Config, starts: Starts, eaters: int, hunters: int) -> None:
        self.cfg, self.n, self.h, self.phase = cfg, eaters, hunters, np.asarray(starts.phase)
        self.sums = {k: np.zeros((2, len(EDGES) - 1)) for k in ("ticks", "food", "other", "moves", "way")}
        self.before: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        on = np.repeat(s["going"], self.n)
        night = np.repeat((daylight(self.cfg, np.asarray(s["time"])) <= 0.0).astype(np.int64), self.n)
        if self.before is not None:
            pos, place, was_on = self.before
            m = was_on & on
            way = np.hypot(*(s["was"] - pos).T)
            np.add.at(self.sums["moves"], (place[0][m], place[1][m]), 1.0)
            np.add.at(self.sums["way"], (place[0][m], place[1][m]), way[m])
        W = len(s["going"])
        gap = s["pos"].reshape(W, self.n, 1, 2) - s["hunter_pos"].reshape(W, 1, self.h, 2)
        near = np.sqrt((gap ** 2).sum(axis=3)).min(axis=2).reshape(-1)
        place = (night, np.searchsorted(EDGES, near, side="right") - 1)
        out, p = s["eaters"].output, s["eaters"].params
        at = (place[0][on], place[1][on])
        np.add.at(self.sums["ticks"], at, 1.0)
        np.add.at(self.sums["food"], at, keeper.valve(out[on, p.valve]))
        if p.valve2 is not None:
            np.add.at(self.sums["other"], at, keeper.valve_other(out[on, p.valve2]))
        self.before = (s["pos"].copy(), place, on)

    def told(self) -> Dict[str, Any]:
        return {k: v.tolist() for k, v in self.sums.items()}


# --- the lives ---------------------------------------------------------------------------------------------------------------

def pools_of(world: str, quick: bool, which: Tuple[int, int]) -> Tuple[Starts, int]:
    """A world's pools by number, and their seed (the smoke test's: two)."""
    lo, hi = which if not quick else (3, 4) if which == FIRST else (5, 6)
    seed = stage10e.SEED if world in HELD else test.TEST_SEED
    return sample_starts(test.test_world(world, "grown", quick), "cave", hi, seed).take(range(lo - 1, hi)), seed


def pool_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One light-eater in one world, on one run of pools: with the hunter or without, whole or with one thing changed."""
    world, name, quick, t0 = job["world"], job["cell"], job["quick"], time.time()
    cfg, (starts, seed) = test.test_world(world, "grown", quick), pools_of(world, quick, job["pools"])
    rules = stage18.RULES if job["hunter"] else pool.Rules(**{**stage18.RULES.__dict__, "hunters": 0})
    n = len(starts)
    use = Use(cfg, starts, rules.eaters, rules.hunters) if job.get("watch") else None
    r = simulate_pools(cfg, starts, rules, eaters_of(name, job.get("who"), job.get("change"), n * rules.eaters),
                       look.hunters(np.full(n * rules.hunters, pool.SMELL)) if rules.hunters else None, seed=seed, observe=use)
    setting = name if not job.get("change") else f"{name} | {job['change']}"
    print(f"{time.time() - t0:7.0f}s {job['part']}: {world}, {setting}, pools {job['pools'][0]} to {job['pools'][1]}", flush=True)
    return {"part": job["part"], "rows": look.rows_of(world, [setting], starts, cfg, r), "use": None if use is None else {"world": world, "cell": name, **use.told()}}


def swimmers_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """The grown champions' swimmers and the finished one, alone in a world without harm: their score, and the way they make a
    tick by day while they cross the pool."""
    world, quick, t0 = job["world"], job["quick"], time.time()
    cfg, (starts, seed) = stage8.world(world, quick), pools_of(world, quick, tuple(job.get("pools", FIRST)))
    names, n = list(job["genomes"]), len(starts)
    way, ticks, before = np.zeros(len(names) * n), np.zeros(len(names) * n), {}

    def watch(t: int, s: Mapping[str, Any]) -> None:
        time_, pos = np.asarray(s["time"]), s["pos"]
        if before:
            m = s["active"] & before["on"]
            way[m] += np.hypot(*(pos - before["pos"]).T)[m]
            ticks[m] += 1
        source = mouth_position(cfg, time_)
        before.update(pos=pos.copy(), on=s["active"] & s["alive"] & (daylight(cfg, time_) > 0.0) & (np.hypot(*(pos - source).T) > CROSSING))

    r = simulate(cfg, starts.take(list(range(n)) * len(names)), {"controller": "network", "mode": "fourier1", "genomes": np.repeat(np.array([job["genomes"][k] for k in names]), n, axis=0)},
                 seed=seed, cell_ids=[NOISE_CELL_ID] * (n * len(names)), observe=watch)
    f = np.asarray(r.fitness).reshape(len(names), n).mean(axis=1)
    speed = way.reshape(len(names), n).sum(axis=1) / np.maximum(ticks.reshape(len(names), n).sum(axis=1), 1.0)
    print(f"{time.time() - t0:7.0f}s swimmers: {world}", flush=True)
    return {"part": "swimmers", "world": world, "score": dict(zip(names, map(float, f))), "crossing": dict(zip(names, map(float, speed)))}


def jobs_for(part: str, quick: bool, champs: Mapping[str, Mapping[str, Any]]) -> List[Dict[str, Any]]:
    beside: Dict[str, Optional[Mapping[str, Any]]] = {START: None, ALARM: None}
    everyone = {**beside, **champs}
    base = lambda w, c, who, **k: {"part": part, "world": w, "cell": c, "who": who, "quick": quick, "hunter": True, "pools": FIRST, **k}  # noqa: E731
    if part == "cells":
        return [base(w, c, who, pools=p, watch=p == FIRST) for w in TRAINED for c, who in everyone.items() for p in (FIRST, SECOND)]
    if part == "alone":
        return [base(w, c, who, hunter=False) for w in TRAINED for c, who in everyone.items() if c != ALARM]
    if part == "held":
        return [base(w, c, who) for w in HELD for c, who in everyone.items()]
    if part == "changes":
        return [base(w, c, who, change=x) for w in TRAINED for c, who in champs.items() for x in CHANGES]
    lay = keeper.layout(stage18.world("home", quick), "k-forage-grown")
    genomes = {c: np.asarray(who["genome"], dtype=np.float64)[lay.blocks["seeker"]].tolist() for c, who in champs.items() if who["arm"] == GROWN}
    return [{"part": part, "world": w, "quick": quick, "genomes": {**genomes, "the finished swimmer": stage10b.reference_genome().tolist()}} for w in TRAINED]


def _run(job: Mapping[str, Any]) -> Dict[str, Any]:
    return swimmers_job(job) if job["part"] == "swimmers" else pool_job(job)


def run_parts(parts: Sequence[str], out_root: Path, workers: int, quick: bool, runs_root: Path = stage18.DEFAULT_OUT, partial: bool = False) -> None:
    champs = champions(runs_root, partial)
    manifests = {p: build_manifest(protocol=f"stage18/test/{p}", settings={"part": p, "champions": {c: who["from"] for c, who in champs.items()}, "beside": [START, ALARM], "rules": stage18.RULES.__dict__,
                                                                           "pools": [list(FIRST), list(SECOND)], "edges": [e if np.isfinite(e) else None for e in EDGES], "changes": list(CHANGES),
                                                                           "engine": "the reference (protocell.pool)", "quick": quick},
                                   seeds=[stage10e.SEED if p == "held" else test.TEST_SEED], extra={"out": str(out_root / p)}) for p in parts}
    jobs, t0 = [j for p in parts for j in jobs_for(p, quick, champs)], time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_run, jobs))
    else:
        results = [_run(j) for j in jobs]
    for p in parts:
        out, mine = out_root / p, [r for r in results if r["part"] == p]
        out.mkdir(parents=True, exist_ok=True)
        if p == "swimmers":
            (out / "summary.json").write_text(json.dumps({r["world"]: {k: r[k] for k in ("score", "crossing")} for r in mine}, indent=1) + "\n")
        else:
            write_csv(out / "per_pool.csv", look.COLUMNS, [row for r in mine for row in r["rows"]])
        if p == "cells":
            (out / "use.json").write_text(json.dumps([r["use"] for r in mine if r["use"] is not None]) + "\n")
        finish_manifest(manifests[p], wall_seconds=time.time() - t0, workers=workers)
        write_manifest(out / "manifest.json", manifests[p])


# --- the reading -------------------------------------------------------------------------------------------------------------

def use_of(use: Sequence[Mapping[str, Any]], name: str, what: str, lo: float, hi: float) -> float:
    """A valve's or the speed's mean while the hunter is from ``lo`` to ``hi`` R away, by day and by night together: the mean of
    the trained worlds' own."""
    cols = [i for i in range(len(EDGES) - 1) if EDGES[i] >= lo and EDGES[i + 1] <= hi]
    per = "moves" if what == "way" else "ticks"
    out = []
    for u in use:
        if u["cell"] == name:
            total, count = np.asarray(u[what])[:, cols].sum(), np.asarray(u[per])[:, cols].sum()
            if count:
                out.append(total / count)
    return float(np.mean(out)) if out else float("nan")


def side_of(t: look.Table, worlds: Sequence[str], resamples: int, key: int, medians: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
    """The trained or the held-back worlds: everyone's scores, the arms' median champions (``medians``: the trained worlds'), and
    the criteria's differences, paired by pool."""
    names = sorted({s for (_, s) in t})
    over = lambda c, k="eater_fitness": np.mean([t[(w, c)][k] for w in worlds], axis=0)  # noqa: E731
    cells = {c: {"mean": float(over(c).mean()), "lived": float(over(c, "lived").mean()), "eaten": float(over(c, "eaten").mean()), "burnt": float(over(c, "burnt").mean()), "starved": float(over(c, "starved").mean()),
                 "hunter_lived": float(np.mean([(t[(w, c)]["hunter_lived"] == 1).mean() for w in worlds])),
                 "catches_a_day": float(np.mean([(t[(w, c)]["catches"] / t[(w, c)]["days"]).mean() for w in worlds])), **{w: float(t[(w, c)]["eater_fitness"].mean()) for w in worlds}} for c in names}
    if medians is None:
        five = {a: sorted((c for c in names if c.startswith(a + " ")), key=lambda c: cells[c]["mean"]) for a in ARMS}
        medians = {a: v[len(v) // 2] for a, v in five.items() if v}

    def versus(a: Optional[str], b: Optional[str], k: int) -> Optional[Dict[str, Any]]:
        if not a or not b:
            return None
        m, lo, hi = bootstrap_ci(over(a) - over(b), key + k, resamples, seed=BOOTSTRAP_SEED)
        return {"a": a, "b": b, "less": m, "low": lo, "high": hi}

    b, g = medians.get(BOLTED), medians.get(GROWN)
    return {"worlds": list(worlds), "cells": cells, "medians": dict(medians), "E1": versus(b, START, 0), "E2": versus(b, ALARM, 1), "T3": versus(g, b, 2), "grown vs start": versus(g, START, 3), "grown vs alarm": versus(g, ALARM, 4)}


def read(out_root: Path, quick: bool, runs_root: Path = stage18.DEFAULT_OUT, look_root: Path = look.DEFAULT_OUT) -> Dict[str, Any]:
    resamples = 200 if quick else RESAMPLES
    cells, alone, held, changes = (look.load(out_root / p / "per_pool.csv") for p in ("cells", "alone", "held", "changes"))
    use, swim = json.loads((out_root / "cells" / "use.json").read_text()), json.loads((out_root / "swimmers" / "summary.json").read_text())
    names = sorted({s for (_, s) in cells if s not in (START, ALARM)})
    # the start cell's pools were stage 17's: say how closely they come again
    again = None
    if (look_root / "living" / "per_pool.csv").exists() and not quick:
        was = look.load(look_root / "living" / "per_pool.csv")
        again = max(float(np.abs(cells[(w, START)][k][:50] - was[(w, "smells")][k]).max()) for w in TRAINED for k in ("eater_fitness", "hunter_fitness", "catches"))
    trained = side_of(cells, TRAINED, resamples, 0)
    back = side_of(held, HELD, resamples, 100, trained["medians"])
    med = trained["medians"]
    own = {c: {w: float((alone[(w, c)]["eater_fitness"] - alone[(w, START)]["eater_fitness"]).mean()) for w in TRAINED} for c in names}
    keeps = [c for c in names if all(abs(v) <= KEEPS or v > 0 for v in own[c].values())]
    first = lambda c, w: cells[(w, c)]["eater_fitness"][: len(changes[(w, f"{c} | {NOT_TOLD}")]["start"])]  # noqa: E731  # the first pools, which the changes were made on
    lost = {c: {x: float(np.mean([(changes[(w, f"{c} | {x}")]["eater_fitness"] - first(c, w)).mean() for w in TRAINED])) for x in CHANGES} for c in names}
    near = {c: {"food": use_of(use, c, "food", 0, 200), "other": use_of(use, c, "other", 0, 200), "other at 400 to 600": use_of(use, c, "other", 400, 600), "way within 1000": use_of(use, c, "way", 0, 1000),
                "way beyond 2000": use_of(use, c, "way", 2000, np.inf)} for c in names + [START]}
    swimmers = {c: {"score": float(np.mean([swim[w]["score"][c] for w in TRAINED])), "crossing": float(np.mean([swim[w]["crossing"][c] for w in TRAINED]))} for c in swim[TRAINED[0]]["score"]}
    pilot = json.loads((runs_root / "pilot-summary.json").read_text()) if (runs_root / "pilot-summary.json").exists() else None
    e1, e2, t3 = trained["E1"], trained["E2"], trained["T3"]
    five = [trained["cells"][c]["mean"] for c in names if c.startswith(BOLTED + " ")]
    faster = near[med[GROWN]]["way within 1000"] / near[med[BOLTED]]["way within 1000"] if len(med) == 2 else float("nan")
    drops = [c for c in names if near[c]["food"] < 0.5 and near[c]["other"] < -0.5]
    criteria = {"E1": bool(e1 and e1["low"] > 0), "E2": bool(e2 and e2["high"] >= 0), "T3": bool(t3 and t3["low"] > 0), "K3": len(keeps)}
    predictions = [
        (1, "both pilot runs work", bool(pilot) and len(pilot["works"]) == 2),
        (2, "E1 and E2 hold, and all five bolted champions score at least 0.30", criteria["E1"] and criteria["E2"] and len(five) == stage18.RUNS and min(five) >= 0.30),
        (3, "bolted on's median champion is above the alarm by at least 0.03", bool(e2) and e2["less"] >= 0.03),
        (4, "T3 holds, by at least 0.02", criteria["T3"] and t3["less"] >= 0.02),
        (5, "with the hunter within 1,000 R the grown median champion makes at least 1.2 times the bolted one's way", faster >= 1.2),
        (6, "in at least eight champions, with the hunter within 200 R, the food's valve averages under 0.5 and the other's under -0.5", len(drops) >= 8),
        (7, "in both median champions the other's valve is under -0.5 on average with the hunter at 400 to 600 R", all(near[c]["other at 400 to 600"] < -0.5 for c in med.values())),
        (8, "the hunter starves in at least nine-tenths of its lives against either median champion", all(trained["cells"][c]["hunter_lived"] <= 0.1 for c in med.values())),
        (9, "no champion reaches 0.50 over the four worlds", max(trained["cells"][c]["mean"] for c in names) < 0.50),
        (10, "at least eight of the ten lose nothing without a hunter", len(keeps) >= 8)]
    out = {"trained": trained, "held": back, "alone_less_start": own, "keeps": keeps, "changes": lost, "near": near, "swimmers": swimmers, "faster": faster, "drops_the_light": drops, "criteria": criteria,
           "stage_17_again_within": again, "predictions": [{"number": n, "text": t, "holds": bool(h)} for n, t, h in predictions]}
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"the start cell's first fifty pools are stage 17's within {again}")
    for side in (trained, back):
        print(f"--- {', '.join(side['worlds'])}: medians {side['medians']}")
        for c, v in side["cells"].items():
            print(f"{c:28s} {v['mean']:.3f}  " + "  ".join(f"{w} {v[w]:.3f}" for w in side["worlds"]) + f"  | {v['lived']:.0%} live, {v['eaten']:.0%} eaten, {v['burnt']:.0%} burnt, {v['starved']:.0%} starved; "
                  f"{v['catches_a_day']:.1f} catches a day, the hunter lives {v['hunter_lived']:.0%}", flush=True)
        for k in ("E1", "E2", "T3", "grown vs start", "grown vs alarm"):
            if side[k]:
                print(f"{k} ({side[k]['a']} less {side[k]['b']}): {side[k]['less']:+.3f} [{side[k]['low']:+.3f}, {side[k]['high']:+.3f}]", flush=True)
    print("--- with no hunter, less the start cell; with one thing changed, less the whole cell; and what it does as the hunter comes near")
    for c in names:
        v = near[c]
        print(f"{c:22s} alone " + " ".join(f"{x:+.3f}" for x in own[c].values()) + " | " + ", ".join(f"{x}: {y:+.3f}" for x, y in lost[c].items()) + f" | within 200 R food {v['food']:+.2f}, other {v['other']:+.2f}; "
              f"other at 400 to 600 R {v['other at 400 to 600']:+.2f}; way a tick {v['way within 1000']:.2f} within 1,000 R, {v['way beyond 2000']:.2f} beyond 2,000", flush=True)
    print(f"the start cell: way a tick {near[START]['way within 1000']:.2f} within 1,000 R, {near[START]['way beyond 2000']:.2f} beyond 2,000")
    print("the swimmers alone (score without harm; way a tick crossing the pool): " + "; ".join(f"{c} {v['score']:.3f}, {v['crossing']:.2f}" for c, v in swimmers.items()))
    print(f"criteria: {criteria}; the grown median's way over the bolted one's: {faster:.2f}")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def run_name(spec: str) -> str:
    """The pod leaves no champion of the test's (cloud/launch_stage8b.sh); a run beside it is named as stage 18 names it."""
    return stage18.run_name(spec) if spec.startswith("run:") else ""


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=list(PARTS) + ["all", "read"])
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="ignored: the pod runner may pass it")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--partial", action="store_true", help="read the champions there are")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    run_parts(PARTS if args.part == "all" else (args.part,), args.out, args.workers, args.quick, partial=args.partial)
    return True


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
