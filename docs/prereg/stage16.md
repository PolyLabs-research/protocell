# Plan: stage 16 — a look at flicker: where the light is lost, and what would mend it

**Written:** 2026-12-23, on the owner's word (D133: "1 then 2"), before anything is built or run. A look, not a result:
free, on this machine, no search and no pods. It decides nothing on its own; it is to say what a next stage should
change.

## 1. What the record already shows (read for this plan)

Flicker is the one trained world where every cell, evolved or written by hand, falls short of the bar (D122, D132). The
light stays due south, and clouds cut it to 0.3 for about a minute in every three. From stage 15's, 14's and 10b's records
(starts 51 to 150):

| under flicker | score | lived | burnt | starved |
|---|---|---|---|---|
| the bar (B14, a rule that loops and reads its body) | 0.609 | 97% | 2% | 1% |
| the other body rule (B11, a rule that circles) | 0.546 | 87% | 1% | 12% |
| the generalist with the exact rule at its senses | 0.533 | 87% | 0% | 13% |
| the nine champions that use the valve | 0.515 to 0.574 | 80% to 93% | 0% to 10% | 7% to 12% |

- **They starve there; they do not burn.** At home none of the nine starves. The harm is not the main loss.
- **About two-thirds of the shortfall is those deaths;** the rest is a lower reserve in the lives that last.
- **Under a clear sky with the same mouth** (stage 10e's world "fixed mouth", other starts) the nine score 0.527 to
  0.641 and almost none starves; the bar there is 0.641.
- The swimmer reads the light against its own level of the last ten seconds. A cloud changes that reading by 1.2 at once;
  its own swimming toward a light 5,000 R away changes it by about 0.02.

So the question is not the keeper's. It is why the swimmer finds the light late, and whether the sense can be mended.

## 2. The lives

The reference simulator, both harms, stage 10b's test's starts and luck (seed 95): starts 1 to 50 choose, 51 to 150
report. The five held-back worlds on stage 10e's (seed 97). **Checks:** every cell lived again under flicker as it is must
equal its recorded life on every start; a mend set to change nothing must leave the life unchanged bit for bit.

**The cells:** the generalist 8219 with the exact body rule written at its senses (stage 14); the nine valve champions
that use their valve (valve-bolted 15011 to 15015, valve-grown 15021, 15022, 15023, 15025); the rules B14 and B11 at
their recorded settings for flicker. All frozen.

## 3. Part A: where the light is lost

For each life under flicker and under a clear sky: **the arrival,** the first moment by day that the cell comes within
600 R of the light's source (where the light is half its greatest), counted from its start, or from the next sunrise if
it starts at night. Then: the median arrival under each sky, start by start; and for each life that starves, the hour it
dies and whether it had arrived since the last sunrise.

## 4. Part B: whose flicker is it

The same lives under four skies, by a switch on what the clouds dim (`Config.cloud_on`): **as it is** (what the wall
senses and what feeds and harms), **the senses only, the body only,** and **clear.** The loss is the score under a clear
sky less the score under the sky in question.

## 5. Part C: what would mend it

The written generalist with one change to its sense, everything else as it was. *The common change* is the mean over the
wall of the relative reading; what differs from node to node (the cell's own shade) is left alone.

| family | the change | levels |
|---|---|---|
| limit | the common change is kept within ±c | c = 0.02, 0.05, 0.1, 0.2, 0.4 |
| ignore | a common change beyond ±c counts as none | c = 0.05, 0.1, 0.2, 0.4 |
| memory | the level it reads against is averaged over τ in place of 10 s | τ = 3, 5, 20, 40, 80 s |
| gain | the whole reading is multiplied by k | k = 0.25, 0.5, 2, 4 |

- **Choosing:** for each family, the level with the highest mean score over the four trained worlds on starts 1 to 50.
  The best of the four is *the mend.*
- **Reporting** on starts 51 to 150. **A family works** when under flicker it closes at least half of the gap between the
  written generalist and the bar, and costs no more than 0.01 in any other trained world.
- **Then the mend, untouched, on the nine frozen champions** and the written generalist, in the four trained worlds and
  the five held back.

## 6. Part D: two things to put on record (already seen, so not predicted)

1. **Where each keeper's valve settles** for every reserve and damage (the four neurons alone, their two inputs held for
   four hours, the valve averaged over the last two), for the ten champions, with the project's own decoder; and whether
   it depends on where the neurons start.
2. **How the recorded lives when shaded end by the hour they start,** for bolted 10123, valve-grown 15024, the untouched
   swimmer and valve-bolted 15011. No new lives.

## 7. Predictions (mine; written before anything is built or run)

1. **The clouds act through the senses:** averaged over the nine champions, the senses only bring at least three-quarters
   of the loss, and the body only at most a quarter.
2. **The rule that loops loses less:** B14 loses under 0.04 to the clouds; the nine lose at least 0.05 on average.
3. **It is the journey:** averaged over the nine, the median arrival under flicker takes at least 1.5 times as long as
   under a clear sky.
4. **The starving are late:** of the nine's lives that starve, at least three-quarters die within six hours after a
   sunrise, and at least three-quarters had not arrived since that sunrise.
5. **The limit works,** at c = 0.1 or 0.2, and is the best family.
6. **Neither memory nor gain works.**
7. **The mend carries to the frozen champions:** under flicker at least seven of the nine score higher with it, and at
   least five of the nine then do the bar's job in all four trained worlds (two do now, both under flicker by a hair).
8. **It carries to skies not trained on:** in the two held-back worlds with clouds the nine's mean rises by at least 0.02
   in each; in the three without it moves by less than 0.01.

## 8. What it cannot show

- Whether a search given the mend would find or use it, or do better with the swimmer free. That needs pods and his word.
- That the best level here is the best there is: one family at a time, on one swimmer.
- Anything about other weather than these clouds.

## 9. The build

- `Config.cloud_on` ("both" by default) in the reference; the compiled life refuses any other value.
- `experiments/stage16_look.py`: parts skies (A and B), choose, report, champions, record (D), read; its test. The
  data under `docs/data/stage16/`, committed before it is read.

## 10. A note before anything was read (2026-12-23, D135)

On the owner's word the look runs on a pod, beside stage 17's, and not here. Its work is cut into smaller jobs (the
champions three at a time, the candidates five at a time); a life is the same bits in any batch. The run begun here is a
fallback: it is stopped when the pod's job starts, unread. Everything else stands as written.

## 11. Outcome (read 2026-12-23, D137)

The data is the pod's (code `045c67f`, a clean tree; committed unread as `68ee022`). Both checks pass: every cell under
flicker as it is equals its recorded life on every start, and so does the written generalist with nothing mended. What is
marked *after the reading* was not planned.

### Where the light is lost, and whose flicker it is

| the clouds dim | the nine's loss against a clear sky | median arrival | starved | burnt |
|---|---|---|---|---|
| senses and body (the world) | 0.065 [0.048, 0.084] | 1.44 h | 10% | 3% |
| the senses only | 0.135 [0.116, 0.155] | 1.45 h | 6% | 28% |
| the body only | 0.005 [−0.003, 0.013] | 0.83 h | 1% | 0% |
| nothing (clear) | | 0.83 h | 0% | 5% |

- **The loss comes through the senses.** The food the clouds take away costs next to nothing.
- **The clouds also shield.** Dimming the senses alone is twice as bad as the world itself: 28% of the lives burn, because a
  cell whose sense keeps jumping cannot hold its distance. In the world as it is the same clouds shade the body too, and
  that spares it most of the harm.
- **The journey takes 1.74 times as long,** and all of that is the senses'.
- **Who starves** *(after the reading)*: 93 of the nine's 900 lives, from 19 of the 100 starts; four of those starts starve
  all nine champions. 44 die in the first six hours of a day, not having reached the light since the sunrise. The other
  49 die in the last three hours of a night, having reached it the day before: they had not fed enough to last.

### What would mend it: nothing tried here

The written generalist, on the reporting starts, against itself unmended:

| family | level chosen | flicker | home | spot | shaded | share of the gap closed |
|---|---|---|---|---|---|---|
| limit | 0.4 | −0.006 | −0.004 | −0.001 | 0.000 | −0.07 |
| ignore | 0.4 | −0.095 | −0.082 | −0.067 | −0.043 | −1.25 |
| memory | 20 s | −0.021 | +0.002 | −0.007 | 0.000 | −0.28 |
| gain | 2 | −0.059 | −0.063 | −0.016 | −0.013 | −0.77 |

*The mend* (limit 0.4) moves the nine champions by −0.004 [−0.012, +0.004] under flicker and by 0.003 or less anywhere
else.

**A fault in §5, found after the reading.** What §5 calls the common change is not always a change. In the dark the wall-wide
reading is a steady −0.38 (the sense's two floors, stage 5's amendment R1), and the cell rests by it. In its own lives at
home the written generalist reads a wall-wide 0.01 to 0.05 by day near the light, and −0.38 all night. So every limit below
0.38 also took away the night, and so did ignoring, and they fail at home too, where there are no clouds. Tested on the
choosing starts at home: left off wherever the wall's mean light is under 0.05, a limit of 0.1 costs 0.002 and not 0.200, a
limit of 0.2 nothing and not 0.093, and ignoring beyond 0.2 nothing and not 0.206. So their failure says nothing about
clouds.

- **What stands:** none of the mends as written works; neither does a longer or shorter memory or another gain; and
  cutting the clouds' jump from 1.2 to 0.4 alone gains nothing.
- **What is not answered:** whether the cell does better with a cloud's sudden jump taken out and the dark left alone.

### The predictions

| | prediction | outcome |
|---|---|---|
| 1 | the clouds act through the senses | **holds**: the senses only bring 2.07 of the loss, the body only 0.08 |
| 2 | B14 loses under 0.04, the nine at least 0.05 | **holds by its letter and says nothing**: B14's settings for flicker burn it in 81% of its lives under a clear sky, so its "loss" is −0.318 |
| 3 | arrival takes at least 1.5 times as long | **holds**: 1.74 |
| 4 | three-quarters of the starving die within six hours of a sunrise, not having arrived | **fails**: 47% |
| 5 | the limit works, at 0.1 or 0.2, and is the best family | **fails**: it is the best family at 0.4, where it changes almost nothing |
| 6 | neither memory nor gain works | **holds** |
| 7 | the mend carries: seven of the nine better under flicker, five do the bar's job everywhere | **fails**: three; one (two before) |
| 8 | the nine rise by 0.02 in the held-back worlds with clouds | **fails**: −0.003 and +0.001 |

Four hold, one of them empty; four fail. A fair form of prediction 2 *(after the reading)*: with the body under the clouds
either way, letting the senses have them too costs B14 0.029 [0.018, 0.044], the nine 0.060 [0.046, 0.075] and the rule
that circles 0.083 [0.068, 0.101]. The rule that loops does lose less.

### Part D, on record

**Where each keeper's valve settles.** The damage at which it begins to close (0.95 or less) and is shut (0 or less), by
the reserve; past that it reverses. Where the neurons start matters by 0.035 at most.

| | closes from, at a reserve of 0.2 / 0.5 / 1.0 | shut at |
|---|---|---|
| valve-bolted 15011 | 0.55 / 0.75 / 0.70 | 0.80 / 1.00 / 0.80 |
| valve-bolted 15012 | 0.70 / 0.65 / 0.55 | 0.85 / 0.80 / 0.70 |
| valve-bolted 15013 | 0.85 / 0.80 / 0.70 | 1.00 / 1.00 / 0.85 |
| valve-bolted 15014 | 0.90 / 0.85 / 0.75 | 1.00 / 0.95 / 0.85 |
| valve-bolted 15015 | 0.75 / 0.80 / 0.80 | 0.90 / 1.00 / 0.80 |
| valve-grown 15021 | 0.90 / 0.85 / 0.70 | 0.95 / 0.90 / 0.75 |
| valve-grown 15022 | 0.90 / 0.75 / 0.65 | 1.00 / 0.90 / 0.80 |
| valve-grown 15023 | 0.65 / 0.65 / 0.50 | 0.85 / 0.80 / 0.65 |
| valve-grown 15025 | 0.90 / 0.80 / 0.70 | never / 0.95 / 0.80 |
| valve-grown 15024 | never | never |

Nine keepers let the harm run high before they act. They shut the valve soonest, or equally soon, when the reserve is full:
they retreat late, and most of them later still when hungry.

**When shaded, the hour a life starts decides it for cells without a working valve.** Lives that last, by the quarter of
the day they begin (from sunrise):

| | morning | afternoon | evening | small hours |
|---|---|---|---|---|
| bolted 10123 | 0 of 23 | 7 of 27 | 26 of 26 | 24 of 24 |
| valve-grown 15024 | 0 of 23 | 6 of 27 | 26 of 26 | 24 of 24 |
| the untouched swimmer | 0 of 23 | 6 of 27 | 5 of 26 | 8 of 24 |
| valve-bolted 15011 | 23 of 23 | 27 of 27 | 26 of 26 | 24 of 24 |

## 12. Amendment A1 (2026-12-23, after §11 was read; before anything in it is built or run): mends that leave the dark alone

**Why.** §5's limit and ignore also took away the steady reading by which the cell knows the dark, so they were no test of
the clouds (§11). This is the test they were meant to be. Free, on this machine; the same frozen cells, lives, starts, luck
and rules as §2 and §5 unless said here.

**What is known beforehand** (from §11 and the reading's own look at the written generalist): with the clouds on the body
only, the written generalist scores 0.575 under flicker and the nine 0.610, against 0.533 and 0.550 as it is and a bar of
0.609. A cloud changes the wall's mean light by a factor of up to 3.3 in one tick (0.7 to 1.2 in the reading); the cell's
own swimming changes it by under 0.02 a tick; the sensors' noise in the dark by about 0.04. At home, limits of 0.1 and 0.2
that spare the dark cost 0.002 or less on the choosing starts. Nothing with clouds has been run.

**The families,** each a change to the written generalist's sense:

| family | the change | levels |
|---|---|---|
| jump | when the wall's mean light, its floor added, changes from one tick to the next by a factor beyond e^±c, the level it reads against changes by the same factor at once, so the jump is not read | c = 0.1, 0.3, 0.6 |
| limit by day | §5's limit, only while the wall's mean light is above 0.05 | c = 0.05, 0.1, 0.2, 0.4 |
| ignore by day | §5's ignore, only while the wall's mean light is above 0.05 | c = 0.1, 0.2, 0.4 |

**Choosing, reporting, "works" and *the mend*:** as §5. The mend then goes, untouched, on the nine champions and the
written generalist in the nine worlds.

**Predictions** (mine):

1. **The jump works** and is the best family; its three levels score within 0.01 of one another on the choosing starts.
2. **The limit by day does not work:** it closes less than half of the gap. For ten seconds and more after a cloud its limit
   still drowns what the cell's own swimming tells it.
3. **Ignoring by day closes some of the gap,** more than the limit and less than the jump.
4. **It carries to the frozen champions:** with the mend the nine rise by at least 0.04 under flicker, at least eight of
   them do, and at least five do the bar's job in all four trained worlds.
5. **It is about all there is to mend:** mended, the nine come within 0.015 of their 0.610 with the clouds on the body only.
6. **It carries to skies not trained on:** the nine rise by at least 0.02 in each of the two held-back worlds with clouds,
   and move by less than 0.01 in each of the three without.

**The build:** `experiments/stage16_jump.py` (parts choose, report, champions, read) and its test. The data under
`docs/data/stage16/jump/`, committed before it is read.

## 13. Outcome of A1 (read 2026-12-23, D140)

Run on this machine (code `8923716`, a clean tree; committed unread as `e948cdd`). What is marked *after the reading* was not
planned.

### On the written generalist: next to nothing

| family | level chosen | flicker | share of the gap closed | elsewhere |
|---|---|---|---|---|
| jump | 0.6 | +0.006 [−0.001, +0.014] | 0.08 | 0.000: it never acts where there are no clouds |
| limit by day | 0.4 | −0.005 [−0.014, +0.002] | −0.07 | 0.000 |
| ignore by day | 0.2 | +0.000 [−0.004, +0.005] | 0.01 | −0.001 or less |

By §5's rule none works.

### On the nine champions: a real mend, and not the whole of it

*The mend* (jump, 0.6), untouched, on cells it was not chosen on:

| | change of the nine | |
|---|---|---|
| flicker | **+0.023 [+0.015, +0.032]** | 0.550 to 0.573; all nine rise |
| sweep and flicker (held back) | +0.022 [+0.014, +0.030] | |
| slow clouds (held back) | +0.008 [+0.003, +0.013] | |
| the six worlds without clouds | 0.000 | the same lives bit for bit |

**With it eight of the nine do the bar's job in all four trained worlds,** where two did (the ninth, valve-bolted 15014, stops
at 0.89 of the gap under flicker).

### What is left *(after the reading)*

The nine, on the same starts:

| | with the sensors' noise | without it |
|---|---|---|
| flicker as it is | 0.550 | 0.579 |
| the jump taken out | 0.573 | 0.606 |
| the clouds on the body only | 0.610 | 0.615 |

- **The jump is what burns them:** without it 0.3% of the lives burn, where 3.1% did.
- **Most of the rest is dimness lost in noise.** With the jump out, 0.037 is left to the clouds' hold on the senses; with the
  noise off as well, 0.009. A cloud cuts the light to 0.3 and the noise stays as it was. The cells still take 1.32 hours to the
  light, against 0.83, and 8.8% still starve. No rule for the level can give that back.

### The predictions

| | prediction | outcome |
|---|---|---|
| 1 | the jump works and is the best family, its levels within 0.01 of one another | **fails**: the best family, and within 0.002, but it closes 0.08 of the written generalist's gap |
| 2 | the limit by day closes less than half | **holds**: −0.07 |
| 3 | ignoring by day closes some, between the two | **holds**, barely: 0.01 |
| 4 | the nine rise by 0.04, eight of them do, five do the bar's job everywhere | **fails** by its first clause: 0.023; nine rise, eight do the job |
| 5 | mended, they come within 0.015 of their score with the clouds on the body only | **fails**: 0.037 short |
| 6 | the nine rise by 0.02 in both held-back worlds with clouds and stay within 0.01 elsewhere | **fails**: 0.022 and 0.008; 0.000 elsewhere |

Two of six hold. I took the clouds for a jump and nothing else.
