"""Which part of a champion does it (experiments/stage18_parts.py; docs/prereg/stage18.md §14, §15)."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage18, stage18_parts as parts
from protocell import keeper


def fake_runs(root) -> None:
    """Champions where stage 18's runs leave theirs, each the cell its arm began as, moved a little."""
    cfg, near = stage18.world("home", True), lambda g, k: np.asarray(g) + 0.02 * np.random.default_rng(k).standard_normal(len(g))
    cells = [{"arm": a, "seed": stage18.seed_for(a, 1), "genome": near(stage18.start_genome(cfg, a), k).tolist()} for k, a in enumerate(("eaters-bolted", "eaters-grown"))]
    (root / stage18.PREY_FILE).write_text(json.dumps({"cells": cells}))
    for k, arm in enumerate(stage18.ARMS):
        d = root / stage18.run_dir(arm, 11)
        d.mkdir(parents=True)
        (d / "champion.json").write_text(json.dumps({"validation_fitness": 0.3, "generation": 9, "genome": near(stage18.start_genome(cfg, arm, 11, root), 10 + k).tolist()}))
    stage18.choose_predator(root)


def test_the_parts_are_swapped_whole(tmp_path) -> None:
    fake_runs(tmp_path)
    cfg = stage18.world("home", True)
    lay = keeper.layout(cfg, parts.MODE)
    swimmer, keep = lay.blocks["seeker"], lay.blocks["forager"]
    assert lay.length == len(range(lay.length)[swimmer]) + len(range(lay.length)[keep])  # there is no third part
    for side in ("eaters", "hunters"):
        c = parts.swapped(cfg, side, tmp_path)
        grown, bolted, began = c[parts.GROWN], c[parts.BOLTED], c[parts.BEGAN]
        assert np.array_equal(began, stage18.start_genome(cfg, f"{side}-grown", 11, tmp_path))
        assert np.array_equal(bolted[swimmer], stage10b.reference_genome()) and np.array_equal(began[swimmer], stage10b.reference_genome())  # neither may change it
        assert not np.array_equal(grown[swimmer], began[swimmer])
        for name, a, b in ((parts.ITS_SWIMMER, grown, began), (parts.ITS_KEEPER, began, grown), (parts.BOTH, grown, bolted)):
            assert np.array_equal(c[name][swimmer], a[swimmer]) and np.array_equal(c[name][keep], b[keep]), name


def test_both_sides_run_end_to_end(tmp_path) -> None:
    fake_runs(tmp_path)
    for side in ("eaters", "hunters"):
        told = parts.main(["--side", side, "--quick", "--runs", str(tmp_path), "--out", str(tmp_path / "out")])
        assert set(told["swap"]) == {parts.GROWN, parts.ITS_SWIMMER, parts.ITS_KEEPER, parts.BOLTED, parts.BOTH, parts.BEGAN}
        assert told["swap"][parts.BEGAN]["less_began"]["mean"] == 0.0
        assert (tmp_path / "out" / f"parts-{side}" / "manifest.json").exists() and (tmp_path / "out" / f"parts-{side}" / "per_pool.csv").exists()
        if side == "eaters":
            assert len(told["meets"]) == 4 and all(len(v) == 4 and v[parts.NO_HUNTER]["hunter_lived"] == -1.0 for v in told["meets"].values())
            assert len(told["swimmers"]) == 4 and "the finished swimmer" in told["swimmers"]
