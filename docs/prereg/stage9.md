# Plan: stage 9 — the rule the generalists suggest

**Written:** 2026-11-28, after the owner's decision D80 ("merge, and go with 2"), before the pilot or the test ran.

## 1. The question

The claim so far: in these worlds a cell of interacting parts does better than every simple rule tried (stages 5c to
8e). The rules tried are B2r, B5, B6 and B8, each with one setting re-tuned per world (stage 7). Every generalist read so
far does something none of them does: it runs nearly all day in loops of a fixed curvature, swims faster after the light
it feels rises (D75, D77), and steers by its own shading where its body shades itself (D45, D61). Written as a rule,
that is simple. Does the rule do what the generalists do?

- If a rule written from the generalists' behaviour, tuned per world as the other rules were, reaches them, their
  advantage was a better simple rule that evolution found and nobody had tried.
- If it does not, the network does more than this caricature of it.

## 2. The rule, B9 (`protocell.sim.CircleAndSurge`; tested in `tests/test_stage9.py`)

- **Its memory:** an exponential average m of the wall's mean sensed light, with time constant `tau`, starting at the
  first reading. **Its trend:** log((mean + 0.01) / (m + 0.01)), m from the ticks before.
- **How hard it beats:** every node of one half of its wall at the level base + gain × trend, kept within 0 and 1.
  Turning comes from the total beat (omega is proportional to it and to the sine of the cilium angle), so with a
  non-zero cilium angle `alpha` the cell turns at a rate proportional to that level, and beating harder makes it faster
  at the same curvature: it swims in loops, faster after the light rises. That is how the generalists' circles climb.
- **Which half:** the half that pulls it toward the direction of (1, 0) + `steer` × F in the body's frame, F the wall's
  first Fourier mode over half the wall's summed light: the light's contrast across the body, pointing to its brighter
  side. Where the body gives no direction (a translucent cell), F is small and noisy and the cell keeps to its heading;
  where it shades itself, F is large and the cell heads for the brighter side. Nothing switches between the two but the
  light, as in the generalists.
- **In the dark** (the mean below 0.01, as for every rule) it rests.
- **Five settings:** `alpha`, `base`, `gain`, `tau`, `steer`. B9 reads the light directly, as the other rules do (the
  sensor does not touch them).
- Its settings may differ cell by cell, so a grid runs as one batch; a test checks that each cell has exactly the life
  it has alone, bit for bit, and so for a batch of generalists.

## 3. The pilot (`experiments/stage9.py --phase pilot`; not a result, and it sets no criterion)

- Seed 80 (its own starts), 16 starts in each of the four trained worlds, on the reference. B9 over a broad grid of 480
  settings: alpha 0, 0.25, 0.5, 0.8; base 0.25, 0.5, 0.75, 1; gain 0, 5, 15, 40; tau 5, 20, 80 (only 20 when the gain is
  0, where the memory does nothing); steer 0, 3, 30. Beside it, sitting still and the nineteen generalists.
- **The test's grid is set from it by this rule, fixed now:**
  1. For each setting and each trained world, the best pilot fitness at each of its values (the best over the other
     settings).
  2. Keep a value if, in at least one trained world, that best is within 0.01 of the world's best.
  3. Where a world's best has a setting at the grid's edge, add the next value out: alpha 1.2 (and never below 0); base
     nothing above 1 and 0.125 below 0.25; gain 80 above 40; tau 2 below 5 and 200 above 80; steer 100 above 30.
  4. The test's grid is every combination of the kept values (with no gain, one memory, as above). If that is more than
     300 settings, the margin of step 2 is halved until it is not.
- The pilot's numbers and the grid it gives are added below (§8) before the test runs.

## 4. The test (`experiments/stage9.py --phase test`)

- On the reference, on this machine, at seeds 82 and 83 (fresh): stage 8's nine worlds, starts 1–50 choose and 51–150
  report, with shared noise and sky (stage 7's protocol).
- **The old bar:** B2r, B5, B6 and B8 over their grids, the best on starts 1–50, as in stages 7 to 8e.
- **B9 tuned per world:** the best setting of the test's grid on that world's starts 1–50.
- **B9 general:** one setting, the best by its mean over the four trained worlds' starts 1–50, used unchanged in all
  nine, as a generalist is one cell.
- **The new bar:** in each world, the better of the old bar and B9 tuned per world on starts 1–50.
- **The generalists:** stage 8e's nineteen at 800 generations. The median generalist in a world is the tenth of the
  nineteen by its mean on starts 51–150 there.
- **Measures (stage 7's):** a cell's fitness less a bar's, with a 95% interval (paired bootstrap, 10,000 resamples), and
  the share of the gap from sitting still to the bar that it closes. A cell does a bar's job at 0.9 of the gap or more;
  it beats the bar when the interval is above 0.
- One process per world, one world at a time, beside the CPU governor (see §7).

## 5. Criterion, and what is reported

- **R: B9 tuned per world reaches the generalists:** it closes at least 0.9 of the gap from sitting still to the median
  generalist in all four trained worlds.
- **Reported with no criterion:** in each of the nine worlds, B9 (tuned per world and general) against the old bar and
  against the median generalist; how many of the nineteen generalists still do the bar's job in all four trained worlds
  against the new bar, and in which worlds they beat it; B9's chosen settings, beside the generalists' cilium angles
  (0.43 to 1.02 rad, most near 0.5).

## 6. Predictions

1. R fails: B9 tuned per world falls short of 0.9 of the median generalist's gap in at least one trained world.
2. B9 tuned per world beats the old bar at home.
3. B9 tuned per world beats the old bar in at least 5 of the 9 worlds.
4. Against the new bar, at least 10 of the 19 generalists still do the bar's job in all four trained worlds.
5. B9 general does the old bar's job in all four trained worlds.
6. B9's chosen setting at home circles: its alpha is above 0.

## 7. Where it runs, and what it costs

- On this machine, one world at a time, with `~/lattice-lab-runs/search/governor2.sh` beside it: free. Two at a time
  trips the governor's 95 C pause every few seconds on this machine (the pilot ran so and took 4.0 hours), and the number
  of workers changes no result. *Amended after the pilot, before the test:* the test, with 288 settings, takes about a
  day.

## 8. The pilot's outcome, and the test's grid

**Ran:** `experiments/stage9.py --phase pilot` (code `3079489`), on the reference, on this machine, 4.0 hours (two worlds
at a time, often paused by the CPU governor), from a clean tree with warnings as errors; seed 80; data in
`docs/data/stage9/pilot/`. Not a result: 16 starts a world, its own seed.

| world | sitting still | the generalists' median (range) | B9 at its best (surviving) | its setting |
|---|---|---|---|---|
| home | 0.158 | 0.629 (0.617–0.637) | 0.631 (100%) | alpha 0, base 0.5, gain 40, tau 20, steer 0 |
| flicker | 0.173 | 0.594 (0.557–0.627) | 0.512 (81%) | alpha 0, base 0.25, gain 40, tau 20, steer 3 |
| spot | 0.135 | 0.583 (0.558–0.602) | 0.205 (0%) | alpha 0, base 0.75, gain 40, tau 5, steer 3 |
| shaded | 0.144 | 0.636 (0.597–0.645) | 0.621 (100%) | alpha 0.8, base 0.25, gain 40, tau 20, steer 30 |

- **What decided the grid** (each value's best pilot fitness, over the other settings):
  - gain: 40, the grid's top, is best in every world, so 80 is added;
  - alpha: 0 is best by far in three worlds (at home 0.631, against at most 0.209 at any other angle); when shaded
    every angle gives 0.621, the best at 0.8, the grid's top, so 1.2 is added;
  - base: 0.5 at home, 0.75 under the spot, 0.25 under flicker and when shaded (the grid's bottom, so 0.125 is added);
  - tau: 20 in three worlds, 5 under the spot (the bottom, so 2 is added);
  - steer: 0 at home, 3 under flicker and the spot, 30 when shaded (the top, so 100 is added).
- **The margin went down to 0.0000049.** At 0.01 the rule kept 1,280 settings, mostly because when shaded every cilium
  angle, and most gains and memories, came within a few thousandths of the best. Halved until no more than 300 remained,
  it left each world's best value of each setting and the next values out at the edges.
- **The test's grid: 288 settings:** alpha 0, 0.8, 1.2; base 0.125, 0.25, 0.5, 0.75; gain 40, 80; tau 2, 5, 20; steer
  0, 3, 30, 100.
- **Seen, and not acted on:** at home B9 at its best matches the generalists' median on these starts without circling,
  and under the spot it never survives. The criterion and the predictions (§5, §6) were written before the pilot and are
  not changed.
- **A diagnostic look before the test** (`~/protocell-runs/s9diag/look.py`, outside the repository; the pilot's world
  and seed, four of its starts, 60,000 ticks; not a result): because every circling setting failed at home, I checked
  that circling B9 cells circle as built. They do (0.014 to 0.03 rad a tick on average), and do not climb: none of the
  circling settings came near the light from the far side, where the straight one reached it from all four starts. No
  fault was found and nothing was changed.

## 9. The owner's answers

- On D79 C: "merge, and go with 2" (D80), read as the stronger bar recommended there.

## 10. Outcome (2026-11-29; D82, D83)

- **The pilot** placed the test's grid at 288 settings (§8).
- **R fails:** B9 tuned per world closes 1.01 of the gap from sitting still to the median generalist at home, 0.91
  under flicker, 0.99 when shaded and 0.22 under the spot.
- **In eight of the nine worlds B9 tuned per world closes at least 0.9 of that gap;** it is level with the median
  generalist at home and under slow clouds and above it at the fixed mouth and in the tighter economy. Under the spot
  not one life of its 288 settings survives on the choosing starts.
- **B9's best settings do not circle** (cilium angle 0 in eight worlds).
- **Against the old bar** B9 tuned per world beats it in 5 worlds, is level in 1 and below in 3.
- **The generalists against the new bar:** all nineteen still do the bar's job in all four trained worlds; each beats it
  in 2 to 6 of the nine worlds (the old bar: 5 to 8), all nineteen under the spot and the slow spot.
- **B9 with one setting everywhere** does the old bar's job at home and when shaded only.
- **Predictions:** 1, 2, 3 and 4 hold; 5 and 6 fail (I expected one setting of B9 to do the old bar's job in all four
  trained worlds, and B9's setting at home to circle).

## 11. An addition after the result: the home champions against B9 at home (2026-11-29; D83 C.3, D86)

**Written:** after the test's result (§10) and the owner's word ("all of 3", D86), before this ran.

- **The question:** at home the nineteen generalists are level with B9 (§10). The cells first said to beat every simple
  rule there were made at home only. Do they still beat the best simple rule now known?
- **The cells:** stage 7's four champions made at home: 3603 (a search from the hand-written cell, stage 5c), 6301
  (stage 6), 6402 and 6405 (stage 6b), each of which beat or matched B8 at home.
- **The run** (`experiments/stage9.py --phase home`): the four on the test's reporting starts at home (seed 82, starts
  51–150), on the reference, one process here, minutes. B9 tuned at home, the old bar, sitting still and the nineteen
  generalists are read from the test's own table of lives; sitting still is run again and must equal the table's, so
  that the lives are the test's.
- **Measures:** each champion's fitness less B9's with its 95% interval (paired bootstrap, 10,000 resamples, seed 83,
  new keys); the same against the old bar and the median generalist.
- **No criterion.** Predictions:
  1. Champion 6402 beats B9 at home (the interval is above 0).
  2. Its lead is under 0.02.
  3. None of the other three beats B9.
- **Said beforehand:** the test's result is known, and these four were chosen for having done well at home, so a lead
  here is the lead of the best of several cells made for this one world.

- **Outcome (2026-11-29; D88):** no home champion beats B9: 6402 is level with it (+0.006 [−0.001, +0.012]), 6405,
  3603 and 6301 are below it (−0.008 to −0.030). All four beat the old bar. Predictions 2 and 3 hold; 1 fails.
