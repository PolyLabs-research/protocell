"""Stage 13 (protocell/keeper.py's layered masters; experiments/stage13.py; docs/prereg/stage13.md)."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage8, stage10b, stage13
from protocell import cell, fast2, keeper
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import layer_draws, layer_key, simulate
from protocell.world import sample_starts

CFG = stage8.world("home", quick=True)
PER = CFG.n_wall + CFG.n_core


def test_the_layer_sits_at_its_gain_and_its_middle() -> None:
    for wiring, gain in keeper.LAYERED.items():
        w_in, w_rec, b, tau = keeper.layer(CFG.n_core, gain)
        assert w_in.shape == (keeper.LAYER, 2 * CFG.n_core) and w_rec.shape == (keeper.LAYER, keeper.LAYER)
        assert abs(np.linalg.eigvals(w_rec * 0.25).real.max() - gain) < 1e-9  # the loop gain at every neuron's middle
        assert np.allclose(w_in @ np.full(2 * CFG.n_core, 0.5) + w_rec @ np.full(keeper.LAYER, 0.5) + b, 0.0)  # at rest there
        assert tau[0] == 1.0 and abs(tau[-1] - 60.0) < 1e-9 and np.all(np.diff(tau) > 0)
        p = cell.decode(CFG, "k-" + wiring, np.zeros((1, keeper.layout(CFG, "k-" + wiring).length)))
        rows = slice(2 * PER, 2 * PER + keeper.LAYER)
        assert np.array_equal(p.W[0, rows, rows], w_rec) and np.array_equal(p.W[0, rows, CFG.n_wall:PER], w_in[:, :CFG.n_core])
        assert p.noise_at is None and not np.any(p.W[0, -keeper.KEEPER:, rows])  # the readout starts silent
    # the three gains share one draw: their layers differ only in scale
    a, b = keeper.layer(CFG.n_core, 0.5)[1], keeper.layer(CFG.n_core, 1.5)[1]
    assert np.allclose(a * 3.0, b)


def test_the_noise_neurons_follow_their_spec() -> None:
    spec = keeper.noise_spec()
    mode = "k-" + keeper.NOISY
    starts = sample_starts(CFG, "cave", 1, 7)
    genome = keeper.embed(CFG, mode, cell.random_genomes(CFG, "fourier1", 1, np.random.default_rng(2))[0])
    rows = slice(2 * PER, 2 * PER + keeper.LAYER)
    seen = []
    simulate(CFG.but(damage_rate=0.0), starts, {"controller": "network", "mode": mode, "genomes": genome[None]}, seed=3, cell_ids=[NOISE_CELL_ID],
             ticks=40_000, observe=lambda t, s: seen.append(s["controller"].output[0, rows].copy()))
    x = np.array(seen)
    sd = spec["c"] / np.sqrt(1 - spec["a"] ** 2)
    assert np.all(np.abs(x.mean(axis=0) - spec["mean"]) < 0.25 * sd + 0.005)
    assert np.all(np.abs(x.std(axis=0) / sd - 1.0) < 0.25)
    lag = np.array([np.corrcoef(x[1:, j], x[:-1, j])[0, 1] for j in range(keeper.LAYER)])
    assert np.all(np.abs(lag - spec["a"]) < 0.03)


def test_the_draws_are_the_compiled_lifes_bit_for_bit() -> None:
    keys = np.array([layer_key(3, 0, 5), layer_key(3, 1, 5), layer_key(4, 0, 9)], dtype=np.uint64)
    for tick in (0, 1, 7, 172_799):
        d = layer_draws(keys, tick, keeper.LAYER)
        for i, k in enumerate(keys):
            for j in (0, 5, keeper.LAYER - 1):
                assert d[i, j] == fast2._layer_xi(k, tick * keeper.LAYER + j)
    many = layer_draws(keys[:1], 0, 200_000)[0]
    assert abs(many.mean()) < 0.01 and abs(many.var() - 1.0) < 0.01 and many.min() >= -np.sqrt(3) and many.max() < np.sqrt(3)


def test_the_steps_are_the_plans() -> None:
    cfg = stage10b.world("home", "master-critical", True)
    sc = stage13.scales(cfg, "master-critical", 0.02)
    lay = keeper.layout(cfg, "k-master-critical")
    assert np.all(sc[lay.blocks["readout"]] == 1.0) and np.all(sc[lay.blocks["seeker"]] == 1.0) and np.all(sc[lay.blocks["seeker_b"]] == 1.0)
    assert np.allclose(sc[lay.blocks["keeper"]] * 0.02, stage10b.KEEPER_STEP)
    assert stage13.SEEDS["master-critical"] == (13021, 13022, 13023, 13024, 13025) and stage13.run_name("run:master-noise:1") == "run/master-noise-13041"


def test_the_calibration_reads_the_layer_in_operation(tmp_path) -> None:
    stage13.calibrate_part(tmp_path, True, settings=(6.0,), name="calibration-more.json")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["calibration-more.json"]  # its own name, not a world's (a bug, D120)
    out = stage13.calibrate_part(tmp_path, True, settings=(0.5, 2.5))
    assert set(out["settings"]) == {"0.5", "2.5"} and out["closest_to_1"] in (0.5, 2.5) and keeper.LAYERED["master-critical"] == 2.5
    assert all(v["readings"] > 0 and v["q25"] <= v["median"] <= v["q75"] for v in out["settings"].values())


def test_only_a_calibrated_layer_runs(monkeypatch) -> None:
    monkeypatch.setattr(stage13, "CALIBRATED", ("master-critical",))
    try:
        stage13.run_phase("master-overdriven", 1, None, 1, False)
    except SystemExit as e:
        assert "not calibrated" in str(e)
    else:
        raise AssertionError("an uncalibrated layer ran")


def test_the_spec_part_and_the_pilot_run_end_to_end(tmp_path) -> None:
    out = stage13.noise_spec_part(tmp_path, True)
    assert len(out["mean"]) == keeper.LAYER and all(abs(a) < 1 for a in out["a"])
    keeper.noise_spec(tmp_path / "noise.json")  # a spec the cells can take
    for wiring in stage13.PILOT:
        stage13.run_phase(wiring, 1, tmp_path, 1, True)
    s = stage13.pilot_outcome(tmp_path, True)
    assert set(s["runs"]) == set(stage13.PILOT)
    m = json.loads((tmp_path / "run" / "master-critical-13021" / "manifest.json").read_text())
    assert m["settings"]["layer_gain"] == keeper.LAYERED["master-critical"] == 2.5 and m["settings"]["wiring"] == "master-critical"
