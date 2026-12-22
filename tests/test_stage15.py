"""Stage 15 (protocell/keeper.py's valve wirings; experiments/stage15.py; docs/prereg/stage15.md)."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage15
from protocell import cell, keeper
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import simulate
from protocell.world import sample_starts


def test_the_seeds_and_the_steps_are_the_plans() -> None:
    assert stage15.WIRINGS == ("valve-bolted", "valve-grown")
    assert stage15.SEEDS == {"valve-bolted": (15011, 15012, 15013, 15014, 15015), "valve-grown": (15021, 15022, 15023, 15024, 15025)}
    assert stage15.run_name("run:valve-grown:3") == "run/valve-grown-15023" and stage15.run_name("run:valve-bolted:1") == "run/valve-bolted-15011"
    bolted, grown = (stage10b.world("home", w, True) for w in stage15.WIRINGS)
    assert cell.genome_length(bolted, "k-valve-bolted") == 32 and cell.genome_length(grown, "k-valve-grown") == 167
    sc = stage15.scales(bolted, "valve-bolted", 0.02)
    assert sc.shape == (32,) and np.allclose(sc * 0.02, stage10b.KEEPER_STEP)  # the keeper's first step, 0.3 of range
    sc = stage15.scales(grown, "valve-grown", 0.02)
    lay = keeper.layout(grown, "k-valve-grown")
    assert np.all(sc[lay.blocks["seeker"]] == 1.0) and np.allclose(sc[lay.blocks["keeper"]] * 0.02, stage10b.KEEPER_STEP)
    assert bolted.seeker is not None and grown.seeker is None  # only the bolted arm holds its seeker fixed


def test_every_run_starts_as_the_reference_generalist() -> None:
    """The searches' starting cell, in each arm, lives the reference generalist's life under both harms."""
    ref = stage10b.reference_genome()
    cfg = stage10b.world("home", "valve-grown", True)
    starts = sample_starts(cfg, "cave", 3, 5)
    ids = [NOISE_CELL_ID] * 3
    plain = simulate(cfg, starts, {"controller": "network", "mode": "fourier1", "genomes": np.repeat(ref[None], 3, axis=0)}, seed=6, cell_ids=ids)
    for wiring in stage15.WIRINGS:
        c = stage10b.world("home", wiring, True)
        g = keeper.embed(c, "k-" + wiring, ref)
        r = simulate(c, starts, {"controller": "network", "mode": "k-" + wiring, "genomes": np.repeat(g[None], 3, axis=0)}, seed=6, cell_ids=ids)
        assert np.array_equal(r.fitness, plain.fitness) and np.array_equal(r.death_cause, plain.death_cause)


def test_the_pilot_runs_end_to_end(tmp_path) -> None:
    for wiring in stage15.WIRINGS:
        stage15.run_phase(wiring, 1, tmp_path, 1, True)
    s = stage15.pilot_outcome(tmp_path, True)
    assert set(s["runs"]) == set(stage15.WIRINGS) and isinstance(s["both_work"], bool)
    assert json.loads((tmp_path / "run" / "pilot-summary.json").read_text())["runs"]["valve-bolted"]["seed"] == 15011
    for wiring, seed in (("valve-bolted", 15011), ("valve-grown", 15021)):
        m = json.loads((tmp_path / "run" / f"{wiring}-{seed}" / "manifest.json").read_text())
        assert m["settings"]["wiring"] == wiring and m["settings"]["seeker_fixed"] == (wiring == "valve-bolted")
        assert m["settings"]["genome_length"] == (32 if wiring == "valve-bolted" else 167) and m["settings"]["keeper_step"] == stage10b.KEEPER_STEP
        champ = json.loads((tmp_path / "run" / f"{wiring}-{seed}" / "champion.json").read_text())
        assert len(champ["genome"]) == m["settings"]["genome_length"]
    rows = stage15.status(tmp_path)
    assert [r["done"] for r in rows] == [True, False, False, False, False, True, False, False, False, False]


def test_a_cut_run_is_read_from_its_checkpoint(tmp_path) -> None:
    """A run with only its checkpoint (its pod's deadline cut it) gives the record its finished files would."""
    stage15.run_phase("valve-bolted", 1, tmp_path, 1, True)
    out = tmp_path / stage15.run_dir("valve-bolted", 1)
    whole = stage15.pilot_outcome(tmp_path, True)["runs"]["valve-bolted"]
    assert whole["complete"] and whole["champion_by_world"] and set(whole["champion_by_world"]) == set(stage15.TRAINED)
    for name in ("champion.json", "champion.npy", "generations.csv", "validation.csv", "validation_worlds.csv", "manifest.json"):
        (out / name).unlink()
    s = stage15.pilot_outcome(tmp_path, True)
    cut = s["runs"]["valve-bolted"]
    assert not cut["complete"] and not s["both_complete"] and cut["generations"] == whole["generations"]
    assert cut["champion_generation"] == whole["champion_generation"] and cut["works"] == whole["works"]
    for w in stage15.TRAINED:
        assert abs(cut["champion_by_world"][w]["fitness"] - whole["champion_by_world"][w]["fitness"]) < 1e-11
        assert cut["champion_by_world"][w]["survival"] == whole["champion_by_world"][w]["survival"]
    assert abs(cut["champion"]["fitness"] - whole["champion"]["fitness"]) < 1e-11 and abs(cut["seconds"] - whole["seconds"]) < 0.01
    (out / "checkpoint.npz").unlink()
    assert stage15.pilot_outcome(tmp_path, True)["runs"] == {}  # nothing there: no record
