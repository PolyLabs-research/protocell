"""The shared pool (protocell/pool.py; docs/prereg/stage17.md §2, §6)."""

from __future__ import annotations

import dataclasses
import json

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage10b, stage15
from experiments import stage10b_test as test
from experiments import stage17_look as look
from protocell import cell, keeper, pool
from protocell.energy import start_reserve
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import BURNT, simulate

GENOME = np.asarray(json.loads((stage15.DEFAULT_OUT / stage15.run_dir("valve-bolted", 2) / "champion.json").read_text())["genome"], dtype=np.float64)


def world(name: str):
    return test.test_world(name, "valve-bolted", True)


def eaters(write: int = pool.NONE, alarm: float = 0.0):
    return lambda c, p: pool.Eater(c, cell.decode(c, "k-valve-bolted", np.repeat(GENOME[None], p, axis=0)), np.full(p, write), np.full(p, alarm))


def hunters(kind: int = pool.SMELL):
    return lambda c, p: pool.Hunter(c, cell.decode(c, "fourier1", np.repeat(stage10b.reference_genome()[None], p, axis=0)), np.full(p, kind))


@pytest.mark.parametrize("name", test.TRAINED)
def test_a_pool_of_one_is_the_studys_life(name) -> None:
    cfg, starts = world(name), test.starts_for(name, True)[1]
    r = simulate(cfg, starts, {"controller": "network", "mode": "k-valve-bolted", "genomes": np.repeat(GENOME[None], len(starts), axis=0)}, seed=test.TEST_SEED,
                 cell_ids=[NOISE_CELL_ID] * len(starts))
    p = pool.simulate_pools(cfg, starts, pool.Rules(eaters=1, hunters=0), eaters(), None, seed=test.TEST_SEED)
    assert np.array_equal(p.eater_fitness[:, 0], r.fitness) and np.array_equal(p.eater_survived[:, 0], r.survived)
    assert np.array_equal(p.eater_cause[:, 0], r.death_cause) and np.array_equal(p.eater_death[:, 0], r.death_tick)


def test_a_hunter_that_cannot_reach_changes_nothing() -> None:
    cfg, starts = world("home"), test.starts_for("home", True)[1]
    alone = pool.simulate_pools(cfg, starts, pool.Rules(eaters=4, hunters=0), eaters(), None, seed=9)
    beside = pool.simulate_pools(cfg, starts, pool.Rules(eaters=4, hunters=2, reach=0.0), eaters(), hunters(), seed=9)
    assert np.array_equal(alone.eater_fitness, beside.eater_fitness) and np.array_equal(alone.eater_death, beside.eater_death) and not beside.catches.any()
    lone = pool.simulate_pools(cfg, starts.take([2]), pool.Rules(eaters=4, hunters=2, reach=40.0), eaters(pool.FLEE, 3.0), hunters(), seed=9)  # a pool alone is the pool in its batch
    batch = pool.simulate_pools(cfg, starts, pool.Rules(eaters=4, hunters=2, reach=40.0), eaters(pool.FLEE, 3.0), hunters(), seed=9)
    for k in ("eater_fitness", "eater_cause", "eater_death", "hunter_fitness", "hunter_death", "catches", "eaten_reserve", "born"):
        assert np.array_equal(getattr(lone, k)[0], getattr(batch, k)[2]), k


def forager(seeker_only: bool = False, fifth: float = 0.0):
    """Stage 18's cell set to be the champion (or the bare swimmer), its fifth neuron's bias ``fifth``."""
    ref = stage10b.reference_genome()

    def make(c, p):
        c = c.but(seeker=tuple(ref.tolist()))
        g = keeper.forager(c, "k-forage-bolted", ref, None if seeker_only else GENOME)
        g[keeper.FORAGER ** 2 + keeper.FORAGER - 1] = fifth
        return pool.Forager(c, cell.decode(c, "k-forage-bolted", np.repeat(g[None], p, axis=0)))
    return make


def test_a_forager_at_rest_is_stage_17s_cell_on_either_side() -> None:
    """Stage 18's body plan with its new parts silent: the champion among the light-eaters, the finished swimmer as the
    hunter, in the same pools, bit for bit; and with its second valve open, neither."""
    cfg, starts, rules = world("home"), test.starts_for("home", True)[1], pool.Rules(eaters=4, hunters=2, reach=40.0)
    run = lambda e, h: pool.simulate_pools(cfg, starts, rules, e, h, seed=9)  # noqa: E731
    old = run(eaters(), hunters())
    for e, h, same in ((forager(), forager(True), True), (forager(fifth=-3.0), forager(True), False), (forager(), forager(True, 3.0), False)):
        r = run(e, h)
        assert all(np.array_equal(getattr(r, k), getattr(old, k)) for k in ("eater_fitness", "eater_death", "hunter_fitness", "catches", "eaten_reserve", "born")) == same


def test_the_scent_is_the_sum_of_every_cells() -> None:
    rng, rules = np.random.default_rng(1), pool.Rules()
    x, y, sources = rng.uniform(-900, 900, (2, 3, 16)), rng.uniform(-900, 900, (2, 3, 16)), rng.uniform(-900, 900, (2, 4, 2))
    got = pool.scent_at(rules, x, y, sources)
    want = sum(10.0 / (1.0 + ((x[1, 2, 5] - s[0]) ** 2 + (y[1, 2, 5] - s[1]) ** 2) / 300.0 ** 2) for s in sources[1])
    assert abs(got[1, 2, 5] - want) < 1e-12 and np.all(got > 0) and np.all(got <= 40.0)


def test_catches_meals_and_births_add_up() -> None:
    """Every tick: whoever is within reach is eaten by the nearest hunter, which gains a tenth and pays its way; the dead are
    replaced by newborns with a new cell's state and that hour's reserve; and the totals agree."""
    cfg, starts = world("home"), test.starts_for("home", True)[1]
    rules, W = pool.Rules(eaters=6, hunters=2, reach=120.0), len(starts)
    seen = {"eaten": 0, "energy": None, "born": 0}

    def look(t, s) -> None:
        going = s["going"]
        was, hpos = s["was"].reshape(W, 6, 2), s["hunter_pos"].reshape(W, 2, 2)
        eaten, dead = s["eaten"].reshape(W, 6), s["dead"].reshape(W, 6)
        if not (s["hunter_energy"] == rules.hunter_start).any():  # no hunter was replaced this tick, so its place is where it hunted
            d = np.sqrt(((was[:, :, None] - hpos[:, None]) ** 2).sum(-1))
            near = d.min(axis=2) <= rules.reach
            assert np.array_equal(eaten[going], (near & ~(dead & ~eaten))[going])
        rows = np.flatnonzero(s["dead"])
        if len(rows):
            assert not s["eaters"].y[rows].any() and s["eaters"].fresh[rows].all() and not s["damage"][rows].any()
            assert np.array_equal(s["energy"][rows], start_reserve(cfg, (np.repeat(s["time"], 6)[rows] + 1) % cfg.day_ticks))
        seen["eaten"] += int(eaten.sum())

    r = pool.simulate_pools(cfg, starts, rules, eaters(), hunters(), seed=4, observe=look)
    assert seen["eaten"] == r.catches.sum() > 0
    assert np.array_equal(r.born, r.catches + r.burnt + r.starved + r.hunters_starved)
    assert ((r.eater_cause == pool.EATEN) <= (r.eater_death > 0)).all() and np.array_equal(r.eater_survived, r.eater_cause == 0) and (r.by_day <= r.catches).all()


def test_a_meal_is_a_tenth_of_what_was_eaten() -> None:
    cfg, starts = world("home").but(sensor_noise_sd=0.0, rotation_noise_sd=0.0), test.starts_for("home", True)[1].take([0])
    log = []
    r = pool.simulate_pools(cfg, starts, pool.Rules(eaters=3, hunters=1, reach=1e6, hunter_start=0.2), eaters(), hunters(pool.STILL), seed=4, ticks=1,
                            observe=lambda t, s: log.append(s["hunter_energy"].copy()))
    assert r.catches[0] == 3 and abs(log[0][0] - (0.2 - cfg.c0 + 0.1 * r.eaten_reserve[0])) < 1e-15  # everything in the pool is within reach


def test_the_alarm_writes_what_the_plan_says() -> None:
    cfg = world("home")
    drive, nose = np.random.default_rng(2).normal(size=(2, 5, 16))
    e = pool.Eater(cfg, cell.decode(cfg, "k-valve-bolted", np.repeat(GENOME[None], 5, axis=0)), np.array([pool.NONE, pool.LEAVE, pool.SHUT, pool.FLEE, pool.BOTH]), np.full(5, 3.0))
    e.smell(np.full((5, 16), 3.1), np.full((5, 16), 3.1))
    e.nose = nose
    out = e.told(drive)
    assert np.array_equal(out[0], drive[0]) and np.array_equal(out[1], -drive[1]) and not out[2].any() and np.array_equal(out[3], -nose[3]) and np.array_equal(out[4], drive[4] - nose[4])
    e.smell(np.full((5, 16), 2.9), np.full((5, 16), 2.9))  # too faint: the alarm is off
    assert np.array_equal(e.told(drive), drive)
    assert BURNT != pool.EATEN


def test_light_eaters_without_a_nose_for_it_do_not_know_the_hunter() -> None:
    """``Rules.nose``: at nothing, an alarm never sounds and the light-eaters live as those that cannot smell the hunter; at its full,
    the pool is the pool as it was."""
    cfg = test.test_world("home", "grown", True)
    starts = test.starts_for("home", True)[1]
    n, champion = len(starts) * 3, look.champion(stage15.DEFAULT_OUT)
    rules = pool.Rules(eaters=3)

    def live(write, r):
        return pool.simulate_pools(cfg, starts, r, look.light_eaters(champion, np.full(n, write), np.full(n, look.level_at(6000.0))), look.hunters(np.full(len(starts), pool.SMELL)), seed=4, ticks=300)
    flee, blind = live(pool.FLEE, rules), live(pool.NONE, rules)
    assert not np.array_equal(flee.eater_fitness, blind.eater_fitness)
    assert np.array_equal(live(pool.FLEE, dataclasses.replace(rules, nose=0.0)).eater_fitness, blind.eater_fitness)
    assert np.array_equal(live(pool.FLEE, dataclasses.replace(rules, nose=1.0)).eater_fitness, flee.eater_fitness)


def test_the_throttle_runs_from_nothing_through_one_to_its_most() -> None:
    m = np.array([0.0, 0.25, 0.375, 0.5, 0.625, 0.75, 1.0])
    assert np.allclose(keeper.throttle(m, 2.0), [0.0, 0.0, 0.5, 1.0, 1.5, 2.0, 2.0]) and np.all(np.diff(keeper.throttle(np.linspace(0, 1, 101), 3.0)) >= 0)
    assert keeper.throttle(np.array([0.5]), 7.0)[0] == 1.0  # a silent neuron's hunter swims as it would without one


def test_a_hunter_s_own_body_does_what_it_says() -> None:
    """A finished hunter with a silent keeper lives the same with a throttle it does not use; held open, it covers more ground and pays
    the square; a bigger reserve lasts longer; and what its prey stir reaches it only while they swim."""
    cfg = test.test_world("home", "grown", True)
    starts = test.starts_for("home", True)[1]
    n, mode, ref = len(starts), "k-forage-grown", stage10b.reference_genome()
    silent = keeper.forager(cfg, mode, ref)
    block = keeper.layout(cfg, mode).blocks["forager"]
    at = block.start + keeper.FORAGER * keeper.FORAGER  # the keeper's biases

    def live(genome, ticks=400, **own):
        rules, seen = pool.Rules(eaters=3, hunter_start=0.5, reach=0.0, **own), []
        eaters = look.light_eaters(look.champion(stage15.DEFAULT_OUT), np.full(n * 3, pool.NONE), np.zeros(n * 3))
        r = pool.simulate_pools(cfg, starts, rules, eaters, lambda c, p: pool.Forager(c, cell.decode(c, mode, np.repeat(genome[None], p, axis=0))), seed=4, ticks=ticks,
                                observe=lambda t, s: seen.append((s["hunter_pos"].copy(), s["hunter_energy"].copy())))
        return r, np.array([x[0] for x in seen]), np.array([x[1] for x in seen])
    plain, same = live(silent), live(silent, sprint=3.0)
    assert np.array_equal(plain[1], same[1]) and np.array_equal(plain[2], same[2])
    fast = silent.copy()
    fast[at + keeper.THROTTLE] = 8.0  # its throttle neuron always on
    way = lambda p: np.linalg.norm(np.diff(p, axis=0), axis=2).mean()  # noqa: E731
    sprinter = live(fast, sprint=2.0)
    assert way(sprinter[1]) > 1.5 * way(plain[1]) and np.all(sprinter[2][-1] < plain[2][-1])
    big = live(silent, store=4.0)
    assert np.allclose(0.5 - big[2][-1], (0.5 - plain[2][-1]) / 4.0)
    rules, x = pool.Rules(stir=10.0, stir_range=100.0), np.zeros((1, 1, 16))
    where = np.array([[[100.0, 0.0], [0.0, 100.0]]])
    assert np.allclose(pool.stir_at(rules, x, x, where, np.array([[1.0, 0.0]])), 5.0) and np.all(pool.stir_at(rules, x, x, where, np.zeros((1, 2))) == 0.0)
    with pytest.raises(ValueError):  # a hunter without a keeper has nothing to hold a throttle with
        pool.simulate_pools(cfg, starts, pool.Rules(sprint=2.0), look.light_eaters(look.champion(stage15.DEFAULT_OUT), np.full(n * 10, pool.NONE), np.zeros(n * 10)), look.hunters(np.full(n, pool.SMELL)), seed=4, ticks=2)


def test_a_light_eater_s_own_body_does_what_it_says() -> None:
    """A sixth keeper neuron, silent, leaves the light-eaters the lives they had, with a dial or without one; held open they cover more
    ground and pay the square; held shut they stay where they are and pay what a cell that lies still does, though they beat; and
    the scent they give off by swimming is gone when they stop."""
    cfg = test.test_world("home", "grown", True)
    starts = test.starts_for("home", True)[1].take([0, 1])
    mode, g = "k-forage-grown", keeper.forager(cfg, "k-forage-grown", stage10b.reference_genome(), look.champion(stage15.DEFAULT_OUT))

    def live(widened=None, **own):
        rules, seen = pool.Rules(eaters=3, hunters=0, **own), []

        def make(c, p):
            params = cell.decode(c, mode, np.repeat(g[None], p, axis=0))
            return pool.Forager(c, params if widened is None else keeper.widen(params, *widened))
        pool.simulate_pools(cfg, starts, rules, make, None, seed=4, ticks=300, observe=lambda t, s: seen.append((s["pos"].copy(), s["energy"].copy(), s["light"].copy(), s["eaters"].output[:, :16].mean(axis=1), s["dead"].any())))
        assert not any(x[4] for x in seen)
        return tuple(np.array([x[k] for x in seen]) for k in range(4))
    plain, same, unused = live(), live((0.0, 0.0)), live((0.0, 0.0), dash=2.0)
    assert all(np.array_equal(a, b) and np.array_equal(a, c) for a, b, c in zip(plain, same, unused))
    way = lambda p: np.linalg.norm(np.diff(p[0], axis=0), axis=2).mean()  # noqa: E731
    fast, still = live((8.0, 0.0), dash=2.0), live((-8.0, 0.0), dash=2.0)
    assert way(fast) > 1.5 * way(plain) and way(still) == 0.0 and still[3].mean() > 0.01
    paid = lambda p, push: np.clip(p[1][:-1] + cfg.eta * (p[2][1:] / (1.0 + p[2][1:])).mean(axis=2) - (cfg.c0 + cfg.c1 * p[3][1:] * push ** 2), 0.0, 1.0)  # noqa: E731
    assert np.allclose(fast[1][1:], paid(fast, 2.0), atol=1e-12) and np.allclose(still[1][1:], paid(still, 0.0), atol=1e-12)
    rules, x = pool.Rules(hush=1.0), np.zeros((1, 1, 16))
    where, swum = np.array([[[300.0, 0.0], [0.0, 300.0]]]), np.array([[0.5, 0.0]])
    assert np.allclose(pool.scent_at(rules, x, x, where, swum), 2.5) and np.allclose(pool.scent_at(rules, x, x, where), 10.0) and np.all(pool.scent_at(rules, x, x, where, np.zeros((1, 2))) == 0.0)


def test_a_light_eater_that_lies_still_can_hide_only_if_its_scent_comes_of_swimming() -> None:
    """What the hunter's wall takes in, with the light-eaters held still by the dial: their scent as ever without ``hush``, and none with it."""
    cfg = test.test_world("home", "grown", True).but(sensor_noise_sd=0.0)
    starts = test.starts_for("home", True)[1].take([0])
    mode, ref = "k-forage-grown", stage10b.reference_genome()
    felt = {}
    for hush in (0.0, 1.0):
        def hunters(c, p):
            h = pool.Forager(c, cell.decode(c, mode, np.repeat(keeper.forager(c, mode, ref)[None], p, axis=0)))
            hunt = h.hunt
            h.hunt = lambda scent, light, tick: felt.setdefault(hush, []).append(scent.mean()) or hunt(scent, light, tick)
            return h
        eaters = lambda c, p: pool.Forager(c, keeper.widen(cell.decode(c, mode, np.repeat(keeper.forager(c, mode, ref)[None], p, axis=0)), -8.0))  # noqa: E731
        pool.simulate_pools(cfg, starts, pool.Rules(eaters=3, hunters=1, dash=2.0, hush=hush), eaters, hunters, seed=4, ticks=40)
    assert min(felt[0.0]) > 0.0 and max(np.abs(felt[1.0])) == 0.0
