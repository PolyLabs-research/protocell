"""Stage 10e (experiments/stage10e.py; docs/prereg/stage10e.md): chapter 2's champions in the held-back worlds, at the smoke
test's sizes; and stage 10b's test's lives unchanged when no seed is given."""

from __future__ import annotations

import protocell  # noqa: F401
import numpy as np

from experiments import stage8, stage10e
from experiments import stage10b_test as test
from tests.test_stage10b_test import fake_rich, fake_runs, fake_small


def test_no_seed_gives_stage_10b_tests_lives() -> None:
    old = test.cells_job({"world": "home", "quick": True, "champions": {}, "still": True})
    same = test.cells_job({"world": "home", "quick": True, "champions": {}, "still": True, "seed": test.TEST_SEED})
    other = test.cells_job({"world": "home", "quick": True, "champions": {}, "still": True, "seed": stage10e.SEED})
    assert old == same and old["rows"] != other["rows"]
    a, b = test.starts_for("home", True), test.starts_for("home", True, test.TEST_SEED)
    assert all(np.array_equal(x.index, y.index) for x, y in zip(a, b))


def test_the_held_back_worlds_carry_the_harm() -> None:
    assert stage10e.HELD == stage8.HELD and len(stage10e.HELD) == 5
    for w in stage10e.HELD:
        cfg = test.test_world(w, "grown", False)
        assert cfg.overflow_harm > 0 and cfg.damage_rate > 0 and cfg.shade_floor == 1.0  # none is shaded (plan §2)
        assert test.test_world(w, "bolted", False).seeker is not None


def test_stage_10e_runs_end_to_end(tmp_path) -> None:
    fake_runs(tmp_path)
    fake_rich(tmp_path)
    fake_small(tmp_path)
    out = tmp_path / "test10e"
    parts = stage10e.run_parts(stage10e.PARTS, out, 1, True, stage10e.ALL, False, runs_root=tmp_path)
    assert set(parts["bars"]) == set(stage10e.HELD) and parts["cells"]["worlds"] == list(stage10e.HELD)
    assert all({"B10", "B11", "B13", "B14", "still", "reference"} <= set(parts["bars"][w]) for w in stage10e.HELD)
    s = stage10e.read(out, True, trained={"master": "master 10153"})  # also checks sitting still against the bars'
    assert [p["number"] for p in s["predictions"]] == list(range(1, 7))
    assert {"E1", "E2", "E3", "E4", "E5", "ranking_holds"} <= set(s["E"]) and len(s["pairs"]) == 15 and len(s["richer"]) == 3
    assert all(s["wirings"][w]["median"] for w in stage10e.ALL) and len(s["cells"]) == 5 * len(stage10e.ALL)
    assert s["wirings"]["master"]["trained_median"] == "master 10153" and s["wirings"]["grown"]["trained_median"] is None
    for name, p in s["pairs"].items():  # a reversed pair is the same resample, negated
        a, b = name.split(" vs ")
        if f"{b} vs {a}" in s["E"]:
            r = s["E"][f"{b} vs {a}"]
            assert abs(r["less"] + p["less"]) < 1e-12 and abs(r["low"] + p["high"]) < 1e-12 and r["beats"] == (p["high"] < 0.0)
