"""Stage 11's test (docs/prereg/stage11.md §6, §7, §8), on the reference simulator: the champions grown from nothing.

Every life is made by stage 10b's test's own functions, on stage 10b's test's starts and luck in the four trained worlds
(seed 95) and on stage 10e's in the five held-back worlds (seed 97), so each comparison with a chapter 2 cell is paired
by start.

Parts:
  ``cells``     every champion on the reporting starts (51-150) in the trained worlds, and sitting still (it must equal
                stage 10b's).
  ``readings``  stage 10b's readings (plan §16 there) on starts 51-100: told a fixed state, links cut, senses held, a
                two-level switch, each seeker alone.
  ``held``      every champion in the five held-back worlds, and sitting still (it must equal stage 10e's).
  ``all``       the three in one pool, split by world and wiring (the pod's way).
  ``read``      S1, S2, the predictions and the tables, from the parts' files and chapter 2's.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage11_test --part all --workers 16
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

from experiments import stage7, stage10e, stage11
from experiments import stage10b_test as test
from experiments.stage1 import bootstrap_ci
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.tables import write_csv

TRAINED, HELD = test.TRAINED, stage10e.HELD
WIRINGS = stage11.WIRINGS
TWINS = ("bolted", "grown", "one", "master")  # chapter 2's wirings this stage is read against
BOOTSTRAP_SEED = 112  # fresh; the starts are stage 10b's (95) and stage 10e's (97)
RESAMPLES = 10_000
JOB = test.JOB
INTEGRATED = 0.1  # stage 10d's H2: told any fixed state, or with the senses held, the champions lose at least this much
SHADED = 0.45  # prediction 6
PARTS = ("cells", "readings", "held")
DEFAULT_OUT = Path("docs/data/stage11/test")
RUNS_ROOT = stage11.DEFAULT_OUT
BASE_10B, BASE_10E = Path("docs/data/stage10b/test"), stage10e.DEFAULT_OUT


def champions(runs_root: Path, partial: bool) -> Dict[str, Dict[str, np.ndarray]]:
    """Each wiring's champions, named "<wiring> <seed>", from stage 11's runs."""
    out: Dict[str, Dict[str, np.ndarray]] = {}
    for w in WIRINGS:
        out[w] = {}
        for seed in stage11.SEEDS[w]:
            path = runs_root / "run" / f"{w}-{seed}" / "champion.json"
            if path.exists():
                out[w][f"{w} {seed}"] = np.asarray(json.loads(path.read_text())["genome"], dtype=np.float64)
    short = {w: len(c) for w, c in out.items() if len(c) != len(stage11.SEEDS[w])}
    if short and not partial:
        raise SystemExit(f"not every run is in: {short}")
    return out


def jobs_for(part: str, quick: bool, champs: Mapping[str, Mapping[str, np.ndarray]]) -> List[Dict[str, Any]]:
    worlds, seed = (HELD, stage10e.SEED) if part == "held" else (TRAINED, test.TEST_SEED)
    jobs = [{"world": w, "quick": quick, "champions": {wiring: champs[wiring]}, "still": False, "seed": seed} for w in worlds for wiring in champs if champs[wiring]]
    if part != "readings":
        jobs += [{"world": w, "quick": quick, "champions": {}, "still": True, "seed": seed} for w in worlds]
    return jobs


FNS = {"cells": test.cells_job, "readings": test.readings_job, "held": test.cells_job}


def write_part(part: str, out_root: Path, results: Sequence[Mapping[str, Any]], manifest: Dict[str, Any], seconds: float, workers: int) -> Dict[str, Any]:
    out = out_root / part
    out.mkdir(parents=True, exist_ok=True)
    if part == "readings":
        summary: Dict[str, Any] = {}
        for res in results:
            summary.setdefault(res["world"], {}).update(res["readings"])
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
    """Every job of the parts named in one pool, the readings first (the longest); then each part's files."""
    champs = champions(runs_root, partial)
    select, report, read = test.windows(quick)
    manifests = {p: build_manifest(protocol=f"stage11/test/{p}", settings={"part": p, "report": list(report), "read": list(read),
                                                                           "worlds": list(HELD if p == "held" else TRAINED), "champions": {w: list(c) for w, c in champs.items()},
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

def _median(rows: Mapping[Tuple[str, str], Mapping[int, Tuple[float, int]]], worlds: Sequence[str], wiring: str) -> Optional[str]:
    """A wiring's median champion: the third of its five by mean fitness over the worlds (stage 10b's rule)."""
    cells = sorted({c for (w, c) in rows if w == worlds[0] and c.startswith(wiring + " ")})
    if not cells:
        return None
    ranked = sorted(cells, key=lambda c: float(np.mean([test.series(rows, w, c)[0].mean() for w in worlds])))
    return ranked[len(ranked) // 2]


def _side(out_root: Path, part: str, base: Path, worlds: Sequence[str], resamples: int, key0: int) -> Dict[str, Any]:
    """One side of the reading: the trained worlds against stage 10b's test, or the held-back worlds against stage 10e."""
    bars = json.loads((base / "bars" / "summary.json").read_text())
    theirs = {**test.load_rows(base / "bars" / "per_start.csv"), **{k: v for k, v in test.load_rows(base / "cells" / "per_start.csv").items() if k[1] != "still"}}
    ours = test.load_rows(out_root / part / "per_start.csv")
    for w in worlds:
        if ours[(w, "still")] != theirs[(w, "still")]:
            raise SystemExit(f"sitting still in {w} is not {base}'s: the lives are not on the same starts with the same luck")
    rows = {**theirs, **{k: v for k, v in ours.items() if k[1] != "still"}}
    bar = {w: bars[w]["body_bar"] for w in worlds}
    key = key0
    out: Dict[str, Any] = {"worlds": list(worlds), "bars": bar, "cells": {}, "medians": {}, "chapter2": {}}
    for wiring in WIRINGS:
        for c in sorted({c for (w, c) in ours if w == worlds[0] and c.startswith(wiring + " ")}):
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
    ours_rows = {k: v for k, v in ours.items() if k[1] != "still"}
    out["medians"] = {w: _median(ours_rows, worlds, w) for w in WIRINGS}
    ch2_rows = {k: v for k, v in theirs.items() if k[1] not in ("still", "reference", "B10", "B11", "B13", "B14")}
    out["chapter2"] = {w: _median(ch2_rows, worlds, w) for w in TWINS}

    def mean_over(c: str) -> np.ndarray:
        return np.mean([test.series(rows, w, c)[0] for w in worlds], axis=0)

    def versus(a: Optional[str], b: Optional[str]) -> Optional[Dict[str, Any]]:
        nonlocal key
        if not a or not b:
            return None
        d, lo, hi = bootstrap_ci(mean_over(a) - mean_over(b), key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"a": a, "b": b, "less": d, "low": lo, "high": hi, "beats": lo > 0.0, "level": lo <= 0.0 <= hi}

    med, ch2 = out["medians"], out["chapter2"]
    out["S1"] = versus(med["grown"], ch2["bolted"])  # grown together, from nothing, against parts with connectors
    out["S2"] = versus(med["grown"], med["master"])  # against a master, both from nothing
    out["one vs grown"] = versus(med["one"], med["grown"])
    out["twins"] = {w: versus(med[w], ch2[w]) for w in WIRINGS}  # each from-nothing arm against its chapter 2 twin
    out["against chapter 2"] = {f"{w} vs {t}": versus(med[w], ch2[t]) for w in WIRINGS for t in TWINS}
    out["doing_the_job"] = {w: sum(out["cells"][c]["job_everywhere"] for c in out["cells"] if c.startswith(w + " ")) for w in WIRINGS}
    return out


def read(out_root: Path, quick: bool, base_10b: Path = BASE_10B, base_10e: Path = BASE_10E) -> Dict[str, Any]:
    resamples = 200 if quick else RESAMPLES
    trained = _side(out_root, "cells", base_10b, TRAINED, resamples, 0)
    held = _side(out_root, "held", base_10e, HELD, resamples, 100_000)
    rd = json.loads((out_root / "readings" / "summary.json").read_text())
    integration: Dict[str, Any] = {}
    cell_rows = test.load_rows(out_root / "cells" / "per_start.csv")
    _, _, window = test.windows(quick)
    for wiring in WIRINGS:
        if wiring not in rd[TRAINED[0]]:
            continue
        n = len(rd[TRAINED[0]][wiring]["cells"])
        def loss(k: str) -> float:
            return float(np.mean([np.mean([rd[w][wiring]["whole"][i]["fitness"] - rd[w][wiring][k][i]["fitness"] for w in TRAINED]) for i in range(n)]))
        losses = {k: loss(k) for k in ["told " + t for t in test.TOLD] + ["senses held", "links cut"]}
        integration[wiring] = {"losses": losses, "integrated": min(v for k, v in losses.items() if k != "links cut") >= INTEGRATED,
                               "seekers_alone": [[round(x, 4) for x in s] for s in np.mean([rd[w][wiring]["seeker alone"] for w in TRAINED], axis=0).tolist()]}
        for w in TRAINED:  # the readings' whole lives must be the cells' on the same starts
            for i, c in enumerate(rd[w][wiring]["cells"]):
                f = cell_rows[(w, c)]
                expect = float(np.mean([f[k][0] for k in sorted(f) if window[0] <= k <= window[1]]))
                if abs(expect - rd[w][wiring]["whole"][i]["fitness"]) > 1e-12:
                    raise SystemExit(f"{c} in {w}: the readings' whole lives are not the cells'")
    grown_med = trained["medians"]["grown"]
    out = {"trained": trained, "held": held, "integration": integration}
    out["thesis_holds"] = bool(trained["S1"] and trained["S1"]["beats"] and trained["S2"] and trained["S2"]["beats"])
    out["predictions"] = [
        {"number": 1, "text": "the pilot: grown works by 400 and master does not", "holds": None, "where": "the pilot's reading (docs/data/stage11/pilot/summary.json)"},
        {"number": 2, "text": "S1 fails: grown from nothing does not beat bolted", "holds": not (trained["S1"] or {}).get("beats", False)},
        {"number": 3, "text": "S2 holds: grown from nothing beats master from nothing", "holds": bool((trained["S2"] or {}).get("beats", False))},
        {"number": 4, "text": "one is level with grown from nothing", "holds": bool((trained["one vs grown"] or {}).get("level", False))},
        {"number": 5, "text": "grown and one from nothing are integrated", "holds": all(integration.get(w, {}).get("integrated", False) for w in ("grown", "one"))},
        {"number": 6, "text": f"when shaded, grown from nothing's median scores above {SHADED}", "holds": bool(grown_med) and trained["cells"][grown_med]["shaded"]["fitness"] > SHADED},
    ]
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for side in (trained, held):
        print(f"--- {', '.join(side['worlds'])}")
        for w in WIRINGS:
            m = side["medians"][w]
            if m:
                c = side["cells"][m]
                five = sorted(side["cells"][x]["mean"] for x in side["cells"] if x.startswith(w + " "))
                print(f"{w:7s} median {m}: mean {c['mean']:.3f} (five {five[0]:.3f} to {five[-1]:.3f}); "
                      + "; ".join(f"{x} {c[x]['fitness']:.3f} ({c[x]['survival']:.0%}, {c[x]['gap_share']:.2f})" for x in side["worlds"]), flush=True)
        for name in ("S1", "S2", "one vs grown"):
            v = side[name]
            if v:
                print(f"{name} ({v['a']} vs {v['b']}): {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]", flush=True)
        for w, v in side["twins"].items():
            if v:
                print(f"{w} from nothing vs chapter 2's ({v['b']}): {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]", flush=True)
    for w, v in integration.items():
        print(f"{w}: integrated {v['integrated']}; losses " + json.dumps({k: round(x, 3) for k, x in v["losses"].items()}), flush=True)
    print(f"the thesis in its strong form (S1 and S2): {'holds' if out['thesis_holds'] else 'does not hold'}", flush=True)
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'(read at the pilot)' if p['holds'] is None else 'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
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
