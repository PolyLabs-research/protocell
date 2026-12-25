"""Stage 19's runs judged (docs/prereg/stage19.md §5): among the light-eater they met, on pools that no search and no choice uses.

Parts:
  ``live``  pools 1 to 25 of each trained world (seed 95), on the reference: the hunter all three began as, the same with the dial set by
            hand (D151), and the three champions. How they do; and how fast each swims and where its dial and its valves stand, by how
            near its nearest prey is.
  ``fit``   do the two parts of the hunter grown with the dial fit one another? Its swimmer and its keeper swapped with the bolted one's
            and with those both began with, on 100 other pools a world (seed 1902), on the compiled pool.
  ``read``  the marks and the predictions.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage19_look --part live --workers 2
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage18, stage18_look, stage19
from experiments.stage1 import bootstrap_ci
from protocell import cell, fastpool, keeper, pool
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.tables import write_csv
from protocell.world import sample_starts

POOLS, SEED = stage18_look.POOLS, stage18_look.test.TEST_SEED
FIT_EACH, FIT_SEED, BOOTSTRAP_SEED, RESAMPLES = 100, 1902, 1903, 10_000
EDGES = stage18_look.EDGES  # R: how near the nearest light-eater is
NEAR, FAR = 400.0, 1000.0
BEGAN, HAND, ARMS = stage19.BEGAN, stage19.HAND, stage19.ARMS
GROWN, BOLTED, TWIN = ARMS
WHO = (BEGAN, HAND, *ARMS)
ITS_SWIMMER, ITS_KEEPER, CROSSED = "the grown one's swimmer, a silent keeper", "the swimmer they began with, the grown one's keeper", "the grown one's swimmer, the bolted one's keeper"
OWN, MORE = "each keeper is its own swimmer's", "more together than apart"


def champion(cfg: Config, arm: str, out_root: Path) -> np.ndarray:
    """An arm's champion as a genome of the grown wiring: from its finished run, or for one cut by its pod's deadline from its checkpoint."""
    rec = stage19.run_record(out_root / stage19.run_dir(arm, 1))
    if rec is None:
        raise SystemExit(f"{arm} has no run")
    return stage19.as_grown(cfg, arm, rec["champion"]["genome"])


class Use(stage18_look.Hunt):
    """And where the dial stands, by how near the nearest light-eater is (a hunter without one: 1)."""

    def __init__(self, eaters: int, most: float) -> None:
        super().__init__(eaters)
        self.most, self.sums["dial"] = most, np.zeros(len(EDGES) - 1)
        self.longest = stage18_look.NEWBORN * max(1.0, most)  # a dial lengthens a body's longest step; the first reading forgot it (D153)

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        super().__call__(t, s)
        _, place, on = self.before
        out, p = s["hunters"].output, s["hunters"].params
        np.add.at(self.sums["dial"], place[on], keeper.throttle(out[on, p.valve + keeper.THROTTLE], self.most) if self.most != 1.0 else 1.0)


def live_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One hunter in one world, on the reference."""
    world, who, quick, out, t0 = job["world"], job["who"], job["quick"], job["out"], time.time()
    cfg, rules = stage19.world(world, quick, out), stage19.TWIN if job["who"] in (BEGAN, TWIN) else stage19.DIAL
    lo, hi = (1, 2) if quick else POOLS
    starts = sample_starts(cfg, "cave", hi, SEED).take(range(lo - 1, hi))
    genome = stage19.start_genome(cfg, GROWN) if who == BEGAN else stage19.by_hand(cfg) if who == HAND else champion(cfg, who, out)
    use = Use(rules.eaters, rules.sprint)
    r = stage19.on_the_reference(cfg, starts, rules, genome, out, SEED, observe=use)
    print(f"{time.time() - t0:7.0f}s {world}, {who}", flush=True)
    return {"world": world, "who": who, "sums": {k: v.tolist() for k, v in use.sums.items()},
            "rows": [{"pool": int(starts.index[i]), "score": float(r.hunter_fitness[i, 0]), "lived": int(r.hunter_survived[i, 0]), "death": int(r.hunter_death[i, 0]), "catches": int(r.catches[i]), "days": float(r.ticks[i] / cfg.day_ticks),
                      "eaten_reserve": float(r.eaten_reserve[i]), "eaters": float(r.eater_fitness[i].mean()), "eaters_lived": float(r.eater_survived[i].mean()), "eaten": float((r.eater_cause[i] == pool.EATEN).mean())} for i in range(len(starts))]}


def live(out_root: Path, workers: int, quick: bool) -> Path:
    out, t0 = out_root / "look", time.time()
    manifest = build_manifest(protocol="stage19/look", settings={"rules": {"twin": stage19.TWIN.__dict__, "dial": stage19.DIAL.__dict__}, "pools": list(POOLS), "who": list(WHO), "by_hand": list(stage19.BY_HAND),
                                                                 "engine": "the reference (protocell.pool)", "quick": quick}, seeds=[SEED], extra={"out": str(out)})
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        results = list(ex.map(live_job, [{"world": w, "who": x, "quick": quick, "out": out_root} for x in WHO for w in stage19.TRAINED]))
    out.mkdir(parents=True, exist_ok=True)
    (out / "look.json").write_text(json.dumps({"edges": [float(e) if np.isfinite(e) else None for e in EDGES], "results": results}) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


# --- do the two parts fit one another ----------------------------------------------------------------------------------------

def swapped(cfg: Config, out_root: Path) -> Dict[str, np.ndarray]:
    """The two hunters with a dial and the one both began as, with swimmers and keepers swapped."""
    lay = keeper.layout(cfg, stage19.MODE)
    grown, bolted, began = champion(cfg, GROWN, out_root), champion(cfg, BOLTED, out_root), stage19.start_genome(cfg, GROWN)

    def mix(swimmer: np.ndarray, keeps: np.ndarray) -> np.ndarray:
        g = np.zeros(lay.length)
        g[lay.blocks["seeker"]], g[lay.blocks["forager"]] = swimmer[lay.blocks["seeker"]], keeps[lay.blocks["forager"]]
        return g
    return {GROWN: grown, ITS_SWIMMER: mix(grown, began), ITS_KEEPER: mix(began, grown), BOLTED: bolted, CROSSED: mix(grown, bolted), BEGAN: began}


def fit_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, each, t0 = job["world"], job["quick"], job["out"], 2 if job["quick"] else FIT_EACH, time.time()
    cfg = stage19.world(world, quick, out)
    genomes, starts, rows = swapped(cfg, out), sample_starts(cfg, "cave", each, FIT_SEED), []
    mine, theirs = cell.decode(cfg, stage19.MODE, np.array(list(genomes.values()))), stage19.opponents(cfg, out)
    for i in range(each):
        r, _ = fastpool.run_pools(cfg, starts, i, stage19.DIAL, theirs, mine, [fastpool.Team(0, k) for k in range(len(genomes))], seed=FIT_SEED)
        rows += [{"world": world, "pool": int(starts.index[i]), "cell": name, "score": float(r.hunter_fitness[k, 0]), "lived": int(r.hunter_survived[k, 0])} for k, name in enumerate(genomes)]
    print(f"{time.time() - t0:7.0f}s the fit, {world}", flush=True)
    return rows


def fit(out_root: Path, workers: int, quick: bool) -> Path:
    out, t0 = out_root / "fit", time.time()
    manifest = build_manifest(protocol="stage19/fit", settings={"rules": stage19.DIAL.__dict__, "each": 2 if quick else FIT_EACH, "engine": "the compiled pool (protocell/fastpool.py)", "quick": quick}, seeds=[FIT_SEED], extra={"out": str(out)})
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = [r for rs in ex.map(fit_job, [{"world": w, "quick": quick, "out": out_root} for w in stage19.TRAINED]) for r in rs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


def fits(rows: Sequence[Mapping[str, Any]], resamples: int = RESAMPLES) -> Dict[str, Any]:
    """The two marks of the fit, each difference paired by pool."""
    f = {name: np.array([float(r["score"]) for r in rows if r["cell"] == name]) for name in dict.fromkeys(r["cell"] for r in rows)}
    differences = {"with the grown one's swimmer, its own keeper less the bolted one's": f[GROWN] - f[CROSSED], "with the swimmer they began with, the bolted one's keeper less the grown one's": f[BOLTED] - f[ITS_KEEPER],
                   "the grown one's two parts together less each alone, added up": (f[GROWN] - f[BEGAN]) - (f[ITS_SWIMMER] - f[BEGAN]) - (f[ITS_KEEPER] - f[BEGAN])}
    told = {name: dict(zip(("mean", "low", "high"), bootstrap_ci(d, 40 + k, resamples, seed=BOOTSTRAP_SEED))) for k, (name, d) in enumerate(differences.items())}
    own, other, more = (v["low"] > 0 for v in told.values())
    lived = {name: float(np.mean([int(r["lived"]) for r in rows if r["cell"] == name])) for name in f}
    return {"pools": len(f[GROWN]), "score": {k: float(v.mean()) for k, v in f.items()}, "lived": lived, "differences": told, OWN: bool(own and other), MORE: bool(more)}


# --- the reading -------------------------------------------------------------------------------------------------------------

def read(out_root: Path, quick: bool = False) -> Dict[str, Any]:
    """The plan's marks and predictions."""
    import csv

    resamples = 200 if quick else RESAMPLES
    results = json.loads((out_root / "look" / "look.json").read_text())["results"]
    near, far = int(np.searchsorted(EDGES, NEAR)), int(np.searchsorted(EDGES, FAR))
    data: Dict[str, Dict[str, np.ndarray]] = {}
    told: Dict[str, Dict[str, Any]] = {}
    for key, who in enumerate(WHO):
        mine = sorted((r for r in results if r["who"] == who), key=lambda r: stage19.TRAINED.index(r["world"]))
        data[who] = c = {k: np.array([[row[k] for row in r["rows"]] for r in mine], dtype=float) for k in mine[0]["rows"][0]}
        use = {k: np.sum([r["sums"][k] for r in mine], axis=0) for k in mine[0]["sums"]}
        less = bootstrap_ci((c["score"] - data[BEGAN]["score"]).ravel(), key, resamples, seed=BOOTSTRAP_SEED)
        over = lambda k, of, cut: float(use[k][cut].sum() / max(1.0, use[of][cut].sum()))  # noqa: E731, B023
        told[who] = {"score": float(c["score"].mean()), "by_world": dict(zip(stage19.TRAINED, map(float, c["score"].mean(axis=1)))), "lived": float(c["lived"].mean()), "less_began": dict(zip(("mean", "low", "high"), less)),
                     "catches_a_day": float((c["catches"] / c["days"]).mean()), "eaters": float(c["eaters"].mean()), "eaten": float(c["eaten"].mean()), "way_near": over("way", "moves", slice(0, near)),
                     "dial_near": over("dial", "ticks", slice(0, near)), "dial_far": over("dial", "ticks", slice(far, None)), **{k: (use[k] / np.maximum(use["moves" if k == "way" else "ticks"], 1.0)).tolist() for k in ("way", "dial", "food", "other", "beat")},
                     "works": bool(less[1] > 0), "makes_a_living": bool(c["lived"].mean() >= stage18.LIVING)}
    apart = lambda a, b, key: dict(zip(("mean", "low", "high"), bootstrap_ci((data[a]["score"] - data[b]["score"]).ravel(), key, resamples, seed=BOOTSTRAP_SEED)))  # noqa: E731
    worth, together, hand = apart(GROWN, TWIN, 20), apart(GROWN, BOLTED, 21), apart(GROWN, HAND, 22)
    with (out_root / "fit" / "per_pool.csv").open() as fh:
        parts = fits(list(csv.DictReader(fh)), resamples)
    g, b, t = (told[a] for a in ARMS)
    predictions = [(1, "all three work: each beats the hunter they began as, the interval above 0", all(x["works"] for x in (g, b, t))),
                   (2, "both with the dial make a living and the twin does not: at least half of a hunter's lives last", g["makes_a_living"] and b["makes_a_living"] and not t["makes_a_living"]),
                   (3, "the dial is worth at least 0.20 to a hunter that can change everything: with it less without, the interval clear of 0", worth["mean"] >= 0.20 and worth["low"] > 0),
                   (4, "grown together is ahead of bolted on, both with the dial, the interval clear of 0", together["low"] > 0),
                   (5, "the grown one uses it as a dial: within 400 R of its prey it stands at least 1.2 times as high as beyond 1000 R", g["dial_near"] >= 1.2 * g["dial_far"]),
                   (6, "the grown one's two parts fit one another: both marks", parts[OWN] and parts[MORE]),
                   (7, "the grown one is ahead of the dial set by hand, the interval clear of 0", hand["low"] > 0)]
    out = {"hunters": told, "the dial's worth: grown with it less grown without": worth, "grown together less bolted on": together, "grown together less the dial set by hand": hand, "fit": parts,
           "predictions": [{"number": n, "text": x, "holds": bool(h)} for n, x, h in predictions]}
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for who, v in told.items():
        print(f"{who:36s} {v['score']:.3f} " + " ".join(f"{w} {x:.3f}" for w, x in v["by_world"].items()) + f"; less the one they began as {v['less_began']['mean']:+.3f} [{v['less_began']['low']:+.3f}, {v['less_began']['high']:+.3f}]; {v['lived']:.0%} live; "
              f"{v['catches_a_day']:.1f} catches a day; the light-eaters {v['eaters']:.3f}, {v['eaten']:.0%} eaten")
        print("    way a tick by its nearest prey " + ", ".join(f"{int(lo)}-{'' if np.isinf(hi) else int(hi)}: {x:.2f}" for lo, hi, x in zip(EDGES[:-1], EDGES[1:], v["way"])) + f"; within {int(NEAR)} R {v['way_near']:.2f}")
        print("    the dial " + " ".join(f"{x:.2f}" for x in v["dial"]) + f" (near {v['dial_near']:.2f}, far {v['dial_far']:.2f}); valves, food " + " ".join(f"{x:+.2f}" for x in v["food"]) + "; other " + " ".join(f"{x:+.2f}" for x in v["other"]), flush=True)
    for name, v in (("the dial's worth, grown with it less grown without", worth), ("grown together less bolted on", together), ("grown together less the dial set by hand", hand)):
        print(f"{name}: {v['mean']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]")
    for name, v in parts["score"].items():
        print(f"the parts, {parts['pools']} pools: {name:52s} {v:.3f}, {parts['lived'][name]:.0%} live")
    for name, v in parts["differences"].items():
        print(f"{name}: {v['mean']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]")
    for k in (OWN, MORE):
        print(f"{k}: {'holds' if parts[k] else 'FAILS'}")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=["live", "fit", "read"])
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=stage19.DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    return (live if args.part == "live" else fit)(args.out, args.workers, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
