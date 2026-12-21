"""Stage 12's look (docs/prereg/stage12.md): criticality and noise in the cells already evolved.

Every champion of chapters 2 and 3 and the reference generalist, in the four trained worlds under both harms, on the
first sixteen of the tests' reporting starts (seed 95, starts 51-66), in six conditions: as it is, the sensor noise off,
the rotation noise off, both off, and two other noise draws. On the lives as they are, the network's loop gain is read
every 300 ticks: the largest real part of the eigenvalues of W.D, D the slope of each neuron's sigmoid.

Parts:
  ``run``   the lives (one job a world and group of cells), written to per_start.csv and gain.csv
  ``read``  the measures, the check against the tests' records, and the seven predictions

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage12_look --part run --workers 1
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

from experiments import stage10b, stage10e, stage11
from experiments import stage10b_test as test
from experiments import stage11_test
from experiments.stage1 import bootstrap_ci
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import simulate
from protocell.tables import write_csv

TRAINED = test.TRAINED
SEED = test.TEST_SEED  # the tests' starts and luck
FIRST = 16  # starts 51-66: the first sixteen reporting starts
EVERY = 300  # ticks between readings of the loop gain
DRAWS = (0, 1, 2)  # the noise draws: the tests' (cell number 0), and two others
CONDITIONS = ("as it is", "sensor noise off", "rotation noise off", "both off", "draw 1", "draw 2")
BOOTSTRAP_SEED, RESAMPLES = 121, 10_000
DEFAULT_OUT = Path("docs/data/stage12/look")
REFERENCE = "reference 8219"
# The groups of cells: (label, the wiring that builds them, where their champions are)
GROUPS_10B = list(test.WIRINGS) + list(stage10e.RICHER)


def champions(quick: bool = False, runs_10b: Path = stage10b.DEFAULT_OUT, runs_11: Path = stage11.DEFAULT_OUT) -> List[Tuple[str, str, Dict[str, np.ndarray]]]:
    """(group, wiring, {cell name: genome}): chapter 2's (stages 10b-10d), stage 11's, and the reference generalist."""
    out = []
    for wiring, cells in test.all_champions(runs_10b, GROUPS_10B, partial=quick).items():
        out.append((f"10 {wiring}", wiring, dict(cells)))
    for wiring, cells in stage11_test.champions(runs_11, partial=quick).items():
        out.append((f"11 {wiring}", wiring, {f"{name} (11)": g for name, g in cells.items()}))
    out.append(("reference", "reference", {REFERENCE: stage10b.reference_genome()}))
    return [g for g in out if g[2]]


def spec_for(wiring: str, genomes: Sequence[np.ndarray], n: int) -> Dict[str, Any]:
    if wiring == "reference":
        return {"controller": "network", "mode": "fourier1", "genomes": np.repeat(np.stack(genomes), n, axis=0)}
    return test.network_spec(wiring, genomes, n)


def world_for(name: str, wiring: str, quick: bool):
    return test.test_world(name, "grown" if wiring == "reference" else wiring, quick)


class Gain:
    """Every ``every`` ticks, for each living cell: its network's loop gain, the largest real part of the eigenvalues of
    W.D (D the slope of each neuron's sigmoid, sigma (1 - sigma)), and whether the linearised update
    diag(1/tau)(-I + W.D) has an eigenvalue with a positive real part."""

    def __init__(self, population: int, every: int) -> None:
        self.every = every
        self.g: List[List[float]] = [[] for _ in range(population)]
        self.unstable: List[List[bool]] = [[] for _ in range(population)]

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        if (t + 1) % self.every:
            return
        on = np.flatnonzero(s["active"] & s["alive"])
        if not on.size:
            return
        c = s["controller"]
        o = c.output[on]
        # the update's matrix: W (to row from column; the controller keeps it transposed) times each neuron's slope. The
        # transposed form, which stage 12's look read, has the same eigenvalues, so its readings stand (tested).
        m = np.transpose(c.Wt[on], (0, 2, 1)) * (o * (1.0 - o))[:, None, :]
        g = np.linalg.eigvals(m).real.max(axis=1)
        tau = np.broadcast_to(c.params.tau, c.y.shape)[on]
        j = (m - np.eye(m.shape[1])[None]) / tau[:, :, None]
        u = np.linalg.eigvals(j).real.max(axis=1) > 0.0
        for k, i in enumerate(on):
            self.g[i].append(float(g[k]))
            self.unstable[i].append(bool(u[k]))


def look_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world and one group of cells: the six conditions on the same starts; the loop gain on the lives as they are."""
    name, quick, wiring, cells = job["world"], job["quick"], job["wiring"], job["cells"]
    _, rep, _ = test.starts_for(name, quick, SEED)
    first = rep.take(np.arange(min(job["first"], len(rep))))
    n, k = len(first), len(cells)
    genomes, names = list(cells.values()), list(cells)
    base = world_for(name, wiring, quick)
    t0 = time.time()
    rows: List[Dict[str, Any]] = []
    gains: List[Dict[str, Any]] = []
    for cond in CONDITIONS:
        cfg = {"sensor noise off": base.but(sensor_noise_sd=0.0), "rotation noise off": base.but(rotation_noise_sd=0.0),
               "both off": base.but(sensor_noise_sd=0.0, rotation_noise_sd=0.0)}.get(cond, base)
        draw = {"draw 1": 1, "draw 2": 2}.get(cond, 0)
        gain = Gain(n * k, job["every"]) if cond == "as it is" else None
        r = simulate(cfg, first.take(list(range(n)) * k), spec_for(wiring, genomes, n), seed=SEED, cell_ids=[draw] * (n * k), observe=gain)
        for c in range(k):
            for i in range(n):
                p = c * n + i
                rows.append({"world": name, "cell": names[c], "group": job["group"], "start": int(first.index[i]), "condition": cond,
                             "fitness": float(r.fitness[p]), "survived": int(r.survived[p])})
                if gain is not None:
                    g = np.asarray(gain.g[p])
                    gains.append({"world": name, "cell": names[c], "group": job["group"], "start": int(first.index[i]), "readings": len(g),
                                  "median_g": float(np.median(g)) if len(g) else float("nan"),
                                  "above_1": float(np.mean(g > 1.0)) if len(g) else float("nan"),
                                  "unstable": float(np.mean(gain.unstable[p])) if len(g) else float("nan"),
                                  "g": " ".join(f"{x:.4f}" for x in g)})
    print(f"{time.time() - t0:7.0f}s {name} {job['group']}: done", flush=True)
    return {"rows": rows, "gains": gains}


ROW_COLUMNS = ("world", "cell", "group", "start", "condition", "fitness", "survived")
GAIN_COLUMNS = ("world", "cell", "group", "start", "readings", "median_g", "above_1", "unstable", "g")


def run(out_root: Path, workers: int, quick: bool, runs_10b: Path = stage10b.DEFAULT_OUT, runs_11: Path = stage11.DEFAULT_OUT) -> Path:
    groups = champions(quick, runs_10b, runs_11)
    first, every = (2, 50) if quick else (FIRST, EVERY)
    jobs = [{"world": w, "quick": quick, "group": label, "wiring": wiring, "cells": cells, "first": first, "every": every}
            for w in TRAINED for label, wiring, cells in groups]
    manifest = build_manifest(protocol="stage12/look", settings={"worlds": list(TRAINED), "first_starts": first, "every": every, "conditions": list(CONDITIONS),
                                                                  "groups": {label: list(cells) for label, _, cells in groups},
                                                                  "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                              seeds=[SEED, BOOTSTRAP_SEED], extra={"out": str(out_root)})
    t0 = time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(look_job, jobs))
    else:
        results = [look_job(j) for j in jobs]
    out_root.mkdir(parents=True, exist_ok=True)
    key = lambda r: (TRAINED.index(r["world"]), r["group"], r["cell"], r["start"])  # noqa: E731
    write_csv(out_root / "per_start.csv", ROW_COLUMNS, sorted((r for res in results for r in res["rows"]), key=lambda r: (*key(r), CONDITIONS.index(r["condition"]))))
    write_csv(out_root / "gain.csv", GAIN_COLUMNS, sorted((g for res in results for g in res["gains"]), key=key))
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out_root / "manifest.json", manifest)
    return out_root


# --- the reading ------------------------------------------------------------------------------------------------------------

def _rows(path: Path) -> List[Dict[str, str]]:
    with path.open() as f:
        return list(csv.DictReader(f))


def ranks(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[order] = np.arange(len(x), dtype=float)
    for v in np.unique(x):  # ties share their mean rank
        same = x == v
        r[same] = r[same].mean()
    return r


def spearman(a: Sequence[float], b: Sequence[float]) -> float:
    ra, rb = ranks(np.asarray(a, dtype=float)), ranks(np.asarray(b, dtype=float))
    return float(np.corrcoef(ra, rb)[0, 1])


TEST_FILES = (Path("docs/data/stage10b/test/cells/per_start.csv"), Path("docs/data/stage10b/test10c/cells/per_start.csv"),
              Path("docs/data/stage10b/test10d/cells/per_start.csv"), Path("docs/data/stage11/test/cells/per_start.csv"))


def check_against_tests(rows: Sequence[Mapping[str, str]], files: Sequence[Path] = TEST_FILES) -> Dict[str, int]:
    """The lives as they are must be the tests' lives on the same starts, to the records' twelve digits."""
    recorded: Dict[Tuple[str, str, int], str] = {}
    for f in files:
        if not f.exists():
            continue
        stage11_file = "stage11" in str(f)
        for r in _rows(f):
            cell = f"{r['cell']} (11)" if stage11_file else r["cell"]
            recorded[(r["world"], cell, int(r["start"]))] = f"{float(r['fitness']):.12g}"
    bars = Path("docs/data/stage10b/test/bars/per_start.csv")
    if bars.exists():
        for r in _rows(bars):
            if r["cell"] == "reference":
                recorded[(r["world"], REFERENCE, int(r["start"]))] = f"{float(r['fitness']):.12g}"
    checked = same = 0
    for r in rows:
        if r["condition"] != "as it is":
            continue
        k = (r["world"], r["cell"], int(r["start"]))
        if k in recorded:
            checked += 1
            same += recorded[k] == f"{float(r['fitness']):.12g}"
    if checked and same != checked:
        raise SystemExit(f"the lives as they are are not the tests' lives: {checked - same} of {checked} differ")
    return {"checked": checked, "same": same}


def read(out_root: Path, quick: bool, files: Sequence[Path] = TEST_FILES) -> Dict[str, Any]:
    rows = _rows(out_root / "per_start.csv")
    gains = _rows(out_root / "gain.csv")
    resamples = 200 if quick else RESAMPLES
    out: Dict[str, Any] = {"check": check_against_tests(rows, files), "cells": {}}
    fit: Dict[Tuple[str, str], Dict[Tuple[str, int], float]] = {}
    group_of: Dict[str, str] = {}
    for r in rows:
        fit.setdefault((r["cell"], r["condition"]), {})[(r["world"], int(r["start"]))] = float(r["fitness"])
        group_of[r["cell"]] = r["group"]
    key = 0
    for cell in sorted(group_of):
        g_all = np.array([float(x) for gr in gains if gr["cell"] == cell for x in gr["g"].split()])
        unstable = [float(gr["unstable"]) for gr in gains if gr["cell"] == cell and gr["readings"] != "0"]
        base = fit[(cell, "as it is")]
        lives = sorted(base)
        b = np.array([base[k] for k in lives])
        entry: Dict[str, Any] = {"group": group_of[cell], "fitness": float(b.mean()), "readings": int(len(g_all)),
                                 "g": float(np.median(g_all)) if len(g_all) else None,
                                 "above_1": float(np.mean(g_all > 1.0)) if len(g_all) else None,
                                 "unstable": float(np.mean(unstable)) if unstable else None}
        for cond in CONDITIONS[1:4]:
            c = np.array([fit[(cell, cond)][k] for k in lives])
            d, lo, hi = bootstrap_ci(c - b, key, resamples, seed=BOOTSTRAP_SEED)
            key += 1
            entry[cond] = {"fitness": float(c.mean()), "less": d, "low": lo, "high": hi}
        draws = np.array([[fit[(cell, cond)][k] for k in lives] for cond in ("as it is", "draw 1", "draw 2")])
        entry["variability"] = float(draws.std(axis=0, ddof=1).mean())
        out["cells"][cell] = entry
    champs = {c: e for c, e in out["cells"].items() if c != REFERENCE and e["g"] is not None and e["g"] > 0}
    names = sorted(champs)
    logg = np.array([abs(np.log(champs[c]["g"])) for c in names])
    out["correlations"] = {
        "abs_log_g vs fitness": spearman(logg, [champs[c]["fitness"] for c in names]),
        "abs_log_g vs variability": spearman(logg, [champs[c]["variability"] for c in names]),
    }
    groups = sorted({e["group"] for e in out["cells"].values()})
    out["groups"] = {grp: {"cells": [c for c in names if champs[c]["group"] == grp],
                           "median_g": float(np.median([champs[c]["g"] for c in names if champs[c]["group"] == grp])) if any(champs[c]["group"] == grp for c in names) else None}
                     for grp in groups}

    def med_abs_log(grp: str) -> Optional[float]:
        v = [abs(np.log(champs[c]["g"])) for c in names if champs[c]["group"] == grp]
        return float(np.median(v)) if v else None

    total = len(names)
    sensor_up = sum(champs[c]["sensor noise off"]["less"] > 0 for c in names)
    both_worse = sum(champs[c]["both off"]["high"] < 0 for c in names)
    rot_mean = float(np.mean([champs[c]["rotation noise off"]["less"] for c in names])) if names else float("nan")
    m10, g10 = med_abs_log("10 master"), med_abs_log("10 grown")
    out["predictions"] = [
        {"number": 1, "text": "the median g is below 1 in at least 40 of the 60 champions", "holds": sum(champs[c]["g"] < 1 for c in names) >= (40 if not quick else 0),
         "count": int(sum(champs[c]["g"] < 1 for c in names)), "of": total},
        {"number": 2, "text": "rank correlation of |log g| with fitness between -0.3 and 0.3", "holds": abs(out["correlations"]["abs_log_g vs fitness"]) < 0.3},
        {"number": 3, "text": "stage 10b's masters sit nearer g = 1 than its grown-together champions", "holds": m10 is not None and g10 is not None and m10 < g10,
         "masters": m10, "grown": g10},
        {"number": 4, "text": "with the sensor noise off, at least 40 of 60 champions score higher", "holds": sensor_up >= (40 if not quick else 0), "count": int(sensor_up)},
        {"number": 5, "text": "with the rotation noise off, the mean change is under 0.01", "holds": abs(rot_mean) < 0.01, "mean": rot_mean},
        {"number": 6, "text": "with both noises off, at most 3 champions score lower with an interval clear of zero", "holds": both_worse <= 3, "count": int(both_worse)},
        {"number": 7, "text": "rank correlation of |log g| with variability below -0.3", "holds": out["correlations"]["abs_log_g vs variability"] < -0.3},
    ]
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"check: {out['check']['same']} of {out['check']['checked']} lives as they are equal the tests' records", flush=True)
    for c in sorted(out["cells"], key=lambda c: (out["cells"][c]["group"], c)):
        e = out["cells"][c]
        gtxt = f"g {e['g']:.3f} (above 1 {e['above_1']:.0%}, unstable {e['unstable']:.0%})" if e["g"] is not None else "g none"
        print(f"{c:26s} {e['group']:16s} fit {e['fitness']:.3f}; {gtxt}; sensor off {e['sensor noise off']['less']:+.3f}, "
              f"rotation off {e['rotation noise off']['less']:+.3f}, both off {e['both off']['less']:+.3f} "
              f"[{e['both off']['low']:+.3f}, {e['both off']['high']:+.3f}]; variability {e['variability']:.3f}", flush=True)
    print("correlations: " + json.dumps({k: round(v, 3) for k, v in out["correlations"].items()}), flush=True)
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']} " +
              json.dumps({k: v for k, v in p.items() if k not in ('number', 'text', 'holds')}), flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["run", "read"])
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    return run(args.out, args.workers, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
