# Plan: stage 15 — the second system given the senses, and chapter 2's question asked again

**Written:** 2026-12-22, on the owner's word (D123: "Agree, proceed"), before anything is built or run. **A draft until
the owner has seen it:** the arms and the terms (§9) are his to agree; the build is free and local, and nothing launches
without his word.

## 1. The question

Stage 14 found that a "go dim" signal acts in every world at one place, the sign of what the swimmer senses, and that
no wiring of chapter 2 could reach it (D122). An exact rule writing one number there makes an untouched swimmer as good
as the best evolved cell. Two questions follow.

- **Does a search find and use that place when it is offered?** The rule in stage 14 was written by hand.
- **Chapter 2's question again:** with the second system able to reach the senses, does growing the two systems
  together beat bolting the second onto a finished first?

## 2. The cell: a keeper with a valve on the senses

- **The seeker and the keeper are chapter 2's** (`protocell/keeper.py`): the swimmer of stages 5 to 9, and 4 keeper
  neurons that sense the reserve and the damage, each through a weight of its own, with their own links, biases and time
  constants (32 numbers).
- **One new thing, the valve.** What the wall takes in is multiplied by a number between +1 and −1 set by the keeper's
  first neuron: with that neuron's output m, the valve is 3 − 4m kept within −1 and +1. So an output of a half or less
  leaves the senses as they are, three-quarters blinds the cell, and 1 reverses them. The valve reads the neuron's output
  from the tick before.
- **Nothing else crosses.** There are no links between the keeper and the core: the keeper acts only through the valve.
- **A silent keeper changes nothing:** with its numbers at zero its first neuron's output is exactly a half, the valve is
  exactly 1, and the cell lives the seeker's life bit for bit (to be tested). Every run starts there, from the reference
  generalist (8219 at 800), as chapter 2's did.

## 3. The two arms

| arm | wiring | what is searched | numbers |
|---|---|---|---|
| **bolted on** | `valve-bolted` | the keeper only; the seeker is the reference generalist, held fixed | 32 |
| **grown together** | `valve-grown` | the keeper and the seeker | 167 |

Five runs each. The one difference between the arms is whether the seeker may change.

**Beside them, with no new run:** the reference generalist with the exact body rule written at its senses (stage 14: 0.561
on the test), chapter 2's bolted and grown champions, its best cell (master 10151), and the bars.

## 4. The searches

As stage 10b's thirty runs, so that chapter 2's cells are comparable: CMA-ES, 96 cells a generation on 8 starts (2 in each
trained world), 400 generations, both harms eased in over the first 100, the champion chosen from generation 101 on stage
10b's validation starts. First steps 0.02 of range for the seeker's numbers and 0.3 for the keeper's (stage 10b's steps
variant). The compiled life, extended for the valve and held bit for bit to the reference by tests. New seeds: bolted
15011 to 15015, grown 15021 to 15025.

## 5. The test (built while the runs run)

- **Stage 10b's test** on every champion: seed 95, starts 51 to 150, the four trained worlds, the same bars; paired by
  start with chapter 2's records and with stage 14's record of the written generalist.
- **Stage 10e's five held-back worlds** (seed 97), paired with stage 10e's records; the written generalist is lived
  there too, since stage 14 did not.
- **Readings** on starts 51 to 100: how the valve is used (the share of the day it is below 1, and below 0); the keeper
  told a fixed state (hungry or full, hurt or not); its senses of the body held at their lifetime means; the valve shut
  out (the keeper's numbers set to zero); and for the grown arm its seeker alone without harm.
- An arm's median champion is the third of its five by mean fitness over the four trained worlds; differences are of
  that mean, paired by start, with 95% bootstrap intervals.

## 6. Criteria (fixed now)

- **V1, the search uses the place:** bolted on's median champion beats chapter 2's bolted median (bolted 10123), the
  interval above 0.
- **V2, it reaches the hand-written rule:** bolted on's median champion is not below the written generalist (the
  interval of their difference does not lie wholly below 0).
- **T2, the thesis's question:** grown together's median champion beats bolted on's, the interval above 0.
- **K2:** how many champions do the bar's job (0.9 of the gap from sitting still) in all four trained worlds.

## 7. Predictions (mine; written before anything is built or run)

1. **V1 holds:** with the valve, bolted on beats chapter 2's bolted on (0.502).
2. **V2 holds:** the search finds a keeper as good as the hand-written rule, within 0.02 of it either way.
3. **T2 fails:** grown together is level with bolted on (the interval spans 0), as in chapter 2. Freeing the swimmer
   gives the search more to lose than to gain.
4. **The search is reliable when the place is right:** all five bolted runs give a champion with a mean of at least
   0.50 on the test.
5. **K2:** at most two of the ten champions do the bar's job in all four worlds; flickering light is where the others
   fall short.
6. **The valve is used as stage 14's rule uses it:** it is reversed for less than a quarter of the day in the median
   bolted champion, and told any fixed state that champion loses at least 0.1.
7. **The swimmer stays a swimmer in the grown arm:** its seekers alone, without harm, stay within 0.05 of the reference
   generalist (0.605), as chapter 2's grown seekers did.

## 8. What it cannot show

- Anything about a valve of another shape, or one driven from elsewhere. The valve's form is supplied; the search finds
  only when to use it.
- A master with this socket, or any wiring that also has chapter 2's links.
- More than five runs an arm and this one search.

## 9. The build, and the terms (the owner's word before any launch)

- **Build, here and free:** the two wirings in `protocell/keeper.py`; the valve in the reference and in the compiled
  life (`tools/make_fast2.py`), each held bit for bit to the other by tests; a runner and a test as stage 13's.
- **A pilot:** one run of each arm on one cpu5c 16-vCPU pod at $0.56/h with a 1.5 h deadline: about $0.55 expected, worst
  $0.84. A run of a cell this size took 26 minutes in stage 10b. The pilot's rule: each champion survives at least half
  the validation starts in three of the four worlds.
- **The other eight runs,** the pilot pair standing as each arm's first: four pods, two runs each, 1.5 h deadlines: about
  $2.10 expected, worst $3.36.
- **The test:** one pod with a 2 h deadline: about $0.50 expected, worst $1.12.

## 10. The owner's word (2026-12-22, D124)

"Continue, train on pod". The arms, the criteria and the predictions above stand as written. The searches run on the
terms of §9: the pilot first, and the other eight runs only if both pilot runs meet the pilot's rule.

## 11. Amendment A1 (2026-12-22, written before the pilot's second run is read)

**What happened.** The pilot's pod was staged in 38 of its 90 minutes: the code bundle took 31 minutes to upload from
this box (the link has since measured fast; the cause is not known). Its first run (valve-bolted 15011) finished. Its
second (valve-grown 15021) started 21 minutes before the pod's deadline and is cut part-way. Staging now takes the code
straight from the public origin (`cloud/stage_pod.sh`).

**What changes, and only this.**
1. **The pilot's rule for the cut run** is read on its champion as it stood at the generation it reached, from its
   checkpoint (the rows its finished files are written from; `experiments/stage15.py`, tested). If it has no champion
   yet, or that champion fails the rule, the grown arm's other runs do not launch and the owner is told.
2. **The cut run is carried on from its checkpoint,** which holds the search's whole state (on one machine the same
   bits as a run straight through; `protocell/cmaes.py`). It goes last on a pod of the next launch, after that pod's two
   runs, and if that pod's deadline cuts it again, before the test on the test's pod. No pod's terms change.
3. **When it is finished** the rule is read again on its final champion and reported either way. The run stands as the
   grown arm's first, as planned.

The arms, the searches, the test, the criteria and the predictions are untouched.

**Note to A1, the same day, before the cut run is read:** point 2 is narrowed. The cut run is carried on only before the
test, on the test's pod, and not on a pod of the next launch: several pods pulling one data folder back to this box
could overwrite the carried run's checkpoint with their own untouched copies of it. The test's pod keeps its terms.

## 12. Amendment A2 (2026-12-22, written before any run of the second launch is read)

**What happened.** In the launch of the other eight runs, two pods took 49 and 35 minutes to set up. Each finished one
run and had its second cut by its deadline: valve-grown 15023 at generation 378 and valve-grown 15025 at generation
226, of 400. With valve-grown 15021 (cut at 265, A1), three of the grown arm's five runs are unfinished. The bolted
arm's five runs and valve-grown 15022 and 15024 finished.

**What changes, and only this.**
1. **The three cut runs are carried on from their checkpoints,** as A1 carries the first: on one pod, before the test,
   which that pod then runs.
2. **That pod's terms are new,** by the owner's word (D126): a 3 h deadline in place of 2 h (worst $1.68), and the
   whole launch capped at $2.10.
3. **The test reads the three carried runs' champions as that pod leaves them.** Their files come back with the test's
   and are committed with it before anything is read.

The arms, the searches, the test, the criteria and the predictions are untouched.

## 13. Outcome (2026-12-23; D132)

Ten runs and the test as planned, with amendments A1 and A2: three of the grown arm's runs were cut by pods' deadlines
and carried on from their checkpoints. All data was committed before it was read.

**Checks.** Sitting still in every world equals stage 10b's and stage 10e's on every start, and the readings' whole
lives equal the test's on the same starts (the read refuses otherwise). The pilot's rule, read again on valve-grown
15021's final champion: met (validation 0.579, 98% surviving, at least half in all four worlds).

### The ten champions on the test (starts 51 to 150, the four trained worlds)

Fitness, with the share of the gap from sitting still to the body rule's bar in brackets. The bars: home 0.598,
flicker 0.609, spot 0.552, shaded 0.605 (mean 0.591).

| champion | mean | home | flicker | spot | shaded |
|---|---|---|---|---|---|
| valve-bolted 15011 (median) | 0.589 | 0.604 (1.01) | 0.545 (0.86) | 0.571 (1.05) | 0.635 (1.06) |
| valve-bolted 15012 | 0.593 | 0.615 (1.04) | 0.556 (0.88) | 0.564 (1.03) | 0.636 (1.07) |
| valve-bolted 15013 | 0.583 | 0.578 (0.96) | 0.545 (0.86) | 0.573 (1.05) | 0.636 (1.07) |
| valve-bolted 15014 | 0.575 | 0.576 (0.95) | 0.515 (0.80) | 0.572 (1.05) | 0.636 (1.07) |
| valve-bolted 15015 | 0.589 | 0.581 (0.96) | 0.564 (0.90) | 0.574 (1.06) | 0.636 (1.07) |
| valve-grown 15021 (median) | 0.589 | 0.613 (1.03) | 0.550 (0.87) | 0.559 (1.02) | 0.636 (1.07) |
| valve-grown 15022 | 0.594 | 0.622 (1.05) | 0.550 (0.87) | 0.568 (1.04) | 0.635 (1.06) |
| valve-grown 15023 | 0.591 | 0.617 (1.04) | 0.554 (0.88) | 0.556 (1.01) | 0.635 (1.07) |
| valve-grown 15024 | 0.359 | 0.382 (0.51) | 0.372 (0.48) | 0.316 (0.42) | 0.366 (0.48) |
| valve-grown 15025 | 0.589 | 0.587 (0.97) | 0.574 (0.92) | 0.560 (1.02) | 0.635 (1.07) |

Beside them, on the same starts: the generalist with the rule written by hand 0.561; chapter 2's bolted median 0.502,
grown median 0.507, master median 0.526 and best cell (master 10151) 0.567.

### The criteria

| criterion | trained worlds | held-back worlds | verdict |
|---|---|---|---|
| V1: bolted with the valve beats chapter 2's bolted | +0.086 [+0.067, +0.107] | +0.055 [+0.039, +0.071] | **holds** |
| V2: it is not below the hand-written rule | +0.027 [+0.020, +0.034] | +0.027 [+0.017, +0.035] | **holds**, and it is above |
| T2: grown together beats bolted on | +0.001 [−0.006, +0.008] | +0.008 [−0.000, +0.017] | **fails**: level |
| K2: champions doing the bar's job in every world | 2 of 10 (valve-bolted 15015, valve-grown 15025) | 0 of 10 | chapter 2 had none |

Also, both medians beat chapter 2's best cell: bolted +0.022 [+0.015, +0.028], grown +0.022 [+0.016, +0.029]; in the
held-back worlds +0.026 and +0.034.

### The held-back worlds (seed 97)

Means over the five: valve-bolted 0.511 to 0.543 (median champion 0.535), valve-grown 0.538 to 0.555 in four and 0.339
in valve-grown 15024 (median champion 0.543); the hand-written generalist 0.508; chapter 2's bolted 0.480, grown 0.513,
best cell 0.508; the bars 0.577. No champion does the bar's job in all five. None does it under the sweep with flicker
(0.78 to 0.88 of the gap), and most fall short under slow clouds and the tighter economy.

### The readings (starts 51 to 100)

- **The valve is used in grades.** In the nine cells that use it, it is below 1 for 29% to 44% of the day and reversed
  for 8% to 10%; its mean by day is 0.66 to 0.76.
- **Everything the keeper adds comes through it.** With the valve shut out the cells score 0.18 to 0.19, the untouched
  generalist's score under the harm.
- **It needs the body's state from moment to moment.** Told any fixed state, or with its senses of the body held at
  their lifetime means, each of the nine falls to 0.18 to 0.19 (a loss of 0.39 to 0.42).
- **Four of the five grown runs left the swimmer as it was:** their seekers alone, without harm, score 0.601 to 0.607
  against the reference generalist's 0.605.
- **valve-grown 15024 never uses its valve** (it stays at 1). Its swimmer changed instead (0.481 alone) and the cell
  scores 0.359.

### The predictions

| | prediction | outcome |
|---|---|---|
| 1 | V1 holds | **holds** |
| 2 | V2 holds, within 0.02 of the hand-written rule either way | **fails**: it beats the rule by 0.027 |
| 3 | T2 fails: grown together is level with bolted on | **holds** |
| 4 | all five bolted champions score at least 0.50 | **holds**: 0.575 to 0.593 |
| 5 | at most two of the ten do the bar's job in all four worlds; flicker is where the others fall short | **holds**: two; flicker for seven, and valve-grown 15024 everywhere |
| 6 | the median bolted champion's valve is reversed for under a quarter of the day, and told any fixed state it loses at least 0.1 | **holds**: 8%; a loss of 0.40 |
| 7 | the grown arm's seekers alone stay within 0.05 of the reference generalist | **fails**: four within 0.004; valve-grown 15024's is 0.124 below |

Five hold, two fail.

### Limits

- Five runs an arm, one search, one form of valve. T2 is a comparison of two median champions.
- The grown arm's one failed run in five against none in the bolted arm is one run; it does not measure how often.
- Three grown runs were finished on another machine than they began on (A1, A2).
- The cost came to $6.71 against the $5.32 first stated for the stage (D126 to D131). (First written as $6.68, before
  the balance had settled; corrected the same day, D132.)
