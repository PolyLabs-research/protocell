# Plan: stage 10a — a world in which managing light depends on the cell's own state

**Written:** 2026-11-29, after the owner's direction (D85, D86: a second system, the five wirings first), before the
probe ran. Built on branch `chapter2` while the wrap-up's probes waited for the machine.

## 1. The question

The second system is to sense the cell's own state, its reserve and its damage, and to act through the first (D85). It
has a job only in a world where the right light depends on that state. The cell's first system cannot supply it: it
senses light relative to its recent level, so it cannot tell bright light from harmful light, and it has no sense of its
reserve.

Is there such a world among simple changes to stage 8's worlds, and which change makes it?

## 2. Two kinds of harm

- **The threshold's** (the founding plan's stage 2; the cave's law): light above 4 harms. Its rate is set so that an hour
  at the mouth at noon kills a translucent cell; damage is repaired with a time constant of two hours, as in the cave.
- **Overflow:** light a full cell cannot store harms it. Each tick, the reserve that did not fit under its cap is added
  to the damage, times a constant set so that twenty minutes of a full cell resting at the mouth at noon kill. The
  reading: excitation a cell with full stores cannot use does the damage; a hungry cell uses all it takes in.
- **Both together:** the threshold's harm and overflow at once, so that a hungry cell may not feed in the brightest
  light either.
- Each constant is the cell's: set once from home's economy and used unchanged in every world.
- Both are off by default, and with them off every earlier life is what it was, bit for bit (tested).

## 3. The economy, reduced (part "economy"; exact; no criterion)

The cell reduced to its reserve and its damage, resting, free to sit in any light up to the brightest on offer at that
hour. For each kind of harm (none, the threshold's, overflow, both), in home's economy and the spot's tighter one, from
a start every half hour of the day:
- **the ceiling:** the best any policy could do knowing the reserve, the damage and the hour (dynamic programming on a
  grid, a step a minute);
- **the brightest light:** what today's generalists do;
- **the best level held:** one light level, chosen best: the most a rule that reads only the light could do here;
- **two levels by the body:** a high level while hungry and unhurt, a low one otherwise, the four settings chosen best.

**What a scratch calculation of this model showed before this was written** (outside the repository; not a result; the
part repeats it):
- Under the threshold's harm the best level held scores what the ceiling scores, within the grid's error (0.002 to
  0.012), and so it does with the threshold at 1.5, with damage that dims photosynthesis, and with repair that draws on
  the reserve. A level can always be found that feeds the cell and does it little harm. The body's state is worth
  nothing there.
- Under overflow the best level held scores 0.398, with a third of its starts dying, where the ceiling is 0.684: no
  one level both fills the cell by dusk and spares it once it is full. Two levels by the body score 0.688. The reserve
  is needed, and one switch on it is all this reduced cell needs.
- Sitting in the brightest light kills under either harm.

## 4. The probe (part "probe"; the reference simulator)

The reduced cell sits where it likes. The real one must travel, cannot hold a place for free, and meets clouds and a
light that moves. So the same question in the simulator:

- **Worlds:** stage 8's four trained worlds, under the threshold's harm, under overflow, and under both together. Seed
  86 (fresh): starts 1–16 choose a rule's settings, 17–32 report.
- **Cells and rules:**
  - sitting still;
  - stage 8e's nineteen generalists, as they are;
  - B9 at stage 9's setting for that world (a light-only rule that makes for the light);
  - **B10, a light level held** (`protocell.sim.HoldLevel`): B9, but above its level it backs out of the light. It reads
    the light's level, as the other rules may. Light-only. Grid: level 0.3, 0.6, 1, 1.5, 2.5, 4, 7; gain 40, 80; memory
    5, 20; base 0.25, 0.5; steer 0, 3 (30, 100 when shaded); cilium angle 0: 112 settings;
  - **B11, the level chosen by the body** (`protocell.sim.BodyRule`): B10 with a high level while it is feeding and
    unhurt and a low one otherwise; it stops feeding when its reserve reaches `full` and starts again a `band` below.
    Its motor settings are B10's best in that world; grid: high 4, 8, none; low 0.3, 0.6, 1; full 0.9, 0.98; band 0.02,
    0.1; hurt 0.3, 0.7: 72 settings.
- **Two marks of a world in which managing depends on the cell's state:**
  - **M1, today's cells cannot cope:** in every trained world fewer than a tenth of the generalists' lives survive;
  - **M2, the body is needed:** the best body rule (B11) beats the best light-only rule (the better of B9 and B10) by at
    least 0.05, in at least 3 of the 4 trained worlds.
- **Reported:** each cell's and rule's fitness, survival and cause of death; how far B11 falls below the reduced
  model's ceiling in each world (the room left above one switch).

## 5. Predictions (written before the probe ran)

1. Under the threshold's harm the body is not needed: M2 fails.
2. Under overflow the generalists cannot cope and the body is needed: M1 and M2 hold.
3. Under overflow the body rule is within 0.05 of the reduced ceiling at home, and more than 0.05 below it under the
   spot: room is left where the light travels.
4. Under overflow the generalists die of the harm more than of hunger, in at least 3 of the 4 worlds.
5. Under both harms together the generalists cannot cope and the body is needed, as under overflow alone: M1 and M2
   hold.

**Amended 2026-11-29, before the probe ran:** the owner, asked which kind of harm to build on, answered "id like to test
a couple of harms to compare what changes". The probe already set the two kinds side by side; both together is added
as a third case, with prediction 5. Nothing of the probe had run.

## 6. What it cannot show

- That one switch is all a cell needs in the chosen world. The probe's body rule is one rule; the wirings of stage 10b
  test that question on evolved cells.
- Anything about a cell with a second system. No cell is evolved here.

## 7. Where it runs, and what it costs

- The economy: here, seconds to minutes.
- The probe: twelve jobs (four worlds, three cases of harm), each about a quarter of an hour of one core; here, free
  (the owner: "local now").

## 8. The owner's call, after the probe

Which harm stage 10 is built on, with the three cases side by side. If predictions 1 and 2 hold, I will recommend
overflow, alone or with the threshold: under the threshold's harm alone the second system would have nothing to say.

## 9. Outcome (2026-11-29)

**Ran:** the economy (code `45bb62e`, 85 seconds) and the probe (code `e2dcb31`, on the reference, one world at a time
here, 5.9 hours with the governor's pauses, from a clean tree with warnings as errors; seed 86); data in
`docs/data/stage10a/`.

**The probe** (starts 17–32; fitness, with the share of lives surviving; the body adds = B11 less the better of B9 and
B10):

| harm | world | the nineteen generalists: median (their lives surviving) | B9 | B10, a level held | B11, by the body | the body adds |
|---|---|---|---|---|---|---|
| threshold | home | 0.177 (0%) | 0.221 | 0.641 (100%) | 0.629 (100%) | −0.012 |
| threshold | flicker | 0.342 (22%) | 0.540 | 0.532 (81%) | 0.522 (81%) | −0.018 |
| threshold | spot | 0.158 (0%) | 0.244 | 0.224 (0%) | 0.222 (0%) | −0.022 |
| threshold | shaded | 0.637 (100%) | 0.636 | 0.628 (100%) | 0.623 (100%) | −0.012 |
| overflow | home | 0.224 (7%) | 0.208 | 0.394 (56%) | 0.628 (100%) | +0.234 |
| overflow | flicker | 0.357 (24%) | 0.395 | 0.429 (56%) | 0.461 (69%) | +0.031 |
| overflow | spot | 0.579 (100%) | 0.244 | 0.224 (0%) | 0.222 (0%) | −0.022 |
| overflow | shaded | 0.310 (32%) | 0.279 | 0.369 (56%) | 0.600 (100%) | +0.231 |
| both | home | 0.125 (0%) | 0.149 | 0.394 (56%) | 0.609 (100%) | +0.214 |
| both | flicker | 0.238 (0%) | 0.381 | 0.474 (69%) | 0.512 (69%) | +0.038 |
| both | spot | 0.158 (0%) | 0.244 | 0.224 (0%) | 0.222 (0%) | −0.022 |
| both | shaded | 0.286 (27%) | 0.275 | 0.368 (56%) | 0.600 (100%) | +0.232 |

- **The marks, as written, fail under all three harms.** M1 asked that the generalists fail in every trained world, and
  M2 that the body be needed in three of the four.
- **Under the threshold's harm the body adds nothing in any world** (−0.01 to −0.02), as the economy said: a level held
  does the job at home. The generalists die at home and under the spot, and are untouched when shaded, where the
  cell's own shading keeps its wall under the threshold.
- **Under overflow the body is needed at home and when shaded** (+0.23 in each: 100% surviving against 56%), is worth
  little under flicker (+0.03) and nothing under the spot. There the generalists are not harmed at all (0.579, all
  surviving): in the spot's tighter economy they never fill.
- **Both together is overflow's picture, with the generalists dying under the spot as well** (of the threshold's harm).
- **Under the spot the probe says nothing of the body's worth.** Its rules are built on B9, which cannot follow the spot
  (D83): all three starve there whatever the harm.
- **Where they die, the generalists die of the harm,** not of hunger.
- **Room above the body rule to the reduced ceiling:** 0.06 to 0.08 at home and when shaded under overflow or both;
  0.17 to 0.22 under flicker, against a ceiling worked out for a clear sky.
- **Predictions:** 1 and 4 hold. 2, 3 and 5 fail: I expected the generalists to fail in every world under overflow and
  the body to be needed in at least three (it is in two); the body rule to fall more than 0.05 short of the ceiling
  under the spot for want of something better than a switch (it starves there for want of a rule that follows the
  spot); and both together to pass both marks.

## 10. An addition: the chosen harm again, with rules that can follow the spot (2026-11-30; written before it ran)

- **The owner's word on §8 and §9** (put to him with the three harms side by side, and my recommendation of both
  together): "Include all six. Wrap up. Agree on three." I read it as: all six wirings from the start, the master
  among them; the single system's chapter closed; and the third case of harm, both together.
- **Why this part:** under the spot the probe said nothing of the body's worth, because its rules are built on B9, which
  cannot follow the spot. B12 (stage 9b: loops that lean) survived the spot on all of its pilot's starts (D91).
- **Two rules built on B12:**
  - **B13, a level held by loops** (`protocell.sim.LoopHold`): B12, but above its level the signs turn, so its loops
    back out of the light. With no level it is B12.
  - **B14, the level chosen by the body** (`protocell.sim.LoopBody`): B13 with B11's choice of level by the reserve and
    the damage.
- **The run** (`experiments/stage10a.py --part loops`): under both harms together, the four trained worlds, the
  probe's starts (seed 86; 1–16 choose, 17–32 report), on the reference. B13 over 40 settings (level 1, 2.5, 4, 7,
  none; turn 0.04, 0.08; lean 2, 8; memory 5, 20; base 0.5; gain 15; steer 0, or 30 when shaded), then B14 over B11's
  72 body settings with B13's best motor settings. The generalists, sitting still and the B9 family are the probe's,
  on the same starts.
- **Predictions:**
  1. Under the spot a level held by loops (B13) survives on more than half of its starts.
  2. Under the spot the body adds less than 0.05 to it: in that tight economy the cell never fills, so a level held
     under the threshold is enough.
  3. At home and when shaded the body adds at least 0.05, as with the B9 family.
  4. Under flicker the body rule by loops (B14) beats the B9 family's (B11, 0.512).
- **What it is for:** the best simple rule that reads the body, under the chosen harm, is the bar the cells with a
  second system are held to in stage 10b.

## 11. Outcome of the addition (2026-11-30)

**Ran:** `experiments/stage10a.py --part loops` (code `5411f5d`), on the reference, one process here, 42 minutes, from a
clean tree with warnings as errors; seed 86; data in `docs/data/stage10a/loops/`.

Under both harms together (starts 17–32; fitness, with the share of lives surviving). B10 and B11 are the probe's, on
the same starts:

| world | B13, a level held by loops (its level) | B14, the level chosen by the body | the body adds | B10 | B11 | the nineteen generalists: median (lives surviving) |
|---|---|---|---|---|---|---|
| home | 0.426 (50%; 2.5) | 0.586 (100%) | +0.160 | 0.394 | 0.609 | 0.125 (0%) |
| flicker | 0.466 (75%; 2.5) | 0.638 (100%) | +0.172 | 0.474 | 0.512 | 0.238 (0%) |
| the spot | 0.583 (100%; 7) | 0.544 (100%) | −0.038 | 0.224 | 0.222 | 0.158 (0%) |
| shaded | 0.365 (56%; 7) | 0.598 (100%) | +0.233 | 0.368 | 0.600 | 0.286 (27%) |

- **All four predictions hold.**
- **Under the spot a level held is enough.** B13 at level 7 survives every start and scores 0.583, as B12 does there
  with no harm at all (0.593 on stage 9's starts). The body rule does not add to it; with its switch it scores 0.038
  less. So under the spot neither the reserve nor the damage has anything to tell a cell that can follow the light.
- **In the other three worlds the body is needed:** a level held by loops loses a quarter to a half of its lives (to
  the harm, and at home and under flicker to hunger as well), and the body rule loses none.
- **Under flicker loops do what the B9 family could not:** B14 0.638 with every life surviving, against B11's 0.512 with
  69%.
- **At home and when shaded the two families' body rules are close:** B11 0.609 and 0.600, B14 0.586 and 0.598.
- **B14's chosen body settings are nearly one setting:** high level 8, full at 0.98, band 0.02, hurt at 0.7 in all four
  worlds; low level 0.6 at home and 1 elsewhere.
- **The bar for stage 10b, world by world** (the best rule here that may read the body): home B11 (0.609), flicker B14
  (0.638), the spot B13 (0.583; it does not read the body), shaded B11 (0.600; B14 0.598). These are sixteen starts a
  world; stage 10b's test runs its bars again on its own starts.
- **Counted after the fact,** with both families together: the best body rule beats the best light-only rule by 0.183
  at home, 0.164 under flicker and 0.232 when shaded, and is 0.038 below it under the spot. By the measure M2 asked
  for (at least 0.05 in at least 3 of the 4 trained worlds), which the probe's rules failed, the body is needed under
  both harms. M1 fails still: a quarter of the generalists' lives survive when shaded.
- **Room above the body rule to the reduced ceiling:** 0.05 to 0.10.
