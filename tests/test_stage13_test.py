"""Stage 13's test (experiments/stage13_test.py; docs/prereg/stage13.md §5-§7), at the smoke test's sizes, against stage
10b's test and stage 10e made at the same sizes."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage10e, stage13, stage13_test
from experiments import stage10b_test as test
from protocell import cell, keeper
from tests.test_stage10b_test import fake_runs


def fake_stage13(root, rng=np.random.default_rng(13)) -> None:
    """Five champions an arm where stage 13's runs leave theirs: the generalist set in the wiring, the master's genes and
    the readout drawn at random (so that the layer is heard)."""
    for wiring in stage13.WIRINGS:
        cfg = stage10b.world("home", wiring, True)
        mode = "k-" + wiring
        lo, hi = cell.genome_ranges(cfg, mode)
        lay = keeper.layout(cfg, mode)
        for r in range(1, 6):
            g = keeper.embed(cfg, mode, stage10b.reference_genome())
            for name in ("keeper", "readout"):
                g[lay.blocks[name]] = rng.uniform(lo[lay.blocks[name]], hi[lay.blocks[name]])
            out = root / stage13.run_dir(wiring, r)
            out.mkdir(parents=True)
            (out / "champion.json").write_text(json.dumps({"genome": g.tolist()}))


def test_stage_13s_test_runs_end_to_end(tmp_path) -> None:
    fake_runs(tmp_path)
    base_10b, base_10e = tmp_path / "test", tmp_path / "test10e"
    test.run_parts(("bars", "cells"), base_10b, 1, True, ["master"], False, split=True)
    stage10e.run_parts(("bars", "cells"), base_10e, 1, True, ["master"], runs_root=tmp_path)
    fake_stage13(tmp_path / "s13")
    out = tmp_path / "s13" / "test"
    parts = stage13_test.run_parts(stage13_test.PARTS, out, 1, True, runs_root=tmp_path / "s13")
    assert set(parts["readings"]) == set(test.TRAINED) and set(parts["readings"]["home"]) == set(stage13.WIRINGS)
    crit = parts["readings"]["home"]["master-critical"]
    assert "swap" in crit and len(crit["swap"]) == 5 and all(g is not None for g in crit["layer_g"])
    assert all(g is None for g in parts["readings"]["home"][keeper.NOISY]["layer_g"])  # noise has no links of its own
    s = stage13_test.read(out, True, base_10b, base_10e)  # also checks sitting still against stage 10b's and 10e's
    for side in ("trained", "held"):
        v = s[side]
        assert v["medians"]["master"].startswith("master 1015") and all(v["medians"][w] for w in stage13.WIRINGS)
        assert {"vs A0", "vs ordered", "vs over-driven", "holds"} <= set(v["C1"]) and {"vs A0", "vs critical", "holds"} <= set(v["C2"])
    assert [p["number"] for p in s["predictions"]] == list(range(1, 7))
    assert len(s["readings"]["master-critical"]["swap_keeps"]) == 5
