"""Stage 9 (docs/prereg/stage9.md): the rule the generalists suggest, B9, as a stronger bar.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage9 --phase pilot --workers 2
    .venv/bin/python -W error::RuntimeWarning -m experiments.stage9 --phase test --workers 2
    .venv/bin/python -W error::RuntimeWarning -m experiments.stage9 --phase home
    .venv/bin/python -m experiments.stage9 --phase test --quick --out /tmp/s9   # the smoke test: not a result

Every generalist read so far swims in circles where its body gives no direction, faster after the light rises, and
steers by its own shading where it can (D45, D61, D75, D77). B9 (``protocell.sim.CircleAndSurge``) is a simple rule that
does that, with five settings. The pilot (seed 80, 16 starts in each trained world, a broad grid; not a result) places
the test's grid. The test, on the reference at seeds 82 and 83 (fresh), in stage 8's nine worlds: the old rules over
their grids (the old bar: the best on starts 1-50); B9 over its grid, the best on starts 1-50 in each world (B9 tuned per
world) and the best over the four trained worlds' starts 1-50 together (B9 general: one setting everywhere); sitting
still; and stage 8e's nineteen generalists at 800 generations. Everything is reported on starts 51-150 with shared noise
and sky. B9's settings run as one batch and the generalists as another, each cell with its own (tested: the same life as
alone). One process per world, ``--workers`` at a time.

The home phase (§11, added after the test's result, D86): the four champions made at home only (stage 7's: 3603, 6301,
6402, 6405) on the test's reporting starts at home, against B9 tuned there, the old bar and the median generalist, whose
lives are read from the test's own table.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage4_probe as probe
from experiments import stage7, stage8, stage8e
from experiments.stage1 import bootstrap_ci
from experiments.stage4d import verdict
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import simulate
from protocell.tables import write_csv
from protocell.world import Starts, sample_starts

MODE = stage8.MODE
TRAINED, HELD = stage8.TRAINED, stage8.HELD
WORLDS = TRAINED + HELD
PILOT_SEED, PILOT_STARTS = 80, 16  # the pilot's own starts: it places the grid and is not a result
TEST_SEED, BOOTSTRAP_SEED = 82, 83  # fresh
SELECT, REPORT = stage7.SELECT, stage7.REPORT  # starts 1-50 choose, 51-150 report
RESAMPLES = 10_000
FLOOR = 0.01  # under the light in B9's trend, as the cell's own sensor has (sense_floor)
KEYS = ("alpha", "base", "gain", "tau", "steer")
PILOT_GRID: Dict[str, Tuple[float, ...]] = {"alpha": (0.0, 0.25, 0.5, 0.8), "base": (0.25, 0.5, 0.75, 1.0), "gain": (0.0, 5.0, 15.0, 40.0),
                                            "tau": (5.0, 20.0, 80.0), "steer": (0.0, 3.0, 30.0)}
# The test's grid comes from the pilot by the rule of docs/prereg/stage9.md §3: per setting, the values whose best pilot
# fitness is within MARGIN of a trained world's best, the next value out where a world's best sits at the grid's edge,
# the margin halved until there are at most MAX_SETTINGS.
MARGIN, MAX_SETTINGS = 0.01, 300
EDGE_OUT: Dict[str, Dict[str, Optional[float]]] = {"alpha": {"up": 1.2, "down": None}, "base": {"up": None, "down": 0.125},
                                                   "gain": {"up": 80.0, "down": None}, "tau": {"up": 200.0, "down": 2.0},
                                                   "steer": {"up": 100.0, "down": None}}
QUICK_GRID: Dict[str, Tuple[float, ...]] = {"alpha": (0.0, 0.5), "base": (0.5,), "gain": (0.0, 15.0), "tau": (20.0,), "steer": (3.0,)}
LINE = 0.9  # doing a bar's job: closing at least 0.9 of the gap from sitting still to it (stage 4d's verdicts)
GENERALISTS_FROM = Path("docs/data/stage8e/test/summary.json")
DEFAULT_OUT = Path("docs/data/stage9")
HOME_CHAMPIONS = {name: path for name, path in stage7.CELLS.items() if path is not None}  # the champions made at home only (stage 7's four)
HOME_KEY = 20_000  # the bootstrap keys of the home phase, clear of the test's


def settings(grid: Mapping[str, Sequence[float]]) -> List[Dict[str, float]]:
    """Every combination of the grid's values, but with no gain the memory does nothing, so only its middle value is
    kept then."""
    taus = tuple(grid["tau"])
    out: List[Dict[str, float]] = []
    for a in grid["alpha"]:
        for b in grid["base"]:
            for g in grid["gain"]:
                for t in (taus if g > 0 else (taus[len(taus) // 2],)):
                    for s in grid["steer"]:
                        out.append({"alpha": float(a), "base": float(b), "gain": float(g), "tau": float(t), "steer": float(s)})
    return out


def grid_from_pilot(rows: Sequence[Mapping[str, Any]], worlds: Sequence[str] = TRAINED) -> Tuple[Dict[str, Tuple[float, ...]], float]:
    """docs/prereg/stage9.md §3: the test's grid from the pilot's rows (world, the five settings, fitness, survival), and
    the margin it took."""
    def kept(margin: float) -> Dict[str, Tuple[float, ...]]:
        keep: Dict[str, set] = {k: set() for k in KEYS}
        for w in worlds:
            mine = [r for r in rows if r["world"] == w]
            top = max(float(r["fitness"]) for r in mine)
            winner = max(mine, key=lambda r: (float(r["fitness"]), float(r["survival"])))
            for k in KEYS:
                values = sorted({float(r[k]) for r in mine})
                for v in values:
                    if max(float(r["fitness"]) for r in mine if float(r[k]) == v) >= top - margin:
                        keep[k].add(v)
                if float(winner[k]) == values[-1] and EDGE_OUT[k]["up"] is not None:
                    keep[k].add(float(EDGE_OUT[k]["up"]))
                if float(winner[k]) == values[0] and EDGE_OUT[k]["down"] is not None:
                    keep[k].add(float(EDGE_OUT[k]["down"]))
        return {k: tuple(sorted(keep[k])) for k in KEYS}

    margin = MARGIN
    while margin > 1e-6:
        g = kept(margin)
        if len(settings(g)) <= MAX_SETTINGS:
            return g, margin
        margin /= 2.0
    raise SystemExit("the pilot's rule gives more than 300 settings at any margin: the plan needs an amendment")


def read_pilot(path: Path) -> List[Dict[str, Any]]:
    import csv
    with path.open() as f:
        return [{k: (v if k == "world" else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]


def label(s: Mapping[str, float]) -> str:
    return ", ".join(f"{k} {s[k]:g}" for k in KEYS)


def b9_spec(cfg: Config, chosen: Sequence[Mapping[str, float]], each: int) -> Dict[str, Any]:
    spec: Dict[str, Any] = {"controller": "circlesurge", "rest_below": cfg.rest_below, "floor": FLOOR}
    for k in KEYS:
        spec[k] = np.repeat(np.array([c[k] for c in chosen], dtype=np.float64), each)
    return spec


def run_b9(cfg: Config, starts: Starts, chosen: Sequence[Mapping[str, float]], seed: int) -> Tuple[np.ndarray, np.ndarray]:
    """Each setting on every start, in one batch: fitness and survival, ``(settings, starts)``."""
    n = len(starts)
    batch = starts.take(list(range(n)) * len(chosen))
    r = simulate(cfg, batch, b9_spec(cfg, chosen, n), seed=seed, cell_ids=[NOISE_CELL_ID] * len(batch))
    return np.asarray(r.fitness, dtype=float).reshape(len(chosen), n), np.asarray(r.survived, dtype=float).reshape(len(chosen), n)


def run_networks(cfg: Config, starts: Starts, genomes: Mapping[str, np.ndarray], seed: int) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    """Each genome on every start, in one batch: its fitness and survival per start."""
    names, n = list(genomes), len(starts)
    batch = starts.take(list(range(n)) * len(names))
    g = np.repeat(np.stack([np.asarray(genomes[k], dtype=np.float64) for k in names]), n, axis=0)
    r = simulate(cfg, batch, {"controller": "network", "mode": MODE, "genomes": g}, seed=seed, cell_ids=[NOISE_CELL_ID] * len(batch))
    f = np.asarray(r.fitness, dtype=float).reshape(len(names), n)
    s = np.asarray(r.survived, dtype=float).reshape(len(names), n)
    return {k: (f[i], s[i]) for i, k in enumerate(names)}


def generalists(quick: bool) -> Dict[str, np.ndarray]:
    """Stage 8e's nineteen generalists at 800 generations (in the smoke test, two of them)."""
    cells, _ = stage8e.test_cells(stage8e.DEFAULT_OUT, stage8e.EARLIER_RUNS, False)  # as stage 8e named them ("<seed> at 800")
    names = json.loads(GENERALISTS_FROM.read_text())["generalists"]
    if len(names) != 19 and not quick:
        raise SystemExit(f"stage 8e lists {len(names)} generalists, not 19")
    return {k: cells[k] for k in (names[:2] if quick else names)}


def old_rules(cfg: Config, starts: Starts, seed: int) -> Dict[Tuple[str, str], Tuple[np.ndarray, np.ndarray]]:
    """The old rules over their grids and sitting still, each on every start (stage 7's run_world)."""
    out: Dict[Tuple[str, str], Tuple[np.ndarray, np.ndarray]] = {}
    for rule, param, sensed, spec in probe.rules(cfg):
        if rule not in (*probe.SIMPLE, "B0"):
            continue
        r = simulate(sensed, starts, spec, seed=seed, cell_ids=[NOISE_CELL_ID] * len(starts))
        out[(rule, param)] = (np.asarray(r.fitness, dtype=float), np.asarray(r.survived, dtype=float))
    return out


def best(scores: Sequence[Tuple[float, float]]) -> int:
    """The best by mean fitness, then survival, as stage 7 chose a bar."""
    return max(range(len(scores)), key=lambda i: (scores[i][0], scores[i][1]))


# --- the pilot ---------------------------------------------------------------------------------------------------------

def pilot_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    w, quick = job["world"], job["quick"]
    cfg = stage8.world(w, quick)
    starts = sample_starts(cfg, "cave", 4 if quick else PILOT_STARTS, PILOT_SEED)
    grid = settings(QUICK_GRID if quick else PILOT_GRID)
    t0 = time.time()
    f, s = run_b9(cfg, starts, grid, PILOT_SEED)
    nets = run_networks(cfg, starts, job["genomes"], PILOT_SEED)
    still = simulate(cfg, starts, {"controller": "still"}, seed=PILOT_SEED, cell_ids=[NOISE_CELL_ID] * len(starts))
    return {"world": w, "settings": grid, "fitness": f.mean(axis=1).tolist(), "survival": s.mean(axis=1).tolist(),
            "generalists": {k: float(v[0].mean()) for k, v in nets.items()}, "still": float(np.mean(still.fitness)), "seconds": time.time() - t0}


def pilot_phase(out_root: Path, quick: bool, workers: int) -> Dict[str, Any]:
    out = out_root / "pilot"
    genomes = generalists(quick)
    manifest = build_manifest(protocol="stage9/pilot", settings={"grid": QUICK_GRID if quick else PILOT_GRID, "starts": 4 if quick else PILOT_STARTS,
                                                                 "worlds": list(TRAINED), "generalists": list(genomes), "quick": quick},
                              seeds=[PILOT_SEED], extra={"out": str(out)})
    t0 = time.time()
    jobs = [{"world": w, "quick": quick, "genomes": genomes} for w in TRAINED]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(pilot_job, jobs))
    rows, summary = [], {"worlds": {}, "quick": quick}
    for r in results:
        order = np.argsort(r["fitness"])[::-1]
        med = float(np.median(list(r["generalists"].values())))
        profile = {k: {str(v): max(r["fitness"][i] for i, s in enumerate(r["settings"]) if s[k] == v) for v in sorted({s[k] for s in r["settings"]})}
                   for k in KEYS}
        summary["worlds"][r["world"]] = {"still": r["still"], "generalists_median": med, "generalists": r["generalists"],
                                         "top": [{"setting": r["settings"][i], "fitness": r["fitness"][i], "survival": r["survival"][i]} for i in order[:15]],
                                         "profile": profile, "seconds": r["seconds"]}
        for s, fit, sur in zip(r["settings"], r["fitness"], r["survival"]):
            rows.append({"world": r["world"], **s, "fitness": fit, "survival": sur})
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "grid.csv", ("world", *KEYS, "fitness", "survival"), rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    for w, v in summary["worlds"].items():
        top = v["top"][0]
        print(f"{w}: still {v['still']:.3f}; generalists' median {v['generalists_median']:.3f}; B9's best {top['fitness']:.3f} "
              f"({top['survival']:.0%}) at {label(top['setting'])}", flush=True)
    return summary


# --- the test ----------------------------------------------------------------------------------------------------------

def _windows(quick: bool) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    return ((1, 4), (5, 8)) if quick else (SELECT, REPORT)


def first_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world's first pass: the old rules on every start, B9's grid on the choosing starts, the generalists on the
    reporting starts."""
    w, quick, grid = job["world"], job["quick"], job["grid"]
    cfg = stage8.world(w, quick)
    select, report = _windows(quick)
    starts = sample_starts(cfg, "cave", report[1], TEST_SEED)
    sel = np.arange(select[0] - 1, select[1])
    rep = np.arange(report[0] - 1, report[1])
    t0 = time.time()
    rules = old_rules(cfg, starts, TEST_SEED)
    f, s = run_b9(cfg, starts.take(sel), grid, TEST_SEED)
    nets = run_networks(cfg, starts.take(rep), job["genomes"], TEST_SEED)
    return {"world": w, "seconds": time.time() - t0,
            "rules": {f"{k[0]} ({k[1]})": {"fitness": v[0].tolist(), "survived": v[1].tolist()} for k, v in rules.items()},
            "grid": {"fitness": f.mean(axis=1).tolist(), "survival": s.mean(axis=1).tolist()},
            "networks": {k: {"fitness": v[0].tolist(), "survived": v[1].tolist()} for k, v in nets.items()}}


def second_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world's second pass: B9 tuned for this world and B9 general on the reporting starts."""
    w, quick = job["world"], job["quick"]
    cfg = stage8.world(w, quick)
    _, report = _windows(quick)
    starts = sample_starts(cfg, "cave", report[1], TEST_SEED).take(np.arange(report[0] - 1, report[1]))
    f, s = run_b9(cfg, starts, [job["own"], job["general"]], TEST_SEED)
    return {"world": w, "own": {"fitness": f[0].tolist(), "survived": s[0].tolist()}, "general": {"fitness": f[1].tolist(), "survived": s[1].tolist()}}


def compare(cell: np.ndarray, bar: np.ndarray, still: np.ndarray, key: int, resamples: int) -> Dict[str, Any]:
    """A cell against a bar on the same starts: its fitness less the bar's with a 95% interval, and the share of the
    gap from sitting still to the bar that it closes, with its interval (stage 7's measures)."""
    d, lo, hi = bootstrap_ci(cell - bar, key, resamples, seed=BOOTSTRAP_SEED)
    room = float(bar.mean() - still.mean())
    share = stage7.gap_share(cell, bar, still, resamples, key + 1, BOOTSTRAP_SEED) if room > 0.02 else (math.nan, math.nan, math.nan)
    return {"less_bar": d, "low": lo, "high": hi, "beats": lo > 0.0, "gap_share": share[0], "gap_low": share[1], "gap_high": share[2],
            "verdict": verdict(share[0]) if math.isfinite(share[0]) else "no gap to close"}


def test_phase(out_root: Path, quick: bool, workers: int, grid_values: Optional[Mapping[str, Sequence[float]]] = None) -> Dict[str, Any]:
    out = out_root / "test"
    margin: Optional[float] = None
    if grid_values is not None:
        values = grid_values
    elif quick:
        values = QUICK_GRID
    else:
        pilot = out_root / "pilot" / "grid.csv"
        if not pilot.exists():
            raise SystemExit(f"the test's grid comes from the pilot ({pilot}); run --phase pilot first")
        values, margin = grid_from_pilot(read_pilot(pilot))
    grid = settings(values)
    genomes = generalists(quick)
    resamples = 200 if quick else RESAMPLES
    manifest = build_manifest(protocol="stage9/test", settings={"grid": {k: list(v) for k, v in values.items()}, "settings": len(grid), "margin": margin,
                                                                "worlds": list(WORLDS), "trained": list(TRAINED), "generalists": list(genomes),
                                                                "select": list(_windows(quick)[0]), "report": list(_windows(quick)[1]),
                                                                "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[TEST_SEED, BOOTSTRAP_SEED], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:7.0f}s {msg}", flush=True)

    with ProcessPoolExecutor(max_workers=workers) as pool:
        first = {r["world"]: r for r in pool.map(first_job, [{"world": w, "quick": quick, "grid": grid, "genomes": genomes} for w in WORLDS])}
        log("first pass done: " + ", ".join(f"{w} {first[w]['seconds']:.0f}s" for w in WORLDS))
        own = {w: best(list(zip(first[w]["grid"]["fitness"], first[w]["grid"]["survival"]))) for w in WORLDS}
        together = [(float(np.mean([first[w]["grid"]["fitness"][i] for w in TRAINED])), float(np.mean([first[w]["grid"]["survival"][i] for w in TRAINED])))
                    for i in range(len(grid))]
        general = best(together)
        second = {r["world"]: r for r in pool.map(second_job, [{"world": w, "quick": quick, "own": grid[own[w]], "general": grid[general]} for w in WORLDS])}
    select, report = _windows(quick)
    sel, rep = np.arange(select[0] - 1, select[1]), np.arange(report[0] - 1, report[1])
    worlds: Dict[str, Any] = {}
    rows: List[Dict[str, Any]] = []
    grid_rows: List[Dict[str, Any]] = []
    rule_rows: List[Dict[str, Any]] = []
    key = 0
    for w in WORLDS:
        F = first[w]
        rules = {k: (np.asarray(v["fitness"]), np.asarray(v["survived"])) for k, v in F["rules"].items()}
        still_f, still_s = rules["B0 (-)"]
        simple = {k: v for k, v in rules.items() if k.split(" ")[0] in probe.SIMPLE}
        bar_name = max(simple, key=lambda k: (simple[k][0][sel].mean(), simple[k][1][sel].mean()))
        bar_f, bar_s = simple[bar_name]
        cells: Dict[str, Tuple[np.ndarray, np.ndarray]] = {
            "still": (still_f[rep], still_s[rep]), "old bar": (bar_f[rep], bar_s[rep]),
            "B9 own": (np.asarray(second[w]["own"]["fitness"]), np.asarray(second[w]["own"]["survived"])),
            "B9 general": (np.asarray(second[w]["general"]["fitness"]), np.asarray(second[w]["general"]["survived"]))}
        cells.update({k: (np.asarray(v["fitness"]), np.asarray(v["survived"])) for k, v in F["networks"].items()})
        gens = list(F["networks"])
        ranked = sorted(gens, key=lambda k: cells[k][0].mean())
        median_name = ranked[len(ranked) // 2]
        # the new bar: the better of the old bar and B9 tuned here, on the choosing starts
        b9_select = (F["grid"]["fitness"][own[w]], F["grid"]["survival"][own[w]])
        new_is_b9 = b9_select > (float(bar_f[sel].mean()), float(bar_s[sel].mean()))
        new_name = "B9 own" if new_is_b9 else "old bar"
        new_f = cells[new_name][0]
        entry: Dict[str, Any] = {"old_bar": bar_name, "old_bar_select": float(bar_f[sel].mean()), "b9_select": b9_select[0], "new_bar": new_name,
                                 "b9_own": grid[own[w]], "b9_general": grid[general], "median_generalist": median_name,
                                 "fitness": {k: float(v[0].mean()) for k, v in cells.items()}, "survival": {k: float(v[1].mean()) for k, v in cells.items()}}
        entry["b9_own_vs_old_bar"] = compare(cells["B9 own"][0], bar_f[rep], still_f[rep], key, resamples)
        entry["b9_general_vs_old_bar"] = compare(cells["B9 general"][0], bar_f[rep], still_f[rep], key + 2, resamples)
        entry["b9_own_vs_median_generalist"] = compare(cells["B9 own"][0], cells[median_name][0], still_f[rep], key + 4, resamples)
        entry["b9_general_vs_median_generalist"] = compare(cells["B9 general"][0], cells[median_name][0], still_f[rep], key + 6, resamples)
        entry["generalists_vs_new_bar"] = {g: compare(cells[g][0], new_f, still_f[rep], key + 8 + 2 * i, resamples) for i, g in enumerate(gens)}
        entry["generalists_vs_old_bar"] = {g: compare(cells[g][0], bar_f[rep], still_f[rep], key + 100 + 2 * i, resamples) for i, g in enumerate(gens)}
        key += 1000
        worlds[w] = entry
        for name, (f, s) in cells.items():
            for j, start in enumerate(rep + 1):
                rows.append({"world": w, "cell": name, "start": int(start), "fitness": float(f[j]), "survived": int(s[j])})
        for i, s in enumerate(grid):
            grid_rows.append({"world": w, **s, "fitness": F["grid"]["fitness"][i], "survival": F["grid"]["survival"][i]})
        for name, (f, s) in rules.items():
            rule_rows.append({"world": w, "rule": name, "select_fitness": float(f[sel].mean()), "report_fitness": float(f[rep].mean()),
                              "select_survival": float(s[sel].mean()), "report_survival": float(s[rep].mean())})
        e = entry
        log(f"{w}: old bar {bar_name} {e['fitness']['old bar']:.3f}; B9 here {e['fitness']['B9 own']:.3f} ({label(grid[own[w]])}); "
            f"B9 general {e['fitness']['B9 general']:.3f}; median generalist {median_name} {e['fitness'][median_name]:.3f}; still {e['fitness']['still']:.3f}")
    summary = read(worlds, gens, grid[general], quick)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_start.csv", ("world", "cell", "start", "fitness", "survived"), rows)
    write_csv(out / "grid.csv", ("world", *KEYS, "fitness", "survival"), grid_rows)
    write_csv(out / "rules.csv", ("world", "rule", "select_fitness", "report_fitness", "select_survival", "report_survival"), rule_rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=float) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    for q in summary["predictions"]:
        log(f"prediction {q['number']}: {'holds' if q['holds'] else 'FAILS'}: {q['text']}")
    log(f"R (B9 tuned per world reaches the median generalist in all four trained worlds): {summary['R']}")
    return summary


def read(worlds: Mapping[str, Any], gens: Sequence[str], general: Mapping[str, float], quick: bool) -> Dict[str, Any]:
    """The criterion and what is reported (docs/prereg/stage9.md §5, §6)."""
    reach = {w: worlds[w]["b9_own_vs_median_generalist"]["gap_share"] for w in WORLDS}
    R = all(math.isfinite(reach[w]) and reach[w] >= LINE for w in TRAINED)
    beats_old = [w for w in WORLDS if worlds[w]["b9_own_vs_old_bar"]["beats"]]
    still_generalists = [g for g in gens if all(worlds[w]["generalists_vs_new_bar"][g]["gap_share"] >= LINE for w in TRAINED)]
    general_job = [w for w in TRAINED if worlds[w]["b9_general_vs_old_bar"]["gap_share"] >= LINE]
    summary: Dict[str, Any] = {"worlds": worlds, "R": R, "reach": reach, "b9_beats_old_bar_in": beats_old,
                               "generalists_against_new_bar": still_generalists, "b9_general": dict(general),
                               "b9_general_does_old_bar_job_in": general_job, "quick": quick}
    summary["predictions"] = predictions(summary, worlds, gens)
    return summary


def predictions(summary: Mapping[str, Any], worlds: Mapping[str, Any], gens: Sequence[str]) -> List[Dict[str, Any]]:
    """The predictions of docs/prereg/stage9.md §6, written with the plan, before the pilot and the test ran."""
    home = worlds["home"]
    p = [
        (1, "R fails: B9 tuned per world falls short of 0.9 of the median generalist's gap in at least one trained world", not summary["R"],
         {w: summary["reach"][w] for w in TRAINED}),
        (2, "B9 tuned per world beats the old bar at home", bool(home["b9_own_vs_old_bar"]["beats"]), home["b9_own_vs_old_bar"]),
        (3, "B9 tuned per world beats the old bar in at least 5 of the 9 worlds", len(summary["b9_beats_old_bar_in"]) >= 5, summary["b9_beats_old_bar_in"]),
        (4, "against the new bar, at least 10 of the 19 generalists still do the bar's job in all four trained worlds",
         len(summary["generalists_against_new_bar"]) >= 10, summary["generalists_against_new_bar"]),
        (5, "B9 general does the old bar's job in all four trained worlds", len(summary["b9_general_does_old_bar_job_in"]) == len(TRAINED),
         summary["b9_general_does_old_bar_job_in"]),
        (6, "B9's chosen setting at home circles: its alpha is above 0", home["b9_own"]["alpha"] > 0.0, home["b9_own"]),
    ]
    return [{"number": k, "text": t, "holds": bool(h), "values": v} for k, t, h, v in p]


# --- the home phase: the champions made at home, against B9 there ---------------------------------------------------------

def per_start(path: Path, world: str) -> Tuple[np.ndarray, Dict[str, Tuple[np.ndarray, np.ndarray]]]:
    """The test's reporting starts in one world: the starts' numbers, and each cell's fitness and survival in that order."""
    import csv
    by_cell: Dict[str, List[Tuple[int, float, float]]] = {}
    with path.open() as f:
        for r in csv.DictReader(f):
            if r["world"] == world:
                by_cell.setdefault(r["cell"], []).append((int(r["start"]), float(r["fitness"]), float(r["survived"])))
    if not by_cell:
        raise SystemExit(f"{path} has no rows for {world}")
    numbers = None
    out: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    for cell, rows in by_cell.items():
        rows.sort()
        mine = np.array([r[0] for r in rows])
        if numbers is None:
            numbers = mine
        elif not np.array_equal(numbers, mine):
            raise SystemExit(f"{path}: {cell} is on other starts")
        out[cell] = (np.array([r[1] for r in rows]), np.array([r[2] for r in rows]))
    assert numbers is not None
    return numbers, out


def home_phase(out_root: Path, quick: bool) -> Dict[str, Any]:
    """docs/prereg/stage9.md §11: the champions made at home, on the test's reporting starts at home, against B9."""
    out = out_root / "home"
    table = out_root / "test" / "per_start.csv"
    if not table.exists():
        raise SystemExit(f"the home phase reads the test's lives ({table}); run --phase test first")
    cfg = stage8.world("home", quick)
    _, report = _windows(quick)
    starts = sample_starts(cfg, "cave", report[1], TEST_SEED).take(np.arange(report[0] - 1, report[1]))
    numbers, test = per_start(table, "home")
    if not np.array_equal(numbers, starts.index):
        raise SystemExit("the test's table is on other starts than the home phase's")
    resamples = 200 if quick else RESAMPLES
    manifest = build_manifest(protocol="stage9/home", settings={"champions": {k: str(v) for k, v in HOME_CHAMPIONS.items()}, "world": "home",
                                                                "report": list(report), "test_table": str(table),
                                                                "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[TEST_SEED, BOOTSTRAP_SEED], extra={"out": str(out)})
    t0 = time.time()
    # the same lives as the test's: sitting still, run again here, is the test's to the table's last digit
    still_now = np.asarray(simulate(cfg, starts, {"controller": "still"}, seed=TEST_SEED, cell_ids=[NOISE_CELL_ID] * len(starts)).fitness, dtype=float)
    still = test["still"][0]
    if not np.allclose(still_now, still, rtol=0.0, atol=1e-11):
        raise SystemExit("sitting still, run again, is not the test's: the home phase is not on the test's lives")
    nets = run_networks(cfg, starts, {k: np.load(v).reshape(-1) for k, v in HOME_CHAMPIONS.items()}, TEST_SEED)
    b9, old = test["B9 own"][0], test["old bar"][0]
    gens = sorted((k for k in test if k.endswith("at 800")), key=lambda k: test[k][0].mean())
    median_name = gens[len(gens) // 2]
    median = test[median_name][0]
    cells: Dict[str, Any] = {}
    rows: List[Dict[str, Any]] = []
    for i, (name, (f, s)) in enumerate(nets.items()):
        key = HOME_KEY + 10 * i
        cells[name] = {"fitness": float(f.mean()), "survival": float(s.mean()),
                       "vs_b9": compare(f, b9, still, key, resamples), "vs_old_bar": compare(f, old, still, key + 2, resamples),
                       "vs_median_generalist": compare(f, median, still, key + 4, resamples)}
        for j, start in enumerate(numbers):
            rows.append({"world": "home", "cell": name, "start": int(start), "fitness": float(f[j]), "survived": int(s[j])})
    summary: Dict[str, Any] = {"cells": cells, "b9": float(b9.mean()), "old_bar": float(old.mean()), "still": float(still.mean()),
                               "median_generalist": {"name": median_name, "fitness": float(median.mean())},
                               "best_generalist": {"name": gens[-1], "fitness": float(test[gens[-1]][0].mean())}, "quick": quick}
    summary["predictions"] = home_predictions(cells)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_start.csv", ("world", "cell", "start", "fitness", "survived"), rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=float) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    print(f"at home: B9 {summary['b9']:.3f}; the old bar {summary['old_bar']:.3f}; the median generalist {median.mean():.3f}; still {still.mean():.3f}", flush=True)
    for name, c in cells.items():
        v = c["vs_b9"]
        print(f"  {name}: {c['fitness']:.3f} ({c['survival']:.0%}); less B9 {v['less_bar']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]"
              f"{' beats B9' if v['beats'] else ''}", flush=True)
    for q in summary["predictions"]:
        print(f"prediction {q['number']}: {'holds' if q['holds'] else 'FAILS'}: {q['text']}", flush=True)
    return summary


def home_predictions(cells: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The predictions of docs/prereg/stage9.md §11, written before the home phase ran."""
    v = cells["champion6402"]["vs_b9"]
    others = [k for k in cells if k != "champion6402"]
    p = [
        (1, "champion 6402 beats B9 at home (the interval of its fitness less B9's is above 0)", bool(v["beats"]), v),
        (2, "its lead over B9 is under 0.02", v["less_bar"] < 0.02, v["less_bar"]),
        (3, "none of the other three home champions beats B9", not any(cells[k]["vs_b9"]["beats"] for k in others),
         {k: cells[k]["vs_b9"]["less_bar"] for k in others}),
    ]
    return [{"number": k, "text": t, "holds": bool(h), "values": val} for k, t, h, val in p]


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--phase", choices=("pilot", "test", "home"), required=True)
    parser.add_argument("--workers", type=int, default=1, help="worlds at a time, one process each")
    parser.add_argument("--quick", action="store_true", help="the smoke test: short days, few starts, a tiny grid; not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.phase == "pilot":
        return pilot_phase(args.out, args.quick, args.workers)
    if args.phase == "home":
        return home_phase(args.out, args.quick)
    return test_phase(args.out, args.quick, args.workers)


if __name__ == "__main__":
    main(sys.argv[1:])
