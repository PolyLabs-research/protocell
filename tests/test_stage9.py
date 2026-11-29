"""Stage 9 (docs/prereg/stage9.md): B9, the rule the generalists suggest (protocell.sim.CircleAndSurge)."""

from __future__ import annotations

import math

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage8
from protocell.evolve import NOISE_CELL_ID
from protocell.motion import cilia_motion
from protocell.sim import CircleAndSurge, simulate
from protocell.world import node_angles, sample_starts

CFG = stage8.world("home", quick=True)
N = CFG.n_wall
THETA = node_angles(CFG)


def b9(population: int = 1, **kw) -> CircleAndSurge:
    p = {"base": 0.5, "gain": 10.0, "tau": 5.0, "alpha": 0.0, "steer": 0.0, "rest_below": 0.01, "floor": 0.01}
    p.update(kw)
    return CircleAndSurge(CFG, population, **p)


def test_b9_rests_in_the_dark() -> None:
    c = b9()
    assert (c.beats(np.full((1, N), 0.005), 0) == 0.0).all()
    assert (c.beats(np.full((1, N), 0.009), 1) == 0.0).all()


def test_b9_beats_half_its_wall_at_a_level_set_by_the_light_s_trend() -> None:
    c = b9(base=0.5, gain=10.0, tau=5.0)
    g = c.beats(np.full((1, N), 0.5), 0)  # the first reading sets the memory: no trend
    assert set(np.unique(g)) == {0.0, 0.5} and (g > 0).sum() == 7  # the front half; the nodes at right angles do not beat
    assert (g[0, np.cos(THETA) > 1e-9] == 0.5).all()
    g = c.beats(np.full((1, N), 0.52), 1)  # rising: the memory held 0.5
    assert np.allclose(g[g > 0], 0.5 + 10.0 * math.log(0.53 / 0.51))
    g = c.beats(np.full((1, N), 0.3), 2)  # falling hard: the level is kept at 0
    assert (g == 0.0).all()
    g = c.beats(np.full((1, N), 2.0), 3)  # rising hard: kept at 1
    assert set(np.unique(g)) == {0.0, 1.0}


def test_b9_circles_at_a_fixed_curvature_its_pull_along_its_heading() -> None:
    heading = np.array([0.3])
    for base in (0.3, 0.9):
        c = b9(base=base, gain=0.0, alpha=0.5)
        g = c.beats(np.full((1, N), 0.5), 0)
        v, omega = cilia_motion(CFG, g, heading, c.alpha)
        assert abs(math.atan2(v[0, 1], v[0, 0]) - heading[0]) < math.pi / 16  # the pull is along the heading
        curvature = omega[0] / math.hypot(v[0, 0], v[0, 1])
        if base == 0.3:
            first = curvature
    assert curvature == pytest.approx(first, rel=1e-12) and curvature > 0.0  # beating harder is faster, at the same curvature


def test_b9_heads_for_the_brighter_side_when_the_light_differs_across_its_body() -> None:
    pattern = 1.0 + 0.6 * np.cos(THETA - 1.0)  # the brighter side 1 rad from the heading, as a shaded cell sees it
    heading = np.array([0.0])
    steered = b9(gain=0.0, alpha=0.4, steer=30.0)
    v, _ = cilia_motion(CFG, steered.beats(0.5 * pattern[None, :], 0), heading, steered.alpha)
    assert abs(math.atan2(v[0, 1], v[0, 0]) - 1.0) < math.pi / 8
    unsteered = b9(gain=0.0, alpha=0.4, steer=0.0)
    v, _ = cilia_motion(CFG, unsteered.beats(0.5 * pattern[None, :], 0), heading, unsteered.alpha)
    assert abs(math.atan2(v[0, 1], v[0, 0])) < math.pi / 8  # without steering it keeps to its heading


def test_b9_refuses_settings_outside_its_ranges() -> None:
    for bad in ({"tau": 0.5}, {"base": 1.5}, {"base": -0.1}, {"gain": -1.0}, {"steer": -1.0}, {"alpha": 1.6}, {"floor": 0.0},
                {"gain": float("nan")}):
        with pytest.raises(ValueError):
            b9(**bad)


def test_b9_settings_cell_by_cell_give_each_cell_the_life_it_has_alone() -> None:
    starts = sample_starts(CFG, "cave", 3, 16)
    settings = [{"base": 0.4, "gain": 5.0, "tau": 10.0, "alpha": 0.3, "steer": 0.0},
                {"base": 0.8, "gain": 20.0, "tau": 30.0, "alpha": -0.5, "steer": 3.0},
                {"base": 0.6, "gain": 0.0, "tau": 3.0, "alpha": 0.0, "steer": 30.0}]
    batch = starts.take([0, 1, 2] * len(settings))
    spec = {"controller": "circlesurge", "rest_below": CFG.rest_below, "floor": 0.01}
    for key in settings[0]:
        spec[key] = np.repeat([s[key] for s in settings], len(starts))
    together = simulate(CFG, batch, spec, seed=16, cell_ids=[NOISE_CELL_ID] * len(batch), record=True)
    for k, s in enumerate(settings):
        alone = simulate(CFG, starts, {"controller": "circlesurge", "rest_below": CFG.rest_below, "floor": 0.01, **s}, seed=16,
                         cell_ids=[NOISE_CELL_ID] * len(starts), record=True)
        for i in range(len(starts)):
            j = k * len(starts) + i
            assert together.fitness[j] == alone.fitness[i] and together.cell_hash(j) == alone.cell_hash(i)
    assert len({together.cell_hash(j) for j in range(len(batch))}) == len(batch)  # the settings do differ


def test_the_pilot_grid_has_480_settings_and_no_gain_keeps_one_memory() -> None:
    from experiments import stage9
    grid = stage9.settings(stage9.PILOT_GRID)
    assert len(grid) == 4 * 4 * 3 * (1 + 3 * 3) == 480
    assert {s["tau"] for s in grid if s["gain"] == 0.0} == {20.0}
    assert len({tuple(sorted(s.items())) for s in grid}) == len(grid)


def test_a_batch_of_genomes_gives_each_network_the_life_it_has_alone() -> None:
    from experiments import stage9
    genomes = stage9.generalists(quick=True)
    starts = sample_starts(CFG, "cave", 3, 16)
    together = stage9.run_networks(CFG, starts, genomes, 16)
    for name, g in genomes.items():
        alone = simulate(CFG, starts, {"controller": "network", "mode": stage8.MODE, "genomes": np.repeat(g[None], len(starts), axis=0)}, seed=16,
                         cell_ids=[NOISE_CELL_ID] * len(starts))
        assert np.array_equal(together[name][0], np.asarray(alone.fitness)) and np.array_equal(together[name][1], np.asarray(alone.survived, dtype=float))


def test_the_quick_test_writes_its_tables_and_reads_its_criterion(tmp_path) -> None:
    from experiments import stage9
    summary = stage9.test_phase(tmp_path, quick=True, workers=2)
    assert {p.name for p in (tmp_path / "test").iterdir()} >= {"per_start.csv", "grid.csv", "rules.csv", "summary.json", "manifest.json"}
    assert set(summary["worlds"]) == set(stage9.WORLDS) and isinstance(summary["R"], bool)
    for w, e in summary["worlds"].items():
        assert e["new_bar"] in ("old bar", "B9 own") and e["median_generalist"] in e["fitness"]


def test_the_test_grid_follows_the_pilot_by_the_plans_rule() -> None:
    from experiments import stage9
    grid = stage9.settings(stage9.PILOT_GRID)
    rows = []
    for w in stage9.TRAINED:
        for s in grid:  # a made-up pilot: best at the largest gain and steer, a little worse at alpha 0.5, far worse elsewhere
            fit = 0.6 - 0.05 * (s["alpha"] not in (0.25, 0.5)) - 0.005 * (s["alpha"] == 0.5) - 0.05 * (s["base"] != 0.5) \
                - 0.05 * (s["gain"] != 40.0) - 0.05 * (s["steer"] != 30.0) - 0.05 * (s["tau"] != 20.0)
            rows.append({"world": w, **s, "fitness": fit, "survival": 1.0})
    values, margin = stage9.grid_from_pilot(rows)
    assert margin == stage9.MARGIN
    assert values["alpha"] == (0.25, 0.5) and values["base"] == (0.5,) and values["tau"] == (20.0,)
    assert values["gain"] == (40.0, 80.0) and values["steer"] == (30.0, 100.0)  # the best at the edge: the next value out
    def near(r):  # the best but for its base
        return r["alpha"] in (0.25, 0.5) and r["gain"] == 40.0 and r["steer"] == 30.0 and r["tau"] == 20.0
    close = [{**r, "fitness": 0.6 - 0.005 * (r["alpha"] == 0.5) - 0.001 * (r["base"] != 0.5)} if near(r) else r for r in rows]
    values, margin = stage9.grid_from_pilot(close)  # base 0.25, 0.75 and 1 are within 0.01 now: kept, and still few settings
    assert margin == stage9.MARGIN and values["base"] == (0.25, 0.5, 0.75, 1.0)
    wide = [{**r, "fitness": 0.6 - 0.004 * (r["base"] != 0.5) - 0.004 * (r["steer"] != 30.0) - 0.004 * (r["alpha"] != 0.25)} for r in rows]
    values, margin = stage9.grid_from_pilot(wide)  # at 0.01 nearly everything is kept (480 or more); halved, the 0.004 steps go
    assert margin < stage9.MARGIN and len(stage9.settings(values)) <= stage9.MAX_SETTINGS


def test_the_home_phase_reads_the_tests_lives_and_sets_the_home_champions_against_b9(tmp_path) -> None:
    from experiments import stage9
    stage9.test_phase(tmp_path, quick=True, workers=2)
    summary = stage9.home_phase(tmp_path, quick=True)
    assert set(summary["cells"]) == {"champion3603", "champion6301", "champion6402", "champion6405"}
    assert {p.name for p in (tmp_path / "home").iterdir()} >= {"per_start.csv", "summary.json", "manifest.json"}
    numbers, test = stage9.per_start(tmp_path / "test" / "per_start.csv", "home")
    assert list(numbers) == [5, 6, 7, 8] and summary["b9"] == pytest.approx(test["B9 own"][0].mean())
    for c in summary["cells"].values():
        assert set(c) == {"fitness", "survival", "vs_b9", "vs_old_bar", "vs_median_generalist"}
    assert [q["number"] for q in summary["predictions"]] == [1, 2, 3]


def test_the_home_phase_refuses_a_table_on_other_starts(tmp_path) -> None:
    from experiments import stage9
    (tmp_path / "test").mkdir()
    (tmp_path / "test" / "per_start.csv").write_text("world,cell,start,fitness,survived\nhome,still,1,0.1,0\nhome,B9 own,1,0.2,1\n")
    with pytest.raises(SystemExit):
        stage9.home_phase(tmp_path, quick=True)
