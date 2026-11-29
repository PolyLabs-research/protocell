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

## 9. The pilot's outcome, and the test's grid

(Added after the pilot, before the test.)
