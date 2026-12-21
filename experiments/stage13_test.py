"""Stage 13's test (docs/prereg/stage13.md §5-§7, §10, §10b), on the reference simulator.

The champions of the four new arms (master-ordered, master-critical, master-overdriven, master-noise) against A0, stage
10b's master, on stage 10b's test's starts and luck in the four trained worlds (seed 95) and on stage 10e's in the five
held-back worlds (seed 97), so every comparison with A0 is paired by start.

Parts:
  ``cells``     every champion on starts 51-150 in the trained worlds, and sitting still (it must equal stage 10b's).
  ``held``      every champion in the held-back worlds, and sitting still (it must equal stage 10e's).
  ``readings``  on starts 51-100: each layered champion's layer loop gain in operation (stage 12's measure on the layer's
                own links) and the whole network's; the readout cut; and the swap, each master-critical champion with
                matched noise in its layer's place.
  ``all``       the three in one pool, split by world and arm (the pod's way).
  ``read``      C1, C2, the swap, the predictions and the tables.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage13_test --part all --workers 16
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

from experiments import stage10e, stage13
from experiments import stage10b_test as test
from experiments.stage1 import bootstrap_ci
from protocell import keeper
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import simulate
from protocell.tables import write_csv

TRAINED, HELD = test.TRAINED, stage10e.HELD
ARMS = stage13.WIRINGS  # A1 ordered, A2 critical, A3 over-driven, A4 noise
A0 = "master"
BOOTSTRAP_SEED, RESAMPLES = 131, 10_000  # fresh; the starts are stage 10b's (95) and stage 10e's (97)
EVERY = 300
PARTS = ("cells", "held", "readings")
DEFAULT_OUT = Path("docs/data/stage13/test")
RUNS_ROOT = stage13.DEFAULT_OUT
BASE_10B, BASE_10E = Path("docs/data/stage10b/test"), stage10e.DEFAULT_OUT


def champions(runs_root: Path, partial: bool) -> Dict[str, Dict[str, np.ndarray]]:
    """Each arm's champions, named "<wiring> <seed>"."""
    out: Dict[str, Dict[str, np.ndarray]] = {}
    for w in ARMS:
        out[w] = {}
        for r in range(1, len(stage13.SEEDS[w]) + 1):
            path = runs_root / stage13.run_dir(w, r) / "champion.json"
            if path.exists():
                out[w][f"{w} {stage13.seed_for(w, r)}"] = np.asarray(json.loads(path.read_text())["genome"], dtype=np.float64)
    short = {w: len(c) for w, c in out.items() if len(c) != len(stage13.SEEDS[w])}
    if short and not partial:
        raise SystemExit(f"not every run is in: {short}")
    return out


class LayerGain:
    """Every ``every`` ticks, each living cell's loop gain: of the layer's own links (rows ``rows``) and of the whole
    network, the largest real part of the eigenvalues of W.D."""

    def __init__(self, population: int, every: int, rows: slice) -> None:
        self.every, self.rows = every, rows
        self.layer: List[List[float]] = [[] for _ in range(population)]
        self.whole: List[List[float]] = [[] for _ in range(population)]

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        if (t + 1) % self.every:
            return
        on = np.flatnonzero(s["active"] & s["alive"])
        if not on.size:
            return
        c = s["controller"]
        o = c.output[on]
        d = o * (1.0 - o)
        w = np.transpose(c.Wt[on], (0, 2, 1))
        g_all = np.linalg.eigvals(w * d[:, None, :]).real.max(axis=1)
        r = self.rows
        g_layer = np.linalg.eigvals(w[:, r, r] * d[:, None, r]).real.max(axis=1)
        for k, i in enumerate(on):
            self.layer[i].append(float(g_layer[k]))
            self.whole[i].append(float(g_all[k]))


def readings_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One world and one arm, on starts 51-100: the champions whole (with their loop gains), with the readout cut, and for
    master-critical the swap."""
    name, quick, wiring, cells = job["world"], job["quick"], job["wiring"], job["cells"]
    _, _, rd = test.starts_for(name, quick)
    n, genomes, names = len(rd), list(cells.values()), list(cells)
    cfg = test.test_world(name, wiring, quick)
    lay = keeper.layout(cfg, "k-" + wiring)
    per = cfg.n_wall + cfg.n_core
    rows = slice(2 * per, 2 * per + keeper.LAYER)
    batch = rd.take(list(range(n)) * len(genomes))
    every = 50 if quick else EVERY
    t0 = time.time()

    def live(mode_wiring: str, gs: Sequence[np.ndarray], observe: Any = None) -> np.ndarray:
        r = simulate(cfg, batch, test.network_spec(mode_wiring, gs, n), seed=test.TEST_SEED, cell_ids=[0] * len(batch), observe=observe)
        return np.asarray(r.fitness, dtype=float)

    gain = LayerGain(len(batch), every, rows)
    whole = live(wiring, genomes, gain)
    cut = [g.copy() for g in genomes]
    for g in cut:
        g[lay.blocks["readout"]] = 0.0
    res: Dict[str, Any] = {"cells": names, "whole": [], "readout cut": [], "layer_g": [], "whole_g": []}
    cut_f = live(wiring, cut)
    swap_f = live(keeper.NOISY, genomes) if wiring == "master-critical" else None  # the same genome, the layer's place filled by noise
    if swap_f is not None:
        res["swap"] = []
    for c in range(len(genomes)):
        sl = slice(c * n, (c + 1) * n)
        res["whole"].append(float(whole[sl].mean()))
        res["readout cut"].append(float(cut_f[sl].mean()))
        if swap_f is not None:
            res["swap"].append(float(swap_f[sl].mean()))
        lg = [x for i in range(c * n, (c + 1) * n) for x in gain.layer[i]]
        wg = [x for i in range(c * n, (c + 1) * n) for x in gain.whole[i]]
        res["layer_g"].append(float(np.median(lg)) if lg and wiring != keeper.NOISY else None)
        res["whole_g"].append(float(np.median(wg)) if wg else None)
    print(f"{time.time() - t0:7.0f}s {name} {wiring}: whole " + ", ".join(f"{x:.3f}" for x in res["whole"]) + "; readout cut "
          + ", ".join(f"{x:.3f}" for x in res["readout cut"]), flush=True)
    return {"world": name, "wiring": wiring, "readings": res}


def jobs_for(part: str, quick: bool, champs: Mapping[str, Mapping[str, np.ndarray]]) -> List[Dict[str, Any]]:
    if part == "readings":
        return [{"world": w, "quick": quick, "wiring": wiring, "cells": champs[wiring]} for w in TRAINED for wiring in champs if champs[wiring]]
    worlds, seed = (HELD, stage10e.SEED) if part == "held" else (TRAINED, test.TEST_SEED)
    jobs = [{"world": w, "quick": quick, "champions": {wiring: champs[wiring]}, "still": False, "seed": seed} for w in worlds for wiring in champs if champs[wiring]]
    return jobs + [{"world": w, "quick": quick, "champions": {}, "still": True, "seed": seed} for w in worlds]


FNS = {"cells": test.cells_job, "held": test.cells_job, "readings": readings_job}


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
    select, report, read = test.windows(quick)
    manifests = {p: build_manifest(protocol=f"stage13/test/{p}", settings={"part": p, "report": list(report), "read": list(read),
                                                                           "worlds": list(HELD if p == "held" else TRAINED), "arms": list(ARMS),
                                                                           "layer_settings": dict(keeper.LAYERED), "champions": {w: list(c) for w, c in champs.items()},
                                                                           "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                                   seeds=[stage10e.SEED if p == "held" else test.TEST_SEED, BOOTSTRAP_SEED], extra={"out": str(out_root / p)}) for p in parts}
    jobs = [(p, j) for p in parts for j in jobs_for(p, quick, champs)]
    order = {"readings": 0, "held": 1, "cells": 2}
    jobs.sort(key=lambda pj: order[pj[0]])
    t0 = time.time()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(FNS[p], j) for p, j in jobs]
            results = [f.result() for f in futures]
    else:
        results = [FNS[p](j) for p, j in jobs]
    return {p: write_part(p, out_root, [r for (q, _), r in zip(jobs, results) if q == p], manifests[p], time.time() - t0, workers) for p in parts}


# --- the reading -------------------------------------------------------------------------------------------------------------

def _median(rows: Mapping[Tuple[str, str], Mapping[int, Tuple[float, int]]], worlds: Sequence[str], arm: str) -> Optional[str]:
    """An arm's median champion: the third of its five by mean fitness over the worlds (stage 10b's rule)."""
    cells = sorted({c for (w, c) in rows if w == worlds[0] and c.startswith(arm + " ")})
    if not cells:
        return None
    return sorted(cells, key=lambda c: float(np.mean([test.series(rows, w, c)[0].mean() for w in worlds])))[len(cells) // 2]


def _side(out_root: Path, part: str, base: Path, worlds: Sequence[str], resamples: int, key0: int) -> Dict[str, Any]:
    theirs = test.load_rows(base / "cells" / "per_start.csv")
    ours = test.load_rows(out_root / part / "per_start.csv")
    for w in worlds:
        if ours[(w, "still")] != theirs[(w, "still")]:
            raise SystemExit(f"sitting still in {w} is not {base}'s: the lives are not on the same starts with the same luck")
    rows = {**{k: v for k, v in theirs.items() if k[1].startswith(A0 + " ")}, **{k: v for k, v in ours.items() if k[1] != "still"}}
    key = key0
    out: Dict[str, Any] = {"worlds": list(worlds), "cells": {}, "medians": {}}
    for arm in (A0,) + tuple(ARMS):
        for c in sorted({c for (w, c) in rows if w == worlds[0] and c.startswith(arm + " ")}):
            out["cells"][c] = {w: {"fitness": float(test.series(rows, w, c)[0].mean()), "survival": float(test.series(rows, w, c)[1].mean())} for w in worlds}
            out["cells"][c]["mean"] = float(np.mean([out["cells"][c][w]["fitness"] for w in worlds]))
        out["medians"][arm] = _median(rows, worlds, arm)

    def mean_over(c: str) -> np.ndarray:
        return np.mean([test.series(rows, w, c)[0] for w in worlds], axis=0)

    def versus(a: str, b: str) -> Optional[Dict[str, Any]]:
        nonlocal key
        ma, mb = out["medians"].get(a), out["medians"].get(b)
        if not ma or not mb:
            return None
        d, lo, hi = bootstrap_ci(mean_over(ma) - mean_over(mb), key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"a": ma, "b": mb, "less": d, "low": lo, "high": hi, "beats": lo > 0.0, "level": lo <= 0.0 <= hi}

    crit, noise = "master-critical", keeper.NOISY
    out["pairs"] = {f"{a} vs {b}": versus(a, b) for a in ARMS for b in (A0,) + tuple(x for x in ARMS if x != a)}
    out["C1"] = {"vs A0": out["pairs"][f"{crit} vs {A0}"], "vs ordered": out["pairs"][f"{crit} vs master-ordered"],
                 "vs over-driven": out["pairs"][f"{crit} vs master-overdriven"]}
    out["C1"]["holds"] = all(v is not None and v["beats"] for v in out["C1"].values() if isinstance(v, dict))
    out["C2"] = {"vs A0": out["pairs"][f"{noise} vs {A0}"], "vs critical": out["pairs"][f"{noise} vs {crit}"]}
    c2 = out["C2"]
    out["C2"]["holds"] = bool(c2["vs A0"] and c2["vs A0"]["beats"] and c2["vs critical"] and c2["vs critical"]["level"])
    per_world = {}
    for arm in ARMS:
        m, a0 = out["medians"].get(arm), out["medians"].get(A0)
        if m and a0:
            per_world[arm] = {w: out["cells"][m][w]["fitness"] - out["cells"][a0][w]["fitness"] for w in worlds}
    out["less_A0_by_world"] = per_world
    return out


def read(out_root: Path, quick: bool, base_10b: Path = BASE_10B, base_10e: Path = BASE_10E) -> Dict[str, Any]:
    resamples = 200 if quick else RESAMPLES
    trained = _side(out_root, "cells", base_10b, TRAINED, resamples, 0)
    held = _side(out_root, "held", base_10e, HELD, resamples, 100_000)
    rd = json.loads((out_root / "readings" / "summary.json").read_text())
    readings: Dict[str, Any] = {}
    for arm in ARMS:
        if arm not in rd[TRAINED[0]]:
            continue
        cells = rd[TRAINED[0]][arm]["cells"]
        entry: Dict[str, Any] = {"cells": cells}
        for k in ("whole", "readout cut") + (("swap",) if arm == "master-critical" else ()):
            entry[k] = [float(np.mean([rd[w][arm][k][i] for w in TRAINED])) for i in range(len(cells))]
        entry["readout_worth"] = [a - b for a, b in zip(entry["whole"], entry["readout cut"])]
        if arm == "master-critical":
            entry["swap_keeps"] = [(s_ - c) / (w - c) if w - c > 0 else None for w, c, s_ in zip(entry["whole"], entry["readout cut"], entry["swap"])]
        lg = [rd[w][arm]["layer_g"][i] for w in TRAINED for i in range(len(cells)) if rd[w][arm]["layer_g"][i] is not None]
        entry["layer_g_median"] = float(np.median(lg)) if lg else None
        readings[arm] = entry
    out = {"trained": trained, "held": held, "readings": readings}
    med = trained["medians"]
    crit = readings.get("master-critical", {})
    p4 = crit.get("layer_g_median")
    worth = {arm: (readings[arm]["readout_worth"][readings[arm]["cells"].index(med[arm])] if med.get(arm) in readings.get(arm, {}).get("cells", []) else None)
             for arm in readings}
    gains = {arm: v for arm, v in trained["less_A0_by_world"].items()}
    gained = [arm for arm in ARMS if trained["pairs"].get(f"{arm} vs {A0}") and trained["pairs"][f"{arm} vs {A0}"]["beats"]]
    p1 = trained["C1"]["vs A0"]
    out["predictions"] = [
        {"number": 1, "text": "C1 fails: the critical arm is within 0.02 of A0 and of the ordered arm",
         "holds": bool(p1 and abs(p1["less"]) < 0.02 and trained["C1"]["vs ordered"] and abs(trained["C1"]["vs ordered"]["less"]) < 0.02)},
        {"number": 2, "text": "the over-driven arm is below A0",
         "holds": bool(trained["pairs"].get(f"master-overdriven vs {A0}") and trained["pairs"][f"master-overdriven vs {A0}"]["high"] < 0)},
        {"number": 3, "text": "the noise arm is below A0",
         "holds": bool(trained["pairs"].get(f"{keeper.NOISY} vs {A0}") and trained["pairs"][f"{keeper.NOISY} vs {A0}"]["high"] < 0)},
        {"number": 4, "text": "the critical layer operates at a median loop gain between 0.7 and 1.3 in the runs' lives",
         "holds": p4 is not None and 0.7 <= p4 <= 1.3, "value": p4},
        {"number": 5, "text": "cutting the readout costs each arm's median champion less than 0.03",
         "holds": all(v is not None and v < 0.03 for v in worth.values()), "values": worth},
        {"number": 6, "text": "an arm that gains over A0 gains most under flickering clouds",
         "holds": all(max(gains[a], key=gains[a].get) == "flicker" for a in gained) if gained else None, "gained": gained},
    ]
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for side in (trained, held):
        print(f"--- {', '.join(side['worlds'])}")
        for arm in (A0,) + tuple(ARMS):
            m = side["medians"].get(arm)
            if m:
                five = sorted(side["cells"][c]["mean"] for c in side["cells"] if c.startswith(arm + " "))
                print(f"{arm:18s} median {m}: mean {side['cells'][m]['mean']:.3f} (five {five[0]:.3f} to {five[-1]:.3f}); "
                      + "; ".join(f"{w} {side['cells'][m][w]['fitness']:.3f} ({side['cells'][m][w]['survival']:.0%})" for w in side["worlds"]), flush=True)
        for k in ("C1", "C2"):
            print(f"{k}: holds {side[k]['holds']}; " + "; ".join(f"{n} {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]"
                                                                for n, v in side[k].items() if isinstance(v, dict)), flush=True)
    for arm, e in readings.items():
        print(f"{arm}: layer gain median {e['layer_g_median']}; readout worth " + ", ".join(f"{x:+.3f}" for x in e["readout_worth"])
              + (("; swap keeps " + ", ".join("-" if x is None else f"{x:.2f}" for x in e["swap_keeps"])) if "swap_keeps" in e else ""), flush=True)
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {p['holds']}: {p['text']}", flush=True)
    return out


def run_name(spec: str) -> str:
    """The pod leaves no champion (cloud/launch_stage8b.sh): the test's files are checked when read."""
    return ""


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=list(PARTS) + ["all", "read"])
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="ignored: the pod runner passes it")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--partial", action="store_true", help="run on the champions there are (a check, not the test)")
    parser.add_argument("--quick", action="store_true", help="the smoke test: short days, few starts; not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    return run_parts(PARTS if args.part == "all" else (args.part,), args.out, args.workers, args.quick, args.partial)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
