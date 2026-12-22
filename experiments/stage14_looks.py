"""Stage 14's two looks (docs/prereg/stage14.md), on the reference simulator.

Parts:
  ``sockets``  the exact body rule's decision written into the reference swimmer at each place it could enter (the
               senses, the wall, the core, the beats), in the four trained worlds under both harms.
  ``readers``  three cells' states recorded once a minute by day, for linear readers of the world, the shading and the
               light's level.
  ``read``     both looks' measures and the eleven predictions.
  ``confirm``  the follow-up (plan §8): the look's one write, the senses reversed, on every reporting start of stage
               10b's test, on the reference generalist and the best generalist; ``read-confirm`` reads it.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage14_looks --part sockets --workers 2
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

from experiments import stage7, stage8, stage10b
from experiments import stage10b_test as test
from experiments.stage1 import bootstrap_ci
from protocell import cell
from protocell.cell import Params
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import BURNT, STARVED, Network, simulate
from protocell.tables import write_csv
from protocell.world import Starts, daylight, sample_starts

TRAINED = test.TRAINED
SEED = test.TEST_SEED  # stage 10b's test's starts and luck
CHOOSE, REPORT = (1, 16), (51, 82)  # the sockets' starts: 1-16 choose each site's write, 51-82 report
FIT, CHECK = (1, 16), (51, 66)  # the readers' lives: fitted on starts 1-16, tested on 51-66
FULL, BAND = 0.98, 0.02  # the body rule's feeding levels, as every bar chose them (docs/data/stage10b/test/bars)
HURTS = (0.3, 0.7)  # the hurt level: D100's hand-built warning, and the rule's own
ACTS = 0.5  # a signal acts at a site in a world when it closes this share of the gap from the untouched swimmer to the bar
WIRE = Path("docs/data/stage10b/look/avoid.json")  # D100's wire to the eight core neurons
BLOCK = 11  # candidates in a job
EVERY, MEMORY = 60, 600  # the readers: a sample a minute, and the running mean's time constant in ticks
RIDGE = 1e-3
DEFAULT_OUT = Path("docs/data/stage14")
SITES = ("senses", "wall", "core neuron", "core wire", "beats")
BARS = Path("docs/data/stage10b/test/bars")
# the readers' cells: (label, mode, where its genome is, harm)
CELLS = (("generalist 8219", "fourier1", stage10b.REFERENCE, False),
         ("grown 10135", "k-grown", Path("docs/data/stage10b/run/grown-steps-10135/champion.json"), True),
         ("master 10151", "k-master", Path("docs/data/stage10b/run/master-steps-10151/champion.json"), True))


# --- look A: the sockets --------------------------------------------------------------------------------------------------

class Written(Network):
    """The swimmer with the body rule's decision written in. Each life has its own write, applied only while the decision
    is "go dim": the cell is not feeding (its reserve reached ``FULL`` and has not yet fallen ``BAND`` below it) or is hurt
    (its damage is at least ``hurt``), exactly as ``protocell.sim.BodyRule`` decides. The writes: ``write_in`` (P, M) is
    added to every neuron's input; ``sense`` (P,) multiplies what the wall takes in; ``beat`` (P,) multiplies the beats;
    ``flip`` (P,) makes each cilium beat as the one opposite would. ``off`` (P,) lives are never written."""

    def __init__(self, cfg: Config, params: Params, write_in: np.ndarray, sense: np.ndarray, beat: np.ndarray, flip: np.ndarray, hurt: np.ndarray,
                 off: np.ndarray) -> None:
        if cfg.sensing != "relative":
            raise ValueError("the written swimmer senses relative light")
        p, m = params.bias.shape
        super().__init__(cfg, Params(params.W, params.bias, params.tau, params.gain, params.alpha, body=np.zeros((p, m, 2))))
        self.write_in, self.sense, self.beat, self.flip, self.hurt, self.off = write_in, sense, beat, flip.astype(bool), hurt, off.astype(bool)
        self.feeding = np.ones(p, dtype=bool)
        self.low = np.zeros(p, dtype=bool)
        self.half = cfg.n_wall // 2

    def body(self, energy: np.ndarray, damage: np.ndarray) -> None:
        super().body(energy, damage)
        self.feeding = np.where(energy >= FULL, False, np.where(energy < FULL - BAND, True, self.feeding))
        self.low = (~self.feeding | (damage >= self.hurt)) & ~self.off

    def relative_input(self, sensed: np.ndarray) -> np.ndarray:
        return super().relative_input(sensed) * np.where(self.low, self.sense, 1.0)[:, None]

    def beats(self, sensed: np.ndarray, tick: int) -> np.ndarray:
        self.extra = np.where(self.low[:, None], self.write_in, 0.0)
        out = super().beats(sensed, tick) * np.where(self.low, self.beat, 1.0)[:, None]  # a new array: the network's own outputs stay
        turned = self.low & self.flip
        if turned.any():
            out[turned] = np.roll(out[turned], self.half, axis=1)
        return out


def candidates(cfg: Config, wire: Optional[np.ndarray] = None) -> List[Dict[str, Any]]:
    """The untouched swimmer, then every write at both hurt levels (plan §2). Each: its site, its name, the hurt level,
    and the write itself (``write_in`` (M,), ``sense``, ``beat``, ``flip``)."""
    n, k = cfg.n_wall, cfg.n_core
    m = n + k
    said = np.asarray(json.loads(WIRE.read_text())["said"], dtype=np.float64) if wire is None else np.asarray(wire, dtype=np.float64)
    zero = np.zeros(m)
    base = {"write_in": zero, "sense": 1.0, "beat": 1.0, "flip": False}
    writes: List[Tuple[str, str, Dict[str, Any]]] = [("senses", "blind", {"sense": 0.0}), ("senses", "reversed", {"sense": -1.0})]
    for c in (-4.0, -2.0, 2.0, 4.0):
        v = zero.copy()
        v[:n] = c
        writes.append(("wall", f"every wall neuron {c:+.0f}", {"write_in": v}))
    for j in range(k):
        for c in (-6.0, 6.0):
            v = zero.copy()
            v[n + j] = c
            writes.append(("core neuron", f"core neuron {j + 1} {c:+.0f}", {"write_in": v}))
    for a in (0.5, 1.0):
        v = zero.copy()
        v[n:] = a * said
        writes.append(("core wire", f"D100's wire x {a}", {"write_in": v}))
    writes += [("beats", "stop", {"beat": 0.0}), ("beats", "half", {"beat": 0.5}), ("beats", "reversed", {"flip": True})]
    out: List[Dict[str, Any]] = [{"site": "untouched", "name": "untouched", "hurt": float("inf"), "off": True, **base}]
    for hurt in HURTS:
        for site, name, w in writes:
            out.append({"site": site, "name": f"{name}, hurt at {hurt}", "hurt": hurt, "off": False, **base, **w})
    return out


def socket_starts(name: str, quick: bool) -> Tuple[Starts, List[int]]:
    """The choosing and the reporting starts of a world, as one batch, and their numbers."""
    choose, report = ((1, 2), (4, 5)) if quick else (CHOOSE, REPORT)
    cfg = test.test_world(name, "grown", quick)
    starts = sample_starts(cfg, "cave", report[1], SEED)
    idx = list(range(choose[0] - 1, choose[1])) + list(range(report[0] - 1, report[1]))
    return starts.take(idx), [i + 1 for i in idx]


def sockets_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world and a block of candidates, each on every choosing and reporting start; or (``plain``) the swimmer as the
    plain network, for the check."""
    name, quick = job["world"], job["quick"]
    cfg = test.test_world(name, "grown", quick)
    starts, numbers = socket_starts(name, quick)
    n = len(starts)
    t0 = time.time()
    genome = stage10b.reference_genome()
    rows: List[Dict[str, Any]] = []
    if job.get("plain"):
        r = simulate(cfg, starts, {"controller": "network", "mode": "fourier1", "genomes": np.repeat(genome[None], n, axis=0)}, seed=SEED,
                     cell_ids=[NOISE_CELL_ID] * n)
        block = [{"index": -1, "site": "plain", "name": "the plain network", "hurt": float("inf")}]
    else:
        block = job["candidates"]
        k = len(block)
        per_life = lambda key: np.repeat(np.array([c[key] for c in block], dtype=np.float64), n, axis=0)  # noqa: E731

        def make(c: Config, population: int) -> Written:
            params = cell.decode(c, "fourier1", np.repeat(genome[None], population, axis=0))
            return Written(c, params, per_life("write_in"), per_life("sense"), per_life("beat"), per_life("flip"), per_life("hurt"), per_life("off"))

        r = simulate(cfg, starts.take(list(range(n)) * k), {"controller": "made", "make": make}, seed=SEED, cell_ids=[NOISE_CELL_ID] * (n * k))
    for c, cand in enumerate(block):
        for i in range(n):
            p = c * n + i
            rows.append({"world": name, "candidate": cand["index"], "site": cand["site"], "name": cand["name"], "start": numbers[i],
                         "fitness": float(r.fitness[p]), "survived": int(r.survived[p]), "cause": int(r.death_cause[p])})
    print(f"{time.time() - t0:7.0f}s {name} {'plain' if job.get('plain') else 'candidates ' + str(block[0]['index']) + '-' + str(block[-1]['index'])}: done", flush=True)
    return {"rows": rows}


SOCKET_COLUMNS = ("world", "candidate", "site", "name", "start", "fitness", "survived", "cause")


def run_sockets(out_root: Path, workers: int, quick: bool) -> Path:
    cfg = test.test_world("home", "grown", quick)
    cands = candidates(cfg)
    for i, c in enumerate(cands):
        c["index"] = i
    if quick:
        cands = cands[:1] + [c for c in cands[1:] if c["hurt"] == HURTS[0] and c["name"].split(",")[0] in
                             ("reversed", "blind", "every wall neuron +2", "core neuron 1 +6", "D100's wire x 1.0", "stop")]
    blocks = [cands[i:i + BLOCK] for i in range(0, len(cands), BLOCK)]
    jobs = [{"world": w, "quick": quick, "candidates": b} for w in TRAINED for b in blocks] + [{"world": w, "quick": quick, "plain": True} for w in TRAINED]
    manifest = build_manifest(protocol="stage14/sockets", settings={"worlds": list(TRAINED), "choose": list(CHOOSE), "report": list(REPORT), "full": FULL,
                                                                    "band": BAND, "hurts": list(HURTS), "candidates": [[c["index"], c["site"], c["name"]] for c in cands],
                                                                    "cell": str(stage10b.REFERENCE), "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[SEED], extra={"out": str(out_root / "sockets")})
    t0 = time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(sockets_job, jobs))
    else:
        results = [sockets_job(j) for j in jobs]
    out = out_root / "sockets"
    out.mkdir(parents=True, exist_ok=True)
    rows = sorted((r for res in results for r in res["rows"]), key=lambda r: (TRAINED.index(r["world"]), r["candidate"], r["start"]))
    write_csv(out / "per_start.csv", SOCKET_COLUMNS, rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


# --- look B: the readers ------------------------------------------------------------------------------------------------------

class States:
    """Once every ``every`` ticks, for each cell that lives and has daylight: the outputs of the neurons ``rows``, now and
    as a running mean (time constant ``memory`` ticks); three summaries of what the wall takes in (the mean of the relative
    light over the wall, its size without its sign, and the size of its first mode across the wall), now and as a running
    mean; and the logarithm of the mean true light at the wall."""

    def __init__(self, cfg: Config, population: int, rows: Sequence[int], every: int, memory: float) -> None:
        self.cfg, self.rows, self.every, self.memory = cfg, list(rows), every, float(memory)
        self.x_mean: Optional[np.ndarray] = None
        self.s_mean: Optional[np.ndarray] = None
        self.life: List[np.ndarray] = []
        self.kept: List[np.ndarray] = []

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        c = s["controller"]
        n = self.cfg.n_wall
        x = c.output[:, self.rows]
        drive = c.sensory[:, :n] / c.params.gain[:, None]
        mean = drive.mean(axis=1)
        lop = np.hypot((drive * c.cos_t).mean(axis=1), (drive * c.sin_t).mean(axis=1)) * 2.0
        summ = np.stack([mean, np.abs(mean), lop], axis=1)
        if self.x_mean is None:
            self.x_mean, self.s_mean = x.copy(), summ.copy()
        else:
            self.x_mean += (x - self.x_mean) / self.memory
            self.s_mean += (summ - self.s_mean) / self.memory
        if (t + 1) % self.every:
            return
        take = np.flatnonzero(s["active"] & s["alive"] & (daylight(self.cfg, s["time"]) > 0.0))
        if take.size:
            level = np.log(s["light"][take].mean(axis=1) + 0.01)
            self.life.append(take)
            self.kept.append(np.concatenate([x[take], self.x_mean[take], summ[take], self.s_mean[take], level[:, None]], axis=1))


def reader_rows(cfg: Config, mode: str) -> List[int]:
    """Every neuron that is not a wall neuron: the core; with it the keeper's or the master's, and both swimmers' cores."""
    n, k = cfg.n_wall, cfg.n_core
    per = n + k
    if mode == "fourier1":
        return list(range(n, per))
    if mode == "k-master":
        return list(range(n, per)) + list(range(per + n, 2 * per + 4))
    return list(range(n, per + 4))


def readers_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One cell in one world: its states on the fitting and the testing lives."""
    name, quick, (label, mode, path, harm) = job["world"], job["quick"], job["cell"]
    fit, check = ((1, 2), (4, 5)) if quick else (FIT, CHECK)
    wiring = mode[2:] if mode.startswith("k-") else "grown"
    cfg = test.test_world(name, wiring, quick) if harm else stage8.world(name, quick)
    starts_all = sample_starts(test.test_world(name, "grown", quick), "cave", check[1], SEED)
    idx = list(range(fit[0] - 1, fit[1])) + list(range(check[0] - 1, check[1]))
    starts = starts_all.take(idx)
    n = len(starts)
    genome = np.asarray(json.loads(Path(path).read_text())["genome"], dtype=np.float64)
    rows = reader_rows(cfg, mode)
    obs = States(cfg, n, rows, 20 if quick else EVERY, 50.0 if quick else MEMORY)
    t0 = time.time()
    r = simulate(cfg, starts, {"controller": "network", "mode": mode, "genomes": np.repeat(genome[None], n, axis=0)}, seed=SEED, cell_ids=[NOISE_CELL_ID] * n,
                 observe=obs)
    life = np.concatenate(obs.life) if obs.life else np.zeros(0, dtype=np.int64)
    kept = np.concatenate(obs.kept) if obs.kept else np.zeros((0, 2 * len(rows) + 7))
    out = Path(job["out"]) / "readers"
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"{label.replace(' ', '-')}-{name}.npz", start=np.asarray([idx[i] + 1 for i in life], dtype=np.int16),
                        states=kept.astype(np.float32), neurons=np.int16(len(rows)))
    print(f"{time.time() - t0:7.0f}s {label} {name}: {len(kept)} samples, {float(np.mean(r.survived)):.0%} of lives surviving", flush=True)
    return {"cell": label, "world": name, "samples": int(len(kept)), "survival": float(np.mean(r.survived))}


def run_readers(out_root: Path, workers: int, quick: bool) -> Path:
    jobs = [{"world": w, "quick": quick, "cell": c, "out": str(out_root)} for c in CELLS for w in TRAINED]
    manifest = build_manifest(protocol="stage14/readers", settings={"worlds": list(TRAINED), "fit": list(FIT), "check": list(CHECK), "every": EVERY, "memory": MEMORY,
                                                                    "cells": [[c[0], c[1], str(c[2]), c[3]] for c in CELLS],
                                                                    "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[SEED], extra={"out": str(out_root / "readers")})
    t0 = time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(readers_job, jobs))
    else:
        results = [readers_job(j) for j in jobs]
    out = out_root / "readers"
    (out / "recorded.json").write_text(json.dumps(results, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


# --- the follow-up: the one write on the whole test (plan §8) -------------------------------------------------------------

CONFIRM_CELLS = (("8219", stage10b.REFERENCE), ("8224", Path("docs/data/stage8d/extend/fourier1-8224/champion.json")))
CONFIRM_HURT = 0.7  # the look's chosen write: the senses reversed, hurt at 0.7
CONFIRM_SEED, RESAMPLES = 141, 10_000  # the bootstrap's
AGAINST = ("master 10151", "master 10153", "grown 10135")  # chapter 2's best cell, the master's median, grown's median
CELLS_10B = Path("docs/data/stage10b/test/cells/per_start.csv")


def confirm_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One cell in one world on the test's reporting starts: untouched, and with its senses reversed while the body rule
    says "go dim"."""
    name, quick, (label, path) = job["world"], job["quick"], job["cell"]
    cfg = test.test_world(name, "grown", quick)
    _, starts, _ = test.starts_for(name, quick)
    n = len(starts)
    genome = np.asarray(json.loads(Path(path).read_text())["genome"], dtype=np.float64)
    m = cfg.n_wall + cfg.n_core
    t0 = time.time()

    def make(c: Config, population: int) -> Written:
        params = cell.decode(c, "fourier1", np.repeat(genome[None], population, axis=0))
        two = lambda a, b: np.repeat(np.array([a, b], dtype=np.float64), n)  # noqa: E731  # the untouched lives, then the written
        return Written(c, params, np.zeros((2 * n, m)), two(1.0, -1.0), two(1.0, 1.0), two(0.0, 0.0), two(np.inf, CONFIRM_HURT), two(1.0, 0.0))

    r = simulate(cfg, starts.take(list(range(n)) * 2), {"controller": "made", "make": make}, seed=SEED, cell_ids=[NOISE_CELL_ID] * (2 * n))
    rows = [{"world": name, "cell": f"{label} {'written' if k else 'untouched'}", "start": int(starts.index[i]), "fitness": float(r.fitness[k * n + i]),
             "survived": int(r.survived[k * n + i]), "cause": int(r.death_cause[k * n + i])} for k in range(2) for i in range(n)]
    print(f"{time.time() - t0:7.0f}s {label} {name}: done", flush=True)
    return {"rows": rows}


def run_confirm(out_root: Path, workers: int, quick: bool) -> Path:
    jobs = [{"world": w, "quick": quick, "cell": c} for c in CONFIRM_CELLS for w in TRAINED]
    manifest = build_manifest(protocol="stage14/confirm", settings={"worlds": list(TRAINED), "report": list(test.REPORT), "write": "the senses reversed",
                                                                    "hurt": CONFIRM_HURT, "full": FULL, "band": BAND, "cells": [[c[0], str(c[1])] for c in CONFIRM_CELLS],
                                                                    "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[SEED, CONFIRM_SEED], extra={"out": str(out_root / "confirm")})
    t0 = time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(confirm_job, jobs))
    else:
        results = [confirm_job(j) for j in jobs]
    out = out_root / "confirm"
    out.mkdir(parents=True, exist_ok=True)
    rows = sorted((r for res in results for r in res["rows"]), key=lambda r: (TRAINED.index(r["world"]), r["cell"], r["start"]))
    write_csv(out / "per_start.csv", test.ROW_COLUMNS, rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


def read_confirm(out_root: Path, quick: bool, bars_root: Path = BARS, cells_10b: Path = CELLS_10B) -> Dict[str, Any]:
    ours = test.load_rows(out_root / "confirm" / "per_start.csv")
    resamples = 200 if quick else RESAMPLES
    out: Dict[str, Any] = {"check": {}, "cells": {}}
    look = out_root / "sockets" / "per_start.csv"
    if look.exists() and not quick:  # 8219's lives on the look's reporting starts are the look's
        want = {"untouched": "8219 untouched", f"reversed, hurt at {CONFIRM_HURT}": "8219 written"}
        same = 0
        for r in _rows(look):
            if r["site"] in ("untouched", "senses") and r["name"] in want and int(r["start"]) >= REPORT[0]:
                f, _ = ours[(r["world"], want[r["name"]])][int(r["start"])]
                if f"{f:.12g}" != f"{float(r['fitness']):.12g}":
                    raise SystemExit(f"{want[r['name']]} on start {r['start']} in {r['world']} is not the look's life")
                same += 1
        out["check"]["equal_to_the_look"] = same
    have_bars = (bars_root / "summary.json").exists()
    rows = dict(ours)
    bar: Dict[str, str] = {}
    if have_bars:
        bars = json.loads((bars_root / "summary.json").read_text())
        rows.update(test.load_rows(bars_root / "per_start.csv"))
        rows.update({k: v for k, v in test.load_rows(cells_10b).items() if k[1] in AGAINST})
        bar = {w: bars[w]["body_bar"] for w in TRAINED}
        for w in TRAINED:  # untouched 8219 is the test's reference generalist
            if rows[(w, "reference")] != ours[(w, "8219 untouched")]:
                raise SystemExit(f"the untouched 8219 in {w} is not the test's record of the reference generalist")
        out["check"]["untouched_8219_is_the_tests_reference"] = True
    key = 0
    names = sorted({c for (_, c) in ours})
    for c in names:
        entry: Dict[str, Any] = {}
        for w in TRAINED:
            f, sv = test.series(rows, w, c)
            entry[w] = {"fitness": float(f.mean()), "survival": float(sv.mean())}
            if have_bars:
                b, _ = test.series(rows, w, bar[w])
                st, _ = test.series(rows, w, "still")
                share = stage7.gap_share(f, b, st, resamples, key, CONFIRM_SEED)
                key += 1
                entry[w].update({"bar": float(b.mean()), "gap_share": share[0], "low": share[1], "high": share[2], "job": share[0] >= test.JOB})
        entry["mean"] = float(np.mean([entry[w]["fitness"] for w in TRAINED]))
        out["cells"][c] = entry

    def mean_over(c: str) -> np.ndarray:
        return np.mean([test.series(rows, w, c)[0] for w in TRAINED], axis=0)

    def versus(a: str, b: str) -> Dict[str, Any]:
        nonlocal key
        d, lo, hi = bootstrap_ci(mean_over(a) - mean_over(b), key, resamples, seed=CONFIRM_SEED)
        key += 1
        return {"less": d, "low": lo, "high": hi, "beats": lo > 0.0, "level": lo <= 0.0 <= hi}

    out["pairs"] = {"8224 written vs 8219 written": versus("8224 written", "8219 written")}
    if have_bars:
        out["pairs"].update({f"{c} vs {a}": versus(c, a) for c in ("8219 written", "8224 written") for a in AGAINST})
        w19 = out["cells"]["8219 written"]
        out["predictions"] = [
            {"number": 12, "text": "written 8219 does the bar's job at home, under the spot and when shaded, and not under flicker (share 0.80 to 0.90)",
             "holds": all(w19[w]["job"] for w in ("home", "spot", "shaded")) and 0.80 <= w19["flicker"]["gap_share"] < 0.90},
            {"number": 13, "text": "written 8219 is level with master 10151 and beats master 10153 and grown 10135",
             "holds": out["pairs"]["8219 written vs master 10151"]["level"] and out["pairs"]["8219 written vs master 10153"]["beats"]
             and out["pairs"]["8219 written vs grown 10135"]["beats"]},
            {"number": 14, "text": "written 8224 scores within 0.03 of written 8219", "holds": abs(out["pairs"]["8224 written vs 8219 written"]["less"]) < 0.03},
        ]
    (out_root / "confirm" / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"checks: {out['check']}")
    for c in names:
        e = out["cells"][c]
        print(f"{c:15s} mean {e['mean']:.3f}; " + "; ".join(
            f"{w} {e[w]['fitness']:.3f} ({e[w]['survival']:.0%}" + (f", {e[w]['gap_share']:.2f} [{e[w]['low']:.2f}, {e[w]['high']:.2f}])" if have_bars else ")") for w in TRAINED), flush=True)
    for k, v in out["pairs"].items():
        print(f"{k}: {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]", flush=True)
    for pr in out.get("predictions", []):
        print(f"prediction {pr['number']}: {'holds' if pr['holds'] else 'FAILS'}: {pr['text']}")
    return out


# --- the reading --------------------------------------------------------------------------------------------------------------

def _rows(path: Path) -> List[Dict[str, str]]:
    with path.open() as f:
        return list(csv.DictReader(f))


def read_sockets(out_root: Path, quick: bool, bars_root: Path = BARS) -> Dict[str, Any]:
    rows = _rows(out_root / "sockets" / "per_start.csv")
    choose, report = ((1, 2), (4, 5)) if quick else (CHOOSE, REPORT)
    fit: Dict[Tuple[int, str], Dict[int, Tuple[float, int, int]]] = {}
    meta: Dict[int, Tuple[str, str]] = {}
    for r in rows:
        fit.setdefault((int(r["candidate"]), r["world"]), {})[int(r["start"])] = (float(r["fitness"]), int(r["survived"]), int(r["cause"]))
        meta[int(r["candidate"])] = (r["site"], r["name"])
    for w in TRAINED:  # the written cell that is never written is the plain network
        if fit[(0, w)] != fit[(-1, w)]:
            raise SystemExit(f"the untouched written cell is not the plain network in {w}")
    out: Dict[str, Any] = {"check": {"untouched_is_plain": True}}
    bar_name, bar, recorded = {}, {}, 0
    if (bars_root / "summary.json").exists():
        bars = json.loads((bars_root / "summary.json").read_text())
        bar_rows: Dict[Tuple[str, str], Dict[int, float]] = {}
        for r in _rows(bars_root / "per_start.csv"):
            bar_rows.setdefault((r["world"], r["cell"]), {})[int(r["start"])] = float(r["fitness"])
        for w in TRAINED:
            bar_name[w] = bars[w]["body_bar"]
            bar[w] = float(np.mean([bar_rows[(w, bar_name[w])][s] for s in range(report[0], report[1] + 1)]))
            for s in range(report[0], report[1] + 1):  # the untouched swimmer's lives are the test's records of it
                recorded += 1
                if f"{bar_rows[(w, 'reference')][s]:.12g}" != f"{fit[(0, w)][s][0]:.12g}":
                    raise SystemExit(f"the untouched swimmer's life on start {s} in {w} is not the test's record")
        out["check"]["untouched_equals_test_records"] = recorded
    out["bars"] = {w: {"rule": bar_name.get(w), "fitness": bar.get(w)} for w in TRAINED}

    def mean(c: int, w: str, window: Tuple[int, int], k: int = 0) -> float:
        return float(np.mean([fit[(c, w)][s][k] for s in range(window[0], window[1] + 1)]))

    def cause(c: int, w: str, which: int) -> float:
        return float(np.mean([fit[(c, w)][s][2] == which for s in range(report[0], report[1] + 1)]))

    untouched = {w: mean(0, w, report) for w in TRAINED}
    out["untouched"] = {**untouched, "mean": float(np.mean(list(untouched.values())))}
    cands = sorted(c for c in meta if c > 0)
    table = {}
    for c in cands:
        site, name = meta[c]
        entry = {"site": site, "name": name, "choose_mean": float(np.mean([mean(c, w, choose) for w in TRAINED])),
                 "report_mean": float(np.mean([mean(c, w, report) for w in TRAINED]))}
        for w in TRAINED:
            f = mean(c, w, report)
            entry[w] = {"fitness": f, "survival": mean(c, w, report, 1), "burnt": cause(c, w, BURNT), "starved": cause(c, w, STARVED),
                        "share": (f - untouched[w]) / (bar[w] - untouched[w]) if w in bar else None}
        table[c] = entry
    out["candidates"] = {str(c): table[c] for c in cands}
    sites: Dict[str, Any] = {}
    for site in SITES:
        mine = [c for c in cands if meta[c][0] == site]
        if not mine:
            continue
        pick = max(mine, key=lambda c: table[c]["choose_mean"])
        by_world = {w: max(mine, key=lambda c, w=w: mean(c, w, choose)) for w in TRAINED}
        sites[site] = {"chosen": pick, "name": meta[pick][1], "mean": table[pick]["report_mean"],
                       "worlds": {w: table[pick][w] for w in TRAINED},
                       "acts": {w: (table[pick][w]["share"] is not None and table[pick][w]["share"] >= ACTS) for w in TRAINED},
                       "chosen_by_world": {w: {"candidate": by_world[w], "name": meta[by_world[w]][1], **table[by_world[w]][w]} for w in TRAINED}}
    out["sites"] = sites
    return out


def _fit_linear(x: np.ndarray, y: np.ndarray, weight: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Least squares on standardised columns with a constant, each sample weighted: the columns' means and spreads, and the
    coefficients (F + 1, T)."""
    mu = np.average(x, axis=0, weights=weight)
    sd = np.sqrt(np.average((x - mu) ** 2, axis=0, weights=weight))
    sd = np.where(sd > 1e-9, sd, 1.0)
    z = np.concatenate([(x - mu) / sd, np.ones((len(x), 1))], axis=1)
    zw = z * weight[:, None]
    penalty = RIDGE * weight.sum() * np.eye(z.shape[1])
    penalty[-1, -1] = 0.0  # the constant is not shrunk
    return mu, sd, np.linalg.solve(z.T @ zw + penalty, zw.T @ y)


def _apply(x: np.ndarray, mu: np.ndarray, sd: np.ndarray, beta: np.ndarray) -> np.ndarray:
    return np.concatenate([(x - mu) / sd, np.ones((len(x), 1))], axis=1) @ beta


def read_readers(out_root: Path, quick: bool) -> Dict[str, Any]:
    fit_w, check_w = ((1, 2), (4, 5)) if quick else (FIT, CHECK)
    out: Dict[str, Any] = {}
    for label, _, _, _ in CELLS:
        data = {}
        for w in TRAINED:
            z = np.load(out_root / "readers" / f"{label.replace(' ', '-')}-{w}.npz")
            data[w] = (z["start"].astype(int), z["states"].astype(np.float64), int(z["neurons"]))
        k = data[TRAINED[0]][2]
        sets = {"the cell now": list(range(k)), "the cell with ten minutes": list(range(2 * k)),
                "summaries now": list(range(2 * k, 2 * k + 3)), "summaries with ten minutes": list(range(2 * k, 2 * k + 6))}

        def split(window: Tuple[int, int]) -> Tuple[np.ndarray, np.ndarray]:
            xs, ws = [], []
            for i, w in enumerate(TRAINED):
                start, states, _ = data[w]
                m = (start >= window[0]) & (start <= window[1])
                xs.append(states[m])
                ws.append(np.full(int(m.sum()), i))
            return np.concatenate(xs), np.concatenate(ws)

        xf, wf = split(fit_w)
        xc, wc = split(check_w)
        entry: Dict[str, Any] = {"samples": {"fit": int(len(xf)), "check": int(len(xc)), "by_world_check": [int((wc == i).sum()) for i in range(4)]}}
        counts = np.array([max(1, (wf == i).sum()) for i in range(4)], dtype=np.float64)
        weight = 1.0 / counts[wf]
        shaded = TRAINED.index("shaded")
        for sname, cols in sets.items():
            res: Dict[str, Any] = {}
            mu, sd, beta = _fit_linear(xf[:, cols], np.eye(4)[wf], weight)
            pred = _apply(xc[:, cols], mu, sd, beta).argmax(axis=1)
            conf = np.array([[float(np.mean(pred[wc == i] == j)) if (wc == i).any() else float("nan") for j in range(4)] for i in range(4)])
            res["world"] = float(np.nanmean(np.diag(conf)))
            res["confusion"] = conf.tolist()
            yb = np.where(wf == shaded, 1.0, -1.0)
            wb = np.where(wf == shaded, 0.5 / max(1, (wf == shaded).sum()), 0.5 / max(1, (wf != shaded).sum()))
            mu, sd, beta = _fit_linear(xf[:, cols], yb[:, None], wb)
            pb = _apply(xc[:, cols], mu, sd, beta)[:, 0] > 0
            res["shaded"] = float(0.5 * (np.mean(pb[wc == shaded]) + np.mean(~pb[wc != shaded])))
            mu, sd, beta = _fit_linear(xf[:, cols], xf[:, -1:], weight)
            pl = _apply(xc[:, cols], mu, sd, beta)[:, 0]
            res["light_r2"] = float(1.0 - np.sum((xc[:, -1] - pl) ** 2) / np.sum((xc[:, -1] - xc[:, -1].mean()) ** 2))
            entry[sname] = res
        out[label] = entry
    return out


def read(out_root: Path, quick: bool, bars_root: Path = BARS) -> Dict[str, Any]:
    sockets, readers = read_sockets(out_root, quick, bars_root), read_readers(out_root, quick)
    s, gen = sockets["sites"], readers["generalist 8219"]
    acts = lambda site, worlds: site in s and all(s[site]["acts"][w] for w in worlds)  # noqa: E731
    table = sockets["candidates"]
    stop = [v for v in table.values() if v["site"] == "beats" and v["name"].startswith("stop")]
    best_site = max(s, key=lambda k: s[k]["mean"]) if s else None
    conf = np.array(gen["the cell with ten minutes"]["confusion"])
    pairs = {(TRAINED[i], TRAINED[j]): conf[i, j] + conf[j, i] for i in range(4) for j in range(i + 1, 4)}
    worst = max(pairs, key=pairs.get)
    early = sum(1 for k in s if f"hurt at {HURTS[0]}" in s[k]["name"])
    preds = [
        {"number": 1, "text": "the beats act in all four worlds", "holds": acts("beats", TRAINED)},
        {"number": 2, "text": "the core acts at home and under the spot, and not when shaded",
         "holds": all(acts(k, ("home", "spot")) and not s[k]["acts"]["shaded"] for k in ("core neuron", "core wire") if k in s)},
        {"number": 3, "text": "the senses reversed act in all four worlds, and it is the senses site's chosen write",
         "holds": acts("senses", TRAINED) and s["senses"]["name"].startswith("reversed")},
        {"number": 4, "text": "stopping does not act: a share under 0.5 in at least three worlds, at both hurt levels",
         "holds": all(sum(1 for w in TRAINED if v[w]["share"] is not None and v[w]["share"] < ACTS) >= 3 for v in stop)},
        {"number": 5, "text": "the best site's write scores between 0.40 and 0.53", "holds": best_site is not None and 0.40 <= s[best_site]["mean"] <= 0.53,
         "site": best_site, "mean": s[best_site]["mean"] if best_site else None},
        {"number": 6, "text": "the chosen candidate uses the hurt level 0.3 at three or more of the five sites", "holds": early >= 3, "count": early},
        {"number": 7, "text": "the world from the generalist's core now: 40% to 65%; with ten minutes: at least 65%",
         "holds": 0.40 <= gen["the cell now"]["world"] <= 0.65 and gen["the cell with ten minutes"]["world"] >= 0.65},
        {"number": 8, "text": "shaded or not, with ten minutes: at least 90% in all three cells",
         "holds": all(readers[c[0]]["the cell with ten minutes"]["shaded"] >= 0.90 for c in CELLS)},
        {"number": 9, "text": "the light's level from the generalist's core now: variance explained under 0.3", "holds": gen["the cell now"]["light_r2"] < 0.3},
        {"number": 10, "text": "the generalist's core reads its world at least 10 points better than the plain summaries, with ten minutes",
         "holds": gen["the cell with ten minutes"]["world"] - gen["summaries with ten minutes"]["world"] >= 0.10},
        {"number": 11, "text": "home and the spot are the generalist's most confused pair", "holds": set(worst) == {"home", "spot"}, "pair": list(worst)},
    ]
    out = {"sockets": sockets, "readers": readers, "predictions": preds}
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"checks: {sockets['check']}")
    print("untouched: " + ", ".join(f"{w} {sockets['untouched'][w]:.3f}" for w in TRAINED) + "; bars: "
          + ", ".join(f"{w} {v['fitness']:.3f}" if v["fitness"] is not None else w for w, v in sockets["bars"].items()))
    for site, v in s.items():
        print(f"{site:12s} {v['name']:38s} mean {v['mean']:.3f}; " + "; ".join(
            f"{w} {v['worlds'][w]['fitness']:.3f} ({v['worlds'][w]['survival']:.0%}, share {v['worlds'][w]['share']:.2f})" if v["worlds"][w]["share"] is not None
            else f"{w} {v['worlds'][w]['fitness']:.3f}" for w in TRAINED), flush=True)
    for label, e in readers.items():
        for sname in ("the cell now", "the cell with ten minutes", "summaries now", "summaries with ten minutes"):
            r = e[sname]
            print(f"{label:16s} {sname:28s} world {r['world']:.1%}; shaded {r['shaded']:.1%}; light R2 {r['light_r2']:+.2f}", flush=True)
    for p in preds:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']} " + json.dumps({k: v for k, v in p.items() if k not in ('number', 'text', 'holds')}))
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["sockets", "readers", "read", "confirm", "read-confirm"])
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "sockets":
        return run_sockets(args.out, args.workers, args.quick)
    if args.part == "readers":
        return run_readers(args.out, args.workers, args.quick)
    if args.part == "confirm":
        return run_confirm(args.out, args.workers, args.quick)
    if args.part == "read-confirm":
        return read_confirm(args.out, args.quick)
    return read(args.out, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
