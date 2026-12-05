"""Stage 11's test (experiments/stage11_test.py; docs/prereg/stage11.md §6-§8), at the smoke test's sizes, against stage
10b's test and stage 10e made at the same sizes."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage10e, stage11, stage11_test
from experiments import stage10b_test as test
from protocell import cell
from tests.test_stage10b_test import fake_runs


def fake_stage11(root, rng=np.random.default_rng(11)) -> None:
    """Five champions a wiring where stage 11's runs leave theirs: random genomes, as the runs start."""
    for wiring in stage11.WIRINGS:
        cfg = stage10b.world("home", wiring, True)
        lo, hi = cell.genome_ranges(cfg, stage10b.mode_of(wiring))
        for seed in stage11.SEEDS[wiring]:
            out = root / "run" / f"{wiring}-{seed}"
            out.mkdir(parents=True)
            (out / "champion.json").write_text(json.dumps({"genome": rng.uniform(lo, hi).tolist()}))


def test_stage_11s_test_runs_end_to_end(tmp_path) -> None:
    fake_runs(tmp_path)
    base_10b, base_10e = tmp_path / "test", tmp_path / "test10e"
    test.run_parts(("bars", "cells"), base_10b, 1, True, list(stage11_test.TWINS), False, split=True)
    stage10e.run_parts(("bars", "cells"), base_10e, 1, True, stage11_test.TWINS, False, runs_root=tmp_path)
    fake_stage11(tmp_path / "s11")
    out = tmp_path / "s11" / "test"
    parts = stage11_test.run_parts(stage11_test.PARTS, out, 1, True, runs_root=tmp_path / "s11")
    assert set(parts["readings"]) == set(test.TRAINED) and set(parts["readings"]["home"]) == set(stage11.WIRINGS)
    s = stage11_test.read(out, True, base_10b, base_10e)  # also checks sitting still against stage 10b's and 10e's
    for side, worlds in (("trained", test.TRAINED), ("held", stage10e.HELD)):
        v = s[side]
        assert v["worlds"] == list(worlds) and all(v["medians"][w] for w in stage11.WIRINGS) and all(v["chapter2"][w] for w in stage11_test.TWINS)
        assert v["S1"]["b"].startswith("bolted 101") and v["S2"]["b"].startswith("master 110") and len(v["cells"]) == 15
        assert set(v["twins"]) == set(stage11.WIRINGS) and v["twins"]["master"]["b"].startswith("master 101")
    assert [p["number"] for p in s["predictions"]] == list(range(1, 7)) and set(s["integration"]) == set(stage11.WIRINGS)
    assert len(s["integration"]["master"]["seekers_alone"][0]) == 2 and "links cut" in s["integration"]["grown"]["losses"]
