"""Stage 11 (docs/prereg/stage11.md): both systems grown from nothing.

The seeker and the keeper start from a random genome together, in three wirings (grown, one, master; ``protocell.keeper``),
with the budget and the world chapter 2's lineage had (amendment A1, plan §11): stage 4b's path at home, stage 8's four
trained worlds without harm to generation 800, then both harms eased in over 100 generations and at full size to 1200.

Phases:
  ``pilot``        the pilot as first planned (plan §5; D110): replicate 1 of grown and master to generation 400 with the
                   harm eased in right after the path (the "early" schedule). Kept to reproduce its data.
  ``pilot-read``   whether each of those works (stage 8's rule: its champion survives at least half of the validation
                   starts in at least three of the four worlds).
  ``run``          a wiring's runs to 1200 on the lineage's schedule; replicate 1 of grown and master is the amended pilot.
  ``pilot2-read``  the amended pilot: the same rule on replicate 1 of grown and master at 1200.
  ``status``       where each run stands.

The searches run on the compiled life (``protocell.fast``, ``protocell.fast2``); every reported number is to be made on
the reference, by the test.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage11 --phase pilot --wiring grown --workers 16
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage4b, stage8, stage10a, stage10b
from protocell import fast
from protocell.cell import genome_length
from protocell.cmaes import CMA, run
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest

TRAINED = stage10b.TRAINED
WIRINGS = ("grown", "one", "master")
GENERATIONS, PILOT_GENERATIONS = 1200, 400  # 8219's 800 + stage 10b's 400; the pilot stops at stage 10b's own budget
EASE = 100  # the harm rises over this many generations (as stage 10b's)
FREE_TO = 800  # amendment A1: the four worlds without harm to here, as 8219's lineage had them (stages 8c, 8e)
KEEP_AT = (400, 800)  # the early schedule's: the champion as it stands then is also kept
SCHEDULES = ("early", "lineage")  # the plan as first written (the first pilot's), and amendment A1
SEEDS = {w: tuple(11000 + 10 * (i + 1) + r for r in range(1, 6)) for i, w in enumerate(WIRINGS)}  # grown 11011-5, one 11021-5, master 11031-5
PILOT = ("grown", "master")  # replicate 1 of each (plan §5)
WORKS_SURVIVAL, WORKS_WORLDS = 0.5, 3  # stage 8's pilot rule
DEFAULT_OUT = Path("docs/data/stage11")


def schedule(quick: bool, kind: str = "lineage") -> Dict[str, Any]:
    """The run's sizes in generations: the path's two parts (shading, then gain); the last generation without harm
    (``free_end``: the path's end in the early schedule, 800 in the lineage's); the easing of the harm; the whole run and
    the first pilot. The champion is chosen from the generation after the easing."""
    if kind not in SCHEDULES:
        raise ValueError(f"a schedule is one of {SCHEDULES}")
    fade, tighten = stage4b.path_generations(quick)
    s: Dict[str, Any] = {"kind": kind, "fade": fade, "tighten": tighten, "ease": 1 if quick else EASE, "generations": 6 if quick else GENERATIONS,
                         "pilot": 4 if quick else PILOT_GENERATIONS}
    s["path_end"] = fade + tighten
    s["free_end"] = s["path_end"] if kind == "early" else (3 if quick else FREE_TO)
    s["champion_from"] = s["free_end"] + s["ease"] + 1
    s["keep_at"] = ((s["pilot"], 5) if quick else KEEP_AT) if kind == "early" else ()
    return s


def world_for(wiring: str, quick: bool, generation: int, kind: str = "lineage") -> "Config | List[Config]":
    """A generation's training world: stage 4b's path at home with no harm; the four trained worlds without harm to
    ``free_end``; then both harms at stage 10b's easing (nothing in the first generation after ``free_end``, full from
    ``ease`` generations later)."""
    s = schedule(quick, kind)
    if generation <= s["path_end"]:
        return stage4b.training_world(stage10b.world("home", wiring, quick, 0.0), generation, s["fade"], s["tighten"])
    share = 0.0 if generation <= s["free_end"] else stage10b.harm_share(generation - s["free_end"], s["ease"])
    return [stage10b.world(w, wiring, quick, share) for w in TRAINED]


def cma_for(quick: bool, generations: int) -> CMA:
    """Stage 8's search (CMA-ES, population 96, 8 training starts, first step 0.05 of range), from a random draw, with
    stage 10b's validation starts under the full harm."""
    return stage8.cma_for(quick).but(generations=generations, validation_seed=stage10b.VALIDATION_SEED)


def seed_for(wiring: str, replicate: int) -> int:
    if wiring not in SEEDS:
        raise SystemExit(f"stage 11's wirings are {WIRINGS}")
    if not 1 <= replicate <= len(SEEDS[wiring]):
        raise SystemExit(f"stage 11 has {len(SEEDS[wiring])} runs a wiring")
    return SEEDS[wiring][replicate - 1]


def run_dir(phase: str, wiring: str, replicate: int) -> Path:
    return Path(phase) / f"{wiring}-{seed_for(wiring, replicate)}"


def run_phase(phase: str, wiring: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None) -> Path:
    """One run of one wiring from a random genome (plan §4): the pilot on the early schedule, the runs on the lineage's (§11)."""
    if phase == "pilot" and wiring not in PILOT:
        raise SystemExit(f"the pilot runs {PILOT}")
    if phase == "pilot" and replicate != 1:
        raise SystemExit("the pilot is replicate 1")
    mode = stage10b.mode_of(wiring)
    home = stage10b.world("home", wiring, quick)
    kind = "early" if phase == "pilot" else "lineage"
    s = schedule(quick, kind)
    cma = cma_for(quick, s["pilot"] if phase == "pilot" else s["generations"])
    seed = seed_for(wiring, replicate)
    out = out_root / run_dir(phase, wiring, replicate)
    import numba

    manifest = build_manifest(protocol=f"stage11/{phase}",
                              settings={**home.as_dict(), "world": "stage 4b's path at home without harm, then stage 8's four trained worlds" + (
                                            " with both harms eased in" if kind == "early" else ", without harm to generation 800, then with both harms eased in"),
                                        "wiring": wiring, "mode": mode, "genome_length": genome_length(home, mode), "search": "CMA-ES from a random draw", "cma": cma.as_dict(),
                                        "engine": "the compiled life (protocell/fast.py, protocell/fast2.py)", "numba": numba.__version__,
                                        "trained": list(TRAINED), "harm": stage10b.HARM, "harms": stage10a.harms(home)[stage10b.HARM], "schedule": s,
                                        "validation_each": 2 if quick else stage10b.VALIDATION_EACH, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{wiring}-{seed}] {msg}", flush=True)

    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        state = run(home, mode, cma, seed, out, fast.Mapper(pool.map), log=log, stop_after=stop_after,
                    world_for=lambda g: world_for(wiring, quick, g, kind), champion_from=s["champion_from"],
                    keep_at=tuple(k for k in s["keep_at"] if k < cma.generations), validation_worlds=stage10b.validation_worlds(wiring, quick))
    if state["next_generation"] >= cma.generations:
        finish_manifest(manifest, wall_seconds=time.time() - t0, generations=cma.generations, workers=workers)
        write_manifest(out / "manifest.json", manifest)
        info = state["champion_info"] or {}
        log(f"done: champion from generation {info.get('generation')}, validation fitness {info.get('validation_fitness')}, "
            f"survival {info.get('validation_survival')}")
    return out


# --- the pilot's reading (plan §5; not a result) --------------------------------------------------------------------------

def _rows(path: Path) -> List[Dict[str, str]]:
    with path.open() as f:
        return list(csv.DictReader(f))


def pilot_outcome(out_root: Path, quick: bool, phase: str = "pilot") -> Dict[str, Any]:
    """Whether each pilot run works (stage 8's rule), its champion by world, and how the training went by generation: the
    first pilot (``phase`` "pilot", the early schedule) or the amended one (``phase`` "run": replicate 1 of grown and
    master on the lineage's schedule)."""
    s = schedule(quick, "early" if phase == "pilot" else "lineage")
    runs: Dict[str, Any] = {}
    for wiring in PILOT:
        out = out_root / run_dir(phase, wiring, 1)
        if not (out / "champion.json").exists():
            continue
        champ = json.loads((out / "champion.json").read_text())
        by_world = {r["world"]: {"fitness": float(r["validation_fitness"]), "survival": float(r["validation_survival"])}
                    for r in _rows(out / "validation_worlds.csv") if int(r["generation"]) == champ["generation"] and int(r["rank"]) == champ["rank"]}
        history = {int(r["generation"]): r for r in _rows(out / "generations.csv")}
        marks = sorted({1, s["path_end"], s["path_end"] + 1, s["free_end"], s["free_end"] + 1, s["champion_from"], *range(50, max(history) + 1, 50)} & set(history))
        held = sum(by_world[w]["survival"] >= WORKS_SURVIVAL for w in TRAINED if w in by_world)
        runs[wiring] = {"seed": seed_for(wiring, 1), "champion_generation": champ["generation"], "champion_candidate": champ["candidate"],
                        "champion": {"fitness": champ["validation_fitness"], "survival": champ["validation_survival"]}, "champion_by_world": by_world,
                        "worlds_surviving_half": held, "works": held >= WORKS_WORLDS,
                        "training": {str(g): {"best": float(history[g]["best_fitness"]), "median": float(history[g]["median_fitness"]),
                                              "best_survives": float(history[g]["best_survival"])} for g in marks},
                        "seconds": float(sum(float(r["seconds"]) for r in history.values()))}
    summary = {"runs": runs, "both_work": len(runs) == len(PILOT) and all(r["works"] for r in runs.values()), "quick": quick}
    (out_root / phase).mkdir(parents=True, exist_ok=True)
    (out_root / phase / ("summary.json" if phase == "pilot" else "pilot-summary.json")).write_text(json.dumps(summary, indent=1) + "\n")
    for k, r in runs.items():
        print(f"{k}: champion (gen {r['champion_generation']}) {r['champion']['fitness']:.3f}, {r['champion']['survival']:.0%} surviving; "
              + "; ".join(f"{w} {v['fitness']:.3f} ({v['survival']:.0%})" for w, v in r["champion_by_world"].items())
              + f"; {'works' if r['works'] else 'DOES NOT WORK'} ({r['worlds_surviving_half']} of 4 worlds); {r['seconds'] / 60:.0f} min", flush=True)
    return summary


def run_name(spec: str) -> str:
    """Where a pod's run spec ("PHASE:WIRING:REPLICATE", as cloud/run_stage8b.sh takes it) leaves its run: "pilot:grown:1" ->
    "pilot/grown-11011"."""
    phase, wiring, replicate = spec.split(":")[:3]
    return str(run_dir(phase, wiring, int(replicate)))


def status(out_root: Path) -> List[Dict[str, Any]]:
    rows = []
    for phase in ("pilot", "run"):
        for wiring in WIRINGS:
            for r in ((1,) if phase == "pilot" else range(1, len(SEEDS[wiring]) + 1)):
                if phase == "pilot" and wiring not in PILOT:
                    continue
                out = out_root / run_dir(phase, wiring, r)
                at, info = None, None
                if (out / "checkpoint.npz").exists():
                    with np.load(out / "checkpoint.npz", allow_pickle=False) as z:
                        at = int(json.loads(str(z["meta"]))["next_generation"])
                if (out / "champion.json").exists():
                    info = json.loads((out / "champion.json").read_text())
                rows.append({"phase": phase, "wiring": wiring, "seed": seed_for(wiring, r), "done": (out / "manifest.json").exists(), "generation": at,
                             "validation_fitness": None if info is None else info.get("validation_fitness"),
                             "validation_survival": None if info is None else info.get("validation_survival")})
    return rows


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--phase", required=True, choices=["pilot", "pilot-read", "run", "pilot2-read", "status"])
    parser.add_argument("--wiring", choices=list(WIRINGS))
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="one run, or several one after another")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--stop-after", type=int, default=None)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes and a short day: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.phase == "status":
        rows = status(args.out)
        for r in rows:
            print(r)
        return rows
    if args.phase in ("pilot-read", "pilot2-read"):
        return pilot_outcome(args.out, args.quick, "pilot" if args.phase == "pilot-read" else "run")
    if not args.wiring:
        raise SystemExit("--wiring is needed")
    return [run_phase(args.phase, args.wiring, r, args.out, args.workers, args.quick, args.stop_after) for r in args.replicate]


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
