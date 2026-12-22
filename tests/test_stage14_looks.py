"""Stage 14's two looks (experiments/stage14_looks.py; docs/prereg/stage14.md), at the smoke test's sizes."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b
from experiments import stage14_looks as looks
from protocell import cell
from protocell.sim import Network

CFG = stage10b.world("home", "grown", True)
N, M = CFG.n_wall, CFG.n_wall + CFG.n_core


def written(p: int, **over):
    params = cell.decode(CFG, "fourier1", np.repeat(stage10b.reference_genome()[None], p, axis=0))
    w = {"write_in": np.zeros((p, M)), "sense": np.ones(p), "beat": np.ones(p), "flip": np.zeros(p), "hurt": np.full(p, 0.3), "off": np.zeros(p)}
    w.update(over)
    return looks.Written(CFG, params, w["write_in"], w["sense"], w["beat"], w["flip"], w["hurt"], w["off"]), Network(CFG, params)


def test_the_signal_is_the_body_rules() -> None:
    w, _ = written(2, off=np.array([0.0, 1.0]))
    seen = []
    for e, d in ((0.5, 0.0), (0.5, 0.31), (0.5, 0.0), (0.985, 0.0), (0.97, 0.0), (0.955, 0.0)):
        w.body(np.full(2, e), np.full(2, d))
        seen.append(bool(w.low[0]))
        assert not w.low[1]  # a life that is off is never written
    # unhurt and feeding: off; hurt: on; full: on, and on until the reserve has fallen 0.02 below full
    assert seen == [False, True, False, True, True, False]


def test_each_write_does_what_its_name_says() -> None:
    rng = np.random.default_rng(3)
    wire = np.zeros((4, M))
    wire[3, N:] = 2.0
    w, plain = written(4, beat=np.array([1.0, 0.5, 1.0, 1.0]), flip=np.array([0.0, 0.0, 1.0, 0.0]), sense=np.array([1.0, 1.0, 1.0, -1.0]), write_in=wire)
    for tick in range(3):  # the signal off: the written cell is the plain network, bit for bit
        sensed = rng.uniform(0.1, 5.0, size=(4, N))
        w.body(np.full(4, 0.5), np.zeros(4))
        plain_b = plain.beats(sensed, tick).copy()
        assert np.array_equal(w.beats(sensed, tick), plain_b) and np.array_equal(w.y, plain.y)
    sensed = rng.uniform(0.1, 5.0, size=(4, N))
    w.body(np.full(4, 0.5), np.full(4, 0.5))  # hurt: the signal on
    plain_b = plain.beats(sensed, 3).copy()
    got = w.beats(sensed, 3)
    assert np.array_equal(got[0], plain_b[0])  # a neutral write changes nothing
    assert np.array_equal(got[1], 0.5 * plain_b[1])  # the beats halved
    assert np.array_equal(got[2], np.roll(plain_b[2], N // 2))  # each cilium beats as the one opposite would
    assert np.array_equal(w.sensory[3, :N], -plain.sensory[3, :N])  # the senses reversed
    assert np.array_equal(w.extra[3, N:], np.full(CFG.n_core, 2.0)) and not np.any(w.extra[:3])  # the core's write, on its own life only
    assert np.array_equal(w.output[:3], plain.output[:3])  # a write to the beats leaves the network's own state alone


def test_the_candidates_are_the_plans() -> None:
    c = looks.candidates(CFG, wire=np.arange(1.0, 9.0))
    assert len(c) == 55 and c[0]["site"] == "untouched" and c[0]["off"]
    counts = {s: sum(1 for x in c if x["site"] == s) for s in looks.SITES}
    assert counts == {"senses": 4, "wall": 8, "core neuron": 32, "core wire": 4, "beats": 6}
    full = next(x for x in c if x["name"] == "D100's wire x 1.0, hurt at 0.3")
    assert np.array_equal(full["write_in"][N:], np.arange(1.0, 9.0)) and not np.any(full["write_in"][:N])
    assert {x["hurt"] for x in c[1:]} == set(looks.HURTS)


def test_a_linear_reader_recovers_a_linear_rule() -> None:
    rng = np.random.default_rng(5)
    x = rng.normal(size=(400, 3)) * np.array([1.0, 10.0, 0.1]) + 5.0
    y = x @ np.array([[2.0], [-0.3], [7.0]]) + 1.5
    mu, sd, beta = looks._fit_linear(x[:300], y[:300], np.ones(300))
    assert np.allclose(looks._apply(x[300:], mu, sd, beta), y[300:], atol=0.05)


def test_the_looks_run_end_to_end(tmp_path) -> None:
    looks.run_sockets(tmp_path, 1, True)
    looks.run_readers(tmp_path, 1, True)
    s = looks.read(tmp_path, True, bars_root=tmp_path / "no-bars")  # also checks the untouched written cell against the plain network
    assert s["sockets"]["check"]["untouched_is_plain"] and set(s["sockets"]["sites"]) == set(looks.SITES)
    assert [p["number"] for p in s["predictions"]] == list(range(1, 12))
    assert set(s["readers"]) == {c[0] for c in looks.CELLS}
    g = s["readers"]["generalist 8219"]
    assert {"the cell now", "the cell with ten minutes", "summaries now", "summaries with ten minutes"} <= set(g)
    assert len(g["the cell now"]["confusion"]) == 4 and 0.0 <= g["the cell now"]["world"] <= 1.0
    assert json.loads((tmp_path / "summary.json").read_text())["predictions"][0]["number"] == 1


def test_the_follow_up_runs_end_to_end(tmp_path) -> None:
    looks.run_confirm(tmp_path, 1, True)
    s = looks.read_confirm(tmp_path, True, bars_root=tmp_path / "no-bars")
    assert set(s["cells"]) == {"8219 untouched", "8219 written", "8224 untouched", "8224 written"}
    assert "8224 written vs 8219 written" in s["pairs"] and all(w in s["cells"]["8219 written"] for w in looks.TRAINED)
    rows = looks._rows(tmp_path / "confirm" / "per_start.csv")
    assert len(rows) == 4 * 4 * 4  # four worlds, two cells each untouched and written, the smoke test's four reporting starts

