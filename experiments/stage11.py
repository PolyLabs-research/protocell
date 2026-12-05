"""Stage 11 (docs/prereg/stage11.md): both systems grown from nothing.

The seeker and the keeper start from a random genome together, in three wirings (grown, one, master; ``protocell.keeper``),
with the budget chapter 2's lineage had in all (8219's 800 generations and stage 10b's 400): stage 4b's path at home
first, then stage 8's four trained worlds with both harms eased in, then at full size.

Phases:
  ``pilot``       replicate 1 of grown and master to generation 400 (plan §5). Not a result.
  ``pilot-read``  whether each pilot run works (stage 8's rule: its champion survives at least half of the validation
                  starts in at least three of the four worlds).
  ``run``         a wiring's runs to 1200; replicate 1 carries on from its pilot's checkpoint where the pilot finished.
  ``status``      where each run stands.

The searches run on the compiled life (``protocell.fast``, ``protocell.fast2``); every reported number is to be made on
the reference, by the test.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage11 --phase pilot --wiring grown --workers 16
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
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
EASE = 100  # the harm rises over this many generations after the path (as stage 10b's)
KEEP_AT = (400, 800)  # the champion as it stands then is also kept
SEEDS = {w: tuple(11000 + 10 * (i + 1) + r for r in range(1, 6)) for i, w in enumerate(WIRINGS)}  # grown 11011-5, one 11021-5, master 11031-5
PILOT = ("grown", "master")  # replicate 1 of each (plan §5)
WORKS_SURVIVAL, WORKS_WORLDS = 0.5, 3  # stage 8's pilot rule
DEFAULT_OUT = Path("docs/data/stage11")


def schedule(quick: bool) -> Dict[str, int]:
    """The run's sizes in generations: the path's two parts (shading, then gain), the easing of the harm, the whole run and
    the pilot; the champion is chosen from the generation after the easing."""
    fade, tighten = stage4b.path_generations(quick)
    s = {"fade": fade, "tighten": tighten, "ease": 1 if quick else EASE, "generations": 6 if quick else GENERATIONS,
         "pilot": 4 if quick else PILOT_GENERATIONS}
    s["path_end"] = fade + tighten
    s["champion_from"] = s["path_end"] + s["ease"] + 1
    s["keep_at"] = (s["pilot"], 5) if quick else KEEP_AT
    return s


def world_for(wiring: str, quick: bool, generation: int) -> "Config | List[Config]":
    """A generation's training world: stage 4b's path at home with no harm, then the four trained worlds with both harms
    at stage 10b's easing (nothing in the first generation after the path, full from ``ease`` generations later)."""
    s = schedule(quick)
    if generation <= s["path_end"]:
        return stage4b.training_world(stage10b.world("home", wiring, quick, 0.0), generation, s["fade"], s["tighten"])
    share = stage10b.harm_share(generation - s["path_end"], s["ease"])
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


def carry_on(pilot: Path, out: Path, log: Any) -> Optional[Dict[str, Any]]:
    """Replicate 1 begins where its pilot ended, when the pilot finished: its checkpoint copied (the pilot's files are not
    touched) and its champion kept as ``champion-at-<generation>.json``. The samples depend only on the seed and the
    generation, so the run is the same bits as one never stopped. What was done is kept in ``carried-on.json``."""
    if (out / "checkpoint.npz").exists() or not (pilot / "manifest.json").exists():
        return None
    out.mkdir(parents=True, exist_ok=True)
    with np.load(pilot / "checkpoint.npz", allow_pickle=False) as z:
        meta = json.loads(str(z["meta"]))
    at = int(meta["next_generation"])
    shutil.copyfile(pilot / "checkpoint.npz", out / "checkpoint.npz")
    shutil.copyfile(pilot / "champion.json", out / f"champion-at-{at}.json")
    record = {"source": str(pilot), "generation": at, "champion_generation": (meta["champion_info"] or {}).get("generation")}
    (out / "carried-on.json").write_text(json.dumps(record, indent=1) + "\n")
    log(f"carried on from the pilot at generation {at}")
    return record


def run_phase(phase: str, wiring: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None) -> Path:
    """One run of one wiring from a random genome (plan §4)."""
    if phase == "pilot" and wiring not in PILOT:
        raise SystemExit(f"the pilot runs {PILOT}")
    if phase == "pilot" and replicate != 1:
        raise SystemExit("the pilot is replicate 1")
    mode = stage10b.mode_of(wiring)
    home = stage10b.world("home", wiring, quick)
    s = schedule(quick)
    cma = cma_for(quick, s["pilot"] if phase == "pilot" else s["generations"])
    seed = seed_for(wiring, replicate)
    out = out_root / run_dir(phase, wiring, replicate)
    import numba

    manifest = build_manifest(protocol=f"stage11/{phase}",
                              settings={**home.as_dict(), "world": "stage 4b's path at home without harm, then stage 8's four trained worlds with both harms eased in",
                                        "wiring": wiring, "mode": mode, "genome_length": genome_length(home, mode), "search": "CMA-ES from a random draw", "cma": cma.as_dict(),
                                        "engine": "the compiled life (protocell/fast.py, protocell/fast2.py)", "numba": numba.__version__,
                                        "trained": list(TRAINED), "harm": stage10b.HARM, "harms": stage10a.harms(home)[stage10b.HARM], "schedule": s,
                                        "validation_each": 2 if quick else stage10b.VALIDATION_EACH, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{wiring}-{seed}] {msg}", flush=True)

    carried = carry_on(out_root / run_dir("pilot", wiring, replicate), out, log) if phase == "run" and replicate == 1 and wiring in PILOT else None
    if carried:
        manifest["settings"]["carried_on"] = carried
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        state = run(home, mode, cma, seed, out, fast.Mapper(pool.map), log=log, stop_after=stop_after,
                    world_for=lambda g: world_for(wiring, quick, g), champion_from=s["champion_from"],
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


def pilot_outcome(out_root: Path, quick: bool) -> Dict[str, Any]:
    """Whether each pilot run works (stage 8's rule), its champion by world, and how the training went by generation."""
    s = schedule(quick)
    runs: Dict[str, Any] = {}
    for wiring in PILOT:
        out = out_root / run_dir("pilot", wiring, 1)
        if not (out / "champion.json").exists():
            continue
        champ = json.loads((out / "champion.json").read_text())
        by_world = {r["world"]: {"fitness": float(r["validation_fitness"]), "survival": float(r["validation_survival"])}
                    for r in _rows(out / "validation_worlds.csv") if int(r["generation"]) == champ["generation"] and int(r["rank"]) == champ["rank"]}
        history = {int(r["generation"]): r for r in _rows(out / "generations.csv")}
        marks = sorted({1, s["path_end"], s["path_end"] + 1, s["champion_from"], *range(50, max(history) + 1, 50)} & set(history))
        held = sum(by_world[w]["survival"] >= WORKS_SURVIVAL for w in TRAINED if w in by_world)
        runs[wiring] = {"seed": seed_for(wiring, 1), "champion_generation": champ["generation"], "champion_candidate": champ["candidate"],
                        "champion": {"fitness": champ["validation_fitness"], "survival": champ["validation_survival"]}, "champion_by_world": by_world,
                        "worlds_surviving_half": held, "works": held >= WORKS_WORLDS,
                        "training": {str(g): {"best": float(history[g]["best_fitness"]), "median": float(history[g]["median_fitness"]),
                                              "best_survives": float(history[g]["best_survival"])} for g in marks},
                        "seconds": float(sum(float(r["seconds"]) for r in history.values()))}
    summary = {"runs": runs, "both_work": len(runs) == len(PILOT) and all(r["works"] for r in runs.values()), "quick": quick}
    (out_root / "pilot").mkdir(parents=True, exist_ok=True)
    (out_root / "pilot" / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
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
    parser.add_argument("--phase", required=True, choices=["pilot", "pilot-read", "run", "status"])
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
    if args.phase == "pilot-read":
        return pilot_outcome(args.out, args.quick)
    if not args.wiring:
        raise SystemExit("--wiring is needed")
    return [run_phase(args.phase, args.wiring, r, args.out, args.workers, args.quick, args.stop_after) for r in args.replicate]


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
