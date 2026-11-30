"""Stage 10a (experiments/stage10a.py): the economy reduced to the reserve and the damage, and the probe's runner."""

from __future__ import annotations

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage8, stage10a
from protocell.energy import damage_step, energy_step, overflow

QUICK = stage8.world("home", quick=True)


def test_the_harms_constants_kill_as_the_plan_says() -> None:
    home, h = stage8.world("home"), stage10a.harms(stage8.world("home"))
    assert h["threshold"]["damage_rate"] * (home.mouth_light - stage10a.THRESHOLD) * 3600 == pytest.approx(1.0)  # an hour at the mouth at noon
    brim = home.eta * home.mouth_light / (1 + home.mouth_light) - home.c0
    assert h["overflow"]["overflow_harm"] * brim * 1200 == pytest.approx(1.0)  # twenty minutes of overflow there
    assert stage10a.world("spot", "overflow").overflow_harm == h["overflow"]["overflow_harm"]  # the cell's constant, the same in every world
    assert stage10a.world("home", "none") == home and stage10a.world("home", "both").damage_threshold == stage10a.THRESHOLD


def test_the_reduced_step_is_the_simulators_laws(monkeypatch) -> None:
    monkeypatch.setattr(stage10a, "STEP", 1)
    cfg = stage10a.world("home", "both")
    E, D, light = np.array([0.3, 0.99999, 1.0]), np.array([0.0, 0.2, 0.5]), np.array([0.5, 6.0, 9.0])
    E1, D1 = stage10a._step(cfg, E, D, light)
    even, still = np.repeat(light[:, None], cfg.n_wall, axis=1), np.zeros((3, cfg.n_wall))
    new, soaked, effort = energy_step(cfg, E, even, still)
    harm = damage_step(cfg, D, even) + cfg.overflow_harm * overflow(cfg, E, soaked, effort)
    assert np.allclose(E1, new, rtol=0, atol=1e-12) and np.allclose(D1, harm, rtol=0, atol=1e-12)  # the same laws, summed in another order


def test_with_overflow_the_brightest_light_kills_and_the_body_is_needed() -> None:
    off, on = stage10a.economy(QUICK), stage10a.economy(QUICK.but(overflow_harm=stage10a.harms(QUICK)["overflow"]["overflow_harm"] * 30))
    assert off["brightest"]["survival"] == 1.0 and off["body_needed"] < 0.02  # with no harm the brightest light is the best level held
    assert on["brightest"]["survival"] < off["brightest"]["survival"]
    assert on["two_levels"]["fitness"] >= on["level_held"]["fitness"] - 1e-9  # a rule that may read the body does no worse
    assert on["ceiling"] >= on["two_levels"]["fitness"] - 0.02  # and the ceiling is over both, within the grid's error


def test_the_quick_probe_writes_its_tables_and_reads_its_marks(tmp_path) -> None:
    summary = stage10a.probe_part(tmp_path, quick=True, workers=2)
    assert {p.name for p in (tmp_path / "probe").iterdir()} >= {"probe.csv", "summary.json", "manifest.json"}
    assert set(summary["harms"]) == set(stage10a.KINDS) and all(set(v) == set(stage10a.TRAINED) for v in summary["harms"].values())
    for worlds in summary["harms"].values():
        for r in worlds.values():
            assert {"still", "generalists", "B9", "B10", "B11", "light_only", "body_needed"} <= set(r)
    assert [q["number"] for q in summary["predictions"]] == [1, 2, 3, 4, 5] and set(summary["read"]) == set(stage10a.KINDS)


def test_the_quick_loops_part_writes_its_tables(tmp_path) -> None:
    summary = stage10a.loops_part(tmp_path, quick=True, workers=2)
    assert {p.name for p in (tmp_path / "loops").iterdir()} >= {"loops.csv", "summary.json", "manifest.json"}
    assert set(summary["worlds"]) == set(stage10a.TRAINED) and summary["harm"] == "both"
    for r in summary["worlds"].values():
        assert {"B13", "B14", "body_needed", "before"} <= set(r)
    assert [q["number"] for q in summary["predictions"]] == [1, 2, 3, 4]
