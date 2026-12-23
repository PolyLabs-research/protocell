"""The compiled shared pool (protocell/fastpool.py; docs/prereg/stage18.md): under the C library's maths it is the reference
(protocell/pool.py) bit for bit."""

from __future__ import annotations

import dataclasses
import json
import math

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage10b, stage15
from experiments import stage10b_test as test
from protocell import cell, fastpool, keeper, pool
from protocell.rng import stream

FIELDS = [f.name for f in dataclasses.fields(pool.PoolResult)]
MODE = "k-forage-grown"


def genomes(cfg, n: int, seed: int) -> np.ndarray:
    lo, hi = cell.genome_ranges(cfg, MODE)
    return stream(seed, "genomes").uniform(lo, hi, size=(n, lo.shape[0]))


def reference(cfg, starts, rules, e: np.ndarray, h, seed: int, ticks=None) -> pool.PoolResult:
    make = lambda g: (lambda c, p: pool.Forager(c, cell.decode(c, MODE, np.repeat(g[None], p, axis=0))))  # noqa: E731
    return pool.simulate_pools(cfg, starts, rules, make(e), make(h) if h is not None else None, seed=seed, ticks=ticks)


@pytest.fixture(scope="module")
def compiled():
    """The kernel compiled before any test replaces numpy's functions (Numba reads numpy's while it compiles)."""
    cfg = test.test_world("home", "grown", True)
    p = cell.decode(cfg, MODE, genomes(cfg, 1, 1))
    fastpool.run_pools(cfg, test.starts_for("home", True)[1], 0, pool.Rules(eaters=2, hunters=1), p, p, [fastpool.Team(0)], seed=1, ticks=2)


@pytest.fixture
def c_library_maths(compiled, monkeypatch):
    """numpy's exp, log, sin and cos replaced by the C library's, element by element (tests/test_fast.py)."""
    def each(f):
        def g(x, *args, **kwargs):
            x = np.asarray(x, dtype=np.float64)
            return np.array([f(float(v)) for v in x.ravel()], dtype=np.float64).reshape(x.shape)
        return g
    for name in ("exp", "log", "sin", "cos"):
        monkeypatch.setattr(np, name, each(getattr(math, name)))


@pytest.mark.parametrize("name", test.TRAINED)
def test_strict_it_is_the_reference_bit_for_bit(c_library_maths, name) -> None:
    """Random cells on both sides, a long reach so that many are eaten, a stretch that does not divide the life, and two
    teams at once: every number of every pool is the reference's."""
    cfg, starts = test.test_world(name, "grown", True), test.starts_for(name, True)[1]
    e, h = genomes(cfg, 2, 3), genomes(cfg, 2, 4)
    ep, hp = cell.decode(cfg, MODE, e), cell.decode(cfg, MODE, h)
    caught = 0
    for row, rules, ticks in ((0, pool.Rules(eaters=4, hunters=2, reach=260.0, hunter_start=0.01), 600), (1, pool.Rules(eaters=3, hunters=1, reach=40.0, scent_range=90.0), 500)):
        got, beat = fastpool.run_pools(cfg, starts, row, rules, ep, hp, [fastpool.Team(0, 1), fastpool.Team(1, 0)], seed=7, ticks=ticks, strict=True, stretch=170)
        for w, (i, j) in enumerate(((0, 1), (1, 0))):
            want = reference(cfg, starts.take([row]), rules, e[i], h[j], 7, ticks)
            for f in FIELDS:
                assert np.array_equal(getattr(got, f)[w], getattr(want, f)[0]), (name, row, w, f)
            caught += int(want.catches[0]) + int(want.hunters_starved[0])
        assert beat.shape == (2, rules.eaters + rules.hunters) and np.all((beat >= 0) & (beat <= 1))
    assert caught > 0


def test_a_pool_without_a_hunter_and_a_whole_short_life(c_library_maths) -> None:
    cfg, starts = test.test_world("flicker", "grown", True).but(day_ticks=700), test.starts_for("flicker", True)[1]
    starts = dataclasses.replace(starts, phase=starts.phase % 700)
    e = genomes(cfg, 1, 5)
    got, _ = fastpool.run_pools(cfg, starts, 2, pool.Rules(eaters=3, hunters=0), cell.decode(cfg, MODE, e), None, [fastpool.Team(0)], seed=2, strict=True)
    want = reference(cfg, starts.take([2]), pool.Rules(eaters=3, hunters=0), e[0], None, 2)
    assert all(np.array_equal(getattr(got, f)[0], getattr(want, f)[0]) for f in FIELDS)


def test_as_the_searches_run_it_it_follows_the_reference(compiled) -> None:
    """Not strict, with numpy's own functions: the champion among the light-eaters and the finished swimmer as the hunter keep to
    the reference's first catch, and end where it ends when nothing has had time to part them."""
    ref = stage10b.reference_genome()
    genome = np.asarray(json.loads((stage15.DEFAULT_OUT / stage15.run_dir("valve-bolted", 2) / "champion.json").read_text())["genome"], dtype=np.float64)
    cfg, starts = test.test_world("home", "grown", True), test.starts_for("home", True)[1]
    e, h = keeper.forager(cfg, MODE, ref, genome), keeper.forager(cfg, MODE, ref)
    rules = pool.Rules(eaters=4, hunters=1)
    got, _ = fastpool.run_pools(cfg, starts, 0, rules, cell.decode(cfg, MODE, e[None]), cell.decode(cfg, MODE, h[None]), [fastpool.Team(0)], seed=7, ticks=300)
    want = reference(cfg, starts.take([0]), rules, e, h, 7, 300)
    assert np.allclose(got.eater_fitness, want.eater_fitness, atol=1e-6) and np.allclose(got.hunter_fitness, want.hunter_fitness, atol=1e-6) and got.catches[0] == want.catches[0]
    with pytest.raises(ValueError):  # stage 15's own parameters are not a forager's
        p = cell.decode(cfg, "k-valve-grown", np.zeros((1, 167)))
        fastpool.run_pools(cfg, starts, 0, rules, p, p, [fastpool.Team(0)], seed=7, ticks=2)
