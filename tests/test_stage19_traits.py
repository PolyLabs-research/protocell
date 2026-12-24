"""The free look at a hunter's characteristics (experiments/stage19_traits.py)."""

from __future__ import annotations

import json

import protocell  # noqa: F401
import numpy as np

from experiments import stage18, stage19_traits as traits
from protocell import cell, keeper


def test_the_dial_set_by_hand_asks_for_what_it_says() -> None:
    """Told how strong the scent is, the throttle's neuron settles where the two speeds were asked for; and today's hunter is today's."""
    cfg = stage18.world("home", True)
    for far, near, most in ((1.0, 2.0, 2.0), (0.5, 2.0, 2.0), (0.5, 1.0, 2.0), (0.5, 3.0, 3.0)):
        p = cell.decode(cfg, traits.MODE, traits.hand(cfg, **traits.dial(far, near, most))[None])
        at = p.valve + keeper.THROTTLE
        for told, want in ((0.3, far), (0.8, near)):
            m = 1.0 / (1.0 + np.exp(-(p.bias[0, at] + p.body[0, at, 1] * told)))
            assert abs(keeper.throttle(m, most) - want) < 0.05 * want, (far, near, told)
    for u in (1.5, 2.0):
        p = cell.decode(cfg, traits.MODE, traits.hand(cfg, **traits.held(u, 2.0))[None])
        assert abs(keeper.throttle(1.0 / (1.0 + np.exp(-p.bias[0, p.valve + keeper.THROTTLE])), 2.0) - u) < 1e-9
    assert np.array_equal(traits.hand(cfg), stage18.start_genome(cfg, "hunters-grown"))


def test_the_look_runs_end_to_end(tmp_path) -> None:
    traits.main(["--quick", "--workers", "2", "--out", str(tmp_path)])
    table = json.loads((tmp_path / "summary.json").read_text())
    assert [(t["group"], t["setting"]) for t in table] == [(g, s) for g, s, _, _ in traits.SETTINGS] and len({(t["group"], t["setting"]) for t in table}) == len(table)
    assert (tmp_path / "manifest.json").exists() and all(0.0 <= t["lived"] <= 1.0 for t in table)
