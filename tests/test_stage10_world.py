"""Stage 10's world and rules (docs/prereg/stage10a.md): overflow harm, the body given to a controller that reads it,
B10 (a light level held) and B11 (the level chosen by the body)."""

from __future__ import annotations

import math

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage8
from protocell import fast
from protocell.energy import energy_step, overflow
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import BURNT, BodyRule, CircleAndSurge, HoldLevel, simulate
from protocell.world import clamp, mouth_position, sample_starts

CFG = stage8.world("home", quick=True)
N = CFG.n_wall
MOTOR = {"base": 0.5, "gain": 10.0, "tau": 5.0, "alpha": 0.0, "steer": 3.0}


def test_overflow_is_the_reserve_that_did_not_fit() -> None:
    energy, light, beats = np.array([0.999999, 0.5, 1.0]), np.full((3, N), 8.0), np.zeros((3, N))
    new, soaked, effort = energy_step(CFG, energy, light, beats)
    over = overflow(CFG, energy, soaked, effort)
    raw = energy + CFG.eta * soaked - CFG.c0
    assert np.allclose(over, np.maximum(0.0, raw - 1.0)) and over[1] == 0.0 and over[0] > 0.0 and over[2] > over[0]
    assert np.allclose(new, np.minimum(raw, 1.0))


def test_a_full_cell_in_bright_light_is_harmed_and_a_hungry_one_is_not() -> None:
    harm = stage8.world("fixed mouth", quick=True).but(overflow_harm=2000.0)  # the mouth stays put, so a still cell stays in its light
    starts = sample_starts(harm, "cave", 6, 16)
    noon = np.argmin(np.abs(starts.phase - harm.day_ticks // 4))  # the start nearest noon holds a full reserve
    at_mouth = starts.take([noon]).with_pos(clamp(harm, mouth_position(harm, starts.phase[[noon]])))
    burnt = simulate(harm, at_mouth, {"controller": "still"}, seed=16, cell_ids=[NOISE_CELL_ID])
    assert burnt.death_cause[0] == BURNT and not burnt.survived[0]
    same = simulate(harm.but(overflow_harm=0.0), at_mouth, {"controller": "still"}, seed=16, cell_ids=[NOISE_CELL_ID])
    assert same.final_damage[0] == 0.0 and same.death_cause[0] != BURNT  # with the harm off the same life takes no damage
    far = simulate(harm, starts.take([noon]), {"controller": "still"}, seed=16, cell_ids=[NOISE_CELL_ID])
    assert far.final_damage[0] == 0.0  # in the dim far pool the reserve never overflows


def test_with_the_harm_off_every_life_is_as_it_was() -> None:
    starts = sample_starts(CFG, "cave", 3, 16)
    spec = {"controller": "circlesurge", "rest_below": CFG.rest_below, "floor": 0.01, **MOTOR}
    a = simulate(CFG, starts, spec, seed=16, cell_ids=[NOISE_CELL_ID] * 3, record=True)
    b = simulate(CFG.but(overflow_harm=0.0), starts, spec, seed=16, cell_ids=[NOISE_CELL_ID] * 3, record=True)
    assert a.run_hash() == b.run_hash()


def test_b10_is_b9_below_its_level_and_backs_out_above_it() -> None:
    b9 = CircleAndSurge(CFG, 1, rest_below=0.01, floor=0.01, **MOTOR)
    below = HoldLevel(CFG, 1, target=5.0, rest_below=0.01, floor=0.01, **MOTOR)
    above = HoldLevel(CFG, 1, target=0.1, rest_below=0.01, floor=0.01, **MOTOR)
    theta = 2.0 * math.pi * np.arange(N) / N
    for k, mean in enumerate((0.5, 0.52, 0.55, 0.5)):
        sensed = mean * (1.0 + 0.3 * np.cos(theta - 1.0))[None, :]
        g9, gb, ga = b9.beats(sensed, k), below.beats(sensed, k), above.beats(sensed, k)
        assert np.array_equal(g9, gb)  # below its level it is B9, bit for bit
        if k in (1, 2):  # the light is rising: B9 beats harder than its base, the cell above its level less
            assert g9.max() > 0.5 > ga.max()
        if k == 3:  # falling: the other way round
            assert g9.max() < 0.5 < ga.max()
    # above its level it steers for its darker side
    pull = lambda g: np.angle((g[0] * np.exp(1j * theta)).sum())  # noqa: E731
    sensed = 0.5 * (1.0 + 0.6 * np.cos(theta - 1.0))[None, :]
    toward = HoldLevel(CFG, 1, target=5.0, rest_below=0.01, floor=0.01, **{**MOTOR, "gain": 0.0, "steer": 30.0}).beats(sensed, 0)
    away = HoldLevel(CFG, 1, target=0.1, rest_below=0.01, floor=0.01, **{**MOTOR, "gain": 0.0, "steer": 30.0}).beats(sensed, 0)
    assert abs(pull(toward) - 1.0) < math.pi / 8 and abs(abs(pull(away) - 1.0) - math.pi) < math.pi / 8


def test_b11_chooses_its_level_by_the_body() -> None:
    rule = BodyRule(CFG, 4, target=8.0, low=0.5, full=0.98, band=0.1, hurt=0.5, rest_below=0.01, floor=0.01, **MOTOR)
    assert rule.reads_body
    rule.body(np.array([0.5, 0.99, 0.5, 0.99]), np.array([0.0, 0.0, 0.6, 0.6]))
    assert rule.level_wanted().tolist() == [8.0, 0.5, 0.5, 0.5]  # hungry and unhurt: the high level; full or hurt: the low one
    rule.body(np.array([0.5, 0.93, 0.5, 0.5]), np.array([0.0, 0.0, 0.4, 0.0]))
    assert rule.level_wanted().tolist() == [8.0, 0.5, 8.0, 8.0]  # still full within the band; healed; hungry again
    rule.body(np.array([0.5, 0.87, 0.5, 0.5]), np.zeros(4))
    assert rule.level_wanted().tolist() == [8.0, 8.0, 8.0, 8.0]  # below the band it feeds again
    for bad in ({"low": 9.0}, {"full": 1.5}, {"band": 0.99}, {"hurt": 0.0}, {"low": 0.0}):
        with pytest.raises(ValueError):
            BodyRule(CFG, 1, **{"target": 8.0, "low": 0.5, "full": 0.98, "band": 0.1, "hurt": 0.5, "rest_below": 0.01, "floor": 0.01, **MOTOR, **bad})


def test_the_body_rule_is_given_the_body_and_a_batch_is_its_cells_alone() -> None:
    harm = CFG.but(overflow_harm=2000.0)
    starts = sample_starts(harm, "cave", 3, 16)
    settings = [{"target": 8.0, "low": 0.5, "full": 0.98, "band": 0.05, "hurt": 0.5}, {"target": 4.0, "low": 1.0, "full": 0.9, "band": 0.2, "hurt": 0.2}]
    base = {"controller": "bodyrule", "rest_below": harm.rest_below, "floor": 0.01, **MOTOR}
    batch = starts.take([0, 1, 2] * len(settings))
    spec = dict(base)
    for key in settings[0]:
        spec[key] = np.repeat([s[key] for s in settings], len(starts))
    together = simulate(harm, batch, spec, seed=16, cell_ids=[NOISE_CELL_ID] * len(batch), record=True)
    for k, s in enumerate(settings):
        alone = simulate(harm, starts, {**base, **s}, seed=16, cell_ids=[NOISE_CELL_ID] * len(starts), record=True)
        for i in range(len(starts)):
            assert together.cell_hash(k * len(starts) + i) == alone.cell_hash(i)
    hold = simulate(harm, starts, {"controller": "holdlevel", "rest_below": harm.rest_below, "floor": 0.01, "target": 8.0, **MOTOR}, seed=16,
                    cell_ids=[NOISE_CELL_ID] * len(starts), record=True)
    sated = simulate(harm, starts, {**base, "target": 8.0, "low": 0.02, "full": 0.3, "band": 0.05, "hurt": 0.5}, seed=16,
                     cell_ids=[NOISE_CELL_ID] * len(starts), record=True)
    assert sated.cell_hash(0) != hold.cell_hash(0)  # a cell that counts itself full holds the low level: the body changes what the rule does


def test_only_the_double_precision_cpu_life_has_the_new_world() -> None:
    from protocell import fast32
    fast.check(CFG.but(overflow_harm=1.0))  # stage 10b gave it overflow harm (protocell/fast2.py; tests/test_fast2.py)
    with pytest.raises(ValueError):
        fast32.check(CFG.but(overflow_harm=1.0))


LOOP = {"turn": 0.1, "lean": 5.0, "base": 0.5, "gain": 10.0, "tau": 5.0, "steer": 3.0}


def test_b13_is_b12_below_its_level_and_backs_out_above_it() -> None:
    from protocell.sim import LoopAndLean, LoopHold
    b12 = LoopAndLean(CFG, 1, rest_below=0.01, floor=0.01, **LOOP)
    below = LoopHold(CFG, 1, target=5.0, rest_below=0.01, floor=0.01, **LOOP)
    above = LoopHold(CFG, 1, target=0.1, rest_below=0.01, floor=0.01, **LOOP)
    for k, mean in enumerate((0.5, 0.52, 0.55, 0.5)):
        sensed = np.full((1, N), mean)
        g12, gb, ga = b12.beats(sensed, k), below.beats(sensed, k), above.beats(sensed, k)
        assert np.array_equal(g12, gb) and b12.psi[0] == below.psi[0]  # below its level it is B12, bit for bit
        if k == 2:  # the light has been rising: B12's pattern has moved by less than the cell's above its level
            assert b12.psi[0] < above.psi[0] and g12.max() > 0.5 > ga.max()


def test_b14_chooses_its_level_by_the_body_and_a_batch_is_its_cells_alone() -> None:
    from protocell.sim import LoopBody
    rule = LoopBody(CFG, 3, target=8.0, low=0.5, full=0.98, band=0.1, hurt=0.5, rest_below=0.01, floor=0.01, **LOOP)
    rule.body(np.array([0.5, 0.99, 0.5]), np.array([0.0, 0.0, 0.6]))
    assert rule.reads_body and rule.level_wanted().tolist() == [8.0, 0.5, 0.5]
    harm = CFG.but(overflow_harm=2000.0)
    starts = sample_starts(harm, "cave", 3, 16)
    settings = [{"target": 8.0, "low": 0.5, "full": 0.98, "band": 0.05, "hurt": 0.5}, {"target": 4.0, "low": 0.02, "full": 0.3, "band": 0.2, "hurt": 0.2}]
    base = {"controller": "loopbody", "rest_below": harm.rest_below, "floor": 0.01, **LOOP}
    batch = starts.take([0, 1, 2] * len(settings))
    spec = dict(base)
    for key in settings[0]:
        spec[key] = np.repeat([s[key] for s in settings], len(starts))
    together = simulate(harm, batch, spec, seed=16, cell_ids=[NOISE_CELL_ID] * len(batch), record=True)
    alone = [simulate(harm, starts, {**base, **s}, seed=16, cell_ids=[NOISE_CELL_ID] * len(starts), record=True) for s in settings]
    for k in range(len(settings)):
        for i in range(len(starts)):
            assert together.cell_hash(k * len(starts) + i) == alone[k].cell_hash(i)
    assert alone[0].cell_hash(0) != alone[1].cell_hash(0)
