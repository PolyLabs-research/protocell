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
