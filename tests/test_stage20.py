"""Stage 20's searches and how they are judged (experiments/stage20.py, experiments/stage20_look.py; docs/prereg/stage20.md)."""

from __future__ import annotations

import dataclasses
import json

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage19, stage20, stage20_after, stage20_look as look, stage20_traits
from protocell import cell, fastpool, keeper, pool
from protocell.world import sample_starts

FIELDS = [f.name for f in dataclasses.fields(pool.PoolResult)]
NETWORK = ("W", "bias", "tau", "gain", "alpha", "body", "nose")
STAGE_19 = (stage19.DEFAULT_OUT / "after" / "motion" / "motion.json").exists()  # a pod's checkout is without it


def with_cells(root):
    """Stage 20's light-eater and hunter, for runs that write elsewhere."""
    root.mkdir(parents=True, exist_ok=True)
    (root / stage20.CELLS_FILE).write_text((stage20.DEFAULT_OUT / stage20.CELLS_FILE).read_text())
    return root


def test_the_arms_their_seeds_and_their_rules() -> None:
    assert [stage20.seed_for(a, 1) for a in stage20.ARMS] == [20011, 20021, 20031] and stage20.run_name("run:hide-bolted:1") == "run/hide-bolted-20021"
    hide, twin = stage20.parts_of("hide-grown")[0], stage20.parts_of("twin-grown")[0]
    assert hide == stage20.parts_of("hide-bolted")[0] and twin == stage19.DIAL  # the pool the hunter was left in
    assert {k: v for k, v in hide.__dict__.items() if v != twin.__dict__[k]} == {"hush": 1.0, "dash": 2.0}  # what is of its own, and nothing else
    with pytest.raises(SystemExit):
        stage20.parts_of("twin-bolted")


def test_a_silent_sixth_neuron_is_the_light_eater_it_was() -> None:
    """The three arms begin as one network; the two wirings of six decode to the same; and a silent sixth is ``keeper.widen``'s."""
    cfg = stage20.world("home", True)
    five = cell.decode(cfg, stage20.FIVE, stage20.start_genome(cfg, "twin-grown")[None])
    grown, bolted = (cell.decode(cfg, stage20.parts_of(a)[2], stage20.start_genome(cfg, a)[None]) for a in ("hide-grown", "hide-bolted"))
    wide = keeper.widen(five)
    for p in (grown, bolted):
        assert all(np.array_equal(getattr(p, k), getattr(wide, k)) for k in NETWORK) and (p.valve, p.valve2, p.dial) == (wide.valve, wide.valve2, wide.dial) == (24, 28, 29)
    g = np.random.default_rng(3).standard_normal(66)
    a, b = cell.decode(cfg, "k-forage6-bolted", g[None]), stage20.decoded(cfg, stage20.whole(cfg, "hide-bolted", g))
    assert all(np.array_equal(getattr(a, k), getattr(b, k)) for k in NETWORK)
    assert a.W[0, 29, 24:].any() and a.W[0, 24:, 29].any()  # the sixth hears the others and is heard
    lo, hi = cell.genome_ranges(cfg, "k-forage6-grown")
    taus = slice(135 + 36 + 6, 135 + 36 + 12)
    assert len(lo) == 201 and np.array_equal(np.stack([lo, hi])[:, taus], np.repeat(np.array(cfg.log_tau_range)[:, None], 6, axis=1)) and lo[135] == cfg.weight_range[0]


def test_the_first_steps_are_what_the_probe_gave() -> None:
    for arm, step in stage20.FIRST_STEPS.items():
        path = stage20.DEFAULT_OUT / "step-probe" / arm / "summary.json"
        if not path.exists():
            pytest.skip("a checkout without the probe")
        assert json.loads(path.read_text())["first_step"] == step and np.allclose(stage20.scales(stage20.world("home", True), arm, 0.02) * 0.02, step)
    assert set(stage20.FIRST_STEPS) == set(stage20.ARMS)


def test_the_cells_are_the_stages_before_s() -> None:
    who = stage20.cells(stage20.DEFAULT_OUT)
    assert who["light_eater"]["seed"] == 18121 and who["hunter"]["seed"] == 19011
    path = stage19.DEFAULT_OUT / stage19.run_dir("dial-grown", 1) / "champion.json"
    if path.exists():
        assert json.loads(path.read_text())["genome"] == who["hunter"]["genome"]


def test_by_hand_it_is_the_look_s_best(tmp_path) -> None:
    cfg = stage20.world("home", True)
    p, wide = stage20.decoded(cfg, stage20.by_hand(cfg)), keeper.widen(stage20.decoded(cfg, stage20.start_genome(cfg, "twin-grown")), *stage20_traits.dial(1.0, 0.0, stage20_traits.SOONER))
    assert all(np.array_equal(getattr(p, k), getattr(wide, k)) for k in NETWORK)


def test_the_two_engines_live_the_same_first_ticks() -> None:
    """The judge's reference and the searches' pool, with the light-eater hiding by hand."""
    cfg = stage20.world("home", True)
    starts, rules = sample_starts(cfg, "cave", 1, 5), dataclasses.replace(stage20.HIDE, reach=1500.0)
    a = stage20.on_the_reference(cfg, starts, rules, stage20.by_hand(cfg), stage20.DEFAULT_OUT, 6)
    b, _ = fastpool.run_pools(cfg, starts, 0, rules, stage20.decoded(cfg, stage20.by_hand(cfg)), stage20.opponents(cfg, stage20.DEFAULT_OUT), [fastpool.Team(0, 0)], seed=6)
    assert a.catches[0] == b.catches[0] > 0 and np.allclose(a.eater_fitness, b.eater_fitness, atol=1e-5) and np.allclose(a.hunter_fitness, b.hunter_fitness, atol=1e-5)


def test_the_stage_runs_end_to_end(tmp_path, monkeypatch) -> None:
    root = with_cells(tmp_path / "out")
    monkeypatch.setattr(stage20, "FIRST_STEPS", {})
    with pytest.raises(SystemExit):
        stage20.run_phase("twin-grown", 1, root, 1, True)  # no first step yet
    assert stage20.step_probe("hide-bolted", root, 1, True)["first_step"] in stage20.PROBE_STEPS[:2]
    monkeypatch.setattr(stage20, "FIRST_STEPS", {"hide-grown": 0.005, "hide-bolted": 0.01, "twin-grown": 0.005})
    for arm in stage20.ARMS:
        stage20.run_phase(arm, 1, root, 1, True)
        m = json.loads((root / stage20.run_dir(arm, 1) / "manifest.json").read_text())["settings"]
        assert m["met"] == [["dial-grown", 19011]] and "18121" in m["start"] and m["rules"]["sprint"] == 2.0 and m["searched"] == "eaters"
        assert (m["rules"]["hush"], m["rules"]["dash"], m["genome_length"]) == {"hide-grown": (1.0, 2.0, 201), "hide-bolted": (1.0, 2.0, 66), "twin-grown": (0.0, 1.0, 185)}[arm]
    assert [r["arm"] for r in stage20.status(root)] == list(stage20.ARMS) and all(r["done"] for r in stage20.status(root))
    rows = stage20.yardsticks(root, 1, True)
    assert {(r["what"], r["hunted"]) for r in rows} == set(stage20.YARDSTICKS)
    if not STAGE_19:
        pytest.skip("the judge needs stage 19's look at how its hunter's keeper stands")
    for part in ("live", "fit", "held"):
        look.main(["--part", part, "--quick", "--workers", "1", "--out", str(root)])
    told = look.read(root, True)
    assert set(told["light_eaters"]) == set(look.WHO) and told["light_eaters"][look.HUSHED]["less_began"]["mean"] == 0.0 and list(told["guesses"]) == [f"G{k}" for k in range(1, 10)]
    assert set(told["marks"]) == {look.OWN, look.MORE, look.WORKING} and set(told["held"]) == {*stage20.ARMS, look.HUNTER} and look.DIAL_HELD not in told["held"]["twin-grown"]
    assert all(abs(x - 1.0) < 1e-12 or x == 0.0 for who in (look.AS_IT_IS, look.HUSHED, "twin-grown") for x in told["light_eaters"][who]["dial"])  # no dial, or one at rest
    for part in ("smelled", "meets", "kernels"):
        stage20_after.go(part, root, 1, True)
    after = stage20_after.read(root, True)
    assert len(after["meets"]) == 6 and "dial-grown 19011" in after["meets"] and set(after["smelled"]) == {"hide-grown", "hide-bolted"} and abs(sum(after["time"]["hide-grown"]) - 1.0) < 1e-9


def test_a_held_neuron_says_one_thing_and_the_rest_are_as_they_were() -> None:
    cfg = stage20.world("home", True)
    p = stage20.decoded(cfg, stage20.start_genome(cfg, "hide-grown") + 0.1 * np.random.default_rng(5).standard_normal(201))
    q = look.still(p, {"food": 0.62, "dial": 0.31, "other": 0.4}, ("dial",))
    assert abs(1.0 / (1.0 + np.exp(-q.bias[0, 29])) - 0.31) < 1e-12 and not q.W[0, 29].any() and not q.body[0, 29].any() and q.nose[0, 29] == 0.0
    assert np.array_equal(q.W[0, :29], p.W[0, :29]) and np.array_equal(q.bias[0, :29], p.bias[0, :29]) and p.W[0, 29].any()


def test_the_parts_are_swapped_whole_and_the_marks_mean_what_they_say(tmp_path) -> None:
    root, cfg, rng = with_cells(tmp_path / "out"), stage20.world("home", True), np.random.default_rng(4)
    for arm in ("hide-grown", "hide-bolted"):
        d = root / stage20.run_dir(arm, 1)
        d.mkdir(parents=True)
        g = stage20.start_genome(cfg, arm)
        (d / "champion.json").write_text(json.dumps({"genome": (g + 0.1 * rng.standard_normal(len(g))).tolist()}))
        for f in ("generations.csv", "validation_worlds.csv"):
            (d / f).write_text("generation\n1\n")
    c, sw, kp = look.swapped(cfg, root), slice(0, 135), slice(135, 201)
    began, grown, bolted = c[look.HUSHED], c["hide-grown"], c["hide-bolted"]
    assert np.array_equal(bolted[sw], began[sw]) and not np.array_equal(grown[sw], began[sw]) and np.array_equal(began, stage20.start_genome(cfg, "hide-grown"))
    for name, a, b in ((look.ITS_SWIMMER, grown, began), (look.ITS_KEEPER, began, grown), (look.CROSSED, grown, bolted)):
        assert np.array_equal(c[name][sw], a[sw]) and np.array_equal(c[name][kp], b[kp]), name
    f = {k: np.full(8, v) for k, v in {look.GROWN: 0.9, look.ITS_SWIMMER: 0.4, look.ITS_KEEPER: 0.5, look.BOLTED: 0.6, look.CROSSED: 0.7, look.HUSHED: 0.1}.items()}
    assert [round(float(d.mean()), 9) for d in look.three(f).values()] == [0.2, 0.1, 0.1]
    d = np.arange(1.0, 401.0)
    assert np.array_equal(np.abs(look.coin(d, 1)), d) and abs(look.coin(d, 1).mean()) < 40.0 < d.mean() and not np.array_equal(look.coin(d, 1), look.coin(d, 2))
