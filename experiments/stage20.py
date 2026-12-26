"""Stage 20 (docs/prereg/stage20.md): the light-eaters' turn, with something of their own: hide or run.

Stage 19 ended with a hunter (19011, D153) that lives on the light-eater that had got away (18121, D150). Here the light-eater goes on
against that hunter, in three **arms** that begin as that one cell:

  ``hide-grown``   its scent comes only of its swimming (``protocell.pool.Rules.hush`` at 1), and a sixth neuron of its keeper's holds a dial on
                   its speed, from a stop to twice (``dash``), so that it can hide, or run. Everything is free.
  ``hide-bolted``  the same, the swimmer held still: only the keeper is searched.
  ``twin-grown``   neither: the light-eater as it was. Everything is free.

The sixth neuron begins silent and the dial stands at 1. The scent is another matter: it is its body's, and there from the start. The
search is the light-eaters' of stage 18's second rules (its amendment A4): CMA-ES, 96 cells on 8 starts for 400 generations, ten light-eaters
of one kind among one hunter that does not change, the champion chosen on 12 pools a world. The searches run on the compiled pool; every
reported number is made on the reference (``experiments/stage20_look.py``).

Parts:
  ``cells``       the light-eater the runs go on from and the hunter they meet, out of the stages before.
  ``yardsticks``  on the pools the champions are chosen on, on the reference: the light-eater as it is; with its scent hushed; that, and its dial
                  set by hand to stop when the hunter is near (D154); and with no hunter.
  ``step-probe``  before an arm's run: what first step of its genes keeps the skill of the cell it starts from.
  ``run``         an arm's run.
  ``status``      where each run stands.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage20 --part run --wiring hide-grown --replicate 1 --workers 16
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

from experiments import stage10b, stage18, stage19, stage20_traits
from experiments.stage15 import run_record
from protocell import cell, keeper, pool, poolsearch
from protocell.cell import Params, genome_length
from protocell.cmaes import normalised, run, to_genomes
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.poolsearch import Against, PoolMapper
from protocell.rng import stream
from protocell.tables import write_csv
from protocell.world import sample_starts

TRAINED = stage10b.TRAINED
FIVE, SIX = stage10b.mode_of("forage-grown"), stage10b.mode_of("forage6-grown")  # the light-eater as it was, and with a dial
ARMS = ("hide-grown", "hide-bolted", "twin-grown")
RUNS = 5
SEEDS = {arm: tuple(20000 + 10 * (i + 1) + r for r in range(1, RUNS + 1)) for i, arm in enumerate(ARMS)}  # 20011-5, 20021-5, 20031-5
TWIN = stage19.DIAL  # the pool as the hunter 19011 has it: the second rules, and its dial
HIDE = dataclasses.replace(TWIN, hush=1.0, dash=stage20_traits.MOST)
FIRST_STEPS: Dict[str, float] = {"hide-grown": 0.01, "hide-bolted": 0.01, "twin-grown": 0.01}  # every gene's first step, the largest that keeps the start cell's skill: what part ``step-probe`` gave
KEEP_AT = (200, 250, 300, 350, 400)
PROBE_STEPS, PROBE_SAMPLES, PROBE_EACH, PROBE_SEED, KEEPS_SKILL = stage18.PROBE_STEPS, stage18.PROBE_SAMPLES, 2, 7204, stage18.KEEPS_SKILL
DEFAULT_OUT = Path("docs/data/stage20")
CELLS_FILE = "cells.json"


def parts_of(arm: str) -> Tuple[pool.Rules, str, str]:
    """An arm's rules, its wiring and its genome's mode."""
    if arm not in ARMS:
        raise SystemExit(f"stage 20's arms are {ARMS}")
    body, how = arm.split("-")
    wiring = f"forage6-{how}" if body == "hide" else f"forage-{how}"
    return HIDE if body == "hide" else TWIN, wiring, stage10b.mode_of(wiring)


def seed_for(arm: str, replicate: int) -> int:
    parts_of(arm)
    if not 1 <= replicate <= RUNS:
        raise SystemExit(f"stage 20 has {RUNS} seeds an arm")
    return SEEDS[arm][replicate - 1]


def run_dir(arm: str, replicate: int) -> Path:
    return Path("run") / f"{arm}-{seed_for(arm, replicate)}"


# --- the cells ---------------------------------------------------------------------------------------------------------------

def choose_cells(out_root: Path, runs: Path = stage19.DEFAULT_OUT) -> Dict[str, Any]:
    """The light-eater the runs go on from, and the hunter they meet, as the stages before left them."""
    arm, r = stage20_traits.HUNTER
    best = json.loads((runs / stage19.run_dir(arm, r) / "champion.json").read_text())
    out = {"light_eater": stage19.cells(runs)["prey"], "hunter": {"arm": arm, "seed": stage19.seed_for(arm, r), "validation_fitness": best["validation_fitness"], "generation": best["generation"], "genome": best["genome"]}}
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / CELLS_FILE).write_text(json.dumps(out, indent=1) + "\n")
    print("; ".join(f"the {k.replace('_', '-')}: {v['arm']} {v['seed']}, of generation {v['generation']}" for k, v in out.items()))
    return out


def cells(out_root: Path) -> Dict[str, Any]:
    path = out_root / CELLS_FILE
    if not path.exists():
        raise SystemExit(f"the runs need the light-eater they go on from and the hunter they meet ({path}): --part cells first")
    return json.loads(path.read_text())


def genome_of(what: str, out_root: Path) -> np.ndarray:
    return np.asarray(cells(out_root)[what]["genome"], dtype=np.float64)


def world(name: str, quick: bool, out_root: Path = DEFAULT_OUT) -> Config:
    """A trained world under both harms in full, with the light-eater's swimmer for the bolted arm to be bolted on."""
    cfg = stage10b.world(name, "forage-grown", quick)
    return cfg.but(seeker=tuple(genome_of("light_eater", out_root)[keeper.layout(cfg, FIVE).blocks["seeker"]].tolist()))


def start_genome(cfg: Config, arm: str, out_root: Path = DEFAULT_OUT) -> np.ndarray:
    """The light-eater 18121, whole, in the arm's wiring: its swimmer, its keeper, and a silent sixth neuron where there is one."""
    g, mode = genome_of("light_eater", out_root), parts_of(arm)[2]
    if mode == FIVE:
        return g
    block = keeper.sixth(g[keeper.layout(cfg, FIVE).blocks["forager"]])
    return block if arm.endswith("bolted") else np.concatenate([np.asarray(cfg.seeker, dtype=np.float64), block])


def whole(cfg: Config, arm: str, genome: np.ndarray) -> np.ndarray:
    """A champion as a genome of its keeper's grown wiring: the same network, with its swimmer written out."""
    genome = np.asarray(genome, dtype=np.float64)
    return np.concatenate([np.asarray(cfg.seeker, dtype=np.float64), genome]) if arm.endswith("bolted") else genome


def decoded(cfg: Config, genome: np.ndarray) -> Params:
    """A whole genome's network: its length says whether its keeper has a sixth neuron."""
    return cell.decode(cfg, SIX if len(genome) == genome_length(cfg, SIX) else FIVE, np.asarray(genome, dtype=np.float64)[None])


def by_hand(cfg: Config, out_root: Path = DEFAULT_OUT) -> np.ndarray:
    """The light-eater with its dial set by hand: it stops when the hunter is within 900 R, the best of D154's."""
    g = start_genome(cfg, "hide-grown", out_root)
    at, f, s = keeper.layout(cfg, SIX).blocks["forager6"].start, keeper.FORAGER + 1, keeper.FORAGER_SIGNALS
    g[at + f * f + f - 1], g[at + f * f + 2 * f + (f - 1) * s + s - 1] = stage20_traits.dial(1.0, 0.0, stage20_traits.SOONER)  # its bias, and its weight from how near the hunter smells
    return g


def opponents(cfg: Config, out_root: Path) -> Params:
    """The hunter 19011."""
    return cell.decode(cfg, FIVE, genome_of("hunter", out_root)[None])


def on_the_reference(cfg: Config, starts: Any, rules: pool.Rules, genome: np.ndarray, out_root: Path, seed: int, observe: Any = None) -> pool.PoolResult:
    """Ten light-eaters of one kind a pool, among the hunter or with none, on the reference."""
    def many(p: Params, n: int) -> Params:
        return p.take([0] * n)
    hunters = (lambda c, n: pool.Forager(c, many(opponents(c, out_root), n))) if rules.hunters else None
    return pool.simulate_pools(cfg, starts, rules, lambda c, n: pool.Forager(c, many(decoded(c, genome), n)), hunters, seed=seed, observe=observe)


# --- before the searches -----------------------------------------------------------------------------------------------------

def validation_worlds(quick: bool, out_root: Path) -> List[Tuple[str, Config, Any]]:
    """The pools a champion is chosen on."""
    return [(w, world(w, quick, out_root), sample_starts(world(w, quick, out_root), "cave", 2 if quick else stage10b.VALIDATION_EACH, stage10b.VALIDATION_SEED)) for w in TRAINED]


AS_IT_IS, HUSHED, HAND = "the light-eater as it is", "with its scent hushed", "with its scent hushed, and it stops by hand"
YARDSTICKS = ((AS_IT_IS, True), (HUSHED, True), (HAND, True), (AS_IT_IS, False))


def cell_of(cfg: Config, what: str, out_root: Path) -> Tuple[pool.Rules, np.ndarray]:
    """A yardstick's rules and genome."""
    return {AS_IT_IS: (TWIN, start_genome(cfg, "twin-grown", out_root)), HUSHED: (HIDE, start_genome(cfg, "hide-grown", out_root)), HAND: (HIDE, by_hand(cfg, out_root))}[what]


def told(r: pool.PoolResult, i: int, day: int) -> Dict[str, Any]:
    """What became of a pool."""
    hunted = r.hunter_fitness.shape[1] > 0
    ends = lambda k: float((r.eater_cause[i] == k).mean())  # noqa: E731
    return {"score": float(r.eater_fitness[i].mean()), "lived": float(r.eater_survived[i].mean()), "eaten": ends(pool.EATEN), "starved": ends(stage20_traits.STARVED), "hunter": float(r.hunter_fitness[i, 0]) if hunted else -1.0,
            "hunter_lived": int(r.hunter_survived[i, 0]) if hunted else -1, "catches_a_day": float(r.catches[i] / (r.ticks[i] / day))}


def yardstick_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    name, cfg, starts = next(v for v in validation_worlds(job["quick"], job["out"]) if v[0] == job["world"])
    rules, genome = cell_of(cfg, job["what"], job["out"])
    r = on_the_reference(cfg, starts, rules if job["hunted"] else dataclasses.replace(rules, hunters=0), genome, job["out"], stage10b.VALIDATION_SEED)
    print(f"{name}, {job['what']}{'' if job['hunted'] else ', no hunter'}: done", flush=True)
    return [{"world": name, "what": job["what"], "hunted": job["hunted"], "pool": int(starts.index[i]), **told(r, i, cfg.day_ticks)} for i in range(len(starts))]


def yardsticks(out_root: Path, workers: int, quick: bool) -> List[Dict[str, Any]]:
    out, t0 = out_root / "yardsticks", time.time()
    manifest = build_manifest(protocol="stage20/yardsticks", settings={"what": [list(y) for y in YARDSTICKS], "rules": {"twin": TWIN.__dict__, "hide": HIDE.__dict__}, "engine": "the reference (protocell.pool)", "quick": quick},
                              seeds=[stage10b.VALIDATION_SEED], extra={"out": str(out)})
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = [r for rs in ex.map(yardstick_job, [{"world": w, "what": x, "hunted": h, "quick": quick, "out": out_root} for x, h in YARDSTICKS for w in TRAINED]) for r in rs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    for x, h in YARDSTICKS:
        m = [r for r in rows if r["what"] == x and r["hunted"] == h]
        f = lambda k: np.mean([r[k] for r in m])  # noqa: E731, B023
        print(f"{x}{'' if h else ', no hunter'}: {f('score'):.3f}, {f('eaten'):.0%} eaten, {f('starved'):.0%} starved; {f('hunter_lived'):.0%} of the hunter's lives last, {f('catches_a_day'):.1f} catches a day", flush=True)
    return rows


def step_probe(arm: str, out_root: Path, workers: int, quick: bool) -> Dict[str, Any]:
    """Around the cell the arm starts from, at each first step of every gene: what the middle one of the samples keeps of its score, on
    the same pools. The first step is the largest at which it keeps ``KEEPS_SKILL``; if none does, the smallest."""
    rules, _, mode = parts_of(arm)
    steps, samples, each, rows, t0 = PROBE_STEPS[:2] if quick else PROBE_STEPS, 4 if quick else PROBE_SAMPLES, 1 if quick else PROBE_EACH, [], time.time()
    manifest = build_manifest(protocol="stage20/step-probe", settings={"arm": arm, "rules": rules.__dict__, "steps": list(steps), "samples": samples, "starts_a_world": each, "keeps": KEEPS_SKILL,
                                                                       "engine": "the compiled pool (protocell/fastpool.py)", "quick": quick}, seeds=[PROBE_SEED])
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        for k, step in enumerate(steps):
            jobs = []
            for w in TRAINED:
                c = world(w, quick, out_root)
                start = start_genome(c, arm, out_root)
                genomes = to_genomes(c, mode, normalised(c, mode, start)[None] + step * stream(PROBE_SEED, "stage20-step", (k,)).standard_normal((samples + 1, len(start))))
                genomes[0] = start
                starts, against = sample_starts(c, "cave", each, PROBE_SEED), Against(poolsearch.EATERS, opponents(c, out_root), rules)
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


def run_phase(arm: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None, generations: Optional[int] = None) -> Path:
    rules, wiring, mode = parts_of(arm)
    worlds, home = [world(w, quick, out_root) for w in TRAINED], world("home", quick, out_root)
    cma, seed, out = stage18.cma_for(quick, generations), seed_for(arm, replicate), out_root / run_dir(arm, replicate)
    start, sc, judged, who = start_genome(home, arm, out_root), scales(home, arm, cma.sigma0), validation_worlds(quick, out_root), cells(out_root)
    before = stage18.carry_on(out, cma.generations)
    import numba

    manifest = build_manifest(protocol="stage20/run",
                              settings={**{k: v for k, v in home.as_dict().items() if k != "seeker"}, "world": "stage 8's four trained worlds under both harms", "arm": arm, "wiring": wiring, "mode": mode,
                                        "rules": rules.__dict__, "searched": stage18.EATERS, "met": [[who["hunter"]["arm"], who["hunter"]["seed"]]], "start": f"{who['light_eater']['arm']} {who['light_eater']['seed']}, whole",
                                        "genome_length": genome_length(home, mode), "search": "CMA-ES", "cma": cma.as_dict(), "engine": "the compiled pool (protocell/fastpool.py)", "numba": numba.__version__,
                                        "trained": list(TRAINED), "harm": stage10b.HARM, "first_step": FIRST_STEPS[arm], "validation_each": len(judged[0][2]), "carried_on_from": before, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{arm}-{seed}] {msg}", flush=True)

    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        mapper = PoolMapper(ex.map, Against(poolsearch.EATERS, opponents(home, out_root), rules))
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
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["cells", "yardsticks", "step-probe", "run", "status"])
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
