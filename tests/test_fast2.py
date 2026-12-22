"""The compiled life for stage 10's world and stage 10b's cells (protocell/fast2.py; docs/prereg/stage10b.md §9):
under the C library's maths it is the reference bit for bit, for every wiring, with and without the harms."""

from __future__ import annotations

import math

import protocell  # noqa: F401
import numpy as np
import pytest

from experiments import stage10a
from protocell import cell, evolve, fast, keeper
from protocell.rng import stream
from protocell.sim import simulate
from protocell.world import clamp, mouth_position, sample_starts
from tools import make_fast2

SAME = ("fitness", "light_soaked", "mean_beat", "survived", "death_tick", "death_cause", "final_energy", "final_damage", "pos", "heading")
MODES = ("fourier1",) + keeper.MODES


def world_for(mode: str, name: str, harm: str):
    cfg = stage10a.world(name, harm, quick=True)
    if mode[2:] in keeper.FROZEN:
        cfg = cfg.but(seeker=tuple(cell.random_genomes(cfg, "fourier1", 1, stream(4, "genomes"))[0].tolist()))
    return cfg


def genomes_for(cfg, mode: str, n: int, seed: int = 5) -> np.ndarray:
    lo, hi = cell.genome_ranges(cfg, mode)
    return stream(seed, "genomes").uniform(lo, hi, size=(n, lo.shape[0]))


def reference(cfg, starts, mode, genomes, seed, ticks=None):
    return simulate(cfg, starts, {"controller": "network", "mode": mode, "genomes": genomes}, seed=seed, cell_ids=[evolve.NOISE_CELL_ID] * len(starts),
                    ticks=ticks)


@pytest.fixture(scope="module")
def compiled():
    """Both kernels compiled before any test replaces numpy's functions (Numba reads numpy's while it compiles)."""
    for mode, harm in (("fourier1", "none"), ("k-master", "both")):
        cfg = world_for(mode, "home", harm)
        fast.simulate_network(cfg, sample_starts(cfg, "cave", 1, 1), mode, genomes_for(cfg, mode, 1), seed=1, ticks=2)


@pytest.fixture
def c_library_maths(compiled, monkeypatch):
    """numpy's exp, log, sin and cos replaced by the C library's, element by element (tests/test_fast.py)."""
    def each(f):
        def g(x, *args, **kwargs):
            x = np.asarray(x, dtype=np.float64)
            return np.array([f(float(v)) for v in x.ravel()], dtype=np.float64).reshape(x.shape)
        return g
    for name in ("exp", "log", "sin", "cos"):
        monkeypatch.setattr(np, name, each(getattr(math, name)))


def test_the_second_kernel_is_what_its_generator_writes() -> None:
    assert make_fast2.TARGET.read_text() == make_fast2.generated()


@pytest.mark.parametrize("mode", MODES)
def test_strict_it_is_the_reference_bit_for_bit(c_library_maths, mode: str) -> None:
    seed, ticks = 7, 500
    causes = set()
    for name, harm in (("home", "both"), ("flicker", "both"), ("spot", "both"), ("shaded", "both"), ("home", "overflow"), ("home", "none")):
        if mode == "fourier1" and harm == "none":
            continue  # the first kernel's, and its own tests'
        cfg = world_for(mode, name, harm)
        starts = sample_starts(cfg, "cave", 4, seed)
        genomes = genomes_for(cfg, mode, len(starts))
        ref = reference(cfg, starts, mode, genomes, seed, ticks)
        got = fast.simulate_network(cfg, starts, mode, genomes, seed=seed, ticks=ticks, strict=True)
        for k in SAME:
            assert np.array_equal(getattr(got, k), getattr(ref, k)), (name, harm, k)
        causes |= set(ref.death_cause.tolist())
    assert 0 in causes


def test_a_full_cell_burns_on_both_engines_alike(c_library_maths) -> None:
    """Overflow harm at work: full cells set down at the mouth at noon, in a world whose harm is quick."""
    seed = 7
    for mode in ("fourier1", "k-grown", "k-master"):
        cfg = world_for(mode, "fixed mouth", "none").but(overflow_harm=2000.0)
        drawn = sample_starts(cfg, "cave", 8, seed)
        noon = int(np.argmin(np.abs(drawn.phase - cfg.day_ticks // 4)))  # the start nearest noon holds a full reserve
        starts = drawn.take([noon] * 6)
        starts = starts.with_pos(clamp(cfg, mouth_position(cfg, starts.phase)))
        genomes = genomes_for(cfg, mode, len(starts))
        ref = reference(cfg, starts, mode, genomes, seed, 900)
        got = fast.simulate_network(cfg, starts, mode, genomes, seed=seed, ticks=900, strict=True)
        for k in SAME:
            assert np.array_equal(getattr(got, k), getattr(ref, k)), (mode, k)
        assert 2 in set(ref.death_cause.tolist()), mode  # some burnt


def test_a_life_run_in_pieces_is_the_life_run_whole(compiled) -> None:
    cfg = world_for("k-one", "home", "both")
    starts = sample_starts(cfg, "cave", 3, 5)
    params = cell.decode(cfg, "k-one", genomes_for(cfg, "k-one", 3))
    tracks = [fast.build_track(cfg, starts, i, 5, ticks=700) for i in range(3)]
    whole = fast.run_lives(cfg, params, tracks, range(3), range(3))
    parted = fast.run_lives(cfg, params, tracks, range(3), range(3), pieces=97)
    for k in fast.Lives.__dataclass_fields__:
        assert np.array_equal(getattr(parted, k), getattr(whole, k)), k


def test_the_searches_jobs_run_a_wiring_on_this_engine(compiled) -> None:
    cfg = world_for("k-grown", "home", "both")
    starts = sample_starts(cfg, "cave", 2, 3)
    genomes = genomes_for(cfg, "k-grown", 3)
    job = {"cfg": cfg, "mode": "k-grown", "seed": 3, "starts": starts, "start": 1, "genomes": genomes}
    got, ref = fast.train_job(job), evolve.train_job(job)
    assert set(got) == set(ref) and all(np.asarray(got[k]).shape == np.asarray(ref[k]).shape for k in ref)
    assert np.allclose(got["fitness"], ref["fitness"], atol=0.05)  # the two engines' library functions differ in a last bit


def test_the_other_forms_refuse_this_world_and_these_cells(compiled) -> None:
    cfg = world_for("k-grown", "home", "both")
    starts = sample_starts(cfg, "cave", 1, 1)
    with pytest.raises(ValueError, match="double precision"):
        fast.simulate_network(cfg, starts, "k-grown", genomes_for(cfg, "k-grown", 1), seed=1, ticks=2, precision="single")
    with pytest.raises(ValueError, match="double precision"):
        fast.simulate_network(cfg, starts, "fourier1", genomes_for(cfg, "fourier1", 1), seed=1, ticks=2, device="cuda")
    with pytest.raises(ValueError, match="double precision"):
        fast.simulate_network(cfg.but(overflow_harm=0.0), starts, "k-grown", genomes_for(cfg, "k-grown", 1), seed=1, ticks=2, precision="single")
