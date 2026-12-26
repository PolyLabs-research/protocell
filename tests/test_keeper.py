"""Stage 10b's cells (docs/prereg/stage10b.md; protocell/keeper.py): a second system beside the seeker, and six
wirings of the two."""

from __future__ import annotations

import json
from pathlib import Path

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage8
from protocell import cell, cmaes, evolve, keeper
from protocell.evolve import NOISE_CELL_ID
from protocell.sim import Network, simulate
from protocell.world import sample_starts

CFG = stage8.world("home", quick=True)
HARM = CFG.but(overflow_harm=2000.0, damage_threshold=4.0)
N, K = CFG.n_wall, CFG.n_core
PER = N + K
GENERALIST = Path("docs/data/stage8d/extend/fourier1-8219/champion.json")


def seeker(which: int = 5) -> np.ndarray:
    return cell.random_genomes(CFG, "fourier1", 1, np.random.default_rng(which))[0]


def world_for(mode: str, cfg, genome: np.ndarray):
    return cfg.but(seeker=tuple(genome.tolist())) if mode[2:] in keeper.FROZEN else cfg


def life(cfg, mode: str, genome: np.ndarray, starts=None):
    starts = sample_starts(cfg, "cave", 2, 16) if starts is None else starts
    return simulate(cfg, starts, {"controller": "network", "mode": mode, "genomes": np.repeat(genome[None], len(starts), axis=0)}, seed=16,
                    cell_ids=[NOISE_CELL_ID] * len(starts), record=True)


def test_each_wiring_has_the_genes_its_plan_names() -> None:
    layered = {"k-" + w: 301 + 4 * keeper.LAYER for w in keeper.LAYERS}  # stage 13: the master and its readout
    assert {m: keeper.layout(CFG, m).length for m in keeper.MODES} == {"k-apart": 167, "k-wire": 175, "k-bolted": 96, "k-grown": 231,
                                                                         "k-one": 271, "k-master": 301, "k-masterhears": 365, "k-mastershapes": 301,
                                                                         **layered, "k-valve-bolted": 32, "k-valve-grown": 167, "k-forage-bolted": 50, "k-forage-grown": 185,
                                                                         "k-forage6-bolted": 66, "k-forage6-grown": 201}
    masters = {"k-" + w: 2 * PER + (keeper.LAYER if w in keeper.LAYERS else 0) + 4 for w in keeper.MASTERS}
    assert {m: keeper.layout(CFG, m).neurons for m in keeper.MODES} == {**{m: PER + 4 for m in keeper.MODES}, **masters, "k-forage-bolted": PER + 5, "k-forage-grown": PER + 5,
                                                                          "k-forage6-bolted": PER + 6, "k-forage6-grown": PER + 6}
    for m in keeper.MODES:
        lay, (lo, hi) = cell.layout(CFG, m), cell.genome_ranges(CFG, m)
        assert lo.shape == hi.shape == (lay.length,) and np.all(lo < hi)
        assert (lay.alpha.stop - lay.alpha.start) == (0 if m[2:] in keeper.FROZEN else 1)
        if m[2:] not in keeper.FROZEN:
            assert (lo[lay.alpha.start], hi[lay.alpha.start]) == CFG.alpha_range
    with pytest.raises(ValueError):
        keeper.layout(CFG, "k-nothing")


@pytest.mark.parametrize("mode", keeper.MODES)
def test_a_seeker_set_in_any_wiring_lives_its_own_life(mode: str) -> None:
    g = seeker()
    for cfg in (CFG, HARM):  # with the harms on the keeper is given the body, and still says nothing
        mine = world_for(mode, cfg, g)
        assert life(mine, mode, keeper.embed(mine, mode, g)).run_hash() == life(cfg, "fourier1", g).run_hash()


@pytest.mark.skipif(not GENERALIST.exists(), reason="stage 8d's runs are not here")
def test_the_reference_generalist_set_in_the_master_lives_its_own_life() -> None:
    g = np.asarray(json.loads(GENERALIST.read_text())["genome"], dtype=np.float64)
    assert life(HARM, "k-master", keeper.embed(HARM, "k-master", g)).run_hash() == life(HARM, "fourier1", g).run_hash()


def keeper_of(wiring: str) -> tuple:
    """A wiring's keeper: how many neurons, and the name of its genome's block."""
    return (keeper.FORAGER, "forager") if wiring in keeper.FORAGERS else (keeper.FORAGER + 1, "forager6") if wiring in keeper.SIX else (keeper.KEEPER, "keeper")


def talking(mode: str, g: np.ndarray, cfg) -> np.ndarray:
    """The seeker with a keeper that senses the body, and every link the wiring has set to 1."""
    lay, genome = keeper.layout(cfg, mode), keeper.embed(cfg, mode, g)
    size, block = keeper_of(lay.wiring)
    genome[lay.blocks[block]][size * size + 2 * size:] = 3.0  # its weights from the reserve and the damage (and the other sense)
    for name in ("wire", "down", "up", "keeper_in", "keeper_out", "core_body"):
        if name in lay.blocks:
            genome[lay.blocks[name]] = 1.0
    return genome


def test_what_the_keeper_senses_reaches_the_seeker_only_through_a_link() -> None:
    g = seeker()
    alone = life(HARM, "fourier1", g).run_hash()
    for mode in keeper.MODES:
        mine = world_for(mode, HARM, g)
        changed = life(mine, mode, talking(mode, g, mine)).run_hash() != alone
        assert changed == (mode not in ("k-apart",) + tuple("k-" + w for w in keeper.MASTERS)), mode  # a master's two seekers are one here, so its mix changes nothing


def test_the_only_weights_between_the_systems_are_the_wirings_own() -> None:
    rng = np.random.default_rng(3)
    for mode in keeper.MODES:
        cfg = world_for(mode, CFG, seeker())
        lo, hi = cell.genome_ranges(cfg, mode)
        p = cell.decode(cfg, mode, rng.uniform(lo, hi, size=(3, lo.shape[0])))
        m = keeper.layout(cfg, mode).neurons
        assert p.W.shape == (3, m, m) and p.body.shape == (3, m, 2)
        own = np.zeros((m, m), dtype=bool)
        wiring = keeper.wiring_of(mode)
        for a in range(0, PER * (2 if wiring in keeper.MASTERS else 1), PER):  # each seeker's own weights, as one system's cell has them
            own[a:a + PER, a:a + PER] = cell.topology_mask(cfg)
        size, _ = keeper_of(wiring)
        own[m - size:, m - size:] = True
        if wiring in keeper.LAYERED:  # stage 13's fixed layer: from both swimmers' cores, and its own links
            rows = slice(2 * PER, 2 * PER + keeper.LAYER)
            own[rows, N:PER] = own[rows, PER + N:2 * PER] = own[rows, rows] = True
        allowed = own | keeper.free_links(cfg, mode)
        assert not np.any(p.W[:, ~allowed]) and np.all(p.W[:, keeper.free_links(cfg, mode)] != 0.0)
        senses = np.zeros(m, dtype=bool)
        senses[m - size:] = True
        assert (p.nose is None) == (wiring not in keeper.FORAGERS + keeper.SIX) and (p.nose is None or (not np.any(p.nose[:, ~senses]) and np.all(p.nose[:, senses] != 0.0)))
        if mode == "k-one":
            senses[N:PER] = True
        assert not np.any(p.body[:, ~senses]) and np.all(p.body[:, senses] != 0.0)


def test_the_bolted_wiring_keeps_its_seeker() -> None:
    g, other = seeker(), seeker(9)
    cfg = CFG.but(seeker=tuple(g.tolist()))
    lo, hi = cell.genome_ranges(cfg, "k-bolted")
    p = cell.decode(cfg, "k-bolted", np.random.default_rng(4).uniform(lo, hi, size=(2, lo.shape[0])))
    first = cell.decode(CFG, "fourier1", np.repeat(g[None], 2, axis=0))
    assert np.array_equal(p.W[:, :PER, :PER], first.W) and np.array_equal(p.alpha, first.alpha) and np.array_equal(p.gain, first.gain)
    with pytest.raises(ValueError):
        cell.decode(CFG, "k-bolted", np.zeros((1, lo.shape[0])))  # no seeker given
    with pytest.raises(ValueError):
        keeper.embed(cfg, "k-bolted", other)


def test_the_master_mixes_its_two_seekers_beats() -> None:
    a, b = seeker(5), seeker(9)
    lay = keeper.layout(CFG, "k-master")
    genome = keeper.embed(CFG, "k-master", a)
    spot = cell.layout(CFG, "fourier1").alpha.start
    genome[lay.blocks["seeker_b"]] = np.delete(b, spot)
    b_here = b.copy()
    b_here[spot] = a[spot]  # the body has one cilium angle, the first seeker's
    q = keeper.KEEPER * keeper.KEEPER
    genome[lay.blocks["keeper"]][q] = 1.2  # the bias of the master's first neuron: with no input its output stays sigma(1.2)
    both = Network(CFG, cell.decode(CFG, "k-master", genome[None]))
    one, two = Network(CFG, cell.decode(CFG, "fourier1", a[None])), Network(CFG, cell.decode(CFG, "fourier1", b_here[None]))
    rng, mix = np.random.default_rng(1), 1.0 / (1.0 + np.exp(-1.2))
    for t in range(40):
        sensed = rng.uniform(0.0, 2.0, size=(1, N))
        both.body(np.array([0.7]), np.array([0.1]))
        x, y = one.beats(sensed, t), two.beats(sensed, t)
        assert np.allclose(both.beats(sensed, t), y + mix * (x - y), rtol=0, atol=1e-15)
    assert both.reads_body and not one.reads_body


def test_a_forager_with_a_silent_fifth_neuron_is_stage_15s_cell() -> None:
    """Stage 18: a keeper of five, the fifth and the third signal silent, lives the valve's life; and its valves are what they say."""
    assert np.array_equal(keeper.valve_other(np.array([0.0, 0.25, 0.5, 0.625, 0.75, 1.0])), [-1.0, -1.0, 0.0, 0.5, 1.0, 1.0])
    g, rng = seeker(), np.random.default_rng(8)
    for old, new in (("k-valve-bolted", "k-forage-bolted"), ("k-valve-grown", "k-forage-grown")):
        cfg = world_for(old, HARM, g)
        lo, hi = keeper._keeper_ranges(cfg)
        block = 0.3 * rng.uniform(lo, hi)
        block[keeper.KEEPER ** 2] = 2.0  # the first neuron's bias: a keeper that does turn its valve
        lay = keeper.layout(cfg, old)
        genome = keeper.embed(cfg, old, g)
        genome[lay.blocks["keeper"]] = block
        assert life(cfg, new, keeper.forager(cfg, new, g, block)).run_hash() == life(cfg, old, genome).run_hash() != life(cfg, "fourier1", g).run_hash()
        assert np.array_equal(keeper.forager(cfg, new, g), keeper.embed(cfg, new, g))


def test_the_searches_take_a_wirings_genome() -> None:
    rng = np.random.default_rng(2)
    for mode in keeper.MODES:
        g = seeker()
        cfg = world_for(mode, CFG, g)
        start = keeper.embed(cfg, mode, g)
        lo, hi = cell.genome_ranges(cfg, mode)
        back = cmaes.to_genomes(cfg, mode, cmaes.normalised(cfg, mode, start)[None])[0]
        assert np.allclose(back, start, rtol=0, atol=1e-12)
        children = evolve.mutate(cfg, mode, np.repeat(start[None], 4, axis=0), 0.05, rng)
        assert children.shape == (4, lo.shape[0]) and np.all(children >= lo) and np.all(children <= hi)
        far = cmaes.to_genomes(cfg, mode, rng.normal(0.5, 2.0, size=(4, lo.shape[0])))
        assert np.all(far >= lo) and np.all(far <= hi)


def test_a_batch_of_wired_cells_is_its_cells_alone() -> None:
    g = seeker()
    starts = sample_starts(HARM, "cave", 2, 16)
    genomes = np.stack([talking("k-grown", g, HARM), talking("k-grown", seeker(9), HARM)])
    batch = simulate(HARM, starts.take([0, 1, 0, 1]), {"controller": "network", "mode": "k-grown", "genomes": np.repeat(genomes, 2, axis=0)}, seed=16,
                     cell_ids=[NOISE_CELL_ID] * 4, record=True)
    for c in range(2):
        alone = life(HARM, "k-grown", genomes[c], starts)
        for i in range(2):
            assert batch.cell_hash(2 * c + i) == alone.cell_hash(i)


def test_the_shaped_master_mixes_by_a_pattern_around_the_wall() -> None:
    import math
    a, b = seeker(5), seeker(9)
    lay = keeper.layout(CFG, "k-mastershapes")
    genome = keeper.embed(CFG, "k-mastershapes", a)
    spot = cell.layout(CFG, "fourier1").alpha.start
    genome[lay.blocks["seeker_b"]] = np.delete(b, spot)
    b_here = b.copy()
    b_here[spot] = a[spot]
    q = keeper.KEEPER * keeper.KEEPER
    k = genome[lay.blocks["keeper"]].copy()
    k[q:q + 3] = (0.2, 1.5, -2.0)  # the biases of the first three master neurons: with no input their outputs stay put
    genome[lay.blocks["keeper"]] = k
    both = Network(CFG, cell.decode(CFG, "k-mastershapes", genome[None]))
    one, two = Network(CFG, cell.decode(CFG, "fourier1", a[None])), Network(CFG, cell.decode(CFG, "fourier1", b_here[None]))
    sig = lambda v: 1.0 / (1.0 + math.exp(-v))  # noqa: E731
    theta = 2.0 * np.pi * np.arange(N) / N
    mix = np.clip(sig(0.2) + (sig(1.5) - 0.5) * np.cos(theta) + (sig(-2.0) - 0.5) * np.sin(theta), 0.0, 1.0)
    rng = np.random.default_rng(1)
    for t in range(30):
        sensed = rng.uniform(0.0, 2.0, size=(1, N))
        both.body(np.array([0.7]), np.array([0.1]))
        x, y = one.beats(sensed, t), two.beats(sensed, t)
        assert np.allclose(both.beats(sensed, t), y + mix[None, :] * (x - y), rtol=0, atol=1e-12)
    assert not np.allclose(mix, mix[0])  # the mix does vary around the wall
    plain = keeper.embed(CFG, "k-mastershapes", a)
    p0 = cell.decode(CFG, "k-mastershapes", plain[None])
    assert p0.shaped and not cell.decode(CFG, "k-master", keeper.embed(CFG, "k-master", a)[None]).shaped


def test_masterhears_hears_both_swimmers_cores() -> None:
    lay = keeper.layout(CFG, "k-masterhears")
    g = keeper.embed(CFG, "k-masterhears", seeker())
    g[lay.blocks["hear"]] = np.arange(1, 4 * 2 * K + 1, dtype=float) / 100.0
    p = cell.decode(CFG, "k-masterhears", g[None])
    at = lay.neurons - keeper.KEEPER
    hear = np.arange(1, 4 * 2 * K + 1, dtype=float).reshape(4, 2 * K) / 100.0
    assert np.array_equal(p.W[0, at:, N:PER], hear[:, :K]) and np.array_equal(p.W[0, at:, PER + N:2 * PER], hear[:, K:])
    assert not np.any(p.W[0, at:, :N]) and not np.any(p.W[0, at:, PER:PER + N]) and not np.any(p.W[0, :at, at:])


def test_the_valve_is_the_keepers_only_way_in() -> None:
    """Stage 15: the keeper's first neuron sets the sign and size of what the wall takes in, and nothing else crosses."""
    assert np.array_equal(keeper.valve(np.array([0.0, 0.5, 0.625, 0.75, 1.0])), [1.0, 1.0, 0.5, 0.0, -1.0])
    g = seeker()
    for mode in ("k-valve-bolted", "k-valve-grown"):
        cfg = world_for(mode, HARM, g)
        lay, genome = keeper.layout(cfg, mode), keeper.embed(cfg, mode, g)
        p = cell.decode(cfg, mode, genome[None])
        assert p.valve == PER and not np.any(keeper.free_links(cfg, mode)) and not np.any(p.W[0, :PER, PER:]) and not np.any(p.W[0, PER:, :PER])
        net = Network(cfg, p)
        sensed = np.random.default_rng(2).uniform(0.5, 3.0, size=(1, N))
        plain = Network(cfg, cell.decode(cfg, "fourier1", g[None]))
        net.body(np.array([0.5]), np.array([0.0]))
        assert np.array_equal(net.beats(sensed, 0), plain.beats(sensed, 0))  # a silent keeper: the valve is exactly 1
        net.output[0, PER] = 1.0  # the keeper's first neuron full on: the senses reversed on the next tick
        plain.beats(sensed, 1)
        net.body(np.array([0.5]), np.array([0.0]))
        net.beats(sensed, 1)
        assert np.array_equal(net.sensory[0, :N], -plain.sensory[0, :N])
        net.output[0, PER] = 0.75  # three-quarters: blind
        net.body(np.array([0.5]), np.array([0.0]))
        net.beats(sensed, 2)
        assert not np.any(net.sensory[0, :N])

