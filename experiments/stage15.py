"""Stage 15 (docs/prereg/stage15.md): the second system given the senses, bolted on and grown together.

The keeper's first neuron sets a valve on what the swimmer senses (``protocell.keeper``: valve-bolted, valve-grown). Every
run starts as stage 10b's started, from the reference generalist with a silent keeper, and searches as they searched:
CMA-ES, 400 generations, both harms eased in over the first 100, first steps 0.02 of range for the seeker and 0.3 for
the keeper.

Parts:
  ``run``         an arm's runs; replicate 1 of each arm is the pilot (plan §9).
  ``pilot-read``  the pilot's rule: each run's champion survives at least half the validation starts in at least three
                  of the four worlds. A run cut before its end is read from its checkpoint, and marked so.
  ``status``      where each run stands.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage15 --part run --wiring valve-bolted --replicate 1 --workers 16
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage10a, stage10b
from protocell import fast, keeper
from protocell.cell import genome_length
from protocell.cmaes import run
from protocell.manifest import build_manifest, finish_manifest, write_manifest

TRAINED = stage10b.TRAINED
WIRINGS = keeper.VALVED  # valve-bolted, valve-grown
SEEDS = {w: tuple(15000 + 10 * (i + 1) + r for r in range(1, 6)) for i, w in enumerate(WIRINGS)}  # bolted 15011-5, grown 15021-5
WORKS_SURVIVAL, WORKS_WORLDS = 0.5, 3
DEFAULT_OUT = Path("docs/data/stage15")


def seed_for(wiring: str, replicate: int) -> int:
    if wiring not in SEEDS:
        raise SystemExit(f"stage 15's wirings are {WIRINGS}")
    if not 1 <= replicate <= len(SEEDS[wiring]):
        raise SystemExit(f"stage 15 has {len(SEEDS[wiring])} runs a wiring")
    return SEEDS[wiring][replicate - 1]


def run_dir(wiring: str, replicate: int) -> Path:
    return Path("run") / f"{wiring}-{seed_for(wiring, replicate)}"


def scales(cfg, wiring: str, sigma0: float) -> np.ndarray:
    """Each gene's first step as a multiple of ``sigma0``: 1 for the seeker's, stage 10b's ``KEEPER_STEP`` / ``sigma0`` for
    the keeper's."""
    lay = keeper.layout(cfg, stage10b.mode_of(wiring))
    out = np.full(lay.length, stage10b.KEEPER_STEP / sigma0)
    if "seeker" in lay.blocks:
        out[lay.blocks["seeker"]] = 1.0
    return out


def run_phase(wiring: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None) -> Path:
    mode = stage10b.mode_of(wiring)
    home = stage10b.world("home", wiring, quick)
    _, ease = stage10b.sizes(quick)
    cma = stage10b.cma_for(quick, 0.02)
    seed = seed_for(wiring, replicate)
    out = out_root / run_dir(wiring, replicate)
    start = keeper.embed(home, mode, stage10b.reference_genome())
    sc = scales(home, wiring, cma.sigma0)
    import numba

    manifest = build_manifest(protocol="stage15/run",
                              settings={**{k: v for k, v in home.as_dict().items() if k != "seeker"},
                                        "world": "stage 8's four trained worlds under both harms, eased in", "wiring": wiring, "mode": mode,
                                        "valve": "3 - 4 m kept within -1 and +1, m the keeper's first neuron's output", "seeker_fixed": wiring in keeper.FROZEN,
                                        "genome_length": genome_length(home, mode), "search": "CMA-ES", "cma": cma.as_dict(),
                                        "engine": "the compiled life (protocell/fast.py, protocell/fast2.py)", "numba": numba.__version__,
                                        "trained": list(TRAINED), "harm": stage10b.HARM, "harms": stage10a.harms(home)[stage10b.HARM], "ease_generations": ease,
                                        "champion_from": ease + 1, "start": str(stage10b.REFERENCE), "keeper_step": stage10b.KEEPER_STEP,
                                        "validation_each": 2 if quick else stage10b.VALIDATION_EACH, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{wiring}-{seed}] {msg}", flush=True)

    def worlds_in(generation: int):
        return [stage10b.world(w, wiring, quick, stage10b.harm_share(generation, ease)) for w in TRAINED]

    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        state = run(home, mode, cma, seed, out, fast.Mapper(pool.map), log=log, stop_after=stop_after, world_for=worlds_in,
                    champion_from=ease + 1, start=start, validation_worlds=stage10b.validation_worlds(wiring, quick), scales=sc)
    if state["next_generation"] >= cma.generations:
        finish_manifest(manifest, wall_seconds=time.time() - t0, generations=cma.generations, workers=workers)
        write_manifest(out / "manifest.json", manifest)
        info = state["champion_info"] or {}
        log(f"done: champion from generation {info.get('generation')}, validation fitness {info.get('validation_fitness')}, "
            f"survival {info.get('validation_survival')}")
    return out


def _rows(path: Path) -> List[Dict[str, str]]:
    with path.open() as f:
        return list(csv.DictReader(f))


def run_record(out: Path) -> Optional[Dict[str, Any]]:
    """A run's champion, its validation by world and its training history: from its finished files, or, for a run cut
    before its end (its pod's deadline), from its checkpoint, as they stood at the generation it reached. The checkpoint
    holds the same rows the finished files are written from."""
    if (out / "champion.json").exists():
        history = _rows(out / "generations.csv")
        return {"champion": json.loads((out / "champion.json").read_text()), "worlds": _rows(out / "validation_worlds.csv"), "history": history,
                "reached": len(history), "complete": True}
    if (out / "checkpoint.npz").exists():
        with np.load(out / "checkpoint.npz", allow_pickle=False) as z:
            meta = json.loads(str(z["meta"]))
        if meta.get("champion_info"):
            return {"champion": meta["champion_info"], "worlds": meta.get("validation_by_world", []), "history": meta["history"],
                    "reached": int(meta["next_generation"]), "complete": False}
    return None


def pilot_outcome(out_root: Path, quick: bool) -> Dict[str, Any]:
    runs: Dict[str, Any] = {}
    for wiring in WIRINGS:
        rec = run_record(out_root / run_dir(wiring, 1))
        if rec is None:
            continue
        champ = rec["champion"]
        by_world = {r["world"]: {"fitness": float(r["validation_fitness"]), "survival": float(r["validation_survival"])}
                    for r in rec["worlds"] if int(r["generation"]) == int(champ["generation"]) and int(r["rank"]) == int(champ["rank"])}
        held = sum(by_world[w]["survival"] >= WORKS_SURVIVAL for w in TRAINED if w in by_world)
        history = {int(r["generation"]): r for r in rec["history"]}
        runs[wiring] = {"seed": seed_for(wiring, 1), "complete": rec["complete"], "generations": rec["reached"], "champion_generation": int(champ["generation"]),
                        "champion": {"fitness": float(champ["validation_fitness"]), "survival": float(champ["validation_survival"])},
                        "champion_by_world": by_world, "worlds_surviving_half": held, "works": held >= WORKS_WORLDS,
                        "training": {str(g): {"best": float(history[g]["best_fitness"]), "median": float(history[g]["median_fitness"])}
                                     for g in sorted(history) if g == 1 or g % 50 == 0},
                        "seconds": float(sum(float(r["seconds"]) for r in history.values()))}
    summary = {"runs": runs, "both_work": len(runs) == len(WIRINGS) and all(r["works"] for r in runs.values()),
               "both_complete": len(runs) == len(WIRINGS) and all(r["complete"] for r in runs.values()), "quick": quick}
    (out_root / "run").mkdir(parents=True, exist_ok=True)
    (out_root / "run" / "pilot-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for k, r in runs.items():
        print(f"{k}: champion (gen {r['champion_generation']}) {r['champion']['fitness']:.3f}, {r['champion']['survival']:.0%} surviving; "
              + "; ".join(f"{w} {v['fitness']:.3f} ({v['survival']:.0%})" for w, v in r["champion_by_world"].items())
              + f"; {'works' if r['works'] else 'DOES NOT WORK'}; {r['seconds'] / 60:.0f} min"
              + ("" if r["complete"] else f"; CUT at generation {r['generations']}: its champion as it then stood"), flush=True)
    return summary


def status(out_root: Path) -> List[Dict[str, Any]]:
    rows = []
    for wiring in WIRINGS:
        for r in range(1, len(SEEDS[wiring]) + 1):
            out = out_root / run_dir(wiring, r)
            at, info = None, None
            if (out / "checkpoint.npz").exists():
                with np.load(out / "checkpoint.npz", allow_pickle=False) as z:
                    at = int(json.loads(str(z["meta"]))["next_generation"])
            if (out / "champion.json").exists():
                info = json.loads((out / "champion.json").read_text())
            rows.append({"wiring": wiring, "seed": seed_for(wiring, r), "done": (out / "manifest.json").exists(), "generation": at,
                         "validation_fitness": None if info is None else info.get("validation_fitness")})
    return rows


def run_name(spec: str) -> str:
    """Where a pod's run spec ("run:WIRING:REPLICATE", as cloud/run_stage8b.sh takes it) leaves its run."""
    _, wiring, replicate = spec.split(":")[:3]
    return str(run_dir(wiring, int(replicate)))


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["run", "pilot-read", "status"])
    parser.add_argument("--wiring", choices=list(WIRINGS))
    parser.add_argument("--replicate", type=int, nargs="+", default=[1])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--stop-after", type=int, default=None)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "pilot-read":
        return pilot_outcome(args.out, args.quick)
    if args.part == "status":
        rows = status(args.out)
        for r in rows:
            print(r)
        return rows
    if not args.wiring:
        raise SystemExit("--wiring is needed")
    return [run_phase(args.wiring, r, args.out, args.workers, args.quick, args.stop_after) for r in args.replicate]


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
