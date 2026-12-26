"""Stage 20's runs judged (docs/prereg/stage20.md §5): among the hunter they met, on pools that no search has used and no champion is chosen on.

Parts:
  ``live``  pools 1 to 25 of each trained world (seed 95), on the reference: the light-eater all three began as, the same with its scent hushed,
            that with its dial set by hand to stop when the hunter is near (D154), and the three champions; the first and the champions
            with no hunter too. How they do and how they end; what becomes of the hunter; and how fast each swims and where its dial and
            its valves stand, by how near the hunter is.
  ``fit``   do the two parts of the light-eater grown with something of its own fit one another? Its swimmer and its keeper swapped with the
            bolted one's and with those both began with, on 100 other pools a world (seed 7205), on the compiled pool.
  ``held``  does its keeper do anything from moment to moment? The champions as they are, and with their keeper's dial, its valves or all
            three held at the averages ``live`` found, on 50 more pools a world (seed 7206), on the compiled pool; and beside them the hunter
            19011, held the same way, whose keeper is known to be no more than a setting (D153).
  ``read``  the marks, and a RESULT and a CONTROL line for every guess of docs/prereg/stage20-guesses.md.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage20_look --part live --workers 2
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage18_test, stage19_after, stage20
from experiments.stage1 import bootstrap_ci
from protocell import cell, fastpool, keeper
from protocell.cell import Params
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.tables import write_csv
from protocell.world import sample_starts

POOLS, SEED = (1, 25), stage18_test.test.TEST_SEED
FIT_EACH, FIT_SEED, HELD_EACH, HELD_SEED, BOOTSTRAP_SEED, COIN_SEED, RESAMPLES = 100, 7205, 50, 7206, 7207, 7208, 10_000
EDGES = np.array(stage18_test.EDGES)  # R: how near the hunter is
NEAR, FAR = 400.0, 1000.0
AS_IT_IS, HUSHED, HAND, ARMS = stage20.AS_IT_IS, stage20.HUSHED, stage20.HAND, stage20.ARMS
GROWN, BOLTED, TWIN = ARMS
WHO, ALONE = (AS_IT_IS, HUSHED, HAND, *ARMS), (AS_IT_IS, *ARMS)
ITS_SWIMMER, ITS_KEEPER, CROSSED = "the grown one's swimmer, the keeper it began with", "the swimmer it began with, the grown one's keeper", "the grown one's swimmer, the bolted one's keeper"
OWN, MORE, WORKING = "each keeper is its own swimmer's", "more together than apart", "at work from moment to moment"
HUNTER = "the hunter 19011"
AS_THEY_ARE, DIAL_HELD, VALVES_HELD, ALL_HELD = "as it is", "its dial held", "its valves held", "all three held"
HELD = {AS_THEY_ARE: (), DIAL_HELD: ("dial",), VALVES_HELD: ("food", "other"), ALL_HELD: ("food", "dial", "other")}


def champion(cfg: Config, arm: str, out_root: Path) -> np.ndarray:
    """An arm's champion, whole: from its finished run, or for one cut by its pod's deadline from its checkpoint."""
    rec = stage20.run_record(out_root / stage20.run_dir(arm, 1))
    if rec is None:
        raise SystemExit(f"{arm} has no run")
    return stage20.whole(cfg, arm, rec["champion"]["genome"])


def cell_of(cfg: Config, who: str, out_root: Path) -> Tuple[Any, np.ndarray]:
    """Whose rules, and which genome."""
    return (stage20.parts_of(who)[0], champion(cfg, who, out_root)) if who in ARMS else stage20.cell_of(cfg, who, out_root)


# --- on the reference --------------------------------------------------------------------------------------------------------

class Use(stage18_test.Use):
    """And where the dial stands, by how near the hunter is; and each working neuron's average output over everything it lives."""

    def __init__(self, cfg: Config, starts: Any, eaters: int, hunters: int, most: float) -> None:
        super().__init__(cfg, starts, eaters, hunters)
        self.most, self.sums["dial"] = most, np.zeros((2, len(EDGES) - 1))
        self.outputs = {k: np.zeros(2) for k in ("food", "other", "dial")}  # how many, and their sum

    def __call__(self, t: int, s: Mapping[str, Any]) -> None:
        super().__call__(t, s)
        _, place, on = self.before  # type: ignore[misc]
        out, p = s["eaters"].output, s["eaters"].params
        held = keeper.throttle(out[on, p.dial], self.most) if self.most != 1.0 else np.ones(int(on.sum()))
        np.add.at(self.sums["dial"], (place[0][on], place[1][on]), held)
        for k, j in (("food", p.valve), ("other", p.valve2), ("dial", p.dial)):
            self.outputs[k] += (on.sum(), out[on, j].sum())


def live_job(job: Mapping[str, Any]) -> Dict[str, Any]:
    """One light-eater in one world, among the hunter or with none."""
    world, who, hunted, quick, out, t0 = job["world"], job["who"], job["hunted"], job["quick"], job["out"], time.time()
    cfg = stage20.world(world, quick, out)
    rules, genome = cell_of(cfg, who, out)
    rules = rules if hunted else dataclasses.replace(rules, hunters=0)
    lo, hi = (1, 2) if quick else POOLS
    starts = sample_starts(cfg, "cave", hi, SEED).take(range(lo - 1, hi))
    use = Use(cfg, starts, rules.eaters, rules.hunters, rules.dash) if hunted else None
    r = stage20.on_the_reference(cfg, starts, rules, genome, out, SEED, observe=use)
    print(f"{time.time() - t0:7.0f}s {world}, {who}{'' if hunted else ', no hunter'}", flush=True)
    return {"world": world, "who": who, "hunted": hunted, "use": None if use is None else use.told(), "outputs": None if use is None else {k: v.tolist() for k, v in use.outputs.items()},
            "rows": [{"pool": int(starts.index[i]), **stage20.told(r, i, cfg.day_ticks)} for i in range(len(starts))]}


def live(out_root: Path, workers: int, quick: bool) -> Path:
    out, t0 = out_root / "look", time.time()
    manifest = build_manifest(protocol="stage20/look", settings={"rules": {"twin": stage20.TWIN.__dict__, "hide": stage20.HIDE.__dict__}, "pools": list(POOLS), "who": list(WHO), "alone": list(ALONE),
                                                                 "engine": "the reference (protocell.pool)", "quick": quick}, seeds=[SEED], extra={"out": str(out)})
    jobs = [{"world": w, "who": x, "hunted": h, "quick": quick, "out": out_root} for h, xs in ((True, WHO), (False, ALONE)) for x in xs for w in stage20.TRAINED]
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        results = list(ex.map(live_job, jobs))
    out.mkdir(parents=True, exist_ok=True)
    (out / "look.json").write_text(json.dumps({"edges": [float(e) if np.isfinite(e) else None for e in EDGES], "results": results}) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


# --- do the two parts fit one another, and is the second at work -------------------------------------------------------------

def swapped(cfg: Config, out_root: Path) -> Dict[str, np.ndarray]:
    """The two light-eaters with something of their own and the one both began as, with swimmers and keepers swapped."""
    lay = keeper.layout(cfg, stage20.SIX)
    grown, bolted, began = champion(cfg, GROWN, out_root), champion(cfg, BOLTED, out_root), stage20.start_genome(cfg, GROWN, out_root)
    mix = lambda swimmer, keeps: np.concatenate([swimmer[lay.blocks["seeker"]], keeps[lay.blocks["forager6"]]])  # noqa: E731
    return {GROWN: grown, ITS_SWIMMER: mix(grown, began), ITS_KEEPER: mix(began, grown), BOLTED: bolted, CROSSED: mix(grown, bolted), HUSHED: began}


def join(cells: Sequence[Params]) -> Params:
    """Several networks of one size as one population."""
    return dataclasses.replace(cells[0], **{k: np.concatenate([getattr(p, k) for p in cells]) for k in ("W", "bias", "tau", "gain", "alpha", "body", "nose")})


def fit_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, each, t0 = job["world"], job["quick"], job["out"], 2 if job["quick"] else FIT_EACH, time.time()
    cfg = stage20.world(world, quick, out)
    genomes, starts, rows = swapped(cfg, out), sample_starts(cfg, "cave", each, FIT_SEED), []
    mine, theirs = join([stage20.decoded(cfg, g) for g in genomes.values()]), stage20.opponents(cfg, out)
    for i in range(each):
        r, _ = fastpool.run_pools(cfg, starts, i, stage20.HIDE, mine, theirs, [fastpool.Team(k, 0) for k in range(len(genomes))], seed=FIT_SEED)
        rows += [{"world": world, "pool": int(starts.index[i]), "cell": name, "score": float(r.eater_fitness[k].mean()), "hunter_lived": int(r.hunter_survived[k, 0])} for k, name in enumerate(genomes)]
    print(f"{time.time() - t0:7.0f}s the fit, {world}", flush=True)
    return rows


def still(p: Params, outputs: Mapping[str, float], which: Sequence[str]) -> Params:
    """A network with some of its keeper's working neurons held at an output: deaf, with a bias that gives it."""
    q = dataclasses.replace(p, **{k: getattr(p, k).copy() for k in ("W", "bias", "body", "nose")})
    for k in which:
        j, m = {"food": p.valve, "other": p.valve2, "dial": p.dial}[k], float(np.clip(outputs[k], 1e-9, 1.0 - 1e-9))
        q.W[:, j], q.body[:, j], q.nose[:, j], q.bias[:, j] = 0.0, 0.0, 0.0, np.log(m / (1.0 - m))
    return q


def averages(results: Sequence[Mapping[str, Any]], who: str) -> Dict[str, float]:
    mine = [r["outputs"] for r in results if r["who"] == who and r["hunted"]]
    return {k: float(sum(o[k][1] for o in mine) / sum(o[k][0] for o in mine)) for k in ("food", "other", "dial")}


def held_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, quick, out, each, t0, rows = job["world"], job["quick"], job["out"], 2 if job["quick"] else HELD_EACH, time.time(), []
    cfg = stage20.world(world, quick, out)
    starts, hunter = sample_starts(cfg, "cave", each, HELD_SEED), stage20.opponents(cfg, out)
    for who in (*ARMS, HUNTER):
        hows = {k: v for k, v in HELD.items() if who != TWIN or "dial" not in v} if who != HUNTER else {AS_THEY_ARE: (), ALL_HELD: HELD[ALL_HELD]}  # the twin has no dial
        rules, p = (stage20.TWIN, hunter) if who == HUNTER else (stage20.parts_of(who)[0], stage20.decoded(cfg, champion(cfg, who, out)))
        kinds = join([still(p, job["outputs"][who], which) for which in hows.values()])
        prey = stage20.decoded(cfg, stage20.genome_of("light_eater", out))
        for i in range(each):
            teams = [fastpool.Team(0, k) if who == HUNTER else fastpool.Team(k, 0) for k in range(len(hows))]
            r, _ = fastpool.run_pools(cfg, starts, i, rules, prey if who == HUNTER else kinds, kinds if who == HUNTER else hunter, teams, seed=HELD_SEED)
            rows += [{"world": world, "pool": int(starts.index[i]), "who": who, "how": how, "score": float(r.hunter_fitness[k, 0] if who == HUNTER else r.eater_fitness[k].mean()), "hunter_lived": int(r.hunter_survived[k, 0])} for k, how in enumerate(hows)]
    print(f"{time.time() - t0:7.0f}s held, {world}", flush=True)
    return rows


def pools(part: str, out_root: Path, workers: int, quick: bool) -> Path:
    """The parts on the compiled pool."""
    out, t0 = out_root / part, time.time()
    jobs = [{"world": w, "quick": quick, "out": out_root} for w in stage20.TRAINED]
    if part == "held":
        results = json.loads((out_root / "look" / "look.json").read_text())["results"]
        after = json.loads((stage19_after.stage19.DEFAULT_OUT / "after" / "motion" / "motion.json").read_text())
        hunters = {k: v["mean"] for k, v in stage19_after.told_motion(after, stage19_after.stage19_look.GROWN)["outputs"].items()}
        jobs = [{**j, "outputs": {**{who: averages(results, who) for who in ARMS}, HUNTER: hunters}} for j in jobs]
    manifest = build_manifest(protocol=f"stage20/{part}", settings={"rules": stage20.HIDE.__dict__, "each": 2 if quick else FIT_EACH if part == "fit" else HELD_EACH, "engine": "the compiled pool (protocell/fastpool.py)", "quick": quick},
                              seeds=[FIT_SEED if part == "fit" else HELD_SEED], extra={"out": str(out)})
    with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = [r for rs in ex.map(fit_job if part == "fit" else held_job, jobs) for r in rs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", tuple(rows[0]), rows)
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


# --- the reading -------------------------------------------------------------------------------------------------------------

def ci(d: np.ndarray, key: int, resamples: int) -> Dict[str, float]:
    return dict(zip(("mean", "low", "high"), bootstrap_ci(np.asarray(d, dtype=float).ravel(), key, resamples, seed=BOOTSTRAP_SEED)))


def coin(d: np.ndarray, key: int) -> np.ndarray:
    """The null of a difference: every pool's, its sign drawn by a coin. It keeps how large they are and destroys which way they go."""
    d = np.asarray(d, dtype=float).ravel()
    return d * np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy=(COIN_SEED, key)))).choice([-1.0, 1.0], size=d.shape)


def three(f: Mapping[str, np.ndarray]) -> Dict[str, np.ndarray]:
    """The differences behind the first two marks, a pool each."""
    return {"with the grown one's swimmer, its own keeper less the bolted one's": f[GROWN] - f[CROSSED], "with the swimmer they began with, the bolted one's keeper less the grown one's": f[BOLTED] - f[ITS_KEEPER],
            "the grown one's two parts together less each alone, added up": (f[GROWN] - f[HUSHED]) - (f[ITS_SWIMMER] - f[HUSHED]) - (f[ITS_KEEPER] - f[HUSHED])}


def read(out_root: Path, quick: bool = False) -> Dict[str, Any]:
    """The plan's marks, and every guess's measure with its control."""
    n = 200 if quick else RESAMPLES
    results = json.loads((out_root / "look" / "look.json").read_text())["results"]
    near, far = int(np.searchsorted(EDGES, NEAR)), int(np.searchsorted(EDGES, FAR))

    def rows_of(who: str, hunted: bool) -> Dict[str, np.ndarray]:
        mine = sorted((r for r in results if r["who"] == who and r["hunted"] == hunted), key=lambda r: stage20.TRAINED.index(r["world"]))
        return {k: np.array([[row[k] for row in r["rows"]] for r in mine], dtype=float) for k in mine[0]["rows"][0]}
    data, told = {who: rows_of(who, True) for who in WHO}, {}
    for who in WHO:
        c, began = data[who], AS_IT_IS if who in (AS_IT_IS, TWIN) else HUSHED
        use = {k: np.sum([np.sum(r["use"][k], axis=0) for r in results if r["who"] == who and r["hunted"]], axis=0) for k in ("ticks", "food", "other", "dial", "moves", "way")}
        over = lambda k, of, cut: float(use[k][cut].sum() / max(1.0, use[of][cut].sum()))  # noqa: E731, B023
        less = ci(c["score"] - data[began]["score"], WHO.index(who), n)
        told[who] = {**{k: float(c[k].mean()) for k in ("score", "lived", "eaten", "starved", "hunter", "hunter_lived", "catches_a_day")}, "by_world": dict(zip(stage20.TRAINED, map(float, c["score"].mean(axis=1)))), "began_as": began,
                     "less_began": less, "alone": float(rows_of(who, False)["score"].mean()) if who in ALONE else None, "way_near": over("way", "moves", slice(0, near)), "way_far": over("way", "moves", slice(far, None)),
                     "dial_near": over("dial", "ticks", slice(0, near)), "dial_far": over("dial", "ticks", slice(far, None)), **{k: (use[k] / np.maximum(use["moves" if k == "way" else "ticks"], 1.0)).tolist() for k in ("way", "dial", "food", "other")},
                     "works": bool(less["low"] > 0), "gets_away": bool(c["hunter_lived"].mean() < stage20.stage18.LIVING)}
    score = {who: data[who]["score"].ravel() for who in WHO}
    worth, together, hand = score[GROWN] - score[TWIN], score[GROWN] - score[BOLTED], score[GROWN] - score[HAND]
    evolved = worth - (score[HUSHED] - score[AS_IT_IS])
    with (out_root / "fit" / "per_pool.csv").open() as fh:
        rows = list(csv.DictReader(fh))
    f = {name: np.array([float(r["score"]) for r in rows if r["cell"] == name]) for name in dict.fromkeys(r["cell"] for r in rows)}
    fits = {name: ci(d, 40 + k, n) for k, (name, d) in enumerate(three(f).items())}
    lows = [v["low"] for v in fits.values()]
    with (out_root / "held" / "per_pool.csv").open() as fh:
        rows = list(csv.DictReader(fh))
    held: Dict[str, Any] = {}
    for a, who in enumerate((*ARMS, HUNTER)):
        hows = list(dict.fromkeys(r["how"] for r in rows if r["who"] == who))
        s = {how: np.array([float(r["score"]) for r in rows if r["who"] == who and r["how"] == how]) for how in hows}
        held[who] = {how: {"score": float(s[how].mean()), "costs": ci(s[AS_THEY_ARE] - s[how], 60 + 4 * a + b, n)} for b, how in enumerate(hows)}
    costs = lambda who: held[who][ALL_HELD if ALL_HELD in held[who] else VALVES_HELD]["costs"]  # noqa: E731
    marks = {OWN: bool(lows[0] > 0 and lows[1] > 0), MORE: bool(lows[2] > 0), WORKING: bool(costs(GROWN)["low"] > 0)}
    began = {GROWN: HUSHED, BOLTED: HUSHED, TWIN: AS_IT_IS}
    gain = {arm: score[arm] - score[began[arm]] for arm in ARMS}
    low = lambda d, key: ci(d, key, n)["low"]  # noqa: E731
    guesses = {"G1": (float(gain[GROWN].mean()), float(coin(gain[GROWN], 1).mean())), "G2": (float(gain[BOLTED].mean()), float(coin(gain[BOLTED], 2).mean())), "G3": (low(gain[TWIN], 82), low(coin(gain[TWIN], 3), 83)),
               "G4": (low(together, 84), low(coin(together, 4), 85)), "G5": (min(lows), min(low(coin(d, 50 + k), 86 + k) for k, d in enumerate(three(f).values()))), "G6": (costs(GROWN)["mean"], costs(HUNTER)["mean"]),
               "G7": (told[GROWN]["dial_near"] / max(told[GROWN]["dial_far"], 1e-9), told[HUSHED]["dial_near"] / told[HUSHED]["dial_far"]), "G8": (told[GROWN]["score"], told[HUSHED]["score"]),
               "G9": (float(evolved.mean()), float(coin(evolved, 9).mean()))}
    out = {"light_eaters": told, "what is of its own is worth: grown with it less grown without": ci(worth, 20, n), "the same, less what it was worth before anything evolved": ci(evolved, 23, n), "grown together less bolted on": ci(together, 21, n),
           "grown together less the dial set by hand": ci(hand, 22, n), "fit": {"pools": len(f[GROWN]), "score": {k: float(v.mean()) for k, v in f.items()}, "differences": fits}, "held": held, "marks": marks,
           "guesses": {k: {"measure": v, "control": c} for k, (v, c) in guesses.items()}}
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    show = lambda v: f"{v['mean']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}]"  # noqa: E731
    for who, v in told.items():
        print(f"{who:46s} {v['score']:.3f} " + " ".join(f"{w} {x:.3f}" for w, x in v["by_world"].items()) + f"; less what it began as {show(v['less_began'])}; {v['lived']:.0%} live, {v['eaten']:.0%} eaten, {v['starved']:.0%} starved; "
              f"{v['hunter_lived']:.0%} of the hunter's lives last, {v['catches_a_day']:.1f} catches a day" + (f"; with no hunter {v['alone']:.3f}" if v["alone"] is not None else ""))
        print("    way a tick by the hunter's distance " + ", ".join(f"{int(lo)}-{'' if np.isinf(hi) else int(hi)}: {x:.2f}" for lo, hi, x in zip(EDGES[:-1], EDGES[1:], v["way"])) + f"; near {v['way_near']:.2f}, far {v['way_far']:.2f}")
        print("    the dial " + " ".join(f"{x:.2f}" for x in v["dial"]) + f" (near {v['dial_near']:.2f}, far {v['dial_far']:.2f}); valves, food " + " ".join(f"{x:+.2f}" for x in v["food"]) + "; other " + " ".join(f"{x:+.2f}" for x in v["other"]), flush=True)
    for name in list(out)[1:5]:
        print(f"{name}: {show(out[name])}")
    for name, v in out["fit"]["score"].items():
        print(f"the parts, {out['fit']['pools']} pools: {name:52s} {v:.3f}")
    for name, v in fits.items():
        print(f"{name}: {show(v)}")
    for who, v in held.items():
        print(f"held still, {who}: " + "; ".join(f"{how} {x['score']:.3f}" + ("" if how == AS_THEY_ARE else f" (costs {show(x['costs'])})") for how, x in v.items()))
    for k, v in marks.items():
        print(f"{k}: {'holds' if v else 'FAILS'}")
    for k, (v, c) in guesses.items():
        print(f"RESULT {k} {v:.4f}\nCONTROL {k} {c:.4f}", flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=["live", "fit", "held", "read"])
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    parser.add_argument("--out", type=Path, default=stage20.DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.part == "read":
        return read(args.out, args.quick)
    return live(args.out, args.workers, args.quick) if args.part == "live" else pools(args.part, args.out, args.workers, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
