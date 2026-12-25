"""The shared pool (docs/prereg/stage17.md §2): light-eaters, and hunters whose only food is them, living in one pool, on
the reference simulator's own parts (its light, its cilia and motion, its energy and damage, its network).

A tick, in order: every cell senses at the pose the tick begins with; every cell moves; the light feeds and harms the
light-eaters, and those that starve or burn die; each light-eater still alive whose centre is within ``reach`` of a
hunter's is eaten by the nearest; each hunter pays for the tick and gains ``passed`` of what it ate, and starves at
nothing; every dead cell's place is taken by a newborn, which acts from the next tick. So the numbers hold.

A pool is a start of the study's (its hour, its sky, its number): the start's own cell is the pool's first light-eater,
with the start's own luck, so a pool of one light-eater and no hunter is the life ``simulate`` gives that start, bit for bit
(tested). Everything else a pool needs (the others' places, the newborns') comes from its own stream, so a pool is the
same alone or in a batch.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

import numpy as np

from protocell import keeper
from protocell.cell import Params, sigmoid
from protocell.config import Config
from protocell.energy import damage_step, energy_step, overflow, start_reserve
from protocell.evolve import NOISE_CELL_ID
from protocell.motion import cilia_motion, move
from protocell.rng import stream
from protocell.sim import BURNT, STARVED, STREAM_MOTION, STREAM_SENSORS, CellNoise, Network
from protocell.world import Sky, Starts, daylight, lifetimes, node_light, node_normals

EATEN = 3  # with STARVED (1) and BURNT (2): how a light-eater ends
STREAM_POOL, STREAM_SCENT = "pool", "scent"
HUNTER_ID = 100_000  # added to the noise's cell id: a hunter's luck is its own


@dataclass(frozen=True)
class Rules:
    """The rules of a shared pool, as the plan proposes them."""

    eaters: int = 10
    hunters: int = 1
    scent_peak: float = 10.0  # a cell's scent at distance d is scent_peak / (1 + (d / scent_range)^2), as the light falls off
    scent_range: float = 300.0
    reach: float = 2.0  # the centres are this near: the two bodies touch
    passed: float = 0.1  # the share of the eaten one's reserve that the hunter gains
    hunter_start: float = 0.5
    nose: float = 1.0  # how strongly the light-eaters smell the hunters, as a share: a search may ease it in (docs/prereg/stage18.md §13)
    # What a hunter may have of its own. As these stand it has nothing: it is its prey's twin but for its food.
    sprint: float = 1.0  # it holds a throttle, a push along the way it is swimming, as a tail gives: that way times anything from 0 to this, its spin as it was, swimming's cost times the square; at 1 it has none
    stir: float = 0.0  # its other sense is the water its prey stir, not the light: one at top speed is worth this much at no distance; at 0 it has no such sense
    stir_range: float = 300.0  # and that much less with distance, as scent is
    told_scent: bool = False  # its keeper is told how strong its prey's scent is (x / (1 + x)), where a light-eater's is told its harm
    store: float = 1.0  # its full reserve, in its prey's
    upkeep: float = 1.0  # its costs, in its prey's
    girth: float = 1.0  # its radius, R: how far apart its wall senses
    # And a light-eater (stage 20).
    hush: float = 0.0  # the share of its scent that it gives off only by swimming: at 1 one that lies still gives off none, one at a body's top speed as much as ever, and one that is faster more
    dash: float = 1.0  # it holds a dial on its speed, as a hunter may: anything from 0 to this, at the square of swimming's cost; at 1 it has none


# --- the cells ---------------------------------------------------------------------------------------------------------------

class Reading:
    """A field read as the wall reads the light (``Network.relative_input``): each node against the wall's own recent level,
    kept apart from every other reading's."""

    def __init__(self, cfg: Config, population: int) -> None:
        self.tau, self.floor, self.level_floor = float(cfg.adapt_tau), float(cfg.sense_floor), float(cfg.level_floor)
        self.level, self.fresh = np.zeros(population), np.ones(population, dtype=bool)

    def begin(self, rows: np.ndarray) -> None:
        self.fresh[rows] = True

    def __call__(self, sensed: np.ndarray) -> np.ndarray:
        x = np.maximum(sensed, 0.0)
        mean = x.mean(axis=1)
        self.level = np.where(self.fresh, mean, self.level)
        self.fresh[:] = False
        out = np.log((x + self.floor) / (self.level[:, None] + self.level_floor))
        self.level = self.level + (mean - self.level) / self.tau
        return out


class PoolCell(Network):
    """A network cell whose place may be taken by a newborn: ``begin`` gives those rows a new cell's state."""

    def __init__(self, cfg: Config, params: Params) -> None:
        super().__init__(cfg, params)
        if not self.relative:
            raise ValueError("the shared pool's cells sense relative light")
        self.fresh = np.ones(len(params), dtype=bool)

    def begin(self, rows: np.ndarray) -> None:
        self.y[rows] = 0.0
        self.output[rows] = sigmoid(self.y[rows] + self.params.bias[rows])
        self.fresh[rows] = True

    def relative_input(self, sensed: np.ndarray) -> np.ndarray:
        if self.fresh.any():  # a new cell's level starts at its first reading
            mean = np.maximum(sensed, 0.0).mean(axis=1)
            self.level = mean.copy() if self.level is None else np.where(self.fresh, mean, self.level)
            self.fresh[:] = False
        return super().relative_input(sensed)


NONE, LEAVE, SHUT, FLEE, BOTH = range(5)
WRITES = {"leave": LEAVE, "shut": SHUT, "flee": FLEE, "both": BOTH}


class Eater(PoolCell):
    """The first lifeform, with an exact alarm written in (plan §5): while the hunters' scent at its wall is at least
    ``alarm`` (P,), its ``write`` (P,) is done to what the wall is told. With ``NONE`` it cannot smell them at all."""

    smells = True

    def __init__(self, cfg: Config, params: Params, write: np.ndarray, alarm: np.ndarray) -> None:
        super().__init__(cfg, params)
        self.write, self.alarm = np.asarray(write), np.asarray(alarm, dtype=np.float64)
        self.smells = bool((self.write != NONE).any())
        self.scent = Reading(cfg, len(params))
        self.on = np.zeros(len(params), dtype=bool)
        self.nose = np.zeros((len(params), cfg.n_wall))

    def begin(self, rows: np.ndarray) -> None:
        super().begin(rows)
        self.scent.begin(rows)

    def smell(self, true: np.ndarray, sensed: np.ndarray) -> None:
        self.on = (true.mean(axis=1) >= self.alarm) & (self.write != NONE)
        self.nose = self.scent(sensed)

    def told(self, drive: np.ndarray) -> np.ndarray:
        if not self.smells or not self.on.any():
            return drive
        w = np.where(self.on, self.write, NONE)[:, None]
        return np.select([w == LEAVE, w == SHUT, w == FLEE, w == BOTH], [-drive, np.zeros_like(drive), -self.nose, drive - self.nose], drive)


SMELL, LIGHT, NOTHING, STILL = range(4)
HUNTERS = {"smells": SMELL, "goes for the light": LIGHT, "told nothing": NOTHING, "lies still": STILL}


class Hunter(PoolCell):
    """The second lifeform: the same cell, its wall reading the light-eaters' scent (``SMELL``); and beside it, one that reads
    the light as they do, one told nothing, and one that never beats."""

    def __init__(self, cfg: Config, params: Params, kind: np.ndarray) -> None:
        super().__init__(cfg, params)
        self.kind = np.asarray(kind)

    def told(self, drive: np.ndarray) -> np.ndarray:
        return np.where((self.kind == NOTHING)[:, None], 0.0, drive)

    two_senses = False

    def hunt(self, scent: np.ndarray, light: np.ndarray, tick: int) -> np.ndarray:
        beats = self.beats(np.where((self.kind == LIGHT)[:, None], light, scent), tick)
        return np.where((self.kind == STILL)[:, None], 0.0, beats)


class Forager(PoolCell):
    """Stage 18's cell (``protocell.keeper``), one body plan for either lifeform: its wall takes in its food's reading through
    the first valve and the other sense's through the second, and its keeper is told how near the other is: x / (1 + x), x the
    wall's mean of what it senses of it. A light-eater's food is the light and its other sense the hunters' scent; a hunter's
    food is the light-eaters' scent and its other sense the light."""

    smells, two_senses = True, True

    def __init__(self, cfg: Config, params: Params) -> None:
        super().__init__(cfg, params)
        if params.valve2 is None:
            raise ValueError("a forager has two valves")
        self.other = Reading(cfg, len(params))
        self.other_reading = np.zeros((len(params), cfg.n_wall))

    def begin(self, rows: np.ndarray) -> None:
        super().begin(rows)
        self.other.begin(rows)

    def smell(self, true: np.ndarray, sensed: np.ndarray) -> None:
        mean = np.maximum(sensed, 0.0).mean(axis=1)
        self.nearness = mean / (1.0 + mean)
        self.other_reading = self.other(sensed)

    def told(self, drive: np.ndarray) -> np.ndarray:
        return drive + keeper.valve_other(self.output[:, self.params.valve2])[:, None] * self.other_reading

    def throttle(self, most: float) -> np.ndarray:
        """What its keeper multiplies its way by, as it stood after the tick before, like the valves."""
        return keeper.throttle(self.output[:, self.params.dial], most)

    def hunt(self, scent: np.ndarray, light: np.ndarray, tick: int) -> np.ndarray:
        self.smell(light, light)
        return self.beats(scent, tick)


# --- the pool ----------------------------------------------------------------------------------------------------------------

@dataclass
class PoolResult:
    """What became of each pool. For the light-eaters ``(W, n)`` and the hunters ``(W, h)`` it began with: the score (the
    mean reserve to the pool's end, nothing after death), whether they lasted, how they ended and when (-1: they did not).
    For the whole pool, newborns with the rest: the catches, those made by day, the reserve they held, the light-eaters burnt
    and starved, the hunters starved, the cells born, and the pool's length in ticks."""

    eater_fitness: np.ndarray
    eater_survived: np.ndarray
    eater_cause: np.ndarray
    eater_death: np.ndarray
    hunter_fitness: np.ndarray
    hunter_survived: np.ndarray
    hunter_death: np.ndarray
    catches: np.ndarray
    by_day: np.ndarray
    eaten_reserve: np.ndarray
    burnt: np.ndarray
    starved: np.ndarray
    hunters_starved: np.ndarray
    born: np.ndarray
    ticks: np.ndarray


def scent_at(rules: Rules, x: np.ndarray, y: np.ndarray, sources: np.ndarray, share: Optional[np.ndarray] = None) -> np.ndarray:
    """The scent at the nodes ``x``, ``y`` ``(W, a, N)`` of ``a`` cells a pool, from the pool's ``sources`` ``(W, b, 2)``: each
    gives off ``scent_peak / (1 + (d / scent_range)^2)``, or that times its ``share`` ``(W, b)``, and they add up, one after another
    in a fixed order."""
    total = np.zeros_like(x)
    for k in range(sources.shape[1]):
        dx, dy = x - sources[:, k, 0][:, None, None], y - sources[:, k, 1][:, None, None]
        given = rules.scent_peak if share is None else (rules.scent_peak * share[:, k])[:, None, None]
        total = total + given / (1.0 + (dx * dx + dy * dy) / (rules.scent_range * rules.scent_range))
    return total


def stir_at(rules: Rules, x: np.ndarray, y: np.ndarray, sources: np.ndarray, swum: np.ndarray) -> np.ndarray:
    """The stirred water at the same nodes: each source gives off ``stir`` times the share of a body's top speed it made in the tick
    before, ``swum`` ``(W, b)``, and that falls off with distance as scent does, over ``stir_range``."""
    total = np.zeros_like(x)
    for k in range(sources.shape[1]):
        dx, dy = x - sources[:, k, 0][:, None, None], y - sources[:, k, 1][:, None, None]
        total = total + (rules.stir * swum[:, k])[:, None, None] / (1.0 + (dx * dx + dy * dy) / (rules.stir_range * rules.stir_range))
    return total


def _place(rng: np.random.Generator, cfg: Config) -> Tuple[float, float, float]:
    """A newborn's heading and place, uniform over the pool, as a start's are."""
    heading = rng.uniform(-math.pi, math.pi)
    r, a = cfg.clamp_radius * math.sqrt(rng.random()), 2.0 * math.pi * rng.random()
    return heading, r * math.cos(a), r * math.sin(a)


def simulate_pools(cfg: Config, starts: Starts, rules: Rules, make_eaters: Callable[[Config, int], Eater],
                   make_hunters: Optional[Callable[[Config, int], Hunter]], *, seed: int, ticks: Optional[int] = None,
                   observe: Optional[Callable[[int, Mapping[str, Any]], None]] = None, at: Optional[Tuple[np.ndarray, np.ndarray]] = None) -> PoolResult:
    """Run every pool to its end: the second sunrise after its start (``ticks`` overrides it). The controllers are built for
    all the pools' cells at once, pool by pool. ``at``, for tests, places the hunters: (positions ``(W, h, 2)``, headings
    ``(W, h)``)."""
    if starts.kind != "cave" or cfg.cloud_on != "both" or cfg.sense_contrast != 1.0:
        raise ValueError("the shared pool is the cave's, its light and clouds as they are")
    W, n, h, N = len(starts), rules.eaters, rules.hunters, cfg.n_wall
    if n < 1 or h < 0 or (h > 0) != (make_hunters is not None):
        raise ValueError("a pool has light-eaters, and hunters if it is given any")
    ends = lifetimes(cfg, starts) if ticks is None else np.full(W, int(ticks), dtype=np.int64)
    births = [stream(seed, STREAM_POOL, (int(k),)) for k in starts.index]
    pool_e, pool_h = np.repeat(np.arange(W), n), np.repeat(np.arange(W), h)
    pos, heading = np.empty((W, n, 2)), np.empty((W, n))
    hpos, hheading = np.empty((W, h, 2)), np.empty((W, h))
    pos[:, 0], heading[:, 0] = starts.pos, starts.heading  # the start's own cell is the first
    for w in range(W):
        for i in range(1, n):
            heading[w, i], pos[w, i, 0], pos[w, i, 1] = _place(births[w], cfg)
        for j in range(h):
            hheading[w, j], hpos[w, j, 0], hpos[w, j, 1] = _place(births[w], cfg)
    if at is not None:
        hpos, hheading = at[0].copy(), at[1].copy()
    pos, heading, hpos, hheading = pos.reshape(-1, 2), heading.reshape(-1), hpos.reshape(-1, 2), hheading.reshape(-1)
    energy, damage = np.repeat(start_reserve(cfg, starts.phase), n), np.zeros(W * n)
    henergy = np.full(W * h, float(rules.hunter_start))

    eaters = make_eaters(cfg, W * n)
    hunters = make_hunters(cfg, W * h) if make_hunters is not None else None
    ekeys = [(NOISE_CELL_ID + i, int(k)) for k in starts.index for i in range(n)]
    hkeys = [(NOISE_CELL_ID + HUNTER_ID + j, int(k)) for k in starts.index for j in range(h)]
    noise = lambda name, keys, per, sd: CellNoise(seed, name, keys, per, "normal", sd) if sd > 0 and keys else None  # noqa: E731
    sensors, motion = noise(STREAM_SENSORS, ekeys, (N,), cfg.sensor_noise_sd), noise(STREAM_MOTION, ekeys, (), cfg.rotation_noise_sd)
    hsensors, hmotion = noise(STREAM_SENSORS, hkeys, (N,), cfg.sensor_noise_sd), noise(STREAM_MOTION, hkeys, (), cfg.rotation_noise_sd)
    nose = noise(STREAM_SCENT, ekeys, (N,), cfg.sensor_noise_sd) if h and eaters.smells else None
    hnose = noise(STREAM_SCENT, hkeys, (N,), cfg.sensor_noise_sd) if hunters is not None and hunters.two_senses else None  # a second sense has its own noise
    sky = Sky(cfg, seed, starts.index.tolist()) if cfg.cloud_shade != 1.0 else None

    if (hunters is not None and rules.sprint != 1.0 and not hasattr(hunters, "throttle")) or (rules.dash != 1.0 and not hasattr(eaters, "throttle")):
        raise ValueError("a throttle needs a keeper to hold it")
    swum = np.zeros(W * n)  # the share of a body's top speed each light-eater made in the tick before
    first, hfirst = np.ones(W * n, dtype=bool), np.ones(W * h, dtype=bool)  # the cells the pool began with, while they live
    fitness, hfitness = np.zeros(W * n), np.zeros(W * h)
    cause, death, hdeath = np.zeros(W * n, dtype=np.int64), np.full(W * n, -1, dtype=np.int64), np.full(W * h, -1, dtype=np.int64)
    count: Dict[str, np.ndarray] = {k: np.zeros(W, dtype=np.int64) for k in ("catches", "by_day", "burnt", "starved", "hunters_starved", "born")}
    eaten_reserve = np.zeros(W)
    source_e, source_h = np.repeat(starts.source, n, axis=0), np.repeat(starts.source, h, axis=0)

    for t in range(int(ends.max())):
        time = starts.phase + t
        going = t < ends
        on, hon = going[pool_e], going[pool_h]
        etime, htime = time[pool_e], time[pool_h]
        light = node_light(cfg, "cave", source_e, pos, heading, etime)
        cover = sky.at(t) if sky is not None else None
        if cover is not None:
            light = light * cover[pool_e][:, None]
        sensed = light + sensors.at(t) if sensors is not None else light
        if hunters is not None:
            hx, hy = node_normals(cfg, hheading)
            hx, hy = (hpos[:, 0:1] + rules.girth * hx).reshape(W, h, N), (hpos[:, 1:2] + rules.girth * hy).reshape(W, h, N)
            prey_scent = scent_at(rules, hx, hy, pos.reshape(W, n, 2), None if rules.hush == 0.0 else ((1.0 - rules.hush) + rules.hush * swum).reshape(W, n)).reshape(W * h, N)
            if rules.stir > 0.0:
                hother = stir_at(rules, hx, hy, pos.reshape(W, n, 2), swum.reshape(W, n)).reshape(W * h, N)
            else:
                hother = node_light(cfg, "cave", source_h, hpos, hheading, htime)
                if cover is not None:
                    hother = hother * cover[pool_h][:, None]
            hn = hsensors.at(t) if hsensors is not None else 0.0
            if eaters.smells:
                ex, ey = node_normals(cfg, heading)
                ex, ey = (pos[:, 0:1] + ex).reshape(W, n, N), (pos[:, 1:2] + ey).reshape(W, n, N)
                danger = rules.nose * scent_at(rules, ex, ey, hpos.reshape(W, h, 2)).reshape(W * n, N)
                eaters.smell(danger, danger + nose.at(t) if nose is not None else danger)
        if eaters.reads_body:
            eaters.body(energy, damage)
        dash = eaters.throttle(rules.dash) if rules.dash != 1.0 else None
        beats = eaters.beats(sensed, t)
        v, omega = cilia_motion(cfg, beats, heading, eaters.alpha)
        if dash is not None:
            v = v * dash[:, None]
        new_pos, new_heading = move(cfg, pos, heading, v, omega, motion.at(t) if motion is not None else None)
        step = new_pos - pos
        swum = np.sqrt(step[:, 0] * step[:, 0] + step[:, 1] * step[:, 1]) / cfg.v_max
        pos, heading = np.where(on[:, None], new_pos, pos), np.where(on, new_heading, heading)
        new_energy, soaked, effort = energy_step(cfg, energy, light, beats)
        if dash is not None:
            effort = effort * dash * dash
            new_energy = np.clip(energy + cfg.eta * soaked - (cfg.c0 + cfg.c1 * effort), 0.0, 1.0)
        new_damage = damage_step(cfg, damage, light)
        if cfg.overflow_harm > 0.0:
            new_damage = new_damage + cfg.overflow_harm * overflow(cfg, energy, soaked, effort)
        starved = on & (new_energy <= 0.0)
        burnt = on & ~starved & (new_damage >= 1.0)
        eaten = np.zeros(W * n, dtype=bool)
        if hunters is not None:
            if hunters.reads_body:  # a hunter takes no harm (docs/prereg/stage17.md §2): its damage is always nothing
                told = np.zeros(W * h)
                if rules.told_scent:
                    strong = np.maximum(prey_scent + hn, 0.0).mean(axis=1)
                    told = strong / (1.0 + strong)
                hunters.body(henergy, told)
            push = hunters.throttle(rules.sprint) if rules.sprint != 1.0 else np.ones(W * h)
            hbeats = hunters.hunt(prey_scent + hn, hother + (hnose.at(t) if hnose is not None else hn), t)
            hv, homega = cilia_motion(cfg, hbeats, hheading, hunters.alpha)
            hv = hv * push[:, None]
            hnew, hhnew = move(cfg, hpos, hheading, hv, homega, hmotion.at(t) if hmotion is not None else None)
            hpos, hheading = np.where(hon[:, None], hnew, hpos), np.where(hon, hhnew, hheading)
            gap = pos.reshape(W, n, 1, 2) - hpos.reshape(W, 1, h, 2)
            d2 = gap[..., 0] * gap[..., 0] + gap[..., 1] * gap[..., 1]  # (W, n, h)
            nearest = d2.argmin(axis=2)
            eaten = (on & ~starved & ~burnt) & (d2.min(axis=2) <= rules.reach * rules.reach).reshape(-1)
            gain = np.zeros(W * h)
            if eaten.any():
                rows = np.flatnonzero(eaten)
                np.add.at(gain, pool_e[rows] * h + nearest.reshape(-1)[rows], rules.passed * new_energy[rows])
                np.add.at(count["catches"], pool_e[rows], 1)
                np.add.at(count["by_day"], pool_e[rows], (daylight(cfg, etime[rows]) > 0.0).astype(np.int64))
                np.add.at(eaten_reserve, pool_e[rows], new_energy[rows])
            hnew_energy = np.minimum(henergy - (cfg.c0 + cfg.c1 * hbeats.mean(axis=1) * push * push) * (rules.upkeep / rules.store) + gain / rules.store, 1.0)
            hstarved = hon & (hnew_energy <= 0.0)
            henergy = np.where(hon, np.where(hstarved, 0.0, hnew_energy), henergy)
            hfitness += np.where(hon & hfirst, henergy, 0.0)
        dead = starved | burnt | eaten
        energy = np.where(on, np.where(dead, 0.0, new_energy), energy)
        damage = np.where(on, new_damage, damage)
        fitness += np.where(on & first, energy, 0.0)
        was = pos.copy() if observe is not None else None  # where the cells were as the tick ended, before any newborn
        if dead.any():
            rows = np.flatnonzero(dead)
            ended = rows[first[rows]]
            cause[ended] = np.where(starved[ended], STARVED, np.where(burnt[ended], BURNT, EATEN))
            death[ended] = t + 1
            first[rows] = False
            np.add.at(count["burnt"], pool_e[rows], burnt[rows].astype(np.int64))
            np.add.at(count["starved"], pool_e[rows], starved[rows].astype(np.int64))
            np.add.at(count["born"], pool_e[rows], 1)
            for r in rows:
                heading[r], pos[r, 0], pos[r, 1] = _place(births[pool_e[r]], cfg)
            energy[rows], damage[rows], swum[rows] = start_reserve(cfg, (etime[rows] + 1) % cfg.day_ticks), 0.0, 0.0
            eaters.begin(rows)
        if hunters is not None and hstarved.any():
            rows = np.flatnonzero(hstarved)
            hdeath[rows[hfirst[rows]]] = t + 1
            hfirst[rows] = False
            np.add.at(count["hunters_starved"], pool_h[rows], 1)
            np.add.at(count["born"], pool_h[rows], 1)
            for r in rows:
                hheading[r], hpos[r, 0], hpos[r, 1] = _place(births[pool_h[r]], cfg)
            henergy[rows] = rules.hunter_start
            hunters.begin(rows)
        if observe is not None:
            observe(t, {"time": time, "going": going, "was": was, "pos": pos, "heading": heading, "energy": energy, "damage": damage, "light": light, "dead": dead, "eaten": eaten,
                        "hunter_pos": hpos, "hunter_heading": hheading, "hunter_energy": henergy, "eaters": eaters, "hunters": hunters})

    e, k = (W, n), (W, h)
    return PoolResult((fitness / ends[pool_e]).reshape(e), first.reshape(e), cause.reshape(e), death.reshape(e), (hfitness / ends[pool_h]).reshape(k), hfirst.reshape(k),
                      hdeath.reshape(k), count["catches"], count["by_day"], eaten_reserve, count["burnt"], count["starved"], count["hunters_starved"], count["born"], ends.copy())
