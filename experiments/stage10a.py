"""Stage 10a (docs/prereg/stage10a.md): a world in which managing light depends on the cell's own state.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage10a --part economy
    .venv/bin/python -W error::RuntimeWarning -m experiments.stage10a --part probe --workers 1
    .venv/bin/python -m experiments.stage10a --part probe --quick --out /tmp/s10a   # the smoke test: not a result

The second system is to sense the cell's own state, its reserve and its damage, and act through the first (D85, D86). It
has a job only in a world where the right light depends on that state. Two kinds of harm are set side by side: the
cave's (light above a threshold harms) and overflow (light a full cell cannot store harms it).

Part "economy" (exact, seconds): the cell reduced to its reserve and its damage, free to sit in any light up to the
brightest on offer. For each kind of harm, in each economy: the best any policy could do knowing the reserve, the damage
and the hour (dynamic programming), beside sitting in the brightest light (what today's generalists do), the best light
level held (the best a light-only rule could do there) and the best two-level rule by the body.

Part "probe" (the reference simulator; seed 86, 16 starts to choose on and 16 to report on, in the four trained worlds,
under each kind of harm and under both together): sitting still; stage 8e's nineteen generalists; B9 at stage 9's setting; B10 (a light level
held) over a grid; and B11 (the level chosen by the body) over a grid, with B10's best motor settings. One process per
world and kind of harm, ``--workers`` at a time.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage8, stage9
from protocell.config import Config
from protocell.energy import start_reserve
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import BURNT, STARVED, simulate
from protocell.tables import write_csv
from protocell.world import Starts, daylight, sample_starts

TRAINED = stage8.TRAINED
SEED = 86  # fresh
SELECT, REPORT = (1, 16), (17, 32)
THRESHOLD = 4.0  # the cave's: light above this harms
KILL_MINUTES, OVERFLOW_MINUTES = 60.0, 20.0  # at the mouth at noon: the threshold's harm kills in an hour; overflow's in twenty minutes
FLOOR = stage9.FLOOR
B9_FROM = Path("docs/data/stage9/test/summary.json")
DEFAULT_OUT = Path("docs/data/stage10a")
NEEDED = 0.05  # the body is needed where the best body rule beats the best light-only rule by at least this
KINDS = ("threshold", "overflow", "both")  # the kinds of harm the probe sets side by side


def harms(cfg: Config) -> Dict[str, Dict[str, float]]:
    """The kinds of harm, as changes to a world's configuration. The constants are the cell's, set once from home's
    economy: the threshold's harm kills a translucent cell at the mouth at noon in an hour; overflow kills a full one
    resting there in twenty minutes."""
    home = stage8.world("home")
    rate = 1.0 / (KILL_MINUTES * 60.0 * (home.mouth_light - THRESHOLD))
    brim = home.eta * home.mouth_light / (1.0 + home.mouth_light) - home.c0  # what a full resting cell cannot store there, a tick
    spill = 1.0 / (OVERFLOW_MINUTES * 60.0 * brim)
    return {"threshold": {"damage_threshold": THRESHOLD, "damage_rate": rate},
            "overflow": {"overflow_harm": spill},
            "both": {"damage_threshold": THRESHOLD, "damage_rate": rate, "overflow_harm": spill}}


def world(name: str, harm: str, quick: bool = False) -> Config:
    cfg = stage8.world(name, quick)
    return cfg if harm == "none" else cfg.but(**harms(cfg)[harm])


# --- part "economy": the cell reduced to its reserve and its damage --------------------------------------------------------

STEP = 60  # ticks a step
NE, ND = 81, 61  # the grid over the reserve and the damage
LEVELS = np.concatenate([[0.0], np.geomspace(0.05, 10.0, 36)])  # the light levels a policy may choose

TWO_LEVEL = {"high": (1.0, 2.0, 4.0, 6.0, 10.0), "low": (0.0, 0.45, 1.0, 2.0, 4.0), "hurt": (0.2, 0.5, 0.8), "full": (0.9, 0.999)}


def phases(cfg: Config) -> np.ndarray:
    """The starts' phases: every half hour of the day (in the smoke test's short day, every step)."""
    return np.arange(0, cfg.day_ticks, STEP * max(1, cfg.day_ticks // STEP // 48))


def _offer(cfg: Config) -> np.ndarray:
    """The brightest light on offer at each step of two days (at the mouth, or on the spot)."""
    mid = np.arange(2 * cfg.day_ticks // STEP) * STEP + STEP / 2.0
    return cfg.mouth_light * daylight(cfg, mid)


def _step(cfg: Config, E: np.ndarray, D: np.ndarray, light: Any) -> Tuple[np.ndarray, np.ndarray]:
    """One step of a resting translucent cell in an even light: the simulator's laws, a step at a time."""
    raw = E + STEP * (cfg.eta * light / (1.0 + light) - cfg.c0)
    harm = STEP * cfg.damage_rate * np.maximum(0.0, light - cfg.damage_threshold) + cfg.overflow_harm * np.maximum(0.0, raw - 1.0)
    return np.minimum(1.0, raw), np.maximum(0.0, D + harm - STEP * cfg.damage_repair * D)


def _interp(V: np.ndarray, e: np.ndarray, d: np.ndarray) -> np.ndarray:
    x, y = np.clip(e, 0.0, 1.0) * (NE - 1), np.clip(d, 0.0, 1.0) * (ND - 1)
    i, j = np.minimum(x.astype(np.intp), NE - 2), np.minimum(y.astype(np.intp), ND - 2)
    fx, fy = x - i, y - j
    return V[i, j] * (1 - fx) * (1 - fy) + V[i + 1, j] * fx * (1 - fy) + V[i, j + 1] * (1 - fx) * fy + V[i + 1, j + 1] * fx * fy


def ceiling(cfg: Config) -> Dict[str, Any]:
    """The best any policy could do, knowing the reserve, the damage and the hour: backward over the clock on the grid.
    Returns the mean fitness over the phases and the light chosen at noon of the second day, by reserve and damage."""
    offer = _offer(cfg)
    EE, DD = np.meshgrid(np.linspace(0.0, 1.0, NE), np.linspace(0.0, 1.0, ND), indexing="ij")
    V = np.zeros((NE, ND))
    unhurt = np.zeros((len(offer), NE))
    noon = (cfg.day_ticks + cfg.day_ticks // 4) // STEP
    at_noon = np.zeros((NE, ND))
    for s in range(len(offer) - 1, -1, -1):
        best, arg = np.full((NE, ND), -np.inf), np.zeros((NE, ND))
        for light in LEVELS[LEVELS <= offer[s] + 1e-12]:
            E1, D1 = _step(cfg, EE, DD, light)
            q = np.where((E1 <= 0.0) | (D1 >= 1.0), 0.0, STEP * E1 + _interp(V, E1, D1))
            better = q > best + 1e-12
            best, arg = np.where(better, q, best), np.where(better, light, arg)
        best[0, :], best[:, -1] = 0.0, 0.0
        V = best
        unhurt[s] = V[:, 0]
        if s == noon:
            at_noon = arg
    grid = np.linspace(0.0, 1.0, NE)
    fit = [np.interp(float(start_reserve(cfg, np.array([ph]))[0]), grid, unhurt[ph // STEP]) / (2 * cfg.day_ticks - ph) for ph in phases(cfg)]
    pick = lambda e, d: float(at_noon[int(round(e * (NE - 1))), int(round(d * (ND - 1)))])  # noqa: E731
    return {"fitness": float(np.mean(fit)), "noon": {f"E {e}": {f"D {d}": pick(e, d) for d in (0.0, 0.5, 0.9)} for e in (0.2, 0.8, 1.0)}}


def follow(cfg: Config, policy: Callable[[np.ndarray, np.ndarray, float], np.ndarray]) -> Tuple[float, float]:
    """A policy forward from every phase at once: mean fitness and survival over the phases."""
    offer = _offer(cfg)
    ph = phases(cfg).astype(np.float64)
    E = start_reserve(cfg, phases(cfg)).astype(np.float64)
    D, total, alive = np.zeros_like(E), np.zeros_like(E), np.ones(E.shape, dtype=bool)
    for s in range(len(offer)):
        on = alive & (s * STEP >= ph)
        E1, D1 = _step(cfg, E, D, np.minimum(offer[s], np.maximum(0.0, policy(E, D, offer[s]))))
        dead = on & ((E1 <= 0.0) | (D1 >= 1.0))
        E, D = np.where(on, E1, E), np.where(on, D1, D)
        alive &= ~dead
        total += np.where(on & ~dead, STEP * E, 0.0)
    return float(np.mean(total / (2 * cfg.day_ticks - ph))), float(np.mean(alive))


def economy(cfg: Config) -> Dict[str, Any]:
    """One world's economy under its harm: the ceiling, and the three policies that know less."""
    top = ceiling(cfg)
    bright = follow(cfg, lambda E, D, L: np.full_like(E, L))
    held = max(((follow(cfg, lambda E, D, L, I=I: np.full_like(E, I)), float(I)) for I in LEVELS[1:]), key=lambda r: r[0][0])
    two = None
    for high, low, hurt, full in itertools.product(*(TWO_LEVEL[k] for k in ("high", "low", "hurt", "full"))):
        if low >= high:
            continue
        r = follow(cfg, lambda E, D, L, high=high, low=low, hurt=hurt, full=full: np.where((D > hurt) | (E >= full), low, high))
        if two is None or r[0] > two[0][0]:
            two = (r, {"high": high, "low": low, "hurt": hurt, "full": full})
    assert two is not None
    return {"ceiling": top["fitness"], "noon": top["noon"], "brightest": {"fitness": bright[0], "survival": bright[1]},
            "level_held": {"fitness": held[0][0], "survival": held[0][1], "level": held[1]},
            "two_levels": {"fitness": two[0][0], "survival": two[0][1], **two[1]},
            "body_needed": top["fitness"] - held[0][0], "room_over_two_levels": top["fitness"] - two[0][0]}


def economy_part(out_root: Path) -> Dict[str, Any]:
    out = out_root / "economy"
    manifest = build_manifest(protocol="stage10a/economy", settings={"step": STEP, "grid": [NE, ND], "levels": LEVELS.tolist(), "phases": int(len(phases(stage8.world("home")))),
                                                                    "two_level": {k: list(v) for k, v in TWO_LEVEL.items()},
                                                                    "harms": harms(stage8.world("home"))}, seeds=[], extra={"out": str(out)})
    t0 = time.time()
    result: Dict[str, Any] = {}
    rows: List[Dict[str, Any]] = []
    for name in ("home", "spot"):  # the two economies: home's gain (flicker and shaded share it) and the spot's tighter one
        result[name] = {}
        for harm in ("none", "threshold", "overflow", "both"):
            e = economy(world(name, harm))
            result[name][harm] = e
            rows.append({"economy": name, "harm": harm, "ceiling": e["ceiling"], "brightest": e["brightest"]["fitness"], "brightest_survival": e["brightest"]["survival"],
                         "level_held": e["level_held"]["fitness"], "level": e["level_held"]["level"], "two_levels": e["two_levels"]["fitness"],
                         "body_needed": e["body_needed"], "room_over_two_levels": e["room_over_two_levels"]})
            print(f"{time.time() - t0:5.0f}s {name}, {harm}: ceiling {e['ceiling']:.3f}; brightest {e['brightest']['fitness']:.3f} ({e['brightest']['survival']:.0%}); "
                  f"level held {e['level_held']['fitness']:.3f} (at {e['level_held']['level']:.2f}); two levels by the body {e['two_levels']['fitness']:.3f}", flush=True)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "economy.csv", tuple(rows[0]), rows)
    (out / "summary.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    return result


# --- part "probe": the reference simulator --------------------------------------------------------------------------------

MOTOR_KEYS = ("base", "gain", "tau", "steer")
B10_GRID: Dict[str, Tuple[float, ...]] = {"target": (0.3, 0.6, 1.0, 1.5, 2.5, 4.0, 7.0), "gain": (40.0, 80.0), "tau": (5.0, 20.0), "base": (0.25, 0.5),
                                          "steer": (0.0, 3.0)}
B10_STEER_SHADED = (30.0, 100.0)  # where the body shades itself, stage 9's rule steered hard
B11_GRID: Dict[str, Tuple[float, ...]] = {"target": (4.0, 8.0, math.inf), "low": (0.3, 0.6, 1.0), "full": (0.9, 0.98), "band": (0.02, 0.1),
                                          "hurt": (0.3, 0.7)}
QUICK_B10 = {"target": (1.0, 4.0), "gain": (40.0,), "tau": (20.0,), "base": (0.5,), "steer": (0.0,)}
QUICK_B11 = {"target": (8.0,), "low": (0.6,), "full": (0.9, 0.98), "band": (0.1,), "hurt": (0.5,)}


def combos(grid: Mapping[str, Sequence[float]]) -> List[Dict[str, float]]:
    keys = list(grid)
    return [dict(zip(keys, map(float, values))) for values in itertools.product(*(grid[k] for k in keys))]


def run_rule(cfg: Config, starts: Starts, kind: str, chosen: Sequence[Mapping[str, float]]) -> Dict[str, np.ndarray]:
    """Each setting of a rule on every start, in one batch: fitness, survival and the cause of death, ``(settings, starts)``."""
    n = len(starts)
    batch = starts.take(list(range(n)) * len(chosen))
    spec: Dict[str, Any] = {"controller": kind, "rest_below": cfg.rest_below, "floor": FLOOR, "alpha": 0.0}
    for k in chosen[0]:
        spec[k] = np.repeat(np.array([c[k] for c in chosen], dtype=np.float64), n)
    r = simulate(cfg, batch, spec, seed=SEED, cell_ids=[NOISE_CELL_ID] * len(batch))
    shape = (len(chosen), n)
    return {"fitness": np.asarray(r.fitness, dtype=float).reshape(shape), "survived": np.asarray(r.survived, dtype=float).reshape(shape),
            "cause": np.asarray(r.death_cause).reshape(shape)}


def run_networks(cfg: Config, starts: Starts, genomes: Mapping[str, np.ndarray]) -> Dict[str, np.ndarray]:
    names, n = list(genomes), len(starts)
    batch = starts.take(list(range(n)) * len(names))
    g = np.repeat(np.stack([np.asarray(genomes[k], dtype=np.float64) for k in names]), n, axis=0)
    r = simulate(cfg, batch, {"controller": "network", "mode": stage8.MODE, "genomes": g}, seed=SEED, cell_ids=[NOISE_CELL_ID] * len(batch))
    shape = (len(names), n)
    return {"fitness": np.asarray(r.fitness, dtype=float).reshape(shape), "survived": np.asarray(r.survived, dtype=float).reshape(shape),
            "cause": np.asarray(r.death_cause).reshape(shape)}


def _best(f: np.ndarray, s: np.ndarray) -> int:
    return max(range(f.shape[0]), key=lambda i: (f[i].mean(), s[i].mean()))


def _told(r: Mapping[str, np.ndarray], i: int) -> Dict[str, float]:
    cause = r["cause"][i]
    return {"fitness": float(r["fitness"][i].mean()), "survival": float(r["survived"][i].mean()), "burnt": float((cause == BURNT).mean()),
            "starved": float((cause == STARVED).mean())}


def probe_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world under one kind of harm: every cell and rule."""
    name, harm, quick = job["world"], job["harm"], job["quick"]
    cfg = world(name, harm, quick)
    select, report = ((1, 3), (4, 6)) if quick else (SELECT, REPORT)
    starts = sample_starts(cfg, "cave", report[1], SEED)
    sel, rep = starts.take(np.arange(select[0] - 1, select[1])), starts.take(np.arange(report[0] - 1, report[1]))
    t0 = time.time()
    out: Dict[str, Any] = {"world": name, "harm": harm}
    still = simulate(cfg, rep, {"controller": "still"}, seed=SEED, cell_ids=[NOISE_CELL_ID] * len(rep))
    out["still"] = {"fitness": float(np.mean(still.fitness)), "survival": float(np.mean(still.survived))}
    nets = run_networks(cfg, rep, job["genomes"])
    order = np.argsort(nets["fitness"].mean(axis=1))
    out["generalists"] = {"median": _told(nets, int(order[len(order) // 2])), "best": _told(nets, int(order[-1])),
                          "survival_of_all": float(nets["survived"].mean()), "burnt_of_all": float((nets["cause"] == BURNT).mean()),
                          "starved_of_all": float((nets["cause"] == STARVED).mean())}
    b9 = dict(job["b9"])
    b9_alpha = b9.pop("alpha")
    r9 = simulate(cfg, rep, {"controller": "circlesurge", "rest_below": cfg.rest_below, "floor": FLOOR, "alpha": b9_alpha, **b9}, seed=SEED,
                  cell_ids=[NOISE_CELL_ID] * len(rep))
    out["B9"] = {"fitness": float(np.mean(r9.fitness)), "survival": float(np.mean(r9.survived)), "setting": {"alpha": b9_alpha, **b9}}
    grid10 = dict(QUICK_B10 if quick else B10_GRID)
    if name == "shaded" and not quick:
        grid10["steer"] = B10_STEER_SHADED
    c10 = combos(grid10)
    s10 = run_rule(cfg, sel, "holdlevel", c10)
    i10 = _best(s10["fitness"], s10["survived"])
    out["B10"] = {**_told(run_rule(cfg, rep, "holdlevel", [c10[i10]]), 0), "setting": c10[i10], "select": float(s10["fitness"][i10].mean())}
    motor = {k: c10[i10][k] for k in MOTOR_KEYS}
    c11 = [{**motor, **c} for c in combos(QUICK_B11 if quick else B11_GRID) if c["low"] <= c["target"]]
    s11 = run_rule(cfg, sel, "bodyrule", c11)
    i11 = _best(s11["fitness"], s11["survived"])
    out["B11"] = {**_told(run_rule(cfg, rep, "bodyrule", [c11[i11]]), 0), "setting": c11[i11], "select": float(s11["fitness"][i11].mean())}
    out["light_only"] = max(out["B9"]["fitness"], out["B10"]["fitness"])
    out["body_needed"] = out["B11"]["fitness"] - out["light_only"]
    out["seconds"] = time.time() - t0
    return out


def probe_part(out_root: Path, quick: bool, workers: int) -> Dict[str, Any]:
    out = out_root / "probe"
    genomes = stage9.generalists(quick)
    b9 = {w: v["b9_own"] for w, v in json.loads(B9_FROM.read_text())["worlds"].items()}
    kinds = KINDS
    manifest = build_manifest(protocol="stage10a/probe", settings={"worlds": list(TRAINED), "harms": {k: harms(stage8.world("home"))[k] for k in kinds},
                                                                  "select": list(SELECT), "report": list(REPORT), "b10": {k: list(v) for k, v in B10_GRID.items()},
                                                                  "b11": {k: [str(x) for x in v] for k, v in B11_GRID.items()}, "generalists": list(genomes),
                                                                  "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[SEED], extra={"out": str(out)})
    t0 = time.time()
    jobs = [{"world": w, "harm": h, "quick": quick, "genomes": genomes, "b9": b9[w]} for h in kinds for w in TRAINED]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(probe_job, jobs))
    table = economy_table(out_root)
    summary: Dict[str, Any] = {"harms": {h: {} for h in kinds}, "quick": quick}
    rows: List[Dict[str, Any]] = []
    for r in results:
        top = table.get("spot" if r["world"] == "spot" else "home", {}).get(r["harm"], {}).get("ceiling")
        r["ceiling"] = top
        r["room_over_body_rule"] = None if top is None else top - r["B11"]["fitness"]
        summary["harms"][r["harm"]][r["world"]] = r
        rows.append({"harm": r["harm"], "world": r["world"], "still": r["still"]["fitness"], "generalists_median": r["generalists"]["median"]["fitness"],
                     "generalists_survival": r["generalists"]["survival_of_all"], "B9": r["B9"]["fitness"], "B10": r["B10"]["fitness"],
                     "B10_survival": r["B10"]["survival"], "B11": r["B11"]["fitness"], "B11_survival": r["B11"]["survival"], "body_needed": r["body_needed"],
                     "ceiling": top})
        print(f"{time.time() - t0:6.0f}s {r['harm']}, {r['world']}: generalists {r['generalists']['median']['fitness']:.3f} ({r['generalists']['survival_of_all']:.0%} of their lives "
              f"survive); B9 {r['B9']['fitness']:.3f}; B10 {r['B10']['fitness']:.3f} ({r['B10']['survival']:.0%}); B11 {r['B11']['fitness']:.3f} ({r['B11']['survival']:.0%}); "
              f"the body adds {r['body_needed']:+.3f}; still {r['still']['fitness']:.3f}", flush=True)
    summary["read"] = read(summary["harms"])
    summary["predictions"] = predictions(summary["harms"], summary["read"])
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "probe.csv", tuple(rows[0]), rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=float) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    for q in summary["predictions"]:
        print(f"prediction {q['number']}: {'holds' if q['holds'] else 'FAILS'}: {q['text']}", flush=True)
    for h, v in summary["read"].items():
        print(f"{h}: M1 (the generalists cannot cope) {v['M1']}; M2 (the body is needed) {v['M2']}", flush=True)
    return summary


# --- part "loops" (§10): the chosen harm again, with rules that can follow the spot ----------------------------------------------

LOOP_HARM = "both"  # the owner's choice of harm (2026-11-30)
LOOP_MOTOR_KEYS = ("turn", "lean", "base", "gain", "tau", "steer")
B13_GRID: Dict[str, Tuple[float, ...]] = {"target": (1.0, 2.5, 4.0, 7.0, math.inf), "turn": (0.04, 0.08), "lean": (2.0, 8.0), "base": (0.5,),
                                          "gain": (15.0,), "tau": (5.0, 20.0), "steer": (0.0,)}
B13_STEER_SHADED = (30.0,)
QUICK_B13 = {"target": (4.0, math.inf), "turn": (0.08,), "lean": (8.0,), "base": (0.5,), "gain": (15.0,), "tau": (5.0,), "steer": (0.0,)}


def loops_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world under the chosen harm: B13 (a level held, by loops) over its grid, then B14 (the level by the body)
    with B13's best motor settings."""
    name, quick = job["world"], job["quick"]
    cfg = world(name, LOOP_HARM, quick)
    select, report = ((1, 3), (4, 6)) if quick else (SELECT, REPORT)
    starts = sample_starts(cfg, "cave", report[1], SEED)
    sel, rep = starts.take(np.arange(select[0] - 1, select[1])), starts.take(np.arange(report[0] - 1, report[1]))
    t0 = time.time()
    grid13 = dict(QUICK_B13 if quick else B13_GRID)
    if name == "shaded" and not quick:
        grid13["steer"] = B13_STEER_SHADED
    c13 = combos(grid13)
    s13 = run_rule(cfg, sel, "loophold", c13)
    i13 = _best(s13["fitness"], s13["survived"])
    out: Dict[str, Any] = {"world": name, "harm": LOOP_HARM}
    out["B13"] = {**_told(run_rule(cfg, rep, "loophold", [c13[i13]]), 0), "setting": c13[i13], "select": float(s13["fitness"][i13].mean())}
    motor = {k: c13[i13][k] for k in LOOP_MOTOR_KEYS}
    c14 = [{**motor, **c} for c in combos(QUICK_B11 if quick else B11_GRID) if c["low"] <= c["target"]]
    s14 = run_rule(cfg, sel, "loopbody", c14)
    i14 = _best(s14["fitness"], s14["survived"])
    out["B14"] = {**_told(run_rule(cfg, rep, "loopbody", [c14[i14]]), 0), "setting": c14[i14], "select": float(s14["fitness"][i14].mean())}
    out["body_needed"] = out["B14"]["fitness"] - out["B13"]["fitness"]
    out["seconds"] = time.time() - t0
    return out


def loops_part(out_root: Path, quick: bool, workers: int) -> Dict[str, Any]:
    out = out_root / "loops"
    probe = out_root / "probe" / "summary.json"
    before = json.loads(probe.read_text())["harms"][LOOP_HARM] if probe.exists() else {}  # the same starts: the generalists and the B9 family
    manifest = build_manifest(protocol="stage10a/loops", settings={"worlds": list(TRAINED), "harm": LOOP_HARM, "harms": harms(stage8.world("home"))[LOOP_HARM],
                                                                  "select": list(SELECT), "report": list(REPORT),
                                                                  "b13": {k: [str(x) for x in v] for k, v in B13_GRID.items()},
                                                                  "b14": {k: [str(x) for x in v] for k, v in B11_GRID.items()},
                                                                  "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[SEED], extra={"out": str(out)})
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(loops_job, [{"world": w, "quick": quick} for w in TRAINED]))
    table = economy_table(out_root)
    summary: Dict[str, Any] = {"harm": LOOP_HARM, "worlds": {}, "quick": quick}
    rows: List[Dict[str, Any]] = []
    for r in results:
        w = r["world"]
        top = table.get("spot" if w == "spot" else "home", {}).get(LOOP_HARM, {}).get("ceiling")
        old = before.get(w, {})
        r["ceiling"], r["room_over_body_rule"] = top, (None if top is None else top - r["B14"]["fitness"])
        r["before"] = {"generalists_median": old.get("generalists", {}).get("median", {}).get("fitness"),
                       "generalists_survival": old.get("generalists", {}).get("survival_of_all"), "B10": old.get("B10", {}).get("fitness"),
                       "B11": old.get("B11", {}).get("fitness"), "still": old.get("still", {}).get("fitness")}
        summary["worlds"][w] = r
        rows.append({"world": w, "B13": r["B13"]["fitness"], "B13_survival": r["B13"]["survival"], "B13_level": r["B13"]["setting"]["target"],
                     "B14": r["B14"]["fitness"], "B14_survival": r["B14"]["survival"], "body_needed": r["body_needed"], "ceiling": top,
                     "B11_before": r["before"]["B11"], "generalists_median": r["before"]["generalists_median"]})
        print(f"{time.time() - t0:6.0f}s {LOOP_HARM}, {w}: B13 {r['B13']['fitness']:.3f} ({r['B13']['survival']:.0%}; level {r['B13']['setting']['target']:g}); "
              f"B14 {r['B14']['fitness']:.3f} ({r['B14']['survival']:.0%}); the body adds {r['body_needed']:+.3f}", flush=True)
    summary["predictions"] = loops_predictions(summary["worlds"])
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "loops.csv", tuple(rows[0]), rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=float) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(out / "manifest.json", manifest)
    for q in summary["predictions"]:
        print(f"prediction {q['number']}: {'holds' if q['holds'] else 'FAILS'}: {q['text']}", flush=True)
    return summary


def loops_predictions(worlds: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The predictions of docs/prereg/stage10a.md §10, written before the part ran."""
    spot, flicker = worlds.get("spot", {}), worlds.get("flicker", {})
    needed = [w for w in ("home", "shaded") if w in worlds and worlds[w]["body_needed"] >= NEEDED]
    b11 = flicker.get("before", {}).get("B11")
    p = [
        (1, "under the spot a level held by loops (B13) survives on more than half of its starts", bool(spot) and spot["B13"]["survival"] > 0.5,
         spot.get("B13", {}).get("survival")),
        (2, "under the spot the body adds less than 0.05 to it: a level held is enough there", bool(spot) and spot["body_needed"] < NEEDED, spot.get("body_needed")),
        (3, "at home and when shaded the body adds at least 0.05, as with the B9 family", len(needed) == 2, {w: worlds[w]["body_needed"] for w in ("home", "shaded") if w in worlds}),
        (4, "under flicker the body rule by loops (B14) beats the B9 family's (B11)", bool(flicker) and b11 is not None and flicker["B14"]["fitness"] > b11,
         {"B14": flicker.get("B14", {}).get("fitness"), "B11": b11}),
    ]
    return [{"number": k, "text": t, "holds": bool(h), "values": v} for k, t, h, v in p]


def economy_table(out_root: Path) -> Dict[str, Any]:
    path = out_root / "economy" / "summary.json"
    return json.loads(path.read_text()) if path.exists() else {}


def read(by_harm: Mapping[str, Mapping[str, Any]]) -> Dict[str, Any]:
    """The plan's two marks of a world in which managing depends on the cell's state (§4)."""
    out: Dict[str, Any] = {}
    for h, worlds in by_harm.items():
        cannot = [w for w, r in worlds.items() if r["generalists"]["survival_of_all"] < 0.10]
        needed = [w for w, r in worlds.items() if r["body_needed"] >= NEEDED]
        out[h] = {"M1": len(cannot) == len(worlds), "generalists_cannot_cope_in": cannot, "M2": len(needed) >= min(3, len(worlds)), "body_needed_in": needed}
    return out


def predictions(by_harm: Mapping[str, Mapping[str, Any]], marks: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The predictions of docs/prereg/stage10a.md §5, written before the probe ran."""
    th, ov, both = by_harm.get("threshold", {}), by_harm.get("overflow", {}), by_harm.get("both", {})
    harmed = [w for w, r in ov.items() if r["generalists"]["burnt_of_all"] > r["generalists"]["starved_of_all"]]
    home_room, spot_room = ov.get("home", {}).get("room_over_body_rule"), ov.get("spot", {}).get("room_over_body_rule")
    p = [
        (1, "under the threshold's harm the body is not needed: M2 fails", not marks["threshold"]["M2"], {w: r["body_needed"] for w, r in th.items()}),
        (2, "under overflow the generalists cannot cope and the body is needed: M1 and M2 hold", marks["overflow"]["M1"] and marks["overflow"]["M2"],
         {w: {"generalists_survival": r["generalists"]["survival_of_all"], "body_needed": r["body_needed"]} for w, r in ov.items()}),
        (3, "under overflow the body rule is within 0.05 of the reduced ceiling at home and more than 0.05 below it under the spot",
         home_room is not None and spot_room is not None and home_room <= 0.05 < spot_room, {"home": home_room, "spot": spot_room}),
        (4, "under overflow the generalists die of the harm more than of hunger in at least 3 of the 4 worlds", len(harmed) >= min(3, len(ov)), harmed),
        (5, "under both harms together the generalists cannot cope and the body is needed, as under overflow alone: M1 and M2 hold",
         bool(both) and marks["both"]["M1"] and marks["both"]["M2"],
         {w: {"generalists_survival": r["generalists"]["survival_of_all"], "body_needed": r["body_needed"]} for w, r in both.items()}),
    ]
    return [{"number": k, "text": t, "holds": bool(h), "values": v} for k, t, h, v in p]


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--part", choices=("economy", "probe", "loops"), required=True)
    parser.add_argument("--workers", type=int, default=1, help="worlds at a time, one process each (the probe)")
    parser.add_argument("--quick", action="store_true", help="the smoke test: short days, few starts, tiny grids; not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "economy":
        return economy_part(args.out)
    if args.part == "loops":
        return loops_part(args.out, args.quick, args.workers)
    return probe_part(args.out, args.quick, args.workers)


if __name__ == "__main__":
    main(sys.argv[1:])
