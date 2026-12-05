"""Stage 10b's test (docs/prereg/stage10b.md §5, §7, §16), on the reference simulator.

Parts:
  ``bars``      the rules on fresh starts under the full harm in the four trained worlds, each rule's setting chosen
                on starts 1-50 and reported on 51-150; sitting still and the reference generalist on the reporting
                starts. It needs no run.
  ``cells``     every run's champion on the reporting starts, and sitting still again (it must equal the bars').
  ``readings``  §7's readings on the first half of the reporting starts (51-100): the keeper told a fixed state;
                the links cut and the senses of the body held at their lifetime means; a two-level switch in place of
                what crosses; each champion's seeker alone, without harm.
  ``read``      the criteria K and T, the eight predictions and the readings' tables, from the parts' files.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage10b_test --part bars --workers 1
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage7, stage8, stage10a, stage10b
from experiments.stage1 import bootstrap_ci
from protocell import cell, keeper
from protocell.cell import Params, batched_matvec, sigmoid
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import BURNT, STARVED, Network, simulate
from protocell.tables import write_csv
from protocell.world import Starts, daylight, sample_starts

TRAINED = stage10b.TRAINED
WIRINGS = keeper.WIRINGS
TEST_SEED, BOOTSTRAP_SEED = 95, 96  # fresh
SELECT, REPORT = (1, 50), (51, 150)
READ = (51, 100)  # the readings' starts: the first half of the reporting starts
RESAMPLES = 10_000
JOB = 0.9  # a cell does the bar's job when it closes at least this share of the gap from sitting still to it
TOLD = {"hungry": (0.5, 0.0), "full": (1.0, 0.0), "hungry, hurt": (0.5, 0.5), "full, hurt": (1.0, 0.5)}  # (reserve, damage)
BINS = 1000  # the histogram of a heard neuron's output over a life, for its median and the means either side
DEFAULT_OUT = stage10b.DEFAULT_OUT / "test"
ROW_COLUMNS = ("world", "cell", "start", "fitness", "survived", "cause")


def windows(quick: bool) -> Tuple[Tuple[int, int], Tuple[int, int], Tuple[int, int]]:
    return ((1, 3), (4, 7), (4, 5)) if quick else (SELECT, REPORT, READ)


SMALL = "_small"  # stage 10d's masterhears, its hearing links started small: "masterhears_small" (plan §21)


def base_of(wiring: str) -> str:
    """The wiring a test label names: "masterhears_small" is masterhears, searched as stage 10d searched it."""
    return wiring[:-len(SMALL)] if wiring.endswith(SMALL) else wiring


def variant_of(wiring: str) -> str:
    return stage10b.HEAR_VARIANT if wiring.endswith(SMALL) else stage10b.RUN_VARIANT


def test_world(name: str, wiring: str, quick: bool) -> Config:
    return stage10b.world(name, base_of(wiring), quick)


def starts_for(name: str, quick: bool, seed: int = TEST_SEED) -> Tuple[Starts, Starts, Starts]:
    """The choosing, reporting and reading starts of a world (the same for every wiring: the harm and the held seeker do
    not change how starts are drawn). ``seed``: stage 10b's test's by default; stage 10e gives its own."""
    select, report, read = windows(quick)
    cfg = test_world(name, "grown", quick)
    starts = sample_starts(cfg, "cave", report[1], seed)
    take = lambda w: starts.take(np.arange(w[0] - 1, w[1]))  # noqa: E731
    return take(select), take(report), take(read)


def lives(cfg: Config, starts: Starts, spec: Mapping[str, Any], copies: int = 1, observe: Any = None, seed: int = TEST_SEED) -> Any:
    """``copies`` cells on every start (cell c's lives are rows c*n to c*n+n-1)."""
    n = len(starts)
    return simulate(cfg, starts.take(list(range(n)) * copies), spec, seed=seed, cell_ids=[NOISE_CELL_ID] * (n * copies), observe=observe)


def outcome(r: Any, rows: slice) -> Dict[str, np.ndarray]:
    return {"fitness": np.asarray(r.fitness[rows], dtype=float), "survived": np.asarray(r.survived[rows], dtype=float),
            "cause": np.asarray(r.death_cause[rows])}


def per_start(world: str, name: str, starts: Starts, o: Mapping[str, np.ndarray]) -> List[Dict[str, Any]]:
    return [{"world": world, "cell": name, "start": int(starts.index[i]), "fitness": float(o["fitness"][i]), "survived": int(o["survived"][i]),
             "cause": int(o["cause"][i])} for i in range(len(starts))]


def told(o: Mapping[str, np.ndarray]) -> Dict[str, float]:
    return {"fitness": float(o["fitness"].mean()), "survival": float(o["survived"].mean()), "burnt": float((o["cause"] == BURNT).mean()),
            "starved": float((o["cause"] == STARVED).mean())}


# --- bars -------------------------------------------------------------------------------------------------------------------

def rule_settings(cfg: Config, starts: Starts, kind: str, chosen: Sequence[Mapping[str, float]], seed: int = TEST_SEED) -> Dict[str, np.ndarray]:
    n = len(starts)
    spec: Dict[str, Any] = {"controller": kind, "rest_below": cfg.rest_below, "floor": stage10a.FLOOR, "alpha": 0.0}
    for k in chosen[0]:
        spec[k] = np.repeat(np.array([c[k] for c in chosen], dtype=np.float64), n)
    r = lives(cfg, starts, spec, len(chosen), seed=seed)
    shape = (len(chosen), n)
    return {"fitness": np.asarray(r.fitness, dtype=float).reshape(shape), "survived": np.asarray(r.survived, dtype=float).reshape(shape),
            "cause": np.asarray(r.death_cause).reshape(shape)}


def best_of(s: Mapping[str, np.ndarray]) -> int:
    return max(range(s["fitness"].shape[0]), key=lambda i: (s["fitness"][i].mean(), s["survived"][i].mean()))


CHAINS = ("circles", "loops")  # B10 then B11 (with sitting still and the reference generalist), and B13 then B14


def bars_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world, or one rule family in it (``chain``): sitting still, the reference generalist, and B10, B11, B13 and
    B14, each chosen on the choosing starts over stage 10a's grids (B11 with B10's motor settings, B14 with B13's), all
    reported on the reporting starts. ``seed`` in the job: the starts' and the lives' seed (stage 10b's test's by default)."""
    name, quick, seed = job["world"], job["quick"], job.get("seed", TEST_SEED)
    chains = (job["chain"],) if job.get("chain") else CHAINS
    cfg = test_world(name, "grown", quick)
    sel, rep, _ = starts_for(name, quick, seed)
    t0 = time.time()
    rows: List[Dict[str, Any]] = []
    out: Dict[str, Any] = {"world": name}
    firsts = (("still", {"controller": "still"}),
              ("reference", {"controller": "network", "mode": "fourier1", "genomes": np.repeat(stage10b.reference_genome()[None], len(rep), axis=0)}))
    for label, spec in (firsts if "circles" in chains else ()):
        o = outcome(lives(cfg, rep, spec, seed=seed), slice(None))
        rows += per_start(name, label, rep, o)
        out[label] = told(o)
    shaded = name == "shaded" and not quick
    plans = (("B10", "holdlevel", dict(stage10a.QUICK_B10 if quick else stage10a.B10_GRID), stage10a.B10_STEER_SHADED, stage10a.MOTOR_KEYS),
             ("B13", "loophold", dict(stage10a.QUICK_B13 if quick else stage10a.B13_GRID), stage10a.B13_STEER_SHADED, stage10a.LOOP_MOTOR_KEYS))
    for chain, (light, kind, grid, steer, motor_keys), (body, body_kind) in zip(CHAINS, plans, (("B11", "bodyrule"), ("B14", "loopbody"))):
        if chain not in chains:
            continue
        if shaded:
            grid["steer"] = steer
        c = stage10a.combos(grid)
        s = rule_settings(cfg, sel, kind, c, seed)
        i = best_of(s)
        o = {k: v[0] for k, v in rule_settings(cfg, rep, kind, [c[i]], seed).items()}
        rows += per_start(name, light, rep, o)
        out[light] = {**told(o), "setting": c[i], "select": float(s["fitness"][i].mean()), "select_survival": float(s["survived"][i].mean())}
        motor = {k: c[i][k] for k in motor_keys}
        cb = [{**motor, **b} for b in stage10a.combos(stage10a.QUICK_B11 if quick else stage10a.B11_GRID) if b["low"] <= b["target"]]
        sb = rule_settings(cfg, sel, body_kind, cb, seed)
        j = best_of(sb)
        ob = {k: v[0] for k, v in rule_settings(cfg, rep, body_kind, [cb[j]], seed).items()}
        rows += per_start(name, body, rep, ob)
        out[body] = {**told(ob), "setting": cb[j], "select": float(sb["fitness"][j].mean()), "select_survival": float(sb["survived"][j].mean())}
    out["seconds"] = time.time() - t0
    if len(chains) == len(CHAINS):
        bars_pick(out)
    print(f"{out['seconds']:7.0f}s {name} bars ({', '.join(chains)}) done", flush=True)
    return {"summary": out, "rows": rows}


def bars_pick(out: Dict[str, Any]) -> None:
    """The bars of a world: the better of B11 and B14, and of B10 and B13, by fitness on the choosing starts, then survival."""
    pick = lambda a, b: a if (out[a]["select"], out[a]["select_survival"]) >= (out[b]["select"], out[b]["select_survival"]) else b  # noqa: E731
    out["body_bar"], out["light_bar"] = pick("B11", "B14"), pick("B10", "B13")


# --- cells ------------------------------------------------------------------------------------------------------------------

def champions(out_root: Path, wiring: str) -> Dict[str, np.ndarray]:
    """A wiring's five champions, named "<wiring> <seed>", from the thirty runs (or stage 10c's for the richer masters)."""
    found = {}
    base = base_of(wiring)
    phase = "rich" if base in keeper.RICHER else "run"
    for seed in stage10b.SEEDS[phase][base]:
        path = out_root / phase / stage10b.run_dir(phase, base, seed, variant_of(wiring)) / "champion.json"
        if path.exists():
            found[f"{wiring} {seed}"] = np.asarray(json.loads(path.read_text())["genome"], dtype=np.float64)
    return found


def all_champions(out_root: Path, wirings: Sequence[str], partial: bool) -> Dict[str, Dict[str, np.ndarray]]:
    out = {w: champions(out_root, w) for w in wirings}
    short = {w: len(c) for w, c in out.items() if len(c) != len(stage10b.SEEDS["rich" if base_of(w) in keeper.RICHER else "run"][base_of(w)])}
    if short and not partial:
        raise SystemExit(f"not every run is in: {short}")
    return out


def network_spec(wiring: str, genomes: Sequence[np.ndarray], starts: int) -> Dict[str, Any]:
    return {"controller": "network", "mode": "k-" + base_of(wiring), "genomes": np.repeat(np.stack(genomes), starts, axis=0)}


def cells_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    name, quick, seed = job["world"], job["quick"], job.get("seed", TEST_SEED)
    _, rep, _ = starts_for(name, quick, seed)
    rows: List[Dict[str, Any]] = []
    t0 = time.time()
    if job.get("still", True):
        still = outcome(lives(test_world(name, "grown", quick), rep, {"controller": "still"}, seed=seed), slice(None))
        rows += per_start(name, "still", rep, still)
    for wiring, cells in job["champions"].items():
        if not cells:
            continue
        cfg = test_world(name, wiring, quick)
        r = simulate(cfg, rep.take(list(range(len(rep))) * len(cells)), network_spec(wiring, list(cells.values()), len(rep)), seed=seed,
                     cell_ids=[NOISE_CELL_ID] * (len(rep) * len(cells)))
        for c, cell_name in enumerate(cells):
            rows += per_start(name, cell_name, rep, outcome(r, slice(c * len(rep), (c + 1) * len(rep))))
        print(f"{time.time() - t0:7.0f}s {name} {wiring}: " + ", ".join(f"{float(np.mean(r.fitness[c * len(rep):(c + 1) * len(rep)])):.3f}"
                                                                         for c in range(len(cells))), flush=True)
    return {"rows": rows}


# --- readings ---------------------------------------------------------------------------------------------------------------

class Day:
    """Each life's mean light at its wall by day, its lifetime mean reserve and damage, the mean output of chosen
    neurons, and a histogram of each chosen neuron's output (an observer for ``simulate``)."""

    def __init__(self, cfg: Config, population: int, watched: Sequence[int]) -> None:
        self.cfg, self.watched = cfg, list(watched)
        self.ticks, self.light = np.zeros(population), np.zeros(population)
        self.alive_ticks, self.energy, self.damage = np.zeros(population), np.zeros(population), np.zeros(population)
        self.out_sum = np.zeros((population, len(self.watched)))
        self.hist = np.zeros((population, len(self.watched), BINS))

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        on = s["active"] & s["alive"]
        day = on & (daylight(self.cfg, s["time"]) > 0.0)
        self.ticks += day
        self.light += np.where(day, s["light"].mean(axis=1), 0.0)
        self.alive_ticks += on
        self.energy += np.where(on, s["energy"], 0.0)
        self.damage += np.where(on, s["damage"], 0.0)
        if self.watched:
            o = s["controller"].output[:, self.watched]
            self.out_sum += np.where(on[:, None], o, 0.0)
            b = np.minimum((o * BINS).astype(np.int64), BINS - 1)
            rows = np.flatnonzero(on)
            for k in range(len(self.watched)):  # each life appears once a tick, so a plain fancy-index add counts right
                self.hist[rows, k, b[rows, k]] += 1.0

    def light_by_day(self) -> np.ndarray:
        return self.light / np.maximum(self.ticks, 1.0)

    def means(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        n = np.maximum(self.alive_ticks, 1.0)
        return self.energy / n, self.damage / n, self.out_sum / n[:, None]

    def levels(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Each life's and neuron's median output, and its mean output below and above that median, from the histogram
        (bin centres; the error is at most half a bin)."""
        centres = (np.arange(BINS) + 0.5) / BINS
        cum = np.cumsum(self.hist, axis=2)
        total = np.maximum(cum[:, :, -1:], 1.0)
        mid = np.argmax(cum >= total / 2.0, axis=2)
        below = np.arange(BINS)[None, None, :] <= mid[:, :, None]
        def mean(mask: np.ndarray) -> np.ndarray:
            w = self.hist * mask
            return (w * centres).sum(axis=2) / np.maximum(w.sum(axis=2), 1.0)
        return centres[mid], mean(below), mean(~below)


class Altered(Network):
    """A wired cell lived with one thing changed, each a number a life: the body it senses (``body``: (P, 2), the reserve
    and the damage it is told in place of its own); the heard neurons' outputs replaced by two levels (``switch``:
    (median, low, high), each (P, H)), as the seeker hears them, the keeper's own links still taking the true outputs;
    or, for a master, its mix held (``mix``: (P, H), the mixing neurons' outputs: one, or three where the mix is shaped)."""

    def __init__(self, cfg: Config, params: Params, heard: Sequence[int], body: Optional[np.ndarray] = None,
                 switch: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None, mix: Optional[np.ndarray] = None) -> None:
        super().__init__(cfg, params)
        self.heard, self.fixed, self.switch, self.mix = list(heard), body, switch, mix
        self.keeper_rows = np.arange(params.bias.shape[1] - keeper.KEEPER, params.bias.shape[1])

    def body(self, energy: np.ndarray, damage: np.ndarray) -> None:
        self.state = (energy, damage) if self.fixed is None else (self.fixed[:, 0], self.fixed[:, 1])

    def beats(self, sensed: np.ndarray, tick: int) -> np.ndarray:
        if self.switch is None and self.mix is None:
            return super().beats(sensed, tick)
        drive = self.relative_input(sensed) if self.relative else sensed
        self.sensory[:, :self.n_wall] = self.params.gain[:, None] * drive
        second = self.params.wall2
        if second is not None:
            self.sensory[:, second:second + self.n_wall] = self.params.gain2[:, None] * drive
        inputs = self.sensory
        if self.reads_body:
            energy, damage = self.state
            inputs = inputs + (self.params.body[:, :, 0] * energy[:, None] + self.params.body[:, :, 1] * damage[:, None])
        acc = batched_matvec(self.Wt, self.output)
        if self.switch is not None and second is None:
            median, low, high = self.switch
            heard = self.output.copy()
            heard[:, self.heard] = np.where(self.output[:, self.heard] <= median, low, high)
            as_heard = batched_matvec(self.Wt, heard)
            as_heard[:, self.keeper_rows] = acc[:, self.keeper_rows]
            acc = as_heard
        self.y = self.y + (-self.y + acc + inputs) / self.params.tau
        self.output = sigmoid(self.y + self.params.bias)
        if second is not None:
            mine, other = self.output[:, :self.n_wall], self.output[:, second:second + self.n_wall]
            mx, h = self.params.mixer, 3 if self.params.shaped else 1
            v = self.output[:, mx:mx + h]
            if self.mix is not None:
                v = np.asarray(self.mix, dtype=np.float64).reshape(v.shape)
            elif self.switch is not None:
                median, low, high = self.switch
                v = np.where(v <= median[:, :h], low[:, :h], high[:, :h])
            if self.params.shaped:
                m = np.clip(v[:, 0:1] + (v[:, 1:2] - 0.5) * self.cos_t + (v[:, 2:3] - 0.5) * self.sin_t, 0.0, 1.0)
            else:
                m = v[:, 0:1]
            return other + m * (mine - other)
        return self.output[:, :self.n_wall]


def heard_neurons(cfg: Config, wiring: str) -> List[int]:
    """The neurons whose outputs cross to the seeker: the wire's one keeper neuron, every keeper neuron where links
    run from it, the master's mixer, none where nothing crosses."""
    wiring = base_of(wiring)
    at = keeper.layout(cfg, "k-" + wiring).neurons - keeper.KEEPER
    return {"apart": [], "wire": [at], "bolted": list(range(at, at + 4)), "grown": list(range(at, at + 4)), "one": list(range(at, at + 4)),
            "master": [at], "masterhears": [at], "mastershapes": [at, at + 1, at + 2]}[wiring]


def cut_links(cfg: Config, wiring: str, genome: np.ndarray) -> np.ndarray:
    """The genome with every link between the two systems at zero (``keeper.free_links``); the master has none."""
    lay = keeper.layout(cfg, "k-" + base_of(wiring))
    g = np.asarray(genome, dtype=np.float64).copy()
    for name in ("wire", "down", "up", "keeper_in", "keeper_out", "hear"):
        if name in lay.blocks:
            g[lay.blocks[name]] = 0.0
    return g


def readings_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world: every champion whole, told each fixed state, with its links cut (the master: its mix held at its
    lifetime mean), with its senses of the body held at their lifetime means, and with a two-level switch in place of what
    crosses; and each champion's seeker alone in the world without harm, beside the reference generalist."""
    name, quick = job["world"], job["quick"]
    _, _, rd = starts_for(name, quick)
    n = len(rd)
    t0 = time.time()
    out: Dict[str, Any] = {}
    for wiring, cells in job["champions"].items():
        if not cells:
            continue
        cfg = test_world(name, wiring, quick)
        genomes = list(cells.values())
        params = cell.decode(cfg, "k-" + base_of(wiring), np.repeat(np.stack(genomes), n, axis=0))
        heard = heard_neurons(cfg, wiring)
        batch = rd.take(list(range(n)) * len(genomes))
        ids = [NOISE_CELL_ID] * len(batch)

        def run(make: Any, watched: Sequence[int] = ()) -> Tuple[Any, Day]:
            day = Day(cfg, len(batch), watched)
            r = simulate(cfg, batch, {"controller": "made", "make": make}, seed=TEST_SEED, cell_ids=ids, observe=day)
            return r, day

        def summary(r: Any, day: Day) -> List[Dict[str, float]]:
            light = day.light_by_day()
            return [{"fitness": float(np.mean(r.fitness[c * n:(c + 1) * n])), "survival": float(np.mean(r.survived[c * n:(c + 1) * n])),
                     "light_by_day": float(np.mean(light[c * n:(c + 1) * n]))} for c in range(len(genomes))]

        whole, day = run(lambda c, p: Altered(c, params, heard), heard)
        e_mean, d_mean, o_mean = day.means()
        median, low, high = day.levels()
        res: Dict[str, Any] = {"cells": list(cells), "whole": summary(whole, day)}
        for label, (e, d) in TOLD.items():
            fixed = np.tile([e, d], (len(batch), 1)).astype(np.float64)
            res[f"told {label}"] = summary(*run(lambda c, p, fixed=fixed: Altered(c, params, heard, body=fixed)))
        if base_of(wiring) in ("master", "mastershapes"):  # no links between its systems: its mix held at its lifetime means
            res["links cut"] = summary(*run(lambda c, p: Altered(c, params, heard, mix=o_mean.copy())))
        else:
            cut = cell.decode(cfg, "k-" + base_of(wiring), np.repeat(np.stack([cut_links(cfg, wiring, g) for g in genomes]), n, axis=0))
            res["links cut"] = summary(*run(lambda c, p: Altered(c, cut, heard)))
        held = np.stack([e_mean, d_mean], axis=1)
        res["senses held"] = summary(*run(lambda c, p: Altered(c, params, heard, body=held)))
        if heard:
            res["switch"] = summary(*run(lambda c, p: Altered(c, params, heard, switch=(median, low, high))))
            res["switch_levels"] = {"median": np.round(median.reshape(len(genomes), n, -1).mean(axis=1), 4).tolist(),
                                    "low": np.round(low.reshape(len(genomes), n, -1).mean(axis=1), 4).tolist(),
                                    "high": np.round(high.reshape(len(genomes), n, -1).mean(axis=1), 4).tolist()}
        plain = stage8.world(name, quick)  # the seekers alone, without harm
        seekers = [seeker_genomes(cfg, wiring, g) for g in genomes]
        flat = [s for pair in seekers for s in pair] + [stage10b.reference_genome()]
        r = simulate(plain, rd.take(list(range(n)) * len(flat)), {"controller": "network", "mode": "fourier1", "genomes": np.repeat(np.stack(flat), n, axis=0)},
                     seed=TEST_SEED, cell_ids=[NOISE_CELL_ID] * (n * len(flat)))
        fit = np.asarray(r.fitness).reshape(len(flat), n).mean(axis=1)
        k = 0
        res["seeker alone"] = []
        for pair in seekers:
            res["seeker alone"].append([float(fit[k + j]) for j in range(len(pair))])
            k += len(pair)
        res["reference alone"] = float(fit[-1])
        out[wiring] = res
        print(f"{time.time() - t0:7.0f}s {name} {wiring}: whole " + ", ".join(f"{x['fitness']:.3f}" for x in res["whole"]) + "; links cut "
              + ", ".join(f"{x['fitness']:.3f}" for x in res["links cut"]) + "; senses held " + ", ".join(f"{x['fitness']:.3f}" for x in res["senses held"]), flush=True)
    return {"world": name, "readings": out}


def seeker_genomes(cfg: Config, wiring: str, genome: np.ndarray) -> List[np.ndarray]:
    """A champion's seeker as a cell of one system: the bolted wiring's is the reference; the master's are its two."""
    lay = keeper.layout(cfg, "k-" + base_of(wiring))
    if "seeker" not in lay.blocks:
        return [np.asarray(cfg.seeker, dtype=np.float64)]
    first = np.asarray(genome[lay.blocks["seeker"]], dtype=np.float64)
    if "seeker_b" not in lay.blocks:
        return [first]
    a = cell.layout(cfg, keeper.SPOKES).alpha.start
    return [first, np.insert(np.asarray(genome[lay.blocks["seeker_b"]], dtype=np.float64), a, first[a])]


# --- read -------------------------------------------------------------------------------------------------------------------

def load_rows(path: Path) -> Dict[Tuple[str, str], Dict[int, Tuple[float, int]]]:
    out: Dict[Tuple[str, str], Dict[int, Tuple[float, int]]] = {}
    with path.open() as f:
        for r in csv.DictReader(f):
            out.setdefault((r["world"], r["cell"]), {})[int(r["start"])] = (float(r["fitness"]), int(r["survived"]))
    return out


def series(rows: Mapping[Tuple[str, str], Mapping[int, Tuple[float, int]]], world: str, name: str) -> Tuple[np.ndarray, np.ndarray]:
    d = rows[(world, name)]
    keys = sorted(d)
    return np.array([d[k][0] for k in keys]), np.array([d[k][1] for k in keys], dtype=float)


def read(out_root: Path, quick: bool) -> Dict[str, Any]:
    bars = json.loads((out_root / "bars" / "summary.json").read_text())
    rows = {**load_rows(out_root / "bars" / "per_start.csv"), **{k: v for k, v in load_rows(out_root / "cells" / "per_start.csv").items() if k[1] != "still"}}
    again = load_rows(out_root / "cells" / "per_start.csv")
    for w in TRAINED:
        if again[(w, "still")] != rows[(w, "still")]:
            raise SystemExit(f"sitting still in {w} is not the bars' sitting still: the lives are not on the same starts with the same luck")
    resamples = 200 if quick else RESAMPLES
    names = {w: sorted({c for (_, c) in rows if c.startswith(w + " ")}) for w in WIRINGS}
    bar = {w: bars[w]["body_bar"] for w in TRAINED}
    out: Dict[str, Any] = {"bars": {w: {"body_bar": bar[w], "light_bar": bars[w]["light_bar"]} for w in TRAINED}, "cells": {}, "wirings": {}}
    key = 0
    for wiring, cells in names.items():
        for c in cells:
            entry: Dict[str, Any] = {}
            for w in TRAINED:
                f, s = series(rows, w, c)
                b, _ = series(rows, w, bar[w])
                st, _ = series(rows, w, "still")
                d, lo, hi = bootstrap_ci(f - b, key, resamples, seed=BOOTSTRAP_SEED)
                share = stage7.gap_share(f, b, st, resamples, key + 1, BOOTSTRAP_SEED)
                key += 2
                entry[w] = {"fitness": float(f.mean()), "survival": float(s.mean()), "less_bar": d, "low": lo, "high": hi, "gap_share": share[0],
                            "job": share[0] >= JOB}
            entry["mean"] = float(np.mean([entry[w]["fitness"] for w in TRAINED]))
            entry["job_everywhere"] = all(entry[w]["job"] for w in TRAINED)
            out["cells"][c] = entry
        ranked = sorted(cells, key=lambda c: out["cells"][c]["mean"])
        out["wirings"][wiring] = {"median": ranked[len(ranked) // 2] if ranked else None, "cells": ranked,
                                  "doing_the_job": sum(out["cells"][c]["job_everywhere"] for c in cells)}

    def mean_over(c: str) -> np.ndarray:
        return np.mean([series(rows, w, c)[0] for w in TRAINED], axis=0)

    def versus(a: str, b: str) -> Dict[str, Any]:
        nonlocal key
        d, lo, hi = bootstrap_ci(mean_over(out["wirings"][a]["median"]) - mean_over(out["wirings"][b]["median"]), key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"less": d, "low": lo, "high": hi, "beats": lo > 0.0}

    med = {w: out["wirings"][w]["median"] for w in WIRINGS}
    out["pairs"] = {f"{a} vs {b}": versus(a, b) for i, a in enumerate(WIRINGS) for b in WIRINGS[i + 1:] if med[a] and med[b]}
    k_holds = out["wirings"]["grown"]["doing_the_job"] >= 3
    t = {b: versus("grown", b) for b in ("bolted", "wire", "master")}
    out["K"] = {"holds": k_holds, "grown_doing_the_job": out["wirings"]["grown"]["doing_the_job"]}
    out["T"] = {**{f"grown vs {b}": t[b] for b in t}, "holds": all(v["beats"] for v in t.values())}
    cell_of = lambda w: out["cells"][med[w]]  # noqa: E731
    apart_home = cell_of("apart")["home"]
    out["predictions"] = [
        {"number": 1, "text": "apart fails: its median champion closes less than half of the bar's gap at home and survives on fewer than half of its starts under the spot",
         "holds": apart_home["gap_share"] < 0.5 and cell_of("apart")["spot"]["survival"] < 0.5},
        {"number": 2, "text": "wire's median champion survives on at least 0.9 of its starts at home", "holds": cell_of("wire")["home"]["survival"] >= 0.9},
        {"number": 3, "text": "K holds", "holds": k_holds},
        {"number": 4, "text": "grown beats bolted", "holds": t["bolted"]["beats"]},
        {"number": 5, "text": "grown does not beat wire", "holds": not t["wire"]["beats"]},
        {"number": 6, "text": "grown beats the master, and the master's median champion closes less than 0.9 of the bar's gap at home",
         "holds": t["master"]["beats"] and cell_of("master")["home"]["gap_share"] < JOB},
        {"number": 7, "text": "one is level with grown: their median champions differ by less than 0.05 in mean fitness",
         "holds": abs(cell_of("one")["mean"] - cell_of("grown")["mean"]) < 0.05},
    ]
    readings = out_root / "readings" / "summary.json"
    if readings.exists():
        rd = json.loads(readings.read_text())
        _, _, read_window = windows(quick)
        for w in TRAINED:
            for wiring, res in rd[w].items():
                for c_index, c in enumerate(res["cells"]):
                    f = rows[(w, c)]
                    expect = float(np.mean([f[k][0] for k in sorted(f) if read_window[0] <= k <= read_window[1]]))
                    if abs(expect - res["whole"][c_index]["fitness"]) > 1e-12:
                        raise SystemExit(f"{c} in {w}: the readings' whole lives are not the test's ({res['whole'][c_index]['fitness']} against {expect})")
        switch = []
        for c_index, c in enumerate(names["grown"]):
            whole = np.mean([rd[w]["grown"]["whole"][c_index]["fitness"] for w in TRAINED])
            cut = np.mean([rd[w]["grown"]["links cut"][c_index]["fitness"] for w in TRAINED])
            sw = np.mean([rd[w]["grown"]["switch"][c_index]["fitness"] for w in TRAINED])
            worth = whole - cut
            switch.append({"cell": c, "whole": float(whole), "links cut": float(cut), "switch": float(sw), "worth": float(worth),
                           "kept": float((sw - cut) / worth) if worth > 0 else math.nan})
        out["switch_in_grown"] = switch
        out["predictions"].append({"number": 8, "text": "what crosses in grown's champions is a switch, in at least 3 of the 5",
                                   "holds": sum(1 for s in switch if s["kept"] >= JOB) >= 3})
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for w in WIRINGS:
        m = med[w]
        if m:
            c = out["cells"][m]
            print(f"{w:7s} median {m}: mean {c['mean']:.3f}; " + "; ".join(f"{x} {c[x]['fitness']:.3f} ({c[x]['survival']:.0%}, share {c[x]['gap_share']:.2f})"
                                                                         for x in TRAINED) + f"; doing the job everywhere: {out['wirings'][w]['doing_the_job']} of 5", flush=True)
    print(f"K: {out['K']}; T: {out['T']['holds']} " + json.dumps({k: round(v['less'], 3) for k, v in out['T'].items() if k != 'holds'}), flush=True)
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


# --- the parts --------------------------------------------------------------------------------------------------------------

PARTS = ("bars", "cells", "readings")
FNS = {"bars": bars_job, "cells": cells_job, "readings": readings_job}


def jobs_for(part: str, quick: bool, champs: Mapping[str, Mapping[str, np.ndarray]], split: bool) -> List[Dict[str, Any]]:
    """A part's jobs: a world each, or (``split``) a world and rule family (the bars) or a world and wiring (the cells, with
    sitting still a job of its own, and the readings). Splitting changes no life."""
    if not split:
        return [{"world": w, "quick": quick, "champions": champs} for w in TRAINED]
    if part == "bars":
        return [{"world": w, "quick": quick, "chain": c} for w in TRAINED for c in CHAINS]
    jobs = [{"world": w, "quick": quick, "champions": {wiring: champs[wiring]}, "still": False} for w in TRAINED for wiring in champs if champs[wiring]]
    if part == "cells":
        jobs += [{"world": w, "quick": quick, "champions": {}, "still": True} for w in TRAINED]
    return jobs


def combine(part: str, results: Sequence[Mapping[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    rows = [r for res in results for r in res.get("rows", [])]
    if part == "bars":
        summary: Dict[str, Any] = {}
        for res in results:
            summary.setdefault(res["summary"]["world"], {"world": res["summary"]["world"]}).update(
                {k: v for k, v in res["summary"].items() if k != "seconds"})
        for out in summary.values():
            bars_pick(out)
        return rows, summary
    if part == "readings":
        summary = {}
        for res in results:
            summary.setdefault(res["world"], {}).update(res["readings"])
        return rows, summary
    return rows, {"worlds": list(TRAINED)}


def write_part(part: str, out_root: Path, rows: List[Dict[str, Any]], summary: Mapping[str, Any], manifest: Dict[str, Any], seconds: float, workers: int) -> None:
    out = out_root / part
    out.mkdir(parents=True, exist_ok=True)
    if part in ("bars", "cells"):
        write_csv(out / "per_start.csv", ROW_COLUMNS, sorted(rows, key=lambda r: (TRAINED.index(r["world"]), r["cell"], r["start"])))
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=seconds, workers=workers)
    write_manifest(out / "manifest.json", manifest)


def part_manifest(part: str, out_root: Path, quick: bool, wirings: Sequence[str], champs: Mapping[str, Mapping[str, np.ndarray]], split: bool) -> Dict[str, Any]:
    return build_manifest(protocol=f"stage10b/test/{part}", settings={"part": part, "select": list(windows(quick)[0]), "report": list(windows(quick)[1]),
                                                                       "read": list(windows(quick)[2]), "worlds": list(TRAINED), "wirings": list(wirings),
                                                                       "champions": {w: list(c) for w, c in champs.items()} if part != "bars" else None,
                                                                       "split": split, "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                          seeds=[TEST_SEED, BOOTSTRAP_SEED], extra={"out": str(out_root / part)})


def runs_root(out_root: Path) -> Path:
    return stage10b.DEFAULT_OUT if out_root == DEFAULT_OUT else out_root.parent


def run_parts(parts: Sequence[str], out_root: Path, workers: int, quick: bool, wirings: Sequence[str], partial: bool, split: bool) -> Dict[str, Any]:
    """Every job of the parts named in one pool, the longest first (the bars, then the readings, then the cells); then each
    part's files, as the part alone would write them."""
    champs = all_champions(runs_root(out_root), wirings, partial) if any(p != "bars" for p in parts) else {}
    manifests = {p: part_manifest(p, out_root, quick, wirings, champs, split) for p in parts}
    jobs = [(p, j) for p in parts for j in jobs_for(p, quick, champs, split)]
    order = {"bars": 0, "readings": 1, "cells": 2}
    jobs.sort(key=lambda pj: order[pj[0]])
    t0 = time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(FNS[p], j) for p, j in jobs]
            results = [f.result() for f in futures]
    else:
        results = [FNS[p](j) for p, j in jobs]
    out: Dict[str, Any] = {}
    for p in parts:
        rows, summary = combine(p, [r for (q, _), r in zip(jobs, results) if q == p])
        write_part(p, out_root, rows, summary, manifests[p], time.time() - t0, workers)
        out[p] = summary
    return out


def run_part(part: str, out_root: Path, workers: int, quick: bool, wirings: Sequence[str], partial: bool, split: bool = False) -> Dict[str, Any]:
    return run_parts((part,), out_root, workers, quick, wirings, partial, split)[part]


# --- stage 10c: the richer masters (plan §20) -------------------------------------------------------------------------------

RICH_OUT = "test10c"


def rich_root(out_root: Path) -> Path:
    return out_root.parent / RICH_OUT


def read_rich(out_root: Path, quick: bool) -> Dict[str, Any]:
    """Stage 10c's criteria and predictions (plan §20): each richer master's median champion against stage 10b's master's,
    on the same starts, with the bars of stage 10b's test."""
    rich = rich_root(out_root)
    bars = json.loads((out_root / "bars" / "summary.json").read_text())
    base = load_rows(out_root / "bars" / "per_start.csv")
    rows = {**base, **{k: v for k, v in load_rows(out_root / "cells" / "per_start.csv").items() if k[1].startswith("master ")},
            **{k: v for k, v in load_rows(rich / "cells" / "per_start.csv").items() if k[1] != "still"}}
    again = load_rows(rich / "cells" / "per_start.csv")
    for w in TRAINED:
        if again[(w, "still")] != base[(w, "still")]:
            raise SystemExit(f"sitting still in {w} is not stage 10b's: the lives are not on the same starts with the same luck")
    resamples = 200 if quick else RESAMPLES
    bar = {w: bars[w]["body_bar"] for w in TRAINED}
    out: Dict[str, Any] = {"cells": {}, "wirings": {}}
    key = 1000
    for wiring in ("master",) + keeper.RICHER:
        cells = sorted({c for (_, c) in rows if c.startswith(wiring + " ")})
        for c in cells:
            entry: Dict[str, Any] = {}
            for w in TRAINED:
                f, sv = series(rows, w, c)
                b, _ = series(rows, w, bar[w])
                st, _ = series(rows, w, "still")
                share = stage7.gap_share(f, b, st, resamples, key, BOOTSTRAP_SEED)
                key += 1
                entry[w] = {"fitness": float(f.mean()), "survival": float(sv.mean()), "gap_share": share[0], "job": share[0] >= JOB}
            entry["mean"] = float(np.mean([entry[w]["fitness"] for w in TRAINED]))
            entry["job_everywhere"] = all(entry[w]["job"] for w in TRAINED)
            out["cells"][c] = entry
        ranked = sorted(cells, key=lambda c: out["cells"][c]["mean"])
        out["wirings"][wiring] = {"median": ranked[len(ranked) // 2], "cells": ranked, "doing_the_job": sum(out["cells"][c]["job_everywhere"] for c in cells)}

    def mean_over(c: str) -> np.ndarray:
        return np.mean([series(rows, w, c)[0] for w in TRAINED], axis=0)

    r = {}
    for wiring in keeper.RICHER:
        d, lo, hi = bootstrap_ci(mean_over(out["wirings"][wiring]["median"]) - mean_over(out["wirings"]["master"]["median"]), key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        r[wiring] = {"less": d, "low": lo, "high": hi, "beats": lo > 0.0}
    out["R1"], out["R2"] = r["masterhears"], r["mastershapes"]
    out["K"] = {w: {"doing_the_job": out["wirings"][w]["doing_the_job"], "holds": out["wirings"][w]["doing_the_job"] >= 3} for w in keeper.RICHER}
    rd = json.loads((rich / "readings" / "summary.json").read_text())
    worth = [float(np.mean([rd[w]["masterhears"]["whole"][i]["fitness"] - rd[w]["masterhears"]["links cut"][i]["fitness"] for w in TRAINED]))
             for i in range(len(rd[TRAINED[0]]["masterhears"]["cells"]))]
    out["hearing_worth"] = worth
    out["predictions"] = [
        {"number": 1, "text": "R1 holds: masterhears's median champion beats the master's", "holds": out["R1"]["beats"]},
        {"number": 2, "text": "R2 fails: mastershapes's median champion does not beat the master's", "holds": not out["R2"]["beats"]},
        {"number": 3, "text": "K' fails for both", "holds": not out["K"]["masterhears"]["holds"] and not out["K"]["mastershapes"]["holds"]},
        {"number": 4, "text": "in masterhears, cutting its links from the swimmers costs its champions at least 0.05 over the four worlds",
         "holds": float(np.mean(worth)) >= 0.05},
    ]
    (rich / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for w in ("master",) + keeper.RICHER:
        m = out["wirings"][w]["median"]
        c = out["cells"][m]
        print(f"{w:12s} median {m}: mean {c['mean']:.3f}; " + "; ".join(f"{x} {c[x]['fitness']:.3f} ({c[x]['survival']:.0%}, share {c[x]['gap_share']:.2f})"
                                                                       for x in TRAINED) + f"; doing the job everywhere: {out['wirings'][w]['doing_the_job']} of 5", flush=True)
    for name in ("R1", "R2"):
        v = out[name]
        print(f"{name}: {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}] {'holds' if v['beats'] else 'fails'}", flush=True)
    print(f"what masterhears's champions hear is worth {np.round(worth, 3).tolist()}", flush=True)
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


# --- stage 10d: masterhears, its hearing links started small (plan §21) -------------------------------------------------------

SMALL_OUT, SMALL_WIRING = "test10d", "masterhears" + SMALL


def small_root(out_root: Path) -> Path:
    return out_root.parent / SMALL_OUT


def read_small(out_root: Path, quick: bool) -> Dict[str, Any]:
    """Stage 10d's criteria and predictions (plan §21): masterhears searched with its hearing links started small,
    against stage 10c's masterhears and stage 10b's master, on the same starts."""
    small, rich = small_root(out_root), rich_root(out_root)
    bars = json.loads((out_root / "bars" / "summary.json").read_text())
    base = load_rows(out_root / "bars" / "per_start.csv")
    rows = {**base, **{k: v for k, v in load_rows(out_root / "cells" / "per_start.csv").items() if k[1].startswith("master ")},
            **{k: v for k, v in load_rows(rich / "cells" / "per_start.csv").items() if k[1].startswith("masterhears ")},
            **{k: v for k, v in load_rows(small / "cells" / "per_start.csv").items() if k[1] != "still"}}
    again = load_rows(small / "cells" / "per_start.csv")
    for w in TRAINED:
        if again[(w, "still")] != base[(w, "still")]:
            raise SystemExit(f"sitting still in {w} is not stage 10b's: the lives are not on the same starts with the same luck")
    resamples = 200 if quick else RESAMPLES
    bar = {w: bars[w]["body_bar"] for w in TRAINED}
    out: Dict[str, Any] = {"cells": {}, "wirings": {}}
    key = 2000
    for wiring in ("master", "masterhears", SMALL_WIRING):
        cells = sorted({c for (_, c) in rows if c.startswith(wiring + " ")})
        for c in cells:
            entry: Dict[str, Any] = {}
            for w in TRAINED:
                f, sv = series(rows, w, c)
                b, _ = series(rows, w, bar[w])
                st, _ = series(rows, w, "still")
                share = stage7.gap_share(f, b, st, resamples, key, BOOTSTRAP_SEED)
                key += 1
                entry[w] = {"fitness": float(f.mean()), "survival": float(sv.mean()), "gap_share": share[0], "job": share[0] >= JOB}
            entry["mean"] = float(np.mean([entry[w]["fitness"] for w in TRAINED]))
            entry["job_everywhere"] = all(entry[w]["job"] for w in TRAINED)
            out["cells"][c] = entry
        ranked = sorted(cells, key=lambda c: out["cells"][c]["mean"])
        out["wirings"][wiring] = {"median": ranked[len(ranked) // 2], "cells": ranked, "doing_the_job": sum(out["cells"][c]["job_everywhere"] for c in cells)}

    def mean_over(c: str) -> np.ndarray:
        return np.mean([series(rows, w, c)[0] for w in TRAINED], axis=0)

    def versus(a: str, b: str) -> Dict[str, Any]:
        nonlocal key
        d, lo, hi = bootstrap_ci(mean_over(out["wirings"][a]["median"]) - mean_over(out["wirings"][b]["median"]), key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"less": d, "low": lo, "high": hi, "beats": lo > 0.0}

    out["H1"] = versus(SMALL_WIRING, "masterhears")
    out["R1"] = versus(SMALL_WIRING, "master")
    rd = json.loads((small / "readings" / "summary.json").read_text())
    n = len(rd[TRAINED[0]][SMALL_WIRING]["cells"])
    def loss(key_: str) -> float:
        return float(np.mean([np.mean([rd[w][SMALL_WIRING]["whole"][i]["fitness"] - rd[w][SMALL_WIRING][key_][i]["fitness"] for w in TRAINED]) for i in range(n)]))
    losses = {k: loss(k) for k in ("told hungry", "told full", "told hungry, hurt", "told full, hurt", "senses held")}
    out["H2"] = {"losses": losses, "holds": min(losses.values()) >= 0.1}
    out["hearing_worth"] = loss("links cut")
    gap = out["cells"][out["wirings"][SMALL_WIRING]["median"]]["mean"] - out["cells"][out["wirings"]["master"]["median"]]["mean"]
    out["predictions"] = [
        {"number": 1, "text": "H1 and H2 hold: the large first step was the cause", "holds": out["H1"]["beats"] and out["H2"]["holds"]},
        {"number": 2, "text": "R1 fails: hearing adds nothing over the master", "holds": not out["R1"]["beats"]},
        {"number": 3, "text": "what it hears is worth less than 0.05", "holds": out["hearing_worth"] < 0.05},
        {"number": 4, "text": "its median is within 0.05 of the master's", "holds": abs(gap) < 0.05},
    ]
    (small / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for w in ("master", "masterhears", SMALL_WIRING):
        m = out["wirings"][w]["median"]
        c = out["cells"][m]
        print(f"{w:18s} median {m}: mean {c['mean']:.3f}; " + "; ".join(f"{x} {c[x]['fitness']:.3f} ({c[x]['survival']:.0%}, share {c[x]['gap_share']:.2f})"
                                                                             for x in TRAINED) + f"; its five: {[round(out['cells'][x]['mean'], 3) for x in out['wirings'][w]['cells']]}", flush=True)
    for name in ("H1", "R1"):
        v = out[name]
        print(f"{name}: {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}] {'holds' if v['beats'] else 'fails'}", flush=True)
    print(f"H2: {'holds' if out['H2']['holds'] else 'fails'}: losses {json.dumps({k: round(v, 3) for k, v in losses.items()})}; what it hears is worth {out['hearing_worth']:+.3f}", flush=True)
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def run_name(spec: str) -> str:
    """A pod's runs leave no champion here (cloud/launch_stage8b.sh): the test's files are checked when read."""
    return ""


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["bars", "cells", "readings", "all", "read", "rich", "read-rich", "small", "read-small"],
                        help="all: the bars, the cells and the readings in one pool, split by world and wiring (the pod's way)")
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="ignored: the pod runner passes it")
    parser.add_argument("--workers", type=int, default=1, help="the worlds spread over this many processes")
    parser.add_argument("--wirings", nargs="+", choices=list(WIRINGS), default=list(WIRINGS))
    parser.add_argument("--partial", action="store_true", help="run on the champions there are (a check, not the test)")
    parser.add_argument("--quick", action="store_true", help="the smoke test: short days, few starts, tiny grids; not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    if args.part == "all":
        return run_parts(PARTS, args.out, args.workers, args.quick, args.wirings, args.partial, split=True)
    if args.part == "rich":  # stage 10c: the richer masters' cells and readings, beside stage 10b's test
        return run_parts(("cells", "readings"), rich_root(args.out), args.workers, args.quick, list(keeper.RICHER), args.partial, split=True)
    if args.part == "read-rich":
        return read_rich(args.out, args.quick)
    if args.part == "small":  # stage 10d: masterhears searched with its hearing links started small
        return run_parts(("cells", "readings"), small_root(args.out), args.workers, args.quick, [SMALL_WIRING], args.partial, split=True)
    if args.part == "read-small":
        return read_small(args.out, args.quick)
    return run_part(args.part, args.out, args.workers, args.quick, args.wirings, args.partial)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
