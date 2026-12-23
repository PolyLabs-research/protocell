"""Stage 16's amendment A1 (experiments/stage16_jump.py; docs/prereg/stage16.md §12): the mends that leave the dark alone."""

from __future__ import annotations

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage10e
from experiments import stage10b_test as test
from experiments import stage16_jump as jump
from experiments import stage16_look as look
from protocell import cell
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import Network, simulate
from tests.test_stage16_look import records  # noqa: F401  # the made-up records, a fixture

CFG = test.test_world("flicker", "grown", True)


def params(n: int):
    return cell.decode(CFG, "fourier1", np.repeat(stage10b.reference_genome()[None], n, axis=0))


def read_all(net, light) -> np.ndarray:
    """The readings of a wall that meets ``light`` (T,) all round, with a small tilt across it, tick by tick."""
    tilt = 1.0 + 0.01 * np.cos(2 * np.pi * np.arange(16) / 16)
    return np.array([net.relative_input(np.tile(x * tilt, (len(net.params), 1))) for x in light])


def test_nothing_changes_nothing() -> None:
    starts = test.starts_for("flicker", True)[1]
    n = len(starts)
    ids, p = [NOISE_CELL_ID] * n, params(n)
    live = lambda make: simulate(CFG, starts, {"controller": "made", "make": make}, seed=5, cell_ids=ids)  # noqa: E731
    plain, same = live(lambda c, q: Network(c, p)), live(lambda c, q: jump.Mended(c, p).mend(jump.levels([{}], q)))
    assert np.array_equal(plain.pos, same.pos) and np.array_equal(plain.fitness, same.fitness)
    old = live(lambda c, q: look.written_controller(c, q).mend(**look.levels([{}], q)))
    new = live(lambda c, q: jump.written_controller(c, q).mend(jump.levels([{}], q)))
    assert np.array_equal(old.pos, new.pos) and np.array_equal(old.fitness, new.fitness)
    other = live(lambda c, q: jump.written_controller(c, q).mend(jump.levels([{"jump": 0.3}], q)))
    assert not np.array_equal(old.pos, other.pos)  # there were clouds


def test_a_jump_is_not_read_and_everything_slower_is() -> None:
    """A cloud comes (to 0.3 at once), stays and goes: with the jump taken out the wall reads what a steady light gives it, tilt and
    all. A light that rises by 2% a tick is read as before."""
    cloud = np.concatenate([np.full(40, 2.0), np.full(40, 0.6), np.full(40, 2.0)])
    raw = read_all(Network(CFG, params(1)), cloud)[:, 0]
    out = read_all(jump.Mended(CFG, params(1)).mend(jump.levels([{"jump": 0.3}], 1)), cloud)[:, 0]
    steady = read_all(Network(CFG, params(1)), np.full(120, 2.0))[:, 0]
    assert raw[40].mean() < -1.0 and raw[80].mean() > 1.0  # the plain cell reads both
    assert np.abs(out.mean(axis=1) - steady.mean(axis=1)).max() < 0.01 and np.abs(np.ptp(out, axis=1) - np.ptp(steady, axis=1)).max() < 0.001
    rise = 0.2 * 1.02 ** np.arange(80)
    assert np.array_equal(read_all(Network(CFG, params(1)), rise), read_all(jump.Mended(CFG, params(1)).mend(jump.levels([{"jump": 0.3}], 1)), rise))


def test_by_day_the_limits_hold_and_the_dark_is_left_alone() -> None:
    mends = [{}, {"limit by day": 0.1}, {"ignore by day": 0.2}]
    net = jump.Mended(CFG, params(3)).mend(jump.levels(mends, 1))
    day = read_all(net, np.concatenate([np.full(5, 2.0), np.full(3, 0.6)]))
    assert day[5, 0].mean() < -1.0 and np.isclose(day[5, 1].mean(), -0.1) and abs(day[5, 2].mean()) < 1e-12
    assert np.allclose(day[5, 1] - day[5, 1].mean(), day[5, 0] - day[5, 0].mean())  # what differs from node to node is left alone
    dark = read_all(jump.Mended(CFG, params(3)).mend(jump.levels(mends, 1)), np.zeros(5))
    assert np.all(dark == np.log(CFG.sense_floor / CFG.level_floor)) and dark[0, 0, 0] < -0.3


def test_the_amendment_runs_end_to_end(tmp_path, records) -> None:  # noqa: F811
    out = tmp_path / "jump"
    look.run_part("skies", tmp_path / "s16", 1, True, records)
    for part in ("choose", "report", "champions"):
        jump.run_part(part, out, 1, True, records)
    s = jump.read(out, True, records, tmp_path / "s16" / "skies" / "per_start.csv")
    assert set(s["families"]) == set(jump.FAMILIES) and s["chosen"]["family"] in jump.FAMILIES and [p["number"] for p in s["predictions"]] == [1, 2, 3, 4, 5, 6]
    assert set(s["cells"]) == set(look.CHAMPIONS) | {look.WRITTEN} and all(set(v) == set(test.TRAINED + stage10e.HELD) for v in s["cells"].values())
    assert len(jump.jobs_for("choose", out, True, records)) == 4 * 3 and len(jump.jobs_for("champions", out, True, records)) == 36
