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


def test_the_second_turn_s_hunter_and_prey(tmp_path) -> None:
    """The hunter that made a living, as it is or with its keeper silent and set by hand, among the light-eater that got away from it."""
    cfg = stage18.world("home", True)
    champion = lambda arm: np.asarray(json.loads((stage18.DEFAULT_OUT / stage18.run_dir(arm, 11) / "champion.json").read_text())["genome"])  # noqa: E731
    prey, whole = traits.both_of(cfg, 2, traits.AS_IT_IS, {}, stage18.DEFAULT_OUT)
    assert np.array_equal(prey.W, cell.decode(cfg, traits.MODE, champion("eaters-grown")[None]).W) and np.array_equal(whole.W, cell.decode(cfg, traits.MODE, champion("hunters-grown")[None]).W)
    _, silent = traits.both_of(cfg, 2, "its keeper silent", {}, stage18.DEFAULT_OUT)
    n = cfg.n_wall + cfg.n_core
    assert np.array_equal(silent.W[:, :n, :n], whole.W[:, :n, :n]) and not silent.W[:, n:].any() and not silent.bias[:, n:].any()  # its swimmer, and nothing else
    traits.main(["--turn", "2", "--quick", "--workers", "2", "--out", str(tmp_path)])
    table = json.loads((tmp_path / "summary.json").read_text())
    assert [(t["group"], t["setting"]) for t in table] == [(g, s) for g, s, _, _ in traits.SETTINGS_2]
