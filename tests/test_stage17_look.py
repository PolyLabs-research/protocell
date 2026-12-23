"""Stage 17's look (experiments/stage17_look.py; docs/prereg/stage17.md) end to end at the smoke test's sizes."""

from __future__ import annotations

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b_test as test
from experiments import stage17_look as look
from protocell import pool


def test_the_alarm_distances_and_the_pools_are_the_plans() -> None:
    assert abs(look.level_at(150.0) - 8.0) < 1e-12 and abs(look.level_at(400.0) - 3.6) < 1e-12
    assert (look.RULES.eaters, look.RULES.hunters, look.RULES.reach, look.RULES.passed, look.RULES.scent_range) == (10, 1, 2.0, 0.1, 300.0)
    s = look.pools_of("home", False, look.REPORTING)
    many = [j["share"] for j in look.jobs_for("living", None, False, None) if j["what"] == "30 light-eaters"]
    assert many == [(i, 5) for i in range(5)]  # every pool once, in five shares
    assert list(s.index) == list(range(51, 101)) and np.array_equal(s.pos, test.starts_for("home", False)[1].pos[:50])


def test_the_look_runs_end_to_end(tmp_path) -> None:
    for part in ("living", "choose", "alarms"):
        look.run_part(part, tmp_path, 1, True)
    t = look.load(tmp_path / "living" / "per_pool.csv")
    assert {s for w, s in t if w == "spot"} == set(pool.HUNTERS) | {look.NOT_ANY} and {s for w, s in t if w == "home"} == set(pool.HUNTERS) | {look.NOT_ANY} | set(look.VARIANTS)
    assert not t[("home", look.NOT_ANY)]["catches"].any() and np.all(t[("home", look.NOT_ANY)]["hunter_lived"] == -1)
    s = look.read(tmp_path, True)
    assert [p["number"] for p in s["predictions"]] == list(range(1, 9)) and set(s["works"]) == set(pool.WRITES) and s["chosen"]["best"] in pool.WRITES
    assert len(s["alarms"]) == 4 * len(test.TRAINED) and all(v["pools"] == 2 for v in s["alarms"].values())
