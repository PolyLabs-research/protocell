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
