"""Stage 9b (docs/prereg/stage9b.md): B12, the rule the generalists' paths suggest (protocell.sim.LoopAndLean), and its runner."""

from __future__ import annotations

import math

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import circle_phase as phase
from experiments import stage8
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import LoopAndLean, simulate
from protocell.world import node_angles, sample_starts

CFG = stage8.world("home", quick=True)
N = CFG.n_wall
THETA = node_angles(CFG)
BASE = {"turn": 0.1, "lean": 5.0, "base": 0.5, "gain": 0.0, "tau": 5.0, "steer": 0.0, "rest_below": 0.01, "floor": 0.01}


def pull_angle(g: np.ndarray) -> float:
    return float(np.angle((g[0] * np.exp(1j * THETA)).sum()))


def wrap(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def test_b12_rests_in_the_dark_with_its_pattern_where_it_was() -> None:
    c = LoopAndLean(CFG, 1, **BASE)
    c.beats(np.full((1, N), 0.5), 0)
    before = c.psi.copy()
    assert (c.beats(np.full((1, N), 0.005), 1) == 0.0).all() and np.array_equal(c.psi, before)


def test_b12_loops_in_steady_light_and_turns_more_slowly_while_the_light_rises() -> None:
    c = LoopAndLean(CFG, 1, **BASE)
    angles = [pull_angle(c.beats(np.full((1, N), 0.5), k)) for k in range(4)]  # steady: the pull moves round by the turn each tick
    steps = [wrap(b - a) for a, b in zip(angles, angles[1:])]
    assert all(s >= 0.0 for s in steps) and sum(steps) == pytest.approx(0.3, abs=2 * math.pi / N)
    assert c.psi[0] == pytest.approx(0.4)
    c.beats(np.full((1, N), 0.51), 4)  # rising: trend = log(0.52 / 0.51), the pattern moves by less
    assert c.psi[0] - 0.4 == pytest.approx(0.1 - 5.0 * math.log(0.52 / 0.51))
    psi = c.psi[0]
    c.beats(np.full((1, N), 0.3), 5)  # falling: it moves by more
    assert c.psi[0] - psi > 0.1
    hard = LoopAndLean(CFG, 1, **{**BASE, "lean": 500.0})
    hard.beats(np.full((1, N), 0.5), 0)
    psi = hard.psi[0]
    hard.beats(np.full((1, N), 0.6), 1)  # rising hard: the pattern stops, it does not turn back
    assert hard.psi[0] == psi


def test_b12_refuses_settings_outside_its_ranges() -> None:
    for bad in ({"tau": 0.5}, {"base": 1.5}, {"gain": -1.0}, {"steer": -1.0}, {"lean": -1.0}, {"turn": -0.1}, {"turn": 2.0}, {"floor": 0.0}, {"lean": float("nan")}):
        with pytest.raises(ValueError):
            LoopAndLean(CFG, 1, **{**BASE, **bad})


def test_b12_settings_cell_by_cell_give_each_cell_the_life_it_has_alone() -> None:
    starts = sample_starts(CFG, "cave", 3, 16)
    settings = [{"turn": 0.05, "lean": 2.0, "base": 0.5, "gain": 0.0, "tau": 5.0, "steer": 0.0},
                {"turn": 0.15, "lean": 20.0, "base": 1.0, "gain": 15.0, "tau": 20.0, "steer": 30.0}]
    batch = starts.take([0, 1, 2] * len(settings))
    spec = {"controller": "looplean", "rest_below": CFG.rest_below, "floor": 0.01}
    for key in settings[0]:
        spec[key] = np.repeat([s[key] for s in settings], len(starts))
    together = simulate(CFG, batch, spec, seed=16, cell_ids=[NOISE_CELL_ID] * len(batch), record=True)
    for k, s in enumerate(settings):
        alone = simulate(CFG, starts, {"controller": "looplean", "rest_below": CFG.rest_below, "floor": 0.01, **s}, seed=16,
                         cell_ids=[NOISE_CELL_ID] * len(starts), record=True)
        for i in range(len(starts)):
            assert together.cell_hash(k * len(starts) + i) == alone.cell_hash(i)


def climb(cfg, starts, **changes) -> dict:
    spec = {"controller": "looplean", **{**BASE, **changes}}
    recorder = phase.Recorder(cfg, starts, 0.0)
    simulate(cfg, starts, spec, seed=16, cell_ids=[NOISE_CELL_ID] * len(starts), observe=recorder)
    return phase.read(recorder.sums)["all"]


def test_a_loop_that_leans_climbs_and_one_that_does_not_lean_does_not() -> None:
    cfg = CFG.but(rotation_noise_sd=0.0, sensor_noise_sd=0.0)
    starts = sample_starts(cfg, "cave", 6, 16)
    plain, leaning = climb(cfg, starts, lean=0.0), climb(cfg, starts, lean=5.0)
    assert abs(plain["climb"]) < 0.1  # loops of a fixed turn go nowhere
    assert leaning["climb"] > 0.5 and leaning["dwell_part"] > 0.0  # leaning, it dwells on the headings that face the light
    assert leaning["path_ratio"] < 1.0 < leaning["toward"]["share"] / leaning["away"]["share"]


def test_the_test_grid_follows_the_pilot_by_the_plans_rule() -> None:
    from experiments import stage9b
    grid = stage9b.settings(stage9b.PILOT_GRID)
    assert len(grid) == 3 * 4 * 2 * 2 * 2 * 2 == 192
    rows = []
    for w in stage9b.TRAINED:
        for s in grid:  # a made-up pilot: best at the largest lean and the smallest turn, far worse elsewhere
            fit = 0.6 - 0.05 * (s["lean"] != 32.0) - 0.05 * (s["turn"] != 0.04) - 0.05 * (s["base"] != 1.0) - 0.05 * (s["gain"] != 0.0) \
                - 0.05 * (s["tau"] != 5.0) - 0.05 * (s["steer"] != 0.0)
            rows.append({"world": w, **s, "fitness": fit, "survival": 1.0})
    values, margin = stage9b.grid_from_pilot(rows)
    assert margin == stage9b.MARGIN
    assert values["lean"] == (32.0, 128.0) and values["turn"] == (0.02, 0.04) and values["tau"] == (2.0, 5.0)  # the best at an edge: the next value out
    assert values["base"] == (1.0,) and values["gain"] == (0.0,) and values["steer"] == (0.0,)  # no value beyond these edges
    flat = [{**r, "fitness": 0.6 - 0.004 * (r["lean"] != 32.0) - 0.004 * (r["turn"] != 0.08) - 0.004 * (r["tau"] != 5.0)} for r in rows]
    values, margin = stage9b.grid_from_pilot(flat)  # nearly everything within 0.01: too many, so the margin halves
    assert margin < stage9b.MARGIN and len(stage9b.settings(values)) <= stage9b.MAX_SETTINGS


def test_the_quick_pilot_and_test_write_their_tables(tmp_path) -> None:
    from experiments import stage9, stage9b
    pilot = stage9b.pilot_phase(tmp_path, quick=True)
    assert set(pilot["worlds"]) == set(stage9b.TRAINED) and (tmp_path / "pilot" / "grid.csv").exists()
    stage9.test_phase(tmp_path / "s9", quick=True, workers=2)
    summary = stage9b.test_phase(tmp_path, quick=True, stage9_root=tmp_path / "s9" / "test")
    assert {p.name for p in (tmp_path / "test").iterdir()} >= {"per_start.csv", "grid.csv", "summary.json", "manifest.json"}
    assert set(summary["worlds"]) == set(stage9b.WORLDS) and isinstance(summary["R2"], bool)
    assert [q["number"] for q in summary["predictions"]] == [1, 2, 3, 4, 5]
    for e in summary["worlds"].values():
        assert e["best_rule"] in ("old bar", "B9 own", "B12 own") and len(e["generalists_vs_best_rule"]) == 2
