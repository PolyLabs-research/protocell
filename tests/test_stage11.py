"""Stage 11 (experiments/stage11.py; docs/prereg/stage11.md): both systems grown from nothing, at the smoke test's sizes."""

from __future__ import annotations

import csv
import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage8, stage10b, stage11


def test_the_schedule_is_the_plans() -> None:
    s = stage11.schedule(False)
    assert (s["fade"], s["tighten"], s["ease"], s["generations"], s["pilot"]) == (50, 50, 100, 1200, 400)
    assert s["champion_from"] == 201 and s["keep_at"] == (400, 800)
    assert stage11.SEEDS == {"grown": (11011, 11012, 11013, 11014, 11015), "one": (11021, 11022, 11023, 11024, 11025),
                             "master": (11031, 11032, 11033, 11034, 11035)}
    cma = stage11.cma_for(False, 1200)
    assert (cma.population, cma.train_starts, cma.sigma0, cma.validation_seed) == (96, 8, 0.05, stage10b.VALIDATION_SEED)
    assert cma.sigma0 == stage8.cma_for(False).sigma0


def test_the_worlds_by_generation() -> None:
    first, last_path = stage11.world_for("grown", False, 1), stage11.world_for("grown", False, 100)
    assert not isinstance(first, list) and first.damage_rate == 0.0 and first.overflow_harm == 0.0  # the path: no harm
    assert first.shade_floor < last_path.shade_floor == 1.0 and last_path.eta < first.eta  # shading fades, then the gain falls
    eased = stage11.world_for("grown", False, 101)
    assert [w.damage_rate for w in eased] == [0.0] * 4 and len(eased) == 4  # the four worlds, the harm not yet in
    half = stage11.world_for("grown", False, 151)
    full = stage11.world_for("grown", False, 201)
    for h, f, w in zip(half, full, stage11.TRAINED):
        ref = stage10b.world(w, "grown")
        assert f.damage_rate == ref.damage_rate and f.overflow_harm == ref.overflow_harm and f.as_dict() == ref.as_dict()
        assert np.isclose(h.damage_rate, 0.5 * ref.damage_rate) and np.isclose(h.overflow_harm, 0.5 * ref.overflow_harm)
    assert stage11.world_for("grown", False, 1200)[0].as_dict() == stage10b.world("home", "grown").as_dict()


def _validation_rows(path):
    with (path / "validation.csv").open() as f:
        return [r for r in csv.DictReader(f)]


def test_a_pilot_carried_on_is_the_same_run(tmp_path) -> None:
    whole, split = tmp_path / "whole", tmp_path / "split"
    stage11.run_phase("run", "grown", 1, whole, 1, True)
    stage11.run_phase("pilot", "grown", 1, split, 1, True)
    pilot = split / "pilot" / "grown-11011"
    assert (pilot / "champion.json").exists() and stage11.pilot_outcome(split, True)["runs"]["grown"]["champion_generation"] >= 4
    stage11.run_phase("run", "grown", 1, split, 1, True)
    run = split / "run" / "grown-11011"
    assert json.loads((run / "carried-on.json").read_text())["generation"] == stage11.schedule(True)["pilot"]
    a, b = json.loads((whole / "run" / "grown-11011" / "champion.json").read_text()), json.loads((run / "champion.json").read_text())
    assert a["genome"] == b["genome"] and a["validation_fitness"] == b["validation_fitness"]
    assert _validation_rows(whole / "run" / "grown-11011") == _validation_rows(run)
    assert json.loads((run / "champion-at-4.json").read_text())["genome"] == json.loads((pilot / "champion.json").read_text())["genome"]


def test_run_names_and_the_pilots_wirings() -> None:
    assert stage11.run_name("pilot:grown:1") == "pilot/grown-11011" and stage11.run_name("run:master:5") == "run/master-11035"
    for bad in (lambda: stage11.run_phase("pilot", "one", 1, None, 1, True), lambda: stage11.seed_for("bolted", 1)):
        try:
            bad()
        except SystemExit:
            continue
        raise AssertionError("expected a refusal")
