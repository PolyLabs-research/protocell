"""Stage 10e (docs/prereg/stage10e.md): chapter 2's champions in the five worlds held back from training, under both harms.

No search: stage 10b's thirty champions, stage 10c's ten and stage 10d's five, on the reference simulator, with the
bars re-chosen in each held-back world on fresh starts. Stage 10b's test's own functions make every life
(experiments/stage10b_test.py), given this stage's seed and worlds.

Parts:
  ``bars``   the rules (B10, B11, B13, B14) chosen on starts 1-50 and reported on 51-150 in each held-back world, with
             sitting still and the reference generalist
  ``cells``  every champion on the reporting starts, and sitting still again (it must equal the bars')
  ``all``    both in one pool, split by world, rule family and wiring (the pod's way)
  ``read``   the criteria E1-E5, the six predictions and the tables, from the parts' files

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage10e --phase all --workers 16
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

from experiments import stage7, stage8, stage10b
from experiments import stage10b_test as test
from experiments.stage1 import bootstrap_ci
from protocell import keeper
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.tables import write_csv

HELD = stage8.HELD
SEED, BOOTSTRAP_SEED = 97, 98  # fresh
RESAMPLES = 10_000
JOB = test.JOB
WIRINGS = keeper.WIRINGS  # stage 10b's six
RICHER = tuple(keeper.RICHER) + (test.SMALL_WIRING,)  # stage 10c's two, and stage 10d's masterhears started small
ALL = tuple(WIRINGS) + RICHER
LINKED = tuple(w for w in WIRINGS if w != "apart")
PARTS = ("bars", "cells")
DEFAULT_OUT = Path("docs/data/stage10e")
RUNS_ROOT = stage10b.DEFAULT_OUT  # where the runs left their champions (run/ and rich/)
TRAINED_SUMMARIES = (Path("docs/data/stage10b/test/summary.json"), Path("docs/data/stage10b/test10c/summary.json"),
                     Path("docs/data/stage10b/test10d/summary.json"))


# --- the parts --------------------------------------------------------------------------------------------------------------

def jobs_for(part: str, quick: bool, champs: Mapping[str, Mapping[str, np.ndarray]]) -> List[Dict[str, Any]]:
    """A part's jobs: the bars a world and rule family each; the cells a world and wiring each, with sitting still a job of
    its own. Every job carries this stage's seed."""
    if part == "bars":
        return [{"world": w, "quick": quick, "chain": c, "seed": SEED} for w in HELD for c in test.CHAINS]
    jobs = [{"world": w, "quick": quick, "champions": {wiring: champs[wiring]}, "still": False, "seed": SEED} for w in HELD for wiring in champs if champs[wiring]]
    return jobs + [{"world": w, "quick": quick, "champions": {}, "still": True, "seed": SEED} for w in HELD]


def combine(part: str, results: Sequence[Mapping[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    rows = [r for res in results for r in res.get("rows", [])]
    if part == "bars":
        return test.combine("bars", results)
    return rows, {"worlds": list(HELD)}


def write_part(part: str, out_root: Path, rows: List[Dict[str, Any]], summary: Mapping[str, Any], manifest: Dict[str, Any], seconds: float, workers: int) -> None:
    out = out_root / part
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_start.csv", test.ROW_COLUMNS, sorted(rows, key=lambda r: (HELD.index(r["world"]), r["cell"], r["start"])))
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=seconds, workers=workers)
    write_manifest(out / "manifest.json", manifest)


def part_manifest(part: str, out_root: Path, quick: bool, champs: Mapping[str, Mapping[str, np.ndarray]]) -> Dict[str, Any]:
    select, report, _ = test.windows(quick)
    return build_manifest(protocol=f"stage10e/{part}", settings={"part": part, "select": list(select), "report": list(report), "worlds": list(HELD),
                                                                 "harm": stage10b.HARM, "champions": {w: list(c) for w, c in champs.items()} if part != "bars" else None,
                                                                 "engine": "the reference (protocell.sim.simulate)", "quick": quick},
                          seeds=[SEED, BOOTSTRAP_SEED], extra={"out": str(out_root / part)})


FNS = {"bars": test.bars_job, "cells": test.cells_job}


def run_parts(parts: Sequence[str], out_root: Path, workers: int, quick: bool, wirings: Sequence[str] = ALL, partial: bool = False,
              runs_root: Path = RUNS_ROOT) -> Dict[str, Any]:
    """Every job of the parts named in one pool, the bars first (the longest); then each part's files."""
    champs = test.all_champions(runs_root, wirings, partial) if "cells" in parts else {}
    manifests = {p: part_manifest(p, out_root, quick, champs) for p in parts}
    jobs = [(p, j) for p in parts for j in jobs_for(p, quick, champs)]
    jobs.sort(key=lambda pj: PARTS.index(pj[0]))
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


# --- the reading -------------------------------------------------------------------------------------------------------------

def trained_medians(paths: Sequence[Path] = TRAINED_SUMMARIES) -> Dict[str, Optional[str]]:
    """Each wiring's median champion as the trained worlds' tests named it (stage 10b's, 10c's, 10d's), where they are."""
    out: Dict[str, Optional[str]] = {}
    for p in paths:
        if p.exists():
            for w, v in json.loads(p.read_text()).get("wirings", {}).items():
                out.setdefault(w, v.get("median"))
    return out


def read(out_root: Path, quick: bool, trained: Optional[Mapping[str, Optional[str]]] = None) -> Dict[str, Any]:
    bars = json.loads((out_root / "bars" / "summary.json").read_text())
    rows = {**test.load_rows(out_root / "bars" / "per_start.csv"), **{k: v for k, v in test.load_rows(out_root / "cells" / "per_start.csv").items() if k[1] != "still"}}
    again = test.load_rows(out_root / "cells" / "per_start.csv")
    for w in HELD:
        if again[(w, "still")] != rows[(w, "still")]:
            raise SystemExit(f"sitting still in {w} is not the bars' sitting still: the lives are not on the same starts with the same luck")
    trained = trained_medians() if trained is None else trained
    resamples = 200 if quick else RESAMPLES
    names = {w: sorted({c for (_, c) in rows if c.startswith(w + " ")}) for w in ALL}
    bar = {w: bars[w]["body_bar"] for w in HELD}
    out: Dict[str, Any] = {"worlds": list(HELD), "bars": {}, "cells": {}, "wirings": {}}
    for w in HELD:
        out["bars"][w] = {"body_bar": bar[w], "light_bar": bars[w]["light_bar"],
                          **{k: {"fitness": bars[w][k]["fitness"], "survival": bars[w][k]["survival"]} for k in ("still", "reference", "B10", "B11", "B13", "B14")}}
    key = 0
    for wiring, cells in names.items():
        for c in cells:
            entry: Dict[str, Any] = {}
            for w in HELD:
                f, s = test.series(rows, w, c)
                b, _ = test.series(rows, w, bar[w])
                st, _ = test.series(rows, w, "still")
                d, lo, hi = bootstrap_ci(f - b, key, resamples, seed=BOOTSTRAP_SEED)
                share = stage7.gap_share(f, b, st, resamples, key + 1, BOOTSTRAP_SEED)
                key += 2
                entry[w] = {"fitness": float(f.mean()), "survival": float(s.mean()), "less_bar": d, "low": lo, "high": hi, "gap_share": share[0],
                            "job": share[0] >= JOB}
            entry["mean"] = float(np.mean([entry[w]["fitness"] for w in HELD]))
            entry["jobs"] = sum(entry[w]["job"] for w in HELD)
            entry["job_everywhere"] = entry["jobs"] == len(HELD)
            out["cells"][c] = entry
        ranked = sorted(cells, key=lambda c: out["cells"][c]["mean"])
        means = [out["cells"][c]["mean"] for c in ranked]
        out["wirings"][wiring] = {"median": ranked[len(ranked) // 2] if ranked else None, "cells": ranked, "means": (min(means), max(means)) if means else None,
                                  "trained_median": trained.get(wiring), "doing_the_job": sum(out["cells"][c]["job_everywhere"] for c in cells)}

    def mean_over(c: str) -> np.ndarray:
        return np.mean([test.series(rows, w, c)[0] for w in HELD], axis=0)

    def versus(a: str, b: str) -> Dict[str, Any]:
        nonlocal key
        d, lo, hi = bootstrap_ci(mean_over(out["wirings"][a]["median"]) - mean_over(out["wirings"][b]["median"]), key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"less": d, "low": lo, "high": hi, "beats": lo > 0.0, "level": lo <= 0.0 <= hi}

    med = {w: out["wirings"][w]["median"] for w in ALL}
    out["pairs"] = {f"{a} vs {b}": versus(a, b) for i, a in enumerate(WIRINGS) for b in WIRINGS[i + 1:] if med[a] and med[b]}
    out["richer"] = {f"{r} vs master": versus(r, "master") for r in RICHER if med[r] and med["master"]}
    pair = lambda a, b: out["pairs"][f"{a} vs {b}"] if f"{a} vs {b}" in out["pairs"] else {  # noqa: E731
        "less": -out["pairs"][f"{b} vs {a}"]["less"], "low": -out["pairs"][f"{b} vs {a}"]["high"], "high": -out["pairs"][f"{b} vs {a}"]["low"],
        "beats": out["pairs"][f"{b} vs {a}"]["high"] < 0.0, "level": out["pairs"][f"{b} vs {a}"]["level"]}
    e = {"E1": pair("master", "grown")["beats"], "E2": pair("grown", "bolted")["level"], "E3": pair("grown", "wire")["beats"],
         "E4": all(pair(w, "apart")["beats"] for w in LINKED), "E5": not any(v["job_everywhere"] for v in out["cells"].values())}
    out["E"] = {**e, "ranking_holds": e["E1"] and e["E2"] and e["E3"] and e["E4"],
                "master vs grown": pair("master", "grown"), "grown vs bolted": pair("grown", "bolted"), "grown vs wire": pair("grown", "wire"),
                **{f"{w} vs apart": pair(w, "apart") for w in LINKED}}
    out["predictions"] = [
        {"number": 1, "text": "E1 fails the other way: grown beats the master", "holds": pair("grown", "master")["beats"]},
        {"number": 2, "text": "E2 holds: grown and bolted are level", "holds": e["E2"]},
        {"number": 3, "text": "E3 fails: grown and wire are level", "holds": pair("grown", "wire")["level"]},
        {"number": 4, "text": "E4 holds: every wiring with a link beats apart", "holds": e["E4"]},
        {"number": 5, "text": "E5 holds: no champion does the bar's job in all five held-back worlds", "holds": e["E5"]},
        {"number": 6, "text": "the reference generalist survives fewer than half of its starts in every held-back world",
         "holds": all(bars[w]["reference"]["survival"] < 0.5 for w in HELD)},
    ]
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for w in HELD:
        b = out["bars"][w]
        print(f"{w:18s} bar {b['body_bar']} {b[b['body_bar']]['fitness']:.3f} ({b[b['body_bar']]['survival']:.0%}); light-only {b['light_bar']} "
              f"{b[b['light_bar']]['fitness']:.3f}; still {b['still']['fitness']:.3f}; reference {b['reference']['fitness']:.3f} ({b['reference']['survival']:.0%})", flush=True)
    for w in ALL:
        m = med[w]
        if m:
            c = out["cells"][m]
            print(f"{w:17s} median {m}: mean {c['mean']:.3f} (five {out['wirings'][w]['means'][0]:.3f} to {out['wirings'][w]['means'][1]:.3f}); "
                  + "; ".join(f"{x} {c[x]['fitness']:.3f} ({c[x]['survival']:.0%}, {c[x]['gap_share']:.2f})" for x in HELD), flush=True)
    for k in ("master vs grown", "grown vs bolted", "grown vs wire"):
        v = out["E"][k]
        print(f"{k}: {v['less']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]", flush=True)
    print("E: " + ", ".join(f"{k} {e[k]}" for k in e) + f"; the ranking holds: {out['E']['ranking_holds']}", flush=True)
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def run_name(spec: str) -> str:
    """The pod leaves no champion (cloud/launch_stage8b.sh): the stage's files are checked when read."""
    return ""


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", "--phase", dest="part", required=True, choices=["bars", "cells", "all", "read"])
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="ignored: the pod runner passes it")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--partial", action="store_true", help="run on the champions there are (a check, not the test)")
    parser.add_argument("--quick", action="store_true", help="the smoke test: short days, few starts, tiny grids; not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    parts = PARTS if args.part == "all" else (args.part,)
    return run_parts(parts, args.out, args.workers, args.quick, ALL, args.partial)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
