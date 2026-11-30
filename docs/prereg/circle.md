# Plan: how a circle climbs

**Written:** 2026-11-27, after the owner's decision D71 ("carry on as recommended"; the third recommendation, D45 C3),
before the probe ran.

## 1. The question

Every generalist read so far swims in circles where its body gives it no direction (D45, D61, D66), and climbs toward
the light there all the same. Where it is translucent it reads nothing across its body (removing that costs nothing,
D45, D61), so whatever biases its circles must come from the light's change in time, which its adapting senses feel.

A circle can be made to drift up a gradient in two plain ways:
- **Curvature:** turn less (swim straighter) while the light rises, more while it falls. The sperm of sea urchins
  steer up a chemical gradient by modulating the curvature of their circles in this way.
- **Speed:** swim faster while the light rises.

Which, if either, do these cells do?

## 2. The probe (`experiments/circle_read.py`; it sets no criterion)

The five circling generalists D61 read: runs 8102, 8103 and 8104 at 800 generations, fresh runs 8202 and 8210 of stage
8b. On the reference, one process here.

- **A. Closed loop, at home,** 60 fresh starts at seed 77. Every daylight tick a cell is alive and moving (above a
  tenth of full speed): its speed and its turning, both from its beats (so the rotational noise is left out), the
  curvature (turning per radius travelled), and the trend of the light it felt (the wall's mean light now against ten
  ticks before). The ticks are sorted, cell by cell, into thirds by that trend, from most falling to most rising. And
  how fast it climbs: its velocity toward the light's source.
- **B. Open loop:** each network alone, the light even across its wall and without noise, held at a level for 600
  ticks, then rising (or falling) by 0.2% a tick for 200: about what a cell crossing the gradient at a few radii a tick
  feels. At a dim level (0.05) and a bright one (1.0). Its speed, turning and curvature on the ramp, from its 51st tick,
  beside the steady light's last 300 ticks.

## 3. Predictions

1. At least 4 of the 5 turn less per unit distance when the light they feel is rising: curvature in the rising third at
   most 0.9 of that in the falling third.
2. Speed matters less: at least 3 of the 5 swim within 5% of the same speed in the rising and the falling third.
3. Open loop, in dim light, at least 4 of the 5 curve less on a rising ramp than in steady light, and more on a falling
   one.
4. All five climb at home: their velocity toward the source while moving is positive on average.

## 4. What I had seen before writing this

The probe at the smoke test's size (four starts, a 2,000-tick day), to see that it runs: not a result, and its numbers
are not a guide to the real ones.

## 5. Part C: the oscillating light (planned after D75, before it ran)

`experiments/circle_wave.py`, no criterion. Steady ramps did not evoke the speed change the closed loop shows (D75 A.3),
but a circling cell feels the light rise and fall once a turn. So: each network alone, noiseless, the light even
across its wall, held for 600 ticks, then multiplied by exp(0.04 sin(2 pi t / P)) for 3,000 ticks. P is the cell's own
circle (2 pi over its mean turning in closed loop, middle third, from `docs/data/circle/`), and also half and twice
that; at the dim level (0.05) and the bright one (1.0). From the oscillation's 601st tick: speed, turning and
curvature in the thirds of the felt ten-tick trend, sorted as the closed loop sorted them.

Predictions (written before part C ran; its smoke test computes real numbers, so it is not run before this is
committed):
1. In dim light at its own circle's period, at least 4 of the 5 swim at least 10% faster in the rising third than in
   the falling one.
2. At least 4 of the 5 lean the same way open loop, at their own period in dim light, as in closed loop (faster while
   rising, or slower).
3. The curvature stays within 5% between the rising and the falling third, for at least 4 of the 5.

## 6. Part D: a turn resolved by its direction (planned after D84; the owner's word in D86; before it ran)

D75 concluded that the circles climb by speed. That does not follow (D84): a path that turns by a fixed amount per
distance is the same circle at any speed, and B9, built to do exactly that, circles without climbing. Something else
moves the generalists' circles. Part D looks for it; it sets no criterion. Code: `experiments/circle_phase.py`.

- **The cells:** D61's five circling generalists, as in parts A to C. Beside them, two forms of B9 as checks: one that
  circles with a speed that swings without stopping (alpha 0.5, base 0.5, gain 5, tau 20, steer 0) and stage 9's setting
  at home, which does not circle (alpha 0, base 0.5, gain 40, tau 20, steer 0).
- **The worlds:** home, and the spot (where the generalists beat every rule, D83). 60 fresh starts each at seed 84, on
  the reference, one process.
- **Every daylight tick a cell is alive and moving** (above a tenth of full speed, as in part A):
  - the direction it travels in the world: its heading as the tick begins plus the direction of its cilia's pull in the
    body's frame (from its beats). This is the velocity's direction before the pool's edge;
  - that direction less the bearing of the light's source from the cell: 0 is heading for the light;
  - its speed, and the body's turning (from the total beat, as in D75);
  - over the tick that follows, when that one counts too: the change of the pull's direction in the body's frame, and
    the change of the direction of travel (the path's turning, with the heading's noise in it). Read forward, so that
    a tick's own noise does not choose the sector it is counted in.
  - A cell that turns clockwise (a negative cilium angle) is mirrored, so that every body turns the same way.
- **Read in twelve sectors of 30 degrees by the direction of travel relative to the light:** the share of ticks spent in
  each, the progress toward the light a tick (speed times the cosine of that direction), the speed, the body's
  turning, the pull's turning and the path's turning.
- **The climb, split exactly in two:** the climb is the mean progress toward the light a tick. It is the sum of a speed
  part (the mean of the sectors' progress: what the cell would gain if it held every sector equally long) and a dwell
  part (the rest: what the time spent in each sector adds or takes away). For a path of fixed curvature the dwell part
  cancels the speed part.
- **Two sets of ticks:** all of them, and those in transit, more than a falloff length (600 R) from the source. At home
  the predictions are read in transit, where a cell is climbing and not circling at the mouth; under the spot, on all
  of them, since following the spot is the question there. Both are reported for both worlds.
- **Changed from D84's draft before anything was built:** the direction of travel is taken from the heading and the
  pull, not from the displacement (the pool's edge bends that); the split is in two parts, the draft's cross term
  folded into the dwell part; the turning is read over the tick that follows; the ticks in transit are set apart. The
  predictions are the draft's.

Predictions (written before any of it was built or run):
1. The circling B9 does not climb: at home its climb is within 0.05 R a tick of zero, and its dwell part cancels at
   least 80% of its speed part.
2. At home each of the five generalists climbs, and for at least 4 of them the dwell part cancels less than half of the
   speed part.
3. For at least 4 of the five at home, the path's turning rate heading for the light (within 60 degrees), over that
   heading away (beyond 120), is smaller than the same ratio of their speeds: the path's turning does not rise with
   the speed as the body's does.
4. The difference is in the pull, not the body: for at least 3 of the five at home, the pull's direction turns against
   the body's turning more while heading for the light than while heading away.
5. Under the spot the same holds as at home for prediction 2, for at least 4 of the five.

What I had seen before writing this: D75's and D77's data; stage 9's pilot and test (D82, D83); a look at four of the
pilot's starts with B9's circling settings, which turn and do not climb (D82 item 3); and the replays made for the
progress page, in which 8102's path at home is a bundle of loops that drifts. Nothing resolved by direction. Before the
run, the probe's tests ran at the smoke test's size: a noiseless B9 with a cilium angle, whose climb is nil and whose
dwell part cancels its speed part, as it must; and one generalist with two-thousand-tick days, whose numbers I did not
read.

**Outcome (2026-11-29; D89):** all five predictions hold. In transit at home the five generalists climb at +1.54 to
+1.71 R a tick, of which the dwell part is +1.03 to +1.38: they spend about twice as long heading for the light as away.
The body turns faster heading for the light and the path more slowly (0.59 to 0.94 of its rate heading away), because
the pull's direction turns against the body's turning more then. The circling B9 does not climb, and its dwell part
cancels its speed part. Under the spot the generalists close on the light the same way.
