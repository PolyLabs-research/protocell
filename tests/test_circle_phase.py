"""How a circle climbs, part D (experiments/circle_phase.py): the direction of travel, the split of the climb, the runner."""

from __future__ import annotations

import math

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import circle_phase as phase
from experiments import stage8
from protocell.motion import cilia_motion
from protocell.world import node_angles, sample_starts

CFG = stage8.world("home", quick=True)


def test_the_pull_is_the_velocity_the_motion_module_makes() -> None:
    rng = np.random.default_rng(3)
    beats, heading, alpha = rng.random((5, CFG.n_wall)), rng.uniform(-3, 3, 5), rng.uniform(-1, 1, 5)
    angle = node_angles(CFG)[None, :] + alpha[:, None]
    share, psi = phase.pull(CFG, beats, np.cos(angle), np.sin(angle))
    v, _ = cilia_motion(CFG, beats, heading, alpha)
    assert np.allclose(v[:, 0], CFG.v_max * share * np.cos(heading + psi)) and np.allclose(v[:, 1], CFG.v_max * share * np.sin(heading + psi))


def test_the_split_sums_to_the_climb_and_a_fixed_curvature_cancels() -> None:
    centres = (np.arange(phase.SECTORS) + 0.5) * (2 * math.pi / phase.SECTORS) - math.pi
    speed = 4.0 * (1.0 + 0.3 * np.cos(centres))  # faster heading for the light
    even = phase.split(np.full(phase.SECTORS, 1 / phase.SECTORS), speed * np.cos(centres))
    assert even["climb"] == pytest.approx(even["speed_part"]) and even["dwell_part"] == pytest.approx(0.0, abs=1e-12) and even["climb"] > 0
    share = (1 / speed) / (1 / speed).sum()  # a fixed curvature: the time in a sector goes as one over the speed
    fixed = phase.split(share, speed * np.cos(centres))
    assert fixed["climb"] == pytest.approx(fixed["speed_part"] + fixed["dwell_part"])
    assert abs(fixed["climb"]) < 1e-9 and phase.cancelled(fixed) == pytest.approx(1.0)
    assert phase.cancelled({"speed_part": 0.0, "dwell_part": 0.1}) == 0.0 and phase.cancelled({"speed_part": -0.1, "dwell_part": -0.1}) == math.inf


def test_a_noiseless_circle_of_fixed_curvature_does_not_climb() -> None:
    cfg = CFG.but(rotation_noise_sd=0.0, sensor_noise_sd=0.0)
    starts = sample_starts(cfg, "cave", 6, 16)
    r = phase.run_one(cfg, starts, {"b9": dict(phase.B9_FORMS[phase.CIRCLING]), "alpha": phase.B9_FORMS[phase.CIRCLING]["alpha"]})
    a = r["all"]
    assert a["ticks"] > 3000 and a["speed_part"] > 0.0
    assert abs(a["climb"]) < 0.25 * a["speed_part"] and a["cancelled"] > 0.75  # whole loops cancel; the loops cut short leave a little
    assert a["body_ratio"] == pytest.approx(a["speed_ratio"], rel=1e-6)  # the body's turning goes with the speed
    assert a["toward"]["pull"] == pytest.approx(0.0, abs=1e-9) and a["away"]["pull"] == pytest.approx(0.0, abs=1e-9)  # its pull keeps its place


def test_a_cell_that_turns_clockwise_is_mirrored() -> None:
    cfg = CFG.but(rotation_noise_sd=0.0, sensor_noise_sd=0.0)
    starts = sample_starts(cfg, "cave", 3, 16)
    form = {**phase.B9_FORMS[phase.CIRCLING], "alpha": -0.5}
    r = phase.run_one(cfg, starts, {"b9": form, "alpha": -0.5})
    assert all(b >= 0.0 for b in r["all"]["sectors"]["body"]) and r["all"]["toward"]["path"] > 0.0


def test_the_quick_run_writes_its_tables(tmp_path) -> None:
    summary = phase.main(["--quick", "--out", str(tmp_path)])
    assert {p.name for p in tmp_path.iterdir()} >= {"sectors.csv", "summary.json", "manifest.json"}
    assert set(summary["result"]) == set(phase.WORLDS) and [q["number"] for q in summary["predictions"]] == [1, 2, 3, 4, 5]
    for w in phase.WORLDS:
        assert phase.CIRCLING in summary["result"][w]
