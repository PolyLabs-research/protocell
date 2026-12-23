"""The shared pool, compiled (docs/prereg/stage18.md): ``protocell.pool``'s tick as scalar code for one pool, for the
searches. Every cell in it is a forager (``protocell.keeper``: 29 neurons); stage 15's cells and the finished swimmer are
foragers whose new parts are silent, bit for bit (tests/test_pool.py), so nothing else is needed.

As with ``protocell.fast``, the reference stays the reference: every reported number is made there. The arithmetic here is
the reference's, operation for operation and in its order; the luck is the reference's own streams, drawn a stretch of ticks
at a time and shared by every pool on the same start. Under the C library's maths a pool here is the reference's bit for
bit with ``strict`` (tests/test_fastpool.py); without it, each node's direction comes from the heading's sine and cosine by
the angle-sum rule, and the two agree in distribution.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from numba import njit

from protocell.cell import Params
from protocell.config import Config
from protocell.energy import start_reserve
from protocell.evolve import NOISE_CELL_ID
from protocell.fast import (C_ADAPT, C_C0, C_C1, C_CLAMP, C_DAMAGE_AT, C_DAMAGE_RATE, C_FALLOFF, C_LEVEL_FLOOR, C_OMEGA, C_OVERFLOW, C_REPAIR,
                            C_SENSE_FLOOR, C_STRICT, C_VMAX, N_SCHED, S_COVER, S_SCALE, S_X, S_Y, constants, sky_cover)
from protocell.pool import EATEN, HUNTER_ID, STREAM_POOL, STREAM_SCENT, PoolResult, Rules, _place
from protocell.rng import stream
from protocell.sim import BURNT, STARVED, STREAM_MOTION, STREAM_SENSORS
from protocell.world import Starts, daylight, lifetimes, mouth_position, node_angles

STRETCH = 1024  # the ticks whose luck is drawn at once
BIRTHS = 512  # newborns' places drawn at first; more are drawn if a pool needs them
# a cell's numbers that change from tick to tick, in ``state``
Q_X, Q_Y, Q_HEADING, Q_ENERGY, Q_DAMAGE, Q_LEVEL, Q_LEVEL2, Q_NEW, Q_FIRST, Q_FITNESS, Q_CAUSE, Q_DEATH, Q_EFFORT, N_STATE = range(14)
# a pool's counts, in ``count``
N_CATCHES, N_BY_DAY, N_RESERVE, N_BURNT, N_STARVED, N_HUNTERS, N_BORN, N_COUNT = range(8)
# the rules a pool reads, in ``rule``
R_PEAK, R_RANGE, R_REACH, R_PASSED, R_START, R_SHADE, R_ETA, R_HALF_NIGHT, R_AT_SUNRISE, R_RISE, N_RULE = range(11)


@njit(nogil=True, cache=True)
def _add(v, k):
    # numpy's order for a row of k numbers: in turn below eight, else eight lanes added pairwise and the rest in turn
    if k < 8:
        res = 0.0
        for i in range(k):
            res += v[i]
        return res
    r0, r1, r2, r3, r4, r5, r6, r7 = v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]
    i = 8
    stop = k - (k % 8)
    while i < stop:
        r0 += v[i]
        r1 += v[i + 1]
        r2 += v[i + 2]
        r3 += v[i + 3]
        r4 += v[i + 4]
        r5 += v[i + 5]
        r6 += v[i + 6]
        r7 += v[i + 7]
        i += 8
    res = ((r0 + r1) + (r2 + r3)) + ((r4 + r5) + (r6 + r7))
    while i < k:
        res += v[i]
        i += 1
    return res


@njit(nogil=True, cache=True)
def _read(sensed, k, level, new, floor, level_floor, tau, out, x):
    """``Network.relative_input`` for one wall: the reading into ``out``; returns the new level and the wall's mean."""
    for i in range(k):
        x[i] = max(sensed[i], 0.0)
    mean = _add(x, k) / float(k)
    if new:
        level = mean
    below = level + level_floor
    for i in range(k):
        out[i] = math.log((x[i] + floor) / below)
    return level + (mean - level) / tau, mean


@njit(nogil=True, cache=True)
def _pool(t0, t1, at, n, h, N, m, valve, valve2, day, phase, consts, rule, geno, Wt, bias, tau, body, nose, gain, alpha, sin_alpha, cta, sta, theta, ct, st, sched, noise1, noise2,
          turn, births, state, y, o, count):
    """Ticks ``t0`` to ``t1`` of one pool, its luck's stretch beginning at tick ``at``. Cells 0 to n - 1 are the
    light-eaters, the rest the hunters. Returns the tick it stopped at: ``t1``, or an earlier one when the newborns' places ran
    out (the tick is then done, and the caller draws more)."""
    c = n + h
    v_max, omega_max, clamp_radius, falloff, c0, c1 = consts[C_VMAX], consts[C_OMEGA], consts[C_CLAMP], consts[C_FALLOFF], consts[C_C0], consts[C_C1]
    damage_at, damage_rate, repair, overflow_harm = consts[C_DAMAGE_AT], consts[C_DAMAGE_RATE], consts[C_REPAIR], consts[C_OVERFLOW]
    adapt, floor, level_floor, strict = consts[C_ADAPT], consts[C_SENSE_FLOOR], consts[C_LEVEL_FLOOR], consts[C_STRICT] != 0.0
    peak, reach2, passed, shade, eta = rule[R_PEAK], rule[R_REACH] * rule[R_REACH], rule[R_PASSED], rule[R_SHADE], rule[R_ETA]
    range2 = rule[R_RANGE] * rule[R_RANGE]
    shaded, nf = shade != 1.0, float(N)
    nx, ny, lt, food, other = np.empty((c, N)), np.empty((c, N)), np.empty((c, N)), np.empty((c, N)), np.empty((c, N))
    x, r1, r2, tmp, acc = np.empty(N), np.empty(N), np.empty(N), np.empty(N), np.empty(m)
    ate, dead = np.empty(h + 1), np.zeros(c, dtype=np.int64)
    beaten = np.empty(c)
    for t in range(t0, t1):
        k = t - at
        source_x, source_y, scale, cover = sched[t, S_X], sched[t, S_Y], sched[t, S_SCALE], sched[t, S_COVER]
        # what every wall meets, at the poses the tick begins with
        for a in range(c):
            heading, px, py = state[a, Q_HEADING], state[a, Q_X], state[a, Q_Y]
            if strict:
                for i in range(N):
                    b = heading + theta[i]
                    nx[a, i] = math.cos(b)
                    ny[a, i] = math.sin(b)
            else:
                ch, sh = math.cos(heading), math.sin(heading)
                for i in range(N):
                    nx[a, i] = ch * ct[i] - sh * st[i]
                    ny[a, i] = sh * ct[i] + ch * st[i]
            tx, ty, tn = 0.0, 0.0, 1.0
            if shaded:
                tx, ty = source_x - px, source_y - py
                tn = max(math.sqrt(tx * tx + ty * ty), 1.0)
            for i in range(N):
                dx, dy = (px + nx[a, i]) - source_x, (py + ny[a, i]) - source_y
                q = math.sqrt(dx * dx + dy * dy) / falloff
                light = scale * (1.0 / (1.0 + q * q))
                if shaded:
                    light = light * (shade + (1.0 - shade) * max(0.0, (nx[a, i] * tx + ny[a, i] * ty) / tn))
                lt[a, i] = light * cover
            first, last = (n, c) if a < n else (0, n)  # whose scent it can smell: the other lifeform's
            for i in range(N):
                scent = 0.0
                ex, ey = px + nx[a, i], py + ny[a, i]
                for b in range(first, last):
                    dx, dy = ex - state[b, Q_X], ey - state[b, Q_Y]
                    scent = scent + peak / (1.0 + (dx * dx + dy * dy) / range2)
                if a < n:
                    food[a, i], other[a, i] = lt[a, i] + noise1[k, a, i], scent + noise2[k, a, i]
                else:
                    food[a, i], other[a, i] = scent + noise1[k, a, i], lt[a, i] + noise2[k, a, i]
        # every cell's network, its cilia and its move
        for a in range(c):
            g = geno[a]
            new, energy, damage = state[a, Q_NEW] != 0.0, state[a, Q_ENERGY], (state[a, Q_DAMAGE] if a < n else 0.0)
            near = 0.0
            if h > 0:
                state[a, Q_LEVEL2], mean = _read(other[a], N, state[a, Q_LEVEL2], new, floor, level_floor, adapt, r2, x)
                near = mean / (1.0 + mean)
            else:
                for i in range(N):
                    r2[i] = 0.0
            state[a, Q_LEVEL], mean = _read(food[a], N, state[a, Q_LEVEL], new, floor, level_floor, adapt, r1, x)
            state[a, Q_NEW] = 0.0
            open1 = min(max(3.0 - 4.0 * o[a, valve], -1.0), 1.0)
            open2 = min(max(4.0 * o[a, valve2] - 2.0, -1.0), 1.0)
            for i in range(m):
                acc[i] = Wt[g, 0, i] * o[a, 0]
            for j in range(1, m):
                oj = o[a, j]
                for i in range(m):
                    acc[i] = acc[i] + Wt[g, j, i] * oj
            for i in range(m):
                felt = gain[g] * (r1[i] * open1 + open2 * r2[i]) if i < N else 0.0
                inputs = (felt + (body[g, i, 0] * energy + body[g, i, 1] * damage)) + nose[g, i] * near
                y[a, i] = y[a, i] + (-y[a, i] + acc[i] + inputs) / tau[g, i]
            for i in range(m):
                o[a, i] = 1.0 / (1.0 + math.exp(-min(max(y[a, i] + bias[g, i], -500.0), 500.0)))
            heading, px, py = state[a, Q_HEADING], state[a, Q_X], state[a, Q_Y]
            if strict:
                for i in range(N):
                    tmp[i] = o[a, i] * math.cos(heading + theta[i] + alpha[g])
                vx = v_max * _add(tmp, N)
                for i in range(N):
                    tmp[i] = o[a, i] * math.sin(heading + theta[i] + alpha[g])
                vy = v_max * _add(tmp, N)
            else:
                ch, sh = math.cos(heading), math.sin(heading)
                for i in range(N):
                    tmp[i] = o[a, i] * (ch * cta[g, i] - sh * sta[g, i])
                vx = v_max * _add(tmp, N)
                for i in range(N):
                    tmp[i] = o[a, i] * (sh * cta[g, i] + ch * sta[g, i])
                vy = v_max * _add(tmp, N)
            beats = _add(o[a], N)
            px, py = px + vx, py + vy
            r = math.sqrt(px * px + py * py)
            if r > clamp_radius:
                pull = clamp_radius / max(r, 1e-300)
                px, py = px * pull, py * pull
            state[a, Q_X], state[a, Q_Y] = px, py
            state[a, Q_HEADING] = (heading + omega_max * beats * sin_alpha[g]) + turn[k, a]
            beaten[a] = beats / nf
        # the light feeds and harms the light-eaters; the hunters eat those they touch
        for j in range(h):
            ate[j] = 0.0
        for a in range(n):
            energy, damage, effort = state[a, Q_ENERGY], state[a, Q_DAMAGE], beaten[a]
            for i in range(N):
                tmp[i] = lt[a, i] / (1.0 + lt[a, i])
            soaked = _add(tmp, N) / nf
            raw = energy + eta * soaked - (c0 + c1 * effort)
            new_energy = min(max(raw, 0.0), 1.0)
            for i in range(N):
                tmp[i] = max(0.0, lt[a, i] - damage_at)
            damage = max(0.0, damage + damage_rate * (_add(tmp, N) / nf) - repair * damage)
            if overflow_harm > 0.0:
                damage = damage + overflow_harm * max(0.0, raw - 1.0)
            end = 0
            if new_energy <= 0.0:
                end = STARVED
                count[N_STARVED] += 1.0
            elif damage >= 1.0:
                end = BURNT
                count[N_BURNT] += 1.0
            elif h > 0:
                best, nearest = np.inf, 0
                for j in range(h):
                    dx, dy = state[a, Q_X] - state[n + j, Q_X], state[a, Q_Y] - state[n + j, Q_Y]
                    d2 = dx * dx + dy * dy
                    if d2 < best:
                        best, nearest = d2, j
                if best <= reach2:
                    end = EATEN
                    ate[nearest] = ate[nearest] + passed * new_energy
                    count[N_CATCHES] += 1.0
                    count[N_BY_DAY] += 1.0 if scale > 0.0 else 0.0
                    count[N_RESERVE] = count[N_RESERVE] + new_energy
            state[a, Q_ENERGY], state[a, Q_DAMAGE], dead[a] = new_energy, damage, end
            if state[a, Q_FIRST] != 0.0:
                if end:
                    state[a, Q_FIRST], state[a, Q_CAUSE], state[a, Q_DEATH] = 0.0, float(end), float(t + 1)
                else:
                    state[a, Q_FITNESS] = state[a, Q_FITNESS] + new_energy
                    state[a, Q_EFFORT] = state[a, Q_EFFORT] + effort
        for a in range(n, c):
            energy = min(state[a, Q_ENERGY] - (c0 + c1 * beaten[a]) + ate[a - n], 1.0)
            dead[a] = STARVED if energy <= 0.0 else 0
            state[a, Q_ENERGY] = 0.0 if dead[a] else energy
            if state[a, Q_FIRST] != 0.0:
                if dead[a]:
                    state[a, Q_FIRST], state[a, Q_CAUSE], state[a, Q_DEATH] = 0.0, float(STARVED), float(t + 1)
                else:
                    state[a, Q_FITNESS] = state[a, Q_FITNESS] + energy
                    state[a, Q_EFFORT] = state[a, Q_EFFORT] + beaten[a]
            if dead[a]:
                count[N_HUNTERS] += 1.0
        # every dead cell's place is a newborn's
        for a in range(c):
            if dead[a]:
                b = int(count[N_BORN])
                count[N_BORN] += 1.0
                state[a, Q_HEADING], state[a, Q_X], state[a, Q_Y] = births[b, 0], births[b, 1], births[b, 2]
                state[a, Q_DAMAGE], state[a, Q_NEW] = 0.0, 1.0
                if a < n:
                    hour = float((phase + t + 1) % day)
                    state[a, Q_ENERGY] = min(1.0, rule[R_AT_SUNRISE] + rule[R_RISE] * hour) if hour < rule[R_HALF_NIGHT] else 1.0 - c0 * (hour - rule[R_HALF_NIGHT])
                else:
                    state[a, Q_ENERGY] = rule[R_START]
                g = geno[a]
                for i in range(m):
                    y[a, i] = 0.0
                    o[a, i] = 1.0 / (1.0 + math.exp(-min(max(0.0 + bias[g, i], -500.0), 500.0)))
        if births.shape[0] - int(count[N_BORN]) < c and t + 1 < t1:
            return t + 1
    return t1


@dataclass
class Team:
    """One pool's cells: which of the light-eaters' genomes and which of the hunters' (rows of the parameters given)."""

    eater: int
    hunter: int = 0


def _arrays(cfg: Config, eaters: Params, hunters: Optional[Params]) -> Dict[str, np.ndarray]:
    both = [eaters] + ([hunters] if hunters is not None else [])
    for p in both:
        if p.nose is None or p.valve2 is None or p.body is None:
            raise ValueError("the compiled pool's cells are foragers")
    join = lambda k: np.ascontiguousarray(np.concatenate([getattr(p, k) for p in both]))  # noqa: E731
    W, alpha, theta = join("W"), join("alpha"), node_angles(cfg)
    lean = theta[None, :] + alpha[:, None]
    return {"Wt": np.ascontiguousarray(np.transpose(W, (0, 2, 1))), "bias": join("bias"), "tau": join("tau"), "body": join("body"), "nose": join("nose"), "gain": join("gain"), "alpha": alpha,
            "sin_alpha": np.sin(alpha), "cta": np.cos(lean), "sta": np.sin(lean), "theta": theta, "ct": np.cos(theta), "st": np.sin(theta)}


def run_pools(cfg: Config, starts: Starts, row: int, rules: Rules, eaters: Params, hunters: Optional[Params], teams: Sequence[Team], *, seed: int, ticks: Optional[int] = None,
              strict: bool = False, stretch: int = STRETCH) -> Tuple[PoolResult, np.ndarray]:
    """Every team's pool on start ``row``, all with the same luck. Returns ``protocell.pool.PoolResult``, a row a team, and the
    first cells' mean beat ``(teams, cells)``."""
    if starts.kind != "cave" or cfg.sense_contrast != 1.0 or cfg.sensing != "relative" or cfg.cloud_on != "both":
        raise ValueError("the shared pool is the cave's, its light and clouds as they are, its cells sensing relative light")
    n, h, N, one = rules.eaters, rules.hunters, cfg.n_wall, starts.take([row])
    if (h > 0) != (hunters is not None):
        raise ValueError("a pool has hunters if it is given any")
    c, number, phase = n + h, int(one.index[0]), int(one.phase[0])
    T = int(lifetimes(cfg, one)[0]) if ticks is None else int(ticks)
    time = phase + np.arange(T, dtype=np.int64)
    sched, source = np.empty((T, N_SCHED)), mouth_position(cfg, time)
    sched[:, S_X], sched[:, S_Y], sched[:, S_SCALE], sched[:, S_COVER] = source[:, 0], source[:, 1], cfg.mouth_light * daylight(cfg, time), sky_cover(cfg, seed, number, T)
    places = stream(seed, STREAM_POOL, (number,))
    first = np.array([_place(places, cfg) for _ in range(c - 1)]).reshape(-1, 3)
    births = np.array([_place(places, cfg) for _ in range(BIRTHS)])
    ids = [NOISE_CELL_ID + i for i in range(n)] + [NOISE_CELL_ID + HUNTER_ID + j for j in range(h)]
    streams = {k: [stream(seed, k, (i, number)) for i in ids] for k in (STREAM_SENSORS, STREAM_SCENT, STREAM_MOTION)}
    a = _arrays(cfg, eaters, hunters)
    m, consts, half = a["bias"].shape[1], constants(cfg, strict), cfg.day_ticks / 2.0
    rule = np.zeros(N_RULE)
    rule[[R_PEAK, R_RANGE, R_REACH, R_PASSED, R_START, R_SHADE, R_ETA]] = rules.scent_peak, rules.scent_range, rules.reach, rules.passed, rules.hunter_start, cfg.shade_floor, cfg.eta
    rule[R_HALF_NIGHT], rule[R_AT_SUNRISE], rule[R_RISE] = half, 1.0 - cfg.c0 * half, cfg.eta * cfg.fill_light / (1.0 + cfg.fill_light) - cfg.c0  # energy.start_reserve's
    k = len(teams)
    state, y, count = np.zeros((k, c, N_STATE)), np.zeros((k, c, m)), np.zeros((k, N_COUNT))
    geno = np.array([[team.eater] * n + [len(eaters) + team.hunter] * h for team in teams], dtype=np.int64)
    if geno.size and (geno[:, :n].min() < 0 or geno[:, :n].max() >= len(eaters) or (h and (geno[:, n:].min() < len(eaters) or geno.max() >= len(a["gain"])))):
        raise ValueError("a team names a light-eater and a hunter there is")
    state[:, 0, Q_X], state[:, 0, Q_Y], state[:, 0, Q_HEADING] = one.pos[0, 0], one.pos[0, 1], one.heading[0]
    if c > 1:
        state[:, 1:, Q_HEADING], state[:, 1:, Q_X], state[:, 1:, Q_Y] = first[:, 0], first[:, 1], first[:, 2]
    state[:, :n, Q_ENERGY], state[:, n:, Q_ENERGY], state[:, :, Q_NEW], state[:, :, Q_FIRST], state[:, :, Q_DEATH] = start_reserve(cfg, one.phase)[0], rules.hunter_start, 1.0, 1.0, -1.0
    o = 1.0 / (1.0 + np.exp(-np.clip(a["bias"][geno], -500.0, 500.0)))
    net = [a[key] for key in ("Wt", "bias", "tau", "body", "nose", "gain", "alpha", "sin_alpha", "cta", "sta", "theta", "ct", "st")]
    valve, valve2 = int(eaters.valve), int(eaters.valve2)
    for t0 in range(0, T, stretch):
        t1 = min(t0 + stretch, T)
        draw = lambda name, per, sd: (np.stack([g.standard_normal((t1 - t0, *per)) for g in streams[name]], axis=1) * sd if sd > 0 else np.zeros((t1 - t0, c, *per)))  # noqa: E731
        noise1, noise2, turn = draw(STREAM_SENSORS, (N,), cfg.sensor_noise_sd), draw(STREAM_SCENT, (N,), cfg.sensor_noise_sd), draw(STREAM_MOTION, (), cfg.rotation_noise_sd)
        for w in range(k):
            t = t0
            while t < t1:
                if births.shape[0] - int(count[w, N_BORN]) < c:
                    births = np.concatenate([births, np.array([_place(places, cfg) for _ in range(BIRTHS)])])
                t = _pool(t, t1, t0, n, h, N, m, valve, valve2, cfg.day_ticks, phase, consts, rule, geno[w], *net, sched, noise1, noise2, turn, births, state[w], y[w], o[w], count[w])
    e, u = state[:, :n], state[:, n:]
    ints = lambda j: count[:, j].astype(np.int64)  # noqa: E731
    result = PoolResult(e[:, :, Q_FITNESS] / T, e[:, :, Q_FIRST] != 0.0, e[:, :, Q_CAUSE].astype(np.int64), e[:, :, Q_DEATH].astype(np.int64), u[:, :, Q_FITNESS] / T, u[:, :, Q_FIRST] != 0.0,
                        u[:, :, Q_DEATH].astype(np.int64), ints(N_CATCHES), ints(N_BY_DAY), count[:, N_RESERVE].copy(), ints(N_BURNT), ints(N_STARVED), ints(N_HUNTERS), ints(N_BORN),
                        np.full(k, T, dtype=np.int64))
    return result, state[:, :, Q_EFFORT] / T
