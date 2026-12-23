"""Stage 16's amendment A1 (docs/prereg/stage16.md §12): mends of the sense under flicker that leave the dark alone. The same
frozen cells, starts and luck as the look (experiments/stage16_look.py), on the reference simulator; no search.

Parts:
  ``choose``     the written generalist with each change to its sense, on the choosing starts in the four trained worlds.
  ``report``     each family's choice on the reporting starts.
  ``champions``  the best of them, untouched, on the nine frozen champions and the written generalist, in nine worlds.
  ``read``       the six predictions and the tables.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage16_jump --part choose report champions --workers 1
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

from experiments import stage7, stage10b, stage10e
from experiments import stage10b_test as test
from experiments import stage14_looks as looks
from experiments import stage16_look as look
from experiments.stage1 import bootstrap_ci
from experiments.stage16_look import CHAMPIONS, CLEAR, CLOUDED, HELD, RECORDS, THREES, TRAINED, WORKS_COST, WORKS_SHARE, WRITTEN
from protocell import cell
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import Network
from protocell.tables import write_csv

LIT = 0.05  # by day: while the wall's mean light is above this
NOTHING = {"jump": np.inf, "limit by day": np.inf, "ignore by day": np.inf}
FAMILIES = {"jump": (0.1, 0.3, 0.6), "limit by day": (0.05, 0.1, 0.2, 0.4), "ignore by day": (0.1, 0.2, 0.4)}
BOOTSTRAP_SEED, RESAMPLES = 162, 10_000
DEFAULT_OUT = Path("docs/data/stage16/jump")


class Mended(Network):
    """The swimmer with one change to its sense (§12), each life its own. ``jump``: when the wall's mean light, its floor
    added, changes from one tick to the next by a factor beyond e^±c, the level changes by the same factor before the reading
    is taken. ``limit by day`` and ``ignore by day``: the wall-wide reading is kept within ±c, or counts as none beyond it, only
    while the wall's mean light is above ``LIT``. With ``NOTHING`` the life is the swimmer's own, bit for bit (tested)."""

    before: Optional[np.ndarray] = None

    def mend(self, how: Mapping[str, np.ndarray]) -> "Mended":
        self.jump, self.limit, self.ignore = (np.asarray(how[k], dtype=np.float64) for k in NOTHING)
        return self

    def relative_input(self, sensed: np.ndarray) -> np.ndarray:
        mean = np.maximum(sensed, 0.0).mean(axis=1)
        if self.before is not None:
            step = (mean + self.level_floor) / (self.before + self.level_floor)
            self.level = np.where(np.abs(np.log(step)) > self.jump, (self.level + self.level_floor) * step - self.level_floor, self.level)
        self.before = mean
        out = super().relative_input(sensed)
        common = out.mean(axis=1)
        held = np.where(np.abs(common) > self.ignore, 0.0, np.minimum(np.maximum(common, -self.limit), self.limit))
        return np.where((mean > LIT)[:, None], out + (held - common)[:, None], out)


class WrittenMended(looks.Written, Mended):
    """Stage 14's written generalist with a mended sense: the mend first, then the sign the exact rule writes."""


def written_controller(cfg: Config, population: int) -> WrittenMended:
    params = cell.decode(cfg, "fourier1", np.repeat(stage10b.reference_genome()[None], population, axis=0))
    ones, zeros = np.ones(population), np.zeros(population)
    return WrittenMended(cfg, params, np.zeros((population, cfg.n_wall + cfg.n_core)), -ones, ones, zeros, np.full(population, looks.CONFIRM_HURT), zeros)


def levels(mends: Sequence[Mapping[str, float]], copies: int) -> Dict[str, np.ndarray]:
    return {k: np.repeat(np.array([{**NOTHING, **m}[k] for m in mends], dtype=np.float64), copies) for k in NOTHING}


def candidates() -> List[Tuple[str, float]]:
    return [("nothing", 0.0)] + [(f, v) for f, vs in FAMILIES.items() for v in vs]


def mended(name: str, family: str, level: float) -> str:
    return f"{name} + {family} {level:g}"


# --- the lives ---------------------------------------------------------------------------------------------------------------

def choose_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, cands, t0 = job["world"], job["quick"], [(f, float(v)) for f, v in job["cands"]], time.time()
    cfg = test.test_world(world, "grown", quick)
    starts, seed = look.starts_of(world, quick, "choose")
    n = len(starts)
    o = look.live(cfg, starts.take(list(range(n)) * len(cands)), lambda c, p: written_controller(c, p).mend(levels([{} if f == "nothing" else {f: v} for f, v in cands], n)), seed)
    print(f"{time.time() - t0:7.0f}s choose {world}: {len(cands)} candidates", flush=True)
    return [{"world": world, "family": f, "level": v, "start": int(starts.index[i]), "fitness": float(o["fitness"][c * n + i]),
             "survived": int(o["survived"][c * n + i]), "cause": int(o["cause"][c * n + i])} for c, (f, v) in enumerate(cands) for i in range(n)]


def cells_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Named cells (the written generalist, or some of the nine champions), each with the job's change, in one world on its
    reporting starts."""
    world, quick, names, family, level, t0 = job["world"], job["quick"], tuple(job["names"]), job["family"], job["level"], time.time()
    cfg = test.test_world(world, "grown", quick)
    starts, seed = look.starts_of(world, quick)
    n = len(starts)
    if names == (WRITTEN,):
        make = lambda c, p: written_controller(c, p).mend(levels([{family: level}], p))  # noqa: E731
    else:
        params = look.champion_params(cfg, names, n, job["records"]["runs"])
        make = lambda c, p: Mended(c, params).mend(levels([{family: level}], p))  # noqa: E731
    o = look.live(cfg, starts.take(list(range(n)) * len(names)), make, seed)
    print(f"{time.time() - t0:7.0f}s {world}: {', '.join(names)} with {family} {level:g}", flush=True)
    return [r for c, name in enumerate(names) for r in test.per_start(world, mended(name, family, level), starts, {k: v[c * n:(c + 1) * n] for k, v in o.items()})]


# --- running -----------------------------------------------------------------------------------------------------------------

def chosen(out_root: Path) -> Dict[str, Any]:
    """Each family's level, and the best family, from the choosing starts (§5)."""
    with (out_root / "choose" / "per_start.csv").open() as f:
        rows = list(csv.DictReader(f))
    by: Dict[Tuple[str, float], Dict[str, float]] = {}
    for f_, v in candidates():
        by[(f_, v)] = {w: float(np.mean([float(r["fitness"]) for r in rows if r["world"] == w and r["family"] == f_ and float(r["level"]) == v])) for w in TRAINED}
    mean = {k: float(np.mean(list(v.values()))) for k, v in by.items()}
    choice = {f_: max(vs, key=lambda v, f_=f_: mean[(f_, v)]) for f_, vs in FAMILIES.items()}
    best = max(FAMILIES, key=lambda f_: mean[(f_, choice[f_])])
    return {"choice": choice, "family": best, "level": choice[best], "table": {f"{f_} {v:g}": {"mean": mean[(f_, v)], **by[(f_, v)]} for f_, v in candidates()}}


def jobs_for(part: str, out_root: Path, quick: bool, records: Mapping[str, Path]) -> List[Dict[str, Any]]:
    if part == "choose":
        cands = candidates()
        return [{"world": w, "quick": quick, "cands": cands[i:i + 4]} for w in TRAINED for i in range(0, len(cands), 4)]
    pick, common = chosen(out_root), {"quick": quick, "records": records}
    if part == "report":
        return [{"world": w, "names": (WRITTEN,), "family": f, "level": pick["choice"][f], **common} for w in TRAINED for f in FAMILIES]
    return [{"world": w, "names": names, "family": pick["family"], "level": pick["level"], **common} for w in TRAINED + HELD for names in THREES + ((WRITTEN,),)]


PARTS = {"choose": (choose_job, look.CHOOSE_COLUMNS), "report": (cells_job, look.MEND_COLUMNS), "champions": (cells_job, look.MEND_COLUMNS)}


def run_part(part: str, out_root: Path, workers: int, quick: bool, records: Mapping[str, Path] = RECORDS) -> Path:
    fn, columns = PARTS[part]
    jobs, out, t0 = jobs_for(part, out_root, quick, records), out_root / part, time.time()
    manifest = build_manifest(protocol=f"stage16/jump/{part}", settings={"part": part, "champions": list(CHAMPIONS), "written": WRITTEN, "families": {k: list(v) for k, v in FAMILIES.items()}, "lit": LIT,
                                                                         "engine": "the reference (protocell.sim.simulate)",
                                                                         "chosen": None if part == "choose" else {k: v for k, v in chosen(out_root).items() if k != "table"}, "quick": quick},
                              seeds=[test.TEST_SEED, stage10e.SEED], extra={"out": str(out)})
    if workers > 1:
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

def read(out_root: Path, quick: bool, records: Mapping[str, Path] = RECORDS, skies: Path = look.DEFAULT_OUT / "skies" / "per_start.csv") -> Dict[str, Any]:
    resamples = 200 if quick else RESAMPLES
    bars, bar_rows = json.loads((records["bars"] / "summary.json").read_text()), test.load_rows(records["bars"] / "per_start.csv")
    rec = {**test.load_rows(records["written"]), **test.load_rows(records["champions"] / "cells/per_start.csv")}
    held_bars, held_bar_rows = json.loads((records["held_bars"] / "summary.json").read_text()), test.load_rows(records["held_bars"] / "per_start.csv")
    held_rec = test.load_rows(records["champions"] / "held/per_start.csv")
    f = lambda rows, w, c: test.series(rows, w, c)[0]  # noqa: E731
    bar_of = lambda w: f(bar_rows, w, bars[w]["body_bar"]) if w in TRAINED else f(held_bar_rows, w, held_bars[w]["body_bar"])  # noqa: E731
    still_of = lambda w: f(bar_rows, w, "still") if w in TRAINED else f(held_bar_rows, w, "still")  # noqa: E731
    key = 0

    def ci(x: np.ndarray) -> Dict[str, float]:
        nonlocal key
        m, lo, hi = bootstrap_ci(x, key, resamples, seed=BOOTSTRAP_SEED)
        key += 1
        return {"mean": m, "low": lo, "high": hi}

    pick, rep, ch = chosen(out_root), test.load_rows(out_root / "report" / "per_start.csv"), test.load_rows(out_root / "champions" / "per_start.csv")
    fams: Dict[str, Any] = {}
    gap = float((bar_of("flicker") - f(rec, "flicker", WRITTEN)).mean())
    for fam in FAMILIES:
        name = mended(WRITTEN, fam, pick["choice"][fam])
        change = {w: ci(f(rep, w, name) - f(rec, w, WRITTEN)) for w in TRAINED}
        share = look.over(change["flicker"]["mean"], gap)
        fams[fam] = {"level": pick["choice"][fam], "score": {w: float(f(rep, w, name).mean()) for w in TRAINED}, "change": change, "share_of_the_gap_under_flicker": share,
                     "works": share >= WORKS_SHARE and all(change[w]["mean"] >= -WORKS_COST for w in TRAINED if w != "flicker")}
    fam, level = pick["family"], pick["level"]
    cells: Dict[str, Any] = {}
    for c in CHAMPIONS + (WRITTEN,):
        cells[c] = {}
        for w in TRAINED + HELD:
            before, after = f(rec if w in TRAINED else held_rec, w, c), f(ch, w, mended(c, fam, level))
            shares = [stage7.gap_share(x, bar_of(w), still_of(w), resamples, 1000 + key, BOOTSTRAP_SEED)[0] for x in (before, after)]
            cells[c][w] = {"before": float(before.mean()), "after": float(after.mean()), "lived": float(test.series(ch, w, mended(c, fam, level))[1].mean()), "share_before": shares[0], "share_after": shares[1]}
    nine = {w: ci(np.mean([f(ch, w, mended(c, fam, level)) - f(rec if w in TRAINED else held_rec, w, c) for c in CHAMPIONS], axis=0)) for w in TRAINED + HELD}
    job = {k: [c for c in CHAMPIONS if all(cells[c][w][k] >= test.JOB for w in TRAINED)] for k in ("share_before", "share_after")}
    better = [c for c in CHAMPIONS if cells[c]["flicker"]["after"] > cells[c]["flicker"]["before"]]
    with skies.open() as g:
        body_only = float(np.mean([float(r["fitness"]) for r in csv.DictReader(g) if r["sky"] == "body only" and r["cell"] in CHAMPIONS]))
    after_mean = float(np.mean([cells[c]["flicker"]["after"] for c in CHAMPIONS]))
    three = [pick["table"][f"jump {v:g}"]["mean"] for v in FAMILIES["jump"]]
    share = {k: v["share_of_the_gap_under_flicker"] for k, v in fams.items()}
    predictions = [
        (1, "the jump works and is the best family, its three levels within 0.01 of one another", fams["jump"]["works"] and fam == "jump" and max(three) - min(three) <= 0.01),
        (2, "the limit by day closes less than half of the gap", share["limit by day"] < WORKS_SHARE),
        (3, "ignoring by day closes some of the gap, more than the limit and less than the jump", share["ignore by day"] > 0 and share["limit by day"] < share["ignore by day"] < share["jump"]),
        (4, "the nine rise by at least 0.04 under flicker, at least eight of them do, and at least five do the bar's job in all four trained worlds",
         nine["flicker"]["mean"] >= 0.04 and len(better) >= 8 and len(job["share_after"]) >= 5),
        (5, "mended, the nine come within 0.015 of their score with the clouds on the body only", abs(after_mean - body_only) <= 0.015),
        (6, "the nine rise by at least 0.02 in each held-back world with clouds and move by under 0.01 in each without",
         all(nine[w]["mean"] >= 0.02 for w in CLOUDED) and all(abs(nine[w]["mean"]) < 0.01 for w in CLEAR))]
    out = {"chosen": pick, "families": fams, "cells": cells, "nine": nine, "job_before": job["share_before"], "job_after": job["share_after"], "better_under_flicker": better,
           "nine_under_flicker": after_mean, "nine_body_only": body_only, "predictions": [{"number": n, "text": t, "holds": bool(h)} for n, t, h in predictions]}
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print("--- on the choosing starts"); [print(f"{k:20s} {v['mean']:.3f}  " + "  ".join(f"{w} {v[w]:.3f}" for w in TRAINED)) for k, v in pick["table"].items()]
    print("--- the families' choices on the reporting starts (change from the written generalist as it was)")
    for k, v in fams.items():
        print(f"{k} {v['level']:g}: " + ", ".join(f"{w} {v['score'][w]:.3f} ({c['mean']:+.3f} [{c['low']:+.3f}, {c['high']:+.3f}])" for w, c in v["change"].items())
              + f"; share of the gap under flicker {v['share_of_the_gap_under_flicker']:.2f}; " + ("works" if v["works"] else "does not work"), flush=True)
    print(f"--- the mend ({fam} {level:g}) on the frozen cells: before -> after (share of the bar's gap after)")
    for c, v in cells.items():
        print(f"{c:20s} " + " | ".join(f"{w} {x['before']:.3f}->{x['after']:.3f} ({x['share_after']:.2f})" for w, x in v.items()), flush=True)
    print("the nine's change: " + "; ".join(f"{w} {v['mean']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]" for w, v in nine.items()))
    print(f"the bar's job in all four trained worlds: before {len(job['share_before'])} of 9, after {len(job['share_after'])} of 9 {job['share_after']}; better under flicker {len(better)} of 9; "
          f"the nine under flicker {after_mean:.3f}, with the clouds on the body only {body_only:.3f}")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, nargs="+", choices=list(PARTS) + ["read"])
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    result: Any = None
    for part in args.part:
        result = read(args.out, args.quick) if part == "read" else run_part(part, args.out, args.workers, args.quick)
    return result


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
