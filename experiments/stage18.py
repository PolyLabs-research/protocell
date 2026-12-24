"""Stage 18 (docs/prereg/stage18.md): each lifeform evolved against the other's finished part, in shared pools.

Both lifeforms are foragers (``protocell.keeper``): two senses, a valve on each, a keeper of five. An **arm** is the side
that is searched and what it may change: ``bolted``, the forager's keeper on the finished swimmer; ``grown``, everything. The
search is stage 15's (CMA-ES, the same sizes), its lives lived in shared pools (``protocell.poolsearch``) among opponents
that do not change. A run starts from a finished cell with silent new parts: the light-eaters from stage 15's best bolted-on
cell, the hunters from the finished swimmer. Finished parts take first steps of ``FINISHED_STEP`` of a gene's range, new ones
``NEW_STEP``.

The searches run on the compiled pool; every reported number is made on the reference (``protocell.pool``), by the test.

Parts:
  ``yardsticks``  on the validation pools, on the reference. For the light-eaters: the start cell, the start cell with stage
                  17's alarm, and the start cell with no hunter in the pool. For the hunters (``--side hunters``): the start
                  hunter among the evolved light-eaters, one that lies still there, and the start hunter among light-eaters
                  that cannot smell it.
  ``run``         an arm's runs. Run 1 of each arm is the pilot (plan §4).
  ``pilot-read``  a side's pilot by the plan's rule, and what it says of the runs' length.
  ``step-probe``  before an arm's runs: what first step of its genes keeps the skill of the cell it starts from.
  ``prey``        the light-eaters that the hunters' searches meet: the best of each arm, by validation (plan §8).
  ``predator``    the hunter that the second rules' light-eaters meet: the one that makes a living (amendment A4).
  ``status``      where each run stands.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage18 --part run --wiring eaters-bolted --replicate 1 --workers 16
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

from experiments import stage10b, stage15, stage17_look
from experiments.stage15 import run_record
from protocell import cell, keeper, pool, poolsearch
from protocell.cell import Params, genome_length
from protocell.cmaes import CMA, normalised, run, to_genomes
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.poolsearch import Against, PoolMapper
from protocell.rng import stream
from protocell.tables import write_csv
from protocell.world import sample_starts

TRAINED = stage10b.TRAINED
EATERS, HUNTERS = "eaters", "hunters"
SIDES = {EATERS: poolsearch.EATERS, HUNTERS: poolsearch.HUNTERS}
ARMS = ("eaters-bolted", "eaters-grown", "hunters-bolted", "hunters-grown")
RUNS = 5
SEEDS = {arm: tuple(18000 + 10 * (i + 1) + r for r in range(1, RUNS + 1)) for i, arm in enumerate(ARMS)}  # 18011-5, 18021-5, 18031-5, 18041-5
RULES = stage17_look.RULES  # the pool's first rules, as stage 17 looked at them
SECOND_RULES = dataclasses.replace(RULES, passed=0.5, reach=5.0)  # the owner's change (D146): the hunter keeps half of what its prey held, and seizes it at 5 R
SECOND = 10  # replicates 11 to 15 are the second rules' five runs, their seeds 100 above the first's
GENERATIONS = 400
KEEP_AT = (200, 250, 300, 350, 400, 500, 600, 700)  # the champion as it stands then is kept too, for the rule on the runs' length
LENGTHS = {400: (200, 250, 300, 350, 400), 800: (400, 500, 600, 700, 800)}  # what the rule chooses among when the pilot has run so long (plan §4; amendment A1)
WORKS = 0.194  # a light-eaters' run works from here: half of the way from the start cell (0.068) to the alarm (0.319)
HUNTER_WORKS, LIVING = 0.124, 0.5  # Part II (amendment A2): a hunters' run works from twice what lying still earns (0.062), and makes a living when half its lives last
FIRST_STEPS_2 = {"hunters-bolted": 0.02, "hunters-grown": 0.01,  # the second rules' (amendments A3 and A4): every gene's first step, the largest that keeps the start cell's skill
                 "eaters-bolted": float("nan"), "eaters-grown": float("nan")}
VALIDATION_EACH_2 = 36  # and their champions are chosen on as many pools a world: a hunter's score swings by 0.17 from pool to pool
EASE = 200  # a hunters' search under the first rules: the light-eaters' nose for it grows from nothing to its full over these generations, and the champion comes after them
SETTLED = 0.005  # a champion has settled when it validates within this of its run's final one
FINISHED_STEP, NEW_STEP = 0.02, stage10b.KEEPER_STEP  # stage 10b's two steps: 0.02 of a gene's range for a finished part, 0.3 for a new one
DEFAULT_OUT = Path("docs/data/stage18")
PREY_FILE, PREDATOR_FILE = "prey.json", "predator.json"
PREDATOR = ("hunters-grown", SECOND + 1)  # 18141, the hunter that makes a living (D148)
PROBE_STEPS, PROBE_SAMPLES, PROBE_SEED, KEEPS_SKILL = (0.005, 0.01, 0.02, 0.05, 0.1), 48, 78, 0.8


def parts_of(arm: str) -> Tuple[str, str, str]:
    """An arm's side, its wiring and its genome's mode."""
    if arm not in ARMS:
        raise SystemExit(f"stage 18's arms are {ARMS}")
    side, wiring = arm.split("-")
    return side, "forage-" + wiring, stage10b.mode_of("forage-" + wiring)


def second(replicate: int) -> bool:
    """Whether a run is one of the second rules'."""
    return replicate > SECOND


def rules_of(replicate: int) -> pool.Rules:
    return SECOND_RULES if second(replicate) else RULES


def seed_for(arm: str, replicate: int) -> int:
    parts_of(arm)
    r = replicate - SECOND if second(replicate) else replicate
    if not 1 <= r <= RUNS:
        raise SystemExit(f"stage 18 has {RUNS} runs an arm under each of its rules: 1 to {RUNS}, and {SECOND + 1} to {SECOND + RUNS}")
    return SEEDS[arm][r - 1] + (100 if second(replicate) else 0)


def run_dir(arm: str, replicate: int) -> Path:
    return Path("run") / f"{arm}-{seed_for(arm, replicate)}"


# --- the cells ---------------------------------------------------------------------------------------------------------------

def world(name: str, quick: bool) -> Config:
    """A trained world under both harms in full, with the finished swimmer for the bolted arms to be bolted on."""
    return stage10b.world(name, "forage-bolted", quick)


def start_genome(cfg: Config, arm: str, replicate: int = 1, out_root: Path = DEFAULT_OUT) -> np.ndarray:
    """A finished cell with silent new parts: the light-eaters' is stage 15's best bolted-on champion, the hunters' the
    finished swimmer. Under the second rules both light-eaters' arms go on from one evolved light-eater, the first rules' bolted
    champion (amendment A4), so that they differ in nothing but whether its swimmer may change."""
    side, _, mode = parts_of(arm)
    if side == EATERS and second(replicate):
        evolved = next(c for c in prey(out_root)["cells"] if c["arm"] == "eaters-bolted")
        genome = np.asarray(evolved["genome"], dtype=np.float64)
        return as_grown(cfg, evolved["arm"], genome) if arm == "eaters-grown" else genome
    return keeper.forager(cfg, mode, stage10b.reference_genome(), stage17_look.champion(stage15.DEFAULT_OUT) if side == EATERS else None)


def scales(cfg: Config, arm: str, sigma0: float, replicate: int = 1) -> np.ndarray:
    """Each gene's first step as a multiple of ``sigma0``: ``FINISHED_STEP`` for the seeker's and, in a light-eater, for the
    genes of stage 15's keeper; ``NEW_STEP`` for the rest. Under the second rules every gene takes ``FIRST_STEPS_2``."""
    side, _, mode = parts_of(arm)
    lay, k, f, s = keeper.layout(cfg, mode), keeper.KEEPER, keeper.FORAGER, keeper.FORAGER_SIGNALS
    if second(replicate):
        return np.full(lay.length, FIRST_STEPS_2[arm] / sigma0)
    out = np.full(lay.length, NEW_STEP / sigma0)
    if "seeker" in lay.blocks:
        out[lay.blocks["seeker"]] = FINISHED_STEP / sigma0
    if side == EATERS:
        old, q = np.zeros(f * (f + 2 + s), dtype=bool), f * f
        links, signals = np.zeros((f, f), dtype=bool), np.zeros((f, s), dtype=bool)
        links[:k, :k], signals[:k, :keeper.SIGNALS] = True, True
        old[:q], old[q:q + k], old[q + f:q + f + k], old[q + 2 * f:] = links.ravel(), True, True, signals.ravel()
        block = out[lay.blocks["forager"]]
        block[old] = FINISHED_STEP / sigma0
        out[lay.blocks["forager"]] = block
    return out


def validation_worlds(arm: str, replicate: int, quick: bool) -> List[Tuple[str, Config, Any]]:
    """The pools a run's champion is chosen on: stage 10b's twelve a world, and for the second rules' hunters the first 36 of the
    same draw."""
    if quick or not second(replicate) or parts_of(arm)[0] == EATERS:
        return stage10b.validation_worlds("forage-bolted", quick)
    return [(w, world(w, quick), sample_starts(world(w, quick), "cave", VALIDATION_EACH_2, stage10b.VALIDATION_SEED)) for w in TRAINED]


def opponents(cfg: Config, arm: str, out_root: Path, replicate: int = 1) -> Params:
    """What the searched side meets: for the light-eaters the finished swimmer on their scent, or under the second rules the hunter
    that part ``predator`` named; for the hunters the light-eaters that part ``prey`` named, a pool's by its start's number."""
    if parts_of(arm)[0] == EATERS and second(replicate):
        return cell.decode(cfg, stage10b.mode_of("forage-grown"), np.array([as_grown(cfg, r["arm"], np.asarray(r["genome"], dtype=np.float64)) for r in predator(out_root)["cells"]]))
    if parts_of(arm)[0] == EATERS:
        mode = stage10b.mode_of("forage-bolted")
        return cell.decode(cfg, mode, keeper.forager(cfg, mode, stage10b.reference_genome())[None])
    mode = stage10b.mode_of("forage-grown")  # every forager is one of these, bit for bit
    return cell.decode(cfg, mode, np.array([as_grown(cfg, r["arm"], np.asarray(r["genome"])) for r in prey(out_root)["cells"]]))


def as_grown(cfg: Config, arm: str, genome: np.ndarray) -> np.ndarray:
    """A champion of either wiring as a genome of the grown one: the same network."""
    if parts_of(arm)[1] == "forage-grown":
        return genome
    lay = keeper.layout(cfg, stage10b.mode_of("forage-grown"))
    g = np.zeros(lay.length)
    g[lay.blocks["seeker"]], g[lay.blocks["forager"]] = stage10b.reference_genome(), genome
    return g


def prey(out_root: Path) -> Dict[str, Any]:
    path = out_root / PREY_FILE
    if not path.exists():
        raise SystemExit(f"the hunters' searches need the light-eaters they meet ({path}): --part prey first")
    return json.loads(path.read_text())


def predator(out_root: Path) -> Dict[str, Any]:
    path = out_root / PREDATOR_FILE
    if not path.exists():
        raise SystemExit(f"the second rules' light-eaters need the hunter they meet ({path}): --part predator first")
    return json.loads(path.read_text())


def choose_predator(out_root: Path) -> Dict[str, Any]:
    """The hunter that makes a living (D148), as its run left it."""
    arm, r = PREDATOR
    best = json.loads((out_root / run_dir(arm, r) / "champion.json").read_text())
    out = {"cells": [{"arm": arm, "seed": seed_for(arm, r), "validation_fitness": best["validation_fitness"], "generation": best["generation"], "genome": best["genome"]}]}
    (out_root / PREDATOR_FILE).write_text(json.dumps(out, indent=1) + "\n")
    print(f"{arm} {seed_for(arm, r)}: validation {best['validation_fitness']:.3f}, of generation {best['generation']}")
    return out


def choose_prey(out_root: Path) -> Dict[str, Any]:
    """The best light-eater of each arm, by its run's validation, among the finished runs."""
    cells = []
    for arm in ARMS:
        if parts_of(arm)[0] != EATERS:
            continue
        done = [(r, rec["champion"]) for r in range(1, RUNS + 1) if (rec := run_record(out_root / run_dir(arm, r))) is not None and rec["complete"]]
        if done:
            r, best = max(done, key=lambda d: d[1]["validation_fitness"])
            cells.append({"arm": arm, "seed": seed_for(arm, r), "validation_fitness": best["validation_fitness"], "genome": best["genome"]})
            cells[-1]["generations"] = best["generation"]
    if not cells:
        raise SystemExit("no light-eaters' run has finished")
    out = {"cells": cells}
    (out_root / PREY_FILE).write_text(json.dumps(out, indent=1) + "\n")
    for c in cells:
        print(f"{c['arm']} {c['seed']}: validation {c['validation_fitness']:.3f}")
    return out


# --- before the searches -----------------------------------------------------------------------------------------------------

YARDSTICKS = ("cannot smell it", "flee, from 400 R", "no hunter")
YARDSTICKS_2 = ("the evolved light-eater", "the evolved light-eater, no hunter", "one that cannot smell it", "one with the alarm, from 400 R")
HUNTER_YARDSTICKS = ("the start hunter", "lying still", "among light-eaters that cannot smell it")


def evolved_prey(starts: Any, eaters: int, out_root: Path) -> Any:
    """The light-eaters that part ``prey`` named, on the reference, a pool's by its number as the searches have it."""
    mode, cells = stage10b.mode_of("forage-grown"), prey(out_root)["cells"]
    which = np.repeat([poolsearch.met(k, len(cells)) for k in starts.index], eaters)

    def make(c: Config, p: int) -> pool.Forager:
        genomes = np.array([as_grown(c, r["arm"], np.asarray(r["genome"], dtype=np.float64)) for r in cells])
        return pool.Forager(c, cell.decode(c, mode, genomes[which]))
    return make


def hunter_yardstick_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """The start hunter, or one that lies still, in one world's validation pools, on the reference."""
    name, cfg, starts = next(v for v in stage10b.validation_worlds("forage-bolted", job["quick"]) if v[0] == job["world"])
    n, blind, rules = len(starts), job["what"] == HUNTER_YARDSTICKS[2], rules_of(job["replicate"])
    cells = n * rules.eaters
    eaters = stage17_look.light_eaters(stage17_look.champion(stage15.DEFAULT_OUT), np.full(cells, pool.NONE), np.zeros(cells)) if blind else evolved_prey(starts, rules.eaters, job["out"])
    kind = pool.STILL if job["what"] == HUNTER_YARDSTICKS[1] else pool.SMELL
    r = pool.simulate_pools(cfg, starts, rules, eaters, stage17_look.hunters(np.full(n * rules.hunters, kind)), seed=stage10b.VALIDATION_SEED)
    return {"world": name, "what": job["what"], "score": float(r.hunter_fitness.mean()), "lived": float(r.hunter_survived.mean()),
            "catches_a_day": float((r.catches / (r.ticks / cfg.day_ticks)).mean()), "light_eaters": float(r.eater_fitness.mean())}


def evolved_hunters(out_root: Path) -> Any:
    """The hunter that part ``predator`` named, on the reference."""
    r, mode = predator(out_root)["cells"][0], stage10b.mode_of("forage-grown")
    return lambda c, p: pool.Forager(c, cell.decode(c, mode, np.repeat(as_grown(c, r["arm"], np.asarray(r["genome"], dtype=np.float64))[None], p, axis=0)))


def eater_yardstick_job_2(job: Mapping[str, Any]) -> Dict[str, Any]:
    """Under the second rules: one light-eater in one world's validation pools, on the reference, with the evolved hunter or alone."""
    name, cfg, starts = next(v for v in stage10b.validation_worlds("forage-bolted", job["quick"]) if v[0] == job["world"])
    n, what, rules = len(starts), job["what"], rules_of(job["replicate"])
    if what.endswith("no hunter"):
        rules = dataclasses.replace(rules, hunters=0)
    cells = n * rules.eaters
    if what.startswith("the evolved"):
        genome, mode = start_genome(world(name, job["quick"]), "eaters-grown", job["replicate"], job["out"]), stage10b.mode_of("forage-grown")
        eaters: Any = lambda c, p: pool.Forager(c, cell.decode(c, mode, np.repeat(genome[None], p, axis=0)))  # noqa: E731
    else:
        flee = "alarm" in what
        eaters = stage17_look.light_eaters(stage17_look.champion(stage15.DEFAULT_OUT), np.full(cells, pool.FLEE if flee else pool.NONE), np.full(cells, stage17_look.level_at(400.0) if flee else 0.0))
    r = pool.simulate_pools(cfg, starts, rules, eaters, evolved_hunters(job["out"]) if rules.hunters else None, seed=stage10b.VALIDATION_SEED)
    return {"world": name, "what": what, "score": float(r.eater_fitness.mean()), "lived": float(r.eater_survived.mean()), "eaten": float((r.eater_cause == pool.EATEN).mean()),
            "hunter_lived": float(r.hunter_survived.mean()) if rules.hunters else float("nan"), "catches_a_day": float((r.catches / (r.ticks / cfg.day_ticks)).mean())}


def yardstick_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """The start cell in one world's validation pools, on the reference, in one of the three ways."""
    name, cfg, starts = next(v for v in stage10b.validation_worlds("forage-bolted", job["quick"]) if v[0] == job["world"])
    n, flee = len(starts), job["what"] == "flee, from 400 R"
    rules = dataclasses.replace(RULES, hunters=0) if job["what"] == "no hunter" else RULES
    eaters = stage17_look.light_eaters(stage17_look.champion(stage15.DEFAULT_OUT), np.full(n * rules.eaters, pool.FLEE if flee else pool.NONE),
                                       np.full(n * rules.eaters, stage17_look.level_at(400.0) if flee else 0.0))
    r = pool.simulate_pools(cfg, starts, rules, eaters, stage17_look.hunters(np.full(n * rules.hunters, pool.SMELL)) if rules.hunters else None, seed=stage10b.VALIDATION_SEED)
    return {"world": name, "what": job["what"], "score": float(r.eater_fitness.mean()), "lived": float(r.eater_survived.mean()),
            "hunter_lived": float(r.hunter_survived.mean()) if rules.hunters else float("nan")}


def yardsticks(out_root: Path, workers: int, quick: bool, side: str = EATERS, replicate: int = 1) -> List[Dict[str, Any]]:
    """A side's yardsticks, under the rules of the replicate named."""
    hunting, rules = side == HUNTERS, rules_of(replicate)
    out = out_root / (("yardsticks-hunters" if hunting else "yardsticks") + ("-2" if second(replicate) else ""))
    t0, what, fn = time.time(), HUNTER_YARDSTICKS if hunting else YARDSTICKS, hunter_yardstick_job if hunting else yardstick_job
    if second(replicate) and not hunting:
        what, fn = YARDSTICKS_2, eater_yardstick_job_2
    manifest = build_manifest(protocol="stage18/yardsticks", settings={"what": list(what), "prey": [[c["arm"], c["seed"]] for c in prey(out_root)["cells"]] if hunting else None, "rules": rules.__dict__, "light_eater": " ".join(map(str, stage17_look.CHAMPION)),
                                                                       "engine": "the reference (protocell.pool)", "quick": quick}, seeds=[stage10b.VALIDATION_SEED], extra={"out": str(out)})
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = list(ex.map(fn, [{"world": w, "what": x, "quick": quick, "out": out_root, "replicate": replicate} for x in what for w in TRAINED]))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "scores.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    for x in what:
        print(f"{x}: {np.mean([r['score'] for r in rows if r['what'] == x]):.3f}, {np.mean([r['lived'] for r in rows if r['what'] == x]):.0%} live; " + ", ".join(f"{r['world']} {r['score']:.3f}" for r in rows if r["what"] == x), flush=True)
    return rows


def probe_job(job: Mapping[str, Any]) -> np.ndarray:
    return poolsearch.train_job(job)["fitness"]


def step_probe(arm: str, replicate: int, out_root: Path, workers: int, quick: bool) -> Dict[str, Any]:
    """Around the cell an arm starts from, at each first step of every gene: what the middle one of the samples keeps of its score, on
    the same pools. The first step is the largest at which it keeps ``KEEPS_SKILL``; if none does, the smallest."""
    side, _, mode = parts_of(arm)
    steps, samples, each, rows, t0 = PROBE_STEPS[:2] if quick else PROBE_STEPS, 4 if quick else PROBE_SAMPLES, 1 if quick else 2, [], time.time()
    manifest = build_manifest(protocol="stage18/step-probe", settings={"arm": arm, "replicate": replicate, "rules": rules_of(replicate).__dict__, "steps": list(steps), "samples": samples, "starts_a_world": each, "keeps": KEEPS_SKILL,
                                                                       "engine": "the compiled pool (protocell/fastpool.py)", "quick": quick}, seeds=[PROBE_SEED])
    for k, step in enumerate(steps):
        jobs = []
        for w in TRAINED:
            c = world(w, quick)
            start = start_genome(c, arm, replicate, out_root)
            genomes = to_genomes(c, mode, normalised(c, mode, start)[None] + step * stream(PROBE_SEED, "stage18-step", (k,)).standard_normal((samples + 1, len(start))))
            genomes[0] = start
            against = Against(SIDES[side], opponents(c, arm, out_root, replicate), rules_of(replicate))
            jobs += [{"cfg": c, "mode": mode, "genomes": genomes, "starts": sample_starts(c, "cave", each, PROBE_SEED), "start": i, "seed": PROBE_SEED, "against": against} for i in range(each)]
        with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
            score = np.mean(list(ex.map(probe_job, jobs)), axis=0)
        rows.append({"step": step, "start": float(score[0]), "median": float(np.median(score[1:])), "keeps": float(np.median(score[1:]) / score[0]), "best": float(score[1:].max()), "above": float(np.mean(score[1:] > score[0]))})
        r = rows[-1]
        print(f"{time.time() - t0:7.0f}s {arm}, first step {step}: the start {r['start']:.3f}; the middle sample {r['median']:.3f} (keeps {r['keeps']:.2f}), best {r['best']:.3f}, {r['above']:.0%} above the start", flush=True)
    standing = [r["step"] for r in rows if r["keeps"] >= KEEPS_SKILL]
    out = {"arm": arm, "replicate": replicate, "rows": rows, "first_step": max(standing) if standing else min(steps), "none_stood": not standing}
    path = out_root / "step-probe" / f"{arm}{'-2' if second(replicate) else ''}"
    path.mkdir(parents=True, exist_ok=True)
    (path / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(path / "manifest.json", manifest)
    print(f"{arm}: the first step is {out['first_step']}" + (" (none stood: the smallest)" if out["none_stood"] else ""), flush=True)
    return out


# --- the searches ------------------------------------------------------------------------------------------------------------

def cma_for(quick: bool, generations: Optional[int]) -> CMA:
    """The search's sizes; its length is the plan's (the smoke test's: 3) unless it is given."""
    return stage10b.cma_for(quick, FINISHED_STEP).but(generations=generations if generations is not None else 3 if quick else GENERATIONS)


def carry_on(out: Path, generations: int) -> Optional[Dict[str, Any]]:
    """A finished run about to go on past its end (amendment A1): its champion so far is kept beside the others that are, and where
    it is taken up is told to the manifest."""
    if not (out / "champion.json").exists() or not (out / "manifest.json").exists():
        return None
    was = json.loads((out / "manifest.json").read_text())
    at = int(was["settings"]["cma"]["generations"])
    if at >= generations:
        return None
    (out / f"champion-at-{at}.json").write_text((out / "champion.json").read_text())
    return {"generation": at, "code": was["git"]["sha"]}


def run_phase(arm: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None, generations: Optional[int] = None) -> Path:
    side, wiring, mode = parts_of(arm)
    worlds, home = [world(w, quick) for w in TRAINED], world("home", quick)
    cma, seed, out = cma_for(quick, generations), seed_for(arm, replicate), out_root / run_dir(arm, replicate)
    rules = rules_of(replicate)
    against = Against(SIDES[side], opponents(home, arm, out_root, replicate), rules)
    ease = 0 if side == EATERS or second(replicate) else 1 if quick else EASE  # under the second rules hunting pays from the start (amendment A3)
    start, sc, before = start_genome(home, arm, replicate, out_root), scales(home, arm, cma.sigma0, replicate), carry_on(out, cma.generations)
    judged = validation_worlds(arm, replicate, quick)
    import numba

    manifest = build_manifest(protocol="stage18/run",
                              settings={**{k: v for k, v in home.as_dict().items() if k != "seeker"}, "world": "stage 8's four trained worlds under both harms", "arm": arm, "wiring": wiring,
                                        "mode": mode, "rules": rules.__dict__, "searched": side,
                                        "met": [[c["arm"], c["seed"]] for c in (predator(out_root) if side == EATERS else prey(out_root))["cells"]] if side == HUNTERS or second(replicate) else "the finished swimmer on the light-eaters' scent",
                                        "genome_length": genome_length(home, mode), "search": "CMA-ES", "cma": cma.as_dict(), "engine": "the compiled pool (protocell/fastpool.py)",
                                        "numba": numba.__version__, "trained": list(TRAINED), "harm": stage10b.HARM, "start": str(stage10b.REFERENCE) if side == HUNTERS else "eaters-bolted 18011, of the first rules" if second(replicate) else " ".join(map(str, stage17_look.CHAMPION)),
                                        "finished_step": FINISHED_STEP, "new_step": NEW_STEP, "first_steps": sorted({round(float(x) * cma.sigma0, 6) for x in sc}), "validation_each": len(judged[0][2]), "carried_on_from": before, "ease_generations": ease, "champion_from": ease + 1, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{arm}-{seed}] {msg}", flush=True)

    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        mapper = PoolMapper(ex.map, against)

        def worlds_in(generation: int) -> List[Config]:
            """The four trained worlds; and, while a hunters' search is eased in, what its training meets in them."""
            if ease:
                mapper.training = dataclasses.replace(against, rules=dataclasses.replace(rules, nose=stage10b.harm_share(generation, ease)))
            return worlds
        state = run(home, mode, cma, seed, out, mapper, log=log, stop_after=stop_after, world_for=worlds_in, champion_from=ease + 1, start=start,
                    validation_worlds=judged, scales=sc, keep_at=KEEP_AT)
    if state["next_generation"] >= cma.generations:
        finish_manifest(manifest, wall_seconds=time.time() - t0, generations=cma.generations, workers=workers)
        write_manifest(out / "manifest.json", manifest)
        info = state["champion_info"] or {}
        log(f"done: champion from generation {info.get('generation')}, validation fitness {info.get('validation_fitness')}, survival {info.get('validation_survival')}")
    return out


def pilot_outcome(out_root: Path, side: str = EATERS, replicate: int = 1) -> Dict[str, Any]:
    """A side's pilot by the plan's rules (§4 and amendment A1 for the light-eaters, amendment A2 for the hunters): which runs work,
    and the length its rule gives. A run cut before its end is read from its checkpoint, and says so; the length is then not
    settled."""
    runs: Dict[str, Any] = {}
    mark = None if second(replicate) else WORKS if side == EATERS else HUNTER_WORKS  # the second rules' runs are judged on pools of their own (experiments/stage18_look.py)
    for arm in ARMS:
        if parts_of(arm)[0] != side or (rec := run_record(out_root / run_dir(arm, replicate))) is None:
            continue
        best, out = rec["champion"], out_root / run_dir(arm, replicate)
        at = {g: float(json.loads((out / f"champion-at-{g}.json").read_text())["validation_fitness"]) for g in KEEP_AT if (out / f"champion-at-{g}.json").exists()}
        runs[arm] = {"seed": seed_for(arm, replicate), "complete": rec["complete"], "generations": rec["reached"], "champion_generation": int(best["generation"]),
                     "validation": float(best["validation_fitness"]), "survival": float(best["validation_survival"]), "works": None if mark is None else float(best["validation_fitness"]) >= mark, "champion_at": at,
                     "by_world": {r["world"]: float(r["validation_fitness"]) for r in rec["worlds"] if int(r["generation"]) == int(best["generation"]) and int(r["rank"]) == int(best["rank"])},
                     "median_by_50": {int(r["generation"]): float(r["median_fitness"]) for r in rec["history"] if int(r["generation"]) == 1 or int(r["generation"]) % 50 == 0},
                     "hours": sum(float(r["seconds"]) for r in rec["history"]) / 3600}
        if side == HUNTERS and mark is not None:
            runs[arm]["makes_a_living"] = runs[arm]["survival"] >= LIVING
    ran = {r["generations"] for r in runs.values()}
    whole = len(runs) == 2 and all(r["complete"] for r in runs.values()) and len(ran) == 1
    last = max(ran) if ran else 0
    settled = [g for g in LENGTHS.get(last, KEEP_AT) if g < last and whole and all(r["champion_at"].get(g, -1.0) >= r["validation"] - SETTLED for r in runs.values())]
    out_ = {"runs": runs, "works": [a for a, r in runs.items() if r["works"]], "length": None if not whole else (settled + [last])[0]}
    (out_root / (("pilot-summary" if side == EATERS else "pilot-summary-hunters") + ("-2" if second(replicate) else "") + ".json")).write_text(json.dumps(out_, indent=1) + "\n")
    for a, r in runs.items():
        print(f"{a}: champion of generation {r['champion_generation']} validates at {r['validation']:.3f} ({'judged on pools of its own' if mark is None else ('works' if r['works'] else 'DOES NOT WORK') + f'; the mark is {mark}'}), {r['survival']:.0%} live; "
              + ", ".join(f"{w} {v:.3f}" for w, v in r["by_world"].items()) + "; as it stood: " + ", ".join(f"{g}: {v:.3f}" for g, v in r["champion_at"].items()) + f"; {r['hours']:.2f} h"
              + ("" if r["complete"] else f"; CUT at generation {r['generations']}"), flush=True)
    print(f"every run's length: {out_['length']} generations")
    return out_


def status(out_root: Path) -> List[Dict[str, Any]]:
    rows = []
    for arm in ARMS:
        for r in [*range(1, RUNS + 1), *range(SECOND + 1, SECOND + RUNS + 1)]:
            rec = run_record(out_root / run_dir(arm, r))
            rows.append({"arm": arm, "seed": seed_for(arm, r), "generation": None if rec is None else rec["reached"], "done": rec is not None and rec["complete"],
                         "validation_fitness": None if rec is None else rec["champion"].get("validation_fitness")})
    return rows


def run_name(spec: str) -> str:
    """Where a pod's run spec ("run:ARM:REPLICATE", as cloud/run_stage8b.sh takes it) leaves its run."""
    _, arm, replicate = spec.split(":")[:3]
    return str(run_dir(arm, int(replicate)))


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["yardsticks", "step-probe", "run", "pilot-read", "prey", "predator", "status"])
    parser.add_argument("--wiring", dest="arm", choices=list(ARMS), help="the arm (the pod runner's word for it)")
    parser.add_argument("--side", choices=list(SIDES), default=EATERS, help="with yardsticks and pilot-read: whose")
    parser.add_argument("--replicate", type=int, nargs="+", default=[1])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--stop-after", type=int, default=None)
    parser.add_argument("--generations", type=int, default=None, help="the runs' length, when it is not the plan's 400 (amendment A1); a finished run goes on to it")
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "yardsticks":
        return yardsticks(args.out, args.workers, args.quick, args.side, args.replicate[0])
    if args.part == "pilot-read":
        return pilot_outcome(args.out, args.side, args.replicate[0])
    if args.part == "prey":
        return choose_prey(args.out)
    if args.part == "predator":
        return choose_predator(args.out)
    if args.part == "status":
        rows = status(args.out)
        for r in rows:
            print(r)
        return rows
    if not args.arm:
        raise SystemExit("--wiring is needed")
    if args.part == "step-probe":
        return step_probe(args.arm, args.replicate[0], args.out, args.workers, args.quick)
    return [run_phase(args.arm, r, args.out, args.workers, args.quick, args.stop_after, args.generations) for r in args.replicate]


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
