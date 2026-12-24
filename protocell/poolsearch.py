"""The searches' two jobs lived in shared pools (docs/prereg/stage18.md): what ``protocell.fast.Mapper`` is for lone cells,
for a lifeform among another. ``protocell.cmaes.run`` is untouched: given a ``PoolMapper`` it searches one side's genomes
against the other side's, which are frozen, on the compiled pool (``protocell.fastpool``).

A genome on a start is one pool: every light-eater in it is that genome (or every hunter), and the pool is scored by the
searched side's first cells, all of them together: the mean of their scores, and the share of them that lasted. With several
opponents given, a start meets one of them, by its number, so that every genome of a generation meets the same.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, Mapping, Optional

import numpy as np

from protocell import cell, evolve, fastpool
from protocell.cell import Params
from protocell.config import Config
from protocell.pool import Rules
from protocell.world import Starts

EATERS, HUNTERS = "light-eaters", "hunters"


@dataclass(frozen=True)
class Against:
    """The side that is searched, and what it meets: the pool's rules and the other side's networks, a row each (None: a
    pool of light-eaters with no hunter)."""

    searched: str
    opponents: Optional[Params]
    rules: Rules = Rules()

    def __post_init__(self) -> None:
        if self.searched not in (EATERS, HUNTERS):
            raise ValueError(f"the searched side is {EATERS!r} or {HUNTERS!r}, not {self.searched!r}")
        if (self.opponents is None) != (self.rules.hunters == 0) or (self.searched == HUNTERS and self.opponents is None):
            raise ValueError("a pool has hunters if it is given any, and hunters are searched among light-eaters")


def met(number: int, opponents: int) -> int:
    """Which of several opponents the pool of this number meets: they take turns."""
    return (int(number) - 1) % opponents


def score(cfg: Config, mode: str, genomes: np.ndarray, starts: Starts, row: int, seed: int, against: Against) -> Dict[str, np.ndarray]:
    """Each genome's pool on one start, all with the same luck: the searched side's mean score, the share of its first cells
    that lasted, and their mean beat."""
    mine, theirs, eaters = cell.decode(cfg, mode, np.asarray(genomes)), against.opponents, against.searched == EATERS
    k, n = len(genomes), against.rules.eaters
    foe = 0 if theirs is None else met(starts.index[row], len(theirs))
    teams = [fastpool.Team(i, foe) if eaters else fastpool.Team(foe, i) for i in range(k)]
    r, beat = fastpool.run_pools(cfg, starts, row, against.rules, mine if eaters else theirs, theirs if eaters else mine, teams, seed=seed,
                                 watch=fastpool.WATCH_EATERS if eaters else fastpool.WATCH_HUNTERS)  # once its last first cell is dead a pool's score is settled
    fitness, lasted = (r.eater_fitness, r.eater_survived) if eaters else (r.hunter_fitness, r.hunter_survived)
    return {"fitness": fitness.mean(axis=1), "survived": lasted.mean(axis=1), "mean_beat": (beat[:, :n] if eaters else beat[:, n:]).mean(axis=1),
            "light_soaked": np.full(k, np.nan)}  # not kept in a pool; the searches do not read it


def train_job(job: Mapping[str, Any]) -> Dict[str, np.ndarray]:
    """``evolve.train_job`` in shared pools."""
    return score(job["cfg"], job["mode"], job["genomes"], job["starts"], job["start"], job["seed"], job["against"])


def validation_job(job: Mapping[str, Any]) -> Dict[str, float]:
    """``evolve.validation_job`` in shared pools."""
    parts = [score(job["cfg"], job["mode"], np.asarray(job["genome"])[None], job["starts"], i, job["seed"], job["against"]) for i in range(len(job["starts"]))]
    mean = lambda k: float(np.mean([p[k][0] for p in parts]))  # noqa: E731
    return {"fitness": mean("fitness"), "survival": mean("survived"), "mean_beat": mean("mean_beat")}


JOBS = {evolve.train_job: train_job, evolve.validation_job: validation_job}


class PoolMapper:
    """A mapper for ``protocell.cmaes.run`` that lives the searches' two jobs in shared pools ``against`` a frozen other
    side, and passes every other job on unchanged: ``PoolMapper(pool.map, against)``. ``training``, what the training meets, may
    be set anew before a generation (an easing in); the validation always meets ``against``."""

    def __init__(self, inner: Callable[[Callable[[Any], Any], Iterable[Any]], Iterable[Any]], against: Against) -> None:
        self.inner, self.against, self.training = inner, against, against

    def __call__(self, fn: Callable[[Any], Any], jobs: Iterable[Any]) -> Iterable[Any]:
        if fn not in JOBS:
            return self.inner(fn, jobs)
        meets = self.training if fn is evolve.train_job else self.against
        return self.inner(JOBS[fn], [{**job, "against": meets} for job in jobs])
