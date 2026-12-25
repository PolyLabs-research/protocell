"""The free look at what a light-eater might be given of its own (experiments/stage20_traits.py)."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage19, stage20_traits as traits
from protocell import keeper


def test_the_dial_set_by_hand_asks_for_what_it_says() -> None:
    """Told how near the hunter smells, the sixth neuron settles where the speeds were asked for; and only that neuron is set."""
    cfg = stage19.world("home", True)
    for far, near, at in ((1.0, 2.0, traits.CLOSE), (1.0, 1.5, traits.CLOSE), (1.0, 0.0, traits.CLOSE), (1.0, 0.0, traits.SOONER), (1.5, 1.5, traits.CLOSE)):
        plain, p = traits.light_eaters(cfg, [None, traits.dial(far, near, at)], stage19.DEFAULT_OUT)
        for told, want in zip(at, (far, near)):
            m = 1.0 / (1.0 + np.exp(-(p.bias[0, p.dial] + p.nose[0, p.dial] * told)))
            assert abs(keeper.throttle(m, traits.MOST) - want) < 0.03, (far, near, told)
        assert p.dial == 29 and np.array_equal(p.bias[0, :29], plain.bias[0, :29]) and np.array_equal(p.W, plain.W) and not p.W[0, :, 29].any() and not p.W[0, 29].any()
        assert keeper.throttle(1.0 / (1.0 + np.exp(-plain.bias[0, 29])), traits.MOST) == 1.0  # not set, it is at rest


def test_the_guesses_compare_what_they_say() -> None:
    """Made-up pools: every setting's score is its place in the list, and a hunter lives in the first half of them."""
    names = [(g, s) for g, s, _, _ in traits.SETTINGS]
    rows = [{"group": g, "setting": s, "world": w, "pool": i, "score": 0.01 * k, "hunter_lived": int(k < 6)} for k, (g, s) in enumerate(names) for w in ("a", "b") for i in range(4)]
    at = {s: 0.01 * k for k, (_, s) in enumerate(names)}
    got = traits.guesses(rows)
    assert got["G1"] == (0.0, 100.0) and got["G5"] == pytest.approx((0.18, 0.0))
    assert got["G2"] == pytest.approx((at["as today far off, twice when near, and sooner (900 R)"] - at["8 times"], 0.0))
    assert got["G3"] == pytest.approx((at[f"all of it, and {traits.STOPS_SOONER}"] - at["all of it"], at[traits.STOPS_SOONER]))
    assert got["G4"] == pytest.approx((at["as today far off, twice when near, and sooner (900 R)"] - at["always twice"], 0.0))


def test_both_parts_run_end_to_end(tmp_path) -> None:
    if not (stage19.DEFAULT_OUT / stage19.run_dir(*traits.HUNTER) / "champion.json").exists():
        pytest.skip("a checkout without stage 19's runs")
    for part in ("engines", "look"):
        traits.main(["--part", part, "--quick", "--workers", "1", "--out", str(tmp_path)])
        assert (tmp_path / part / "manifest.json").exists()
    table = json.loads((tmp_path / "look" / "summary.json").read_text())
    assert len(table) == len(traits.SETTINGS) + 1 and table[0]["less_as_it_is"]["mean"] == 0.0 and table[-1]["hunter"] == -1.0 and len({(t["group"], t["setting"]) for t in table}) == len(table)
