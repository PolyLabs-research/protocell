"""Stage 10b (docs/prereg/stage10b.md): a second system, and six ways of wiring it to the first.

The cell gets a keeper, four neurons that sense its reserve and its damage, beside the seeker of stages 5 to 9, and
lives in stage 10a's world (stage 8's four trained worlds under both harms). Six wirings say what may cross between
the two (``protocell.keeper``). Every search starts from the reference generalist (8219 at 800 generations, D94) set in
its wiring, with the harm eased in over the first generations.

Phases:
  ``step``    the step probe (plan §6.1): how large a first step the embedded generalist stands, with no harm.
  ``pilot``   one run each of grown and apart (plan §6.3). Not a result.
  ``run``     a wiring's runs, five each.
  ``status``  where each run stands.

The searches and the step probe run on the compiled life (``protocell.fast``); every reported number is to be made on
the reference, by the test (to be built before the runs are read).

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage10b --phase step --workers 1
    .venv/bin/python -W error::RuntimeWarning -m experiments.stage10b --phase pilot --wiring grown --workers 16
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage8, stage10a
from protocell import evolve, fast, keeper
from protocell.cell import genome_length
from protocell.cmaes import CMA, normalised, run, to_genomes
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.rng import stream
from protocell.tables import write_csv
from protocell.world import sample_starts

TRAINED = stage8.TRAINED
HARM = "both"  # the owner's word (D93): the threshold's harm and overflow together
REFERENCE = Path("docs/data/stage8d/extend/fourier1-8219/champion.json")  # the reference generalist, 8219 at 800 (D94 C.1)
GENERATIONS, EASE = 400, 100  # the harm rises in a straight line over the first EASE generations; the champion is chosen after them
VALIDATION_SEED, VALIDATION_EACH = 91, 12  # 12 fixed starts in each trained world, under the full harm
STEP_SEED, STEPS, STEP_SAMPLES, KEEP, HALF = 92, (0.005, 0.01, 0.02, 0.05), 96, 0.9, 0.5  # plan §6.1
STEP_FILE = "step/summary.json"
RUNS = 5
SEEDS = {"pilot": {"grown": (10001,), "apart": (10002,)},
         "pilot2": {"grown": (10001,)},  # the second pilot's variants share the first grown run's seed: the same starts, paired
         "run": {w: tuple(10100 + 10 * i + r for r in range(1, RUNS + 1)) for i, w in enumerate(keeper.WIRINGS)},
         "rich": {w: tuple(10160 + 10 * i + r for r in range(1, RUNS + 1)) for i, w in enumerate(keeper.RICHER)}}  # stage 10c (plan §20)
# The second pilot (plan §14; D100): the search as the first pilot had it ("plain"), with steps that fit the parts
# ("steps"), with a keeper that starts sensing ("senses"), and with both.
VARIANTS = ("plain", "steps", "senses", "both")
RUN_VARIANT = "steps"  # the thirty runs' (D101 C.1; the owner: "Agree, go with your recommendations"; plan §15)
HEAR_VARIANT = "hearsmall"  # stage 10d (plan §21): the steps variant with masterhears's hearing links' first step at the seekers'
HEAR_WIRING = "masterhears"
KEEPER_STEP = 0.3  # the first step of every gene outside the seeker, as a share of its range (look 4's search found its input at this step)
# The keeper's start in "senses" and "both", one row a neuron: its weights from the reserve and the damage, and its bias.
# Each is nearly off while the cell is well (reserve about a half, no damage) and the links stay zero, so the cell is
# still the generalist bit for bit. From the looks' hand-set senses (D100).
SENSES = ((0.0, 8.0, -2.4),  # the damage, half on at 0.3 (look 4's choice at home)
          (0.0, 8.0, -4.0),  # the damage, half on at 0.5 (its choice under the spot)
          (8.0, 8.0, -8.0),  # the reserve and the damage together: half on when full, or nearly full and hurt
          (8.0, 0.0, -7.6))  # the reserve, half on at 0.95
DEFAULT_OUT = Path("docs/data/stage10b")
STREAM_STEP = "stage10b-step"


def reference_genome() -> np.ndarray:
    return np.asarray(json.loads(REFERENCE.read_text())["genome"], dtype=np.float64)


def mode_of(wiring: str) -> str:
    return "k-" + wiring


def world(name: str, wiring: str, quick: bool = False, share: float = 1.0) -> Config:
    """A trained world under both harms at ``share`` of their full size (1: stage 10a's; 0: no harm), for this wiring's
    cell: the bolted wiring's world carries the seeker it holds fixed."""
    cfg = stage8.world(name, quick)
    full = stage10a.harms(cfg)[HARM]
    cfg = cfg.but(damage_threshold=full["damage_threshold"], damage_rate=full["damage_rate"] * share, overflow_harm=full["overflow_harm"] * share)
    return cfg.but(seeker=tuple(reference_genome().tolist())) if wiring in keeper.FROZEN else cfg


def harm_share(generation: int, ease: int) -> float:
    """The share of the full harm in a generation (1-based): nothing in the first, rising in a straight line, full
    from generation ``ease`` + 1 on."""
    return min(1.0, (generation - 1) / ease)


def sizes(quick: bool) -> Tuple[int, int]:
    return (3, 2) if quick else (GENERATIONS, EASE)


def cma_for(quick: bool, sigma0: float) -> CMA:
    generations, _ = sizes(quick)
    return stage8.cma_for(quick).but(generations=generations, validation_seed=VALIDATION_SEED, sigma0=sigma0)


def validation_worlds(wiring: str, quick: bool) -> List[Tuple[str, Config, Any]]:
    return [(w, world(w, wiring, quick), sample_starts(world(w, wiring, quick), "cave", 2 if quick else VALIDATION_EACH, VALIDATION_SEED)) for w in TRAINED]


def start_genome(cfg: Config, wiring: str, variant: str) -> np.ndarray:
    """Where a search starts: the reference generalist set in the wiring, its keeper silent and unsensing, or (variants
    "senses" and "both") sensing as ``SENSES`` sets it. Every link is zero either way."""
    if variant not in VARIANTS + (HEAR_VARIANT,):
        raise ValueError(f"unknown variant {variant!r}; one of {VARIANTS + (HEAR_VARIANT,)}")
    if variant == HEAR_VARIANT and wiring != HEAR_WIRING:
        raise ValueError(f"the {HEAR_VARIANT} variant is masterhears's")
    mode = mode_of(wiring)
    g = keeper.embed(cfg, mode, reference_genome())
    if variant in ("senses", "both"):
        block = keeper.layout(cfg, mode).blocks["keeper"]
        k, q = g[block].copy(), keeper.KEEPER * keeper.KEEPER
        senses = np.asarray(SENSES, dtype=np.float64)
        k[q:q + keeper.KEEPER] = senses[:, 2]
        k[q + 2 * keeper.KEEPER:] = senses[:, :2].reshape(-1)
        g[block] = k
    return g


def step_scales(cfg: Config, wiring: str, variant: str, sigma0: float) -> "np.ndarray | None":
    """Each gene's first step as a multiple of ``sigma0`` (variants "steps" and "both"): 1 for the seeker's genes, and
    ``KEEPER_STEP`` / ``sigma0`` for every other; stage 10d's (``HEAR_VARIANT``) also 1 for masterhears's hearing links.
    None (the same step for all) otherwise."""
    if variant not in ("steps", "both", HEAR_VARIANT):
        return None
    lay = keeper.layout(cfg, mode_of(wiring))
    scales = np.full(lay.length, KEEPER_STEP / sigma0)
    for name in ("seeker", "seeker_b") + (("hear",) if variant == HEAR_VARIANT else ()):
        if name in lay.blocks:
            scales[lay.blocks[name]] = 1.0
    return scales


def first_step(out_root: Path, quick: bool) -> float:
    """The searches' first step: the step probe's, or the smoke test's stand-in."""
    if quick:
        return 0.02
    path = out_root / STEP_FILE
    if not path.exists():
        raise SystemExit(f"the step probe has not run ({path}): --phase step first")
    return float(json.loads(path.read_text())["first_step"])


# --- the step probe ---------------------------------------------------------------------------------------------------------

def step_phase(out_root: Path, workers: int, quick: bool) -> Dict[str, Any]:
    """Around the reference generalist set in the grown wiring, with no harm: at each step, ``STEP_SAMPLES`` samples of
    the searches' own kind, each on stage 8's validation starts at home. The first step is the largest at which at
    least half keep 0.9 of the generalist's own fitness there."""
    wiring, mode = "grown", mode_of("grown")
    cfg = stage8.world("home", quick)
    starts = sample_starts(cfg, "cave", 2 if quick else stage8.VALIDATION_EACH, stage8.VALIDATION_SEED)
    start = keeper.embed(cfg, mode, reference_genome())
    mean0 = normalised(cfg, mode, start)
    samples = 4 if quick else STEP_SAMPLES
    steps = STEPS[:2] if quick else STEPS
    out = out_root / "step"
    manifest = build_manifest(protocol="stage10b/step", settings={"wiring": wiring, "mode": mode, "world": "home, no harm", "steps": list(steps),
                                                                  "samples": samples, "starts": len(starts), "keep": KEEP, "half": HALF,
                                                                  "reference": str(REFERENCE), "engine": "the compiled life (protocell/fast.py)",
                                                                  "quick": quick},
                              seeds=[STEP_SEED, stage8.VALIDATION_SEED], extra={"out": str(out)})
    t0 = time.time()
    genomes = [start] + [g for k, s in enumerate(steps)
                         for g in to_genomes(cfg, mode, mean0[None] + s * stream(STEP_SEED, STREAM_STEP, (k,)).standard_normal((samples, mean0.shape[0])))]
    jobs = [{"cfg": cfg, "mode": mode, "seed": stage8.VALIDATION_SEED, "starts": starts, "genome": g} for g in genomes]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        scored = list(fast.Mapper(pool.map)(evolve.validation_job, jobs))
    own = scored[0]["fitness"]
    rows, kept = [], {}
    for k, s in enumerate(steps):
        fit = np.array([v["fitness"] for v in scored[1 + k * samples:1 + (k + 1) * samples]])
        surv = np.array([v["survival"] for v in scored[1 + k * samples:1 + (k + 1) * samples]])
        kept[s] = float(np.mean(fit >= KEEP * own))
        rows.append({"step": s, "samples": samples, "kept": kept[s], "median_fitness": float(np.median(fit)), "worst_fitness": float(fit.min()),
                     "best_fitness": float(fit.max()), "mean_survival": float(surv.mean())})
        print(f"{time.time() - t0:7.0f}s step {s}: {kept[s]:.0%} of {samples} samples keep {KEEP} of the generalist's {own:.3f}; median {np.median(fit):.3f}", flush=True)
    standing = [s for s in steps if kept[s] >= HALF]
    summary = {"own_fitness": own, "own_survival": scored[0]["survival"], "kept": {str(s): kept[s] for s in steps},
               "first_step": max(standing) if standing else min(steps), "none_stood": not standing, "quick": quick}
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "steps.csv", list(rows[0].keys()), rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    print(f"the first step: {summary['first_step']}" + (" (no step stood: the smallest)" if summary["none_stood"] else ""), flush=True)
    print("summary " + json.dumps(summary, sort_keys=True), flush=True)  # each pod's in its own log, to be compared
    return summary


# --- the searches -----------------------------------------------------------------------------------------------------------

def seed_for(phase: str, wiring: str, replicate: int) -> int:
    seeds = SEEDS[phase].get(wiring, ())
    if not 1 <= replicate <= len(seeds):
        raise SystemExit(f"{phase} has {len(seeds)} run(s) of the {wiring} wiring")
    return seeds[replicate - 1]


def run_dir(phase: str, wiring: str, seed: int, variant: str = "plain") -> str:
    return f"{wiring}-{seed}" if variant == "plain" else f"{wiring}-{variant}-{seed}"


def run_phase(phase: str, wiring: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int],
              chunk: Optional[int] = None, variant: str = "plain") -> Path:
    """One run of one wiring: CMA-ES from the reference generalist set in the wiring, the harm eased in, the champion
    chosen on the validation starts under the full harm from generation ``EASE`` + 1 on."""
    mode = mode_of(wiring)
    home = world("home", wiring, quick)
    generations, ease = sizes(quick)
    cma = cma_for(quick, first_step(out_root, quick))
    if chunk:
        cma = cma.but(chunk=chunk)
        cma.as_ga()
    seed = seed_for(phase, wiring, replicate)
    out = out_root / phase / run_dir(phase, wiring, seed, variant)
    start = start_genome(home, wiring, variant)
    scales = step_scales(home, wiring, variant, cma.sigma0)
    import numba

    manifest = build_manifest(protocol=f"stage10b/{phase}",
                              settings={**{k: v for k, v in home.as_dict().items() if k != "seeker"}, "world": "stage 8's four trained worlds under both harms, eased in",
                                        "wiring": wiring, "mode": mode, "genome_length": genome_length(home, mode), "search": "CMA-ES", "cma": cma.as_dict(),
                                        "engine": "the compiled life (protocell/fast.py, protocell/fast2.py)", "numba": numba.__version__,
                                        "trained": list(TRAINED), "harm": HARM, "harms": stage10a.harms(home)[HARM], "ease_generations": ease,
                                        "champion_from": ease + 1, "start": str(REFERENCE), "seeker_fixed": wiring == "bolted", "variant": variant,
                                        "keeper_step": KEEPER_STEP if scales is not None else None,
                                        "senses": [list(r) for r in SENSES] if variant in ("senses", "both") else None,
                                        "validation_each": 2 if quick else VALIDATION_EACH, "quick": quick},
                              seeds=[seed], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:8.1f}s [{wiring}-{seed}] {msg}", flush=True)

    def worlds_in(generation: int) -> List[Config]:
        return [world(w, wiring, quick, harm_share(generation, ease)) for w in TRAINED]

    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        state = run(home, mode, cma, seed, out, fast.Mapper(pool.map), log=log, stop_after=stop_after, world_for=worlds_in,
                    champion_from=ease + 1, start=start, validation_worlds=validation_worlds(wiring, quick), scales=scales)
    if state["next_generation"] >= cma.generations:
        finish_manifest(manifest, wall_seconds=time.time() - t0, generations=cma.generations, workers=workers)
        write_manifest(out / "manifest.json", manifest)
        info = state["champion_info"] or {}
        log(f"done: champion from generation {info.get('generation')}, validation fitness {info.get('validation_fitness')}, "
            f"survival {info.get('validation_survival')}")
    return out


# --- the pilot's reading (plan §6.3; not a result) -------------------------------------------------------------------------

def reference_validation(workers: int, quick: bool) -> Dict[str, Dict[str, float]]:
    """The reference generalist as it is, on each trained world's validation starts under the full harm: what a search
    starts from (set in any wiring it lives this same life)."""
    jobs = [{"cfg": wcfg, "mode": "fourier1", "seed": VALIDATION_SEED, "starts": wstarts, "genome": reference_genome()}
            for _, wcfg, wstarts in validation_worlds("grown", quick)]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        parts = list(fast.Mapper(pool.map)(evolve.validation_job, jobs))
    out = {w: {"fitness": v["fitness"], "survival": v["survival"]} for w, v in zip(TRAINED, parts)}
    out["all"] = {k: float(np.mean([out[w][k] for w in TRAINED])) for k in ("fitness", "survival")}  # equal starts a world
    return out


def _rows(path: Path) -> List[Dict[str, str]]:
    import csv

    with path.open() as f:
        return list(csv.DictReader(f))


def pilot_outcome(out_root: Path, workers: int, quick: bool) -> Dict[str, Any]:
    """Whether each pilot run climbs once the harm is in: its champion against the reference generalist under the full
    harm, world by world; the best validation by generation; the training scores as the harm comes in."""
    ref = reference_validation(workers, quick)
    _, ease = sizes(quick)
    runs: Dict[str, Any] = {}
    found = [(wiring, out_root / "pilot" / f"{wiring}-{seeds[0]}", seeds) for wiring, seeds in SEEDS["pilot"].items()]
    found += [(f"{wiring} {variant}", out_root / "pilot2" / run_dir("pilot2", wiring, seeds[0], variant), seeds)
              for wiring, seeds in SEEDS["pilot2"].items() for variant in VARIANTS[1:]]
    for wiring, out, seeds in found:
        if not (out / "champion.json").exists():
            continue
        champ = json.loads((out / "champion.json").read_text())
        by_world = {r["world"]: {"fitness": float(r["validation_fitness"]), "survival": float(r["validation_survival"])}
                    for r in _rows(out / "validation_worlds.csv") if int(r["generation"]) == champ["generation"] and int(r["rank"]) == champ["rank"]}
        best_by_gen: Dict[int, float] = {}
        for r in _rows(out / "validation.csv"):
            g = int(r["generation"])
            if g > 0:
                best_by_gen[g] = max(best_by_gen.get(g, -1.0), float(r["validation_fitness"]))
        history = {int(r["generation"]): r for r in _rows(out / "generations.csv")}
        marks = sorted({1, ease, ease + 1, *range(50, max(history) + 1, 50)} & set(history))
        runs[wiring] = {
            "seed": seeds[0], "champion_generation": champ["generation"], "champion_candidate": champ["candidate"],
            "champion": {"fitness": champ["validation_fitness"], "survival": champ["validation_survival"]}, "champion_by_world": by_world,
            "less_reference": champ["validation_fitness"] - ref["all"]["fitness"],
            "less_reference_by_world": {w: by_world[w]["fitness"] - ref[w]["fitness"] for w in TRAINED if w in by_world},
            "climbs": champ["validation_fitness"] > ref["all"]["fitness"],
            "best_validation_by_generation": {str(g): best_by_gen[g] for g in sorted(best_by_gen) if g % 50 == 0 or g in (10, ease)},
            "training": {str(g): {"best": float(history[g]["best_fitness"]), "median": float(history[g]["median_fitness"]),
                                  "share_surviving_all": float(history[g]["share_surviving_all"])} for g in marks},
            "seconds": float(sum(float(r["seconds"]) for r in history.values()))}
    summary = {"reference": ref, "runs": runs, "either_climbs": any(r["climbs"] for r in runs.values()), "quick": quick}
    (out_root / "pilot").mkdir(parents=True, exist_ok=True)
    (out_root / "pilot" / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for w in TRAINED:
        print(f"{w:8s} reference {ref[w]['fitness']:.3f} ({ref[w]['survival']:.0%})" +
              "".join(f"; {k} {r['champion_by_world'][w]['fitness']:.3f} ({r['champion_by_world'][w]['survival']:.0%})" for k, r in runs.items()
                      if w in r["champion_by_world"]), flush=True)
    for k, r in runs.items():
        print(f"{k}: champion (gen {r['champion_generation']}) {r['champion']['fitness']:.3f}, {r['champion']['survival']:.0%} surviving, "
              f"{r['less_reference']:+.3f} on the reference's {ref['all']['fitness']:.3f}: {'climbs' if r['climbs'] else 'does not climb'}", flush=True)
    return summary


def run_name(spec: str) -> str:
    """Where a pod's run spec ("PHASE:WIRING:REPLICATE", as cloud/run_stage8b.sh takes it) leaves its run, under this
    stage's data: "pilot:grown:1" -> "pilot/grown-10001". The step probe ("step") leaves no run."""
    parts = spec.split(":")
    if parts == ["step"]:
        return ""
    phase, wiring, replicate = parts[:3]
    return f"{phase}/{run_dir(phase, wiring, seed_for(phase, wiring, int(replicate)), parts[3] if len(parts) == 4 else 'plain')}"


def status(out_root: Path) -> List[Dict[str, Any]]:
    rows = []
    for phase, by_wiring in SEEDS.items():
        for wiring, seeds in by_wiring.items():
            variants = (VARIANTS[1:] if phase == "pilot2" else (RUN_VARIANT, HEAR_VARIANT) if phase == "rich" and wiring == HEAR_WIRING
                        else (RUN_VARIANT,) if phase in ("run", "rich") else ("plain",))
            for seed, variant in ((s, v) for s in seeds for v in variants):
                out = out_root / phase / run_dir(phase, wiring, seed, variant)
                done, at, info = (out / "manifest.json").exists(), None, None
                if (out / "champion.json").exists():
                    info = json.loads((out / "champion.json").read_text())
                if (out / "checkpoint.npz").exists():
                    with np.load(out / "checkpoint.npz", allow_pickle=False) as z:
                        at = int(json.loads(str(z["meta"]))["next_generation"])
                rows.append({"phase": phase, "wiring": wiring, "variant": variant, "seed": seed, "done": done, "generation": at,
                             "validation_fitness": None if info is None else info.get("validation_fitness"),
                             "validation_survival": None if info is None else info.get("validation_survival")})
    return rows


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--phase", required=True, choices=["step", "pilot", "pilot2", "run", "rich", "status", "pilot-read"])
    parser.add_argument("--variant", choices=list(VARIANTS) + [HEAR_VARIANT], default="plain", help="how the search starts (the pilots', the runs', stage 10d's)")
    parser.add_argument("--wiring", choices=list(keeper.WIRINGS + keeper.RICHER))
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="one run, or several one after another")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--chunk", type=int, default=None, help="the genomes in a job (it changes no life)")
    parser.add_argument("--stop-after", type=int, default=None)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes and a 2,000-tick day: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.phase == "status":
        rows = status(args.out)
        for r in rows:
            print(r)
        return rows
    if args.phase == "step":
        return step_phase(args.out, args.workers, args.quick)
    if args.phase == "pilot-read":
        return pilot_outcome(args.out, args.workers, args.quick)
    if not args.wiring:
        raise SystemExit("--wiring is needed")
    return [run_phase(args.phase, args.wiring, r, args.out, args.workers, args.quick, args.stop_after, args.chunk, args.variant) for r in args.replicate]


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
