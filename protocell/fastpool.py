"""The shared pool, compiled (docs/prereg/stage18.md): ``protocell.pool``'s tick as scalar code for one pool, for the
searches. Every cell in it is a forager (``protocell.keeper``: 29 neurons, or 30 with a sixth for a dial); stage 15's cells and the
finished swimmer are foragers whose new parts are silent, bit for bit (tests/test_pool.py), so nothing else is needed.

As with ``protocell.fast``, the reference stays the reference: every reported number is made there. The luck is its own
streams, drawn a stretch of ticks at a time and shared by every pool on the same start. There are two kernels for a tick:

- The exact one (``strict``): the reference's arithmetic, operation for operation and in its order. Under the C library's
  maths a pool is the reference's bit for bit (tests/test_fastpool.py).
- The searches' (``_swift``), about three times as fast as the first version of this file: the same tick, laid out so that the
  processor works on eight numbers at a time. A cell's neurons sit in rows of 32, its two networks are apart, the light is
  left out at night, and the exponential and the logarithm are its own, good to the last digit or two. It adds up in another
  order, so a pool parts from the exact one's in the last digits and, as any two such lives do, drifts from there: the two
  agree tick by tick at first (tested) and in distribution after.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import List, Optional, Sequence, Tuple

import numpy as np
from llvmlite import ir
from numba import njit, types
from numba.extending import intrinsic

from protocell.cell import Params
from protocell.config import Config
from protocell.energy import start_reserve
from protocell.evolve import NOISE_CELL_ID
from protocell.fast import (C_ADAPT, C_C0, C_C1, C_CLAMP, C_DAMAGE_AT, C_DAMAGE_RATE, C_FALLOFF, C_LEVEL_FLOOR, C_OMEGA, C_OVERFLOW, C_REPAIR,
                            C_SENSE_FLOOR, C_VMAX, N_SCHED, S_COVER, S_SCALE, S_X, S_Y, constants, sky_cover)
from protocell.keeper import widen
from protocell.pool import EATEN, HUNTER_ID, STREAM_POOL, STREAM_SCENT, PoolResult, Rules, _place
from protocell.rng import stream
from protocell.sim import BURNT, STARVED, STREAM_MOTION, STREAM_SENSORS
from protocell.world import Starts, daylight, lifetimes, mouth_position, node_angles

STRETCH = 1024  # the ticks whose luck is drawn at once
BIRTHS = 512  # newborns' places drawn at first; more are drawn if a pool needs them
# a cell's numbers that change from tick to tick, in ``state``
Q_X, Q_Y, Q_HEADING, Q_ENERGY, Q_DAMAGE, Q_LEVEL, Q_LEVEL2, Q_NEW, Q_FIRST, Q_FITNESS, Q_CAUSE, Q_DEATH, Q_EFFORT, Q_SWUM, N_STATE = range(15)
# a pool's counts, in ``count``
N_CATCHES, N_BY_DAY, N_RESERVE, N_BURNT, N_STARVED, N_HUNTERS, N_BORN, N_COUNT = range(8)
WATCH_EATERS, WATCH_HUNTERS = 1, 2  # whose first cells a pool may be stopped for
# the rules a pool reads, in ``rule``
R_PEAK, R_RANGE, R_REACH, R_PASSED, R_START, R_SHADE, R_ETA, R_HALF_NIGHT, R_AT_SUNRISE, R_RISE, R_NOSE, R_SPRINT, R_STIR, R_STIR_RANGE, R_TOLD, R_SHARE, R_STORE, R_GIRTH, R_TOP, R_HUSH, R_DASH, N_RULE = range(22)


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
def _pool(t0, t1, at, n, h, N, m, watch, valve, valve2, dial, dial_h, day, phase, consts, rule, geno, Wt, bias, tau, body, nose, gain, alpha, sin_alpha, theta, sched, noise1, noise2, turn, births,
          state, y, o, count):
    """Ticks ``t0`` to ``t1`` of one pool, its luck's stretch beginning at tick ``at``. Cells 0 to n - 1 are the
    light-eaters, the rest the hunters. Returns the tick it stopped at: ``t1``, or an earlier one when the newborns' places ran
    out (the tick is then done, and the caller draws more); or -1 when none is left of the first cells of the side it watches
    (``WATCH_EATERS``, ``WATCH_HUNTERS``; 0 watches none)."""
    c = n + h
    v_max, omega_max, clamp_radius, falloff, c0, c1 = consts[C_VMAX], consts[C_OMEGA], consts[C_CLAMP], consts[C_FALLOFF], consts[C_C0], consts[C_C1]
    damage_at, damage_rate, repair, overflow_harm = consts[C_DAMAGE_AT], consts[C_DAMAGE_RATE], consts[C_REPAIR], consts[C_OVERFLOW]
    adapt, floor, level_floor = consts[C_ADAPT], consts[C_SENSE_FLOOR], consts[C_LEVEL_FLOOR]
    peak, reach2, passed, shade, eta = rule[R_PEAK], rule[R_REACH] * rule[R_REACH], rule[R_PASSED], rule[R_SHADE], rule[R_ETA]
    range2, smells, stir2 = rule[R_RANGE] * rule[R_RANGE], rule[R_NOSE], rule[R_STIR_RANGE] * rule[R_STIR_RANGE]
    sprint, stir, told, share, store, girth, top = rule[R_SPRINT], rule[R_STIR], rule[R_TOLD] != 0.0, rule[R_SHARE], rule[R_STORE], rule[R_GIRTH], rule[R_TOP]
    hush, dash = rule[R_HUSH], rule[R_DASH]
    shaded, nf = shade != 1.0, float(N)
    nx, ny, lt, food, other = np.empty((c, N)), np.empty((c, N)), np.empty((c, N)), np.empty((c, N)), np.empty((c, N))
    x, r1, r2, tmp, acc = np.empty(N), np.empty(N), np.empty(N), np.empty(N), np.empty(m)
    ate, dead = np.empty(h + 1), np.zeros(c, dtype=np.int64)
    beaten, pushed, given = np.empty(c), np.ones(c), np.full(c, peak)
    for t in range(t0, t1):
        k = t - at
        source_x, source_y, scale, cover = sched[t, S_X], sched[t, S_Y], sched[t, S_SCALE], sched[t, S_COVER]
        if hush != 0.0:  # what each light-eater gives off, by how fast it swam in the tick before
            for b in range(n):
                given[b] = peak * ((1.0 - hush) + hush * state[b, Q_SWUM])
        # what every wall meets, at the poses the tick begins with
        for a in range(c):
            heading, px, py = state[a, Q_HEADING], state[a, Q_X], state[a, Q_Y]
            for i in range(N):
                b = heading + theta[i]
                nx[a, i] = math.cos(b)
                ny[a, i] = math.sin(b)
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
            wide = 1.0 if a < n else girth
            for i in range(N):
                scent = 0.0
                ex, ey = px + wide * nx[a, i], py + wide * ny[a, i]
                for b in range(first, last):
                    dx, dy = ex - state[b, Q_X], ey - state[b, Q_Y]
                    scent = scent + given[b] / (1.0 + (dx * dx + dy * dy) / range2)
                if a < n:
                    food[a, i], other[a, i] = lt[a, i] + noise1[k, a, i], smells * scent + noise2[k, a, i]
                elif stir > 0.0:
                    stirred = 0.0
                    for b in range(first, last):
                        dx, dy = ex - state[b, Q_X], ey - state[b, Q_Y]
                        stirred = stirred + (stir * state[b, Q_SWUM]) / (1.0 + (dx * dx + dy * dy) / stir2)
                    food[a, i], other[a, i] = scent + noise1[k, a, i], stirred + noise2[k, a, i]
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
            if a >= n:
                if told:
                    damage = mean / (1.0 + mean)
            most = dash if a < n else sprint
            if most != 1.0:
                held = o[a, dial if a < n else dial_h]
                pushed[a] = min(max(4.0 * held - 1.0, 0.0), 1.0) + (most - 1.0) * min(max(4.0 * held - 2.0, 0.0), 1.0)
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
            for i in range(N):
                tmp[i] = o[a, i] * math.cos(heading + theta[i] + alpha[g])
            vx = v_max * _add(tmp, N)
            for i in range(N):
                tmp[i] = o[a, i] * math.sin(heading + theta[i] + alpha[g])
            vy = v_max * _add(tmp, N)
            beats = _add(o[a], N)
            x0, y0 = px, py
            px, py = px + vx * pushed[a], py + vy * pushed[a]
            r = math.sqrt(px * px + py * py)
            if r > clamp_radius:
                pull = clamp_radius / max(r, 1e-300)
                px, py = px * pull, py * pull
            state[a, Q_X], state[a, Q_Y] = px, py
            state[a, Q_SWUM] = math.sqrt((px - x0) * (px - x0) + (py - y0) * (py - y0)) / top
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
            raw = energy + eta * soaked - (c0 + c1 * (effort * pushed[a] * pushed[a]))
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
            energy = min(state[a, Q_ENERGY] - (c0 + c1 * beaten[a] * pushed[a] * pushed[a]) * share + ate[a - n] / store, 1.0)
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
        if watch != 0:
            left = 0.0
            for a in range(0 if watch == WATCH_EATERS else n, n if watch == WATCH_EATERS else c):
                left += state[a, Q_FIRST]
            if left == 0.0:
                return -1
        # every dead cell's place is a newborn's
        for a in range(c):
            if dead[a]:
                b = int(count[N_BORN])
                count[N_BORN] += 1.0
                state[a, Q_HEADING], state[a, Q_X], state[a, Q_Y] = births[b, 0], births[b, 1], births[b, 2]
                state[a, Q_DAMAGE], state[a, Q_NEW], state[a, Q_SWUM] = 0.0, 1.0, 0.0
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


# --- the searches' kernel ----------------------------------------------------------------------------------------------------
# The same tick for the same cells, its loops of fixed lengths that fill the processor's registers. Nothing here is held to the
# last digit, so sums may be added in any order. The exponential and the logarithm lean on theirs, and must say so: a function
# that does not set ``fastmath`` takes on its caller's when the two are compiled together, and the exponential is then wrong by
# up to 41% (tests/test_fastpool.py compiles them so).

WALL, SWIM, PAD, KEEP, KEEPS, KEEP_PAD = 16, 24, 32, 5, 6, 8  # the wall; the swimmer, wall and core; a cell's row; its keeper, the most a keeper has, and its row
LOOSE = {"contract", "reassoc", "nsz", "arcp"}
LN2_HIGH, LN2_LOW, PER_LN2 = 6.93147180369123816490e-01, 1.90821492927058770002e-10, 1.44269504088896338700e+00
ROUND = 6755399441055744.0  # 1.5 x 2^52: added, it leaves the nearest whole number in a double's lowest bits
ROOT_HALF = 0x3FE6A09E667F3BCD  # the bits of the square root of a half


@intrinsic
def _double(typingctx, bits):
    """The double these 64 bits are."""
    return types.float64(types.int64), lambda context, builder, sig, args: builder.bitcast(args[0], ir.DoubleType())


@intrinsic
def _bits(typingctx, x):
    """The 64 bits a double is."""
    return types.int64(types.float64), lambda context, builder, sig, args: builder.bitcast(args[0], ir.IntType(64))


@njit(nogil=True, cache=True, error_model="numpy", fastmath=False)
def _exp(x):
    """e^x for |x| below 700: x = k ln 2 + r with |r| at most ln 2 / 2, e^r by its series, 2^k from its bits."""
    shifted = x * PER_LN2 + ROUND
    k = shifted - ROUND
    r = (x - k * LN2_HIGH) - k * LN2_LOW
    p = 1.0 / 6227020800.0
    p = p * r + 1.0 / 479001600.0
    p = p * r + 1.0 / 39916800.0
    p = p * r + 1.0 / 3628800.0
    p = p * r + 1.0 / 362880.0
    p = p * r + 1.0 / 40320.0
    p = p * r + 1.0 / 5040.0
    p = p * r + 1.0 / 720.0
    p = p * r + 1.0 / 120.0
    p = p * r + 1.0 / 24.0
    p = p * r + 1.0 / 6.0
    p = p * r + 0.5
    p = p * r + 1.0
    return (p * r + 1.0) * _double((_bits(shifted) + 1023) << 52)


@njit(nogil=True, cache=True, error_model="numpy", fastmath=False)
def _log(x):
    """ln x for an ordinary x above 0: x = 2^k (1 + f) with 1 + f between the square roots of a half and of two, and the C
    library's own series for ln(1 + f) in s = f / (2 + f)."""
    b = _bits(x)
    k = (b - ROOT_HALF) >> 52
    f = _double(b - (k << 52)) - 1.0
    whole, half = float(k), 0.5 * f * f
    s = f / (2.0 + f)
    z = s * s
    p = 1.479819860511658591e-01
    p = p * z + 1.531383769920937332e-01
    p = p * z + 1.818357216161805012e-01
    p = p * z + 2.222219843214978396e-01
    p = p * z + 2.857142874366239149e-01
    p = p * z + 3.999999999940941908e-01
    p = p * z + 6.666666666666735130e-01
    return whole * LN2_HIGH - ((half - (s * (half + z * p) + whole * LN2_LOW)) - f)


@njit(nogil=True, cache=True, error_model="numpy", fastmath=LOOSE)
def _swift(t0, t1, at, n, h, N, watch, dial, dial_h, day, phase, consts, rule, geno, Ws, Wk, bias, rate, on_energy, on_damage, on_near, gain, sin_alpha, cta, sta, ct, st, sched, noise1, noise2, turn, births,
           state, y, o, count):
    """``_pool`` for the searches, tick for tick. ``Ws`` ``(G, 24, 24)`` and ``Wk`` ``(G, 6, 8)`` are the weights among the
    swimmer's neurons and among the keeper's, from row to column; the keeper's weights from what it is told are rows of 8, and
    ``bias``, ``rate`` (one over the time constant), ``y`` and ``o`` rows of 32. ``N`` is always 16: were it written here, the
    compiler would write out the loops over the wall one number at a time."""
    c = n + h
    v_max, omega_max, clamp_radius, c0, c1 = consts[C_VMAX], consts[C_OMEGA], consts[C_CLAMP], consts[C_C0], consts[C_C1]
    damage_at, damage_rate, repair, overflow_harm = consts[C_DAMAGE_AT], consts[C_DAMAGE_RATE], consts[C_REPAIR], consts[C_OVERFLOW]
    per_adapt, floor, level_floor = 1.0 / consts[C_ADAPT], consts[C_SENSE_FLOOR], consts[C_LEVEL_FLOOR]
    peak, reach2, passed, shade, eta = rule[R_PEAK], rule[R_REACH] * rule[R_REACH], rule[R_PASSED], rule[R_SHADE], rule[R_ETA]
    per_range2, per_falloff2, smells = 1.0 / (rule[R_RANGE] * rule[R_RANGE]), 1.0 / (consts[C_FALLOFF] * consts[C_FALLOFF]), rule[R_NOSE]
    shaded, per_stir2, six = shade != 1.0, 1.0 / (rule[R_STIR_RANGE] * rule[R_STIR_RANGE]), max(dial, dial_h) >= SWIM + KEEP
    sprint, stir, told, share, store, girth, top = rule[R_SPRINT], rule[R_STIR], rule[R_TOLD] != 0.0, rule[R_SHARE], rule[R_STORE], rule[R_GIRTH], rule[R_TOP]
    hush, dash = rule[R_HUSH], rule[R_DASH]
    lt, food, other = np.zeros((c, WALL)), np.empty((c, WALL)), np.empty((c, WALL))
    nx, ny, smell, x, r1, r2, acc = np.empty(WALL), np.empty(WALL), np.empty(WALL), np.empty(WALL), np.empty(WALL), np.empty(WALL), np.empty(PAD)
    cos_h, sin_h, beaten, ate, dead, pushed, stirred, given = np.empty(c), np.empty(c), np.empty(c), np.empty(h + 1), np.zeros(c, dtype=np.int64), np.ones(c), np.empty(WALL), np.full(c, peak)
    for t in range(t0, t1):
        k = t - at
        source_x, source_y, scale, cover = sched[t, S_X], sched[t, S_Y], sched[t, S_SCALE], sched[t, S_COVER]
        if hush != 0.0:  # what each light-eater gives off, by how fast it swam in the tick before
            for b in range(n):
                given[b] = peak * ((1.0 - hush) + hush * state[b, Q_SWUM])
        light = scale > 0.0
        # what every wall meets, at the poses the tick begins with
        for a in range(c):
            heading, px, py = state[a, Q_HEADING], state[a, Q_X], state[a, Q_Y]
            ch, sh = math.cos(heading), math.sin(heading)
            cos_h[a], sin_h[a] = ch, sh
            for i in range(N):
                nx[i] = ch * ct[i] - sh * st[i]
                ny[i] = sh * ct[i] + ch * st[i]
            if light:
                tx, ty = source_x - px, source_y - py
                per_tn = 1.0 / max(math.sqrt(tx * tx + ty * ty), 1.0)
                full, low, rest = scale * cover, shade if shaded else 1.0, (1.0 - shade) if shaded else 0.0
                for i in range(N):
                    dx, dy = nx[i] - tx, ny[i] - ty
                    facing = (nx[i] * tx + ny[i] * ty) * per_tn
                    lt[a, i] = full / (1.0 + (dx * dx + dy * dy) * per_falloff2) * (low + rest * (facing if facing > 0.0 else 0.0))
            else:
                for i in range(N):
                    lt[a, i] = 0.0
            for i in range(N):
                smell[i] = 0.0
            first, last = (n, c) if a < n else (0, n)  # whose scent it can smell: the other lifeform's
            wide = 1.0 if a < n else girth
            for b in range(first, last):
                bx, by, strength = px - state[b, Q_X], py - state[b, Q_Y], given[b]
                for i in range(N):
                    dx, dy = bx + wide * nx[i], by + wide * ny[i]
                    smell[i] += strength / (1.0 + (dx * dx + dy * dy) * per_range2)
            if a < n:
                for i in range(N):
                    food[a, i], other[a, i] = lt[a, i] + noise1[k, a, i], smells * smell[i] + noise2[k, a, i]
            elif stir > 0.0:
                for i in range(N):
                    stirred[i] = 0.0
                for b in range(first, last):
                    bx, by, strength = px - state[b, Q_X], py - state[b, Q_Y], stir * state[b, Q_SWUM]
                    for i in range(N):
                        dx, dy = bx + wide * nx[i], by + wide * ny[i]
                        stirred[i] += strength / (1.0 + (dx * dx + dy * dy) * per_stir2)
                for i in range(N):
                    food[a, i], other[a, i] = smell[i] + noise1[k, a, i], stirred[i] + noise2[k, a, i]
            else:
                for i in range(N):
                    food[a, i], other[a, i] = smell[i] + noise1[k, a, i], lt[a, i] + noise2[k, a, i]
        # every cell's network, its cilia and its move
        for a in range(c):
            g = geno[a]
            new, energy, damage = state[a, Q_NEW] != 0.0, state[a, Q_ENERGY], (state[a, Q_DAMAGE] if a < n else 0.0)
            state[a, Q_NEW] = 0.0
            open1 = min(max(3.0 - 4.0 * o[a, SWIM], -1.0), 1.0) * gain[g]
            open2 = min(max(4.0 * o[a, SWIM + KEEP - 1] - 2.0, -1.0), 1.0) * gain[g] if h > 0 else 0.0
            near = 0.0
            if h > 0:
                total = 0.0
                for i in range(N):
                    x[i] = other[a, i] if other[a, i] > 0.0 else 0.0
                    total += x[i]
                mean = total / WALL
                level = mean if new else state[a, Q_LEVEL2]
                state[a, Q_LEVEL2] = level + (mean - level) * per_adapt
                near = mean / (1.0 + mean)
                if open2 != 0.0:
                    below = 1.0 / (level + level_floor)
                    for i in range(N):
                        r2[i] = _log((x[i] + floor) * below)
            total = 0.0
            for i in range(N):
                x[i] = food[a, i] if food[a, i] > 0.0 else 0.0
                total += x[i]
            mean = total / WALL
            if a >= n:
                if told:
                    damage = mean / (1.0 + mean)
            most = dash if a < n else sprint
            if most != 1.0:
                held = o[a, dial if a < n else dial_h]
                pushed[a] = min(max(4.0 * held - 1.0, 0.0), 1.0) + (most - 1.0) * min(max(4.0 * held - 2.0, 0.0), 1.0)
            level = mean if new else state[a, Q_LEVEL]
            state[a, Q_LEVEL] = level + (mean - level) * per_adapt
            below = 1.0 / (level + level_floor)
            for i in range(N):
                r1[i] = _log((x[i] + floor) * below)
            # the swimmer's 24 weights to each neuron, in one sum
            o00, o01, o02, o03, o04, o05, o06, o07 = o[a, 0], o[a, 1], o[a, 2], o[a, 3], o[a, 4], o[a, 5], o[a, 6], o[a, 7]
            o08, o09, o10, o11, o12, o13, o14, o15 = o[a, 8], o[a, 9], o[a, 10], o[a, 11], o[a, 12], o[a, 13], o[a, 14], o[a, 15]
            o16, o17, o18, o19, o20, o21, o22, o23 = o[a, 16], o[a, 17], o[a, 18], o[a, 19], o[a, 20], o[a, 21], o[a, 22], o[a, 23]
            for i in range(SWIM):
                acc[i] = (Ws[g, 0, i] * o00 + Ws[g, 1, i] * o01 + Ws[g, 2, i] * o02 + Ws[g, 3, i] * o03
                          + Ws[g, 4, i] * o04 + Ws[g, 5, i] * o05 + Ws[g, 6, i] * o06 + Ws[g, 7, i] * o07
                          + Ws[g, 8, i] * o08 + Ws[g, 9, i] * o09 + Ws[g, 10, i] * o10 + Ws[g, 11, i] * o11
                          + Ws[g, 12, i] * o12 + Ws[g, 13, i] * o13 + Ws[g, 14, i] * o14 + Ws[g, 15, i] * o15
                          + Ws[g, 16, i] * o16 + Ws[g, 17, i] * o17 + Ws[g, 18, i] * o18 + Ws[g, 19, i] * o19
                          + Ws[g, 20, i] * o20 + Ws[g, 21, i] * o21 + Ws[g, 22, i] * o22 + Ws[g, 23, i] * o23)
            for i in range(N):
                acc[i] += open1 * r1[i]
            if open2 != 0.0:
                for i in range(N):
                    acc[i] += open2 * r2[i]
            for i in range(KEEP_PAD):
                acc[SWIM + i] = on_energy[g, i] * energy + on_damage[g, i] * damage + on_near[g, i] * near
            for j in range(KEEP):
                oj = o[a, SWIM + j]
                for i in range(KEEP_PAD):
                    acc[SWIM + i] += Wk[g, j, i] * oj
            if six:  # apart from the five, so that a keeper of five lives the life it lived before there were any of six
                oj = o[a, SWIM + KEEP]
                for i in range(KEEP_PAD):
                    acc[SWIM + i] += Wk[g, KEEP, i] * oj
            for i in range(PAD):
                y[a, i] += (acc[i] - y[a, i]) * rate[g, i]
            for i in range(PAD):
                z = y[a, i] + bias[g, i]
                z = 500.0 if z > 500.0 else z
                z = -500.0 if z < -500.0 else z
                o[a, i] = 1.0 / (1.0 + _exp(-z))
            along, across, beats = 0.0, 0.0, 0.0
            for i in range(N):
                along += o[a, i] * cta[g, i]
                across += o[a, i] * sta[g, i]
                beats += o[a, i]
            ch, sh = cos_h[a], sin_h[a]
            x0, y0 = state[a, Q_X], state[a, Q_Y]
            px, py = x0 + v_max * pushed[a] * (ch * along - sh * across), y0 + v_max * pushed[a] * (sh * along + ch * across)
            r = math.sqrt(px * px + py * py)
            if r > clamp_radius:
                px, py = px * (clamp_radius / r), py * (clamp_radius / r)
            state[a, Q_X], state[a, Q_Y] = px, py
            state[a, Q_SWUM] = math.sqrt((px - x0) * (px - x0) + (py - y0) * (py - y0)) / top
            state[a, Q_HEADING] = state[a, Q_HEADING] + omega_max * beats * sin_alpha[g] + turn[k, a]
            beaten[a] = beats / WALL
        # the light feeds and harms the light-eaters; the hunters eat those they touch
        for j in range(h):
            ate[j] = 0.0
        for a in range(n):
            energy, damage, effort = state[a, Q_ENERGY], state[a, Q_DAMAGE], beaten[a]
            soaked, hurt = 0.0, 0.0
            if light:
                for i in range(N):
                    over = lt[a, i] - damage_at
                    soaked += lt[a, i] / (1.0 + lt[a, i])
                    hurt += over if over > 0.0 else 0.0
            raw = energy + eta * (soaked / WALL) - (c0 + c1 * (effort * pushed[a] * pushed[a]))
            new_energy = min(max(raw, 0.0), 1.0)
            damage = max(0.0, damage + damage_rate * (hurt / WALL) - repair * damage) + overflow_harm * max(0.0, raw - 1.0)
            end = 0
            if new_energy <= 0.0:
                end = STARVED
                count[N_STARVED] += 1.0
            elif damage >= 1.0:
                end = BURNT
                count[N_BURNT] += 1.0
            elif h > 0:
                best, nearest = 1e300, 0
                for j in range(h):
                    dx, dy = state[a, Q_X] - state[n + j, Q_X], state[a, Q_Y] - state[n + j, Q_Y]
                    d2 = dx * dx + dy * dy
                    if d2 < best:
                        best, nearest = d2, j
                if best <= reach2:
                    end = EATEN
                    ate[nearest] += passed * new_energy
                    count[N_CATCHES] += 1.0
                    count[N_BY_DAY] += 1.0 if light else 0.0
                    count[N_RESERVE] += new_energy
            state[a, Q_ENERGY], state[a, Q_DAMAGE], dead[a] = new_energy, damage, end
            if state[a, Q_FIRST] != 0.0:
                if end:
                    state[a, Q_FIRST], state[a, Q_CAUSE], state[a, Q_DEATH] = 0.0, float(end), float(t + 1)
                else:
                    state[a, Q_FITNESS] += new_energy
                    state[a, Q_EFFORT] += effort
        for a in range(n, c):
            energy = min(state[a, Q_ENERGY] - (c0 + c1 * beaten[a] * pushed[a] * pushed[a]) * share + ate[a - n] / store, 1.0)
            dead[a] = STARVED if energy <= 0.0 else 0
            state[a, Q_ENERGY] = 0.0 if dead[a] else energy
            if state[a, Q_FIRST] != 0.0:
                if dead[a]:
                    state[a, Q_FIRST], state[a, Q_CAUSE], state[a, Q_DEATH] = 0.0, float(STARVED), float(t + 1)
                else:
                    state[a, Q_FITNESS] += energy
                    state[a, Q_EFFORT] += beaten[a]
            if dead[a]:
                count[N_HUNTERS] += 1.0
        if watch != 0:
            left = 0.0
            for a in range(0 if watch == WATCH_EATERS else n, n if watch == WATCH_EATERS else c):
                left += state[a, Q_FIRST]
            if left == 0.0:
                return -1
        # every dead cell's place is a newborn's
        for a in range(c):
            if dead[a]:
                b = int(count[N_BORN])
                count[N_BORN] += 1.0
                state[a, Q_HEADING], state[a, Q_X], state[a, Q_Y] = births[b, 0], births[b, 1], births[b, 2]
                state[a, Q_DAMAGE], state[a, Q_NEW], state[a, Q_SWUM] = 0.0, 1.0, 0.0
                if a < n:
                    hour = float((phase + t + 1) % day)
                    state[a, Q_ENERGY] = min(1.0, rule[R_AT_SUNRISE] + rule[R_RISE] * hour) if hour < rule[R_HALF_NIGHT] else 1.0 - c0 * (hour - rule[R_HALF_NIGHT])
                else:
                    state[a, Q_ENERGY] = rule[R_START]
                g = geno[a]
                for i in range(PAD):
                    y[a, i] = 0.0
                    o[a, i] = 1.0 / (1.0 + math.exp(-bias[g, i]))
        if births.shape[0] - int(count[N_BORN]) < c and t + 1 < t1:
            return t + 1
    return t1


@dataclass
class Team:
    """One pool's cells: which of the light-eaters' genomes and which of the hunters' (rows of the parameters given)."""

    eater: int
    hunter: int = 0


def _arrays(cfg: Config, eaters: Params, hunters: Optional[Params], strict: bool) -> List[np.ndarray]:
    """Both sides' networks, the hunters' after the light-eaters', in the order and the shapes the kernel takes them in."""
    both = [eaters] + ([hunters] if hunters is not None else [])
    for p in both:
        if p.nose is None or p.valve2 is None or p.body is None:
            raise ValueError("the compiled pool's cells are foragers")
    join = lambda k: np.ascontiguousarray(np.concatenate([getattr(p, k) for p in both]))  # noqa: E731
    W, alpha, theta = np.transpose(join("W"), (0, 2, 1)), join("alpha"), node_angles(cfg)
    if strict:
        return [np.ascontiguousarray(W), join("bias"), join("tau"), join("body"), join("nose"), join("gain"), alpha, np.sin(alpha), theta]
    wall, m, body, nose = cfg.n_wall, W.shape[1], join("body"), join("nose")
    if (wall, eaters.valve, eaters.valve2) != (WALL, SWIM, SWIM + KEEP - 1) or m not in (SWIM + KEEP, SWIM + KEEPS):
        raise ValueError("the searches' kernel is laid out for a forager of 29 neurons, or of 30")
    if W[:, :SWIM, SWIM:].any() or W[:, SWIM:, :SWIM].any() or body[:, :SWIM].any() or nose[:, :SWIM].any():
        raise ValueError("a forager's keeper acts through its valves alone, and it alone is told of the body")

    def rows(a: np.ndarray, width: int, fill: float = 0.0) -> np.ndarray:
        out = np.full(a.shape[:-1] + (width,), fill)
        out[..., :a.shape[-1]] = a
        return out

    lean = theta[None, :] + alpha[:, None]
    among = np.zeros((len(W), KEEPS, KEEP_PAD))
    among[:, :m - SWIM, :m - SWIM] = W[:, SWIM:, SWIM:]
    return [np.ascontiguousarray(W[:, :SWIM, :SWIM]), among, rows(join("bias"), PAD), rows(1.0 / join("tau"), PAD), rows(body[:, SWIM:, 0], KEEP_PAD),
            rows(body[:, SWIM:, 1], KEEP_PAD), rows(nose[:, SWIM:], KEEP_PAD), join("gain"), np.sin(alpha), np.cos(lean), np.sin(lean), np.cos(theta), np.sin(theta)]


def run_pools(cfg: Config, starts: Starts, row: int, rules: Rules, eaters: Params, hunters: Optional[Params], teams: Sequence[Team], *, seed: int, ticks: Optional[int] = None,
              strict: bool = False, stretch: int = STRETCH, watch: int = 0) -> Tuple[PoolResult, np.ndarray]:
    """Every team's pool on start ``row``, all with the same luck. Returns ``protocell.pool.PoolResult``, a row a team, and the
    first cells' mean beat ``(teams, cells)``. With ``watch`` a pool stops when the last first cell of that side has died: its
    scores and ends are then settled, and only they are right; the other side's and the whole pool's counts stop there too."""
    if starts.kind != "cave" or cfg.sense_contrast != 1.0 or cfg.sensing != "relative" or cfg.cloud_on != "both":
        raise ValueError("the shared pool is the cave's, its light and clouds as they are, its cells sensing relative light")
    n, h, N, one = rules.eaters, rules.hunters, cfg.n_wall, starts.take([row])
    if (h > 0) != (hunters is not None):
        raise ValueError("a pool has hunters if it is given any")
    if hunters is not None and eaters.bias.shape[1] != hunters.bias.shape[1]:  # a keeper of five beside one of six: a silent sixth, which nothing hears
        short = lambda p, q: replace(widen(p), dial=p.dial) if p.bias.shape[1] < q.bias.shape[1] else p  # noqa: E731
        eaters, hunters = short(eaters, hunters), short(hunters, eaters)
    if rules.dash != 1.0 and eaters.dial is None or hunters is not None and rules.sprint != 1.0 and hunters.dial is None:
        raise ValueError("a throttle needs a keeper to hold it")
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
    net, bias = _arrays(cfg, eaters, hunters, strict), np.concatenate([p.bias for p in (eaters, hunters) if p is not None])
    consts, half, m = constants(cfg, strict), cfg.day_ticks / 2.0, bias.shape[1]
    rule = np.zeros(N_RULE)
    rule[[R_PEAK, R_RANGE, R_REACH, R_PASSED, R_START, R_SHADE, R_ETA, R_NOSE]] = rules.scent_peak, rules.scent_range, rules.reach, rules.passed, rules.hunter_start, cfg.shade_floor, cfg.eta, rules.nose
    rule[[R_SPRINT, R_STIR, R_STIR_RANGE, R_TOLD, R_SHARE, R_STORE, R_GIRTH, R_TOP]] = rules.sprint, rules.stir, rules.stir_range, float(rules.told_scent), rules.upkeep / rules.store, rules.store, rules.girth, cfg.v_max
    rule[R_HUSH], rule[R_DASH] = rules.hush, rules.dash
    rule[R_HALF_NIGHT], rule[R_AT_SUNRISE], rule[R_RISE] = half, 1.0 - cfg.c0 * half, cfg.eta * cfg.fill_light / (1.0 + cfg.fill_light) - cfg.c0  # energy.start_reserve's
    k = len(teams)
    state, y, count = np.zeros((k, c, N_STATE)), np.zeros((k, c, m if strict else PAD)), np.zeros((k, N_COUNT))
    geno = np.array([[team.eater] * n + [len(eaters) + team.hunter] * h for team in teams], dtype=np.int64)
    if geno.size and (geno[:, :n].min() < 0 or geno[:, :n].max() >= len(eaters) or (h and (geno[:, n:].min() < len(eaters) or geno.max() >= len(bias)))):
        raise ValueError("a team names a light-eater and a hunter there is")
    state[:, 0, Q_X], state[:, 0, Q_Y], state[:, 0, Q_HEADING] = one.pos[0, 0], one.pos[0, 1], one.heading[0]
    if c > 1:
        state[:, 1:, Q_HEADING], state[:, 1:, Q_X], state[:, 1:, Q_Y] = first[:, 0], first[:, 1], first[:, 2]
    state[:, :n, Q_ENERGY], state[:, n:, Q_ENERGY], state[:, :, Q_NEW], state[:, :, Q_FIRST], state[:, :, Q_DEATH] = start_reserve(cfg, one.phase)[0], rules.hunter_start, 1.0, 1.0, -1.0
    o = np.full(y.shape, 0.5)
    o[:, :, :m] = 1.0 / (1.0 + np.exp(-np.clip(bias[geno], -500.0, 500.0)))
    valve, valve2, going = int(eaters.valve), int(eaters.valve2), np.ones(k, dtype=bool)
    dials = -1 if eaters.dial is None else int(eaters.dial), -1 if hunters is None or hunters.dial is None else int(hunters.dial)
    for t0 in range(0, T, stretch):
        if not going.any():
            break
        t1 = min(t0 + stretch, T)
        draw = lambda name, per, sd: (np.stack([g.standard_normal((t1 - t0, *per)) for g in streams[name]], axis=1) * sd if sd > 0 else np.zeros((t1 - t0, c, *per)))  # noqa: E731
        noise1, noise2, turn = draw(STREAM_SENSORS, (N,), cfg.sensor_noise_sd), draw(STREAM_SCENT, (N,), cfg.sensor_noise_sd), draw(STREAM_MOTION, (), cfg.rotation_noise_sd)
        for w in np.flatnonzero(going):
            t = t0
            while 0 <= t < t1:
                if births.shape[0] - int(count[w, N_BORN]) < c:
                    births = np.concatenate([births, np.array([_place(places, cfg) for _ in range(BIRTHS)])])
                rest = (sched, noise1, noise2, turn, births, state[w], y[w], o[w], count[w])
                if strict:
                    t = _pool(t, t1, t0, n, h, N, m, watch, valve, valve2, *dials, cfg.day_ticks, phase, consts, rule, geno[w], *net, *rest)
                else:
                    t = _swift(t, t1, t0, n, h, N, watch, *dials, cfg.day_ticks, phase, consts, rule, geno[w], *net, *rest)
            going[w] = t >= 0
    e, u = state[:, :n], state[:, n:]
    ints = lambda j: count[:, j].astype(np.int64)  # noqa: E731
    result = PoolResult(e[:, :, Q_FITNESS] / T, e[:, :, Q_FIRST] != 0.0, e[:, :, Q_CAUSE].astype(np.int64), e[:, :, Q_DEATH].astype(np.int64), u[:, :, Q_FITNESS] / T, u[:, :, Q_FIRST] != 0.0,
                        u[:, :, Q_DEATH].astype(np.int64), ints(N_CATCHES), ints(N_BY_DAY), count[:, N_RESERVE].copy(), ints(N_BURNT), ints(N_STARVED), ints(N_HUNTERS), ints(N_BORN),
                        np.full(k, T, dtype=np.int64))
    return result, state[:, :, Q_EFFORT] / T
