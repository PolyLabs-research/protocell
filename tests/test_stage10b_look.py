"""The looks at stage 10b's pilot (experiments/stage10b_look.py; docs/prereg/stage10b.md §13)."""

from __future__ import annotations

import protocell  # noqa: F401
import numpy as np

from experiments import stage10b, stage10b_look as look
from protocell import cell, keeper
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import simulate
from protocell.world import sample_starts

CFG = stage10b.world("home", "grown", quick=True)


def wired(seed: int = 3) -> np.ndarray:
    lo, hi = cell.genome_ranges(CFG, "k-grown")
    return np.random.default_rng(seed).uniform(lo, hi)


def run(spec, starts):
    return simulate(CFG, starts, spec, seed=5, cell_ids=[NOISE_CELL_ID] * len(starts), ticks=600)


def test_the_switch_always_on_is_the_cell_and_always_off_is_the_cell_with_its_links_cut() -> None:
    g, starts = wired(), sample_starts(CFG, "cave", 3, 5)
    genomes = np.repeat(g[None], 3, axis=0)
    params = cell.decode(CFG, "k-grown", genomes)
    ones = np.ones(3)

    def made(always: float):
        return {"controller": "made", "make": lambda c, p: look.Switched(c, params, 2 * ones, 0 * ones, 2 * ones, ones, always * ones)}

    whole = run({"controller": "network", "mode": "k-grown", "genomes": genomes}, starts)
    lay = keeper.layout(CFG, "k-grown")
    cut = g.copy()
    cut[lay.blocks["down"]] = 0.0
    severed = run({"controller": "network", "mode": "k-grown", "genomes": np.repeat(cut[None], 3, axis=0)}, starts)
    on, off = run(made(1.0), starts), run(made(0.0), starts)
    assert np.allclose(on.pos, whole.pos, atol=1e-6) and np.allclose(on.fitness, whole.fitness, atol=1e-9)
    assert np.allclose(off.pos, severed.pos, atol=1e-6) and np.allclose(off.fitness, severed.fitness, atol=1e-9)
    assert float(np.abs(whole.pos - severed.pos).max()) > 1e-4  # the links did something


def test_the_switch_opens_when_the_cell_is_full_or_hurt_and_keeps_its_band() -> None:
    params = cell.decode(CFG, "k-grown", np.repeat(wired()[None], 4, axis=0))
    s = look.Switched(CFG, params, np.full(4, 0.9), np.full(4, 0.1), np.full(4, 0.5), np.full(4, 2.0), np.array([-1.0, -1.0, 1.0, 0.0]))
    s.body(np.array([0.95, 0.5, 0.5, 0.95]), np.array([0.0, 0.6, 0.0, 0.9]))
    assert s.gate.tolist() == [2.0, 2.0, 2.0, 0.0]  # full; hurt; always on; always off
    s.body(np.array([0.85, 0.5, 0.5, 0.5]), np.zeros(4))
    assert s.gate.tolist() == [2.0, 0.0, 2.0, 0.0]  # still within its band; healed
    s.body(np.array([0.79, 0.5, 0.5, 0.5]), np.zeros(4))
    assert s.gate.tolist() == [0.0, 0.0, 2.0, 0.0]  # below the band it feeds again
    assert len(look.switch_settings()) == 18 and look.switch_settings()[0]["always"] == 1.0


def test_the_genes_are_grouped_whole() -> None:
    for mode in ("k-grown", "k-apart"):
        groups = look.gene_groups(CFG, mode)
        every = np.sort(np.concatenate(list(groups.values())))
        assert np.array_equal(every, np.arange(keeper.layout(CFG, mode).length)) and groups["keeper's senses of the body"].size == 8


def test_a_wire_says_a_constant_to_the_core_or_a_sense_of_the_body() -> None:
    said = np.arange(8.0) - 3.0
    p = cell.decode(CFG, "k-wire", look.wire_genome(CFG, said, (0.0, 8.0), -1.6)[None])
    n, per = CFG.n_wall, CFG.n_wall + CFG.n_core
    assert np.array_equal(p.W[0, n:per, per], said) and not np.any(p.W[0, n:per, per + 1:]) and not np.any(p.W[0, per:, :])
    assert p.bias[0, per] == -1.6 and p.body[0, per].tolist() == [0.0, 8.0] and not np.any(p.body[0, per + 1:])
    quiet = cell.decode(CFG, "k-wire", look.wire_genome(CFG, np.zeros(8))[None])
    assert quiet.bias[0, per] == 8.0 and not np.any(quiet.W[0, n:per, per:])  # nothing said: the reference as it is
    starts = look.at_the_mouth(CFG, 4, 7)
    assert len(starts) == 4 and np.all(np.abs(starts.phase - CFG.day_ticks // 4) < CFG.day_ticks // 8)


def test_cutting_the_senses_leaves_everything_else() -> None:
    for mode in ("k-grown", "k-one"):
        lo, hi = cell.genome_ranges(CFG, mode)
        g = np.random.default_rng(5).uniform(lo, hi)
        a, b = cell.decode(CFG, mode, g[None]), cell.decode(CFG, mode, look.deafened(CFG, mode, g)[None])
        assert not np.any(b.body) and np.any(a.body)
        assert np.array_equal(a.W, b.W) and np.array_equal(a.bias, b.bias) and np.array_equal(a.tau, b.tau)


def test_one_sense_can_be_cut_alone() -> None:
    for mode in ("k-grown", "k-one"):
        lo, hi = cell.genome_ranges(CFG, mode)
        g = np.random.default_rng(6).uniform(lo, hi)
        full = cell.decode(CFG, mode, g[None]).body
        for which, kept in (("reserve", 1), ("damage", 0)):
            b = cell.decode(CFG, mode, look.deafened(CFG, mode, g, which)[None]).body
            assert not np.any(b[..., 1 - kept]) and np.array_equal(b[..., kept], full[..., kept])
