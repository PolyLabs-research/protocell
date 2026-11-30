"""Stage 9b (docs/prereg/stage9b.md): one more rule, written from how the generalists' circles climb (D89), tested once.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage9b --phase pilot
    .venv/bin/python -W error::RuntimeWarning -m experiments.stage9b --phase test
    .venv/bin/python -m experiments.stage9b --phase test --quick --out /tmp/s9b   # the smoke test: not a result

B9 was written from D75's reading, which was wrong (D84), and its best settings do not circle (D83). Part D (D89) found
what the generalists do: their paths turn more slowly while they head for the light. B12 (``protocell.sim.LoopAndLean``)
is that as a rule: it swims in loops and turns its path more slowly while the light rises. Six settings.

The pilot (seed 85, 16 starts in each trained world, a broad grid; not a result) places the test's grid by stage 9's
rule. The test is stage 9's, for this one rule: B12's grid on stage 9's choosing starts (seed 82, starts 1-50) in the
nine worlds, then B12 tuned per world and B12 general (one setting, the best over the four trained worlds) on its
reporting starts (51-150). The old bar, B9, sitting still and the nineteen generalists are read from stage 9's own table
of lives; sitting still is run again and must equal the table's. One process, a world at a time.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage8, stage9
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import simulate
from protocell.tables import write_csv
from protocell.world import Starts, sample_starts

TRAINED, WORLDS = stage9.TRAINED, stage9.WORLDS
PILOT_SEED, PILOT_STARTS = 85, 16  # the pilot's own starts: it places the grid and is not a result
TEST_SEED, BOOTSTRAP_SEED = stage9.TEST_SEED, stage9.BOOTSTRAP_SEED  # stage 9's test: the same starts and luck
KEY = 30_000  # the bootstrap keys of this stage, clear of stage 9's
RESAMPLES = stage9.RESAMPLES
FLOOR = stage9.FLOOR
LINE = stage9.LINE
KEYS = ("turn", "lean", "base", "gain", "tau", "steer")
PILOT_GRID: Dict[str, Tuple[float, ...]] = {"turn": (0.04, 0.08, 0.16), "lean": (0.0, 2.0, 8.0, 32.0), "base": (0.5, 1.0), "gain": (0.0, 15.0),
                                            "tau": (5.0, 20.0), "steer": (0.0, 30.0)}
EDGE_OUT: Dict[str, Dict[str, Optional[float]]] = {"turn": {"up": 0.32, "down": 0.02}, "lean": {"up": 128.0, "down": None},
                                                   "base": {"up": None, "down": 0.25}, "gain": {"up": 40.0, "down": None},
                                                   "tau": {"up": 80.0, "down": 2.0}, "steer": {"up": 100.0, "down": None}}
# The plan's §3: values within MARGIN of a trained world's best, the margin halved until this few settings. The cap was 100
# as planned; the pilot's rule cannot give fewer than 480, so it was lifted to that before the test ran (§9, D91).
MARGIN, MAX_SETTINGS = 0.01, 480
QUICK_GRID: Dict[str, Tuple[float, ...]] = {"turn": (0.08,), "lean": (0.0, 8.0), "base": (0.5,), "gain": (0.0,), "tau": (5.0,), "steer": (0.0,)}
STAGE9 = stage9.DEFAULT_OUT / "test"
DEFAULT_OUT = Path("docs/data/stage9b")


def settings(grid: Mapping[str, Sequence[float]]) -> List[Dict[str, float]]:
    return [dict(zip(KEYS, map(float, values))) for values in itertools.product(*(grid[k] for k in KEYS))]


def label(s: Mapping[str, float]) -> str:
    return ", ".join(f"{k} {s[k]:g}" for k in KEYS)


def run_b12(cfg: Config, starts: Starts, chosen: Sequence[Mapping[str, float]], seed: int) -> Tuple[np.ndarray, np.ndarray]:
    """Each setting on every start, in one batch: fitness and survival, ``(settings, starts)``."""
    n = len(starts)
    batch = starts.take(list(range(n)) * len(chosen))
    spec: Dict[str, Any] = {"controller": "looplean", "rest_below": cfg.rest_below, "floor": FLOOR}
    for k in KEYS:
        spec[k] = np.repeat(np.array([c[k] for c in chosen], dtype=np.float64), n)
    r = simulate(cfg, batch, spec, seed=seed, cell_ids=[NOISE_CELL_ID] * len(batch))
    return np.asarray(r.fitness, dtype=float).reshape(len(chosen), n), np.asarray(r.survived, dtype=float).reshape(len(chosen), n)


def grid_from_pilot(rows: Sequence[Mapping[str, Any]], worlds: Sequence[str] = TRAINED) -> Tuple[Dict[str, Tuple[float, ...]], float]:
    """The plan's §3 (stage 9's rule): per setting, the values whose best pilot fitness is within the margin of a trained
    world's best, and the next value out where a world's best sits at the grid's edge; the margin halved until there are
    at most MAX_SETTINGS. Returns the grid and the margin it took."""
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
    while margin > 1e-7:
        g = kept(margin)
        if len(settings(g)) <= MAX_SETTINGS:
            return g, margin
        margin /= 2.0
    raise SystemExit(f"the pilot's rule gives more than {MAX_SETTINGS} settings at any margin: the plan needs an amendment")


# --- the pilot ---------------------------------------------------------------------------------------------------------

def pilot_phase(out_root: Path, quick: bool) -> Dict[str, Any]:
    out = out_root / "pilot"
    grid = settings(QUICK_GRID if quick else PILOT_GRID)
    manifest = build_manifest(protocol="stage9b/pilot", settings={"grid": QUICK_GRID if quick else PILOT_GRID, "starts": 4 if quick else PILOT_STARTS,
                                                                  "worlds": list(TRAINED), "quick": quick}, seeds=[PILOT_SEED], extra={"out": str(out)})
    t0 = time.time()
    rows: List[Dict[str, Any]] = []
    summary: Dict[str, Any] = {"worlds": {}, "quick": quick}
    for w in TRAINED:
        cfg = stage8.world(w, quick)
        starts = sample_starts(cfg, "cave", 4 if quick else PILOT_STARTS, PILOT_SEED)
        f, s = run_b12(cfg, starts, grid, PILOT_SEED)
        still = simulate(cfg, starts, {"controller": "still"}, seed=PILOT_SEED, cell_ids=[NOISE_CELL_ID] * len(starts))
        fit, sur = f.mean(axis=1), s.mean(axis=1)
        order = np.argsort(fit)[::-1]
        profile = {k: {str(v): float(max(fit[i] for i, c in enumerate(grid) if c[k] == v)) for v in sorted({c[k] for c in grid})} for k in KEYS}
        summary["worlds"][w] = {"still": float(np.mean(still.fitness)), "profile": profile,
                                "top": [{"setting": grid[i], "fitness": float(fit[i]), "survival": float(sur[i])} for i in order[:15]]}
        for c, a, b in zip(grid, fit, sur):
            rows.append({"world": w, **c, "fitness": float(a), "survival": float(b)})
        top = summary["worlds"][w]["top"][0]
        print(f"{time.time() - t0:6.0f}s {w}: still {summary['worlds'][w]['still']:.3f}; B12's best {top['fitness']:.3f} ({top['survival']:.0%}) at {label(top['setting'])}",
              flush=True)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "grid.csv", ("world", *KEYS, "fitness", "survival"), rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    return summary


def read_pilot(path: Path) -> List[Dict[str, Any]]:
    import csv
    with path.open() as f:
        return [{k: (v if k == "world" else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]


# --- the test ----------------------------------------------------------------------------------------------------------

def test_phase(out_root: Path, quick: bool, grid_values: Optional[Mapping[str, Sequence[float]]] = None, stage9_root: Path = STAGE9) -> Dict[str, Any]:
    out = out_root / "test"
    table = stage9_root / "per_start.csv"
    if not table.exists():
        raise SystemExit(f"stage 9b's test reads stage 9's lives ({table})")
    margin: Optional[float] = None
    if grid_values is not None:
        values: Mapping[str, Sequence[float]] = grid_values
    elif quick:
        values = QUICK_GRID
    else:
        pilot = out_root / "pilot" / "grid.csv"
        if not pilot.exists():
            raise SystemExit(f"the test's grid comes from the pilot ({pilot}); run --phase pilot first")
        values, margin = grid_from_pilot(read_pilot(pilot))
    grid = settings(values)
    s9 = json.loads((stage9_root / "summary.json").read_text())["worlds"]
    resamples = 200 if quick else RESAMPLES
    select, report = stage9._windows(quick)
    manifest = build_manifest(protocol="stage9b/test", settings={"grid": {k: list(v) for k, v in values.items()}, "settings": len(grid), "margin": margin,
                                                                 "worlds": list(WORLDS), "select": list(select), "report": list(report),
                                                                 "stage9": str(stage9_root), "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[TEST_SEED, BOOTSTRAP_SEED], extra={"out": str(out)})
    t0 = time.time()

    def log(msg: str) -> None:
        print(f"{time.time() - t0:7.0f}s {msg}", flush=True)

    # the first pass: the grid on the choosing starts of every world
    chosen: Dict[str, Dict[str, np.ndarray]] = {}
    grid_rows: List[Dict[str, Any]] = []
    for w in WORLDS:
        cfg = stage8.world(w, quick)
        starts = sample_starts(cfg, "cave", report[1], TEST_SEED)
        f, s = run_b12(cfg, starts.take(np.arange(select[0] - 1, select[1])), grid, TEST_SEED)
        chosen[w] = {"fitness": f.mean(axis=1), "survival": s.mean(axis=1)}
        for i, c in enumerate(grid):
            grid_rows.append({"world": w, **c, "fitness": float(chosen[w]["fitness"][i]), "survival": float(chosen[w]["survival"][i])})
        log(f"{w}: the grid on the choosing starts, best {chosen[w]['fitness'].max():.3f}")
    own = {w: stage9.best(list(zip(chosen[w]["fitness"].tolist(), chosen[w]["survival"].tolist()))) for w in WORLDS}
    together = [(float(np.mean([chosen[w]["fitness"][i] for w in TRAINED])), float(np.mean([chosen[w]["survival"][i] for w in TRAINED]))) for i in range(len(grid))]
    general = stage9.best(together)
    # the second pass: the two chosen settings on the reporting starts, beside stage 9's lives
    worlds: Dict[str, Any] = {}
    rows: List[Dict[str, Any]] = []
    for n, w in enumerate(WORLDS):
        cfg = stage8.world(w, quick)
        starts = sample_starts(cfg, "cave", report[1], TEST_SEED).take(np.arange(report[0] - 1, report[1]))
        numbers, lives = stage9.per_start(table, w)
        if not np.array_equal(numbers, starts.index):
            raise SystemExit(f"{w}: stage 9's table is on other starts")
        still_now = np.asarray(simulate(cfg, starts, {"controller": "still"}, seed=TEST_SEED, cell_ids=[NOISE_CELL_ID] * len(starts)).fitness, dtype=float)
        still = lives["still"][0]
        if not np.allclose(still_now, still, rtol=0.0, atol=1e-11):
            raise SystemExit(f"{w}: sitting still, run again, is not stage 9's: these are not its lives")
        f, s = run_b12(cfg, starts, [grid[own[w]], grid[general]], TEST_SEED)
        old, b9 = lives["old bar"][0], lives["B9 own"][0]
        gens = sorted((k for k in lives if k.endswith("at 800")), key=lambda k: lives[k][0].mean())
        median_name = gens[len(gens) // 2]
        key = KEY + 1000 * n
        # the best rule now: the best of the old bar, B9 and B12 on the choosing starts
        on_choosing = {"old bar": s9[w]["old_bar_select"], "B9 own": s9[w]["b9_select"], "B12 own": float(chosen[w]["fitness"][own[w]])}
        bar_name = max(on_choosing, key=lambda k: on_choosing[k])
        bar = f[0] if bar_name == "B12 own" else lives[bar_name][0]
        e: Dict[str, Any] = {"b12_own": grid[own[w]], "b12_general": grid[general], "b12_select": on_choosing["B12 own"], "best_rule": bar_name,
                             "median_generalist": median_name,
                             "fitness": {"B12 own": float(f[0].mean()), "B12 general": float(f[1].mean()), "old bar": float(old.mean()), "B9 own": float(b9.mean()),
                                         "still": float(still.mean()), "median generalist": float(lives[median_name][0].mean())},
                             "survival": {"B12 own": float(s[0].mean()), "B12 general": float(s[1].mean())},
                             "b12_own_vs_old_bar": stage9.compare(f[0], old, still, key, resamples),
                             "b12_own_vs_b9": stage9.compare(f[0], b9, still, key + 2, resamples),
                             "b12_own_vs_median_generalist": stage9.compare(f[0], lives[median_name][0], still, key + 4, resamples),
                             "b12_general_vs_median_generalist": stage9.compare(f[1], lives[median_name][0], still, key + 6, resamples),
                             "generalists_vs_best_rule": {g: stage9.compare(lives[g][0], bar, still, key + 10 + 2 * i, resamples) for i, g in enumerate(gens)}}
        worlds[w] = e
        for name, (ff, ss) in (("B12 own", (f[0], s[0])), ("B12 general", (f[1], s[1]))):
            for j, start in enumerate(numbers):
                rows.append({"world": w, "cell": name, "start": int(start), "fitness": float(ff[j]), "survived": int(ss[j])})
        v = e["b12_own_vs_median_generalist"]
        log(f"{w}: B12 here {e['fitness']['B12 own']:.3f} ({e['survival']['B12 own']:.0%}; {label(grid[own[w]])}); B12 general {e['fitness']['B12 general']:.3f}; "
            f"old bar {e['fitness']['old bar']:.3f}; B9 {e['fitness']['B9 own']:.3f}; median generalist {e['fitness']['median generalist']:.3f} "
            f"(B12 closes {v['gap_share']:.2f} of its gap); the best rule here: {bar_name}")
    summary = read(worlds, quick)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_start.csv", ("world", "cell", "start", "fitness", "survived"), rows)
    write_csv(out / "grid.csv", ("world", *KEYS, "fitness", "survival"), grid_rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=float) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    for q in summary["predictions"]:
        log(f"prediction {q['number']}: {'holds' if q['holds'] else 'FAILS'}: {q['text']}")
    log(f"R2 (B12 tuned per world reaches the median generalist in all four trained worlds): {summary['R2']}")
    return summary


def read(worlds: Mapping[str, Any], quick: bool) -> Dict[str, Any]:
    """The criterion and the predictions (docs/prereg/stage9b.md §5, §6), written before the pilot and the test ran."""
    reach = {w: worlds[w]["b12_own_vs_median_generalist"]["gap_share"] for w in worlds}
    R2 = all(math.isfinite(reach[w]) and reach[w] >= LINE for w in TRAINED)
    spot, home = worlds["spot"], worlds["home"]
    beat_spot = [g for g, v in spot["generalists_vs_best_rule"].items() if v["beats"]]
    leans = [w for w in TRAINED if worlds[w]["b12_own"]["lean"] > 0.0]
    p = [
        (1, "R2 fails: B12 tuned per world falls short of 0.9 of the median generalist's gap in at least one trained world", not R2,
         {w: reach[w] for w in TRAINED}),
        (2, "under the spot B12 tuned there survives on more than half of its reporting starts", spot["survival"]["B12 own"] > 0.5, spot["survival"]["B12 own"]),
        (3, "at home B12 tuned there closes at least 0.9 of the gap from sitting still to B9", home["b12_own_vs_b9"]["gap_share"] >= LINE,
         home["b12_own_vs_b9"]),
        (4, "B12's chosen setting leans (lean above 0) in all four trained worlds", len(leans) == len(TRAINED), {w: worlds[w]["b12_own"]["lean"] for w in TRAINED}),
        (5, "under the spot every generalist still beats the best rule now (the old bar, B9 or B12)",
         len(beat_spot) == len(spot["generalists_vs_best_rule"]), {"beat": len(beat_spot), "of": len(spot["generalists_vs_best_rule"]), "best_rule": spot["best_rule"]}),
    ]
    return {"worlds": dict(worlds), "R2": R2, "reach": reach, "quick": quick,
            "predictions": [{"number": k, "text": t, "holds": bool(h), "values": v} for k, t, h, v in p]}


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--phase", choices=("pilot", "test"), required=True)
    parser.add_argument("--quick", action="store_true", help="the smoke test: short days, few starts, a tiny grid; not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--stage9", type=Path, default=STAGE9, help="stage 9's test (its table of lives and its summary)")
    args = parser.parse_args(argv)
    if args.phase == "pilot":
        return pilot_phase(args.out, args.quick)
    return test_phase(args.out, args.quick, stage9_root=args.stage9)


if __name__ == "__main__":
    main(sys.argv[1:])
