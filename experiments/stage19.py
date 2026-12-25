"""Stage 19 (docs/prereg/stage19.md): the hunter's turn, with a characteristic of its own: a dial on its speed.

Stage 18 ended with a light-eater that got away (18121, D150) from the hunter that had made a living (18141, D148). Here the hunter
goes on against that light-eater, in three **arms** that begin as one cell, its swimmer with a silent keeper:

  ``dial-grown``   its keeper holds a dial on its speed, from nothing to twice, and is told how strong its prey's scent is
                   (``protocell.pool.Rules``: ``sprint``, ``told_scent``). Everything is free.
  ``dial-bolted``  the same, the swimmer held still: only the keeper is searched.
  ``twin-grown``   no dial, and not told: its prey's twin, as it was. Everything is free.

At rest the dial stands at 1, so the three live one life until something changes. The search is stage 18's second hunters'
(its amendment A3): CMA-ES, 96 cells on 8 starts for 400 generations, one hunter among ten light-eaters that do not change, the
second rules, the champion chosen on 36 pools a world. The searches run on the compiled pool; every reported number is made on the
reference (``experiments/stage19_look.py``).

Parts:
  ``cells``       the hunter the runs go on from and the light-eater they meet, out of stage 18's runs.
  ``yardsticks``  on the pools the champions are chosen on: the hunter they begin as, that hunter with the dial set by hand (D151), and
                  one that lies still; on the reference, and the first two on the compiled pool too.
  ``engines``     the hunter with the dial set by hand, and the one they begin as, on both compiled kernels: the exact one, which is the
                  reference's arithmetic, and the searches' fast one. Do they give the same scores, over many pools?
  ``step-probe``  before an arm's run: what first step of its genes keeps the skill of the cell it starts from.
  ``run``         an arm's run.
  ``status``      where each run stands.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage19 --part run --wiring dial-grown --replicate 1 --workers 16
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

from experiments import stage10b, stage17_look, stage18, stage19_traits
from experiments.stage1 import bootstrap_ci
from experiments.stage15 import run_record
from protocell import cell, fastpool, keeper, pool, poolsearch
from protocell.cell import Params, genome_length
from protocell.cmaes import CMA, normalised, run, to_genomes
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.poolsearch import Against, PoolMapper
from protocell.rng import stream
from protocell.tables import write_csv
from protocell.world import sample_starts

TRAINED = stage10b.TRAINED
MODE = stage10b.mode_of("forage-grown")  # every cell here is one of these, bit for bit
ARMS = ("dial-grown", "dial-bolted", "twin-grown")
RUNS = 5
SEEDS = {arm: tuple(19000 + 10 * (i + 1) + r for r in range(1, RUNS + 1)) for i, arm in enumerate(ARMS)}  # 19011-5, 19021-5, 19031-5
MOST = 2.0  # the dial's most: twice the way it makes, at four times swimming's cost (D147)
TWIN = stage18.SECOND_RULES
DIAL = dataclasses.replace(TWIN, sprint=MOST, told_scent=True)
FIRST_STEPS: Dict[str, float] = {"dial-grown": 0.005, "dial-bolted": 0.01, "twin-grown": 0.01}  # every gene's first step, the largest that keeps the start cell's skill: what part ``step-probe`` gave
KEEP_AT = (200, 250, 300, 350, 400)
VALIDATION_EACH = stage18.VALIDATION_EACH_2
PROBE_STEPS, PROBE_SAMPLES, PROBE_EACH, PROBE_SEED, KEEPS_SKILL = stage18.PROBE_STEPS, stage18.PROBE_SAMPLES, 8, 1901, stage18.KEEPS_SKILL
ENGINES_EACH, ENGINES_SEED = 100, 1904
HUNTER, PREY = ("hunters-grown", stage18.SECOND + 1), ("eaters-grown", stage18.SECOND + 1)  # 18141 and 18121
BY_HAND = (1.0, 1.5)  # the dial by hand: as today far off, 1.5 times when near, the best of D151's
DEFAULT_OUT = Path("docs/data/stage19")
CELLS_FILE = "cells.json"


def parts_of(arm: str) -> Tuple[pool.Rules, str, str]:
    """An arm's rules, its wiring and its genome's mode."""
    if arm not in ARMS:
        raise SystemExit(f"stage 19's arms are {ARMS}")
    body, how = arm.split("-")
    return DIAL if body == "dial" else TWIN, "forage-" + how, stage10b.mode_of("forage-" + how)


def seed_for(arm: str, replicate: int) -> int:
    parts_of(arm)
    if not 1 <= replicate <= RUNS:
        raise SystemExit(f"stage 19 has {RUNS} seeds an arm")
    return SEEDS[arm][replicate - 1]


def run_dir(arm: str, replicate: int) -> Path:
    return Path("run") / f"{arm}-{seed_for(arm, replicate)}"


# --- the cells ---------------------------------------------------------------------------------------------------------------

def choose_cells(out_root: Path, runs: Path = stage18.DEFAULT_OUT) -> Dict[str, Any]:
    """The hunter the runs go on from and the light-eater they meet, as stage 18's runs left them."""
    out = {}
    for what, (arm, r) in {"hunter": HUNTER, "prey": PREY}.items():
        best = json.loads((runs / stage18.run_dir(arm, r) / "champion.json").read_text())
        out[what] = {"arm": arm, "seed": stage18.seed_for(arm, r), "validation_fitness": best["validation_fitness"], "generation": best["generation"], "genome": best["genome"]}
        print(f"the {what}: {arm} {out[what]['seed']}, of generation {best['generation']}")
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / CELLS_FILE).write_text(json.dumps(out, indent=1) + "\n")
    return out


def cells(out_root: Path) -> Dict[str, Any]:
    path = out_root / CELLS_FILE
    if not path.exists():
        raise SystemExit(f"the runs need the hunter they go on from and the light-eater they meet ({path}): --part cells first")
    return json.loads(path.read_text())


def genome_of(what: str, out_root: Path) -> np.ndarray:
    return np.asarray(cells(out_root)[what]["genome"], dtype=np.float64)


def world(name: str, quick: bool, out_root: Path = DEFAULT_OUT) -> Config:
    """A trained world under both harms in full, with the hunter's swimmer for the bolted arm to be bolted on."""
    cfg = stage10b.world(name, "forage-grown", quick)
    return cfg.but(seeker=tuple(genome_of("hunter", out_root)[keeper.layout(cfg, MODE).blocks["seeker"]].tolist()))


def start_genome(cfg: Config, arm: str) -> np.ndarray:
    """The hunter's swimmer with a silent keeper, in the arm's wiring. (What its own keeper had come to be is worth nothing against
    this prey, D151, and its third neuron, which holds the dial, was never asked to hold one.)"""
    return keeper.forager(cfg, parts_of(arm)[2], np.asarray(cfg.seeker, dtype=np.float64))


def as_grown(cfg: Config, arm: str, genome: np.ndarray) -> np.ndarray:
    """A champion of either wiring as a genome of the grown one: the same network."""
    genome = np.asarray(genome, dtype=np.float64)
    if parts_of(arm)[1] == "forage-grown":
        return genome
    lay = keeper.layout(cfg, MODE)
    g = np.zeros(lay.length)
    g[lay.blocks["seeker"]], g[lay.blocks["forager"]] = cfg.seeker, genome
    return g


def by_hand(cfg: Config) -> np.ndarray:
    """The hunter they begin as with the dial set by hand (D151)."""
    return stage19_traits.hand(cfg, **stage19_traits.dial(*BY_HAND, MOST), swimmer=np.asarray(cfg.seeker, dtype=np.float64))


def opponents(cfg: Config, out_root: Path) -> Params:
    return cell.decode(cfg, MODE, genome_of("prey", out_root)[None])


def on_the_reference(cfg: Config, starts: Any, rules: pool.Rules, genome: Optional[np.ndarray], out_root: Path, seed: int, observe: Any = None) -> pool.PoolResult:
    """One hunter (none given: one that lies still) among the light-eaters, on the reference."""
    prey = genome_of("prey", out_root)
    forager = lambda g: lambda c, p: pool.Forager(c, cell.decode(c, MODE, np.repeat(g[None], p, axis=0)))  # noqa: E731
    still = stage17_look.hunters(np.full(len(starts) * rules.hunters, pool.STILL))
    return pool.simulate_pools(cfg, starts, rules, forager(prey), still if genome is None else forager(genome), seed=seed, observe=observe)


# --- before the searches -----------------------------------------------------------------------------------------------------

def validation_worlds(quick: bool, out_root: Path) -> List[Tuple[str, Config, Any]]:
    """The pools a champion is chosen on."""
    return [(w, world(w, quick, out_root), sample_starts(world(w, quick, out_root), "cave", 2 if quick else VALIDATION_EACH, stage10b.VALIDATION_SEED)) for w in TRAINED]


BEGAN, HAND, STILL = "the hunter they begin as", "the same with the dial set by hand", "one that lies still"
REFERENCE, COMPILED = "the reference", "the compiled pool"
YARDSTICKS = ((BEGAN, REFERENCE), (HAND, REFERENCE), (STILL, REFERENCE), (BEGAN, COMPILED), (HAND, COMPILED))


def yardstick_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One yardstick in one world's validation pools."""
    name, cfg, starts = next(v for v in validation_worlds(job["quick"], job["out"]) if v[0] == job["world"])
    genome = {BEGAN: start_genome(cfg, "dial-grown"), HAND: by_hand(cfg), STILL: None}[job["what"]]
    if job["engine"] == REFERENCE:
        r = on_the_reference(cfg, starts, DIAL if job["what"] == HAND else TWIN, genome, job["out"], stage10b.VALIDATION_SEED)
        score, lived, days = r.hunter_fitness[:, 0], r.hunter_survived[:, 0], r.ticks / cfg.day_ticks
        catches, eaters = r.catches / days, r.eater_fitness.mean(axis=1)
    else:
        mine, theirs = cell.decode(cfg, MODE, genome[None]), opponents(cfg, job["out"])
        rs = [fastpool.run_pools(cfg, starts, i, DIAL if job["what"] == HAND else TWIN, theirs, mine, [fastpool.Team(0, 0)], seed=stage10b.VALIDATION_SEED)[0] for i in range(len(starts))]
        score, lived = (np.array([getattr(r, k)[0, 0] for r in rs], dtype=float) for k in ("hunter_fitness", "hunter_survived"))
        catches, eaters = np.array([r.catches[0] / (r.ticks[0] / cfg.day_ticks) for r in rs]), np.array([r.eater_fitness[0].mean() for r in rs])
    print(f"{name}, {job['what']}, on {job['engine']}: done", flush=True)
    return {"world": name, "what": job["what"], "engine": job["engine"], "score": float(np.mean(score)), "swing": float(np.std(score, ddof=1)), "lived": float(np.mean(lived)), "catches_a_day": float(np.mean(catches)),
            "light_eaters": float(np.mean(eaters))}


def yardsticks(out_root: Path, workers: int, quick: bool) -> List[Dict[str, Any]]:
    out, t0 = out_root / "yardsticks", time.time()
    manifest = build_manifest(protocol="stage19/yardsticks", settings={"what": [list(y) for y in YARDSTICKS], "rules": {"twin": TWIN.__dict__, "dial": DIAL.__dict__}, "by_hand": list(BY_HAND), "each": VALIDATION_EACH, "quick": quick},
                              seeds=[stage10b.VALIDATION_SEED], extra={"out": str(out)})
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = list(ex.map(yardstick_job, [{"world": w, "what": x, "engine": e, "quick": quick, "out": out_root} for x, e in YARDSTICKS for w in TRAINED]))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "scores.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    for x, e in YARDSTICKS:
        m = [r for r in rows if r["what"] == x and r["engine"] == e]
        f = lambda k: np.mean([r[k] for r in m])  # noqa: E731, B023
        print(f"{x}, on {e}: {f('score'):.3f}, {f('lived'):.0%} live, {f('catches_a_day'):.1f} catches a day, the light-eaters {f('light_eaters'):.3f}; " + ", ".join(f"{r['world']} {r['score']:.3f}" for r in m), flush=True)
    return rows


def engines_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """A stretch of one world's pools, each lived by both hunters on both kernels."""
    cfg, t0 = world(job["world"], job["quick"], job["out"]), time.time()
    starts, theirs = sample_starts(cfg, "cave", job["each"], ENGINES_SEED), opponents(cfg, job["out"])
    mine, rows = cell.decode(cfg, MODE, np.array([start_genome(cfg, "dial-grown"), by_hand(cfg)])), []
    for i in job["pools"]:
        for exact in (True, False):
            r, _ = fastpool.run_pools(cfg, starts, i, DIAL, theirs, mine, [fastpool.Team(0, 0), fastpool.Team(0, 1)], seed=ENGINES_SEED, strict=exact)
            rows += [{"world": job["world"], "pool": int(starts.index[i]), "who": who, "kernel": "exact" if exact else "fast", "score": float(r.hunter_fitness[k, 0]), "lived": int(r.hunter_survived[k, 0]), "catches": int(r.catches[k]),
                      "light_eaters": float(r.eater_fitness[k].mean())} for k, who in enumerate((BEGAN, HAND))]
    print(f"{time.time() - t0:7.0f}s the kernels, {job['world']}, {len(job['pools'])} pools", flush=True)
    return rows


def engines(out_root: Path, workers: int, quick: bool) -> List[Dict[str, Any]]:
    out, t0, each = out_root / "engines", time.time(), 2 if quick else ENGINES_EACH
    manifest = build_manifest(protocol="stage19/engines", settings={"rules": DIAL.__dict__, "each": each, "quick": quick}, seeds=[ENGINES_SEED], extra={"out": str(out)})
    parts = [{"world": w, "pools": list(range(k, min(k + 25, each))), "each": each, "quick": quick, "out": out_root} for k in range(0, each, 25) for w in TRAINED]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = [r for rs in ex.map(engines_job, parts) for r in rs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    for key, (who, k) in enumerate((w, k) for w in (BEGAN, HAND) for k in ("score", "lived", "light_eaters")):
        exact, fast = (np.array([r[k] for r in rows if r["who"] == who and r["kernel"] == x], dtype=float) for x in ("exact", "fast"))
        mean, low, high = bootstrap_ci(fast - exact, key, 200 if quick else 10_000, seed=ENGINES_SEED)
        print(f"{who}: {k}, exact {exact.mean():.3f}, fast {fast.mean():.3f}; fast less exact {mean:+.3f} [{low:+.3f}, {high:+.3f}]", flush=True)
    return rows


def step_probe(arm: str, out_root: Path, workers: int, quick: bool) -> Dict[str, Any]:
    """Around the cell the arms start from, at each first step of every gene: what the middle one of the samples keeps of its score,
    on the same pools. The first step is the largest at which it keeps ``KEEPS_SKILL``; if none does, the smallest."""
    rules, _, mode = parts_of(arm)
    steps, samples, each, rows, t0 = PROBE_STEPS[:2] if quick else PROBE_STEPS, 4 if quick else PROBE_SAMPLES, 1 if quick else PROBE_EACH, [], time.time()
    manifest = build_manifest(protocol="stage19/step-probe", settings={"arm": arm, "rules": rules.__dict__, "steps": list(steps), "samples": samples, "starts_a_world": each, "keeps": KEEPS_SKILL,
                                                                       "engine": "the compiled pool (protocell/fastpool.py)", "quick": quick}, seeds=[PROBE_SEED])
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        for k, step in enumerate(steps):
            jobs = []
            for w in TRAINED:
                c = world(w, quick, out_root)
                start = start_genome(c, arm)
                genomes = to_genomes(c, mode, normalised(c, mode, start)[None] + step * stream(PROBE_SEED, "stage19-step", (k,)).standard_normal((samples + 1, len(start))))
                genomes[0] = start
                starts, against = sample_starts(c, "cave", each, PROBE_SEED), Against(poolsearch.HUNTERS, opponents(c, out_root), rules)
                jobs += [{"cfg": c, "mode": mode, "genomes": genomes, "starts": starts, "start": i, "seed": PROBE_SEED, "against": against} for i in range(each)]
            score = np.mean(list(ex.map(stage18.probe_job, jobs)), axis=0)
            rows.append({"step": step, "start": float(score[0]), "median": float(np.median(score[1:])), "keeps": float(np.median(score[1:]) / score[0]), "best": float(score[1:].max()), "above": float(np.mean(score[1:] > score[0]))})
            r = rows[-1]
            print(f"{time.time() - t0:7.0f}s {arm}, first step {step}: the start {r['start']:.3f}; the middle sample {r['median']:.3f} (keeps {r['keeps']:.2f}), best {r['best']:.3f}, {r['above']:.0%} above the start", flush=True)
    standing = [r["step"] for r in rows if r["keeps"] >= KEEPS_SKILL]
    out = {"arm": arm, "rows": rows, "first_step": max(standing) if standing else min(steps), "none_stood": not standing}
    path = out_root / "step-probe" / arm
    path.mkdir(parents=True, exist_ok=True)
    (path / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(path / "manifest.json", manifest)
    print(f"{arm}: the first step is {out['first_step']}" + (" (none stood: the smallest)" if out["none_stood"] else ""), flush=True)
    return out


# --- the searches ------------------------------------------------------------------------------------------------------------

def scales(cfg: Config, arm: str, sigma0: float) -> np.ndarray:
    """Every gene's first step as a multiple of ``sigma0``."""
    if arm not in FIRST_STEPS:
        raise SystemExit(f"{arm} has no first step yet: --part step-probe, then FIRST_STEPS")
    return np.full(keeper.layout(cfg, parts_of(arm)[2]).length, FIRST_STEPS[arm] / sigma0)


def cma_for(quick: bool, generations: Optional[int]) -> CMA:
    return stage18.cma_for(quick, generations)


def run_phase(arm: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None, generations: Optional[int] = None) -> Path:
    rules, wiring, mode = parts_of(arm)
    worlds, home = [world(w, quick, out_root) for w in TRAINED], world("home", quick, out_root)
    cma, seed, out = cma_for(quick, generations), seed_for(arm, replicate), out_root / run_dir(arm, replicate)
    start, sc, judged, who = start_genome(home, arm), scales(home, arm, cma.sigma0), validation_worlds(quick, out_root), cells(out_root)
    before = stage18.carry_on(out, cma.generations)
    import numba

    manifest = build_manifest(protocol="stage19/run",
                              settings={**{k: v for k, v in home.as_dict().items() if k != "seeker"}, "world": "stage 8's four trained worlds under both harms", "arm": arm, "wiring": wiring, "mode": mode,
                                        "rules": rules.__dict__, "searched": stage18.HUNTERS, "met": [[who["prey"]["arm"], who["prey"]["seed"]]], "start": f"the swimmer of {who['hunter']['arm']} {who['hunter']['seed']}, its keeper silent",
                                        "genome_length": genome_length(home, mode), "search": "CMA-ES", "cma": cma.as_dict(), "engine": "the compiled pool (protocell/fastpool.py)", "numba": numba.__version__,
                                        "trained": list(TRAINED), "harm": stage10b.HARM, "first_step": FIRST_STEPS[arm], "validation_each": len(judged[0][2]), "carried_on_from": before, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{arm}-{seed}] {msg}", flush=True)

    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        mapper = PoolMapper(ex.map, Against(poolsearch.HUNTERS, opponents(home, out_root), rules))
        state = run(home, mode, cma, seed, out, mapper, log=log, stop_after=stop_after, world_for=lambda generation: worlds, start=start, validation_worlds=judged, scales=sc, keep_at=KEEP_AT)
    if state["next_generation"] >= cma.generations:
        finish_manifest(manifest, wall_seconds=time.time() - t0, generations=cma.generations, workers=workers)
        write_manifest(out / "manifest.json", manifest)
        info = state["champion_info"] or {}
        log(f"done: champion from generation {info.get('generation')}, validation fitness {info.get('validation_fitness')}, survival {info.get('validation_survival')}")
    return out


def status(out_root: Path) -> List[Dict[str, Any]]:
    rows = []
    for arm in ARMS:
        for r in range(1, RUNS + 1):
            if (rec := run_record(out_root / run_dir(arm, r))) is not None:
                rows.append({"arm": arm, "seed": seed_for(arm, r), "generation": rec["reached"], "done": rec["complete"], "validation_fitness": rec["champion"].get("validation_fitness")})
    return rows


def run_name(spec: str) -> str:
    """Where a pod's run spec ("run:ARM:REPLICATE", as cloud/run_stage8b.sh takes it) leaves its run."""
    _, arm, replicate = spec.split(":")[:3]
    return str(run_dir(arm, int(replicate)))


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["cells", "yardsticks", "engines", "step-probe", "run", "status"])
    parser.add_argument("--wiring", dest="arm", choices=list(ARMS), help="the arm (the pod runner's word for it)")
    parser.add_argument("--replicate", type=int, nargs="+", default=[1])
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--stop-after", type=int, default=None)
    parser.add_argument("--generations", type=int, default=None, help="the runs' length, when it is not the plan's 400")
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "cells":
        return choose_cells(args.out)
    if args.part == "yardsticks":
        return yardsticks(args.out, args.workers, args.quick)
    if args.part == "engines":
        return engines(args.out, args.workers, args.quick)
    if args.part == "status":
        rows = status(args.out)
        for r in rows:
            print(r)
        return rows
    if not args.arm:
        raise SystemExit("--wiring is needed")
    if args.part == "step-probe":
        return step_probe(args.arm, args.out, args.workers, args.quick)
    return [run_phase(args.arm, r, args.out, args.workers, args.quick, args.stop_after, args.generations) for r in args.replicate]


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
