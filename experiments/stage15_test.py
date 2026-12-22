"""Stage 15's test (docs/prereg/stage15.md §5-§7), on the reference simulator.

The champions of the two arms (valve-bolted, valve-grown) on stage 10b's test's starts and luck in the four trained worlds
(seed 95) and on stage 10e's in the five held-back worlds (seed 97), so every comparison with chapter 2's cells, and with
stage 14's generalist written by hand, is paired by start.

Parts:
  ``cells``     every champion on starts 51-150 in the trained worlds, and sitting still (it must equal stage 10b's).
  ``held``      every champion in the held-back worlds, sitting still (it must equal stage 10e's), and the reference
                generalist with the exact body rule written at its senses (stage 14's write).
  ``readings``  on starts 51-100: how the valve is used; the keeper told a fixed state; its senses of the body held at
                their lifetime means; the valve shut out; and the grown arm's seekers alone without harm.
  ``all``       the three in one pool, split by world and arm (the pod's way).
  ``read``      V1, V2, T2, K2, the predictions and the tables.
  ``run``       a run carried on from its checkpoint before the test, on the test's pod (the plan's amendment A1).

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage15_test --part all --workers 16
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage7, stage8, stage10b, stage10e, stage14_looks, stage15
from experiments import stage10b_test as test
from experiments.stage1 import bootstrap_ci
from protocell import cell, keeper
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import Network, simulate
from protocell.tables import write_csv
from protocell.world import daylight

TRAINED, HELD = test.TRAINED, stage10e.HELD
ARMS = stage15.WIRINGS  # valve-bolted, valve-grown
BOLTED, GROWN = ARMS
TWINS = {BOLTED: "bolted", GROWN: "grown"}  # chapter 2's wirings each arm is read against
BEST = "master 10151"  # chapter 2's best cell (D108)
WRITTEN = "8219 written"  # stage 14's generalist with the body rule written at its senses
BOOTSTRAP_SEED, RESAMPLES = 151, 10_000  # fresh; the starts are stage 10b's (95) and stage 10e's (97)
JOB = test.JOB
PARTS = ("cells", "held", "readings")
DEFAULT_OUT = Path("docs/data/stage15/test")
RUNS_ROOT = stage15.DEFAULT_OUT
BASE_10B, BASE_10E, BASE_14 = Path("docs/data/stage10b/test"), stage10e.DEFAULT_OUT, Path("docs/data/stage14/confirm")


def champions(runs_root: Path, partial: bool) -> Dict[str, Dict[str, np.ndarray]]:
    """Each arm's champions, named "<wiring> <seed>"."""
    out: Dict[str, Dict[str, np.ndarray]] = {}
    for w in ARMS:
        out[w] = {}
        for r in range(1, len(stage15.SEEDS[w]) + 1):
            path = runs_root / stage15.run_dir(w, r) / "champion.json"
            if path.exists():
                out[w][f"{w} {stage15.seed_for(w, r)}"] = np.asarray(json.loads(path.read_text())["genome"], dtype=np.float64)
    short = {w: len(c) for w, c in out.items() if len(c) != len(stage15.SEEDS[w])}
    if short and not partial:
        raise SystemExit(f"not every run is in: {short}")
    return out


def written_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """The reference generalist with stage 14's write (the senses reversed while the body rule says "go dim") in one
    held-back world, on the reporting starts."""
    name, quick, seed = job["world"], job["quick"], job.get("seed", stage10e.SEED)
    cfg = test.test_world(name, "grown", quick)
    _, rep, _ = test.starts_for(name, quick, seed)
    n, m = len(rep), cfg.n_wall + cfg.n_core
    genome = stage10b.reference_genome()

    def make(c: Config, population: int) -> stage14_looks.Written:
        params = cell.decode(c, "fourier1", np.repeat(genome[None], population, axis=0))
        return stage14_looks.Written(c, params, np.zeros((n, m)), np.full(n, -1.0), np.ones(n), np.zeros(n), np.full(n, stage14_looks.CONFIRM_HURT), np.zeros(n))

    r = simulate(cfg, rep, {"controller": "made", "make": make}, seed=seed, cell_ids=[NOISE_CELL_ID] * n)
    return {"rows": test.per_start(name, WRITTEN, rep, test.outcome(r, slice(None)))}


class ValveUse:
    """Each life's use of its valve by day: the share of living daylight ticks with the valve below 1 and below 0, and its
    mean."""

    def __init__(self, cfg: Config, population: int, neuron: int) -> None:
        self.cfg, self.neuron = cfg, neuron
        self.ticks, self.below1, self.below0, self.total = np.zeros(population), np.zeros(population), np.zeros(population), np.zeros(population)

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        day = s["active"] & s["alive"] & (daylight(self.cfg, s["time"]) > 0.0)
        g = keeper.valve(s["controller"].output[:, self.neuron])
        self.ticks += day
        self.below1 += day & (g < 1.0)
        self.below0 += day & (g < 0.0)
        self.total += np.where(day, g, 0.0)


def readings_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world and one arm, on starts 51-100: the champions whole with their valve's use; told each fixed state; their
    senses of the body held at their lifetime means; the valve shut out; and (grown) their seekers alone without harm."""
    name, quick, wiring, cells = job["world"], job["quick"], job["wiring"], job["cells"]
    _, _, rd = test.starts_for(name, quick)
    n, genomes, names = len(rd), list(cells.values()), list(cells)
    k = len(genomes)
    cfg = test.test_world(name, wiring, quick)
    mode = "k-" + wiring
    lay = keeper.layout(cfg, mode)
    batch = rd.take(list(range(n)) * k)
    ids = [NOISE_CELL_ID] * len(batch)
    params = cell.decode(cfg, mode, np.repeat(np.stack(genomes), n, axis=0))
    t0 = time.time()

    def live(make: Any, observe: Any = None) -> np.ndarray:
        r = simulate(cfg, batch, {"controller": "made", "make": make}, seed=test.TEST_SEED, cell_ids=ids, observe=observe)
        return np.asarray(r.fitness, dtype=float)

    per_cell = lambda v: [float(np.mean(v[c * n:(c + 1) * n])) for c in range(k)]  # noqa: E731
    day, use = test.Day(cfg, len(batch), []), ValveUse(cfg, len(batch), params.valve)

    def both(t: int, s: Mapping[str, Any]) -> None:
        day(t, s)
        use(t, s)

    res: Dict[str, Any] = {"cells": names, "whole": per_cell(live(lambda c, p: test.Altered(c, params, []), both))}
    ticks = np.maximum(use.ticks, 1.0)
    res["valve below 1"], res["valve below 0"], res["valve mean"] = per_cell(use.below1 / ticks), per_cell(use.below0 / ticks), per_cell(use.total / ticks)
    for label, (e, d) in test.TOLD.items():
        fixed = np.tile([e, d], (len(batch), 1)).astype(np.float64)
        res[f"told {label}"] = per_cell(live(lambda c, p, fixed=fixed: test.Altered(c, params, [], body=fixed)))
    e_mean, d_mean, _ = day.means()
    held = np.stack([e_mean, d_mean], axis=1)
    res["senses held"] = per_cell(live(lambda c, p: test.Altered(c, params, [], body=held)))
    shut = [g.copy() for g in genomes]
    for g in shut:
        g[lay.blocks["keeper"]] = 0.0  # a silent keeper: its first neuron's output is a half and the valve is 1
    shut_params = cell.decode(cfg, mode, np.repeat(np.stack(shut), n, axis=0))
    res["valve shut"] = per_cell(live(lambda c, p: Network(c, shut_params)))
    if "seeker" in lay.blocks:  # the grown arm: what its seeker became, alone and without harm
        plain = stage8.world(name, quick)
        flat = [np.asarray(g[lay.blocks["seeker"]], dtype=np.float64) for g in genomes] + [stage10b.reference_genome()]
        r = simulate(plain, rd.take(list(range(n)) * len(flat)), {"controller": "network", "mode": "fourier1", "genomes": np.repeat(np.stack(flat), n, axis=0)},
                     seed=test.TEST_SEED, cell_ids=[NOISE_CELL_ID] * (n * len(flat)))
        alone = np.asarray(r.fitness).reshape(len(flat), n).mean(axis=1)
        res["seeker alone"], res["reference alone"] = [float(x) for x in alone[:-1]], float(alone[-1])
    print(f"{time.time() - t0:7.0f}s {name} {wiring}: whole " + ", ".join(f"{x:.3f}" for x in res["whole"]) + "; valve shut "
          + ", ".join(f"{x:.3f}" for x in res["valve shut"]), flush=True)
    return {"world": name, "wiring": wiring, "readings": res}


def jobs_for(part: str, quick: bool, champs: Mapping[str, Mapping[str, np.ndarray]]) -> List[Tuple[str, Dict[str, Any]]]:
    """A part's jobs, each with the function that runs it."""
    if part == "readings":
        return [("readings", {"world": w, "quick": quick, "wiring": wiring, "cells": champs[wiring]}) for w in TRAINED for wiring in champs if champs[wiring]]
    worlds, seed = (HELD, stage10e.SEED) if part == "held" else (TRAINED, test.TEST_SEED)
    jobs = [("cells", {"world": w, "quick": quick, "champions": {wiring: champs[wiring]}, "still": False, "seed": seed}) for w in worlds for wiring in champs if champs[wiring]]
    jobs += [("cells", {"world": w, "quick": quick, "champions": {}, "still": True, "seed": seed}) for w in worlds]
    if part == "held":
        jobs += [("written", {"world": w, "quick": quick}) for w in worlds]
    return jobs


FNS = {"cells": test.cells_job, "readings": readings_job, "written": written_job}


def _run(item: Tuple[str, Dict[str, Any]]) -> Dict[str, Any]:
    return FNS[item[0]](item[1])


def write_part(part: str, out_root: Path, results: Sequence[Mapping[str, Any]], manifest: Dict[str, Any], seconds: float, workers: int) -> Dict[str, Any]:
    out = out_root / part
    out.mkdir(parents=True, exist_ok=True)
    if part == "readings":
        summary: Dict[str, Any] = {}
        for res in results:
            summary.setdefault(res["world"], {})[res["wiring"]] = res["readings"]
    else:
        worlds = HELD if part == "held" else TRAINED
        rows = [r for res in results for r in res.get("rows", [])]
        write_csv(out / "per_start.csv", test.ROW_COLUMNS, sorted(rows, key=lambda r: (worlds.index(r["world"]), r["cell"], r["start"])))
        summary = {"worlds": list(worlds)}
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=seconds, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return summary


def run_parts(parts: Sequence[str], out_root: Path, workers: int, quick: bool, partial: bool = False, runs_root: Path = RUNS_ROOT) -> Dict[str, Any]:
    champs = champions(runs_root, partial)
    _, report, read = test.windows(quick)
    manifests = {p: build_manifest(protocol=f"stage15/test/{p}", settings={"part": p, "report": list(report), "read": list(read),
                                                                           "worlds": list(HELD if p == "held" else TRAINED), "arms": list(ARMS),
                                                                           "champions": {w: list(c) for w, c in champs.items()},
                                                                           "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                                   seeds=[stage10e.SEED if p == "held" else test.TEST_SEED, BOOTSTRAP_SEED], extra={"out": str(out_root / p)}) for p in parts}
    jobs = [(p, j) for p in parts for j in jobs_for(p, quick, champs)]
    order = {"readings": 0, "held": 1, "cells": 2}
    jobs.sort(key=lambda pj: order[pj[0]])
    t0 = time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_run, [j for _, j in jobs]))
    else:
        results = [_run(j) for _, j in jobs]
    return {p: write_part(p, out_root, [r for (q, _), r in zip(jobs, results) if q == p], manifests[p], time.time() - t0, workers) for p in parts}


# --- the reading -------------------------------------------------------------------------------------------------------------

def _median(rows: Mapping[Tuple[str, str], Mapping[int, Tuple[float, int]]], worlds: Sequence[str], arm: str) -> Optional[str]:
    """An arm's median champion: the third of its five by mean fitness over the worlds (stage 10b's rule)."""
    cells = sorted({c for (w, c) in rows if w == worlds[0] and c.startswith(arm + " ")})
    if not cells:
        return None
    return sorted(cells, key=lambda c: float(np.mean([test.series(rows, w, c)[0].mean() for w in worlds])))[len(cells) // 2]


def _side(ours_path: Path, base: Path, worlds: Sequence[str], resamples: int, key0: int, written: Optional[Mapping[Tuple[str, str], Any]],
          named: Optional[Mapping[str, Mapping[str, Optional[str]]]] = None) -> Dict[str, Any]:
    """One side of the reading: the trained worlds against stage 10b's test (and stage 14's written generalist), or the
    held-back worlds against stage 10e (the written generalist lived here). ``named``: the median champions the trained
    worlds named (the plan's medians, §5); without it this side names its own."""
    bars = json.loads((base / "bars" / "summary.json").read_text())
    theirs = {**test.load_rows(base / "bars" / "per_start.csv"), **{k: v for k, v in test.load_rows(base / "cells" / "per_start.csv").items() if k[1] != "still"}}
    ours = test.load_rows(ours_path)
    for w in worlds:
        if ours[(w, "still")] != theirs[(w, "still")]:
            raise SystemExit(f"sitting still in {w} is not {base}'s: the lives are not on the same starts with the same luck")
    rows = {**theirs, **{k: v for k, v in ours.items() if k[1] != "still"}}
    if written is not None:
        rows.update({k: v for k, v in written.items() if k[1] == WRITTEN})
    bar = {w: bars[w]["body_bar"] for w in worlds}
    key = key0
    out: Dict[str, Any] = {"worlds": list(worlds), "bars": bar, "cells": {}, "medians": {}}
    names = sorted({c for (w, c) in rows if w == worlds[0] and (c.split(" ")[0] in ARMS or c == WRITTEN)})
    for c in names:
        entry: Dict[str, Any] = {}
        for w in worlds:
            f, s = test.series(rows, w, c)
            b, _ = test.series(rows, w, bar[w])
            st, _ = test.series(rows, w, "still")
            share = stage7.gap_share(f, b, st, resamples, key, BOOTSTRAP_SEED)
            key += 1
            entry[w] = {"fitness": float(f.mean()), "survival": float(s.mean()), "gap_share": share[0], "job": share[0] >= JOB}
        entry["mean"] = float(np.mean([entry[w]["fitness"] for w in worlds]))
        entry["job_everywhere"] = all(entry[w]["job"] for w in worlds)
        out["cells"][c] = entry
    ch2 = {k: v for k, v in theirs.items() if k[1].split(" ")[0] in ("bolted", "grown", "master")}
    out["own_medians"] = {**{a: _median(rows, worlds, a) for a in ARMS}, **{t: _median(ch2, worlds, t) for t in ("bolted", "grown", "master")}}
    out["medians"] = {a: out["own_medians"][a] for a in ARMS} if named is None else dict(named["medians"])
    out["chapter2"] = {t: out["own_medians"][t] for t in ("bolted", "grown", "master")} if named is None else dict(named["chapter2"])

    def mean_over(c: str) -> np.ndarray:
        return np.mean([test.series(rows, w, c)[0] for w in worlds], axis=0)

    def versus(a: Optional[str], b: Optional[str]) -> Optional[Dict[str, Any]]:
        nonlocal key
        if not a or not b or (worlds[0], a) not in rows or (worlds[0], b) not in rows:
            return None
        d, lo, hi = bootstrap_ci(mean_over(a) - mean_over(b), key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"a": a, "b": b, "less": d, "low": lo, "high": hi, "beats": lo > 0.0, "level": lo <= 0.0 <= hi}

    med, c2 = out["medians"], out["chapter2"]
    out["V1"] = versus(med[BOLTED], c2["bolted"])
    out["V2"] = versus(med[BOLTED], WRITTEN)
    out["T2"] = versus(med[GROWN], med[BOLTED])
    out["pairs"] = {f"{a} vs its chapter 2 twin": versus(med[a], c2[TWINS[a]]) for a in ARMS}
    out["pairs"].update({f"{a} vs the written generalist": versus(med[a], WRITTEN) for a in ARMS})
    out["pairs"].update({f"{a} vs {BEST}": versus(med[a], BEST) for a in ARMS})
    out["K2"] = {a: sum(out["cells"][c]["job_everywhere"] for c in out["cells"] if c.startswith(a + " ")) for a in ARMS}
    return out


def read(out_root: Path, quick: bool, base_10b: Path = BASE_10B, base_10e: Path = BASE_10E, base_14: Path = BASE_14) -> Dict[str, Any]:
    resamples = 200 if quick else RESAMPLES
    written = test.load_rows(base_14 / "per_start.csv") if (base_14 / "per_start.csv").exists() else None
    trained = _side(out_root / "cells" / "per_start.csv", base_10b, TRAINED, resamples, 0, written)
    held = _side(out_root / "held" / "per_start.csv", base_10e, HELD, resamples, 100_000, None, named=trained)
    rd = json.loads((out_root / "readings" / "summary.json").read_text())
    cell_rows = test.load_rows(out_root / "cells" / "per_start.csv")
    _, _, window = test.windows(quick)
    readings: Dict[str, Any] = {}
    for arm in ARMS:
        if arm not in rd[TRAINED[0]]:
            continue
        cells = rd[TRAINED[0]][arm]["cells"]
        over = lambda k: [float(np.mean([rd[w][arm][k][i] for w in TRAINED])) for i in range(len(cells))]  # noqa: E731
        entry: Dict[str, Any] = {"cells": cells}
        for k in ["whole", "valve below 1", "valve below 0", "valve mean", "senses held", "valve shut"] + ["told " + t for t in test.TOLD]:
            entry[k] = over(k)
        entry["told_loss"] = [min(entry["whole"][i] - entry["told " + t][i] for t in test.TOLD) for i in range(len(cells))]
        if "seeker alone" in rd[TRAINED[0]][arm]:
            entry["seeker alone"] = over("seeker alone")
            entry["reference alone"] = float(np.mean([rd[w][arm]["reference alone"] for w in TRAINED]))
        for w in TRAINED:  # the readings' whole lives must be the cells' on the same starts
            for i, c in enumerate(cells):
                f = cell_rows[(w, c)]
                expect = float(np.mean([f[s][0] for s in sorted(f) if window[0] <= s <= window[1]]))
                if abs(expect - rd[w][arm]["whole"][i]) > 1e-12:
                    raise SystemExit(f"{c} in {w}: the readings' whole lives are not the cells'")
        readings[arm] = entry
    out = {"trained": trained, "held": held, "readings": readings}
    v1, v2, t2 = trained["V1"], trained["V2"], trained["T2"]
    bolted_means = [trained["cells"][c]["mean"] for c in trained["cells"] if c.startswith(BOLTED + " ")]
    med_b = trained["medians"][BOLTED]
    rb = readings.get(BOLTED, {})
    at = rb["cells"].index(med_b) if med_b in rb.get("cells", []) else None
    rg = readings.get(GROWN, {})
    out["criteria"] = {"V1": bool(v1 and v1["beats"]), "V2": bool(v2 and v2["high"] >= 0.0), "T2": bool(t2 and t2["beats"]), "K2": trained["K2"]}
    out["predictions"] = [
        {"number": 1, "text": "V1 holds: bolted on with the valve beats chapter 2's bolted on", "holds": out["criteria"]["V1"]},
        {"number": 2, "text": "V2 holds, within 0.02 of the hand-written rule either way", "holds": bool(v2 and v2["high"] >= 0.0 and abs(v2["less"]) < 0.02)},
        {"number": 3, "text": "T2 fails: grown together is level with bolted on", "holds": bool(t2 and t2["level"])},
        {"number": 4, "text": "all five bolted champions score at least 0.50", "holds": len(bolted_means) == 5 and min(bolted_means) >= 0.50},
        {"number": 5, "text": "at most two of the ten champions do the bar's job in all four worlds", "holds": sum(trained["K2"].values()) <= 2},
        {"number": 6, "text": "the median bolted champion's valve is reversed for under a quarter of the day, and told any fixed state it loses at least 0.1",
         "holds": at is not None and rb["valve below 0"][at] < 0.25 and rb["told_loss"][at] >= 0.1},
        {"number": 7, "text": "the grown arm's seekers alone stay within 0.05 of the reference generalist",
         "holds": "seeker alone" in rg and all(abs(x - rg["reference alone"]) < 0.05 for x in rg["seeker alone"])},
    ]
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for side in (trained, held):
        print(f"--- {', '.join(side['worlds'])}")
        for name in [side["medians"][a] for a in ARMS] + ([WRITTEN] if WRITTEN in side["cells"] else []):
            if name:
                c = side["cells"][name]
                arm = name.split(" ")[0]
                five = sorted(side["cells"][x]["mean"] for x in side["cells"] if x.startswith(arm + " ")) if arm in ARMS else [c["mean"]]
                print(f"{name:20s} mean {c['mean']:.3f} (five {five[0]:.3f} to {five[-1]:.3f}); "
                      + "; ".join(f"{w} {c[w]['fitness']:.3f} ({c[w]['survival']:.0%}, {c[w]['gap_share']:.2f})" for w in side["worlds"]), flush=True)
        for k in ("V1", "V2", "T2"):
            v = side[k]
            if v:
                print(f"{k} ({v['a']} vs {v['b']}): {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]", flush=True)
        for k, v in side["pairs"].items():
            if v:
                print(f"{k} ({v['b']}): {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]", flush=True)
        print(f"K2, champions doing the bar's job everywhere: {side['K2']}", flush=True)
    for arm, e in readings.items():
        print(f"{arm}: valve below 0 " + ", ".join(f"{x:.0%}" for x in e["valve below 0"]) + "; valve shut " + ", ".join(f"{x:.3f}" for x in e["valve shut"])
              + "; least loss told a fixed state " + ", ".join(f"{x:+.3f}" for x in e["told_loss"])
              + ("; seekers alone " + ", ".join(f"{x:.3f}" for x in e["seeker alone"]) + f" (reference {e['reference alone']:.3f})" if "seeker alone" in e else ""), flush=True)
    print(f"criteria: {out['criteria']}")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def run_name(spec: str) -> str:
    """The pod leaves no champion (cloud/launch_stage8b.sh): the test's files are checked when read. A run carried on
    before the test on the test's pod (the plan's amendment A1) is named as stage 15 names it."""
    return stage15.run_name(spec) if spec.startswith("run:") else ""


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=list(PARTS) + ["all", "read", "run"])
    parser.add_argument("--wiring", choices=list(ARMS), help="with --part run: the arm whose run is carried on (amendment A1)")
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="ignored: the pod runner passes it")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--partial", action="store_true", help="run on the champions there are (a check, not the test)")
    parser.add_argument("--quick", action="store_true", help="the smoke test: short days, few starts; not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    if args.part == "run":  # a run cut by its pod's deadline, carried on from its checkpoint before the test (amendment A1)
        if not args.wiring:
            raise SystemExit("--wiring is needed")
        runs = RUNS_ROOT if args.out == DEFAULT_OUT else args.out
        return [stage15.run_phase(args.wiring, r, runs, args.workers, args.quick) for r in args.replicate]
    return run_parts(PARTS if args.part == "all" else (args.part,), args.out, args.workers, args.quick, args.partial)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
