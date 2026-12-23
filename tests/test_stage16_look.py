"""Stage 16's look (experiments/stage16_look.py; docs/prereg/stage16.md): what the clouds dim, the mends, the journeys, and
the whole look end to end at the smoke test's sizes."""

from __future__ import annotations

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import looks_pod, stage10b, stage10e, stage14_looks, stage15_test, stage17_look
from experiments import stage10b_test as test
from experiments import stage16_look as look
from protocell import cell, fast
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import Network, simulate
from tests.test_stage10b_test import fake_runs
from tests.test_stage15_test import CH2, fake_stage15

QUICK = test.test_world("flicker", "grown", True)


def test_the_switch_dims_the_senses_or_the_body() -> None:
    """A cell that sits still meets the same places in every sky, so what it senses and what feeds it can be set side by side."""
    starts = test.starts_for("flicker", True)[1]
    seen = {}
    for sky, change in look.SKIES.items():
        rows = []
        simulate(QUICK.but(**change), starts, {"controller": "still"}, seed=3, cell_ids=[NOISE_CELL_ID] * len(starts), ticks=400,
                 observe=lambda t, s, rows=rows: rows.append((s["light"].copy(), s["sensed"].copy())))
        seen[sky] = (np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
    light, sensed = ({k: v[i] for k, v in seen.items()} for i in (0, 1))
    assert np.array_equal(light["senses only"], light["clear"]) and np.array_equal(sensed["senses only"], sensed["as it is"])
    assert np.array_equal(light["body only"], light["as it is"]) and np.array_equal(sensed["body only"], sensed["clear"])
    assert not np.array_equal(light["as it is"], light["clear"])  # there were clouds
    with pytest.raises(ValueError):
        simulate(QUICK.but(cloud_on="neither"), starts, {"controller": "still"}, seed=3, ticks=2)
    with pytest.raises(ValueError):
        fast.check(QUICK.but(cloud_on="senses"))


def test_a_mend_that_changes_nothing_changes_nothing() -> None:
    starts = test.starts_for("shaded", True)[1]
    cfg, n = test.test_world("shaded", "grown", True), len(starts)
    ids, ref = [NOISE_CELL_ID] * n, np.repeat(stage10b.reference_genome()[None], n, axis=0)
    plain = simulate(cfg, starts, {"controller": "network", "mode": "fourier1", "genomes": ref}, seed=5, cell_ids=ids)
    params = cell.decode(cfg, "fourier1", ref)
    for mends, same in (([{}], True), ([{"limit": 0.05}], False), ([{"memory": 40.0}], False)):
        r = simulate(cfg, starts, {"controller": "made", "make": lambda c, p, m=mends: look.Mend(c, params).mend(**look.levels(m, p))}, seed=5, cell_ids=ids)
        assert np.array_equal(r.pos, plain.pos) == same and np.array_equal(r.fitness, plain.fitness) >= same
    written = simulate(cfg, starts, {"controller": "made", "make": lambda c, p: look.written_controller(c, p).mend(**look.levels([{}], p))}, seed=5, cell_ids=ids)
    old = [r["fitness"] for r in stage15_test.written_job({"world": "shaded", "quick": True, "seed": 5})["rows"]]
    assert np.array_equal(written.fitness, simulate(cfg, test.starts_for("shaded", True)[1], {"controller": "made", "make": _stage_14s(n)}, seed=5, cell_ids=ids).fitness) and len(old) == n


def _stage_14s(n: int):
    def make(c, p):
        params = cell.decode(c, "fourier1", np.repeat(stage10b.reference_genome()[None], p, axis=0))
        return stage14_looks.Written(c, params, np.zeros((n, c.n_wall + c.n_core)), np.full(n, -1.0), np.ones(n), np.zeros(n), np.full(n, stage14_looks.CONFIRM_HURT), np.zeros(n))
    return make


def test_the_mends_do_what_the_plan_says() -> None:
    """The common change is limited or ignored; what differs from node to node is left alone; the gain is on the whole."""
    params = cell.decode(QUICK, "fourier1", np.repeat(stage10b.reference_genome()[None], 4, axis=0))
    level, tilt = np.array([1.0, 1.0, 1.0, 1.0]), 0.2 * np.cos(2 * np.pi * np.arange(16) / 16)
    first, second = np.tile(level[:, None], (1, 16)), np.tile((level * 0.3)[:, None], (1, 16)) * np.exp(tilt)[None]  # a cloud comes, on a lopsided wall
    plain = Network(QUICK, params)
    plain.relative_input(first)
    raw = plain.relative_input(second)
    net = look.Mend(QUICK, params).mend(**look.levels([{}, {"limit": 0.1}, {"ignore": 0.4}, {"gain": 0.5}], 1))
    net.relative_input(first)
    out = net.relative_input(second)
    common = raw.mean(axis=1)[0]
    assert common < -1.0 and np.array_equal(out[0], raw[0])
    assert np.allclose(out[1].mean(), -0.1) and np.allclose(out[1] - out[1].mean(), raw[1] - raw[1].mean())
    assert np.allclose(out[2].mean(), 0.0) and np.allclose(out[2] - out[2].mean(), raw[2] - raw[2].mean())
    assert np.allclose(out[3], 0.5 * raw[3])
    slow = look.Mend(QUICK, params).mend(**look.levels([{}, {"memory": 40.0}], 2))
    slow.relative_input(first)
    slow.relative_input(second)
    assert np.allclose(1.0 - slow.level[2], (1.0 - slow.level[0]) / 4.0)  # four times the memory, a quarter of the step


def test_the_journey_is_timed_from_the_first_daylight() -> None:
    starts = test.starts_for("flicker", True)[1]
    cfg, day = QUICK, QUICK.day_ticks
    phases = np.array([10, day // 2 + 5, 10, day - 3])[: len(starts)]
    s = type(starts)(starts.kind, starts.source[: len(phases)], starts.pos[: len(phases)], starts.heading[: len(phases)], starts.index[: len(phases)], phases)
    j, far, mouth, n = look.Journey(cfg, s), np.array([0.0, 0.0]), np.array([0.0, -cfg.dish_radius + 100.0]), len(phases)
    ends = [None, None, 30, None]  # the third dies at tick 30
    for t in range(day + 40):
        pos = np.tile(far, (n, 1))
        if 20 <= t < 25 or t >= day // 2 + 20:
            pos[:] = mouth
        j(t, {"time": s.phase + t, "pos": pos, "active": np.array([e is None or t <= e for e in ends[:n]])})
    assert j.arrival[0] == 21 and j.arrival[2] == 21  # by day, from the start
    base = day - phases[1]
    assert j.arrival[1] == max(base, day // 2 + 20) + 1 - base  # started at night: from the next sunrise, though it was near at tick 20
    assert j.since[2]  # it had arrived on the day it died


@pytest.fixture(scope="module")
def records(tmp_path_factory):
    """Every record the look reads, made up at the smoke test's sizes."""
    root = tmp_path_factory.mktemp("records")
    fake_runs(root)
    base_10b, base_10e, base_14, s15 = root / "test", root / "test10e", root / "s14", root / "s15"
    test.run_parts(("bars", "cells"), base_10b, 1, True, CH2, False, split=True)
    stage10e.run_parts(("bars", "cells"), base_10e, 1, True, CH2, runs_root=root)
    stage14_looks.run_confirm(base_14, 1, True)
    fake_stage15(s15)
    stage15_test.run_parts(("cells", "held"), s15 / "test", 1, True, runs_root=s15)
    return {"runs": s15, "champions": s15 / "test", "written": base_14 / "confirm" / "per_start.csv", "bars": base_10b / "bars", "cells": base_10b / "cells" / "per_start.csv",
            "held_bars": base_10e / "bars"}


def test_the_look_runs_end_to_end(tmp_path, records) -> None:
    out = tmp_path / "s16"
    for part in ("skies", "choose", "report", "champions"):
        look.run_part(part, out, 1, True, records)
    rec = look.record_part(out, True, records)
    assert set(rec["maps"]) == set(look.CHAMPIONS) | {"valve-grown 15024"} and all(np.shape(m["valve"]) == (look.GRID, look.GRID) for m in rec["maps"].values())
    assert sum(b["lives"] for b in rec["shaded_by_start"]["cells"]["bolted 10123"]) == len(test.starts_for("shaded", True)[1])
    s = look.read(out, True, records)  # also checks flicker as it is, and the written generalist, against their records
    assert set(s["skies"]) == set(look.CHAMPIONS) | {look.WRITTEN, "B14", "B11"} and set(s["families"]) == set(look.FAMILIES)
    assert s["chosen"]["family"] in look.FAMILIES and s["chosen"]["level"] in look.FAMILIES[s["chosen"]["family"]]
    assert [p["number"] for p in s["predictions"]] == list(range(1, 9)) and set(s["change"]) == set(test.TRAINED + stage10e.HELD)


def test_both_looks_side_by_side_are_the_looks_alone(tmp_path, records) -> None:
    """The pod's way (D135): one pool of processes for both, and every row the one each look makes by itself."""
    assert looks_pod.run_name("looks") == "" and looks_pod.looks(3, True, tmp_path / "a16", tmp_path / "a17", records, records["runs"])
    rows = lambda p: sorted(p.read_text().splitlines())  # noqa: E731
    for part in ("skies", "choose", "report", "champions"):
        look.run_part(part, tmp_path / "b16", 1, True, records)
        assert rows(tmp_path / "a16" / part / "per_start.csv") == rows(tmp_path / "b16" / part / "per_start.csv"), part
    assert (tmp_path / "a16" / "record" / "summary.json").exists()
    for part in ("living", "choose", "alarms"):
        stage17_look.run_part(part, tmp_path / "b17", 1, True, records["runs"])
        assert rows(tmp_path / "a17" / part / "per_pool.csv") == rows(tmp_path / "b17" / part / "per_pool.csv"), part
