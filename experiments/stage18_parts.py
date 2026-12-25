"""What did it, in a champion of the second rules' pilots? After the reading, in no plan (docs/prereg/stage18.md §14, §15).

``--side hunters`` or ``--side eaters``:
  ``swap``      swimmer and keeper swapped among the champion grown together, the one bolted on and the cell both began as, each among
                what it was evolved against.
  ``meets``     (the light-eaters' side) every light-eater there is among every hunter there is, and among none.
  ``swimmers``  the swimmers that evolved, taken out of their cells, at the finished swimmer's old work: alone in a world without harm.

The first two on the searches' compiled pool, 24 pools a world of the four trained worlds (seed 77), which no search, choice or test
uses; the swimmers on the reference, on the judging pools' starts (1 to 25, seed 95).

``--fit``: do the two parts fit one another? The swapped cells again on 100 pools a world (seed 78, whose first two a world stage 18's
step probe had used; §15's last note). Two marks, written in §15 before these pools were run:
  each keeper is its own swimmer's   with the evolved swimmer the grown one's keeper does better than the bolted one's, and with the
                                     finished swimmer the bolted one's does better than the grown one's: both intervals above 0.
  more together than apart           what the grown one's two parts are worth together, over the cell both began as, is more than
                                     what each is worth alone there, added up: the interval above 0.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage18_parts --side eaters --workers 2
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage10b, stage18, stage18_test
from experiments.stage1 import bootstrap_ci
from protocell import cell, fastpool, keeper
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.pool import EATEN
from protocell.poolsearch import met
from protocell.tables import write_csv
from protocell.world import sample_starts

MODE, EACH, SEED = "k-forage-grown", 24, 77
FIT_EACH, FIT_SEED = 100, 78
REPLICATE = stage18.SECOND + 1
DEFAULT_OUT = stage18.DEFAULT_OUT / "pilot-look"
GROWN, ITS_SWIMMER, ITS_KEEPER, BOLTED, BOTH, BEGAN = ("grown together", "its swimmer, the keeper it began with", "the finished swimmer, its keeper", "bolted on",
                                                       "the grown one's swimmer, the bolted one's keeper", "the cell both began as")
NO_HUNTER = "none"
COLUMNS = ("part", "cell", "against", "world", "pool", "score", "lived", "eaten", "hunter", "hunter_lived", "catches_a_day")
RESAMPLES, BOOTSTRAP_SEED = 10_000, 183


def champion(cfg: Config, arm: str, replicate: int, runs: Path) -> np.ndarray:
    """A run's champion as a genome of the grown wiring: the same network."""
    return stage18.as_grown(cfg, arm, np.asarray(json.loads((runs / stage18.run_dir(arm, replicate) / "champion.json").read_text())["genome"], dtype=np.float64))


def swapped(cfg: Config, side: str, runs: Path) -> Dict[str, np.ndarray]:
    """Both champions and the cell they began as, with swimmers and keepers swapped."""
    lay = keeper.layout(cfg, MODE)

    def mix(swimmer: np.ndarray, keeps: np.ndarray) -> np.ndarray:
        g = np.zeros(lay.length)
        g[lay.blocks["seeker"]], g[lay.blocks["forager"]] = swimmer[lay.blocks["seeker"]], keeps[lay.blocks["forager"]]
        return g

    began = stage18.start_genome(cfg, f"{side}-grown", REPLICATE, runs)
    grown, bolted = (champion(cfg, f"{side}-{w}", REPLICATE, runs) for w in ("grown", "bolted"))
    return {GROWN: grown, ITS_SWIMMER: mix(grown, began), ITS_KEEPER: mix(began, grown), BOLTED: bolted, BOTH: mix(grown, bolted), BEGAN: began}


def eaters_there_are(cfg: Config, runs: Path) -> Dict[str, np.ndarray]:
    out = {f"{c['arm']} {c['seed']}": stage18.as_grown(cfg, c["arm"], np.asarray(c["genome"], dtype=np.float64)) for c in stage18.prey(runs)["cells"]}
    return {**out, **{f"{a} {stage18.seed_for(a, REPLICATE)}": champion(cfg, a, REPLICATE, runs) for a in ("eaters-bolted", "eaters-grown")}}


def hunters_there_are(cfg: Config, runs: Path) -> Dict[str, np.ndarray]:
    return {"the start hunter": stage18.start_genome(cfg, "hunters-grown", REPLICATE, runs), **{f"{a} {stage18.seed_for(a, REPLICATE)}": champion(cfg, a, REPLICATE, runs) for a in ("hunters-bolted", "hunters-grown")}}


def swimmers(cfg: Config, runs: Path) -> Dict[str, List[float]]:
    at = keeper.layout(cfg, MODE).blocks["seeker"]
    evolved = {k: g for k, g in {**eaters_there_are(cfg, runs), **hunters_there_are(cfg, runs)}.items() if "grown" in k}  # only these could change
    return {"the finished swimmer": stage10b.reference_genome().tolist(), **{f"{k}'s swimmer": g[at].tolist() for k, g in evolved.items()}}


def told(part: str, name: str, against: str, world: str, number: int, day: int, r: Any, k: int) -> Dict[str, Any]:
    hunted = r.hunter_fitness.shape[1] > 0
    return {"part": part, "cell": name, "against": against, "world": world, "pool": number, "score": float(r.eater_fitness[k].mean()), "lived": float(r.eater_survived[k].mean()), "eaten": float((r.eater_cause[k] == EATEN).mean()),
            "hunter": float(r.hunter_fitness[k, 0]) if hunted else -1.0, "hunter_lived": int(r.hunter_survived[k, 0]) if hunted else -1, "catches_a_day": float(r.catches[k] / (r.ticks[k] / day))}


def job(j: Mapping[str, Any]) -> Any:
    part, side, world, runs, each, t0 = j["part"], j["side"], j["world"], j["runs"], j["each"], time.time()
    c, rules = stage18.world(world, j["quick"]), stage18.SECOND_RULES
    if part == "swimmers":
        return stage18_test.swimmers_job({"part": part, "world": world, "quick": j["quick"], "pools": (1, 25), "genomes": swimmers(c, runs)})
    seed = j.get("seed", SEED)
    starts, rows = sample_starts(c, "cave", each, seed), []
    decode = lambda cells: cell.decode(c, MODE, np.array(list(cells.values())))  # noqa: E731
    if part == "swap":
        cells = swapped(c, side, runs)
        mine, theirs = decode(cells), stage18.opponents(c, f"{side}-grown", runs, REPLICATE)
        for i in range(each):
            other = met(starts.index[i], len(theirs))
            teams = [fastpool.Team(k, other) if side == "eaters" else fastpool.Team(other, k) for k in range(len(cells))]
            r, _ = fastpool.run_pools(c, starts, i, rules, *((mine, theirs) if side == "eaters" else (theirs, mine)), teams, seed=seed)
            rows += [told(part, name, "what it was evolved against", world, int(starts.index[i]), c.day_ticks, r, k) for k, name in enumerate(cells)]
    else:
        eaters, hunters = eaters_there_are(c, runs), hunters_there_are(c, runs)
        pairs = [(e, h) for e in range(len(eaters)) for h in range(len(hunters))]
        for i in range(each):
            r, _ = fastpool.run_pools(c, starts, i, rules, decode(eaters), decode(hunters), [fastpool.Team(e, h) for e, h in pairs], seed=SEED)
            alone, _ = fastpool.run_pools(c, starts, i, dataclasses.replace(rules, hunters=0), decode(eaters), None, [fastpool.Team(e) for e in range(len(eaters))], seed=SEED)
            rows += [told(part, list(eaters)[e], list(hunters)[h], world, int(starts.index[i]), c.day_ticks, r, k) for k, (e, h) in enumerate(pairs)]
            rows += [told(part, name, NO_HUNTER, world, int(starts.index[i]), c.day_ticks, alone, k) for k, name in enumerate(eaters)]
    print(f"{time.time() - t0:7.0f}s {part}, {world}", flush=True)
    return rows


def tell(rows: Sequence[Mapping[str, Any]], swam: Sequence[Mapping[str, Any]], side: str, resamples: int = RESAMPLES) -> Dict[str, Any]:
    """Every cell's means, and for the swapped cells what each differs by from the cell both began as, paired by pool."""
    out: Dict[str, Any] = {"swap": {}, "meets": {}, "swimmers": {}}
    mark = "score" if side == "eaters" else "hunter"
    f = lambda m, k: np.array([r[k] for r in m], dtype=float)  # noqa: E731
    began = [r for r in rows if r["part"] == "swap" and r["cell"] == BEGAN]
    for key, name in enumerate(dict.fromkeys(r["cell"] for r in rows if r["part"] == "swap")):
        m = [r for r in rows if r["part"] == "swap" and r["cell"] == name]
        less = bootstrap_ci(f(m, mark) - f(began, mark), key, resamples, seed=BOOTSTRAP_SEED)
        out["swap"][name] = {**{k: float(f(m, k).mean()) for k in COLUMNS[5:]}, "less_began": dict(zip(("mean", "low", "high"), less))}
        v = out["swap"][name]
        print(f"{name:50s} light-eaters {v['score']:.3f}, {v['eaten']:.0%} eaten; the hunter {v['hunter']:.3f}, {v['hunter_lived']:.0%} live, {v['catches_a_day']:.1f} catches a day; "
              f"less the cell both began as {less[0]:+.3f} [{less[1]:+.3f}, {less[2]:+.3f}]", flush=True)
    for name in dict.fromkeys(r["cell"] for r in rows if r["part"] == "meets"):
        out["meets"][name] = {}
        for h in dict.fromkeys(r["against"] for r in rows if r["part"] == "meets"):
            m = [r for r in rows if r["part"] == "meets" and r["cell"] == name and r["against"] == h]
            out["meets"][name][h] = {k: float(f(m, k).mean()) for k in COLUMNS[5:]}
        print(f"{name:22s} " + "; ".join(f"{h}: {v['score']:.3f}" + ("" if h == NO_HUNTER else f" ({v['hunter_lived']:.0%} of its lives last)") for h, v in out["meets"][name].items()), flush=True)
    for name in swam[0]["score"] if swam else ():
        out["swimmers"][name] = {k: float(np.mean([s[k][name] for s in swam])) for k in ("score", "crossing")}
        print(f"{name:32s} alone, without harm, {out['swimmers'][name]['score']:.3f}; crossing the pool to the light {out['swimmers'][name]['crossing']:.2f} R a tick", flush=True)
    return out


def fits(rows: Sequence[Mapping[str, Any]], side: str, resamples: int = RESAMPLES) -> Dict[str, Any]:
    """The two marks of ``--fit``, each difference paired by pool."""
    f = {name: np.array([r["score" if side == "eaters" else "hunter"] for r in rows if r["cell"] == name]) for name in dict.fromkeys(r["cell"] for r in rows)}
    differences = {"with the evolved swimmer, the grown one's keeper less the bolted one's": f[GROWN] - f[BOTH], "with the finished swimmer, the bolted one's keeper less the grown one's": f[BOLTED] - f[ITS_KEEPER],
                   "both parts together less each alone, added up": (f[GROWN] - f[BEGAN]) - (f[ITS_SWIMMER] - f[BEGAN]) - (f[ITS_KEEPER] - f[BEGAN])}
    told_ = {name: dict(zip(("mean", "low", "high"), bootstrap_ci(d, 10 + k, resamples, seed=BOOTSTRAP_SEED))) for k, (name, d) in enumerate(differences.items())}
    own, other, more = (v["low"] > 0 for v in told_.values())
    out = {"pools": len(f[GROWN]), "score": {k: float(v.mean()) for k, v in f.items()}, "differences": told_, "each keeper is its own swimmer's": bool(own and other), "more together than apart": bool(more)}
    for name, v in out["score"].items():
        print(f"{name:50s} {v:.3f}")
    for name, v in told_.items():
        print(f"{name}: {v['mean']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]")
    for k in ("each keeper is its own swimmer's", "more together than apart"):
        print(f"{k}: {'holds' if out[k] else 'FAILS'}", flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--side", choices=["hunters", "eaters"], required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--fit", action="store_true", help="only the swapped cells, on new pools, by the two marks above")
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--runs", type=Path, default=stage18.DEFAULT_OUT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    each, seed, t0, out = 2 if args.quick else FIT_EACH if args.fit else EACH, FIT_SEED if args.fit else SEED, time.time(), args.out / f"{'fit' if args.fit else 'parts'}-{args.side}"
    manifest = build_manifest(protocol="stage18/parts", settings={"side": args.side, "rules": stage18.SECOND_RULES.__dict__, "each": each, "engine": "the compiled pool (protocell/fastpool.py); the swimmers on the reference", "quick": args.quick},
                              seeds=[seed] if args.fit else [seed, stage18_test.test.TEST_SEED], extra={"out": str(out)})
    parts = ("swap", "meets", "swimmers") if args.side == "eaters" and not args.fit else ("swap",)
    jobs = [{"part": p, "side": args.side, "world": w, "runs": args.runs, "each": each, "quick": args.quick, "seed": seed} for p in parts for w in stage18.TRAINED]
    with ProcessPoolExecutor(max_workers=max(1, args.workers)) as ex:
        done = list(zip(jobs, ex.map(job, jobs)))
    rows, swam = [r for j, rs in done if j["part"] != "swimmers" for r in rs], [s for j, s in done if j["part"] == "swimmers"]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", COLUMNS, rows)
    summary = fits(rows, args.side, 200 if args.quick else RESAMPLES) if args.fit else tell(rows, swam, args.side, 200 if args.quick else RESAMPLES)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=args.workers)
    write_manifest(out / "manifest.json", manifest)
    return summary


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
