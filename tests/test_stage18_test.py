"""Stage 18's test, Part I (experiments/stage18_test.py; docs/prereg/stage18.md §5)."""

from __future__ import annotations

import dataclasses
import json

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage10b, stage15, stage18
from experiments import stage10b_test as test
from experiments import stage17_look as look
from experiments import stage18_test as st
from protocell import cell, keeper, pool

MODE = "k-forage-grown"
CFG = test.test_world("home", "grown", True)
FIELDS = [f.name for f in dataclasses.fields(pool.PoolResult)]


def some(seed: int, step: float = 0.04) -> np.ndarray:
    """The start cell of the grown arm with every number moved a little, so that both valves do something."""
    lo, hi = cell.genome_ranges(CFG, MODE)
    g = stage18.start_genome(stage18.world("home", True), "eaters-grown")
    return np.clip(g + step * (hi - lo) * np.random.default_rng(seed).standard_normal(len(g)), lo, hi)


def live(genome: np.ndarray, kind, ticks: int = 300, observe=None, edit=None) -> pool.PoolResult:
    """Three light-eaters a pool, and the hunter 250 R from the first."""
    starts, seed = st.pools_of("home", True, st.FIRST)
    rules = dataclasses.replace(stage18.RULES, eaters=3)

    def make(c, p):
        params = cell.decode(c, MODE, np.repeat(genome[None], p, axis=0))
        return kind(c, params if edit is None else edit(params))
    beside = starts.pos[:, None] * (1.0 - 250.0 / np.linalg.norm(starts.pos, axis=1))[:, None, None]
    return pool.simulate_pools(CFG, starts, rules, make, look.hunters(np.full(len(starts), pool.SMELL)), seed=seed, ticks=ticks, observe=observe, at=(beside, np.zeros((len(starts), 1))))


def same(a: pool.PoolResult, b: pool.PoolResult) -> bool:
    return all(np.array_equal(getattr(a, f), getattr(b, f)) for f in FIELDS)


def test_a_change_with_nothing_to_act_on_changes_nothing() -> None:
    """A keeper that does not listen to how near the hunter is lives the same life told nothing of it, and with its food's valve set
    by its untold copy; a cell whose other valve never opens lives the same with it shut. With them at work, each change shows."""
    g = some(1)
    deaf = lambda p: dataclasses.replace(p, nose=np.zeros_like(p.nose))  # noqa: E731
    assert same(live(g, pool.Forager, edit=deaf), live(g, st.NotTold, edit=deaf))
    a, b = live(g, pool.Forager, edit=deaf), live(g, st.FoodKept, edit=deaf)  # the copy adds up in another order: equal to the last digits
    assert np.allclose(a.eater_fitness, b.eater_fitness, rtol=0, atol=1e-9) and np.array_equal(a.catches, b.catches)
    silent = stage18.start_genome(stage18.world("home", True), "eaters-grown")
    assert same(live(silent, pool.Forager), live(silent, st.OtherShut))

    def wary(p):
        """The start cell with a keeper that only does this, and at once: shut the food's valve and reverse the other's as the hunter
        comes near."""
        W, bias, tau, body, nose, k = p.W.copy(), p.bias.copy(), p.tau.copy(), np.zeros_like(p.body), np.zeros_like(p.nose), slice(p.valve, None)
        W[:, k, k], bias[:, k], tau[:, k] = 0.0, 0.0, 1.0
        nose[:, p.valve], nose[:, p.valve2] = 4.0, -6.0
        return dataclasses.replace(p, W=W, bias=bias, tau=tau, body=body, nose=nose)

    ends = {}
    for kind in (pool.Forager, st.NotTold, st.OtherShut, st.FoodKept):
        ends[kind] = live(silent, kind, edit=wary, observe=lambda t, s, kind=kind: ends.__setitem__(kind.__name__, s["pos"].copy())).eater_fitness
    for kind in (st.NotTold, st.OtherShut, st.FoodKept):
        assert not np.allclose(ends[kind.__name__], ends["Forager"], atol=1.0), kind


def test_the_use_is_what_the_cells_did() -> None:
    """Counted against the pool's own record of every tick."""
    seen = []

    def both(t, s):
        use(t, s)
        seen.append((s["pos"].copy(), s["was"].copy(), s["hunter_pos"].copy(), s["eaters"].output[:, [24, 28]].copy()))

    starts, _ = st.pools_of("home", True, st.FIRST)
    use = st.Use(CFG, starts, 3, 1)
    live(some(2), pool.Forager, ticks=120, observe=both)
    W, n = len(starts), 3
    got = {k: np.asarray(v).sum(axis=0) for k, v in use.told().items()}  # day and night together
    ticks, food, way = np.zeros(8), np.zeros(8), np.zeros(8)
    for t, (pos, was, hunter, out) in enumerate(seen):
        for i in range(W * n):
            b = np.searchsorted(st.EDGES, np.linalg.norm(pos[i] - hunter[i // n]), side="right") - 1
            ticks[b] += 1
            food[b] += keeper.valve(out[i, :1])[0]
            if t + 1 < len(seen):
                way[b] += np.linalg.norm(seen[t + 1][1][i] - pos[i])
    assert np.array_equal(got["ticks"], ticks) and np.allclose(got["food"], food) and np.allclose(got["way"], way) and got["moves"].sum() == (len(seen) - 1) * W * n


def fake_runs(root, each: int = 1) -> None:
    """Champions where stage 18's runs leave theirs: the start cells moved a little, one of them from a run longer than the length."""
    for arm in st.ARMS:
        cfg = stage18.world("home", True)
        mode = stage18.parts_of(arm)[2]
        lo, hi = cell.genome_ranges(cfg, mode)
        for r in range(1, each + 1):
            d = root / stage18.run_dir(arm, r)
            d.mkdir(parents=True)
            g = lambda k: np.clip(stage18.start_genome(cfg, arm) + 0.03 * (hi - lo) * np.random.default_rng(k).standard_normal(len(lo)), lo, hi).tolist()  # noqa: E731, B023
            (d / "champion.json").write_text(json.dumps({"genome": g(r), "validation_fitness": 0.2}))
            (d / "champion-at-250.json").write_text(json.dumps({"genome": g(100 + r), "validation_fitness": 0.2}))
            (d / "manifest.json").write_text(json.dumps({"settings": {"cma": {"generations": 400 if r == 1 else 250}}}))
    (root / "pilot-summary.json").write_text(json.dumps({"length": 250, "works": list(st.ARMS)}))


def test_the_champions_are_taken_at_the_plan_s_length(tmp_path) -> None:
    fake_runs(tmp_path, 2)
    with pytest.raises(SystemExit):
        st.champions(tmp_path)
    c = st.champions(tmp_path, partial=True)
    assert {k: v["from"] for k, v in c.items()} == {"eaters-bolted 18011": "champion-at-250.json", "eaters-bolted 18012": "champion.json", "eaters-grown 18021": "champion-at-250.json",
                                                    "eaters-grown 18022": "champion.json"}


def test_the_test_runs_end_to_end(tmp_path) -> None:
    """At the smoke test's sizes, one champion an arm; and the start cell's pools, bare and with the alarm, are stage 17's own."""
    fake_runs(tmp_path)
    st.run_parts(st.PARTS, tmp_path / "test", 2, True, tmp_path, partial=True)
    s = st.read(tmp_path / "test", True, tmp_path)
    assert [p["number"] for p in s["predictions"]] == list(range(1, 11)) and set(s["trained"]["medians"]) == set(st.ARMS) == set(s["held"]["medians"])
    assert set(s["changes"]["eaters-grown 18021"]) == set(st.CHANGES) and set(s["swimmers"]) == {"eaters-grown 18021", "the finished swimmer"} and len(s["alone_less_start"]) == 2
    t = look.load(tmp_path / "test" / "cells" / "per_pool.csv")
    for w in ("home", "shaded"):
        job = {"world": w, "quick": True, "runs": stage15.DEFAULT_OUT}
        was = look.living_job({**job, "what": "smells"}) + look.alarm_job({**job, "alarms": [("flee", 400.0)], "which": look.REPORTING})
        for name, setting in ((st.START, "smells"), (st.ALARM, "flee, from 400 R")):
            for k in ("eater_fitness", "hunter_fitness", "catches"):
                assert np.allclose(t[(w, name)][k][:2], [r[k] for r in was if r["setting"] == setting], rtol=0, atol=1e-11), (w, name, k)
    assert stage10b.TRAINED == st.TRAINED and st.run_name("all") == "" and st.run_name("run:eaters-grown:2") == "run/eaters-grown-18022"
