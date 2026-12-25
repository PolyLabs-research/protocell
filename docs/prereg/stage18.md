# Plan: stage 18 — each lifeform evolved against the other's finished part

**Written:** 2026-12-23, after stage 17's look was read (D138) and before any search is run. **A draft until the owner has
seen it:** nothing launches without the owner's word on the terms in §10. Part I, the light-eaters, is fixed here. Part II,
the hunters, is outlined; its opponents and its predictions come by an amendment, written when Part I has been read and
before any of its runs.

## 1. The questions

Stage 17 found both sides something to gain. A hunter that smells the light-eaters lives on them; light-eaters that turn
from its scent early, and stop attending to the light meanwhile, get away and starve it. That turn was written by hand.

- **Does a search find a way out** when a finished light-eater is offered the second sense, and is it better than the
  hand-written one?
- **The thesis, with something at stake for it.** In stage 15 growing the two systems together was level with bolting one
  on, and four of five grown runs left the swimmer as it was: it had no reason to change. Here it has one. Hunter and prey
  swim with the same finished swimmer, at about 3.9 R a tick when they cross the pool, and their bodies allow 10. A keeper
  bolted onto a frozen swimmer can only decide when to turn. A cell grown together can also become faster than its hunter.
  If growing together is ever to win, it should be here.
- **Then the hunter:** can one be evolved that lives on light-eaters that get away?

## 2. The cell: the forager

One body plan for both lifeforms (`protocell/keeper.py`; built and tested before this plan, used by nothing yet).

- **The swimmer** of stages 5 to 17, 24 neurons.
- **Two senses,** each read against its own recent level: its *food* (for a light-eater the light, for a hunter the
  light-eaters' scent) and *the other* (for a light-eater the hunter's scent, for a hunter the light).
- **A valve on each,** between +1 and −1, set by the keeper. The food's is stage 15's, 3 − 4m, open at rest. The other's is
  4m − 2, shut at rest. What the wall takes in is the sum of the two.
- **A keeper of five neurons** told the reserve, the damage and how near the other is (x / (1 + x), x the wall's mean of
  what it senses of it: 0.78 for one hunter at 400 R, 0.45 at 1,000 R, 0.04 at 5,000 R).
- **With its new parts silent it is the cell it was made from,** bit for bit.

To flee as stage 17's best alarm does, a cell must shut its food's valve and reverse the other's at once.

## 3. The pool

Stage 17's rules, unchanged: ten light-eaters and one hunter, the hunter the same cell, a catch a touch, a tenth of the
reserve passed on, the dead replaced. The four trained worlds under both harms in full.

## 4. Part I: the light-eaters

| arm | what is searched | numbers |
|---|---|---|
| **bolted on** (`eaters-bolted`) | the keeper and its two valves; the swimmer is held fixed | 50 |
| **grown together** (`eaters-grown`) | the keeper, the valves and the swimmer | 185 |

- **Both start as the same finished cell:** stage 15's best bolted-on champion (valve-bolted 15012), its new parts silent. It
  cannot smell the hunter yet. The one difference between the arms is whether the swimmer may change.
- **What they meet:** stage 17's hunter that smells, frozen.
- **The search** is stage 15's: CMA-ES, 96 cells a generation, each in a pool of its own (all ten light-eaters are that cell)
  on 8 starts, two a world; 400 generations. The score is the mean of the ten first cells' scores. The harm is there from
  the start: the cell already lives with it. First steps are 0.02 of range for finished parts (the swimmer, stage 15's
  keeper) and 0.3 for new ones.
- **The champion** is the best on the validation pools (seed 91, 12 a world), asked every 10 generations.
- **Five runs an arm:** seeds 18011 to 18015 and 18021 to 18025.
- **The engine** is the compiled pool. A pool stops once all its first light-eaters are dead, when its score is settled.

**What was measured before this plan,** on the validation pools: the start cell 0.068, with stage 17's alarm (flee, from
400 R) 0.319, with no hunter in the pool 0.581. And in a first generation of each arm, drawn as the search will draw it, no
sample gets away: the best scores 0.17 and 0.13 where the start cell scores 0.095 on the same pools.

**The pilot** is run 1 of each arm. A run *works* if its champion validates at 0.194 or more, half of the way from the start
cell to the alarm.
- Neither works: stop, and say so.
- One or both work: the other eight runs are proposed to the owner, with terms set by the pilot's times.
- **The length of the other eight** is the least of 200, 250, 300, 350 and 400 generations at which both pilot runs' champions
  were already within 0.005 of their final validation. Every run's champion, the pilot's too, is then taken at that
  generation.

## 5. The test (built while the runs run)

- **On the reference.** The four trained worlds, 100 pools each, numbered by stage 10b's starts 51 to 150 (seed 95); the five
  held-back worlds, 50 pools each (stage 10e's starts, seed 97). The hunter is the one they were evolved against.
- **Beside the ten champions, on the same pools:** the start cell, which cannot smell the hunter, and the start cell with the
  exact alarm. Each champion also lives in pools without a hunter.
- **An arm's median champion** is the third of its five by mean score over the four trained worlds. Differences are of that
  mean, paired by pool, with 95% bootstrap intervals.
- **Readings** on pools 51 to 100: both valves and the speed, by how near the hunter is; the keeper told that no hunter is
  near; the other's valve held shut; the food's valve held as it would be without the hunter; the grown arm's swimmers
  alone.

## 6. Criteria (fixed now)

- **E1, a way out is found:** bolted on's median champion beats the start cell, the interval above 0.
- **E2, it reaches the hand-written alarm:** bolted on's median champion is not below the start cell with the alarm (the
  interval of their difference does not lie wholly below 0).
- **T3, the thesis's question:** grown together's median champion beats bolted on's, the interval above 0.
- **K3, nothing lost:** how many champions, with no hunter in the pool, are within 0.02 of the start cell in all four trained
  worlds.

## 7. Predictions for Part I (mine; written before any search is run)

1. **Both pilot runs work.**
2. **E1 and E2 hold,** and all five bolted champions score at least 0.30 over the four trained worlds.
3. **The search beats the hand:** bolted on's median champion is above the alarm by at least 0.03.
4. **T3 holds, for the first time in this project:** grown together's median champion beats bolted on's by at least 0.02.
5. **Because it is faster:** with the hunter within 1,000 R, the grown median champion covers at least 1.2 times the ground a
   tick that the bolted one does.
6. **The way out is to drop the light:** in at least eight of the ten champions, with the hunter within 200 R, the food's
   valve averages under 0.5 and the other's under −0.5.
7. **They turn early:** in both median champions the other's valve is already under −0.5 on average with the hunter at 400
   to 600 R.
8. **The hunter starves** in at least nine-tenths of its lives against either median champion.
9. **Getting away still costs:** no champion reaches 0.50 over the four worlds (0.59 with no hunter).
10. **K3:** at least eight of the ten.

## 8. Part II: the hunters (an outline)

- **Two arms again,** `hunters-bolted` (50 numbers) and `hunters-grown` (185), five runs each, seeds 18031 to 18035 and 18041
  to 18045. Both start as the finished swimmer on the light-eaters' scent, with a silent keeper; its other sense is the light,
  which might tell it where its prey will be.
- **What they meet:** the best light-eater of each of Part I's arms, by validation, a pool's by its number.
- **What is asked:** whether a hunter can live on light-eaters that get away, and T3 again. Then every hunter against every
  kind of light-eater, on the test's pools.
- The pilot's rule, the predictions and the terms: by amendment, after Part I is read.

## 9. What it cannot show

- An arms race. Each side is evolved once against a frozen other. Growing the two against each other is stage 19.
- Anything about numbers that rise and fall.
- Whether another hunter would find the evolved light-eaters easy. They will have met only one.
- More than five runs an arm and this one search.

## 10. The build, and the terms (the owner's word before any launch)

- **Built already, here and free:** the forager, the compiled pool, the search in shared pools, the runner
  (`experiments/stage18.py`), each with its tests. To build while the pilot runs: the test (`experiments/stage18_test.py`).
- **The pilot:** two pods, one run each, on whichever cpu5c size is free first: 16 vCPU at $0.56/h with a 3.5 h deadline, or 8
  vCPU at $0.28/h with a 7 h deadline. Each costs at most $1.96. The whole launch at most $4.40, by a ledger that charges
  every failed start and shortens what comes after it. Expected: about 1.5 to 3 hours a run on the larger size, $2 to $3 in
  all. A run cut by its deadline is read from its checkpoint, or carried on from it if the owner agrees.
- **The other eight runs and the test:** put to the owner with the pilot's times. My guess is $6 to $12 for the eight and
  about $1 for the test.
- **Part II:** its own terms, later.

## 11. The owner's word, and the pilot (2026-12-23, D139, D141)

"Yes, start". Part I stands as written. The pilot ran on §10's terms. Both runs work: at 400 generations the bolted champion
validates at 0.327 and the grown one at 0.261. The length rule gives 400, its longest.

## 12. Amendment A1 (2026-12-24, D142; written before the pilot runs are carried on)

**Why.** Neither pilot run had settled at 400 generations, and §4's rule knows no longer length. The bolted run gained 0.020
in its last fifty; the grown one, with 185 numbers against 50, still searches with twice the step. At 400 the arms might be
compared part-way, and the one with more to learn the further from its end.

**What changes, and only this:**

1. **The two pilot runs are carried on from their checkpoints to 800 generations,** the same bits as runs of 800 straight
   through (tested).
2. **The length of every run** is read by §4's rule at 800: the least of 400, 500, 600, 700 and 800 at which both pilot runs'
   champions were already within 0.005 of their validation at 800. Every run's champion is taken at that generation. The rule
   does not ask which arm is ahead.
3. **How many runs:** at 400 or 500 generations five an arm, as planned. At 600 or more, three an arm are proposed, for the
   cost. An arm's median champion is then the second of its three, and "at least eight of the ten" in predictions 6 and 10
   reads "at least five of the six". Either way the terms go to the owner before any further run.
4. **Everything else stands:** the arms, the test, the criteria and the ten predictions.

**What I expect of it** (mine; written before it runs):

- **a.** Both champions validate at least 0.03 higher at 800 than at 400.
- **b.** The grown one gains more than the bolted one, and is still behind it.
- **c.** The rule gives 700 or 800: the grown run is still gaining.
- **d.** The grown champion wins back some of its swimming: alone, without harm or hunter, its swimmer scores at least 0.50 on
  D141's pools (0.466 at 400).

**Terms** (the owner's word, "1", to the choice put in D141): the pilot's own. A pod a run, 16 vCPU at $0.56/h for up to 3.5 h
or 8 vCPU at $0.28/h for up to 7 h; at most $1.96 a pod and $4.40 for the whole launch; about $2.70 expected.

**What came of it** (read 2026-12-24, D143): **a** holds (+0.033 and +0.032); **b** fails: the grown champion gained no more than
the bolted one, 0.360 against 0.293, a gap of 0.067 where it was 0.066; **c** holds: the rule gives 800; **d** holds: 0.579.

## 13. Amendment A2 (2026-12-24, D144; written before any hunters' run): Part II's pilot, before Part I is finished

**Why now.** The owner's word, "1", to the choice put in D143. If no hunter can live on light-eaters that flee, the pool's rules
may want changing, and repeats of Part I made under the old ones would be paid for twice. Part I's repeats and its test wait.

**What it is.** Run 1 of each hunters' arm: `hunters-bolted` 18031 (50 numbers) and `hunters-grown` 18041 (185), 400 generations
each. Both start as stage 17's hunter, the finished swimmer on the light-eaters' scent, with a silent keeper; the light is
their other sense. The search is Part I's: 96 cells on 8 starts, two a world, each cell the one hunter in a pool of its own;
its score is its mean reserve; first steps 0.02 of range for the swimmer and 0.3 for the keeper, which is all new. A pool stops
once its first hunter has died.

**What they meet:** the two pilot runs' champions at 800 generations, bolted 18011 and grown 18021, taking turns by the pool's
number (`docs/data/stage18/prey.json`). Every world meets both, in the training and in the validation.

**What was measured before this was written:**

| the start hunter, on the validation pools | score | lives that last | catches a day |
|---|---|---|---|
| among these light-eaters | 0.051 | 0% | 1.7 |
| lying still among them | 0.062 | 0% | 0 |
| among light-eaters that cannot smell it | 0.661 | 88% | 97 |

**So hunting does not pay,** and a search begun here would learn to lie still. It has to be led in.

**The easing.** While the search trains, the light-eaters' nose for the hunter grows in a straight line from nothing in the first
generation to its full in the 201st (`Rules.nose`, a share of the scent they smell). On other pools the start hunter scores
0.51 at nothing, 0.23 at a fifth, 0.12 at two-fifths, 0.09 at a half and 0.06 from seven-tenths on, so there is a slope to
follow. The validation always meets the full nose, and the champion is chosen from generation 201 on. The study has eased its
harms in this way before (stages 10b to 15).

**How it is read.**

- **A run works** if its champion validates at 0.124 or more, twice what lying still earns.
- **It makes a living** if at least half of its lives on the validation pools last.
- **Then:** if either makes a living, repeats of both sides are put to the owner. If one works and neither makes a living,
  carrying on to 800 generations is put to the owner, with Part I's rule for the length. If neither works, the light-eaters have
  won under these rules, and what might change in them is put to the owner before anything is repeated.
- **A free look** on pools 1 to 25, as in D141: how fast each hunter swims by how near its nearest prey is, and what it catches of
  each light-eater.

**Predictions** (mine):

1. **Neither makes a living.** A hunter spends 1.4 to 2 of a full reserve a day and a meal of these light-eaters brings about
   0.06, so it needs some 30 catches a day.
2. **The grown one works; the bolted one does not.**
3. **The grown one is ahead of the bolted one** by at least 0.03, the first time in this project.
4. **It is faster:** with a light-eater within 400 R it makes at least 1.3 times the bolted one's way a tick. Its prey flee at 6 to
   7 R a tick and a body allows 10; a keeper on a frozen swimmer cannot add speed.
5. **Both catch more of the bolted light-eater** than of the grown one.

**Terms:** Part I's pilot's. A pod a run, 16 vCPU at $0.56/h for up to 3.5 h or 8 vCPU at $0.28/h for up to 7 h; at most $1.96 a
pod and $4.40 for the whole launch; $2 to $3 expected (the easing makes the first generations as long as Part I's).

**What came of it** (read 2026-12-24, D145). Neither run works. At the prey's full nose the bolted hunter validates at 0.071 and the
grown one at 0.064, where lying still earns 0.062; no life of either lasts. In the free look on pools 1 to 25:

| | score | catches a day, of the bolted and the grown light-eater | way a tick with prey within 400 R | what it does |
|---|---|---|---|---|
| the start hunter | 0.053 | 1.6, 1.5 | 6.3 R | swims all the time |
| bolted, 18031 | 0.067 | 2.3, 2.0 | 4.8 R (6.1 within 200) | rests while its prey is far and strikes when it is near |
| grown, 18041 | 0.062 | 0.1, 0.1 | 0.3 R | lies still |

| | prediction | outcome |
|---|---|---|
| 1 | neither makes a living | **holds**: no life lasts |
| 2 | the grown one works, the bolted one does not | **fails**: neither does |
| 3 | the grown one is ahead by at least 0.03 | **fails**: behind by 0.007 |
| 4 | near its prey it is 1.3 times as fast | **fails**: it does not swim |
| 5 | both catch more of the bolted light-eater | **fails**: the bolted hunter does; the grown one catches nothing to speak of |

One of five holds. The speed I counted on was never found: while the prey's nose was being eased in, both searches stayed close
to what the start hunter earns at each step, and once it was at its full there was no slope left to climb. By this
amendment's rule the light-eaters have won under these rules.

## 14. Amendment A3 (2026-12-24, D146; written before any run of it): the pool's second rules, and the hunters' pilot again

**The second rules** (the owner's word, "1", to the choice put in D145). As stage 17's, but for two things: a hunter gains
**half** of what its prey held, not a tenth; and it seizes prey at **5 R** between centres, not 2. Results under them carry
their own runs (`Rules(passed=0.5, reach=5)`; replicates 11 to 15, seeds 100 above the first rules').

**What was measured before this was written:**

| under the second rules, on the validation pools | the hunter's score | its lives that last | catches a day | the light-eaters' score |
|---|---|---|---|---|
| the start hunter, among the two evolved light-eaters | 0.164 | 10% | 5.8 | 0.255 |
| lying still among them | 0.065 | 0% | 0 | 0.521 |
| the start hunter, among light-eaters that cannot smell it | 0.972 | 100% | 144 | 0.034 |

On three times as many pools the start hunter earns 0.209, and 14% of its lives last.

**A fault in A2's search, found now.** The keeper's genes took first steps of 0.3 of their range, stage 10b's step for parts that
are new. But the start hunter is a whole hunter already, and a step that size takes its skill away. Around it, 95 samples at
each first step, on sixteen starts (`docs/data/stage18/step-probe/`), the middle sample's score:

| first step | 0.005 | 0.01 | 0.02 | 0.05 | 0.1 | 0.2 | 0.3 |
|---|---|---|---|---|---|---|---|
| second rules, bolted | 0.206 | 0.202 | 0.171 | 0.092 | 0.062 | 0.062 | 0.074 |
| second rules, grown (the swimmer's genes at 0.02 from there on) | 0.204 | 0.182 | 0.120 | 0.081 | 0.080 | 0.064 | 0.074 |

So A2's searches began among hunters worse than the one they were given. **What that does to D145:** under the first rules small
steps give no hunter that lives either (the best of 95 scores 0.076 to 0.084 at steps of 0.01 and 0.02, no life of theirs
lasts), and the arithmetic of a meal is what it was. That the light-eaters won under the first rules rests on this now, more
than on A2's searches.

**What changes in the hunters' search, and only this:**

1. **The first step** of every gene is the largest at which the middle sample keeps at least 0.8 of what the start hunter earns
   on average (0.8 of 0.2): **0.02** for the bolted arm, **0.01** for the grown one.
2. **No easing in:** under the second rules hunting pays from the start, 0.164 to 0.209 against 0.065 for lying still.
3. **The champion is chosen on 36 pools a world,** not 12. A hunter's score swings by 0.17 from pool to pool, so the best of 160
   candidates on 48 pools would look some 0.07 better than it is; on 144, about 0.04.

Everything else is A2's: run 1 of each arm (`hunters-bolted` 18131, `hunters-grown` 18141), 400 generations of 96 cells on 8
starts, the same two light-eaters as prey, the start hunter to begin from.

**How it is read** (`experiments/stage18_look.py`, written now): on the reference, on **100 pools that no search or choice has
used** (pools 1 to 25 of each world), beside the start hunter on the same pools, paired, with 95% bootstrap intervals.

- **A hunter works** if it beats the start hunter, the interval above 0.
- **It makes a living** if at least half of its lives last.
- **Then:** if one makes a living, the light-eaters are to be evolved anew under the second rules, against it or against the start
  hunter, in place of Part I's repeats; the terms go to the owner. If one works and none makes a living, carrying on is put to the
  owner. If none works, the contest stays the light-eaters' and is put to the owner as it stands.

**Predictions** (mine):

1. **Both work.**
2. **At least one makes a living.**
3. **The bolted one is ahead of the grown one,** the interval clear of 0, as in every pilot so far.
4. **The grown one is the faster:** within 400 R of its prey it makes at least 1.1 times the bolted one's way a tick.
5. **The light-eaters still have a life:** against the better of the two they score at least 0.20.

**Terms:** the first hunters' pilot's: at most $1.96 a pod and $4.40 for the whole launch; $2 to $3.50 expected, more if the hunters
come to live long. A run cut by its deadline is read as it stands and said to be cut.

**What came of it** (read 2026-12-24, D148). Both runs are complete (code `402206c`, clean trees; committed unread as `b052d5a` and
`9e7b66a`, the judging pools as `fe9e253`). On the 100 pools no search or choice had used, on the reference:

| | score | less the start hunter | its lives that last | catches a day | way a tick, prey within 400 R | the light-eaters' score |
|---|---|---|---|---|---|---|
| the start hunter | 0.220 | | 12% | 5.7 | 6.27 R | 0.281 |
| bolted on, 18131 | 0.290 | +0.070 [+0.010, +0.129] | 25% | 7.7 | 6.15 R | 0.269 |
| **grown together, 18141** | **0.821** | **+0.601 [+0.553, +0.645]** | **97%** | **21.1** | **8.42 R** | 0.162 |

Grown together less bolted on: **+0.532 [+0.476, +0.583]**.

| | prediction | outcome |
|---|---|---|
| 1 | both work | **holds** |
| 2 | at least one makes a living | **holds**: the grown one |
| 3 | the bolted one is ahead of the grown one | **fails**: far behind it |
| 4 | near its prey the grown one makes at least 1.1 times the way | **holds**: 1.37 times |
| 5 | against the better of the two the light-eaters score at least 0.20 | **fails**: 0.162 |

Three of five hold.

**What did it** *(after the reading, not planned; `docs/data/stage18/pilot-look/parts-swap.json`)*. Swimmer and keeper swapped, on 96
other pools:

| | score | its lives that last |
|---|---|---|
| the grown hunter | 0.794 | 97% |
| its swimmer with a silent keeper | 0.781 | 97% |
| the finished swimmer with its keeper | 0.228 | 17% |
| the bolted hunter | 0.367 | 35% |
| the start hunter | 0.206 | 12% |

**All of it is the swimmer.** Free to change, the network made for swimming to light became one that swims faster, 6.15 R a tick and
not 4.10 when it crosses a pool to the light, and gave up a little of its old living for it (0.564 alone in the light, and not
0.613). The keeper adds next to nothing. So the grown arm wins here because the first system had to change, which bolting on
forbids, and not because two systems grew to work as one.

## 15. Amendment A4 (2026-12-24, D149; written before any run of it): the light-eaters' turn

**The owner's word,** "1", to the choice put in D148: the light-eaters are evolved anew under the pool's second rules, against the
hunter that makes a living. This takes the place of Part I's repeats (§12).

**What it is.** Run 11 of each light-eaters' arm, `eaters-bolted` 18111 and `eaters-grown` 18121, 400 generations.

- **What they meet:** the hunter `hunters-grown` 18141 (D148), frozen (`docs/data/stage18/predator.json`).
- **Both arms go on from the same cell,** the better of the two light-eaters there are: the bolted champion 18011 at 800 generations. D148 had
  each arm going on from its own; from one cell the arms differ in nothing but whether the swimmer may change, and that is what decided
  the hunters' turn. The two light-eaters fare alike against this hunter (0.156 and 0.168).
- **The search** is Part I's: 96 cells on 8 starts, ten light-eaters of one kind in a pool, the champion chosen on 12 pools a world. **The first
  step** of every gene is the largest at which the middle one of 48 samples keeps 0.8 of the start cell's score
  (`docs/data/stage18/step-probe/`): **0.01** for the bolted arm (it keeps 0.86; at 0.02, 0.75) and **0.005** for the grown one (0.88; at 0.01,
  0.75).

**What was measured before this was written,** on the validation pools, under the second rules:

| the light-eaters | score | eaten | the hunter's lives that last | catches a day |
|---|---|---|---|---|
| the cell both arms go on from | 0.152 | 93% | 85% | 20.8 |
| the same with no hunter in the pool | 0.569 | | | |
| stage 15's cell, which cannot smell it | 0.032 | 100% | 100% | 140 |
| the same with stage 17's alarm, from 400 R | 0.078 | | 100% | 46 |

The alarm written by hand, which starved stage 17's hunter, does next to nothing against this one.

**How it is read** (`experiments/stage18_look.py --side eaters`, written now): on the reference, on the 100 pools no search or choice has used (pools
1 to 25 of each world), beside the cell they went on from, paired, with 95% bootstrap intervals; and each with no hunter in the pool.

- **A light-eater works** if it beats the cell it went on from, the interval above 0.
- **It gets away** if the hunter no longer makes a living on it: under half of the hunter's lives last.
- **Then:** if either gets away it is the hunter's turn again, and the owner's characteristics for it (D147) have something to be measured
  against. If one works and none gets away, carrying on is put to the owner. If none works, the hunter has won under these rules, and
  that is put to the owner.

**Predictions** (mine):

1. **Both work.**
2. **The grown one is ahead of the bolted one,** the interval clear of 0: this time only a new swimmer can keep up.
3. **It is faster:** with the hunter within 400 R it makes at least 1.2 times the bolted one's way a tick.
4. **The grown one gets away and the bolted one does not.**
5. **The grown one scores at least 0.25.**

**Terms:** the pilots' so far. A pod a run, 16 vCPU at $0.56/h for up to 3.5 h or 8 vCPU at $0.28/h for up to 7 h; at most $1.96 a pod and $4.40
for the whole launch; $1.50 to $3 expected.

**What came of it** (read 2026-12-25, D150). Both runs are complete (code `0ed4413`, clean trees; committed unread as `bf7476e`, the
judging pools as `86f0320`). On the 100 pools no search or choice had used, on the reference:

| | score | less the cell both began as | eaten | starved | the hunter's lives that last | catches a day | way a tick, hunter within 400 R | score with no hunter |
|---|---|---|---|---|---|---|---|---|
| the light-eater both began as | 0.166 | | 93% | 5% | 97% | 21.0 | 6.35 R | 0.584 |
| bolted on, 18111 | 0.219 | +0.053 [+0.038, +0.068] | 84% | 8% | 91% | 15.6 | 6.33 R | 0.574 |
| **grown together, 18121** | **0.320** | **+0.154 [+0.138, +0.171]** | **38%** | 44% | **2%** | **4.1** | **7.81 R** | 0.573 |

Grown together less bolted on: **+0.101 [+0.087, +0.116]**.

| | prediction | outcome |
|---|---|---|
| 1 | both work | **holds** |
| 2 | the grown one is ahead of the bolted one | **holds** |
| 3 | near the hunter the grown one makes at least 1.2 times the way | **holds**: 1.23 times |
| 4 | the grown one gets away and the bolted one does not | **holds**: 2% of the hunter's lives last, and 91% |
| 5 | the grown one scores at least 0.25 | **holds**: 0.320 |

All five hold. The grown one gets away at a price: 44% of its lives starve, and the hunter that cannot live on it still costs it 0.25
of the 0.573 it earns with no hunter about.

**What did it** *(after the reading, not planned; `experiments/stage18_parts.py`, `docs/data/stage18/pilot-look/parts-eaters/`)*. Swimmer and
keeper swapped, on 96 other pools:

| | score | the hunter's lives that last |
|---|---|---|
| the grown light-eater | 0.315 | 3% |
| its swimmer with the keeper it began with | 0.261 | 33% |
| the finished swimmer with its keeper | 0.192 | 91% |
| the bolted light-eater | 0.227 | 88% |
| the grown one's swimmer with the bolted one's keeper | 0.287 | 16% |
| the cell both began as | 0.175 | 97% |

The new swimmer does most of it, and this time **not all**. It crosses a pool to the light at 5.24 R a tick where the finished one makes
4.10 and the hunter's 6.15, and gives up little of its old living (0.591 alone in the light without harm, and not 0.613).

Every light-eater there is among every hunter there is, on the same 96 pools: the score, and the hunter's lives that last.

| | the start hunter | bolted 18131 | grown 18141 | none |
|---|---|---|---|---|
| first rules, bolted 18011 (what both began as) | 0.317, 11% | 0.287, 32% | 0.175, 97% | 0.580 |
| first rules, grown 18021 | 0.289, 10% | 0.257, 35% | 0.161, 99% | 0.533 |
| bolted 18111 | 0.350, 2% | 0.330, 4% | 0.227, 88% | 0.565 |
| **grown 18121** | 0.347, 0% | 0.347, 0% | 0.315, 3% | 0.564 |

So what the light-eaters gained is no trick against the one hunter they met: no hunter there is can live on the grown one.

**Do its two parts fit one another?** *(asked after the tables above; the marks written before the pools below were run.)* In the first of
them each keeper does better with the swimmer it was evolved with: on the evolved swimmer 0.315 against 0.287, on the finished one
0.227 against 0.192. The hunters showed nothing of the kind (§14). It was found by looking, so it is asked again, `--fit`, on 400 new
pools (100 a world, seed 78, which nothing has used):

- **Each keeper is its own swimmer's** if both of those differences are above 0, each interval clear of it.
- **More together than apart** if what the grown one's two parts are worth together, over the cell both began as, is more than what each
  is worth there alone, added up, the interval above 0.
- The hunters' cells are put to the same two marks.

Predictions (mine): for the light-eaters both hold; for the hunters neither.

**What came of that** (400 pools a side, `docs/data/stage18/pilot-look/fit-eaters/` and `fit-hunters/`, committed unread as `7ba97e9`):

| | the light-eaters | the hunters |
|---|---|---|
| with the evolved swimmer, the grown one's keeper less the bolted one's | +0.030 [+0.023, +0.038] | -0.001 [-0.018, +0.017] |
| with the finished swimmer, the bolted one's keeper less the grown one's | +0.045 [+0.038, +0.053] | +0.123 [+0.095, +0.151] |
| **each keeper is its own swimmer's** | **holds** | fails |
| both parts together less each alone, added up | +0.040 [+0.030, +0.050] | +0.017 [-0.018, +0.053] |
| **more together than apart** | **holds** | fails |

Both predictions hold. On these pools the grown light-eater scores 0.140 more than the cell both began as: 0.091 of it its swimmer
brings alone, 0.009 its keeper alone, and **0.040 comes only of having both**. Of its lead over the bolted one, 0.086, the swimmer
is 0.055 and the keeper that fits it 0.030.

**So this grown cell is more than a better swimmer:** its two parts work as one, the first sign of that in this project. What it does not
show: whether another run would give the same (there is one an arm), or whether the two had to grow at the same time. A keeper
bolted onto the new swimmer afterwards, and evolved there with the swimmer held still, might come to fit it as well. That has not been
tried.

*Corrected 2026-12-25:* "which nothing has used", of the 400 pools, was wrong. The step probe of this amendment draws on seed 78 too, and had
used the first two pools of each world, 8 of the 400, to set the searches' first step. No cell was chosen on them. On the other 392 every
mark falls as it did: for the light-eaters +0.031 [+0.023, +0.038], +0.044 [+0.036, +0.052] and +0.040 [+0.030, +0.050], both holding;
for the hunters neither.
