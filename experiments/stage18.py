"""Stage 18 (docs/prereg/stage18.md): each lifeform evolved against the other's finished part, in shared pools.

Both lifeforms are foragers (``protocell.keeper``): two senses, a valve on each, a keeper of five. An **arm** is the side
that is searched and what it may change: ``bolted``, the forager's keeper on the finished swimmer; ``grown``, everything. The
search is stage 15's (CMA-ES, the same sizes), its lives lived in shared pools (``protocell.poolsearch``) among opponents
that do not change. A run starts from a finished cell with silent new parts: the light-eaters from stage 15's best bolted-on
cell, the hunters from the finished swimmer. Finished parts take first steps of ``FINISHED_STEP`` of a gene's range, new ones
``NEW_STEP``.

The searches run on the compiled pool; every reported number is made on the reference (``protocell.pool``), by the test.

Parts:
  ``run``     an arm's runs.
  ``prey``    the light-eaters that the hunters' searches meet, from the light-eaters' finished runs, by the plan's rule.
  ``status``  where each run stands.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage18 --part run --wiring eaters-bolted --replicate 1 --workers 16
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage10b, stage15, stage17_look
from experiments.stage15 import run_record
from protocell import cell, keeper, poolsearch
from protocell.cell import Params, genome_length
from protocell.cmaes import CMA, run
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.poolsearch import Against, PoolMapper

TRAINED = stage10b.TRAINED
EATERS, HUNTERS = "eaters", "hunters"
SIDES = {EATERS: poolsearch.EATERS, HUNTERS: poolsearch.HUNTERS}
ARMS = ("eaters-bolted", "eaters-grown", "hunters-bolted", "hunters-grown")
RUNS = 5
SEEDS = {arm: tuple(18000 + 10 * (i + 1) + r for r in range(1, RUNS + 1)) for i, arm in enumerate(ARMS)}  # 18011-5, 18021-5, 18031-5, 18041-5
RULES = stage17_look.RULES  # the pool's rules, as stage 17 looked at them
GENERATIONS = 400
FINISHED_STEP, NEW_STEP = 0.02, stage10b.KEEPER_STEP  # stage 10b's two steps: 0.02 of a gene's range for a finished part, 0.3 for a new one
DEFAULT_OUT = Path("docs/data/stage18")
PREY_FILE = "prey.json"


def parts_of(arm: str) -> Tuple[str, str, str]:
    """An arm's side, its wiring and its genome's mode."""
    if arm not in ARMS:
        raise SystemExit(f"stage 18's arms are {ARMS}")
    side, wiring = arm.split("-")
    return side, "forage-" + wiring, stage10b.mode_of("forage-" + wiring)


def seed_for(arm: str, replicate: int) -> int:
    parts_of(arm)
    if not 1 <= replicate <= RUNS:
        raise SystemExit(f"stage 18 has {RUNS} runs an arm")
    return SEEDS[arm][replicate - 1]


def run_dir(arm: str, replicate: int) -> Path:
    return Path("run") / f"{arm}-{seed_for(arm, replicate)}"


# --- the cells ---------------------------------------------------------------------------------------------------------------

def world(name: str, quick: bool) -> Config:
    """A trained world under both harms in full, with the finished swimmer for the bolted arms to be bolted on."""
    return stage10b.world(name, "forage-bolted", quick)


def start_genome(cfg: Config, arm: str) -> np.ndarray:
    """A finished cell with silent new parts: the light-eaters' is stage 15's best bolted-on champion, the hunters' the
    finished swimmer."""
    side, _, mode = parts_of(arm)
    return keeper.forager(cfg, mode, stage10b.reference_genome(), stage17_look.champion(stage15.DEFAULT_OUT) if side == EATERS else None)


def scales(cfg: Config, arm: str, sigma0: float) -> np.ndarray:
    """Each gene's first step as a multiple of ``sigma0``: ``FINISHED_STEP`` for the seeker's and, in a light-eater, for the
    genes of stage 15's keeper; ``NEW_STEP`` for the rest."""
    side, _, mode = parts_of(arm)
    lay, k, f, s = keeper.layout(cfg, mode), keeper.KEEPER, keeper.FORAGER, keeper.FORAGER_SIGNALS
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


def opponents(cfg: Config, arm: str, out_root: Path) -> Params:
    """What the searched side meets: for the light-eaters the finished swimmer on their scent; for the hunters the light-eaters
    that part ``prey`` named, a pool's by its start's number."""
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
    if not cells:
        raise SystemExit("no light-eaters' run has finished")
    out = {"cells": cells}
    (out_root / PREY_FILE).write_text(json.dumps(out, indent=1) + "\n")
    for c in cells:
        print(f"{c['arm']} {c['seed']}: validation {c['validation_fitness']:.3f}")
    return out


# --- the searches ------------------------------------------------------------------------------------------------------------

def cma_for(quick: bool, generations: int) -> CMA:
    return stage10b.cma_for(quick, FINISHED_STEP).but(generations=3 if quick else generations)


def run_phase(arm: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None, generations: int = GENERATIONS) -> Path:
    side, wiring, mode = parts_of(arm)
    worlds, home = [world(w, quick) for w in TRAINED], world("home", quick)
    cma, seed, out = cma_for(quick, generations), seed_for(arm, replicate), out_root / run_dir(arm, replicate)
    against = Against(SIDES[side], opponents(home, arm, out_root), RULES)
    start, sc = start_genome(home, arm), scales(home, arm, cma.sigma0)
    import numba

    manifest = build_manifest(protocol="stage18/run",
                              settings={**{k: v for k, v in home.as_dict().items() if k != "seeker"}, "world": "stage 8's four trained worlds under both harms", "arm": arm, "wiring": wiring,
                                        "mode": mode, "rules": RULES.__dict__, "searched": side,
                                        "met": "the finished swimmer on the light-eaters' scent" if side == EATERS else [[c["arm"], c["seed"]] for c in prey(out_root)["cells"]],
                                        "genome_length": genome_length(home, mode), "search": "CMA-ES", "cma": cma.as_dict(), "engine": "the compiled pool (protocell/fastpool.py)",
                                        "numba": numba.__version__, "trained": list(TRAINED), "harm": stage10b.HARM, "start": " ".join(map(str, stage17_look.CHAMPION)) if side == EATERS else str(stage10b.REFERENCE),
                                        "finished_step": FINISHED_STEP, "new_step": NEW_STEP, "validation_each": 2 if quick else stage10b.VALIDATION_EACH, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{arm}-{seed}] {msg}", flush=True)

    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        state = run(home, mode, cma, seed, out, PoolMapper(pool.map, against), log=log, stop_after=stop_after, world_for=lambda g: worlds, start=start,
                    validation_worlds=stage10b.validation_worlds("forage-bolted", quick), scales=sc)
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
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["run", "prey", "status"])
    parser.add_argument("--wiring", dest="arm", choices=list(ARMS), help="the arm (the pod runner's word for it)")
    parser.add_argument("--replicate", type=int, nargs="+", default=[1])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--stop-after", type=int, default=None)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "prey":
        return choose_prey(args.out)
    if args.part == "status":
        rows = status(args.out)
        for r in rows:
            print(r)
        return rows
    if not args.arm:
        raise SystemExit("--wiring is needed")
    return [run_phase(args.arm, r, args.out, args.workers, args.quick, args.stop_after) for r in args.replicate]


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
