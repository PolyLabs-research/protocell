"""Stage 10b's cells (docs/prereg/stage10b.md): a second system beside the cell of stages 5 to 9, and six ways of
wiring the two.

The first system, the **seeker**, is the cell as it was: N wall neurons that sense light and beat cilia, and K core
neurons, with fourier1 spokes. The second, the **keeper**, is ``KEEPER`` neurons that sense the cell's own state, its
reserve and its damage, each through a weight of its own. The keeper has no cilia: it can act only through the seeker.
A **wiring** says what may cross between the two. Each is a spoke mode of its own, ``"k-" + wiring``, so the searches,
the simulator and the compiled life take these cells as they take the others.

Neuron indices: wall 0..N-1, core N..N+K-1, keeper N+K..N+K+KEEPER-1; ``W[i, j]`` is the weight to i from j.

The wirings, and the genome of each, block after block in this order:

  ``apart``   no links.                                seeker | keeper
  ``wire``    one keeper neuron (the first) feeds      seeker | keeper | wire (K: to each core neuron)
              every core neuron; nothing comes back.
  ``bolted``  every link between core and keeper,      keeper | down (K x KEEPER: to core j from keeper l) |
              both ways, onto a seeker held fixed       up (KEEPER x K: to keeper l from core j)
              (``Config.seeker``).
  ``grown``   the same links, everything free.         seeker | keeper | down | up
  ``one``     no boundary: the keeper's neurons also   seeker | keeper | down | up | keeper_in (3 KEEPER: wall to
              have spokes to and from the wall, and     keeper, fourier1) | keeper_out (3 KEEPER) | core_body (K x 2)
              the core's also sense the body.
  ``master``  two complete seekers that share the      seeker | seeker_b (a seeker's genome without its cilium
              cell's wall of cilia and its light, and    angle: the body has one) | keeper
              a third network, the master, that reads
              the body and mixes their beats.

with the seeker's block the fourier1 genome of ``protocell.cell`` and the keeper's block its own weights (KEEPER x
KEEPER, to l from l'), biases, log time constants and its weights from the body (KEEPER x 2: the reserve, the damage).

The master's cell has other indices: seeker A's wall and core 0..N+K-1, seeker B's N+K..2(N+K)-1, the master's
neurons after them. Both seekers sense the same light. The beats are B's moved toward A's by the output of the master's
first neuron: ``b + m (a - b)``, so two seekers that beat alike beat so whatever the master says.

Stage 10c's richer masters (docs/prereg/stage10b.md §20), each one change from the master:

  ``masterhears``   the master's neurons also hear both swimmers' cores.   seeker | seeker_b | keeper | hear (KEEPER x 2K)
  ``mastershapes``  the mix varies around the wall: at cilium i it is      seeker | seeker_b | keeper
                    m0 + (m1 - 1/2) cos(theta_i) + (m2 - 1/2) sin(theta_i), kept within 0 and 1, with m0, m1, m2 the
                    outputs of the master's first three neurons.

Stage 13's layered masters (docs/prereg/stage13.md), each the master with ``LAYER`` neurons between the swimmers' cores
and the master, after the second swimmer and before the master (indices 2(N+K) .. 2(N+K)+LAYER-1):

  ``master-ordered``, ``master-critical``, ``master-overdriven``   a fixed random layer: it hears both swimmers' cores
                    and itself through weights drawn once from ``LAYER_SEED``, its own links scaled by a setting (the
                    loop gain at the middle of each neuron's range: 1.0, 2.5, 6.0, calibrated in operation, plan §10);
                    the master hears it through a readout.
                                                                 seeker | seeker_b | keeper | readout (KEEPER x LAYER)
  ``master-noise``  the layer's place filled by noise: each of its neurons follows its own random process, matched in
                    mean, spread and lag-one autocorrelation to one neuron of the critical layer (``noise_spec``).
                                                                 seeker | seeker_b | keeper | readout

Stage 15's valve (docs/prereg/stage15.md): the keeper has no link to the core. Its first neuron's output m sets a valve on
what the wall takes in, ``valve(m)`` = 3 - 4m kept within -1 and +1: as it is for m of a half or less, nothing at
three-quarters, reversed at 1. A silent keeper's m is exactly a half, so the cell is the seeker bit for bit.

  ``valve-bolted``  the valve, onto a seeker held fixed (``Config.seeker``).     keeper
  ``valve-grown``   the valve, everything free.                                    seeker | keeper

Stage 18's forager (docs/prereg/stage18.md): one body plan for both lifeforms of the shared pool (``protocell.pool``). It has
two senses, its food and the other, and stage 15's keeper with a fifth neuron. The first neuron sets the valve on the food's
reading, open at rest, as in stage 15; the fifth sets one on the other's, ``valve_other(m)`` = 4m - 2 kept within -1 and +1,
shut at rest. The keeper reads the reserve, the damage and how near the other is. With the fifth neuron's numbers at zero the
cell is stage 15's, bit for bit; with all of them at zero it is the seeker. Its block: the 25 links among the five, their
biases, their log time constants, and each one's weights from the three signals.

  ``forage-bolted``  onto a seeker held fixed (``Config.seeker``).               forager
  ``forage-grown``   everything free.                                              seeker | forager

A forager may hold a dial on its speed (``protocell.pool.Rules``: ``sprint`` for a hunter, ``dash`` for a light-eater), in its keeper's
third neuron (stage 19's hunters, whose keepers began silent), or in a sixth (stage 20: a light-eater's five are all in use). The sixth
is linked with the other five both ways and told what they are; with its numbers at zero the cell is the forager it was (``widen``),
the dial at 1. Its block: the 36 links among the six, their biases, their log time constants, their weights from the three signals.

  ``forage6-bolted``  onto a seeker held fixed (``Config.seeker``).              forager6
  ``forage6-grown``   everything free.                                             seeker | forager6
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np

from protocell import cell
from protocell.config import Config
from protocell.world import node_angles

SPOKES = "fourier1"  # the seeker's spoke mode
KEEPER = 4  # the second system's neurons
SIGNALS = 2  # what it senses: the reserve, the damage
WIRINGS = ("apart", "wire", "bolted", "grown", "one", "master")
RICHER = ("masterhears", "mastershapes")  # stage 10c's richer masters (docs/prereg/stage10b.md §20)
# stage 13: the scale of each layer's own links, as its loop gain at the middle of every neuron's range, set by how the
# layer operates in the starting cell (plan §10, amendments A1 and A2): the ordered layer at 1.0 operates at a median loop
# gain of 0.544, the critical at 2.5 at 0.992; the over-driven layer at 6.0 is past the critical point, most of its
# neurons pinned (D119). A chaotic layer, in operation above 1, cannot be made of this kind (A1).
LAYERED = {"master-ordered": 1.0, "master-critical": 2.5, "master-overdriven": 6.0}
NOISY = "master-noise"  # stage 13: noise in the layer's place
LAYERS = tuple(LAYERED) + (NOISY,)
VALVED = ("valve-bolted", "valve-grown")  # stage 15: the keeper's first neuron sets a valve on the senses
FORAGERS = ("forage-bolted", "forage-grown")  # stage 18: two senses, a valve on each
SIX = ("forage6-bolted", "forage6-grown")  # stage 20: a forager whose keeper has a sixth neuron, which holds a dial
FROZEN = ("bolted", "valve-bolted", "forage-bolted", "forage6-bolted")  # the wirings that hold their seeker fixed (``Config.seeker``)
MASTERS = ("master",) + RICHER + LAYERS
THROTTLE = 2  # the forager's keeper's third neuron holds the throttle, in a hunter that has one (``protocell.pool.Rules.sprint``)
MODES = tuple(cell.WIRED + w for w in WIRINGS + RICHER + LAYERS + VALVED + FORAGERS + SIX)
FORAGER, FORAGER_SIGNALS = 5, 3  # a forager's keeper: its neurons, and what they are told (the reserve, the damage, how near the other is)
LAYER = 32  # the layer's neurons
LAYER_SEED = 13001  # the layer's fixed weights are drawn once from this seed
LAYER_IN = 4.0  # the scale of the weights from the swimmers' cores: each is normal with spread LAYER_IN / sqrt(2K)
LAYER_TAUS = (1.0, 60.0)  # the layer's time constants, spread evenly in logarithm between these, in ticks
NOISE_SPEC = Path(__file__).resolve().parent.parent / "docs" / "data" / "stage13" / "noise.json"  # master-noise's processes
BLOCKS = {"apart": ("seeker", "keeper"), "wire": ("seeker", "keeper", "wire"), "bolted": ("keeper", "down", "up"),
          "grown": ("seeker", "keeper", "down", "up"), "one": ("seeker", "keeper", "down", "up", "keeper_in", "keeper_out", "core_body"),
          "master": ("seeker", "seeker_b", "keeper"), "masterhears": ("seeker", "seeker_b", "keeper", "hear"),
          "mastershapes": ("seeker", "seeker_b", "keeper"), **{w: ("seeker", "seeker_b", "keeper", "readout") for w in LAYERS},
          "valve-bolted": ("keeper",), "valve-grown": ("seeker", "keeper"), "forage-bolted": ("forager",), "forage-grown": ("seeker", "forager"),
          "forage6-bolted": ("forager6",), "forage6-grown": ("seeker", "forager6")}


@dataclass(frozen=True)
class Layout:
    """Where each block of a wiring's genome sits. ``alpha`` is the cilium angle's gene, an empty slice where the
    seeker is held fixed."""

    mode: str
    wiring: str
    n_wall: int
    n_core: int
    blocks: Dict[str, slice]
    alpha: slice
    length: int
    neurons: int


def wiring_of(mode: str) -> str:
    if mode not in MODES:
        raise ValueError(f"unknown wiring {mode!r}; one of {MODES}")
    return mode[len(cell.WIRED):]


def _sizes(cfg: Config) -> Dict[str, int]:
    k, seeker = cfg.n_core, cell.layout(cfg, SPOKES).length
    return {"seeker": seeker, "seeker_b": seeker - 1, "keeper": KEEPER * KEEPER + 2 * KEEPER + KEEPER * SIGNALS, "wire": k, "down": k * KEEPER,
            "up": KEEPER * k, "keeper_in": 3 * KEEPER, "keeper_out": 3 * KEEPER, "core_body": k * SIGNALS,
            "hear": KEEPER * 2 * k, "readout": KEEPER * LAYER, "forager": FORAGER * (FORAGER + 2 + FORAGER_SIGNALS),
            "forager6": (FORAGER + 1) * (FORAGER + 1 + 2 + FORAGER_SIGNALS)}


def layout(cfg: Config, mode: str) -> Layout:
    wiring = wiring_of(mode)
    sizes, blocks, at = _sizes(cfg), {}, 0
    for name in BLOCKS[wiring]:
        blocks[name] = slice(at, at + sizes[name])
        at += sizes[name]
    a = cell.layout(cfg, SPOKES).alpha.start
    alpha = slice(blocks["seeker"].start + a, blocks["seeker"].start + a + 1) if "seeker" in blocks else slice(0, 0)
    per = cfg.n_wall + cfg.n_core
    neurons = 2 * per + (LAYER if wiring in LAYERS else 0) + KEEPER if wiring in MASTERS else per + (FORAGER if wiring in FORAGERS else FORAGER + 1 if wiring in SIX else KEEPER)
    return Layout(mode, wiring, cfg.n_wall, cfg.n_core, blocks, alpha, at, neurons)


def _keeper_ranges(cfg: Config) -> Tuple[np.ndarray, np.ndarray]:
    lo, hi = np.full(_sizes(cfg)["keeper"], cfg.weight_range[0]), np.full(_sizes(cfg)["keeper"], cfg.weight_range[1])
    taus = slice(KEEPER * KEEPER + KEEPER, KEEPER * KEEPER + 2 * KEEPER)
    lo[taus], hi[taus] = cfg.log_tau_range
    return lo, hi


def genome_ranges(cfg: Config, mode: str) -> Tuple[np.ndarray, np.ndarray]:
    """The lower and upper bound of every gene: the seeker's as they were; the keeper's weights and biases, its
    weights from the body and every link in ``weight_range``; its log time constants in ``log_tau_range``."""
    lay = layout(cfg, mode)
    lo, hi = np.empty(lay.length), np.empty(lay.length)
    lo[:], hi[:] = cfg.weight_range
    s_lo, s_hi = cell.genome_ranges(cfg, SPOKES)
    a = cell.layout(cfg, SPOKES).alpha.start
    for name, sl in lay.blocks.items():
        if name == "seeker":
            lo[sl], hi[sl] = s_lo, s_hi
        elif name == "seeker_b":
            lo[sl], hi[sl] = np.delete(s_lo, a), np.delete(s_hi, a)
        elif name == "keeper":
            lo[sl], hi[sl] = _keeper_ranges(cfg)
        elif name in ("forager", "forager6"):
            f = FORAGER if name == "forager" else FORAGER + 1
            taus = slice(sl.start + f * f + f, sl.start + f * f + 2 * f)
            lo[taus], hi[taus] = cfg.log_tau_range
    return lo, hi


def _keeper_parts(block: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """A keeper's block ``(P, .)`` as its weights ``(P, KEEPER, KEEPER)``, biases, time constants and weights from the body."""
    p, q = block.shape[0], KEEPER * KEEPER
    return (block[:, :q].reshape(p, KEEPER, KEEPER), block[:, q:q + KEEPER], np.exp(block[:, q + KEEPER:q + 2 * KEEPER]),
            block[:, q + 2 * KEEPER:].reshape(p, KEEPER, SIGNALS))


def decode(cfg: Config, mode: str, genomes: np.ndarray) -> cell.Params:
    """Genomes ``(P, G)`` to the networks they encode: the seeker's weights where they were, and the rest zero but
    where the wiring has a link."""
    lay = layout(cfg, mode)
    genomes = np.asarray(genomes, dtype=np.float64)
    if genomes.ndim != 2 or genomes.shape[1] != lay.length:
        raise ValueError(f"a {mode} genome has {lay.length} numbers; got shape {genomes.shape}")
    p, n, k = genomes.shape[0], cfg.n_wall, cfg.n_core
    per, m, b = n + k, lay.neurons, lay.blocks
    if "seeker" in b:
        first = cell.decode(cfg, SPOKES, genomes[:, b["seeker"]])
    else:
        if cfg.seeker is None:
            raise ValueError(f"the {lay.wiring} wiring holds its seeker fixed: give it as Config.seeker")
        first = cell.decode(cfg, SPOKES, np.repeat(np.asarray(cfg.seeker, dtype=np.float64)[None], p, axis=0))
    W, bias, tau, body = np.zeros((p, m, m)), np.zeros((p, m)), np.ones((p, m)), np.zeros((p, m, SIGNALS))
    W[:, :per, :per], bias[:, :per], tau[:, :per] = first.W, first.bias, first.tau
    if lay.wiring in FORAGERS + SIX:
        f = FORAGER if lay.wiring in FORAGERS else FORAGER + 1
        block, q, nose = genomes[:, b["forager" if f == FORAGER else "forager6"]], f * f, np.zeros((p, m))
        W[:, per:, per:], bias[:, per:], tau[:, per:] = block[:, :q].reshape(p, f, f), block[:, q:q + f], np.exp(block[:, q + f:q + 2 * f])
        signals = block[:, q + 2 * f:].reshape(p, f, FORAGER_SIGNALS)
        body[:, per:, :], nose[:, per:] = signals[:, :, :SIGNALS], signals[:, :, SIGNALS]
        return cell.Params(W, bias, tau, first.gain, first.alpha, body=body, valve=per, nose=nose, valve2=per + FORAGER - 1, dial=per + (THROTTLE if f == FORAGER else FORAGER))
    kw, kb, kt, kbody = _keeper_parts(genomes[:, b["keeper"]])
    at = m - KEEPER  # the keeper's (or the master's) neurons come last
    W[:, at:, at:], bias[:, at:], tau[:, at:], body[:, at:, :] = kw, kb, kt, kbody
    if lay.wiring in MASTERS:
        a = cell.layout(cfg, SPOKES).alpha.start
        second = cell.decode(cfg, SPOKES, np.insert(genomes[:, b["seeker_b"]], a, first.alpha, axis=1))  # the body's one cilium angle
        W[:, per:2 * per, per:2 * per], bias[:, per:2 * per], tau[:, per:2 * per] = second.W, second.bias, second.tau
        if "hear" in b:  # masterhears: to each master neuron from each swimmer's core, the first's then the second's
            hear = genomes[:, b["hear"]].reshape(p, KEEPER, 2 * k)
            W[:, at:, n:per], W[:, at:, per + n:2 * per] = hear[:, :, :k], hear[:, :, k:]
        noise = {}
        if lay.wiring in LAYERS:  # stage 13: the layer, fixed, or noise in its place; the master hears it through the readout
            lo = 2 * per
            rows = slice(lo, lo + LAYER)
            if lay.wiring in LAYERED:
                w_in, w_rec, b_layer, t_layer = layer(k, LAYERED[lay.wiring])
                W[:, rows, n:per], W[:, rows, per + n:2 * per], W[:, rows, rows] = w_in[:, :k], w_in[:, k:], w_rec
                bias[:, rows], tau[:, rows] = b_layer, t_layer
            else:
                spec = noise_spec()
                noise = {"noise_at": lo, "noise_mean": spec["mean"], "noise_a": spec["a"], "noise_c": spec["c"]}
            W[:, at:, rows] = genomes[:, b["readout"]].reshape(p, KEEPER, LAYER)
        return cell.Params(W, bias, tau, first.gain, first.alpha, body=body, wall2=per, gain2=second.gain, mixer=at,
                           shaped=lay.wiring == "mastershapes", **noise)
    if "wire" in b:
        W[:, n:per, at] = genomes[:, b["wire"]]
    if "down" in b:
        W[:, n:per, at:] = genomes[:, b["down"]].reshape(p, k, KEEPER)
        W[:, at:, n:per] = genomes[:, b["up"]].reshape(p, KEEPER, k)
    if "keeper_in" in b:
        spokes, theta = cell.layout(cfg.but(n_core=KEEPER), SPOKES), node_angles(cfg)
        W[:, at:, :n] = cell._spoke_weights(spokes, genomes[:, b["keeper_in"]], theta)
        W[:, :n, at:] = np.transpose(cell._spoke_weights(spokes, genomes[:, b["keeper_out"]], theta), (0, 2, 1))
        body[:, n:per, :] = genomes[:, b["core_body"]].reshape(p, k, SIGNALS)
    return cell.Params(W, bias, tau, first.gain, first.alpha, body=body, valve=at if lay.wiring in VALVED else None)


def valve_other(m: np.ndarray) -> np.ndarray:
    """Stage 18's valve on the other sense, for a neuron's output ``m``: 4m - 2 kept within -1 and +1, shut at a half."""
    return np.minimum(np.maximum(4.0 * m - 2.0, -1.0), 1.0)


def throttle(m: np.ndarray, most: float) -> np.ndarray:
    """A hunter's hold on its own speed, for a neuron's output ``m``: what the way it makes is multiplied by, anything from
    nothing (m at a quarter or less) through 1 (a half, where a silent neuron stands) to ``most`` (three-quarters or more)."""
    return np.minimum(np.maximum(4.0 * m - 1.0, 0.0), 1.0) + (most - 1.0) * np.minimum(np.maximum(4.0 * m - 2.0, 0.0), 1.0)


def widen(params: cell.Params, bias: float = 0.0, near: float = 0.0) -> cell.Params:
    """Foragers with one keeper neuron more, which holds the dial on their speed and which nothing else hears. Silent, it leaves
    them the cells they were, the dial at 1. Set by hand it has a bias, and a weight from how near the other is."""
    m = params.bias.shape[1]

    def grow(a: np.ndarray, fill: float = 0.0) -> np.ndarray:
        return np.concatenate([a, np.full(a.shape[:1] + (1,) + a.shape[2:], fill)], axis=1)
    W = np.zeros((len(params), m + 1, m + 1))
    W[:, :m, :m] = params.W
    out = replace(params, W=W, bias=grow(params.bias), tau=grow(params.tau, 1.0), body=grow(params.body), nose=grow(params.nose), dial=m)
    out.bias[:, m], out.nose[:, m] = bias, near
    return out


def sixth(block: np.ndarray) -> np.ndarray:
    """A forager's keeper block (50 numbers) as one of six neurons (66): the same five, and a silent sixth."""
    f, s, block = FORAGER, FORAGER_SIGNALS, np.asarray(block, dtype=np.float64)
    if block.shape != (f * (f + 2 + s),):
        raise ValueError("a forager's keeper has 50 numbers")
    links, signals = np.zeros((f + 1, f + 1)), np.zeros((f + 1, s))
    links[:f, :f], signals[:f] = block[:f * f].reshape(f, f), block[f * f + 2 * f:].reshape(f, s)
    return np.concatenate([links.ravel(), block[f * f:f * f + f], [0.0], block[f * f + f:f * f + 2 * f], [0.0], signals.ravel()])


def forager(cfg: Config, mode: str, seeker: np.ndarray, keeper_block: Optional[np.ndarray] = None) -> np.ndarray:
    """A forager's genome that is stage 15's cell and nothing more: ``seeker``, with ``keeper_block`` (stage 15's 32 numbers;
    none: a silent keeper) as its first four neurons, and the fifth silent."""
    lay = layout(cfg, mode)
    if lay.wiring not in FORAGERS:
        raise ValueError(f"{lay.wiring} is not a forager")
    g = np.zeros(lay.length)
    if "seeker" in lay.blocks:
        g[lay.blocks["seeker"]] = seeker
    elif cfg.seeker is None or not np.array_equal(np.asarray(cfg.seeker), np.asarray(seeker)):
        raise ValueError(f"the {lay.wiring} wiring's seeker is Config.seeker")
    if keeper_block is not None:
        w, b, t, s = _keeper_parts(np.asarray(keeper_block, dtype=np.float64)[None])
        block, q = np.zeros(FORAGER * (FORAGER + 2 + FORAGER_SIGNALS)), FORAGER * FORAGER
        links, signals = np.zeros((FORAGER, FORAGER)), np.zeros((FORAGER, FORAGER_SIGNALS))
        links[:KEEPER, :KEEPER], signals[:KEEPER, :SIGNALS] = w[0], s[0]
        block[:q], block[q:q + KEEPER], block[q + 2 * FORAGER:] = links.ravel(), b[0], signals.ravel()
        block[q + FORAGER:q + FORAGER + KEEPER] = np.asarray(keeper_block)[KEEPER * KEEPER + KEEPER:KEEPER * KEEPER + 2 * KEEPER]  # the genes themselves, not their exponentials' logarithms
        g[lay.blocks["forager"]] = block
    return g


def valve(m: np.ndarray) -> np.ndarray:
    """Stage 15's valve for a keeper neuron's output ``m``: 3 - 4m kept within -1 and +1."""
    return np.minimum(np.maximum(3.0 - 4.0 * m, -1.0), 1.0)


@lru_cache(maxsize=None)
def _layer_base(k: int) -> Tuple[np.ndarray, np.ndarray]:
    """The layer's fixed weights before scaling: from the swimmers' 2K core neurons (LAYER x 2K, spread 1 / sqrt(2K)),
    and among its own neurons (LAYER x LAYER, spread 1 / sqrt(LAYER)), drawn once from ``LAYER_SEED``."""
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy=LAYER_SEED)))
    w_in = rng.standard_normal((LAYER, 2 * k)) / np.sqrt(2 * k)
    w_rec = rng.standard_normal((LAYER, LAYER)) / np.sqrt(LAYER)
    return w_in, w_rec


def layer(k: int, gain: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Stage 13's fixed layer at loop gain ``gain``: its weights from the cores (LAYER x 2K, to row from column, the
    first swimmer's core then the second's), its own weights scaled so that the largest real part of the eigenvalues of
    W/4 (each neuron's slope at the middle of its range) is ``gain``, its biases (each neuron at the middle of its range
    when every core neuron and every layer neuron outputs 1/2) and its time constants."""
    base_in, base_rec = _layer_base(k)
    w_in = LAYER_IN * base_in
    w_rec = base_rec * (4.0 * gain / float(np.linalg.eigvals(base_rec).real.max()))
    b_layer = -0.5 * (w_in.sum(axis=1) + w_rec.sum(axis=1))
    t_layer = np.exp(np.linspace(np.log(LAYER_TAUS[0]), np.log(LAYER_TAUS[1]), LAYER))
    return w_in, w_rec, b_layer, t_layer


@lru_cache(maxsize=None)
def _noise_spec_cached(path: str) -> Dict[str, np.ndarray]:
    data = json.loads(Path(path).read_text())
    mean, sd, a = (np.asarray(data[key], dtype=np.float64) for key in ("mean", "sd", "a"))
    if not (mean.shape == sd.shape == a.shape == (LAYER,)) or (np.abs(a) >= 1.0).any():
        raise ValueError(f"{path} is not a noise spec for {LAYER} neurons")
    return {"mean": mean, "a": a, "c": sd * np.sqrt(1.0 - a * a)}


def noise_spec(path: Optional[Path] = None) -> Dict[str, np.ndarray]:
    """master-noise's processes, one a layer neuron: x <- mean + a (x - mean) + c xi, with xi of mean 0 and variance 1
    (uniform), so x has the given mean, spread sd = c / sqrt(1 - a^2) and lag-one autocorrelation a. Measured from the
    critical layer in the starting cell before any run (experiments/stage13.py, part noise-spec)."""
    target = NOISE_SPEC if path is None else Path(path)
    if not target.exists():
        raise ValueError(f"master-noise needs its measured spec, {target}: run stage 13's part noise-spec first")
    return _noise_spec_cached(str(target))


def embed(cfg: Config, mode: str, seeker: np.ndarray) -> np.ndarray:
    """The genome of a wiring's cell that is ``seeker`` and nothing more: the keeper's weights, its weights from the
    body and every link zero (its time constants 1 tick). Such a cell lives the seeker's life bit for bit (tested);
    a search may start from it. For ``bolted`` the seeker is the world's (``Config.seeker``) and must be this one."""
    lay = layout(cfg, mode)
    seeker = np.asarray(seeker, dtype=np.float64)
    if seeker.shape != (cell.layout(cfg, SPOKES).length,):
        raise ValueError("a seeker is one fourier1 genome")
    g = np.zeros(lay.length)
    if "seeker" in lay.blocks:
        g[lay.blocks["seeker"]] = seeker
    elif cfg.seeker is None or not np.array_equal(np.asarray(cfg.seeker), seeker):
        raise ValueError(f"the {lay.wiring} wiring's seeker is Config.seeker")
    if "seeker_b" in lay.blocks:
        g[lay.blocks["seeker_b"]] = np.delete(seeker, cell.layout(cfg, SPOKES).alpha.start)
    return g


def free_links(cfg: Config, mode: str) -> np.ndarray:
    """Which weights cross between the two systems in this wiring, ``(M, M)`` bool, to row from column (the master's
    cell has none: its systems meet only in the mix; masterhears's are its links from the swimmers' cores). The tests and
    the readings use it."""
    lay = layout(cfg, mode)
    n, per, m = cfg.n_wall, cfg.n_wall + cfg.n_core, lay.neurons
    mask = np.zeros((m, m), dtype=bool)
    at = m - KEEPER
    if lay.wiring == "wire":
        mask[n:per, at] = True
    if lay.wiring in ("bolted", "grown", "one"):
        mask[n:per, at:] = True
        mask[at:, n:per] = True
    if lay.wiring == "masterhears":
        mask[at:, n:per] = True
        mask[at:, per + n:2 * per] = True
    if lay.wiring in LAYERS:  # stage 13: the readout, from the layer to the master
        mask[at:, 2 * per:2 * per + LAYER] = True
    if lay.wiring == "one":
        mask[at:, :n] = True
        mask[:n, at:] = True
    return mask
