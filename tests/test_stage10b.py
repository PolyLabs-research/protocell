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
    seeds = [s for phase, by in stage10b.SEEDS.items() if phase != "pilot2" for ss in by.values() for s in ss]
    assert len(seeds) == len(set(seeds)) == 2 + 5 * len(keeper.WIRINGS) + 5 * len(keeper.RICHER)
    assert stage10b.SEEDS["pilot2"]["grown"] == stage10b.SEEDS["pilot"]["grown"]  # the second pilot pairs with the first grown run
    assert set(stage10b.SEEDS["run"]) == set(keeper.WIRINGS)


def test_the_step_probe_runs(tmp_path) -> None:
    s = stage10b.step_phase(tmp_path, 1, True)
    assert s["first_step"] in stage10b.STEPS and set(s["kept"]) == {"0.005", "0.01"} and 0.0 < s["own_fitness"] < 1.0
    assert (tmp_path / "step" / "manifest.json").exists() and stage10b.first_step(tmp_path, False) == s["first_step"]


@pytest.mark.parametrize("wiring", ("grown", "bolted", "master"))
def test_a_run_starts_from_the_generalist_and_finishes(tmp_path, wiring: str) -> None:
    phase = "pilot" if wiring == "grown" else "run"
    out = stage10b.run_phase(phase, wiring, 1, tmp_path, 1, True, None, variant="plain" if phase == "pilot" else stage10b.RUN_VARIANT)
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


def test_the_second_pilots_starts_and_steps() -> None:
    from protocell import cell
    from protocell.evolve import NOISE_CELL_ID
    from protocell.sim import simulate, sigmoid
    from protocell.world import sample_starts
    cfg = stage10b.world("home", "grown", quick=True)
    plain, sensing = stage10b.start_genome(cfg, "grown", "plain"), stage10b.start_genome(cfg, "grown", "both")
    assert np.array_equal(plain, keeper.embed(cfg, "k-grown", stage10b.reference_genome()))
    assert np.array_equal(sensing, stage10b.start_genome(cfg, "grown", "senses")) and not np.array_equal(plain, sensing)
    lo, hi = cell.genome_ranges(cfg, "k-grown")
    assert np.all(sensing >= lo) and np.all(sensing <= hi)
    p = cell.decode(cfg, "k-grown", sensing[None])
    at = p.bias.shape[1] - keeper.KEEPER
    out = lambda e, d: sigmoid(p.bias[0, at:] + p.body[0, at:, 0] * e + p.body[0, at:, 1] * d)  # noqa: E731
    assert np.all(out(0.5, 0.0) < 0.1) and out(0.5, 0.6)[:2].min() > 0.5 and out(1.0, 0.0)[2:].min() >= 0.5  # off when well; on when hurt; on when full
    starts = sample_starts(cfg, "cave", 2, 4)
    life = lambda mode, g: simulate(cfg, starts, {"controller": "network", "mode": mode, "genomes": np.repeat(g[None], 2, axis=0)}, seed=4,  # noqa: E731
                                    cell_ids=[NOISE_CELL_ID] * 2, ticks=3000, record=True).run_hash()
    assert life("k-grown", sensing) == life("fourier1", stage10b.reference_genome())  # sensing, and still the generalist bit for bit
    assert stage10b.step_scales(cfg, "grown", "plain", 0.02) is None and stage10b.step_scales(cfg, "grown", "senses", 0.02) is None
    scales = stage10b.step_scales(cfg, "grown", "both", 0.02)
    lay = keeper.layout(cfg, "k-grown")
    assert np.all(scales[lay.blocks["seeker"]] == 1.0) and np.allclose(scales[lay.blocks["seeker"].stop:], 15.0)
    m = keeper.layout(stage10b.world("home", "master", quick=True), "k-master")
    ms = stage10b.step_scales(stage10b.world("home", "master", quick=True), "master", "steps", 0.02)
    assert np.all(ms[m.blocks["seeker_b"]] == 1.0) and np.allclose(ms[m.blocks["keeper"]], 15.0)
    assert stage10b.run_name("pilot2:grown:1:both") == "pilot2/grown-both-10001" and stage10b.run_name("pilot:grown:1") == "pilot/grown-10001"


def test_a_second_pilot_run_finishes(tmp_path) -> None:
    out = stage10b.run_phase("pilot2", "grown", 1, tmp_path, 1, True, None, variant="both")
    assert out.name == "grown-both-10001" and (out / "champion.json").exists()
    m = json.loads((out / "manifest.json").read_text())["settings"]
    assert m["variant"] == "both" and m["keeper_step"] == 0.3 and len(m["senses"]) == 4
    rows = [r for r in stage10b.status(tmp_path) if r["phase"] == "pilot2"]
    assert {r["variant"] for r in rows} == {"steps", "senses", "both"} and [r["done"] for r in rows if r["variant"] == "both"] == [True]


@pytest.mark.parametrize("wiring", keeper.WIRINGS)
def test_each_wiring_runs_with_the_thirty_runs_steps(tmp_path, wiring: str) -> None:
    out = stage10b.run_phase("run", wiring, 1, tmp_path, 1, True, None, variant=stage10b.RUN_VARIANT)
    assert out.name == f"{wiring}-steps-{stage10b.SEEDS['run'][wiring][0]}" and (out / "champion.json").exists()
    assert stage10b.run_name(f"run:{wiring}:1:steps") == f"run/{out.name}"
    m = json.loads((out / "manifest.json").read_text())["settings"]
    assert m["variant"] == "steps" and m["keeper_step"] == 0.3 and m["senses"] is None
    mine = [r for r in stage10b.status(tmp_path) if r["phase"] == "run" and r["wiring"] == wiring]
    assert len(mine) == 5 and [r["done"] for r in mine] == [True, False, False, False, False]


@pytest.mark.parametrize("wiring", keeper.RICHER)
def test_each_richer_master_runs(tmp_path, wiring: str) -> None:
    out = stage10b.run_phase("rich", wiring, 1, tmp_path, 1, True, None, variant=stage10b.RUN_VARIANT)
    assert out.name == f"{wiring}-steps-{stage10b.SEEDS['rich'][wiring][0]}" and (out / "champion.json").exists()
    assert stage10b.run_name(f"rich:{wiring}:1:steps") == f"rich/{out.name}"
    m = json.loads((out / "manifest.json").read_text())["settings"]
    assert m["wiring"] == wiring and m["genome_length"] == keeper.layout(stage10b.world("home", wiring, True), "k-" + wiring).length


def test_stage_10d_starts_hearing_small(tmp_path) -> None:
    cfg = stage10b.world("home", "masterhears", True)
    lay = keeper.layout(cfg, "k-masterhears")
    small, large = stage10b.step_scales(cfg, "masterhears", "hearsmall", 0.02), stage10b.step_scales(cfg, "masterhears", "steps", 0.02)
    assert np.all(small[lay.blocks["hear"]] == 1.0) and np.allclose(large[lay.blocks["hear"]], 15.0)
    others = np.ones(lay.length, dtype=bool)
    others[lay.blocks["hear"]] = False
    assert np.array_equal(small[others], large[others])  # the one change
    assert np.array_equal(stage10b.start_genome(cfg, "masterhears", "hearsmall"), stage10b.start_genome(cfg, "masterhears", "steps"))
    with pytest.raises(ValueError):
        stage10b.start_genome(stage10b.world("home", "grown", True), "grown", "hearsmall")
    out = stage10b.run_phase("rich", "masterhears", 1, tmp_path, 1, True, None, variant="hearsmall")
    assert out.name == "masterhears-hearsmall-10161" and (out / "champion.json").exists()
    assert stage10b.run_name("rich:masterhears:1:hearsmall") == "rich/masterhears-hearsmall-10161"
    rows = [r for r in stage10b.status(tmp_path) if r["phase"] == "rich" and r["wiring"] == "masterhears"]
    assert {r["variant"] for r in rows} == {"steps", "hearsmall"} and sum(r["done"] for r in rows) == 1
