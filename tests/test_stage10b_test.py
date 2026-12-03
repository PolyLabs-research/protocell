"""Stage 10b's test (experiments/stage10b_test.py; docs/prereg/stage10b.md §5, §7, §16), at the smoke test's sizes."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage10b_test as test
from protocell import cell, keeper
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import simulate
from protocell.world import sample_starts


def fake_runs(root, rng=np.random.default_rng(1)) -> None:
    """Five champions a wiring where the thirty runs leave theirs: the reference set in the wiring, its keeper's genes
    and links drawn at random (so that something crosses)."""
    for wiring in keeper.WIRINGS:
        cfg = stage10b.world("home", wiring, True)
        lo, hi = cell.genome_ranges(cfg, "k-" + wiring)
        start = stage10b.start_genome(cfg, wiring, "plain")
        lay = keeper.layout(cfg, "k-" + wiring)
        for seed in stage10b.SEEDS["run"][wiring]:
            g = start.copy()
            for name, sl in lay.blocks.items():
                if name not in ("seeker", "seeker_b"):
                    g[sl] = rng.uniform(lo[sl], hi[sl])
            out = root / "run" / stage10b.run_dir("run", wiring, seed, stage10b.RUN_VARIANT)
            out.mkdir(parents=True)
            (out / "champion.json").write_text(json.dumps({"genome": g.tolist()}))


def test_the_test_runs_end_to_end(tmp_path) -> None:
    fake_runs(tmp_path)
    out = tmp_path / "test"
    parts = test.run_parts(test.PARTS, out, 1, True, keeper.WIRINGS, False, split=True)  # the pod's way: every part, split by world and wiring
    bars, rd = parts["bars"], parts["readings"]
    assert set(bars) == set(test.TRAINED) and all(bars[w]["body_bar"] in ("B11", "B14") and bars[w]["light_bar"] in ("B10", "B13") for w in bars)
    assert all({"B10", "B11", "B13", "B14", "still", "reference"} <= set(bars[w]) for w in bars)
    for w in test.TRAINED:
        assert set(rd[w]) == set(keeper.WIRINGS)
        g = rd[w]["grown"]
        assert {"whole", "links cut", "senses held", "switch", "told hungry", "told full, hurt", "seeker alone"} <= set(g)
        assert "switch" not in rd[w]["apart"] and len(rd[w]["master"]["seeker alone"][0]) == 2 and len(rd[w]["bolted"]["seeker alone"][0]) == 1
        assert rd[w]["apart"]["told hungry"] == rd[w]["apart"]["whole"]  # nothing heard: telling the keeper changes nothing
        assert rd[w]["bolted"]["seeker alone"][0][0] == rd[w]["bolted"]["reference alone"]  # the bolted seeker is the reference
    s = test.read(out, True)  # also checks sitting still against the bars' and the readings' whole lives against the cells'
    assert [p["number"] for p in s["predictions"]] == list(range(1, 9)) and set(s["T"]) == {"grown vs bolted", "grown vs wire", "grown vs master", "holds"}
    assert len(s["pairs"]) == 15 and all(s["wirings"][w]["median"] for w in keeper.WIRINGS)


def test_a_cell_unaltered_is_the_network() -> None:
    cfg = stage10b.world("home", "grown", True)
    lo, hi = cell.genome_ranges(cfg, "k-grown")
    g = np.random.default_rng(2).uniform(lo, hi)
    starts = sample_starts(cfg, "cave", 3, 5)
    genomes = np.repeat(g[None], 3, axis=0)
    params = cell.decode(cfg, "k-grown", genomes)
    a = simulate(cfg, starts, {"controller": "network", "mode": "k-grown", "genomes": genomes}, seed=5, cell_ids=[NOISE_CELL_ID] * 3, record=True)
    b = simulate(cfg, starts, {"controller": "made", "make": lambda c, p: test.Altered(c, params, test.heard_neurons(cfg, "grown"))}, seed=5,
                 cell_ids=[NOISE_CELL_ID] * 3, record=True)
    assert a.run_hash() == b.run_hash()
    same = np.full((3, 0), 2.0)  # no neuron heard, so no levels
    c = simulate(cfg, starts, {"controller": "made", "make": lambda c, p: test.Altered(c, params, [], switch=(same, same, same))}, seed=5,
                 cell_ids=[NOISE_CELL_ID] * 3, record=True)
    assert np.allclose(c.fitness, a.fitness, atol=1e-9)  # no neuron heard: the switch changes nothing


def test_the_levels_come_from_the_histogram() -> None:
    cfg = stage10b.world("home", "grown", True)
    day = test.Day(cfg, 1, [0])
    for v, k in ((0.1, 6), (0.7, 4)):
        day.hist[0, 0, int(v * test.BINS)] += k
    median, low, high = day.levels()
    assert abs(median[0, 0] - 0.1005) < 1e-9 and abs(low[0, 0] - 0.1005) < 1e-9 and abs(high[0, 0] - 0.7005) < 1e-9


def test_cutting_the_links_leaves_each_system_whole() -> None:
    for wiring in ("wire", "grown", "one"):
        cfg = stage10b.world("home", wiring, True)
        lo, hi = cell.genome_ranges(cfg, "k-" + wiring)
        g = np.random.default_rng(3).uniform(lo, hi)
        a, b = cell.decode(cfg, "k-" + wiring, g[None]), cell.decode(cfg, "k-" + wiring, test.cut_links(cfg, wiring, g)[None])
        crossing = keeper.free_links(cfg, "k-" + wiring)
        assert not np.any(b.W[0][crossing]) and np.array_equal(a.W[0][~crossing], b.W[0][~crossing]) and np.array_equal(a.body, b.body)


def test_splitting_the_jobs_changes_no_life(tmp_path) -> None:
    fake_runs(tmp_path)
    whole, split = tmp_path / "whole", tmp_path / "split"
    test.run_part("cells", whole, 1, True, ["wire", "master"], True)
    test.run_part("cells", split, 1, True, ["wire", "master"], True, split=True)
    assert (whole / "cells" / "per_start.csv").read_text() == (split / "cells" / "per_start.csv").read_text()


def fake_rich(root, rng=np.random.default_rng(4)) -> None:
    """Five champions of each richer master, drawn as fake_runs draws them, where stage 10c's runs leave theirs."""
    for wiring in keeper.RICHER:
        cfg = stage10b.world("home", wiring, True)
        lo, hi = cell.genome_ranges(cfg, "k-" + wiring)
        start = stage10b.start_genome(cfg, wiring, "plain")
        lay = keeper.layout(cfg, "k-" + wiring)
        for seed in stage10b.SEEDS["rich"][wiring]:
            g = start.copy()
            for name, sl in lay.blocks.items():
                if name not in ("seeker", "seeker_b"):
                    g[sl] = rng.uniform(lo[sl], hi[sl])
            out = root / "rich" / stage10b.run_dir("rich", wiring, seed, stage10b.RUN_VARIANT)
            out.mkdir(parents=True)
            (out / "champion.json").write_text(json.dumps({"genome": g.tolist()}))


def test_stage_10c_runs_beside_stage_10b(tmp_path) -> None:
    fake_runs(tmp_path)
    fake_rich(tmp_path)
    out = tmp_path / "test"
    test.run_parts(("bars", "cells"), out, 1, True, ["master"], True, split=True)
    rich = test.run_parts(("cells", "readings"), test.rich_root(out), 1, True, list(keeper.RICHER), False, split=True)
    for w in test.TRAINED:
        assert set(rich["readings"][w]) == set(keeper.RICHER)
        assert {"links cut", "switch", "senses held", "told hungry"} <= set(rich["readings"][w]["mastershapes"])
    s = test.read_rich(out, True)  # also checks sitting still against stage 10b's
    assert [p["number"] for p in s["predictions"]] == [1, 2, 3, 4] and set(s["wirings"]) == {"master", "masterhears", "mastershapes"}
    assert len(s["hearing_worth"]) == 5 and {"less", "low", "high", "beats"} <= set(s["R1"])


def fake_small(root, rng=np.random.default_rng(6)) -> None:
    """Five champions of stage 10d's masterhears where its runs leave theirs."""
    cfg = stage10b.world("home", "masterhears", True)
    lo, hi = cell.genome_ranges(cfg, "k-masterhears")
    start = stage10b.start_genome(cfg, "masterhears", "hearsmall")
    lay = keeper.layout(cfg, "k-masterhears")
    for seed in stage10b.SEEDS["rich"]["masterhears"]:
        g = start.copy()
        for name, sl in lay.blocks.items():
            if name not in ("seeker", "seeker_b"):
                g[sl] = rng.uniform(lo[sl], hi[sl])
        out = root / "rich" / stage10b.run_dir("rich", "masterhears", seed, "hearsmall")
        out.mkdir(parents=True)
        (out / "champion.json").write_text(json.dumps({"genome": g.tolist()}))


def test_stage_10d_runs_beside_stages_10b_and_10c(tmp_path) -> None:
    fake_runs(tmp_path)
    fake_rich(tmp_path)
    fake_small(tmp_path)
    out = tmp_path / "test"
    test.run_parts(("bars", "cells"), out, 1, True, ["master"], True, split=True)
    test.run_parts(("cells",), test.rich_root(out), 1, True, ["masterhears"], False, split=True)
    small = test.run_parts(("cells", "readings"), test.small_root(out), 1, True, [test.SMALL_WIRING], False, split=True)
    assert set(small["readings"]["home"]) == {test.SMALL_WIRING} and "links cut" in small["readings"]["home"][test.SMALL_WIRING]
    s = test.read_small(out, True)
    assert [p["number"] for p in s["predictions"]] == [1, 2, 3, 4] and set(s["wirings"]) == {"master", "masterhears", test.SMALL_WIRING}
    assert s["wirings"][test.SMALL_WIRING]["cells"][0].startswith("masterhears_small ") and set(s["H2"]["losses"]) == {
        "told hungry", "told full", "told hungry, hurt", "told full, hurt", "senses held"}
