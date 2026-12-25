"""Stage 19's searches and how they are judged (experiments/stage19.py, experiments/stage19_look.py; docs/prereg/stage19.md)."""

from __future__ import annotations

import dataclasses
import json

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage18, stage19, stage19_after, stage19_look
from protocell import cell, fastpool, keeper, pool
from protocell.world import sample_starts

FIELDS = [f.name for f in dataclasses.fields(pool.PoolResult)]


def with_cells(root):
    """Stage 19's hunter and prey, for runs that write elsewhere."""
    root.mkdir(parents=True, exist_ok=True)
    (root / stage19.CELLS_FILE).write_text((stage19.DEFAULT_OUT / stage19.CELLS_FILE).read_text())
    return root


def test_the_arms_their_seeds_and_their_rules() -> None:
    assert [stage19.seed_for(a, 1) for a in stage19.ARMS] == [19011, 19021, 19031] and stage19.run_name("run:dial-bolted:1") == "run/dial-bolted-19021"
    dial, twin = stage19.parts_of("dial-grown")[0], stage19.parts_of("twin-grown")[0]
    assert dial == stage19.parts_of("dial-bolted")[0] and twin == stage18.SECOND_RULES  # the twin's rules are the turn before's
    assert {k for k, v in dial.__dict__.items() if v != twin.__dict__[k]} == {"sprint", "told_scent"} and dial.sprint == 2.0 and dial.told_scent  # the dial, and what it is worked by, and nothing else
    with pytest.raises(SystemExit):
        stage19.parts_of("twin-bolted")


def test_the_first_steps_are_what_the_probe_gave() -> None:
    assert stage19.FIRST_STEPS == {"dial-grown": 0.005, "dial-bolted": 0.01, "twin-grown": 0.01}
    for arm, step in stage19.FIRST_STEPS.items():
        path = stage19.DEFAULT_OUT / "step-probe" / arm / "summary.json"
        if not path.exists():
            pytest.skip("a checkout without the probe")
        assert json.loads(path.read_text())["first_step"] == step
        assert np.allclose(stage19.scales(stage19.world("home", True), arm, 0.02) * 0.02, step)


def test_the_cells_are_stage_18_s_champions() -> None:
    who = stage19.cells(stage19.DEFAULT_OUT)
    assert who["hunter"]["seed"] == 18141 and who["prey"]["seed"] == 18121
    for what, (arm, r) in {"hunter": stage19.HUNTER, "prey": stage19.PREY}.items():
        path = stage18.DEFAULT_OUT / stage18.run_dir(arm, r) / "champion.json"
        if not path.exists():
            pytest.skip("a checkout without stage 18's runs")
        assert json.loads(path.read_text())["genome"] == who[what]["genome"]


def test_the_three_arms_begin_as_one_life() -> None:
    """At rest the dial stands at 1: the hunter each arm begins as lives the same life under its own rules, on both engines."""
    cfg = stage19.world("home", True)
    starts, theirs = sample_starts(cfg, "cave", 1, 5), stage19.opponents(cfg, stage19.DEFAULT_OUT)
    genomes = {arm: stage19.as_grown(cfg, arm, stage19.start_genome(cfg, arm)) for arm in stage19.ARMS}
    lay = keeper.layout(cfg, stage19.MODE)
    for g in genomes.values():
        assert np.array_equal(g[lay.blocks["seeker"]], stage19.genome_of("hunter", stage19.DEFAULT_OUT)[lay.blocks["seeker"]]) and not g[lay.blocks["forager"]].any()
    reach = lambda arm: dataclasses.replace(stage19.parts_of(arm)[0], reach=2500.0)  # noqa: E731  # so that something is caught in so short a life
    fast = [fastpool.run_pools(cfg, starts, 0, reach(a), theirs, cell.decode(cfg, stage19.MODE, g[None]), [fastpool.Team(0, 0)], seed=6, ticks=500)[0] for a, g in genomes.items()]
    slow = [pool.simulate_pools(cfg, starts, reach(a), lambda c, p: pool.Forager(c, cell.decode(c, stage19.MODE, np.repeat(stage19.genome_of("prey", stage19.DEFAULT_OUT)[None], p, axis=0))),
                                lambda c, p, g=g: pool.Forager(c, cell.decode(c, stage19.MODE, np.repeat(g[None], p, axis=0))), seed=6, ticks=500) for a, g in genomes.items()]
    for lives in (fast, slow):
        assert all(np.array_equal(getattr(lives[0], k), getattr(r, k)) for r in lives[1:] for k in FIELDS) and lives[0].catches[0] > 0
    held = np.array(genomes["dial-grown"])
    held[lay.blocks["forager"].start + keeper.FORAGER ** 2 + keeper.THROTTLE] = 5.0  # the dial held at its most
    faster = fastpool.run_pools(cfg, starts, 0, reach("dial-grown"), theirs, cell.decode(cfg, stage19.MODE, held[None]), [fastpool.Team(0, 0)], seed=6, ticks=500)[0]
    same = fastpool.run_pools(cfg, starts, 0, reach("twin-grown"), theirs, cell.decode(cfg, stage19.MODE, held[None]), [fastpool.Team(0, 0)], seed=6, ticks=500)[0]
    assert faster.hunter_fitness[0, 0] != fast[0].hunter_fitness[0, 0] and same.hunter_fitness[0, 0] == fast[0].hunter_fitness[0, 0]  # only a hunter with a dial can work it


def test_a_bolted_champion_is_the_same_network_as_a_grown_genome() -> None:
    cfg = stage19.world("spot", True)
    g = np.random.default_rng(3).standard_normal(50)
    a, b = cell.decode(cfg, "k-forage-bolted", g[None]), cell.decode(cfg, stage19.MODE, stage19.as_grown(cfg, "dial-bolted", g)[None])
    assert all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("W", "bias", "tau", "gain", "alpha", "body", "nose"))


def test_the_stage_runs_end_to_end(tmp_path, monkeypatch) -> None:
    root = with_cells(tmp_path / "out")
    monkeypatch.setattr(stage19, "FIRST_STEPS", {})
    with pytest.raises(SystemExit):
        stage19.run_phase("twin-grown", 1, root, 1, True)  # no first step yet
    probe = stage19.step_probe("dial-bolted", root, 1, True)
    assert probe["first_step"] in stage19.PROBE_STEPS[:2]
    monkeypatch.setattr(stage19, "FIRST_STEPS", {"dial-grown": 0.01, "dial-bolted": 0.02, "twin-grown": 0.01})
    for arm in stage19.ARMS:
        stage19.run_phase(arm, 1, root, 1, True)
        m = json.loads((root / stage19.run_dir(arm, 1) / "manifest.json").read_text())["settings"]
        assert m["met"] == [["eaters-grown", 18121]] and "18141" in m["start"] and m["rules"]["reach"] == 5.0 and m["rules"]["passed"] == 0.5
        assert (m["rules"]["sprint"], m["rules"]["told_scent"]) == ((1.0, False) if arm == "twin-grown" else (2.0, True)) and m["genome_length"] == (50 if arm == "dial-bolted" else 185)
    assert [r["arm"] for r in stage19.status(root)] == list(stage19.ARMS) and all(r["done"] for r in stage19.status(root))
    rows = stage19.yardsticks(root, 1, True)
    assert [(r["what"], r["engine"]) for r in rows[::4]] == list(stage19.YARDSTICKS)
    both = stage19.engines(root, 1, True)
    assert len(both) == 4 * 2 * 2 * 2 and {r["kernel"] for r in both} == {"exact", "fast"}
    stage19_look.main(["--part", "live", "--quick", "--workers", "1", "--out", str(root)])
    stage19_look.main(["--part", "fit", "--quick", "--workers", "1", "--out", str(root)])
    told = stage19_look.read(root, True)
    assert set(told["hunters"]) == set(stage19_look.WHO) and told["hunters"][stage19_look.BEGAN]["less_began"]["mean"] == 0.0 and [p["number"] for p in told["predictions"]] == list(range(1, 8))
    assert all(abs(x - 1.0) < 1e-12 or x == 0.0 for who in (stage19_look.BEGAN, "twin-grown") for x in told["hunters"][who]["dial"])  # a hunter without a dial, or with one at rest
    for part in ("motion", "held"):
        stage19_after.go(part, root, 1, True)
    after = stage19_after.told_motion(json.loads((root / "after" / "motion" / "motion.json").read_text()), stage19_look.BEGAN)
    assert 0.0 < after["headway"] <= after["way"] <= 10.0 and after["cost"] > 1.0 and after["outputs"]["dial"] == {"mean": 0.5, "spread": 0.0}  # its keeper is silent
    if (stage18.DEFAULT_OUT / stage18.run_dir("eaters-grown", 11) / "champion.json").exists():
        for part in ("prey", "meets"):  # these need stage 18's runs and its look
            stage19_after.go(part, root, 1, True)
        assert 0.5 < stage19_after.prey_outputs()["food"]["mean"] < 1.0  # between open and reversed
        assert set(stage19_after.read(root, True)["held"]["dial-grown"]) == set(stage19_after.HELD)


def test_the_parts_are_swapped_whole_and_the_marks_mean_what_they_say(tmp_path, monkeypatch) -> None:
    root = with_cells(tmp_path / "out")
    cfg = stage19.world("home", True)
    rng, lay = np.random.default_rng(4), keeper.layout(cfg, stage19.MODE)
    for arm in ("dial-grown", "dial-bolted"):
        d = root / stage19.run_dir(arm, 1)
        d.mkdir(parents=True)
        g = stage19.start_genome(cfg, arm)
        (d / "champion.json").write_text(json.dumps({"genome": (g + 0.1 * rng.standard_normal(len(g))).tolist()}))
        for f in ("generations.csv", "validation_worlds.csv"):
            (d / f).write_text("generation\n1\n")
    c, sw, kp = stage19_look.swapped(cfg, root), lay.blocks["seeker"], lay.blocks["forager"]
    began, grown, bolted = c[stage19_look.BEGAN], c["dial-grown"], c["dial-bolted"]
    assert np.array_equal(bolted[sw], began[sw]) and not np.array_equal(grown[sw], began[sw])  # the bolted one's swimmer is the one it was given
    for name, a, b in ((stage19_look.ITS_SWIMMER, grown, began), (stage19_look.ITS_KEEPER, began, grown), (stage19_look.CROSSED, grown, bolted)):
        assert np.array_equal(c[name][sw], a[sw]) and np.array_equal(c[name][kp], b[kp]), name

    def marks(grown_, swimmer, keeps, bolted_, crossed, began_):
        names = (stage19_look.GROWN, stage19_look.ITS_SWIMMER, stage19_look.ITS_KEEPER, stage19_look.BOLTED, stage19_look.CROSSED, stage19_look.BEGAN)
        out = stage19_look.fits([{"cell": n, "score": v + 0.01 * np.sin(i), "lived": 1} for n, v in zip(names, (grown_, swimmer, keeps, bolted_, crossed, began_)) for i in range(40)], 200)
        return out[stage19_look.OWN], out[stage19_look.MORE]
    assert marks(0.9, 0.4, 0.5, 0.6, 0.7, 0.1) == (True, True)
    assert marks(0.9, 0.4, 0.5, 0.45, 0.7, 0.1) == (False, True)  # the grown one's keeper is better on both swimmers: it fits neither in particular
    assert marks(0.75, 0.4, 0.5, 0.6, 0.7, 0.1) == (True, False)  # less than the parts added up


def test_a_held_neuron_says_one_thing_and_the_rest_are_as_they_were() -> None:
    cfg, rng = stage19.world("home", True), np.random.default_rng(5)
    g = stage19.start_genome(cfg, "dial-grown") + 0.2 * rng.standard_normal(185)
    outputs = {"food": {"mean": 0.62}, "dial": {"mean": 0.71}, "other": {"mean": 0.35}}
    a, b = (cell.decode(cfg, stage19.MODE, x[None]) for x in (g, stage19_after.held(cfg, g, outputs, ("dial",))))
    k = a.valve + keeper.THROTTLE
    assert not b.W[0, k].any() and not b.body[0, k].any() and b.nose[0, k] == 0.0 and abs(1.0 / (1.0 + np.exp(-b.bias[0, k])) - 0.71) < 1e-12
    rest = np.arange(a.W.shape[1]) != k
    assert np.array_equal(a.W[0, rest], b.W[0, rest]) and np.array_equal(a.bias[0, rest], b.bias[0, rest]) and np.array_equal(a.body[0, rest], b.body[0, rest]) and np.array_equal(a.nose[0, rest], b.nose[0, rest])


def test_a_hunter_s_way_is_counted_whole_with_the_dial_at_its_most() -> None:
    """The judge drops a newborn's jump from the way a tick, not a fast hunter's steps (the first reading did; D153)."""
    cfg = stage19.world("home", True)
    g = stage19.start_genome(cfg, "dial-grown")
    g[keeper.layout(cfg, stage19.MODE).blocks["forager"].start + keeper.FORAGER ** 2 + keeper.THROTTLE] = 5.0
    starts, use = sample_starts(cfg, "cave", 1, 5), stage19_look.Use(10, stage19.MOST)
    places = []

    def watch(t, s) -> None:
        use(t, s)
        places.append(s["hunter_pos"][0].copy())
    r = stage19.on_the_reference(cfg, starts, stage19.DIAL, g, stage19.DEFAULT_OUT, 6, observe=watch)
    steps = np.hypot(*np.diff(np.array(places), axis=0).T)
    assert r.hunters_starved[0] == 0 and (steps > 12.0).mean() > 0.2 and steps.max() < 20.2  # twice 10.07, the most sixteen cilia make
    assert use.sums["moves"].sum() == len(steps) and abs(use.sums["way"].sum() - steps.sum()) < 1e-6
