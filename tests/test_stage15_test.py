"""Stage 15's test (experiments/stage15_test.py; docs/prereg/stage15.md §5-§7), at the smoke test's sizes, against stage
10b's test, stage 10e and stage 14's record of the written generalist made at the same sizes."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage10e, stage14_looks, stage15, stage15_test
from experiments import stage10b_test as test
from protocell import cell, keeper
from tests.test_stage10b_test import fake_runs

CH2 = ["bolted", "grown", "master"]


def fake_stage15(root, rng=np.random.default_rng(15)) -> None:
    """Five champions an arm where stage 15's runs leave theirs: the generalist set in the wiring, the keeper's genes
    drawn at random (so that the valve moves)."""
    for wiring in stage15.WIRINGS:
        cfg = stage10b.world("home", wiring, True)
        mode = "k-" + wiring
        lo, hi = cell.genome_ranges(cfg, mode)
        lay = keeper.layout(cfg, mode)
        for r in range(1, 6):
            g = keeper.embed(cfg, mode, stage10b.reference_genome())
            g[lay.blocks["keeper"]] = rng.uniform(lo[lay.blocks["keeper"]], hi[lay.blocks["keeper"]])
            out = root / stage15.run_dir(wiring, r)
            out.mkdir(parents=True)
            (out / "champion.json").write_text(json.dumps({"genome": g.tolist()}))


def test_the_written_generalist_is_stage_14s() -> None:
    """The write this test lives in the held-back worlds is the one stage 14's follow-up lived in the trained ones."""
    theirs = [r for r in stage14_looks.confirm_job({"world": "spot", "quick": True, "cell": stage14_looks.CONFIRM_CELLS[0]})["rows"] if r["cell"] == stage15_test.WRITTEN]
    ours = stage15_test.written_job({"world": "spot", "quick": True, "seed": test.TEST_SEED})["rows"]
    assert theirs and ours == theirs


def test_stage_15s_test_runs_end_to_end(tmp_path) -> None:
    fake_runs(tmp_path)
    base_10b, base_10e, base_14 = tmp_path / "test", tmp_path / "test10e", tmp_path / "s14"
    test.run_parts(("bars", "cells"), base_10b, 1, True, CH2, False, split=True)
    stage10e.run_parts(("bars", "cells"), base_10e, 1, True, CH2, runs_root=tmp_path)
    stage14_looks.run_confirm(base_14, 1, True)
    fake_stage15(tmp_path / "s15")
    out = tmp_path / "s15" / "test"
    parts = stage15_test.run_parts(stage15_test.PARTS, out, 1, True, runs_root=tmp_path / "s15")
    rd = parts["readings"]
    assert set(rd) == set(test.TRAINED) and set(rd["home"]) == set(stage15.WIRINGS)
    b, g = rd["home"]["valve-bolted"], rd["home"]["valve-grown"]
    assert len(b["whole"]) == 5 and "seeker alone" not in b and len(g["seeker alone"]) == 5
    assert all(0.0 <= x <= 1.0 for x in b["valve below 1"]) and all(lo <= hi for lo, hi in zip(b["valve below 0"], b["valve below 1"]))
    assert all(-1.0 <= x <= 1.0 for x in b["valve mean"])
    # the valve shut out, a bolted cell is the reference generalist under both harms: every champion's the same life
    assert len(set(b["valve shut"])) == 1
    # the fake grown seekers are the reference generalist untouched: alone, they are it
    assert all(x == g["reference alone"] for x in g["seeker alone"])
    s = stage15_test.read(out, True, base_10b, base_10e, base_14 / "confirm")  # also checks sitting still against stage 10b's and 10e's
    for side in ("trained", "held"):
        v = s[side]
        assert all(v["medians"][w] and v["medians"][w].startswith(w + " 150") for w in stage15.WIRINGS)
        assert v["chapter2"]["bolted"].startswith("bolted 1012") and v["chapter2"]["master"].startswith("master 1015")
        assert stage15_test.WRITTEN in v["cells"] and all(k in v and v[k] is not None for k in ("V1", "V2", "T2"))
        assert set(v["K2"]) == set(stage15.WIRINGS) and all(0 <= n <= 5 for n in v["K2"].values())
    assert s["held"]["medians"] == s["trained"]["medians"] and s["held"]["chapter2"] == s["trained"]["chapter2"]  # the plan's medians: the trained worlds'
    assert s["trained"]["V2"]["b"] == stage15_test.WRITTEN and s["trained"]["V1"]["b"] == s["trained"]["chapter2"]["bolted"]
    assert [p["number"] for p in s["predictions"]] == list(range(1, 8)) and set(s["criteria"]) == {"V1", "V2", "T2", "K2"}
    assert len(s["readings"]["valve-bolted"]["told_loss"]) == 5 and len(s["readings"]["valve-grown"]["seeker alone"]) == 5


def test_a_cut_run_is_carried_on_before_the_test(tmp_path) -> None:
    """Amendment A1: the test's module takes a run's spec, names it as stage 15 does, and carries it on from its checkpoint."""
    assert stage15_test.run_name("run:valve-grown:1") == "run/valve-grown-15021" and stage15_test.run_name("all") == ""
    stage15.run_phase("valve-grown", 1, tmp_path / "whole", 1, True)
    stage15.run_phase("valve-grown", 1, tmp_path / "cut", 1, True, stop_after=1)
    out = tmp_path / "cut" / stage15.run_dir("valve-grown", 1)
    assert not (out / "champion.json").exists() and (out / "checkpoint.npz").exists()
    stage15_test.main(["--part", "run", "--wiring", "valve-grown", "--replicate", "1", "--workers", "1", "--quick", "--out", str(tmp_path / "cut")])
    whole = json.loads((tmp_path / "whole" / stage15.run_dir("valve-grown", 1) / "champion.json").read_text())
    assert json.loads((out / "champion.json").read_text())["genome"] == whole["genome"]  # carried on: the same run, bit for bit
