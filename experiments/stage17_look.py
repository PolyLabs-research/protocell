"""Stage 17 (docs/prereg/stage17.md): a second lifeform. Is catching the light-eaters a living, and can they get away?
Cells already made, no search; the shared pool of ``protocell/pool.py``.

Parts:
  ``living``   four hunters among light-eaters that cannot smell them, in the four trained worlds, and no hunter beside them;
               at home the smelling one with fewer and more light-eaters, and with a fainter and a farther scent (plan §4).
  ``choose``   the four alarms at two levels, on the choosing pools (§5).
  ``alarms``   each alarm at its chosen level, on the reporting pools.
  ``read``     the eight predictions and the tables.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage17_look --part living --workers 1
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

from experiments import stage10b, stage15
from experiments import stage10b_test as test
from experiments.stage1 import bootstrap_ci
from protocell import cell, pool
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.pool import HUNTERS, NONE, WRITES, Eater, Hunter, PoolResult, Rules, simulate_pools
from protocell.sim import BURNT, STARVED
from protocell.tables import write_csv
from protocell.world import Starts

TRAINED = test.TRAINED
CHAMPION = ("valve-bolted", 15012)  # the light-eater: stage 15's best bolted-on champion on the test
CHOOSING, REPORTING = (1, 25), (51, 100)  # stage 10b's test's starts, one a pool
RULES = Rules()
VARIANTS = {"3 light-eaters": {"eaters": 3}, "30 light-eaters": {"eaters": 30}, "scent 100 R": {"scent_range": 100.0}, "scent 600 R": {"scent_range": 600.0}}
AWAY = (150.0, 400.0)  # R: the alarm is on while the scent is at least what one hunter gives from here
NOT_ANY, UNAWARE = "no hunter", "cannot smell it"
HALF, TWICE = 0.5, 2.0  # an alarm works when the catches are at most half, and the light-eaters' score at least twice
BOOTSTRAP_SEED, RESAMPLES = 171, 10_000
DEFAULT_OUT = Path("docs/data/stage17")
COLUMNS = ("world", "setting", "start", "days", "hunter_fitness", "hunter_lived", "hunter_death", "died_by_night", "catches", "by_day", "eaten_reserve", "eater_fitness", "lived",
           "eaten", "burnt", "starved", "all_burnt", "all_starved", "hunters_starved", "born")


def level_at(distance: float, rules: Rules = RULES) -> float:
    """The scent one hunter gives at this distance."""
    return rules.scent_peak / (1.0 + (distance / rules.scent_range) ** 2)


def light_eaters(genome: np.ndarray, write: np.ndarray, alarm: np.ndarray) -> Any:
    return lambda c, p: Eater(c.but(seeker=tuple(stage10b.reference_genome().tolist())),
                              cell.decode(c.but(seeker=tuple(stage10b.reference_genome().tolist())), "k-valve-bolted", np.repeat(genome[None], p, axis=0)), write, alarm)


def hunters(kind: np.ndarray) -> Any:
    return lambda c, p: Hunter(c, cell.decode(c, "fourier1", np.repeat(stage10b.reference_genome()[None], p, axis=0)), kind)


def champion(runs_root: Path) -> np.ndarray:
    wiring, seed = CHAMPION
    path = runs_root / stage15.run_dir(wiring, stage15.SEEDS[wiring].index(seed) + 1) / "champion.json"
    return np.asarray(json.loads(path.read_text())["genome"], dtype=np.float64)


def pools_of(world: str, quick: bool, which: Tuple[int, int]) -> Starts:
    """The pools' starts: stage 10b's test's, by number (the smoke test's: two)."""
    from protocell.world import sample_starts
    lo, hi = (1, 2) if quick and which == CHOOSING else (3, 4) if quick else which
    return sample_starts(test.test_world(world, "grown", quick), "cave", hi, test.TEST_SEED).take(range(lo - 1, hi))


def rows_of(world: str, settings: Sequence[str], starts: Starts, cfg: Config, r: PoolResult) -> List[Dict[str, Any]]:
    """A row a pool; ``settings`` in turn, each over every start."""
    n, out = len(starts), []
    for i in range(len(settings) * n):
        phase, hunted = int(starts.phase[i % n]), r.hunter_fitness.shape[1] > 0
        death = int(r.hunter_death[i, 0]) if hunted else -1
        cause = r.eater_cause[i]
        out.append({"world": world, "setting": settings[i // n], "start": int(starts.index[i % n]), "days": float(r.ticks[i]) / cfg.day_ticks,
                    "hunter_fitness": float(r.hunter_fitness[i, 0]) if hunted else float("nan"), "hunter_lived": int(r.hunter_survived[i, 0]) if hunted else -1, "hunter_death": death,
                    "died_by_night": int(death >= 0 and (phase + death - 1) % cfg.day_ticks >= cfg.day_ticks // 2), "catches": int(r.catches[i]), "by_day": int(r.by_day[i]),
                    "eaten_reserve": float(r.eaten_reserve[i]), "eater_fitness": float(r.eater_fitness[i].mean()), "lived": float(r.eater_survived[i].mean()),
                    "eaten": float((cause == pool.EATEN).mean()), "burnt": float((cause == BURNT).mean()), "starved": float((cause == STARVED).mean()),
                    "all_burnt": int(r.burnt[i]), "all_starved": int(r.starved[i]), "hunters_starved": int(r.hunters_starved[i]), "born": int(r.born[i])})
    return out


def _say(t0: float, world: str, rows: Sequence[Mapping[str, Any]], settings: Sequence[str]) -> None:
    for s in settings:
        mine = [r for r in rows if r["setting"] == s]
        print(f"{time.time() - t0:7.0f}s {world}, {s}: hunter {np.mean([r['hunter_fitness'] for r in mine]):.3f}, catches a day {np.mean([r['catches'] / r['days'] for r in mine]):.1f}, "
              f"light-eaters {np.mean([r['eater_fitness'] for r in mine]):.3f}", flush=True)


def living_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """One of the four hunters in one world, or no hunter there, or one variant of the pool at home; ``share`` (i, of), every
    of-th pool from the i-th."""
    world, quick, what, (i, of), t0 = job["world"], job["quick"], job["what"], job.get("share", (0, 1)), time.time()
    cfg, starts, genome = test.test_world(world, "grown", quick), pools_of(world, quick, REPORTING), champion(job["runs"])
    starts = starts.take(range(i, len(starts), of))
    n = len(starts)
    rules = Rules(**VARIANTS.get(what, {"hunters": 0} if what == NOT_ANY else {}))
    cells = n * rules.eaters
    if not n:
        return []
    r = simulate_pools(cfg, starts, rules, light_eaters(genome, np.full(cells, NONE), np.zeros(cells)),
                       hunters(np.full(n * rules.hunters, HUNTERS.get(what, pool.SMELL))) if rules.hunters else None, seed=test.TEST_SEED)
    rows = rows_of(world, [what], starts, cfg, r)
    _say(t0, world, rows, [what])
    return rows


def alarm_name(write: str, away: float) -> str:
    return f"{write}, from {away:g} R"


def alarm_job(job: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The listed alarms (a write and a distance) in one world, against the hunter that smells."""
    world, quick, alarms, t0 = job["world"], job["quick"], job["alarms"], time.time()
    cfg, starts, genome = test.test_world(world, "grown", quick), pools_of(world, quick, job["which"]), champion(job["runs"])
    n, each = len(starts), len(starts) * RULES.eaters
    write, alarm = np.repeat([WRITES[w] for w, _ in alarms], each), np.repeat([level_at(d) for _, d in alarms], each)
    r = simulate_pools(cfg, starts.take(list(range(n)) * len(alarms)), RULES, light_eaters(genome, write, alarm), hunters(np.full(n * len(alarms), pool.SMELL)), seed=test.TEST_SEED)
    settings = [alarm_name(w, d) for w, d in alarms]
    rows = rows_of(world, settings, starts, cfg, r)
    _say(t0, world, rows, settings)
    return rows


# --- running -----------------------------------------------------------------------------------------------------------------

Table = Dict[Tuple[str, str], Dict[str, np.ndarray]]


def load(path: Path) -> Table:
    """``(world, setting)`` to its columns, in the order of the starts."""
    with path.open() as f:
        rows = list(csv.DictReader(f))
    out: Table = {}
    for key in {(r["world"], r["setting"]) for r in rows}:
        mine = sorted((r for r in rows if (r["world"], r["setting"]) == key), key=lambda r: int(r["start"]))
        out[key] = {c: np.array([float(r[c]) for r in mine]) for c in COLUMNS[2:]}
    return out


def chosen(out_root: Path) -> Dict[str, Any]:
    """For each write, the distance with the better light-eaters' score over the four worlds on the choosing pools; and the
    best of the four."""
    t = load(out_root / "choose" / "per_pool.csv")
    score = {(w, d): float(np.mean([t[(world, alarm_name(w, d))]["eater_fitness"].mean() for world in TRAINED])) for w in WRITES for d in AWAY}
    pick = {w: max(AWAY, key=lambda d, w=w: score[(w, d)]) for w in WRITES}
    return {"away": pick, "best": max(WRITES, key=lambda w: score[(w, pick[w])]), "table": {alarm_name(w, d): score[(w, d)] for w in WRITES for d in AWAY}}


def jobs_for(part: str, out_root: Path, quick: bool, runs: Path) -> List[Dict[str, Any]]:
    if part == "living":
        many = "30 light-eaters"  # the largest pools, in five shares; a pool is the same bits alone or in any batch
        return [{"world": "home", "what": many, "share": (i, 5), "quick": quick, "runs": runs} for i in range(5)] + \
               [{"world": w, "what": what, "quick": quick, "runs": runs} for w in TRAINED for what in tuple(HUNTERS) + (NOT_ANY,)] + \
               [{"world": "home", "what": v, "quick": quick, "runs": runs} for v in VARIANTS if v != many]
    if part == "choose":
        return [{"world": w, "alarms": [(a, d)], "which": CHOOSING, "quick": quick, "runs": runs} for w in TRAINED for a in WRITES for d in AWAY]
    pick = chosen(out_root)["away"]
    return [{"world": w, "alarms": [(a, pick[a])], "which": REPORTING, "quick": quick, "runs": runs} for w in TRAINED for a in WRITES]


def run_part(part: str, out_root: Path, workers: int, quick: bool, runs: Path = stage15.DEFAULT_OUT, mapper: Any = None) -> Path:
    """One part, over ``workers`` processes of its own, or through ``mapper`` (a pool shared with other work)."""
    jobs, out, t0 = jobs_for(part, out_root, quick, runs), out_root / part, time.time()
    fn = living_job if part == "living" else alarm_job
    manifest = build_manifest(protocol=f"stage17/{part}", settings={"part": part, "light_eater": " ".join(map(str, CHAMPION)), "hunter": "the generalist 8219", "rules": RULES.__dict__, "variants": VARIANTS,
                                                                    "choosing": list(CHOOSING), "reporting": list(REPORTING), "alarm_distances": list(AWAY), "engine": "protocell.pool on the reference's parts",
                                                                    "chosen": chosen(out_root) if part == "alarms" else None, "quick": quick}, seeds=[test.TEST_SEED], extra={"out": str(out)})
    if mapper is not None:
        results = list(mapper(fn, jobs))
    elif workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool_:
            results = list(pool_.map(fn, jobs))
    else:
        results = [fn(j) for j in jobs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", COLUMNS, [r for rows in results for r in rows])
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=workers)
    write_manifest(out / "manifest.json", manifest)
    return out


# --- the reading -------------------------------------------------------------------------------------------------------------

def told(c: Mapping[str, np.ndarray]) -> Dict[str, float]:
    """A setting's pools in a world, in short."""
    n, died = len(c["start"]), c["hunter_lived"] == 0
    return {"pools": n, "hunter": float(c["hunter_fitness"].mean()), "hunter_lived": float((c["hunter_lived"] == 1).mean()), "hunters_dead": int(died.sum()),
            "dead_by_night": float(c["died_by_night"][died].mean()) if died.any() else float("nan"), "catches_a_day": float((c["catches"] / c["days"]).mean()),
            "by_day": float(c["by_day"].sum() / max(1.0, c["catches"].sum())), "meal": float(c["eaten_reserve"].sum() / max(1.0, c["catches"].sum())),
            "eaters": float(c["eater_fitness"].mean()), "lived": float(c["lived"].mean()), "eaten": float(c["eaten"].mean()), "burnt": float(c["burnt"].mean()), "starved": float(c["starved"].mean())}


def read(out_root: Path, quick: bool) -> Dict[str, Any]:
    resamples = 200 if quick else RESAMPLES
    living, alarms, pick = load(out_root / "living" / "per_pool.csv"), load(out_root / "alarms" / "per_pool.csv"), chosen(out_root)
    L = {f"{w} | {s}": told(c) for (w, s), c in sorted(living.items())}
    A = {f"{w} | {s}": told(c) for (w, s), c in sorted(alarms.items())}
    at = lambda w, s: L[f"{w} | {s}"]  # noqa: E731
    works: Dict[str, List[str]] = {}
    effect: Dict[str, Any] = {}
    key = 0
    for a in WRITES:
        works[a] = []
        for w in TRAINED:
            c, base = alarms[(w, alarm_name(a, pick["away"][a]))], living[(w, "smells")]
            catches, before = float((c["catches"] / c["days"]).mean()), float((base["catches"] / base["days"]).mean())
            mine, theirs = float(c["eater_fitness"].mean()), float(base["eater_fitness"].mean())
            m, lo, hi = bootstrap_ci(c["eater_fitness"] - base["eater_fitness"], key, resamples, seed=BOOTSTRAP_SEED)
            key += 1
            effect[f"{w} | {a}"] = {"catches_left": catches / before if before else float("nan"), "score": mine, "score_before": theirs, "gain": m, "low": lo, "high": hi}
            if catches <= HALF * before and mine >= TWICE * theirs:
                works[a].append(w)
    best = alarm_name(pick["best"], pick["away"][pick["best"]])
    best_score, best_hunter = float(np.mean([A[f"{w} | {best}"]["eaters"] for w in TRAINED])), float(np.mean([A[f"{w} | {best}"]["hunter_lived"] for w in TRAINED]))
    dead = [at(w, "goes for the light") for w in TRAINED]
    predictions = [
        (1, "the smelling hunter lives out at least 90% of its lives in every world; told nothing or lying still it starves in at least 90%",
         all(at(w, "smells")["hunter_lived"] >= 0.9 for w in TRAINED) and all(at(w, s)["hunter_lived"] <= 0.1 for w in TRAINED for s in ("told nothing", "lies still"))),
        (2, "the one that goes for the light starves in at least 20% of its lives in every world, at least 90% of those in a night",
         all(d["hunter_lived"] <= 0.8 for d in dead) and sum(d["dead_by_night"] * d["hunters_dead"] for d in dead if d["hunters_dead"]) >= 0.9 * sum(d["hunters_dead"] for d in dead)),
        (3, "at least 90% of the light-eaters scored are eaten in every world, and score under 0.10", all(at(w, "smells")["eaten"] >= 0.9 and at(w, "smells")["eaters"] < 0.10 for w in TRAINED)),
        (4, "at home it lives out at least 75% of its lives with 3 light-eaters, and catches less with a scent of 100 R than of 300",
         at("home", "3 light-eaters")["hunter_lived"] >= 0.75 and at("home", "scent 100 R")["catches_a_day"] < at("home", "smells")["catches_a_day"]),
        (5, "flee and both work in all four worlds; leave and shut in none", len(works["flee"]) == len(works["both"]) == 4 and not works["leave"] and not works["shut"]),
        (6, "400 R is chosen for flee and for both", pick["away"]["flee"] == pick["away"]["both"] == 400.0),
        (7, "with its best alarm the light-eater scores at least 0.30 and below 0.50", 0.30 <= best_score < 0.50),
        (8, "against it the hunter starves in at least three-quarters of its lives", best_hunter <= 0.25)]
    out = {"living": L, "alarms": A, "chosen": pick, "best": best, "best_score": best_score, "best_hunter_lived": best_hunter, "works": works, "effect": effect,
           "predictions": [{"number": n, "text": t, "holds": bool(h)} for n, t, h in predictions]}
    (out_root / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    for title, t in (("among light-eaters that cannot smell it", L), ("the alarms, against the hunter that smells", A)):
        print(f"--- {title}")
        for k, v in t.items():
            print(f"{k:36s} hunter {v['hunter']:.3f} ({v['hunter_lived']:.0%} live) | {v['catches_a_day']:6.1f} a day ({v['by_day']:.0%} by day), meals of {v['meal']:.2f} | "
                  f"light-eaters {v['eaters']:.3f}: {v['lived']:.0%} live, {v['eaten']:.0%} eaten, {v['burnt']:.0%} burnt, {v['starved']:.0%} starved", flush=True)
    print("--- choosing: " + ", ".join(f"{k} {v:.3f}" for k, v in pick["table"].items()))
    for k, v in effect.items():
        print(f"{k}: catches left {v['catches_left']:.2f}; the light-eaters' score {v['score_before']:.3f} -> {v['score']:.3f} ({v['gain']:+.3f} [{v['low']:+.3f}, {v['high']:+.3f}])", flush=True)
    print(f"works in: {works}; best {best}: light-eaters {best_score:.3f}, the hunter lives {best_hunter:.0%}")
    for p in out["predictions"]:
        print(f"prediction {p['number']}: {'holds' if p['holds'] else 'FAILS'}: {p['text']}", flush=True)
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, nargs="+", choices=["living", "choose", "alarms", "read"])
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
