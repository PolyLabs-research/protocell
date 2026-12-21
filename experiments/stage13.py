"""Stage 13 (docs/prereg/stage13.md): a layer between the master's swimmers and the master, ordered, critical or over-driven,
and noise matched to the critical layer in its place.

Every run starts as stage 10b's master runs started (the reference generalist in both swimmers, the master silent) with
the layer's readout at zero, and searches as they searched: CMA-ES, 400 generations, both harms eased in over the first
100, first steps 0.02 of range for the swimmers and the readout and 0.3 for the master's own genes. Arm A0, no layer, is
stage 10b's five master runs.

Parts:
  ``noise-spec``  master-noise's processes, measured from the critical layer in the starting cell on stage 10b's
                  validation starts: each layer neuron's mean, spread and lag-one autocorrelation
                  (docs/data/stage13/noise.json). Run once, before any run.
  ``run``         a wiring's runs; replicate 1 of master-critical and master-noise is the pilot (plan §9).
  ``pilot-read``  the pilot's rule: each run's champion survives at least half the validation starts in at least
                  three of the four worlds.
  ``status``      where each run stands.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage13 --part noise-spec --workers 4
    .venv/bin/python -W error::RuntimeWarning -m experiments.stage13 --part run --wiring master-critical --replicate 1 --workers 16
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

from experiments import stage10a, stage10b
from protocell import fast, keeper
from protocell.cell import genome_length
from protocell.cmaes import run
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import simulate

TRAINED = stage10b.TRAINED
WIRINGS = keeper.LAYERS  # master-ordered, master-critical, master-overdriven, master-noise
SEEDS = {w: tuple(13000 + 10 * (i + 1) + r for r in range(1, 6)) for i, w in enumerate(WIRINGS)}  # 13011-5, 13021-5, 13031-5, 13041-5
PILOT = ("master-critical", "master-noise")  # replicate 1 of each (plan §9)
WORKS_SURVIVAL, WORKS_WORLDS = 0.5, 3
A_MAX = 0.9999  # the largest lag-one autocorrelation a noise process is given
DEFAULT_OUT = Path("docs/data/stage13")


# --- the noise spec (plan §3) ---------------------------------------------------------------------------------------------

class LayerStats:
    """Each layer neuron's output over every living tick of every life: the sums for its mean, spread and lag-one
    autocovariance (pooled over lives, each pair of ticks within one life)."""

    def __init__(self, population: int, rows: slice) -> None:
        r = rows.stop - rows.start
        self.rows = rows
        self.n = np.zeros(r)
        self.s1, self.s2 = np.zeros(r), np.zeros(r)
        self.pairs = np.zeros(r)
        self.s12, self.sa, self.sb, self.s2a, self.s2b = np.zeros(r), np.zeros(r), np.zeros(r), np.zeros(r), np.zeros(r)
        self.last = np.full((population, r), np.nan)

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        on = s["active"] & s["alive"]
        x = s["controller"].output[:, self.rows]
        live = x[on]
        self.n += live.shape[0]
        self.s1 += live.sum(axis=0)
        self.s2 += (live * live).sum(axis=0)
        prev = self.last[on]
        both = ~np.isnan(prev[:, 0])
        self.pairs += both.sum()
        self.s12 += (live[both] * prev[both]).sum(axis=0)
        self.sa += live[both].sum(axis=0)
        self.sb += prev[both].sum(axis=0)
        self.s2a += (live[both] * live[both]).sum(axis=0)
        self.s2b += (prev[both] * prev[both]).sum(axis=0)
        self.last[:] = np.nan
        self.last[on] = live

    def spec(self) -> Dict[str, List[float]]:
        """Each neuron's mean and spread, and its lag-one autocorrelation: the correlation of each living tick's output
        with the tick's before (never above 1), kept at most ``A_MAX`` so that its process is stationary."""
        mean = self.s1 / self.n
        var = self.s2 / self.n - mean * mean
        ma, mb = self.sa / self.pairs, self.sb / self.pairs
        cov = self.s12 / self.pairs - ma * mb
        a = cov / np.sqrt((self.s2a / self.pairs - ma * ma) * (self.s2b / self.pairs - mb * mb))
        return {"mean": mean.tolist(), "sd": np.sqrt(var).tolist(), "a": np.minimum(a, A_MAX).tolist(), "a_measured": a.tolist()}


def noise_spec_part(out_root: Path, quick: bool) -> Dict[str, Any]:
    """The critical layer in the starting cell, on stage 10b's validation starts in the four trained worlds under the
    full harm, on the reference: each layer neuron's statistics, written as master-noise's spec."""
    wiring, mode = "master-critical", stage10b.mode_of("master-critical")
    per = keeper.layout(stage10b.world("home", wiring, quick), mode)
    k = per.n_wall + per.n_core
    rows = slice(2 * k, 2 * k + keeper.LAYER)
    stats = None
    t0 = time.time()
    for name, cfg, starts in stage10b.validation_worlds(wiring, quick):
        genome = keeper.embed(cfg, mode, stage10b.reference_genome())
        n = len(starts)
        st = LayerStats(n, rows)
        simulate(cfg, starts, {"controller": "network", "mode": mode, "genomes": np.repeat(genome[None], n, axis=0)}, seed=stage10b.VALIDATION_SEED,
                 cell_ids=[NOISE_CELL_ID] * n, observe=st)
        if stats is None:
            stats = st
        else:
            for f in ("n", "s1", "s2", "pairs", "s12", "sa", "sb", "s2a", "s2b"):
                setattr(stats, f, getattr(stats, f) + getattr(st, f))
        print(f"{time.time() - t0:7.0f}s {name}: {int(st.n[0])} living ticks", flush=True)
    spec = stats.spec()
    out = {**spec, "ticks": int(stats.n[0]), "source": "the critical layer (master-critical) in the starting cell: the reference generalist in both swimmers, "
                                                        "the readout zero, on stage 10b's validation starts (seed 91) in the four trained worlds under the full harm",
           "quick": quick}
    out_root.mkdir(parents=True, exist_ok=True)
    target = out_root / "noise.json"
    target.write_text(json.dumps(out, indent=1) + "\n")
    manifest = build_manifest(protocol="stage13/noise-spec", settings={"wiring": wiring, "layer": keeper.LAYER, "worlds": list(TRAINED), "quick": quick},
                              seeds=[stage10b.VALIDATION_SEED], extra={"out": str(target)})
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out_root / "noise-manifest.json", manifest)
    a, sd = np.asarray(spec["a"]), np.asarray(spec["sd"])
    print(f"spec: means {min(spec['mean']):.3f} to {max(spec['mean']):.3f}; spreads {sd.min():.4f} to {sd.max():.4f}; "
          f"lag-one autocorrelations {a.min():.4f} to {a.max():.4f}", flush=True)
    return out


# --- the calibration (plan §10, amendment A1) ------------------------------------------------------------------------------

CALIBRATION = (0.5, 1.0, 1.5, 2.0, 2.5, 2.75, 3.0)  # the settings tried: the scale of the layer's own links, as its gain at the middle
CALIBRATED = ("master-ordered", "master-critical")  # the layered wirings whose setting is calibrated; the others do not run until theirs is
EVERY = 300  # ticks between readings, as stage 12's


def calibrate_part(out_root: Path, quick: bool, settings: Sequence[float] = CALIBRATION, name: str = "calibration.json") -> Dict[str, Any]:
    """The layer's loop gain in operation, in the starting cell (the reference generalist in both swimmers, the readout
    zero, so the layer changes nothing the cell does) on stage 10b's validation starts in the four worlds under the full
    harm: at each setting, the largest real part of the eigenvalues of the layer's own links times each layer neuron's
    slope, read every 300 ticks of every living cell."""
    wiring, mode = "master-critical", stage10b.mode_of("master-critical")
    kept = keeper.LAYERED[wiring]
    out: Dict[str, Any] = {"settings": {}, "every": EVERY, "quick": quick}
    t0 = time.time()
    try:
        for setting in settings:
            keeper.LAYERED[wiring] = float(setting)  # the decode reads it; restored below
            readings, by_world = [], {}
            for name, cfg, starts in stage10b.validation_worlds(wiring, quick):
                n, k = len(starts), cfg.n_wall + cfg.n_core
                rows = slice(2 * k, 2 * k + keeper.LAYER)
                w_rec = keeper.layer(cfg.n_core, float(setting))[1]
                here: List[float] = []
                pinned: List[float] = []

                def observe(t: int, s: Mapping[str, Any]) -> None:
                    if (t + 1) % (50 if quick else EVERY):
                        return
                    on = s["active"] & s["alive"]
                    if on.any():
                        o = s["controller"].output[on][:, rows]
                        here.extend(np.linalg.eigvals(w_rec[None] * (o * (1.0 - o))[:, None, :]).real.max(axis=1).tolist())
                        pinned.append(float(np.mean((o < 0.02) | (o > 0.98))))

                genome = keeper.embed(cfg, mode, stage10b.reference_genome())
                simulate(cfg, starts, {"controller": "network", "mode": mode, "genomes": np.repeat(genome[None], n, axis=0)},
                         seed=stage10b.VALIDATION_SEED, cell_ids=[NOISE_CELL_ID] * n, observe=observe)
                readings += here
                by_world[name] = {"median": float(np.median(here)), "pinned": float(np.mean(pinned))}
            g = np.asarray(readings)
            out["settings"][str(setting)] = {"median": float(np.median(g)), "q25": float(np.percentile(g, 25)), "q75": float(np.percentile(g, 75)),
                                             "readings": int(len(g)), "by_world": by_world}
            print(f"{time.time() - t0:7.0f}s setting {setting}: operating gain median {np.median(g):.3f} "
                  f"({np.percentile(g, 25):.3f} to {np.percentile(g, 75):.3f})", flush=True)
    finally:
        keeper.LAYERED[wiring] = kept
    best = min(out["settings"], key=lambda k: abs(out["settings"][k]["median"] - 1.0))
    out["closest_to_1"] = float(best)
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / name).write_text(json.dumps(out, indent=1) + "\n")
    print(f"closest to 1: setting {best} (median {out['settings'][best]['median']:.3f}); the critical layer is set at {kept}", flush=True)
    return out


# --- the runs (plan §4) -----------------------------------------------------------------------------------------------------

def seed_for(wiring: str, replicate: int) -> int:
    if wiring not in SEEDS:
        raise SystemExit(f"stage 13's wirings are {WIRINGS}")
    if not 1 <= replicate <= len(SEEDS[wiring]):
        raise SystemExit(f"stage 13 has {len(SEEDS[wiring])} runs a wiring")
    return SEEDS[wiring][replicate - 1]


def run_dir(wiring: str, replicate: int) -> Path:
    return Path("run") / f"{wiring}-{seed_for(wiring, replicate)}"


def scales(cfg, wiring: str, sigma0: float) -> np.ndarray:
    """Each gene's first step as a multiple of ``sigma0``: 1 for the swimmers and the readout (stage 10d's lesson), and
    stage 10b's ``KEEPER_STEP`` / ``sigma0`` for the master's own genes."""
    lay = keeper.layout(cfg, stage10b.mode_of(wiring))
    out = np.full(lay.length, stage10b.KEEPER_STEP / sigma0)
    for name in ("seeker", "seeker_b", "readout"):
        out[lay.blocks[name]] = 1.0
    return out


def run_phase(wiring: str, replicate: int, out_root: Path, workers: int, quick: bool, stop_after: Optional[int] = None) -> Path:
    if wiring in keeper.LAYERED and wiring not in CALIBRATED and not quick:
        raise SystemExit(f"{wiring}'s layer is not calibrated yet (plan §10)")
    mode = stage10b.mode_of(wiring)
    home = stage10b.world("home", wiring, quick)
    generations, ease = stage10b.sizes(quick)
    cma = stage10b.cma_for(quick, 0.02)
    seed = seed_for(wiring, replicate)
    out = out_root / run_dir(wiring, replicate)
    start = keeper.embed(home, mode, stage10b.reference_genome())
    sc = scales(home, wiring, cma.sigma0)
    import numba

    manifest = build_manifest(protocol="stage13/run",
                              settings={**{k: v for k, v in home.as_dict().items() if k != "seeker"},
                                        "world": "stage 8's four trained worlds under both harms, eased in", "wiring": wiring, "mode": mode,
                                        "layer": keeper.LAYER, "layer_gain": keeper.LAYERED.get(wiring), "layer_seed": keeper.LAYER_SEED,
                                        "noise_spec": str(keeper.NOISE_SPEC) if wiring == keeper.NOISY else None,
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


# --- the pilot's reading, and where the runs stand -------------------------------------------------------------------------

def _rows(path: Path) -> List[Dict[str, str]]:
    with path.open() as f:
        return list(csv.DictReader(f))


def pilot_outcome(out_root: Path, quick: bool) -> Dict[str, Any]:
    runs: Dict[str, Any] = {}
    for wiring in PILOT:
        out = out_root / run_dir(wiring, 1)
        if not (out / "champion.json").exists():
            continue
        champ = json.loads((out / "champion.json").read_text())
        by_world = {r["world"]: {"fitness": float(r["validation_fitness"]), "survival": float(r["validation_survival"])}
                    for r in _rows(out / "validation_worlds.csv") if int(r["generation"]) == champ["generation"] and int(r["rank"]) == champ["rank"]}
        held = sum(by_world[w]["survival"] >= WORKS_SURVIVAL for w in TRAINED if w in by_world)
        history = {int(r["generation"]): r for r in _rows(out / "generations.csv")}
        runs[wiring] = {"seed": seed_for(wiring, 1), "champion_generation": champ["generation"],
                        "champion": {"fitness": champ["validation_fitness"], "survival": champ["validation_survival"]}, "champion_by_world": by_world,
                        "worlds_surviving_half": held, "works": held >= WORKS_WORLDS,
                        "training": {str(g): {"best": float(history[g]["best_fitness"]), "median": float(history[g]["median_fitness"])}
                                     for g in sorted(history) if g == 1 or g % 50 == 0},
                        "seconds": float(sum(float(r["seconds"]) for r in history.values()))}
    summary = {"runs": runs, "both_work": len(runs) == len(PILOT) and all(r["works"] for r in runs.values()), "quick": quick}
    (out_root / "run").mkdir(parents=True, exist_ok=True)
    (out_root / "run" / "pilot-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for k, r in runs.items():
        print(f"{k}: champion (gen {r['champion_generation']}) {r['champion']['fitness']:.3f}, {r['champion']['survival']:.0%} surviving; "
              + "; ".join(f"{w} {v['fitness']:.3f} ({v['survival']:.0%})" for w, v in r["champion_by_world"].items())
              + f"; {'works' if r['works'] else 'DOES NOT WORK'}; {r['seconds'] / 60:.0f} min", flush=True)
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
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["calibrate", "noise-spec", "run", "pilot-read", "status"])
    parser.add_argument("--wiring", choices=list(WIRINGS))
    parser.add_argument("--replicate", type=int, nargs="+", default=[1])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--stop-after", type=int, default=None)
    parser.add_argument("--settings", type=float, nargs="+", default=None, help="calibrate: these settings, written to calibration-more.json")
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "calibrate":
        if args.settings:
            return calibrate_part(args.out, args.quick, args.settings, "calibration-more.json")
        return calibrate_part(args.out, args.quick)
    if args.part == "noise-spec":
        return noise_spec_part(args.out, args.quick)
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
