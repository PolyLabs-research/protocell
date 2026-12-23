"""The searches in shared pools (protocell/poolsearch.py; docs/prereg/stage18.md)."""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage10b
from experiments import stage10b_test as test
from protocell import cell, cmaes, evolve, keeper, pool
from protocell.poolsearch import EATERS, HUNTERS, Against, PoolMapper
from protocell.world import sample_starts

MODE, RULES = "k-forage-bolted", pool.Rules(eaters=3, hunters=1, reach=60.0)
REF = stage10b.reference_genome()


def world(name: str):
    return test.test_world(name, "grown", True).but(seeker=tuple(REF.tolist()))


def some(n: int, seed: int) -> np.ndarray:
    """The finished swimmer with a keeper of five drawn small: foragers that do something."""
    cfg = world("home")
    lo, hi = cell.genome_ranges(cfg, MODE)
    return 0.4 * np.random.default_rng(seed).uniform(lo, hi, size=(n, len(lo)))


def test_a_genomes_score_is_its_side_of_the_reference_pool() -> None:
    """Both jobs, both sides: the searched side's first cells in the reference's pool, against the opponent its start's number names."""
    cfg, foes, mine = world("home"), some(2, 1), some(2, 2)
    starts = sample_starts(cfg, "cave", 3, 5).renumbered([7, 8, 11])  # opponents 0, 1, 0
    p = cell.decode(cfg, MODE, foes)
    make = lambda g: (lambda c, q: pool.Forager(c, cell.decode(c, MODE, np.repeat(g[None], q, axis=0))))  # noqa: E731
    for side in (EATERS, HUNTERS):
        run = PoolMapper(map, Against(side, p, RULES))
        want = {}
        for g in range(2):
            for i, foe in enumerate((0, 1, 0)):
                e, h = (mine[g], foes[foe]) if side == EATERS else (foes[foe], mine[g])
                r = pool.simulate_pools(cfg, starts.take([i]), RULES, make(e), make(h), seed=5)
                want[g, i] = (r.eater_fitness if side == EATERS else r.hunter_fitness).mean(), (r.eater_survived if side == EATERS else r.hunter_survived).mean()
        got = list(run(evolve.train_job, [{"cfg": cfg, "mode": MODE, "seed": 5, "starts": starts, "start": i, "genomes": mine} for i in range(3)]))
        assert np.allclose([[got[i]["fitness"][g] for i in range(3)] for g in range(2)], [[want[g, i][0] for i in range(3)] for g in range(2)], atol=2e-3)
        v = list(run(evolve.validation_job, [{"cfg": cfg, "mode": MODE, "seed": 5, "starts": starts, "genome": mine[1]}]))[0]
        assert abs(v["fitness"] - np.mean([got[i]["fitness"][1] for i in range(3)])) < 1e-12 and abs(v["survival"] - np.mean([got[i]["survived"][1] for i in range(3)])) < 1e-12
    assert list(PoolMapper(map, Against(EATERS, p, RULES))(str, [1, 2])) == ["1", "2"]
    with pytest.raises(ValueError):
        Against(HUNTERS, None, pool.Rules(hunters=0))


@pytest.mark.parametrize("side", (EATERS, HUNTERS))
def test_a_search_runs_in_the_pools_and_goes_on_where_it_stopped(tmp_path, side) -> None:
    worlds = [world(w) for w in test.TRAINED]
    cma = cmaes.CMA.quick().but(train_starts=4, sigma0=0.05)
    start = keeper.forager(worlds[0], MODE, REF)
    against = Against(side, cell.decode(worlds[0], MODE, some(1, 3)), RULES)
    scored = [(w, c, sample_starts(c, "cave", 1, 9)) for w, c in zip(test.TRAINED, worlds)]
    go = lambda out, mapper, **k: cmaes.run(worlds[0], MODE, cma, 3, out, mapper, log=lambda m: None, world_for=lambda g: worlds, start=start, validation_worlds=scored, **k)  # noqa: E731
    with ProcessPoolExecutor(2) as pool_:
        whole = go(tmp_path / "whole", PoolMapper(pool_.map, against))
    go(tmp_path / "cut", PoolMapper(map, against), stop_after=1)
    go(tmp_path / "cut", PoolMapper(map, against))
    a, b = (json.loads((tmp_path / d / "champion.json").read_text()) for d in ("whole", "cut"))
    assert a["genome"] == b["genome"] and len(a["genome"]) == 50 and whole["next_generation"] == cma.generations and 0.0 <= a["validation_survival"] <= 1.0
