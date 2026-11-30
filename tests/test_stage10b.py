"""Stage 10b's searches (docs/prereg/stage10b.md; experiments/stage10b.py), at the smoke test's sizes."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage8, stage10a, stage10b
from protocell import keeper


def test_the_harm_is_eased_in_and_then_full() -> None:
    assert [stage10b.harm_share(g, 100) for g in (1, 2, 51, 100, 101, 400)] == [0.0, 0.01, 0.5, 0.99, 1.0, 1.0]
    full = stage10a.harms(stage8.world("home"))["both"]
    none, half, whole = (stage10b.world("spot", "grown", share=s) for s in (0.0, 0.5, 1.0))
    assert none.overflow_harm == 0.0 and none.damage_rate == 0.0 and none.damage_threshold == full["damage_threshold"]
    assert half.overflow_harm == 0.5 * full["overflow_harm"] and half.damage_rate == 0.5 * full["damage_rate"]
    assert whole == stage10a.world("spot", "both")  # the full harm is stage 10a's world
    assert stage10b.world("home", "bolted").seeker == tuple(stage10b.reference_genome().tolist()) and whole.seeker is None


def test_every_run_has_a_seed_of_its_own() -> None:
    seeds = [s for by in stage10b.SEEDS.values() for ss in by.values() for s in ss]
    assert len(seeds) == len(set(seeds)) == 2 + 5 * len(keeper.WIRINGS)
    assert set(stage10b.SEEDS["run"]) == set(keeper.WIRINGS)


def test_the_step_probe_runs(tmp_path) -> None:
    s = stage10b.step_phase(tmp_path, 1, True)
    assert s["first_step"] in stage10b.STEPS and set(s["kept"]) == {"0.005", "0.01"} and 0.0 < s["own_fitness"] < 1.0
    assert (tmp_path / "step" / "manifest.json").exists() and stage10b.first_step(tmp_path, False) == s["first_step"]


@pytest.mark.parametrize("wiring", ("grown", "bolted", "master"))
def test_a_run_starts_from_the_generalist_and_finishes(tmp_path, wiring: str) -> None:
    out = stage10b.run_phase("pilot" if wiring == "grown" else "run", wiring, 1, tmp_path, 1, True, None)
    assert (out / "manifest.json").exists() and (out / "generations.csv").exists()
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["settings"]["wiring"] == wiring and "seeker" not in manifest["settings"]
    assert manifest["settings"]["genome_length"] == keeper.layout(stage10b.world("home", wiring, True), "k-" + wiring).length
    rows = stage10b.status(tmp_path)
    mine = [r for r in rows if r["wiring"] == wiring and r["done"]]
    assert len(mine) == 1 and mine[0]["generation"] == 3
    assert np.load(out / "mean.npy").reshape(-1).shape == (manifest["settings"]["genome_length"],)


def test_the_pilots_reading(tmp_path) -> None:
    for wiring in ("grown", "apart"):
        stage10b.run_phase("pilot", wiring, 1, tmp_path, 1, True, None)
    s = stage10b.pilot_outcome(tmp_path, 1, True)
    assert set(s["runs"]) == {"grown", "apart"} and set(s["reference"]) == {*stage8.TRAINED, "all"}
    for r in s["runs"].values():
        assert set(r["champion_by_world"]) == set(stage8.TRAINED)
        assert abs(r["less_reference"] - (r["champion"]["fitness"] - s["reference"]["all"]["fitness"])) < 1e-12
        assert abs(r["champion"]["fitness"] - sum(v["fitness"] for v in r["champion_by_world"].values()) / 4) < 1e-12  # equal starts a world
    assert (tmp_path / "pilot" / "summary.json").exists()
