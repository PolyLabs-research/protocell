"""Before stage 20 has a plan: what might a light-eater be given of its own? A free look for the owner's choice, not a result (D154).

The light-eater that got away from the last hunter but one (18121) among the hunter that lives on it now (19011, whose dial stands at
twice; stage 19), under the second rules, with one characteristic of its own at a time (``protocell.pool.Rules``), then some together.
Nothing is evolved. A dial is held by a sixth neuron of its keeper's, set by hand as simply as can be: by how near the hunter smells. So
this says what a characteristic is worth to a light-eater that uses it crudely, against a hunter that has not learned to meet it.

  ``nose``   a keener nose: the hunter's scent that many times as strong to it, which is the same as smelling it from farther off.
  ``hush``   the share of its scent that it gives off only by swimming: at 1 it cannot be smelled while it lies still.
  ``dash``   a dial on its speed, from nothing to twice, at the square of swimming's cost.

Parts:
  ``engines``  the light-eater with all three at work, on both compiled kernels: the exact one, which is the reference's arithmetic, and the
               searches' fast one, over whole lives (seed 7201).
  ``look``     every setting, on the fast one: 24 pools a world of the four trained worlds (seed 7202, which nothing has used), and the same
               pools with no hunter. Prints a RESULT and a CONTROL line for every guess of docs/prereg/stage20-look.md, sealed before it ran.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage20_traits --part look --workers 2
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage19
from experiments.stage1 import bootstrap_ci
from protocell import cell, fastpool, keeper
from protocell.cell import Params
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.pool import EATEN
from protocell.sim import STARVED
from protocell.tables import write_csv
from protocell.world import sample_starts

MODE = stage19.MODE
HUNTER = ("dial-grown", 1)  # 19011, the hunter that lives on it (D153)
EACH, SEED, ENGINES_EACH, ENGINES_SEED, BOOTSTRAP_SEED = 24, 7202, 25, 7201, 7203
MOST = 2.0  # a dial's most, as the hunter's
DEFAULT_OUT = Path("docs/data/stage20/traits")
COLUMNS = ("group", "setting", "world", "pool", "score", "eaten", "starved", "lived", "hunter", "hunter_lived", "catches_a_day")
# what its keeper is told of the hunter, x / (1 + x) with x its scent: 0.8 at 370 R, 0.5 at 900 R, 0.3 at 1,400 R, 0.15 at 2,200 R
CLOSE, SOONER = (0.3, 0.8), (0.15, 0.5)


def logit(m: float) -> float:
    return float(np.log(m / (1.0 - m)))


def dial(far: float, near: float, at: Tuple[float, float] = CLOSE) -> Tuple[float, float]:
    """The sixth neuron's bias, and its weight from how near the hunter smells, for a dial that stands at ``far`` where the keeper is told
    ``at[0]`` of the hunter or less and comes to ``near`` where it is told ``at[1]``, smoothly between and past them."""
    def level(u: float) -> float:  # the neuron's output that asks for a speed of u
        return min((u + 1.0) / 4.0 if u <= 1.0 else 0.5 + 0.25 * (u - 1.0) / (MOST - 1.0), 0.99)
    w = (logit(level(near)) - logit(level(far))) / (at[1] - at[0])
    return logit(level(far)) - at[0] * w, w


def held(u: float) -> Tuple[float, float]:
    return dial(u, u)


DIAL, HIDE = {"dash": MOST}, {"hush": 1.0}
AS_IT_IS, NO_HUNTER = "as it is", "no hunter in the pool"
STOPS, STOPS_SOONER = "it stops when the hunter is near (370 R)", "it stops when the hunter is near, and sooner (900 R)"
#: (group, setting, what the rules give it, how its dial is set by hand)
SETTINGS: Tuple[Tuple[str, str, Dict[str, Any], Optional[Tuple[float, float]]], ...] = (
    ("today's light-eater", AS_IT_IS, {}, None),
    ("a keener nose", "twice", {"nose": 2.0}, None),
    ("a keener nose", "4 times", {"nose": 4.0}, None),
    ("a keener nose", "8 times", {"nose": 8.0}, None),
    ("a dial held still", "always 1.25 times", DIAL, held(1.25)),
    ("a dial held still", "always 1.5 times", DIAL, held(1.5)),
    ("a dial held still", "always twice", DIAL, held(2.0)),
    ("a dial turned", "as today far off, 1.5 times when near", DIAL, dial(1.0, 1.5)),
    ("a dial turned", "as today far off, twice when near", DIAL, dial(1.0, 2.0)),
    ("a dial turned", "as today far off, twice when near, and sooner (900 R)", DIAL, dial(1.0, 2.0, SOONER)),
    ("less scent when still", "half of its scent comes of swimming", {"hush": 0.5}, None),
    ("less scent when still", "all of it", HIDE, None),
    ("hiding", f"all of it, and {STOPS}", {**HIDE, **DIAL}, dial(1.0, 0.0)),
    ("hiding", f"all of it, and {STOPS_SOONER}", {**HIDE, **DIAL}, dial(1.0, 0.0, SOONER)),
    ("stopping, not hiding", STOPS, DIAL, dial(1.0, 0.0)),
    ("stopping, not hiding", STOPS_SOONER, DIAL, dial(1.0, 0.0, SOONER)),
    ("together", "a nose 4 times as keen, and the dial (as today, twice when near)", {**DIAL, "nose": 4.0}, dial(1.0, 2.0)),
    ("together", "a nose 4 times as keen, and hiding (it stops when near)", {**HIDE, **DIAL, "nose": 4.0}, dial(1.0, 0.0)),
    ("together", "scent of swimming alone, and the dial (as today, twice when near)", {**HIDE, **DIAL}, dial(1.0, 2.0)),
)


def light_eaters(cfg: Config, settings: Sequence[Optional[Tuple[float, float]]], runs: Path) -> List[Params]:
    """The light-eater, with a sixth keeper neuron that holds its dial: silent, or set by hand."""
    p = cell.decode(cfg, MODE, stage19.genome_of("prey", runs)[None])
    return [keeper.widen(p, *(how or (0.0, 0.0))) for how in settings]


def hunter(cfg: Config, runs: Path) -> Params:
    arm, r = HUNTER
    best = json.loads((runs / stage19.run_dir(arm, r) / "champion.json").read_text())
    return cell.decode(cfg, MODE, stage19.as_grown(cfg, arm, best["genome"])[None])


def told(r: Any, day: int) -> Dict[str, Any]:
    hunted = r.hunter_fitness.shape[1] > 0
    return {"score": float(r.eater_fitness[0].mean()), "eaten": float((r.eater_cause[0] == EATEN).mean()), "starved": float((r.eater_cause[0] == STARVED).mean()), "lived": float(r.eater_survived[0].mean()),
            "hunter": float(r.hunter_fitness[0, 0]) if hunted else -1.0, "hunter_lived": int(r.hunter_survived[0, 0]) if hunted else -1, "catches_a_day": float(r.catches[0] / (r.ticks[0] / day))}


def look_job(j: Mapping[str, Any]) -> List[Dict[str, Any]]:
    world, each, t0 = j["world"], j["each"], time.time()
    group, setting, own, how = SETTINGS[j["setting"]] if j["setting"] is not None else (NO_HUNTER, NO_HUNTER, {}, None)
    cfg = stage19.world(world, j["quick"], j["runs"])
    rules = dataclasses.replace(stage19.DIAL, **own)
    mine, theirs = light_eaters(cfg, [how], j["runs"])[0], hunter(cfg, j["runs"])
    if j["setting"] is None:
        rules, theirs = dataclasses.replace(rules, hunters=0), None
    starts, rows = sample_starts(cfg, "cave", each, SEED), []
    for i in range(each):
        r, _ = fastpool.run_pools(cfg, starts, i, rules, mine, theirs, [fastpool.Team(0, 0)], seed=SEED)
        rows.append({"group": group, "setting": setting, "world": world, "pool": int(starts.index[i]), **told(r, cfg.day_ticks)})
    print(f"{time.time() - t0:6.0f}s {world}, {group}: {setting}", flush=True)
    return rows


def engines_job(j: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """A light-eater with all three at work, and with its dial shut while it hides, on both kernels."""
    world, each, t0, rows = j["world"], j["each"], time.time(), []
    cfg = stage19.world(world, j["quick"], j["runs"])
    theirs, starts = hunter(cfg, j["runs"]), sample_starts(cfg, "cave", each, ENGINES_SEED)
    for what, own, how in (("it darts", {"nose": 2.0, "hush": 0.5, "dash": MOST}, dial(1.0, 2.0)), ("it hides", {"nose": 2.0, "hush": 1.0, "dash": MOST}, dial(1.0, 0.0))):
        mine = light_eaters(cfg, [how], j["runs"])[0]
        for i in range(each):
            for exact in (True, False):
                r, _ = fastpool.run_pools(cfg, starts, i, dataclasses.replace(stage19.DIAL, **own), mine, theirs, [fastpool.Team(0, 0)], seed=ENGINES_SEED, strict=exact)
                rows.append({"what": what, "kernel": "exact" if exact else "fast", "world": world, "pool": int(starts.index[i]), **told(r, cfg.day_ticks)})
    print(f"{time.time() - t0:6.0f}s the kernels, {world}", flush=True)
    return rows


def of(rows: Sequence[Mapping[str, Any]], group: str, setting: str, k: str) -> np.ndarray:
    """A setting's pools, in one order for all."""
    return np.array([r[k] for r in sorted((r for r in rows if r["group"] == group and r["setting"] == setting), key=lambda r: (r["world"], r["pool"]))], dtype=float)


def guesses(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Tuple[float, float]]:
    """The measure of every guess in docs/prereg/stage20-look.md, and of its control, from the same pools."""
    score = {(g, s): of(rows, g, s, "score").mean() for g, s, _, _ in SETTINGS}
    lives = {(g, s): 100.0 * of(rows, g, s, "hunter_lived").mean() for g, s, _, _ in SETTINGS}
    best = lambda *groups: max((key for key in score if key[0] in groups), key=lambda key: score[key])  # noqa: E731
    now, base = SETTINGS[0][:2], of(rows, *SETTINGS[0][:2], "score")
    halves = float(base[::2].mean() - base[1::2].mean())  # what the light-eater as it is seems to be worth over itself, on one half of the pools and the other
    hide, stop = best("hiding"), best("stopping, not hiding")
    return {"G1": (lives[best("a dial held still", "a dial turned")], lives[now]),
            "G2": (score[best("a dial held still", "a dial turned")] - score[best("a keener nose")], halves),
            "G3": (score[hide] - score[("less scent when still", "all of it")], score[stop] - score[now]),
            "G4": (score[best("a dial turned")] - score[best("a dial held still")], halves),
            "G5": (max(score.values()), score[now])}


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=["engines", "look"], required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes")
    parser.add_argument("--runs", type=Path, default=stage19.DEFAULT_OUT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    t0, looking, out = time.time(), args.part == "look", args.out / args.part
    each = 2 if args.quick else EACH if looking else ENGINES_EACH
    manifest = build_manifest(protocol=f"stage20/{args.part}", settings={"settings": [[g, s, o, h] for g, s, o, h in SETTINGS], "rules": stage19.DIAL.__dict__, "each": each, "hunter": f"{HUNTER[0]} {stage19.seed_for(*HUNTER)}",
                                                                          "light_eater": "eaters-grown 18121", "engine": "the compiled pool (protocell/fastpool.py)", "quick": args.quick},
                              seeds=[SEED if looking else ENGINES_SEED], extra={"out": str(out)})
    common = {"each": each, "quick": args.quick, "runs": args.runs}
    jobs = [{"setting": k, "world": w, **common} for k in ([*range(len(SETTINGS)), None] if looking else [0]) for w in stage19.TRAINED]
    with ProcessPoolExecutor(max_workers=max(1, args.workers)) as ex:
        rows = [r for rs in ex.map(look_job if looking else engines_job, jobs) for r in rs]
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "per_pool.csv", tuple(rows[0]), rows)
    if looking:
        summary: Any = []
        base = of(rows, *SETTINGS[0][:2], "score")
        for key, (group, setting) in enumerate([(g, s) for g, s, _, _ in SETTINGS] + [(NO_HUNTER, NO_HUNTER)]):
            f = lambda k: of(rows, group, setting, k)  # noqa: E731, B023
            less = bootstrap_ci(f("score") - base, key, 200 if args.quick else 10_000, seed=BOOTSTRAP_SEED)
            summary.append({"group": group, "setting": setting, **{k: float(f(k).mean()) for k in COLUMNS[4:]}, "less_as_it_is": dict(zip(("mean", "low", "high"), less))})
            v = summary[-1]
            print(f"{group:22s} {setting:66s} {v['score']:.3f} ({less[0]:+.3f} [{less[1]:+.3f}, {less[2]:+.3f}]), {v['eaten']:4.0%} eaten, {v['starved']:4.0%} starved; the hunter {v['hunter']:.2f}, {v['hunter_lived']:4.0%} live, "
                  f"{v['catches_a_day']:5.1f} catches a day", flush=True)
        for name, (value, control) in guesses(rows).items():
            print(f"RESULT {name} {value:.4f}\nCONTROL {name} {control:.4f}", flush=True)
    else:
        summary = {}
        for key, (what, k) in enumerate((w, k) for w in ("it darts", "it hides") for k in ("score", "eaten", "hunter", "hunter_lived")):
            exact, fast = (np.array([r[k] for r in rows if r["what"] == what and r["kernel"] == x], dtype=float) for x in ("exact", "fast"))
            less = bootstrap_ci(fast - exact, key, 200 if args.quick else 10_000, seed=BOOTSTRAP_SEED)
            summary[f"{what}: {k}"] = {"exact": float(exact.mean()), "fast": float(fast.mean()), "fast_less_exact": dict(zip(("mean", "low", "high"), less))}
            print(f"{what}: {k}, exact {exact.mean():.3f}, fast {fast.mean():.3f}; fast less exact {less[0]:+.3f} [{less[1]:+.3f}, {less[2]:+.3f}]", flush=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=args.workers)
    write_manifest(out / "manifest.json", manifest)
    return summary


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
