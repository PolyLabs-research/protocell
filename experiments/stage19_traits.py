"""Before stage 19 has a plan: what might a hunter of its own kind be given? A free look for the owner's choice, not a result (D147).

Today's hunter, the finished swimmer on its prey's scent, among stage 18's two evolved light-eaters under the pool's second rules, with
one characteristic of its own at a time (``protocell.pool.Rules``), then a few in pairs. Nothing is evolved. Where a characteristic
needs someone to use it, the keeper's numbers are set by hand here, as simply as they can be: so this says what a characteristic is
worth to a hunter that uses it crudely, not what evolution would make of it.

``--turn 2``: the same question a turn later (D151). The hunter is the one that made a living, 18141, and its prey the light-eater that
then got away from it, 18121. Its own keeper is worth next to nothing (D148), so here it is its swimmer with a silent keeper, and the
controls are set in that.

On the searches' compiled pool, 24 pools a world of the four trained worlds (seed 77).

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage19_traits --turn 2 --workers 2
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

from experiments import stage10b, stage18
from protocell import cell, fastpool, keeper
from protocell.config import Config
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.poolsearch import met
from protocell.tables import write_csv
from protocell.world import sample_starts

MODE = "k-forage-grown"
EACH, SEED = 24, 77
DEFAULT_OUT = Path("docs/data/stage19/traits")
COLUMNS = ("group", "setting", "world", "pool", "score", "lived", "catches_a_day", "eaters")
FOOD, SPEED, OTHER = 0, keeper.THROTTLE, keeper.FORAGER - 1  # the keeper's neurons that set the food's valve, the throttle and the other's valve


def logit(m: float) -> float:
    return float(np.log(m / (1.0 - m)))


def hand(cfg: Config, bias: Optional[Mapping[int, float]] = None, scent: Optional[Mapping[int, float]] = None, swimmer: Optional[np.ndarray] = None) -> np.ndarray:
    """Today's hunter with some of its keeper's numbers set: a neuron's bias, and its weight from how strong its prey's scent is."""
    g = keeper.forager(cfg, MODE, stage10b.reference_genome() if swimmer is None else swimmer)
    at, f, s = keeper.layout(cfg, MODE).blocks["forager"].start, keeper.FORAGER, keeper.FORAGER_SIGNALS
    for k, v in (bias or {}).items():
        g[at + f * f + k] = v
    for k, v in (scent or {}).items():
        g[at + f * f + 2 * f + k * s + 1] = v
    return g


def dial(far: float, near: float, most: float) -> Dict[str, Any]:
    """A throttle worked by the prey's scent: ``far`` times today's strength where the scent is weak (told 0.3), ``near`` where one
    light-eater is within 400 R (0.8), smoothly between."""
    level = lambda u: (u + 1.0) / 4.0 if u <= 1.0 else 0.5 + 0.25 * (u - 1.0) / (most - 1.0)  # noqa: E731  # the neuron's output that asks for u
    a, b = logit(min(level(far), 0.99)), logit(min(level(near), 0.99))
    w = (b - a) / 0.5
    return {"bias": {SPEED: a - 0.3 * w}, "scent": {SPEED: w}}


def held(u: float, most: float) -> Dict[str, Any]:
    return {"bias": {SPEED: logit(0.5 + 0.25 * (u - 1.0) / (most - 1.0)) if u < most else 5.0}}


FEELS = {"stir": 10.0}  # as strong as scent, and as far
# Tried first: a throttle on the cilia's whole strength, which spins the body faster too. Held at twice, today's hunter then catches
# nothing: its steering is made for its own spin. So the throttle is a push along the way it swims (``Rules.sprint``).
ADDED, INSTEAD = {"bias": {OTHER: 5.0}}, {"bias": {OTHER: 5.0, FOOD: logit(0.75)}}
DIAL = {"sprint": 2.0, "told_scent": True}


#: (group, setting, what the rules give it, how its keeper is set)
SETTINGS: Tuple[Tuple[str, str, Dict[str, Any], Dict[str, Any]], ...] = (
    ("today's hunter", "as it is", {}, {}),
    ("speed", "always 1.5 times", {"sprint": 2.0}, held(1.5, 2.0)),
    ("speed", "always twice", {"sprint": 2.0}, held(2.0, 2.0)),
    ("speed", "a dial: as today far off, twice when near", DIAL, dial(1.0, 2.0, 2.0)),
    ("speed", "a dial: half far off, twice when near", DIAL, dial(0.5, 2.0, 2.0)),
    ("speed", "a dial: half far off, as today when near", DIAL, dial(0.5, 1.0, 2.0)),
    ("speed", "a dial: half far off, three times when near", {"sprint": 3.0, "told_scent": True}, dial(0.5, 3.0, 3.0)),
    ("movement", "felt beside the scent", FEELS, ADDED),
    ("movement", "felt in the scent's place", FEELS, INSTEAD),
    ("movement", "felt beside the scent, twice as far", {**FEELS, "stir_range": 600.0}, ADDED),
    ("a fainter scent", "0.7 as strong", {"nose": 0.7}, {}),
    ("a fainter scent", "0.5 as strong", {"nose": 0.5}, {}),
    ("a fainter scent", "0.3 as strong", {"nose": 0.3}, {}),
    ("a bigger body", "twice the reserve at today's costs", {"store": 2.0}, {}),
    ("a bigger body", "twice as wide: 8 times the reserve, 4.8 times the costs", {"girth": 2.0, "store": 8.0, "upkeep": 4.8, "reach": 6.0}, {}),
    ("in pairs", "the dial (half, twice) and 0.7 of the scent", {**DIAL, "nose": 0.7}, dial(0.5, 2.0, 2.0)),
    ("in pairs", "the dial (half, twice) and twice the reserve", {**DIAL, "store": 2.0}, dial(0.5, 2.0, 2.0)),
    ("in pairs", "0.7 of the scent and twice the reserve", {"nose": 0.7, "store": 2.0}, {}),
    ("in pairs", "all three", {**DIAL, "nose": 0.7, "store": 2.0}, dial(0.5, 2.0, 2.0)),
)


AS_IT_IS = "the hunter as it evolved"
#: The second turn's: around today's speed the dial's middle matters most, for the hunter is 8% faster than its prey already.
SETTINGS_2: Tuple[Tuple[str, str, Dict[str, Any], Dict[str, Any]], ...] = (
    ("today's hunter", AS_IT_IS, {}, {}),
    ("today's hunter", "its keeper silent", {}, {}),
    ("speed", "always 1.1 times", {"sprint": 2.0}, held(1.1, 2.0)),
    ("speed", "always 1.25 times", {"sprint": 2.0}, held(1.25, 2.0)),
    ("speed", "always 1.5 times", {"sprint": 2.0}, held(1.5, 2.0)),
    ("speed", "always twice", {"sprint": 2.0}, held(2.0, 2.0)),
    ("speed", "a dial: as today far off, 1.5 times when near", DIAL, dial(1.0, 1.5, 2.0)),
    ("speed", "a dial: as today far off, twice when near", DIAL, dial(1.0, 2.0, 2.0)),
    ("speed", "a dial: half far off, 1.5 times when near", DIAL, dial(0.5, 1.5, 2.0)),
    ("speed", "a dial: half far off, twice when near", DIAL, dial(0.5, 2.0, 2.0)),
    ("movement", "felt beside the scent", FEELS, ADDED),
    ("movement", "felt in the scent's place", FEELS, INSTEAD),
    ("a fainter scent", "0.7 as strong", {"nose": 0.7}, {}),
    ("a fainter scent", "0.5 as strong", {"nose": 0.5}, {}),
    ("a fainter scent", "0.3 as strong", {"nose": 0.3}, {}),
    ("a bigger body", "twice the reserve at today's costs", {"store": 2.0}, {}),
)
PREY_2 = ("eaters-grown", stage18.SECOND + 1)  # 18121, the light-eater that gets away (D150)
TURNS = {1: SETTINGS, 2: SETTINGS_2}


def both_of(c: Config, turn: int, setting: str, keeps: Mapping[str, Any], runs: Path) -> Tuple[Any, Any]:
    """The light-eaters there are and the hunter of a setting."""
    if turn == 1:
        return stage18.opponents(c, "hunters-grown", runs), cell.decode(c, MODE, hand(c, **keeps)[None])
    arm, replicate = PREY_2
    prey = np.asarray(json.loads((runs / stage18.run_dir(arm, replicate) / "champion.json").read_text())["genome"], dtype=np.float64)
    evolved = np.asarray(stage18.predator(runs)["cells"][0]["genome"], dtype=np.float64)
    hunter = evolved if setting == AS_IT_IS else hand(c, **keeps, swimmer=evolved[keeper.layout(c, MODE).blocks["seeker"]])
    return cell.decode(c, MODE, prey[None]), cell.decode(c, MODE, hunter[None])


def job(j: Mapping[str, Any]) -> List[Dict[str, Any]]:
    group, setting, own, keeps = TURNS[j["turn"]][j["setting"]]
    world, each, t0 = j["world"], j["each"], time.time()
    c = stage18.world(world, j["quick"])
    rules = dataclasses.replace(stage18.SECOND_RULES, **own)
    theirs, mine = both_of(c, j["turn"], setting, keeps, j["runs"])
    starts, rows = sample_starts(c, "cave", each, SEED), []
    for i in range(each):
        r, _ = fastpool.run_pools(c, starts, i, rules, theirs, mine, [fastpool.Team(met(starts.index[i], len(theirs)), 0)], seed=SEED)
        rows.append({"group": group, "setting": setting, "world": world, "pool": int(starts.index[i]), "score": float(r.hunter_fitness[0, 0]), "lived": int(r.hunter_survived[0, 0]),
                     "catches_a_day": float(r.catches[0] / (r.ticks[0] / c.day_ticks)), "eaters": float(r.eater_fitness[0].mean())})
    print(f"{time.time() - t0:6.0f}s {world}, {group}: {setting}", flush=True)
    return rows


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--turn", type=int, choices=sorted(TURNS), default=1)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes")
    parser.add_argument("--runs", type=Path, default=stage18.DEFAULT_OUT)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    args.out = args.out or (DEFAULT_OUT if args.turn == 1 else DEFAULT_OUT.with_name(f"traits-{args.turn}"))
    each, t0, settings = 2 if args.quick else EACH, time.time(), TURNS[args.turn]
    manifest = build_manifest(protocol="stage19/traits", settings={"settings": [[g, s, o] for g, s, o, _ in settings], "rules": stage18.SECOND_RULES.__dict__, "each": each, "engine": "the compiled pool (protocell/fastpool.py)",
                                                                   "quick": args.quick, "turn": args.turn}, seeds=[SEED], extra={"out": str(args.out)})
    with ProcessPoolExecutor(max_workers=max(1, args.workers)) as ex:
        rows = [r for rs in ex.map(job, [{"turn": args.turn, "setting": k, "world": w, "each": each, "quick": args.quick, "runs": args.runs} for k in range(len(settings)) for w in stage18.TRAINED]) for r in rs]
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "per_pool.csv", COLUMNS, rows)
    table = []
    for group, setting, _, _ in settings:
        m = [r for r in rows if r["setting"] == setting and r["group"] == group]
        f = lambda k: np.array([r[k] for r in m], dtype=float)  # noqa: E731, B023
        table.append({"group": group, "setting": setting, "score": float(f("score").mean()), "swing": float(f("score").std(ddof=1) / len(m) ** 0.5), "lived": float(f("lived").mean()),
                      "catches_a_day": float(f("catches_a_day").mean()), "eaters": float(f("eaters").mean())})
        v = table[-1]
        print(f"{group:16s} {setting:58s} {v['score']:.2f} +- {v['swing']:.2f}, {v['lived']:4.0%} live, {v['catches_a_day']:5.1f} catches a day; the light-eaters {v['eaters']:.2f}", flush=True)
    (args.out / "summary.json").write_text(json.dumps(table, indent=1) + "\n")
    finish_manifest(manifest, wall_seconds=time.time() - t0, workers=args.workers)
    write_manifest(args.out / "manifest.json", manifest)
    return table


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
