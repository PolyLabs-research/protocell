"""The compiled shared pool (protocell/fastpool.py; docs/prereg/stage18.md): under the C library's maths the exact kernel is the
reference (protocell/pool.py) bit for bit, and the searches' kernel keeps to the exact one until lives drift."""

from __future__ import annotations

import dataclasses
import json
import math
import os
import subprocess
import sys
from pathlib import Path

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
    for strict in (True, False):
        fastpool.run_pools(cfg, test.starts_for("home", True)[1], 0, pool.Rules(eaters=2, hunters=1), p, p, [fastpool.Team(0)], seed=1, ticks=2, strict=strict)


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
    own = dict(sprint=2.5, stir=6.0, stir_range=150.0, told_scent=True, store=1.7, upkeep=1.3, girth=2.0)  # a hunter with everything of its own
    for row, rules, ticks in ((0, pool.Rules(eaters=4, hunters=2, reach=260.0, hunter_start=0.01), 600), (1, pool.Rules(eaters=3, hunters=1, reach=40.0, scent_range=90.0, nose=0.3), 500),
                              (0, pool.Rules(eaters=4, hunters=2, reach=300.0, hunter_start=0.02, **own), 500)):
        got, beat = fastpool.run_pools(cfg, starts, row, rules, ep, hp, [fastpool.Team(0, 1), fastpool.Team(1, 0)], seed=7, ticks=ticks, strict=True, stretch=170)
        for w, (i, j) in enumerate(((0, 1), (1, 0))):
            want = reference(cfg, starts.take([row]), rules, e[i], h[j], 7, ticks)
            for f in FIELDS:
                assert np.array_equal(getattr(got, f)[w], getattr(want, f)[0]), (name, row, w, f)
            caught += int(want.catches[0]) + int(want.hunters_starved[0])
        assert beat.shape == (2, rules.eaters + rules.hunters) and np.all((beat >= 0) & (beat <= 1))
    assert caught > 0


@pytest.mark.parametrize("name", ("home", "flicker"))
def test_strict_with_what_a_light_eater_may_have_of_its_own_too(c_library_maths, name) -> None:
    """Stage 20: scent that comes of swimming, and a dial on the light-eaters' speed in a sixth neuron of their keepers', beside a hunter
    whose keeper has five and holds its dial in the third: still the reference bit for bit."""
    cfg, starts = test.test_world(name, "grown", True), test.starts_for(name, True)[1]
    e, h = genomes(cfg, 2, 5), genomes(cfg, 1, 6)
    wide = lambda g: keeper.widen(cell.decode(cfg, MODE, g), bias=0.4, near=-3.0)  # noqa: E731
    make = lambda g: (lambda c, p: pool.Forager(c, wide(np.repeat(g[None], p, axis=0))))  # noqa: E731
    five = lambda g: (lambda c, p: pool.Forager(c, cell.decode(c, MODE, np.repeat(g[None], p, axis=0))))  # noqa: E731
    caught = 0
    for row, rules, ticks in ((0, pool.Rules(eaters=4, hunters=2, reach=1200.0, hunter_start=0.02, passed=0.01, hush=0.7, dash=1.8, sprint=2.0, told_scent=True), 500), (1, pool.Rules(eaters=3, hunters=1, reach=900.0, hush=1.0), 400),
                              (1, pool.Rules(eaters=3, hunters=0, dash=2.0), 300)):
        got, _ = fastpool.run_pools(cfg, starts, row, rules, wide(e), cell.decode(cfg, MODE, h) if rules.hunters else None, [fastpool.Team(0), fastpool.Team(1)], seed=7, ticks=ticks, strict=True, stretch=170)
        for w in range(2):
            want = pool.simulate_pools(cfg, starts.take([row]), rules, make(e[w]), five(h[0]) if rules.hunters else None, seed=7, ticks=ticks)
            assert all(np.array_equal(getattr(got, f)[w], getattr(want, f)[0]) for f in FIELDS), (name, row, w)
            caught += int(want.catches[0])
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


def test_the_searches_exponential_and_logarithm() -> None:
    x = np.concatenate([stream(1, "x").uniform(-690.0, 690.0, 4000), [0.0, -0.0, 0.5 * math.log(2.0), 500.0, -500.0]])
    assert max(abs(fastpool._exp(float(v)) / math.exp(v) - 1.0) for v in x) < 5e-16
    y = np.concatenate([np.exp(stream(2, "y").uniform(-12.0, 12.0, 4000)), [1.0, math.sqrt(0.5), math.sqrt(2.0), 0.1, 1.0 - 2.0 ** -53, 1.0 + 2.0 ** -52]])
    assert max(abs(fastpool._log(float(v)) - math.log(v)) for v in y) < 1e-15 and fastpool._log(1.0) == 0.0


@pytest.mark.parametrize("name", test.TRAINED)
def test_the_searches_kernel_keeps_to_the_exact_one(compiled, name) -> None:
    """Both sides random, or the finished cell a little changed, by day and in the dark, with catches, newborns and starved
    hunters: every count the same, every score within a millionth."""
    cfg, starts = test.test_world(name, "grown", True), test.starts_for(name, True)[1]
    lo, hi = cell.genome_ranges(cfg, MODE)
    ref = stage10b.reference_genome()
    near = np.clip(keeper.forager(cfg, MODE, ref) + 0.03 * (hi - lo) * stream(9, "near").standard_normal((2, len(lo))), lo, hi)
    e, h = cell.decode(cfg, MODE, np.concatenate([genomes(cfg, 1, 3), near])), cell.decode(cfg, MODE, np.concatenate([genomes(cfg, 1, 4), near, keeper.forager(cfg, MODE, ref)[None]]))
    teams = [fastpool.Team(0, 0), fastpool.Team(1, 3), fastpool.Team(2, 1), fastpool.Team(0, 2)]
    dark = dataclasses.replace(starts, phase=np.full(len(starts), cfg.day_ticks - 100))  # a sunrise on the way
    happened = np.zeros(2, dtype=np.int64)
    for begin, row, rules in ((starts, 0, pool.Rules(eaters=4, hunters=2, reach=1200.0, hunter_start=0.002, passed=0.001)), (dark, 1, pool.Rules(eaters=3, hunters=1, reach=1500.0, nose=0.4)),
                               (starts, 2, pool.Rules(eaters=3, hunters=0)), (starts, 1, pool.Rules(eaters=4, hunters=2, reach=1200.0, hunter_start=0.004, passed=0.001, sprint=2.0, stir=5.0, told_scent=True, store=2.0, girth=3.0))):
        a, b = (fastpool.run_pools(cfg, begin, row, rules, e, h if rules.hunters else None, teams, seed=7, ticks=250, strict=strict, stretch=170) for strict in (True, False))
        for f in FIELDS:
            x, y = getattr(a[0], f), getattr(b[0], f)
            assert np.array_equal(x, y) if x.dtype != np.float64 else np.allclose(x, y, rtol=0, atol=1e-6), (name, row, f)
        assert np.allclose(a[1], b[1], rtol=0, atol=1e-6)
        happened += np.array([a[0].catches.sum(), a[0].hunters_starved.sum()])
    assert happened.min() > 5
    wide = keeper.widen(e, bias=0.4, near=-3.0)  # and with a light-eater's own: a dial in a sixth neuron, and scent that comes of swimming
    rules = pool.Rules(eaters=4, hunters=2, reach=2500.0, hunter_start=0.004, passed=0.001, sprint=2.0, told_scent=True, hush=0.8, dash=1.7)
    a, b = (fastpool.run_pools(cfg, starts, 0, rules, wide, h, teams, seed=7, ticks=250, strict=strict, stretch=170)[0] for strict in (True, False))
    for f in FIELDS:
        x, y = getattr(a, f), getattr(b, f)
        assert np.array_equal(x, y) if x.dtype != np.float64 else np.allclose(x, y, rtol=0, atol=1e-6), (name, f)
    assert a.catches.sum() > 0


@pytest.mark.parametrize("strict", (True, False))
def test_a_silent_sixth_neuron_changes_nothing(compiled, strict) -> None:
    """On either side or both, and with a dial that is never turned: the same pools, bit for bit."""
    cfg, starts = test.test_world("home", "grown", True), test.starts_for("home", True)[1]
    p = cell.decode(cfg, MODE, genomes(cfg, 2, 3))
    rules, k = pool.Rules(eaters=3, hunters=1, reach=2500.0, hunter_start=0.004, passed=0.002), dict(seed=7, ticks=600, strict=strict, stretch=170)
    want = fastpool.run_pools(cfg, starts, 0, rules, p, p, [fastpool.Team(0, 1)], **k)[0]
    for e, h, r in ((keeper.widen(p), p, rules), (p, keeper.widen(p), rules), (keeper.widen(p), keeper.widen(p), dataclasses.replace(rules, dash=2.0, sprint=2.0))):
        got = fastpool.run_pools(cfg, starts, 0, r, e, h, [fastpool.Team(0, 1)], **k)[0]
        assert all(np.array_equal(getattr(got, f), getattr(want, f)) for f in FIELDS)
    assert want.catches[0] > 0


@pytest.mark.parametrize("strict", (True, False))
def test_a_pool_stopped_when_its_score_is_settled_has_the_same_score(compiled, strict) -> None:
    cfg, starts = test.test_world("home", "grown", True), test.starts_for("home", True)[1]
    p = cell.decode(cfg, MODE, genomes(cfg, 4, 3))
    teams, k = [fastpool.Team(i, 3 - i) for i in range(4)], dict(seed=7, ticks=900, strict=strict, stretch=170)
    rules = pool.Rules(eaters=3, hunters=1, reach=900.0, hunter_start=0.004, passed=0.002)
    whole, beat = fastpool.run_pools(cfg, starts, 0, rules, p, p, teams, **k)
    settled = 0
    for watch, mine, cols in ((fastpool.WATCH_EATERS, ("eater_fitness", "eater_survived", "eater_cause", "eater_death"), slice(0, 3)), (fastpool.WATCH_HUNTERS, ("hunter_fitness", "hunter_survived", "hunter_death"), slice(3, 4))):
        cut, cut_beat = fastpool.run_pools(cfg, starts, 0, rules, p, p, teams, watch=watch, **k)
        assert all(np.array_equal(getattr(cut, f), getattr(whole, f)) for f in mine) and np.array_equal(cut_beat[:, cols], beat[:, cols])
        settled += int((cut.born < whole.born).sum())
    assert settled > 0  # some pools were stopped


def test_compiled_from_nothing_the_pool_first_it_is_the_same(tmp_path) -> None:
    """A fresh machine compiles the pool's kernel first and the exponential on the way: the exponential must not take on the
    kernel's leave to reorder sums (it once did, and was wrong by up to 41%)."""
    code = """
import math
import protocell, numpy as np
from experiments import stage10b, stage10b_test as test
from protocell import cell, fastpool, keeper, pool
cfg, starts = test.test_world("home", "grown", True), test.starts_for("home", True)[1]
p = cell.decode(cfg, "k-forage-grown", keeper.forager(cfg, "k-forage-grown", stage10b.reference_genome())[None])
a, b = (fastpool.run_pools(cfg, starts, 0, pool.Rules(eaters=3), p, p, [fastpool.Team(0)], seed=7, ticks=200, strict=strict)[0] for strict in (False, True))
assert np.allclose(a.eater_fitness, b.eater_fitness, rtol=0, atol=1e-9) and np.allclose(a.hunter_fitness, b.hunter_fitness, rtol=0, atol=1e-9)
x = np.linspace(-40.0, 40.0, 999)
assert max(abs(fastpool._exp(float(v)) / math.exp(v) - 1.0) for v in x) < 5e-16
assert max(abs(fastpool._log(math.exp(v / 4.0)) - v / 4.0) for v in x) < 1e-14
"""
    root = Path(__file__).resolve().parent.parent
    done = subprocess.run([sys.executable, "-c", code], cwd=root, env={**os.environ, "NUMBA_CACHE_DIR": str(tmp_path), "PYTHONPATH": str(root)}, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-2000:]


def test_the_searches_kernel_refuses_what_it_is_not_laid_out_for() -> None:
    cfg, starts = test.test_world("home", "grown", True), test.starts_for("home", True)[1]
    p = cell.decode(cfg, MODE, genomes(cfg, 1, 3))
    linked = dataclasses.replace(p, W=p.W.copy())
    linked.W[0, 26, 3] = 0.5  # a link from the wall to the keeper
    with pytest.raises(ValueError):
        fastpool.run_pools(cfg, starts, 0, pool.Rules(eaters=2), linked, p, [fastpool.Team(0)], seed=1, ticks=2)
