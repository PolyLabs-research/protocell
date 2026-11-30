# Plan: stage 9b — one more rule, written from how the generalists' circles climb

**Written:** 2026-11-29, after part D (D89) and the owner's word ("all of 3", D86), before the pilot or the test ran.

## 1. The question

Stage 9 asked whether the generalists' lead is a simple rule nobody had written down. Its rule, B9, was built on a
reading that was wrong (D84), and its best settings do not circle: it reaches the generalists in eight of the nine
worlds another way, by speed, and dies under the travelling spot (D83). Part D found what the generalists do (D89):
their paths turn more slowly while they head for the light.

Written as a rule, does that reach them, and above all under the spot, where no rule has?

## 2. The rule, B12 (`protocell.sim.LoopAndLean`; tested in `tests/test_stage9b.py`)

- **Its memory and trend are B9's:** an exponential average m of the wall's mean sensed light (time constant `tau`), and
  log((mean + 0.01) / (m + 0.01)).
- **It swims in loops.** It beats one half of its wall, and the direction that half pulls toward moves round the wall
  each tick by `turn`. Its cilium angle is 0, so its body has no turn of its own: the pattern travelling round the wall
  turns its path, as the generalists' patterns do.
- **It leans.** The pattern moves by `turn` less `lean` times the trend (kept between 0 and 1 rad a tick): the path
  straightens while the light rises and curls while it falls.
- **It may swim faster too:** the half beats at the level `base` + `gain` × trend, kept within 0 and 1, as B9's does.
- **Where its body shades itself** it leans its pull toward the brighter side (`steer`), as B9 does.
- **In the dark** it rests, its pattern where it was.
- **Six settings:** `turn`, `lean`, `base`, `gain`, `tau`, `steer`. It reads the light directly, as every rule does.
- A test shows that without noise a loop that leans climbs and dwells on the headings that face the light, and a loop
  that does not lean goes nowhere.

## 3. The pilot (`experiments/stage9b.py --phase pilot`; not a result, and it sets no criterion)

- Seed 85 (its own starts), 16 starts in each of the four trained worlds, on the reference. B12 over 192 settings: turn
  0.04, 0.08, 0.16; lean 0, 2, 8, 32; base 0.5, 1; gain 0, 15; tau 5, 20; steer 0, 30.
- **The test's grid is set from it by stage 9's rule, fixed now:** a value is kept if, in at least one trained world,
  its best pilot fitness is within 0.01 of that world's best; where a world's best has a setting at the grid's edge the
  next value out is added (turn 0.02 below and 0.32 above; lean 128; base 0.25; gain 40; tau 2 below and 80 above;
  steer 100); the margin is halved until no more than 100 settings remain. (Stage 9 allowed 300. A third of that
  here, to keep the test to a few hours of one core.)
- The pilot's numbers and the grid it gives are added below (§9) before the test runs.

## 4. The test (`experiments/stage9b.py --phase test`)

- **Stage 9's test, for this one rule:** seeds 82 and 83, stage 8's nine worlds. B12's grid runs on starts 1–50; then
  B12 tuned per world (its best there) and B12 general (one setting, the best by its mean over the four trained
  worlds) run on starts 51–150.
- **Everything else is read from stage 9's own table of lives** on those starts: the old bar, B9 tuned per world,
  sitting still and the nineteen generalists. Sitting still is run again and must equal the table's, so that B12's
  lives are on the same starts with the same luck.
- **Measures:** stage 9's. Fitness less another's with a 95% interval (paired bootstrap, 10,000 resamples, new keys),
  and the share of the gap from sitting still that is closed.
- **The best rule now,** in each world: the best of the old bar, B9 and B12 on starts 1–50.
- One process, a world at a time, beside the CPU governor.

## 5. Criterion, and what is reported

- **R2: B12 tuned per world reaches the generalists:** it closes at least 0.9 of the gap from sitting still to the
  median generalist in all four trained worlds. (Stage 9's R, which B9 failed under the spot.)
- **Reported with no criterion:** in each of the nine worlds B12 (tuned per world and general) against the old bar, B9
  and the median generalist; how many of the nineteen generalists beat the best rule now, world by world; B12's chosen
  settings beside what part D measured in the generalists.

## 6. Predictions

1. R2 fails: B12 tuned per world falls short of 0.9 of the median generalist's gap in at least one trained world.
2. Under the spot B12 tuned there survives on more than half of its reporting starts (B9: none).
3. At home B12 tuned there closes at least 0.9 of the gap from sitting still to B9.
4. B12's chosen setting leans (lean above 0) in all four trained worlds.
5. Under the spot every generalist still beats the best rule now.

## 7. Said beforehand

- The reporting starts are stage 9's, and I have seen what the other cells and rules score on them. B12's settings are
  chosen on starts 1–50 and reported on 51–150, as B9's were.
- This is the one more rule the owner agreed to, tested once. Whatever it shows, no further rule follows it in this
  chapter.
- It cannot show that no simple rule could follow the spot; it is one rule.

## 8. Where it runs, and what it costs

- On this machine, one process, free: the pilot about three quarters of an hour of one core, the test about three
  hours, after stage 10a's probe, which is running.
  *Amended after the pilot, before the test (§9):* the test's grid is 480 settings, so the test takes about twelve hours
  of one core.

## 9. The pilot's outcome, and the test's grid

**Ran:** `experiments/stage9b.py --phase pilot` (code `63b549f`), on the reference, one process here, 46 minutes, from a
clean tree with warnings as errors; seed 85; data in `docs/data/stage9b/pilot/`. Not a result: 16 starts a world, its
own seed, the best of 192 settings. These are not stage 9's pilot's starts, so its numbers for the generalists are no
guide to these.

| world | sitting still | B12 at its best (surviving) | its setting (turn, lean, base, gain, tau, steer) |
|---|---|---|---|
| home | 0.161 | 0.658 (100%) | 0.04, 2, 0.5, 15, 20, 0 |
| flicker | 0.189 | 0.626 (100%) | 0.04, 2, 0.5, 15, 20, 0 |
| spot | 0.141 | 0.603 (100%) | 0.08, 8, 0.5, 15, 5, 0 |
| shaded | 0.143 | 0.600 (100%) | 0.16, 2, 0.5, 15, 20, 30 |

- **What decided the grid** (each world's best values, and the next value out where one sits at the grid's edge):
  - turn: 0.04 at home and under flicker (the bottom, so 0.02 is added), 0.08 under the spot, 0.16 when shaded (the
    top, so 0.32);
  - lean: 2 in three worlds, 8 under the spot;
  - base: 0.5 in all four (the bottom, so 0.25);
  - gain: 15 in all four (the top, so 40);
  - tau: 20 in three worlds (the top, so 80), 5 under the spot (the bottom, so 2);
  - steer: 0 in three worlds, 30 when shaded (the top, so 100).
- **The rule could not meet its cap, and the plan is amended here, before the test.** Each world's best values with the
  next value out at the edges are already 480 settings (5 turns, 2 leans, 2 bases, 2 gains, 4 memories, 3 steers), at
  the smallest margin, 0.00001; at 0.01 the rule keeps 1,440. The cap of 100 was mine, set to keep the test short. The
  rule that chooses the values is stage 9's and is kept; the cap is lifted to 480. The test then takes about twelve
  hours of one core in place of three. Nothing of the test had run.
- **The test's grid: 480 settings:** turn 0.02, 0.04, 0.08, 0.16, 0.32; lean 2, 8; base 0.25, 0.5; gain 15, 40; tau 2, 5,
  20, 80; steer 0, 30, 100.
- **Seen, and not acted on:**
  - Under the spot B12 at its best survives on all sixteen of the pilot's starts, where no setting of B9 survived any.
  - Without leaning (lean 0) B12's best is 0.617 at home, 0.501 under flicker and 0.494 under the spot. Its pattern
    turns at a fixed rate whatever its speed, so swimming faster toward the light does move it, unlike the loop of
    D89's check, whose turning went with its speed. Leaning adds to that: 0.658, 0.626 and 0.603.
  - The criterion and the predictions (§5, §6) were written before the pilot and are not changed.

## 10. Outcome (2026-11-30)

**Ran:** `experiments/stage9b.py --phase test` (code `760a188`), on the reference, one process here, 15.9 hours with the
governor's pauses, from a clean tree with warnings as errors; seeds 82 and 83; data in `docs/data/stage9b/test/`.

**R2 holds.** B12 tuned per world closes 1.04 (home), 1.08 (flicker), 1.02 (the spot) and 0.97 (shaded) of the gap from
sitting still to the median generalist.

Starts 51–150; B12's setting as turn, lean, base, gain, tau, steer:

| world | B12 tuned here (surviving; its setting) | B12, one setting | old bar | B9 tuned here | median generalist | B12 tuned less the median generalist [95%] | share of its gap | generalists that beat the best rule now |
|---|---|---|---|---|---|---|---|---|
| home | 0.648 (100%; 0.04, 2, 0.25, 15, 20, 0) | 0.592 | 0.553 | 0.632 | 0.628 | +0.020 [+0.017, +0.023] | 1.04 | 0 of 19 |
| flicker | 0.609 (93%; 0.02, 8, 0.25, 40, 5, 0) | 0.561 | 0.580 | 0.537 | 0.576 | +0.033 [+0.020, +0.046] | 1.08 | 0 |
| the spot | 0.593 (100%; 0.08, 8, 0.5, 15, 5, 0) | 0.586 | 0.509 | 0.239 | 0.584 | +0.009 [+0.007, +0.011] | 1.02 | 5 |
| shaded | 0.620 (100%; 0.16, 8, 0.25, 15, 20, 100) | 0.582 | 0.591 | 0.628 | 0.634 | −0.013 [−0.017, −0.011] | 0.97 | 14 (the best rule there is B9) |
| fixed mouth | 0.666 (100%; 0.02, 8, 0.25, 40, 20, 0) | 0.628 | 0.657 | 0.659 | 0.652 | +0.014 [+0.011, +0.018] | 1.03 | 0 |
| tighter | 0.575 (100%; 0.04, 2, 0.25, 40, 20, 0) | 0.436 | 0.397 | 0.517 | 0.496 | +0.080 [+0.072, +0.088] | 1.22 | 0 |
| sweep and flicker | 0.584 (99%; 0.04, 8, 0.5, 15, 20, 0) | 0.498 | 0.522 | 0.470 | 0.500 | +0.083 [+0.067, +0.101] | 1.24 | 0 |
| slow clouds | 0.620 (100%; 0.04, 2, 0.5, 40, 20, 0) | 0.509 | 0.539 | 0.558 | 0.566 | +0.054 [+0.044, +0.065] | 1.13 | 0 |
| slow spot | 0.622 (100%; 0.02, 8, 0.25, 40, 5, 0) | 0.577 | 0.529 | 0.557 | 0.587 | +0.035 [+0.032, +0.038] | 1.08 | 0 |

- **B12 tuned per world is the best rule in eight of the nine worlds,** and beats the median generalist in those eight.
  When shaded B9 stays the best rule, and B12 is 0.013 below the median generalist.
- **Under the spot it survives every start** and scores 0.593, where B9 scores 0.239 and the old bar 0.509.
- **The generalists against the best rule now:** none beats it in seven worlds. Under the spot 5 of the 19 beat it (by
  0.003 to 0.009), 12 are below it (by 0.006 to 0.029) and 2 are level. When shaded 14 beat B9 (by up to 0.016), as in
  stage 9. Below it, with the interval under 0: all 19 at home, at the fixed mouth, in the tighter economy, under the
  sweep with clouds, under slow clouds and under the slow spot; 17 under flicker.
- **They still do its job** (0.9 of the gap) in all four trained worlds, all nineteen; at the fixed mouth 19, under the
  slow spot 18, under slow clouds 5, under the sweep with clouds 1, in the tighter economy none.
- **One setting everywhere** (B12 general: turn 0.04, lean 8, base 0.5, gain 15, tau 5, steer 30) closes 0.92, 0.97, 1.01
  and 0.89 of the median generalist's gap in the trained worlds, and 0.84 to 0.99 in the five held back. It is below
  the median generalist in six worlds, level in two, and above it under the spot by 0.002.
- **B12's settings beside the generalists' own turning** (part D, in transit): its loops turn 0.04 rad a tick at home
  and 0.08 under the spot before leaning; the five generalists' paths turn 0.06 to 0.10 a tick heading away from the
  light at home and 0.07 to 0.12 under the spot. Its setting leans in every world (2 or 8), and swims faster while the
  light rises in every world (gain 15 or 40).
- **Counted after the fact** (not in the plan; means only, no intervals):
  - B12 general does the old bar's job in all nine worlds (0.92 to 1.21 of its gap; 0.96 to 1.21 in the trained four).
    By stage 8's test a cell that does so is a generalist.
  - As one cell for every world, each of the nineteen generalists is above it: over the four trained worlds they
    average 0.595 to 0.620 and it 0.580; over all nine, 0.568 to 0.597 and it 0.552.
  - Tuned per world, B12 averages 0.618 over the trained four and 0.615 over the nine.
- **Predictions:** 2, 3 and 4 hold. 1 and 5 fail: I expected B12 to fall short of the generalists in at least one
  trained world (it reaches them in all four), and every generalist still to beat the best rule under the spot (5 of
  19 do).
