# Plan: stage 10e — chapter 2's champions in the five worlds held back from training

**Written:** 2026-12-05, after the second chapter closed (D108), on the owner's word (D107: "close chapter 2, test the
existing champions then move on to grow both systems from nothing"). Before anything is built or run. No search: the
champions are stage 10b's thirty, stage 10c's ten and stage 10d's five, as they are.

## 1. The question

Every number of chapter 2 comes from the four worlds the cells were searched in. **Does the ranking of the wirings, and
their standing against the bars, hold in the five worlds held back from training,** under the same harm? Chapter 1 asked
the same of its generalists (stage 8's five held-back worlds, D42, D83).

## 2. The worlds

Stage 8's five held-back worlds (`experiments.stage8.HELD`), each under both harms at full size, as
`experiments.stage10b.world` makes them (the bolted wiring's world carries the seeker it holds fixed):

| world | as stage 8 has it |
|---|---|
| fixed mouth | home without the sun's sweep |
| tighter | home with the economy of the spot (eta 0.45) |
| sweep and flicker | flickering clouds, with the sweep |
| slow clouds | slow clouds, with the sweep |
| slow spot | the spot circling once in six hours (eta 0.45) |

None of the five is shaded: every cell in them is translucent. The one world where the master led (shaded, D102) has
no held-back twin, so this test says nothing about that strength.

## 3. What is lived (the reference simulator, `protocell.sim.simulate`)

- **Starts:** seed 97 (fresh), drawn in each held-back world under the full harm; starts 1–50 choose the rules' settings,
  51–150 report. The bootstrap's seed is 98; 10,000 resamples, paired by start number.
- **The bars**, as stage 10b's test made them (plan §16): B10 and B11 over stage 10a's grids (B11 with B10's motor
  settings), B13 and B14 likewise; the body bar in a world is the better of B11 and B14 on the choosing starts, the
  light-only bar the better of B10 and B13. Beside them sitting still and the reference generalist (8219 at 800).
- **The cells:** every champion of stages 10b (apart, wire, bolted, grown, one, master), 10c (masterhears, mastershapes)
  and 10d (masterhears started small) on the reporting starts; sitting still again, which must equal the bars' part's bit
  for bit.
- **No readings.** Integration was read in the trained worlds (D102); this stage asks only how well the cells do.

The code: stage 10b's test's own functions (`experiments/stage10b_test.py`), given the seed and the worlds; with no seed
given they make the same lives as before (tested). A new module, `experiments/stage10e.py`, holds the stage's parts and
its reading; data under `docs/data/stage10e/`.

## 4. Measures

As stage 10b's test (§16, §18):
- each cell in each world: fitness, survival, its difference from the body bar with an interval, and the share of the
  bar's gap from sitting still it closes; it **does the bar's job** in a world when that share is at least 0.9;
- **a wiring's median champion:** the third of its five by mean fitness over the five held-back worlds (the rule of
  stage 10b, applied to these worlds). Beside it, the median champion as stage 10b's test named it, and the range of the
  five champions' means;
- **comparisons:** the difference of the mean over the five worlds between two wirings' median champions, paired by
  start and resampled by start; a wiring **beats** another when the interval lies above 0, and the two are **level**
  when it spans 0.

## 5. What would read as "the ranking holds" (fixed now)

The trained worlds gave (D102): the master beats grown; grown is level with bolted; grown beats wire; every wiring with a
link beats apart; no champion does the bar's job everywhere. Each is read again here:

- **E1:** the master beats grown.
- **E2:** grown is level with bolted.
- **E3:** grown beats wire.
- **E4:** every wiring with a link beats apart.
- **E5:** no champion does the bar's job in all five held-back worlds.

**The ranking holds** if E1 to E4 all read as they did; each is reported on its own whatever the others do. The richer
masters (stages 10c, 10d) are reported beside the master, against it, without a criterion.

## 6. Predictions (mine; written before anything is built or run)

1. **E1 fails, the other way: grown beats the master.** The master's lead came from the shaded world (0.598 against
   0.374); at home and under flicker its median champion was below grown's (0.549 against 0.591; 0.407 against 0.539),
   and none of the held-back worlds is shaded.
2. **E2 holds:** grown and bolted are level.
3. **E3 fails: grown and wire are level.** Grown's lead over wire (+0.022) also came from the shaded world (0.374
   against 0.266); elsewhere their median champions were within 0.01 of each other.
4. **E4 holds:** every wiring with a link beats apart.
5. **E5 holds:** no champion does the bar's job in all five, the flickering worlds being where they fall short (in the
   trained worlds grown's median closed 0.85 of the gap under flicker).
6. **The reference generalist survives fewer than half of its starts in every held-back world** (in the trained worlds,
   under the harm, it scored 0.11 to 0.26).

## 7. Where it runs, and what it costs

**The owner's word (D107)** covers about $1. On one cpu5c 16-vCPU pod at $0.56/h with a 2 h deadline, worst $1.12, the bars
and the cells together in one pool split by world, rule family and wiring (stage 10b's test took 72 minutes for four
worlds' bars, cells and readings; here five worlds' bars and cells, about an hour). It stages this branch from a clean
tree; the pod runs the stage's tests first.

## 8. What it cannot show

- Anything about the shaded world's kind of difficulty (§2).
- Whether integration holds outside training (no readings).
- Anything beyond these five searches a wiring and this one search.

## 9. Outcome (2026-12-05)

**Ran:** one pod at `07857d1` from a clean tree (56 minutes, about $0.55); the data `aa2e849`; the reading here
(`docs/data/stage10e/summary.json`). Sitting still matched the bars' bit for bit.

**The bars** (starts 51–150; fitness, surviving): fixed mouth B11 0.641 (99%); tighter B14 0.515 (93%); sweep and
flicker B14 0.584 (97%); slow clouds B14 0.606 (100%); slow spot B14 0.539 (99%). Under the slow spot the light-only bar
(B13, 0.573) scored above the body bar on the reporting starts; the body bar was the better on the choosing starts, as
the rule picks it. The reference generalist survives 0% to 5% of its starts in every world.

**Each wiring's median champion** (by mean over the five held-back worlds; fitness, surviving, share of the bar's gap):

| wiring | fixed mouth | tighter | sweep and flicker | slow clouds | slow spot | mean | its five | trained median here |
|---|---|---|---|---|---|---|---|---|
| apart 10105 | 0.391 (60%, 0.49) | 0.313 (2%, 0.49) | 0.318 (21%, 0.40) | 0.327 (21%, 0.40) | 0.333 (0%, 0.49) | 0.336 | 0.329–0.343 | |
| wire 10113 | 0.587 (91%, 0.89) | 0.392 (31%, 0.69) | 0.432 (47%, 0.66) | 0.502 (72%, 0.78) | 0.518 (95%, 0.95) | 0.486 | 0.321–0.521 | 10115: 0.521 |
| bolted 10121 | 0.537 (81%, 0.79) | 0.433 (36%, 0.79) | 0.478 (64%, 0.76) | 0.521 (87%, 0.82) | 0.540 (99%, 1.00) | 0.502 | 0.480–0.520 | 10123: 0.480 |
| grown 10131 | 0.618 (96%, 0.95) | 0.430 (34%, 0.79) | 0.474 (63%, 0.75) | 0.527 (89%, 0.83) | 0.534 (97%, 0.99) | 0.517 | 0.507–0.522 | 10135: 0.513 |
| one 10143 | 0.539 (79%, 0.79) | 0.414 (28%, 0.74) | 0.438 (47%, 0.67) | 0.488 (80%, 0.75) | 0.499 (75%, 0.90) | 0.476 | 0.464–0.482 | the same |
| master 10155 | 0.562 (87%, 0.84) | 0.453 (42%, 0.84) | 0.453 (69%, 0.71) | 0.512 (88%, 0.80) | 0.558 (99%, 1.05) | 0.508 | 0.435–0.516 | 10153: 0.455 |

**The criteria:**
- **E1 fails:** the master against grown −0.009 [−0.022, +0.003]: **level.** The master's lead in the trained worlds does
  not hold here.
- **E2 fails, the other way:** **grown beats bolted,** +0.015 [+0.004, +0.026].
- **E3 holds:** grown beats wire, +0.030 [+0.021, +0.041].
- **E4 holds:** every wiring with a link beats apart, by 0.14 to 0.18.
- **E5 holds:** no champion does the bar's job in more than two of the five worlds. Some do it in fixed mouth (15 of 45)
  and under the slow spot (24 of 45), including all five of grown's in both. **None does it in tighter, sweep and
  flicker, or slow clouds.**
- **The ranking does not hold as it was.** Here grown is level with the master and beats bolted, wire, one and apart;
  the master is level with bolted (+0.006 [−0.007, +0.018]).

**The richer masters against the master:** mastershapes −0.018 [−0.027, −0.007] (below it here, level in the trained
worlds); masterhears −0.165; masterhears started small −0.133.

**Which champion is the median matters for the master:** its five span 0.435 to 0.516 here, and the champion that was its
median in the trained worlds (10153) scores 0.455. Grown's five span 0.507 to 0.522.

**Predictions:** 4, 5 and 6 hold. **1, 2 and 3 fail:** grown does not beat the master (they are level: the direction
I expected, not the size); grown beats bolted (I expected level); grown beats wire (I expected level).

**Reading:** without a shaded world the master loses its lead, as I expected from where that lead came from (§6.1).
What I did not expect is that grown together then beats bolted on. The difference is small (0.015), but it is the
direction the thesis gives and the trained worlds did not show. Every wiring falls short of the body rule where the
economy is tighter or the light flickers.
