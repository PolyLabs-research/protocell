"""Stage 11 (experiments/stage11.py; docs/prereg/stage11.md): both systems grown from nothing, at the smoke test's sizes."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage8, stage10b, stage11


def test_the_schedules_are_the_plans() -> None:
    early, lineage = stage11.schedule(False, "early"), stage11.schedule(False)
    assert (early["fade"], early["tighten"], early["ease"], early["pilot"]) == (50, 50, 100, 400)
    assert early["free_end"] == 100 and early["champion_from"] == 201 and early["keep_at"] == (400, 800)  # the plan's §4 (the first pilot)
    assert lineage["kind"] == "lineage" and lineage["generations"] == 1200 and lineage["path_end"] == 100
    assert lineage["free_end"] == 800 and lineage["champion_from"] == 901 and lineage["keep_at"] == ()  # amendment A1 (§11)
    assert stage11.SEEDS == {"grown": (11011, 11012, 11013, 11014, 11015), "one": (11021, 11022, 11023, 11024, 11025),
                             "master": (11031, 11032, 11033, 11034, 11035)}
    cma = stage11.cma_for(False, 1200)
    assert (cma.population, cma.train_starts, cma.sigma0, cma.validation_seed) == (96, 8, 0.05, stage10b.VALIDATION_SEED)
    assert cma.sigma0 == stage8.cma_for(False).sigma0


def test_the_worlds_by_generation() -> None:
    for kind in stage11.SCHEDULES:
        first, last_path = stage11.world_for("grown", False, 1, kind), stage11.world_for("grown", False, 100, kind)
        assert not isinstance(first, list) and first.damage_rate == 0.0 and first.overflow_harm == 0.0  # the path: no harm
        assert first.shade_floor < last_path.shade_floor == 1.0 and last_path.eta < first.eta  # shading fades, then the gain falls
        assert stage11.world_for("grown", False, 1200, kind)[0].as_dict() == stage10b.world("home", "grown").as_dict()
    assert [w.damage_rate for w in stage11.world_for("grown", False, 101, "early")] == [0.0] * 4
    half = stage11.world_for("grown", False, 151, "early")
    for kind, free in (("lineage", 800),):
        assert all(w.damage_rate == 0.0 and w.overflow_harm == 0.0 for g in (101, 500, free, free + 1) for w in stage11.world_for("grown", False, g, kind))
        assert [w.as_dict() for w in stage11.world_for("grown", False, free + 51, kind)] == [w.as_dict() for w in half]  # halfway, as the early one
        full = stage11.world_for("grown", False, free + 101, kind)
        for f, w in zip(full, stage11.TRAINED):
            assert f.as_dict() == stage10b.world(w, "grown").as_dict()
    for h, w in zip(half, stage11.TRAINED):
        ref = stage10b.world(w, "grown")
        assert np.isclose(h.damage_rate, 0.5 * ref.damage_rate) and np.isclose(h.overflow_harm, 0.5 * ref.overflow_harm)


def test_the_amended_pilot_runs_and_reads(tmp_path) -> None:
    for wiring in stage11.PILOT:
        stage11.run_phase("run", wiring, 1, tmp_path, 1, True)
    s = stage11.pilot_outcome(tmp_path, True, "run")
    assert set(s["runs"]) == set(stage11.PILOT) and (tmp_path / "run" / "pilot-summary.json").exists()
    for r in s["runs"].values():
        assert r["champion_generation"] >= stage11.schedule(True)["champion_from"] and set(r["champion_by_world"]) == set(stage11.TRAINED)
    m = json.loads((tmp_path / "run" / "grown-11011" / "manifest.json").read_text())
    assert m["settings"]["schedule"]["kind"] == "lineage" and "without harm to generation 800" in m["settings"]["world"]


def test_run_names_and_the_pilots_wirings() -> None:
    assert stage11.run_name("pilot:grown:1") == "pilot/grown-11011" and stage11.run_name("run:master:5") == "run/master-11035"
    for bad in (lambda: stage11.run_phase("pilot", "one", 1, None, 1, True), lambda: stage11.seed_for("bolted", 1),
                lambda: stage11.schedule(False, "late")):
        try:
            bad()
        except (SystemExit, ValueError):
            continue
        raise AssertionError("expected a refusal")
