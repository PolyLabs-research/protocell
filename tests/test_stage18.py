"""Stage 18's searches (experiments/stage18.py; docs/prereg/stage18.md)."""

from __future__ import annotations

import dataclasses
import json

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage10b, stage15, stage17_look, stage18, stage18_look
from protocell import cell, keeper, pool
from protocell.world import sample_starts

FIELDS = [f.name for f in dataclasses.fields(pool.PoolResult)]


def test_the_arms_their_seeds_and_their_steps() -> None:
    assert stage18.SEEDS == {"eaters-bolted": (18011, 18012, 18013, 18014, 18015), "eaters-grown": (18021, 18022, 18023, 18024, 18025),
                             "hunters-bolted": (18031, 18032, 18033, 18034, 18035), "hunters-grown": (18041, 18042, 18043, 18044, 18045)}
    assert stage18.run_name("run:hunters-grown:3") == "run/hunters-grown-18043"
    cfg = stage18.world("home", True)
    steps = {arm: stage18.scales(cfg, arm, 0.02) * 0.02 for arm in stage18.ARMS}
    assert [len(steps[a]) for a in stage18.ARMS] == [50, 185, 50, 185]
    # a light-eater's keeper is stage 15's (32 numbers, finished) and 18 new ones; a hunter's is new whole
    small = {a: int(np.isclose(steps[a], 0.02).sum()) for a in stage18.ARMS}
    assert small == {"eaters-bolted": 32, "eaters-grown": 135 + 32, "hunters-bolted": 0, "hunters-grown": 135}
    assert all(np.isclose(steps[a], 0.3).sum() + small[a] == len(steps[a]) for a in stage18.ARMS)
    # the finished genes are the ones the start cell fills: everything the start leaves at nothing among the others is new
    g, new = stage18.start_genome(cfg, "eaters-bolted"), np.isclose(steps["eaters-bolted"], 0.3)
    assert np.all(g[new] == 0.0) and np.count_nonzero(g[~new]) == 32
    with pytest.raises(SystemExit):
        stage18.seed_for("eaters-bolted", 6)


def test_every_search_starts_from_the_look_s_cells() -> None:
    """Both arms' light-eaters start as stage 15's champion that cannot smell the hunter, and both arms' hunters as stage 17's
    that smells: the same pools as the look's, bit for bit, on the reference."""
    quick = stage18.world("home", True)
    starts, rules = sample_starts(quick, "cave", 2, 5), dataclasses.replace(stage18.RULES, eaters=3, reach=60.0)
    n = 2 * rules.eaters
    champion = stage17_look.champion(stage15.DEFAULT_OUT)
    look = pool.simulate_pools(quick, starts, rules, stage17_look.light_eaters(champion, np.full(n, pool.NONE), np.zeros(n)), stage17_look.hunters(np.full(2, pool.SMELL)), seed=6, ticks=400)
    for wiring in ("bolted", "grown"):
        make = lambda side: (lambda c, p: pool.Forager(c, cell.decode(c, "k-forage-" + wiring, np.repeat(stage18.start_genome(c, f"{side}-{wiring}")[None], p, axis=0))))  # noqa: E731, B023
        mine = pool.simulate_pools(quick, starts, rules, make("eaters"), make("hunters"), seed=6, ticks=400)
        assert all(np.array_equal(getattr(mine, f), getattr(look, f)) for f in FIELDS), wiring


def test_the_second_rules_have_runs_of_their_own() -> None:
    """D146: replicates 11 to 15, their seeds 100 above, under the owner's changed rules; the first rules are stage 17's still."""
    assert [stage18.seed_for(a, 11) for a in stage18.ARMS] == [18111, 18121, 18131, 18141] and stage18.run_name("run:hunters-grown:12") == "run/hunters-grown-18142"
    first, second = stage18.rules_of(5), stage18.rules_of(11)
    assert first == stage17_look.RULES == pool.Rules() and second == dataclasses.replace(first, passed=0.5, reach=5.0)
    for r in (0, 6, 10, 16):
        with pytest.raises(SystemExit):
            stage18.seed_for("hunters-bolted", r)


def test_the_light_eaters_turn(tmp_path) -> None:
    """Amendment A4: under the second rules both light-eaters' arms go on from the first rules' bolted champion and meet the hunter that
    makes a living; the step probe names their first steps."""
    cfg = stage18.world("home", True)
    evolved, hunter = stage18.start_genome(cfg, "eaters-bolted") + 0.01, stage18.start_genome(cfg, "hunters-grown") + 0.01
    (tmp_path / stage18.PREY_FILE).write_text(json.dumps({"cells": [{"arm": "eaters-bolted", "seed": 18011, "genome": evolved.tolist()}, {"arm": "eaters-grown", "seed": 18021, "genome": [0.0] * 185}]}))
    with pytest.raises(SystemExit):
        stage18.opponents(cfg, "eaters-grown", tmp_path, 11)
    d = tmp_path / stage18.run_dir(*stage18.PREDATOR)
    d.mkdir(parents=True)
    (d / "champion.json").write_text(json.dumps({"validation_fitness": 0.8, "generation": 250, "genome": hunter.tolist()}))
    assert stage18.choose_predator(tmp_path)["cells"][0]["seed"] == 18141
    a, b = (cell.decode(cfg, stage18.parts_of(arm)[2], stage18.start_genome(cfg, arm, 11, tmp_path)[None]) for arm in ("eaters-bolted", "eaters-grown"))
    assert all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("W", "bias", "tau", "gain", "alpha", "body", "nose"))  # one cell, two arms
    assert np.array_equal(stage18.opponents(cfg, "eaters-bolted", tmp_path, 11).W, cell.decode(cfg, "k-forage-grown", hunter[None]).W)
    assert not np.array_equal(stage18.opponents(cfg, "eaters-bolted", tmp_path).W, stage18.opponents(cfg, "eaters-bolted", tmp_path, 11).W)
    probe = stage18.step_probe("eaters-grown", 11, tmp_path, 1, True)
    assert probe["first_step"] in stage18.PROBE_STEPS[:2] and (tmp_path / "step-probe" / "eaters-grown-2" / "manifest.json").exists()
    assert stage18.FIRST_STEPS_2["eaters-bolted"] == 0.01 and stage18.FIRST_STEPS_2["eaters-grown"] == 0.005  # what the probe gave (amendment A4)
    stage18.run_phase("eaters-grown", 11, tmp_path, 1, True)
    m = json.loads((tmp_path / "run" / "eaters-grown-18121" / "manifest.json").read_text())["settings"]
    assert m["met"] == [["hunters-grown", 18141]] and m["rules"]["reach"] == 5.0 and m["first_steps"] == [0.005] and m["ease_generations"] == 0 and "18011" in m["start"]
    stage18.run_phase("eaters-bolted", 11, tmp_path, 1, True)
    stage18_look.live_eaters(tmp_path / "look", 11, 1, True, tmp_path)
    judged = stage18_look.read_eaters(tmp_path / "look", True)
    assert set(judged["cells"]) == {stage18_look.BEGAN, "eaters-bolted", "eaters-grown"} and [p["number"] for p in judged["predictions"]] == [1, 2, 3, 4, 5]
    assert judged["cells"][stage18_look.BEGAN]["less_began"]["mean"] == 0.0 and len(judged["cells"]["eaters-grown"]["way"]) == len(stage18_look.EDGES) - 1
    marks = stage18.yardsticks(tmp_path, 1, True, "eaters", 11)
    assert [r["what"] for r in marks[::4]] == list(stage18.YARDSTICKS_2) and all(np.isnan(r["hunter_lived"]) == r["what"].endswith("no hunter") for r in marks)


def test_the_second_rules_hunters_start_gently_and_are_chosen_on_more_pools() -> None:
    cfg = stage18.world("home", False)
    for arm, step in (("hunters-bolted", 0.02), ("hunters-grown", 0.01)):
        assert np.allclose(stage18.scales(cfg, arm, 0.02, 11) * 0.02, step) and not np.allclose(stage18.scales(cfg, arm, 0.02, 1) * 0.02, step)
    few, many = stage18.validation_worlds("hunters-grown", 1, False), stage18.validation_worlds("hunters-grown", 11, False)
    assert [len(v[2]) for v in few] == [12] * 4 and [len(v[2]) for v in many] == [36] * 4 and [len(v[2]) for v in stage18.validation_worlds("eaters-grown", 11, False)] == [12] * 4
    assert all(np.array_equal(a[2].pos, b[2].pos[:12]) and np.array_equal(a[2].phase, b[2].phase[:12]) for a, b in zip(few, many))  # the twelve there were, and more


def test_the_training_is_eased_in_and_the_validation_is_not() -> None:
    from protocell import evolve, poolsearch
    seen = []
    against = poolsearch.Against(poolsearch.EATERS, None, pool.Rules(hunters=0))
    m = poolsearch.PoolMapper(lambda fn, jobs: seen.append((fn.__name__, [j["against"].rules.nose for j in jobs])), against)
    m.training = dataclasses.replace(against, rules=pool.Rules(hunters=0, nose=0.25))
    m(evolve.train_job, [{}, {}])
    m(evolve.validation_job, [{}])
    assert seen == [("train_job", [0.25, 0.25]), ("validation_job", [1.0])]
    assert [stage10b.harm_share(g, stage18.EASE) for g in (1, 101, 201, 400)] == [0.0, 0.5, 1.0, 1.0]


def test_a_bolted_champion_is_the_same_network_as_a_grown_genome() -> None:
    cfg = stage18.world("spot", True)
    lo, hi = cell.genome_ranges(cfg, "k-forage-bolted")
    g = np.random.default_rng(1).uniform(lo, hi)
    a, b = cell.decode(cfg, "k-forage-bolted", g[None]), cell.decode(cfg, "k-forage-grown", stage18.as_grown(cfg, "eaters-bolted", g)[None])
    assert all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("W", "bias", "tau", "gain", "alpha", "body", "nose"))
    assert (a.valve, a.valve2) == (b.valve, b.valve2)


def test_the_evolved_prey_are_the_searches_own(tmp_path) -> None:
    """The start hunter among the evolved light-eaters on the reference is the pool the searches live, its prey taking turns by the
    pool's number: in the compiled exact kernel's terms, genome for genome."""
    from protocell import fastpool, poolsearch
    cfg = stage18.world("home", True)
    lo, hi = cell.genome_ranges(cfg, "k-forage-bolted")
    cells = [{"arm": "eaters-bolted", "seed": k, "genome": np.clip(stage18.start_genome(cfg, "eaters-bolted") + 0.1 * (hi - lo) * np.random.default_rng(k).standard_normal(len(lo)), lo, hi).tolist()} for k in (1, 2)]
    (tmp_path / stage18.PREY_FILE).write_text(json.dumps({"cells": cells}))
    starts, rules = sample_starts(cfg, "cave", 3, 5), dataclasses.replace(stage18.RULES, eaters=3)
    r = pool.simulate_pools(cfg, starts, rules, stage18.evolved_prey(starts, 3, tmp_path), stage17_look.hunters(np.full(3, pool.SMELL)), seed=6, ticks=200)
    theirs = stage18.opponents(cfg, "hunters-grown", tmp_path)
    mine = cell.decode(cfg, "k-forage-grown", stage18.start_genome(cfg, "hunters-grown")[None])
    for i in range(3):
        which = poolsearch.met(starts.index[i], 2)
        q, _ = fastpool.run_pools(cfg, starts, i, rules, theirs, mine, [fastpool.Team(which, 0)], seed=6, ticks=200, strict=True)
        assert np.allclose(q.eater_fitness[0], r.eater_fitness[i], rtol=0, atol=1e-9) and np.allclose(q.hunter_fitness[0], r.hunter_fitness[i], rtol=0, atol=1e-9)
        other, _ = fastpool.run_pools(cfg, starts, i, rules, theirs, mine, [fastpool.Team(1 - which, 0)], seed=6, ticks=200, strict=True)
        assert not np.allclose(other.eater_fitness[0], r.eater_fitness[i], rtol=0, atol=1e-9)
    assert [poolsearch.met(k, 2) for k in (1, 2, 3)] == [0, 1, 0]


def test_the_yardsticks_and_the_pilot_s_rules(tmp_path, monkeypatch) -> None:
    rows = stage18.yardsticks(tmp_path, 1, True)
    assert [(r["what"], r["world"]) for r in rows] == [(x, w) for x in stage18.YARDSTICKS for w in stage18.TRAINED] and (tmp_path / "yardsticks" / "manifest.json").exists()
    monkeypatch.setattr(stage18, "KEEP_AT", (1, 2))
    monkeypatch.setattr(stage18, "GENERATIONS", 3)
    for arm in ("eaters-bolted", "eaters-grown"):
        stage18.run_phase(arm, 1, tmp_path, 1, True)
    s = stage18.pilot_outcome(tmp_path)
    assert set(s["runs"]) == {"eaters-bolted", "eaters-grown"} and all(set(r["champion_at"]) == {1, 2} and set(r["by_world"]) == set(stage18.TRAINED) for r in s["runs"].values())
    near = {g: all(r["champion_at"][g] >= r["validation"] - stage18.SETTLED for r in s["runs"].values()) for g in (1, 2)}
    assert s["length"] == next((g for g in (1, 2) if near[g]), 3) and all(r["works"] == (r["validation"] >= stage18.WORKS) for r in s["runs"].values())
    for name in ("champion.json", "champion.npy", "generations.csv", "validation.csv", "validation_worlds.csv", "manifest.json"):  # a run its pod's deadline cut
        (tmp_path / stage18.run_dir("eaters-grown", 1) / name).rename(tmp_path / f"kept-{name}")
    cut = stage18.pilot_outcome(tmp_path)
    assert cut["length"] is None and not cut["runs"]["eaters-grown"]["complete"] and cut["runs"]["eaters-grown"]["validation"] == s["runs"]["eaters-grown"]["validation"]


def test_a_finished_run_carried_on_is_the_run_straight_through(tmp_path, monkeypatch) -> None:
    """Amendment A1: a run that ended at two generations goes on to four as if it had never stopped, and what it had is kept."""
    monkeypatch.setattr(stage18, "KEEP_AT", (1, 3))
    straight, carried = tmp_path / "straight", tmp_path / "carried"
    stage18.run_phase("eaters-grown", 1, straight, 1, True, generations=4)
    stage18.run_phase("eaters-grown", 1, carried, 1, True, generations=2)
    d, e = carried / stage18.run_dir("eaters-grown", 1), straight / stage18.run_dir("eaters-grown", 1)
    then = json.loads((d / "champion.json").read_text())
    assert json.loads((d / "manifest.json").read_text())["settings"]["carried_on_from"] is None
    stage18.run_phase("eaters-grown", 1, carried, 1, True, generations=4)
    rows = lambda f: [r.rsplit(",", 1)[0] for r in f.read_text().splitlines()]  # noqa: E731  # all but the seconds a generation took
    assert rows(d / "generations.csv") == rows(e / "generations.csv") and len(rows(d / "generations.csv")) == 5
    assert all((d / f).read_text() == (e / f).read_text() for f in ("champion.json", "validation.csv", "validation_worlds.csv", "champion-at-1.json", "champion-at-3.json"))
    assert json.loads((d / "champion-at-2.json").read_text()) == then and np.array_equal(np.load(d / "mean.npy"), np.load(e / "mean.npy"))
    m = json.loads((d / "manifest.json").read_text())["settings"]
    assert m["carried_on_from"]["generation"] == 2 and m["cma"]["generations"] == 4
    monkeypatch.setattr(stage18, "KEEP_AT", (1, 2, 3))  # the pilot ran before its own end was among these: carrying it on keeps it
    monkeypatch.setattr(stage18, "LENGTHS", {4: (2, 3, 4)})
    monkeypatch.setattr(stage18, "SETTLED", 1.0)  # anything has settled: the least length the rule may choose
    stage18.run_phase("eaters-bolted", 1, carried, 1, True, generations=2)
    assert stage18.pilot_outcome(carried)["length"] is None  # one has gone on and the other has not
    stage18.run_phase("eaters-bolted", 1, carried, 1, True, generations=4)
    assert stage18.pilot_outcome(carried)["length"] == 2


def test_the_two_sides_run_one_after_the_other(tmp_path) -> None:
    """The light-eaters' runs, the prey chosen from them, and a hunters' run that meets it, at the smoke test's sizes."""
    with pytest.raises(SystemExit):  # no prey yet
        stage18.run_phase("hunters-bolted", 1, tmp_path, 1, True)
    for arm in ("eaters-bolted", "eaters-grown"):
        stage18.run_phase(arm, 1, tmp_path, 1, True)
    picked = stage18.choose_prey(tmp_path)["cells"]
    assert [c["arm"] for c in picked] == ["eaters-bolted", "eaters-grown"] and [len(c["genome"]) for c in picked] == [50, 185]
    assert len(stage18.opponents(stage18.world("home", True), "hunters-grown", tmp_path)) == 2
    stage18.run_phase("hunters-bolted", 1, tmp_path, 1, True)
    stage18.run_phase("hunters-grown", 1, tmp_path, 1, True)
    pilot = stage18.pilot_outcome(tmp_path, "hunters")
    assert set(pilot["runs"]) == {"hunters-bolted", "hunters-grown"} and all(r["makes_a_living"] == (r["survival"] >= 0.5) for r in pilot["runs"].values())
    assert (tmp_path / "pilot-summary-hunters.json").exists() and not (tmp_path / "pilot-summary.json").exists()
    stage18.run_phase("hunters-bolted", 11, tmp_path, 1, True)
    again = json.loads((tmp_path / "run" / "hunters-bolted-18131" / "manifest.json").read_text())["settings"]
    assert again["rules"]["passed"] == 0.5 and again["rules"]["reach"] == 5.0 and again["ease_generations"] == 0
    assert set(stage18.pilot_outcome(tmp_path, "hunters", 11)["runs"]) == {"hunters-bolted"} and (tmp_path / "pilot-summary-hunters-2.json").exists()
    stage18.run_phase("hunters-grown", 11, tmp_path, 1, True)
    stage18_look.live(tmp_path / "look", 11, 1, True, tmp_path)
    judged = stage18_look.read(tmp_path / "look", True)
    assert set(judged["cells"]) == {"the start hunter", "hunters-bolted", "hunters-grown"} and [p["number"] for p in judged["predictions"]] == [1, 2, 3, 4, 5]
    assert judged["cells"]["the start hunter"]["less_start"]["mean"] == 0.0 and not judged["cells"]["the start hunter"]["works"]
    marks = stage18.yardsticks(tmp_path, 1, True, "hunters", 11)
    assert (tmp_path / "yardsticks-hunters-2" / "manifest.json").exists()
    marks = stage18.yardsticks(tmp_path, 1, True, "hunters")
    assert [(r["what"], r["world"]) for r in marks] == [(x, w) for x in stage18.HUNTER_YARDSTICKS for w in stage18.TRAINED] and (tmp_path / "yardsticks-hunters" / "manifest.json").exists()
    champ = json.loads((tmp_path / "run" / "hunters-bolted-18031" / "champion.json").read_text())
    assert champ["generation"] > 1  # none while the prey's nose is being eased in
    m = json.loads((tmp_path / "run" / "hunters-bolted-18031" / "manifest.json").read_text())["settings"]
    assert m["ease_generations"] == 1 and json.loads((tmp_path / "run" / "eaters-bolted-18011" / "manifest.json").read_text())["settings"]["ease_generations"] == 0
    assert m["met"] == [["eaters-bolted", 18011], ["eaters-grown", 18021]] and m["searched"] == "hunters" and m["genome_length"] == 50 and m["rules"]["eaters"] == 10
    done = {(r["arm"], r["seed"]) for r in stage18.status(tmp_path) if r["done"]}
    assert done == {("eaters-bolted", 18011), ("eaters-grown", 18021), ("hunters-bolted", 18031), ("hunters-grown", 18041), ("hunters-bolted", 18131), ("hunters-grown", 18141)}
    assert stage10b.TRAINED == stage18.TRAINED
