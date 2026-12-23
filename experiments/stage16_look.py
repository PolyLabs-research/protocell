"""Stage 16 (docs/prereg/stage16.md): a look at flicker. Where the light is lost, whether the clouds act through the
senses or the body, and what would mend the sense. Cells already made, no search; the reference simulator.

Parts:
  ``skies``      the twelve cells under flicker as it is, with clouds on the senses only, on the body only, and clear; each
                 life's journey to the light timed (plan §3, §4).
  ``choose``     the written generalist with each change to its sense, on the choosing starts in the four trained worlds.
  ``report``     each family's choice on the reporting starts.
  ``champions``  the best of them, untouched, on the nine frozen champions and the written generalist, in nine worlds.
  ``record``     where each keeper's valve settles, and how the recorded shaded lives end by the hour they start (§6).
  ``read``       the checks against the record, the eight predictions and the tables.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage16_look --part skies --workers 1
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage7, stage10a, stage10b, stage10e, stage15
from experiments import stage10b_test as test
from experiments import stage14_looks as looks
from experiments.stage1 import bootstrap_ci
from protocell import cell, keeper
from protocell.cell import Params
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import BURNT, STARVED, Network, simulate
from protocell.tables import write_csv
from protocell.world import Starts, daylight, mouth_position

TRAINED, HELD = test.TRAINED, stage10e.HELD
CLOUDED, CLEAR = ("sweep and flicker", "slow clouds"), ("fixed mouth", "tighter", "slow spot")  # the worlds held back
CHAMPIONS = tuple(f"valve-bolted {s}" for s in range(15011, 15016)) + tuple(f"valve-grown {s}" for s in (15021, 15022, 15023, 15025))
WRITTEN, RULES = "8219 written", ("B14", "B11")
SKIES: Dict[str, Dict[str, Any]] = {"as it is": {}, "senses only": {"cloud_on": "senses"}, "body only": {"cloud_on": "body"}, "clear": {"cloud_shade": 1.0}}
NEAR = 600.0  # R: where the light is half its greatest (the falloff distance)
NOTHING = {"limit": np.inf, "ignore": np.inf, "memory": 10.0, "gain": 1.0}
FAMILIES = {"limit": (0.02, 0.05, 0.1, 0.2, 0.4), "ignore": (0.05, 0.1, 0.2, 0.4), "memory": (3.0, 5.0, 20.0, 40.0, 80.0), "gain": (0.25, 0.5, 2.0, 4.0)}
WORKS_SHARE, WORKS_COST = 0.5, 0.01
BOOTSTRAP_SEED, RESAMPLES = 161, 10_000
DEFAULT_OUT = Path("docs/data/stage16")
RECORDS = {"runs": stage15.DEFAULT_OUT, "champions": Path("docs/data/stage15/test"), "written": Path("docs/data/stage14/confirm/per_start.csv"),
           "bars": Path("docs/data/stage10b/test/bars"), "cells": Path("docs/data/stage10b/test/cells/per_start.csv"), "held_bars": stage10e.DEFAULT_OUT / "bars"}
SKY_COLUMNS = ("sky", "cell", "start", "phase", "distance", "fitness", "survived", "cause", "death_tick", "arrival", "arrived_since_sunrise")
MEND_COLUMNS = ("world", "cell", "start", "fitness", "survived", "cause")
CHOOSE_COLUMNS = ("world", "family", "level", "start", "fitness", "survived", "cause")


# --- the cells ---------------------------------------------------------------------------------------------------------------

class Mend(Network):
    """The swimmer with one change to its sense (plan §5), each life its own. The *common change* is the mean over the wall
    of the relative reading: it is kept within ``limit`` of zero, and counts as none beyond ``ignore``; what differs from
    node to node is left alone. ``memory`` is the time constant of the level the reading is taken against, and ``gain``
    multiplies the whole reading. With ``NOTHING`` the life is the swimmer's own, bit for bit (tested)."""

    def mend(self, limit: np.ndarray, ignore: np.ndarray, memory: np.ndarray, gain: np.ndarray) -> "Mend":
        self.limit, self.ignore, self.times = limit, ignore, gain
        self.adapt_tau = memory
        return self

    def relative_input(self, sensed: np.ndarray) -> np.ndarray:
        out = super().relative_input(sensed)
        common = out.mean(axis=1)
        held = np.where(np.abs(common) > self.ignore, 0.0, np.minimum(np.maximum(common, -self.limit), self.limit))
        return (out + (held - common)[:, None]) * self.times[:, None]


class WrittenMend(looks.Written, Mend):
    """Stage 14's written generalist with a mended sense: the mend first, then the sign the exact rule writes."""


def written_controller(cfg: Config, population: int) -> WrittenMend:
    params = cell.decode(cfg, "fourier1", np.repeat(stage10b.reference_genome()[None], population, axis=0))
    ones, zeros = np.ones(population), np.zeros(population)
    return WrittenMend(cfg, params, np.zeros((population, cfg.n_wall + cfg.n_core)), -ones, ones, zeros, np.full(population, looks.CONFIRM_HURT), zeros)


def champion_params(cfg: Config, names: Sequence[str], copies: int, runs_root: Path) -> Params:
    """The named champions' networks in one batch, each ``copies`` times: the bolted ones on the reference generalist."""
    parts = []
    for name in names:
        wiring, seed = name.split(" ")
        path = runs_root / stage15.run_dir(wiring, stage15.SEEDS[wiring].index(int(seed)) + 1) / "champion.json"
        genome = np.asarray(json.loads(path.read_text())["genome"], dtype=np.float64)
        own = cfg.but(seeker=tuple(stage10b.reference_genome().tolist())) if wiring in keeper.FROZEN else cfg
        parts.append(cell.decode(own, "k-" + wiring, np.repeat(genome[None], copies, axis=0)))
    join = lambda k: np.concatenate([getattr(p, k) for p in parts])  # noqa: E731
    assert len({p.valve for p in parts}) == 1
    return Params(join("W"), join("bias"), join("tau"), join("gain"), join("alpha"), body=join("body"), valve=parts[0].valve)


def levels(mends: Sequence[Mapping[str, float]], copies: int) -> Dict[str, np.ndarray]:
    return {k: np.repeat(np.array([{**NOTHING, **m}[k] for m in mends], dtype=np.float64), copies) for k in NOTHING}


# --- the lives ---------------------------------------------------------------------------------------------------------------

class Journey:
    """When each life first comes within ``NEAR`` of the light's source by day, counted from its start, or from the next
    sunrise if it starts at night (-1: never); and, for the tick it dies at, whether it had since the last sunrise."""

    def __init__(self, cfg: Config, starts: Starts) -> None:
        self.cfg, half = cfg, cfg.day_ticks // 2
        self.base = np.where(starts.phase < half, 0, cfg.day_ticks - starts.phase)
        self.arrival = np.full(len(starts), -1, dtype=np.int64)
        self.since = np.zeros(len(starts), dtype=bool)

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        time_ = np.asarray(s["time"])
        source, pos, on = mouth_position(self.cfg, time_), s["pos"], s["active"]
        self.since = self.since & ~(on & (time_ % self.cfg.day_ticks == 0))  # a new day; a life that has ended keeps its last word
        dx, dy = pos[:, 0] - source[:, 0], pos[:, 1] - source[:, 1]
        here = on & (daylight(self.cfg, time_) > 0.0) & (dx * dx + dy * dy <= NEAR * NEAR)
        self.arrival = np.where(here & (self.arrival < 0) & (t >= self.base), t + 1 - self.base, self.arrival)
        self.since = self.since | here


def starts_of(world: str, quick: bool, which: str = "report") -> Tuple[Starts, int]:
    seed = stage10e.SEED if world in HELD else test.TEST_SEED
    select, report, _ = test.starts_for(world, quick, seed)
    return (select if which == "choose" else report), seed


def live(cfg: Config, batch: Starts, make: Any, seed: int, observe: Any = None) -> Dict[str, np.ndarray]:
    r = simulate(cfg, batch, {"controller": "made", "make": make}, seed=seed, cell_ids=[NOISE_CELL_ID] * len(batch), observe=observe)
    return {**test.outcome(r, slice(None)), "death_tick": np.asarray(r.death_tick)}


def rule_controller(name: str, runs: Mapping[str, Path]) -> Dict[str, Any]:
    """B14 or B11 at its recorded settings for flicker, as a plain spec."""
    setting = json.loads((runs["bars"] / "summary.json").read_text())["flicker"][name]["setting"]
    return {"controller": {"B14": "loopbody", "B11": "bodyrule"}[name], "floor": stage10a.FLOOR, "alpha": 0.0, **setting}


def skies_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """One sky and one kind of cell: every life on the reporting starts, with its journey."""
    sky, kind, quick, records = job["sky"], job["kind"], job["quick"], job["records"]
    cfg = test.test_world("flicker", "grown", quick).but(**SKIES[sky])
    starts, seed = starts_of("flicker", quick)
    n, t0 = len(starts), time.time()
    names = tuple(job.get("names", CHAMPIONS)) if kind == "champions" else (kind,)
    batch = starts.take(list(range(n)) * len(names))
    journey = Journey(cfg, batch)
    if kind in RULES:
        spec = {**rule_controller(kind, records), "rest_below": cfg.rest_below}
        r = simulate(cfg, batch, spec, seed=seed, cell_ids=[NOISE_CELL_ID] * len(batch), observe=journey)
        o = {**test.outcome(r, slice(None)), "death_tick": np.asarray(r.death_tick)}
    elif kind == WRITTEN:
        o = live(cfg, batch, lambda c, p: written_controller(c, p).mend(**levels([{}], p)), seed, journey)
    else:
        params = champion_params(cfg, names, n, records["runs"])
        o = live(cfg, batch, lambda c, p: Network(c, params), seed, journey)
    distance = np.hypot(batch.pos[:, 0], batch.pos[:, 1] + cfg.dish_radius)
    print(f"{time.time() - t0:7.0f}s {sky}, {kind}: " + ", ".join(f"{o['fitness'][c * n:(c + 1) * n].mean():.3f}" for c in range(len(names))), flush=True)
    return [{"sky": sky, "cell": names[i // n], "start": int(batch.index[i]), "phase": int(batch.phase[i]), "distance": round(float(distance[i]), 1),
             "fitness": float(o["fitness"][i]), "survived": int(o["survived"][i]), "cause": int(o["cause"][i]), "death_tick": int(o["death_tick"][i]),
             "arrival": int(journey.arrival[i]), "arrived_since_sunrise": int(journey.since[i])} for i in range(len(batch))]


def candidates() -> List[Tuple[str, float]]:
    return [("nothing", 0.0)] + [(f, v) for f, vs in FAMILIES.items() for v in vs]


def choose_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The written generalist under the job's candidates in one trained world, on the choosing starts."""
    world, quick, cands, t0 = job["world"], job["quick"], [(f, float(v)) for f, v in job["cands"]], time.time()
    cfg = test.test_world(world, "grown", quick)
    starts, seed = starts_of(world, quick, "choose")
    n = len(starts)
    mends = [{} if f == "nothing" else {f: v} for f, v in cands]
    o = live(cfg, starts.take(list(range(n)) * len(cands)), lambda c, p: written_controller(c, p).mend(**levels(mends, n)), seed)
    print(f"{time.time() - t0:7.0f}s choose {world}: " + ", ".join(f"{f} {v:g} {o['fitness'][c * n:(c + 1) * n].mean():.3f}" for c, (f, v) in enumerate(cands)), flush=True)
    return [{"world": world, "family": f, "level": v, "start": int(starts.index[i]), "fitness": float(o["fitness"][c * n + i]),
             "survived": int(o["survived"][c * n + i]), "cause": int(o["cause"][c * n + i])} for c, (f, v) in enumerate(cands) for i in range(n)]


def mended(name: str, family: str, level: float) -> str:
    return f"{name} + {family} {level:g}"


def report_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The written generalist as it was (a family of None) or under the families' choices, in one trained world, on the reporting starts."""
    world, quick, choice, families, t0 = job["world"], job["quick"], job["choice"], job["families"], time.time()
    cfg = test.test_world(world, "grown", quick)
    starts, seed = starts_of(world, quick)
    n = len(starts)
    names = [WRITTEN if f is None else mended(WRITTEN, f, choice[f]) for f in families]
    mends = [{} if f is None else {f: choice[f]} for f in families]
    o = live(cfg, starts.take(list(range(n)) * len(names)), lambda c, p: written_controller(c, p).mend(**levels(mends, n)), seed)
    print(f"{time.time() - t0:7.0f}s report {world}: " + ", ".join(f"{name} {o['fitness'][c * n:(c + 1) * n].mean():.3f}" for c, name in enumerate(names)), flush=True)
    return [r for c, name in enumerate(names) for r in test.per_start(world, name, starts, {k: v[c * n:(c + 1) * n] for k, v in o.items()})]


def champions_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The mend on some of the nine frozen champions, or on the written generalist, in one world."""
    world, quick, family, level, names, t0 = job["world"], job["quick"], job["family"], job["level"], tuple(job["names"]), time.time()
    cfg = test.test_world(world, "grown", quick)
    starts, seed = starts_of(world, quick)
    n = len(starts)
    if names == (WRITTEN,):
        o = live(cfg, starts, lambda c, p: written_controller(c, p).mend(**levels([{family: level}], p)), seed)
    else:
        params = champion_params(cfg, names, n, job["records"]["runs"])
        o = live(cfg, starts.take(list(range(n)) * len(names)), lambda c, p: Mend(c, params).mend(**levels([{family: level}], p)), seed)
    print(f"{time.time() - t0:7.0f}s champions {world}: " + ", ".join(f"{name} {o['fitness'][c * n:(c + 1) * n].mean():.3f}" for c, name in enumerate(names)), flush=True)
    return [r for c, name in enumerate(names) for r in test.per_start(world, mended(name, family, level), starts, {k: v[c * n:(c + 1) * n] for k, v in o.items()})]


# --- two things to put on record (plan §6) ----------------------------------------------------------------------------------

GRID, SETTLE, AVERAGE = 21, 14_400, 7_200


def settled(params: Params, energy: np.ndarray, damage: np.ndarray, start: np.ndarray, ticks: int = SETTLE, average: int = AVERAGE) -> np.ndarray:
    """The keeper alone with its two inputs held: its four neurons run for ``ticks`` from the states ``start`` (P, 4), and
    the valve averaged over the last ``average``. One keeper (``params`` of one cell), a body state a row."""
    at = params.valve
    W, bias, tau, body = params.W[0, at:, at:], params.bias[0, at:], params.tau[0, at:], params.body[0, at:]
    inputs, y, total = body[:, 0][None] * energy[:, None] + body[:, 1][None] * damage[:, None], start.copy(), np.zeros(len(energy))
    out = cell.sigmoid(y + bias)
    for t in range(ticks):
        y = y + (-y + out @ W.T + inputs) / tau
        out = cell.sigmoid(y + bias)
        if t >= ticks - average:
            total += keeper.valve(out[:, 0])
    return total / average


def record_part(out_root: Path, quick: bool, records: Mapping[str, Path]) -> Dict[str, Any]:
    cfg = test.test_world("home", "grown", quick)
    e, d = (g.ravel() for g in np.meshgrid(np.linspace(0, 1, GRID), np.linspace(0, 1, GRID)))
    ticks, average = (200, 100) if quick else (SETTLE, AVERAGE)
    maps: Dict[str, Any] = {}
    for name in CHAMPIONS + ("valve-grown 15024",):
        p = champion_params(cfg, (name,), 1, records["runs"])
        v = settled(p, e, d, np.zeros((len(e), 4)), ticks, average)
        others = [settled(p, e, d, np.tile(s, (len(e), 1)), ticks, average) for s in (np.full(4, 20.0), np.full(4, -20.0), np.array([20.0, -20.0, 20.0, -20.0]))]
        grid = v.reshape(GRID, GRID)  # damage down the rows, the reserve along them
        axis = np.linspace(0, 1, GRID)

        def first(row: np.ndarray, level: float) -> Optional[float]:  # the least damage at which the valve is at or below a level
            hit = np.flatnonzero(row <= level)
            return None if not len(hit) else float(axis[hit[0]])

        maps[name] = {"valve": np.round(grid, 3).tolist(), "start_matters": float(max(np.abs(o - v).max() for o in others)),
                      "starts_to_close": [first(grid[:, j], 0.95) for j in range(GRID)], "shut": [first(grid[:, j], 0.0) for j in range(GRID)]}
    shaded = {}
    phase = {int(i): int(p) for i, p in zip(starts_of("shaded", quick)[0].index, starts_of("shaded", quick)[0].phase)}
    block = cfg.day_ticks // 4
    sources = {"bolted 10123": records["cells"], "valve-grown 15024": records["champions"] / "cells/per_start.csv",
               "valve-bolted 15011": records["champions"] / "cells/per_start.csv", "8219 untouched": records["written"]}
    for name, path in sources.items():
        rows = test.load_rows(path).get(("shaded", name))
        if rows:
            shaded[name] = [{"lives": len(ks), "survived": int(sum(rows[k][1] for k in ks))} for ks in ([k for k in rows if phase[k] // block == b] for b in range(4))]
    out = {"grid": GRID, "maps": maps, "shaded_by_start": {"blocks": ["sunrise to noon", "noon to sunset", "sunset to midnight", "midnight to sunrise"], "cells": shaded}}
    (out_root / "record").mkdir(parents=True, exist_ok=True)
    (out_root / "record" / "summary.json").write_text(json.dumps(out) + "\n")
    for name, m in maps.items():
        print(f"{name}: shut at a damage of {m['shut'][GRID // 5]} (reserve 0.2), {m['shut'][GRID // 2]} (0.5), {m['shut'][-1]} (1.0); starts to close at "
              f"{m['starts_to_close'][GRID // 5]}, {m['starts_to_close'][GRID // 2]}, {m['starts_to_close'][-1]}; the start matters by {m['start_matters']:.3f}", flush=True)
    for name, blocks in shaded.items():
        print(f"shaded, {name}: lived " + ", ".join(f"{b['survived']} of {b['lives']}" for b in blocks) + "  (starts from sunrise, by quarter of the day)", flush=True)
    return out


# --- running -----------------------------------------------------------------------------------------------------------------

def chosen(out_root: Path) -> Dict[str, Any]:
    """Each family's level, and the best family, from the choosing starts (plan §5)."""
    with (out_root / "choose" / "per_start.csv").open() as f:
        rows = list(csv.DictReader(f))
    score: Dict[Tuple[str, float], List[float]] = {}
    for w in TRAINED:
        for f_, v in candidates():
            x = [float(r["fitness"]) for r in rows if r["world"] == w and r["family"] == f_ and float(r["level"]) == v]
            score.setdefault((f_, v), []).append(float(np.mean(x)))
    mean = {k: float(np.mean(v)) for k, v in score.items()}
    choice = {f_: max(vs, key=lambda v, f_=f_: mean[(f_, v)]) for f_, vs in FAMILIES.items()}
    best = max(FAMILIES, key=lambda f_: mean[(f_, choice[f_])])
    return {"choice": choice, "family": best, "level": choice[best], "nothing": mean[("nothing", 0.0)],
            "table": {f"{f_} {v:g}": {"mean": mean[(f_, v)], **dict(zip(TRAINED, score[(f_, v)]))} for f_, v in candidates()}}


JOBS = {"skies": (skies_job, SKY_COLUMNS), "choose": (choose_job, CHOOSE_COLUMNS), "report": (report_job, MEND_COLUMNS), "champions": (champions_job, MEND_COLUMNS)}


THREES = tuple(CHAMPIONS[i:i + 3] for i in range(0, 9, 3))  # the champions three at a time: a life is the same bits alone or in any batch


def jobs_for(part: str, out_root: Path, quick: bool, records: Mapping[str, Path]) -> List[Dict[str, Any]]:
    if part == "skies":
        return [{"sky": s, "kind": "champions", "names": three, "quick": quick, "records": records} for s in SKIES for three in THREES] + \
               [{"sky": s, "kind": k, "quick": quick, "records": records} for s in SKIES for k in (WRITTEN,) + RULES]
    if part == "choose":
        cands = candidates()
        return [{"world": w, "quick": quick, "cands": cands[i:i + 5]} for w in TRAINED for i in range(0, len(cands), 5)]
    pick = chosen(out_root)
    if part == "report":
        return [{"world": w, "quick": quick, "choice": pick["choice"], "families": [f]} for w in TRAINED for f in (None,) + tuple(FAMILIES)]
    return [{"world": w, "quick": quick, "family": pick["family"], "level": pick["level"], "names": names, "records": records} for w in TRAINED + HELD for names in THREES + ((WRITTEN,),)]


def run_part(part: str, out_root: Path, workers: int, quick: bool, records: Mapping[str, Path] = RECORDS, mapper: Any = None) -> Path:
    """One part, over ``workers`` processes of its own, or through ``mapper`` (a pool shared with other work)."""
    fn, columns = JOBS[part]
    jobs, out, t0 = jobs_for(part, out_root, quick, records), out_root / part, time.time()
    manifest = build_manifest(protocol=f"stage16/{part}", settings={"part": part, "champions": list(CHAMPIONS), "written": WRITTEN, "rules": list(RULES), "skies": SKIES, "near": NEAR,
                                                                    "families": {k: list(v) for k, v in FAMILIES.items()}, "engine": "the reference (protocell.sim.simulate)",
                                                                    "chosen": {k: v for k, v in chosen(out_root).items() if k != "table"} if part in ("report", "champions") else None,
                                                                    "quick": quick}, seeds=[test.TEST_SEED, stage10e.SEED], extra={"out": str(out)})
    if mapper is not None:
        results = list(mapper(fn, jobs))
    elif workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(fn, jobs))
    else:
        results = [fn(j) for j in jobs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_start.csv", columns, [r for rows in results for r in rows])
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


# --- the reading -------------------------------------------------------------------------------------------------------------

def over(a: float, b: float) -> float:
    return a / b if b else float("nan")


def _sky_rows(path: Path) -> Dict[Tuple[str, str], Dict[int, Dict[str, float]]]:
    out: Dict[Tuple[str, str], Dict[int, Dict[str, float]]] = {}
    with path.open() as f:
        for r in csv.DictReader(f):
            out.setdefault((r["sky"], r["cell"]), {})[int(r["start"])] = {k: float(r[k]) for k in SKY_COLUMNS[3:]}
    return out


def read(out_root: Path, quick: bool, records: Mapping[str, Path] = RECORDS) -> Dict[str, Any]:
    resamples = 200 if quick else RESAMPLES
    day = test.test_world("flicker", "grown", quick).day_ticks
    hour = day / 24.0
    sky = _sky_rows(out_root / "skies" / "per_start.csv")
    bars, bar_rows = json.loads((records["bars"] / "summary.json").read_text()), test.load_rows(records["bars"] / "per_start.csv")
    rec = {**test.load_rows(records["written"]), **test.load_rows(records["champions"] / "cells/per_start.csv")}
    held_bars, held_bar_rows = json.loads((records["held_bars"] / "summary.json").read_text()), test.load_rows(records["held_bars"] / "per_start.csv")
    held_rec = test.load_rows(records["champions"] / "held/per_start.csv")
    everyone = CHAMPIONS + (WRITTEN,) + RULES

    # the checks: flicker as it is must be the record, and so must the written generalist mended by nothing
    for c in everyone:
        want = (bar_rows if c in RULES else rec)[("flicker", c)]
        got = sky[("as it is", c)]
        if any(abs(got[k]["fitness"] - want[k][0]) > 1e-11 or int(got[k]["survived"]) != want[k][1] for k in got):
            raise SystemExit(f"{c} under flicker as it is is not its record")
    rep = test.load_rows(out_root / "report" / "per_start.csv")
    for w in TRAINED:
        if any(abs(rep[(w, WRITTEN)][k][0] - rec[(w, WRITTEN)][k][0]) > 1e-11 for k in rep[(w, WRITTEN)]):
            raise SystemExit(f"the written generalist in {w} is not its record")

    starts = sorted(sky[("clear", CHAMPIONS[0])])
    col = lambda s, c, k: np.array([sky[(s, c)][i][k] for i in starts])  # noqa: E731
    key = 0

    def ci(x: np.ndarray) -> Dict[str, float]:
        nonlocal key
        m, lo, hi = bootstrap_ci(x, key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"mean": m, "low": lo, "high": hi}

    # A and B
    skies: Dict[str, Any] = {}
    for c in everyone:
        skies[c] = {}
        for s in SKIES:
            arrive = np.where(col(s, c, "arrival") < 0, np.inf, col(s, c, "arrival"))
            cause = col(s, c, "cause")
            skies[c][s] = {"fitness": float(col(s, c, "fitness").mean()), "lived": float(col(s, c, "survived").mean()), "burnt": float((cause == BURNT).mean()),
                           "starved": float((cause == STARVED).mean()), "median_arrival_hours": float(np.median(arrive) / hour), "never_arrived": float(np.isinf(arrive).mean())}
    loss = {c: {s: skies[c]["clear"]["fitness"] - skies[c][s]["fitness"] for s in SKIES if s != "clear"} for c in everyone}
    nine = {s: ci(np.mean([col("clear", c, "fitness") - col(s, c, "fitness") for c in CHAMPIONS], axis=0)) for s in SKIES if s != "clear"}
    arrival = {s: float(np.mean([skies[c][s]["median_arrival_hours"] for c in CHAMPIONS])) for s in SKIES}
    starving = [(c, i) for c in CHAMPIONS for i in starts if sky[("as it is", c)][i]["cause"] == STARVED]
    at_death = [((sky[("as it is", c)][i]["phase"] + sky[("as it is", c)][i]["death_tick"]) % day / hour, sky[("as it is", c)][i]["arrived_since_sunrise"]) for c, i in starving]
    starved = {"lives": len(starving), "within_six_hours_of_sunrise": float(np.mean([h < 6.0 for h, _ in at_death])) if starving else None,
               "not_arrived_since": float(np.mean([a == 0 for _, a in at_death])) if starving else None, "hours": [round(h, 2) for h, _ in at_death],
               "start_quarters": [sum(1 for c, i in starving if int(sky[("as it is", c)][i]["phase"] // (day / 4)) == q) for q in range(4)],
               "median_distance": float(np.median([sky[("as it is", c)][i]["distance"] for c, i in starving])) if starving else None,
               "median_distance_all": float(np.median(col("as it is", CHAMPIONS[0], "distance")))}

    # C: the families on the written generalist
    pick = chosen(out_root)
    fams: Dict[str, Any] = {}
    f = lambda rows, w, c: test.series(rows, w, c)[0]  # noqa: E731
    bar_of = lambda w: (f(bar_rows, w, bars[w]["body_bar"]) if w in TRAINED else f(held_bar_rows, w, held_bars[w]["body_bar"]))  # noqa: E731
    still_of = lambda w: (f(bar_rows, w, "still") if w in TRAINED else f(held_bar_rows, w, "still"))  # noqa: E731
    for fam in FAMILIES:
        name = mended(WRITTEN, fam, pick["choice"][fam])
        gain = {w: float((f(rep, w, name) - f(rep, w, WRITTEN)).mean()) for w in TRAINED}
        share = over(gain["flicker"], float((bar_of("flicker") - f(rep, "flicker", WRITTEN)).mean()))
        fams[fam] = {"level": pick["choice"][fam], "fitness": {w: float(f(rep, w, name).mean()) for w in TRAINED}, "change": gain, "share_of_the_gap_under_flicker": share,
                     "survival_under_flicker": float(test.series(rep, "flicker", name)[1].mean()), "works": share >= WORKS_SHARE and all(gain[w] >= -WORKS_COST for w in TRAINED if w != "flicker")}

    # C: the mend on the frozen champions
    ch = test.load_rows(out_root / "champions" / "per_start.csv")
    fam, level = pick["family"], pick["level"]
    worlds: Dict[str, Any] = {}
    for c in CHAMPIONS + (WRITTEN,):
        worlds[c] = {}
        for w in TRAINED + HELD:
            before, after = f(rec if w in TRAINED else held_rec, w, c), f(ch, w, mended(c, fam, level))
            shares = [stage7.gap_share(x, bar_of(w), still_of(w), resamples, 1000 + key, BOOTSTRAP_SEED)[0] for x in (before, after)]
            worlds[c][w] = {"before": float(before.mean()), "after": float(after.mean()), "lived": float(test.series(ch, w, mended(c, fam, level))[1].mean()),
                            "share_before": shares[0], "share_after": shares[1]}
    change = {w: ci(np.mean([f(ch, w, mended(c, fam, level)) - f(rec if w in TRAINED else held_rec, w, c) for c in CHAMPIONS], axis=0)) for w in TRAINED + HELD}
    job_before = [c for c in CHAMPIONS if all(worlds[c][w]["share_before"] >= test.JOB for w in TRAINED)]
    job_after = [c for c in CHAMPIONS if all(worlds[c][w]["share_after"] >= test.JOB for w in TRAINED)]
    better = [c for c in CHAMPIONS if worlds[c]["flicker"]["after"] > worlds[c]["flicker"]["before"]]

    ratio = over(arrival["as it is"], arrival["clear"])
    through = {s: over(nine[s]["mean"], nine["as it is"]["mean"]) for s in ("senses only", "body only")}
    predictions = [
        (1, "the clouds act through the senses: senses only bring at least 3/4 of the loss, body only at most 1/4", through["senses only"] >= 0.75 and through["body only"] <= 0.25),
        (2, "B14 loses under 0.04 to the clouds; the nine at least 0.05 on average", loss["B14"]["as it is"] < 0.04 and nine["as it is"]["mean"] >= 0.05),
        (3, "the median arrival under flicker takes at least 1.5 times as long", ratio >= 1.5),
        (4, "of the starving, at least 3/4 die within six hours of a sunrise, and at least 3/4 had not arrived since",
         bool(starving) and starved["within_six_hours_of_sunrise"] >= 0.75 and starved["not_arrived_since"] >= 0.75),
        (5, "the limit works, at 0.1 or 0.2, and is the best family", fams["limit"]["works"] and pick["choice"]["limit"] in (0.1, 0.2) and fam == "limit"),
        (6, "neither memory nor gain works", not fams["memory"]["works"] and not fams["gain"]["works"]),
        (7, "with the mend at least 7 of the 9 score higher under flicker and at least 5 do the bar's job in all four trained worlds", len(better) >= 7 and len(job_after) >= 5),
        (8, "in each held-back world with clouds the nine rise by at least 0.02; in each without, they move by under 0.01",
         all(change[w]["mean"] >= 0.02 for w in CLOUDED) and all(abs(change[w]["mean"]) < 0.01 for w in CLEAR))]
    out = {"skies": skies, "loss": loss, "nine_loss": nine, "through": through, "arrival_hours": arrival, "arrival_ratio": ratio, "starved": starved, "chosen": pick, "families": fams,
           "champions": worlds, "change": change, "job_before": job_before, "job_after": job_after, "better_under_flicker": better,
           "predictions": [{"number": n, "text": t, "holds": bool(h)} for n, t, h in predictions]}
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")

    print("--- under four skies (score, lived, starved, median arrival in hours)")
    for c in everyone:
        print(f"{c:20s} " + " | ".join(f"{s}: {v['fitness']:.3f} {v['lived']:.0%} {v['starved']:.0%} {v['median_arrival_hours']:.1f} h" for s, v in skies[c].items()), flush=True)
    print("the nine's loss: " + "; ".join(f"{s} {v['mean']:.3f} [{v['low']:.3f}, {v['high']:.3f}]" for s, v in nine.items()) + f"; through the senses {through['senses only']:.2f}, the body {through['body only']:.2f}")
    print("arrival, mean of the nine's medians: " + ", ".join(f"{s} {v:.2f} h" for s, v in arrival.items()) + f"; ratio {ratio:.2f}")
    print(f"the starving under flicker: {starved['lives']} lives; within six hours of a sunrise {starved['within_six_hours_of_sunrise']}, not arrived since {starved['not_arrived_since']}; "
          f"by the quarter of the day they started {starved['start_quarters']}; median distance at the start {starved['median_distance']} (all starts {starved['median_distance_all']})")
    print("--- the sense changed, on the choosing starts"); [print(f"{k:14s} {v['mean']:.3f}  " + "  ".join(f"{w} {v[w]:.3f}" for w in TRAINED)) for k, v in pick["table"].items()]
    print(f"--- the families' choices on the reporting starts (written as it was: " + ", ".join(f"{w} {f(rep, w, WRITTEN).mean():.3f}" for w in TRAINED) + ")")
    for k, v in fams.items():
        print(f"{k} {v['level']:g}: " + ", ".join(f"{w} {v['fitness'][w]:.3f} ({v['change'][w]:+.3f})" for w in TRAINED) + f"; share of the gap under flicker {v['share_of_the_gap_under_flicker']:.2f}; "
              + ("works" if v["works"] else "does not work"), flush=True)
    print(f"--- the mend ({fam} {level:g}) on the frozen cells: before -> after (share of the bar's gap after)")
    for c, v in worlds.items():
        print(f"{c:20s} " + " | ".join(f"{w} {x['before']:.3f}->{x['after']:.3f} ({x['share_after']:.2f})" for w, x in v.items()), flush=True)
    print("the nine's change: " + "; ".join(f"{w} {v['mean']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]" for w, v in change.items()))
    print(f"the bar's job in all four trained worlds: before {len(job_before)} of 9, after {len(job_after)} of 9 {job_after}; better under flicker {len(better)} of 9")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, nargs="+", choices=list(JOBS) + ["record", "read"])
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    result: Any = None
    for part in args.part:
        result = read(args.out, args.quick) if part == "read" else record_part(args.out, args.quick, RECORDS) if part == "record" else run_part(part, args.out, args.workers, args.quick)
    return result


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
