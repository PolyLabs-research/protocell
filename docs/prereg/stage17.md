# Plan: stage 17 — a second lifeform: a hunter that lives on the light-eaters

**Written:** 2026-12-23, on the owner's word (D134), before anything is built in the repository. A look: free, on this
machine, no search and no pods. The rules in §2 are proposals; each is the owner's to change.

## 1. The questions

1. Is catching the first lifeform a living, and does it take a nose?
2. Can the light-eaters get away, if they can smell the hunter? And where must the alarm enter the cell? Stages 14 and 15
   found that the place decides (D122, D132).

A yes to both means a contest worth evolving: each side has something to gain, and neither has it won.

## 2. The rules of the shared pool

- **The light-eaters** are the first lifeform as it stands: stage 15's champion valve-bolted 15012, frozen.
- **The hunter is the same cell:** the same body, the same costs, the finished swimmer 8219. Its wall reads the
  light-eaters' scent as theirs reads the light, against its own recent level. It has no keeper yet.
- **Scent:** every cell gives off its kind's scent, day and night: 10 / (1 + (d / 300 R)²) at distance d, the light's own
  law with half its range (300 R is 1.5 mm). The scents of several cells add up. Sensing it is as noisy as sensing
  light.
- **The light does not touch the hunter:** it has no pigment, so light neither feeds nor harms it.
- **A catch is a touch:** the two centres come within 2 R. The light-eater dies. The hunter's reserve rises by **a tenth**
  of what the eaten one held (the usual share that passes from one level of a food web to the next).
- **It pays what any cell pays** to live and to beat, and starves at nothing. It begins with half a reserve.
- **Ten light-eaters and one hunter** share a pool. A cell that is eaten, burnt or starved is replaced at once by a
  newborn: somewhere in the pool, with the reserve a life beginning at that hour has (a hunter: half). So the numbers
  hold.
- **The score is the study's:** the mean reserve to the second sunrise after the start, nothing after death. Only the
  cells a pool begins with are scored.
- Cells do not shade or push each other.

Two numbers here were chosen by hand, the scent's range and ten to one; part A varies both.

## 3. What a sketch has already shown (at home, a few pools of two days; D134)

| light-eaters in the pool | the hunter | catches a day |
|---|---|---|
| 10, cannot smell it | smells them | 97, and it lives in 6 of 6 |
| 10, cannot smell it | told nothing | 0 |
| 10, cannot smell it | goes for the light, as they do | 114 |
| 3, cannot smell it | smells them | 32, and it lives in 6 of 6 |
| 10, flee when it is within 150 R | smells them | 26, and it lives in 5 of 6 |
| 10, flee when it is within 400 R | smells them | 5, and it starves in 6 of 6 |

In the sketch "flee" meant one thing: the wall is told the hunter's scent, reversed, in place of the light. No other
world and no other alarm was tried, and nothing was scored.

## 4. Part A: is it a living?

The reference simulator; the four trained worlds under both harms; 50 pools a world. Pool k has the hour, the sky and the
first light-eater of start 50 + k of stage 10b's test (seed 95); the others' places are drawn.

- **Four hunters:** one that *smells* its prey, one that *goes for the light* (the same swimmer sensing the light), one
  *told nothing,* one that *lies still.* The light-eaters cannot smell it.
- **At home, the smelling hunter** with 3 and with 30 light-eaters, and with a scent that reaches 100 R and 600 R.
- **Read:** the hunter's lives lasting, its score and its catches a day; the light-eaters' score, and how they end.

## 5. Part B: can the light-eaters get away?

The hunter is part A's that smells. **The alarm is exact:** it is on while the hunter's scent at a light-eater's wall is at
least what one hunter gives at 150 R, or at 400 R. While it is on, one thing is written into the cell:

| write | what the wall is told while the alarm is on |
|---|---|
| leave | the light, reversed |
| shut | nothing |
| flee | the hunter's scent, reversed, in place of the light |
| both | the light as before, and the hunter's scent reversed on top of it |

- **Choosing:** for each write, the level with the better light-eaters' score over the four worlds, on 25 pools (starts 1
  to 25). **Reporting** on part A's 50 pools.
- **An alarm works in a world** when it at least halves the catches and at least doubles the light-eaters' score.

## 6. Checks

- A pool of one light-eater and no hunter must be the recorded life of its start, bit for bit.
- With a hunter that lies outside every catch, the light-eaters must live as without it.
- What is eaten, gained, lost and newly born must add up in every pool.

## 7. Predictions (mine; written before anything is built)

1. **It is a living with a nose:** the smelling hunter lives out at least 90% of its lives in each of the four worlds; told
   nothing, or lying still, it starves in at least 90%.
2. **Going for the light is a living by day only:** that hunter starves in at least 20% of its lives in each world, and
   nearly all of those (at least 90%) in a night.
3. **The light-eaters as they are do not stand a chance:** at least 90% of those scored are eaten in each world, and
   their score is under 0.10 (0.59 with no hunter).
4. **Fewer light-eaters, or a fainter scent, make it harder but not impossible:** at home it still lives out at least 75% of
   its lives with 3 light-eaters, and with a scent of 100 R it catches less than with 300.
5. **The place decides again:** the writes that bring the scent to the wall (flee, both) work in all four worlds; the
   writes that only turn the light (leave, shut) work in none.
6. **Early is better than late:** 400 R is chosen for both writes that work.
7. **With its best alarm the light-eater scores at least 0.30** over the four worlds, and still below 0.50: running costs it
   feeding.
8. **Against that alarm the hunter starves** in at least three-quarters of its lives.

## 8. What it cannot show

- What either side would evolve. The hunter is a swimmer made for light, and the alarm is written by hand.
- Anything about numbers that rise and fall: here they are held.
- Whether another scent, a bigger or faster hunter, or one that light harms would change the picture.

## 9. The build

- `protocell/pool.py`: the shared pool on the reference's own parts (its light, motion, energy, damage and network), with
  scent, catches and newborns; its tests.
- `experiments/stage17_look.py`: parts living, choose, alarms, read; its test. The data under `docs/data/stage17/`,
  committed before it is read.
- It runs after stage 16's look, on the same one core.

## 10. What would follow (the owner's word, and pods)

1. **Stage 18:** both lifeforms get both senses, their food and the other, each through a valve the keeper sets. Each side
   is evolved against the other's finished part.
2. **Stage 19:** the two grown together, against two that meet as finished parts. The thesis, between lifeforms.
3. **A pool that lives by itself:** both divide when full and die when empty, inherit with small changes, and the numbers
   set themselves.

A shared pool costs about ten times what a cell alone does to simulate, so searches will cost more than stage 15's. Exact
terms come before any launch.

## 11. A note before anything was run (2026-12-23, D135)

The owner's word on §2: "Let's keep it the same cell for now, continue as suggested". The rules stand as proposed. On his
word too the look runs on a pod beside stage 16's, its work cut into smaller jobs (one hunter, or one alarm, at a time);
a pool is the same bits in any batch. Everything else stands as written.

## 12. Outcome (read 2026-12-23, D138)

The data is the pod's (code `045c67f`, a clean tree; committed unread as `68ee022`): 2,800 pools. **Checks:** in every pool
the births equal the deaths. In all 371 pools whose hunter caught nothing, the light-eaters scored are exactly those of the
pool without a hunter. What is marked *after the reading* was not planned.

### Is it a living?

Fifty pools a world; ten light-eaters that cannot smell the hunter.

| | the hunter that smells: lives that last, score | catches a day | the one that goes for the light | told nothing, or lying still | the light-eaters' score: no hunter, with it |
|---|---|---|---|---|---|
| home | 88%, 0.705 | 80 | 66%, 94 a day | 0% | 0.618, 0.080 |
| flicker | 84%, 0.641 | 52 | 60%, 47 a day | 0% | 0.559, 0.084 |
| spot | 50%, 0.348 | 25 | 40%, 19 a day | 0% | 0.561, 0.144 |
| shaded | 92%, 0.764 | 203 | 76%, 240 a day | 0% | 0.636, 0.060 |

At home, the hunter that smells: 3 light-eaters, 78% last, 30 catches a day; 30 light-eaters, 90%, 219; a scent of 100 R,
98%, 80; of 600 R, 88%, 61.

- **Yes, with a nose, in three of the four worlds.** Under the circling spot it is an even chance.
- **The light-eaters as they are stand none:** 97% to 100% of those scored are eaten.
- **How far the scent reaches hardly matters** between 100 and 600 R. Farther is no better.
- **The hunter's danger is its first night** *(after the reading)*: 43 of the 200 smelling hunters starve, and 28 of those
  began between sunset and midnight (60 of the 200 did). They start on half a reserve and die 7 to 14 hours later, except
  under the spot, where some last a day and more.

### Can the light-eaters get away?

Every write did better with the alarm from 400 R than from 150 R. The light-eaters' score, and the share of the catches
that is left:

| write | home | flicker | spot | shaded | works in |
|---|---|---|---|---|---|
| (no alarm) | 0.080 | 0.084 | 0.144 | 0.060 | |
| leave | 0.236 (0.17) | 0.215 (0.28) | 0.216 (0.52) | 0.092 (0.23) | home, flicker |
| shut | 0.199 (0.21) | 0.186 (0.34) | 0.192 (0.54) | 0.152 (0.12) | home, flicker, shaded |
| **flee** | **0.409 (0.06)** | **0.362 (0.09)** | **0.400 (0.07)** | **0.276 (0.05)** | **all four** |
| both | 0.188 (0.24) | 0.158 (0.42) | 0.240 (0.52) | 0.059 (1.00) | home |

- **Yes, if they turn from the hunter's scent early and stop attending to the light while they do.** Over the four worlds
  they then score 0.362, against 0.092 unaware and 0.593 with no hunter. The hunter starves in all 200 pools.
- **Keeping the light spoils it.** *Both* adds the same scent on top of the light, and the light wins. When shaded, where
  the cell's own shade makes the light's difference across the wall large, it changes nothing at all.
- So each side has something to gain and neither has it won: §1's condition for a contest worth evolving.

### The predictions

| | prediction | outcome |
|---|---|---|
| 1 | the smelling hunter lives out 90% of its lives in every world; told nothing or lying still it starves | **fails**: 88%, 84%, 50%, 92%; the second half holds (0% last) |
| 2 | the one that goes for the light starves in at least 20%, nine in ten of them in a night | **fails**: 24% to 60% starve, but 80% of them in a night |
| 3 | at least 90% of the light-eaters are eaten, and they score under 0.10 | **fails**: 97% to 100% are eaten; under the spot they score 0.144 |
| 4 | with 3 light-eaters it lives out 75%, and a scent of 100 R catches less than 300 | **fails**: 78%, but 80.4 catches a day against 80.3 |
| 5 | flee and both work everywhere, leave and shut nowhere | **fails**: only flee works everywhere; both at home only; leave in two worlds, shut in three |
| 6 | 400 R is chosen for flee and both | **holds** |
| 7 | with its best alarm the light-eater scores 0.30 to 0.50 | **holds**: 0.362 |
| 8 | against it the hunter starves in at least three-quarters of its lives | **holds**: in all of them |

Three hold, five fail. I was wrong most about the place: I expected the scent to work wherever it reached the wall, and it
works only in the light's stead.

### What it means for stage 18

- The forager's two valves are both needed: to flee, a cell must shut its food's and reverse the other's at once.
- 400 R was the farther of the two distances tried, so the best may be farther still.
- The hunter as it stands loses to a light-eater that flees. Whether a hunter can be evolved that does not is the
  question of stage 18's second half.
