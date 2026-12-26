# Plan: stage 20 — the light-eaters' turn: hide or run

**Written:** 2026-12-26, after the free look at what a light-eater might be given of its own (D154), and before any search of this stage is
run. The owner's word is "1" (D155): the three runs and the terms of §9.

## 1. The questions

A hunter with a dial on its speed lives on the light-eater that had got away from the last one (D153): 98% of them are eaten.

- **The owner's:** what is something of its own worth to a light-eater that can evolve? By hand, hiding was worth the most, running less than
  half as much (D154). What does one that learns do with both?
- **This project's:** grown together, or bolted on?
- **Are two systems at work?** The hunters' keepers turned into settings: held still at their averages they were missed by nobody (D153). A
  light-eater that can lie low or run has something to decide from moment to moment. Does its keeper go on deciding, or does it settle
  too?

## 2. The light-eater

- **It goes on from 18121, whole:** its swimmer, and its keeper of five neurons, which does steer from moment to moment (D153).
- **Its scent comes only of its swimming** (`Rules.hush` at 1): one that lies still gives off none, one at a body's top speed as much as ever, one that
  goes faster more. That is its body's, there from the start; it needs no learning, and by itself it already starves this hunter (D154).
- **A dial on its speed** (`Rules.dash`), from a stop to twice, at the square of swimming's cost, as the hunter's. A sixth neuron of its keeper's holds
  it, linked both ways with the other five and told what they are: the reserve, the harm, how near the hunter smells. It begins silent, the
  dial at 1.
- **Everything else** is as the hunter 19011 was left: its own dial, ten light-eaters to one hunter, half a meal kept, prey seized at 5 R.

## 3. Three arms

| arm | something of its own | what is searched | numbers | seed |
|---|---|---|---|---|
| **grown together, to hide or run** (`hide-grown`) | yes | the swimmer and the keeper | 201 | 20011 |
| **bolted on** (`hide-bolted`) | yes | the keeper; the swimmer is held still | 66 | 20021 |
| **as it was, grown together** (`twin-grown`) | no | the swimmer and the keeper | 185 | 20031 |

One run each. The first two differ in nothing but whether the swimmer may change; the first and the third in nothing but what is of its own.

## 4. The search

The light-eaters' of stage 18's second rules (`docs/prereg/stage18.md` §15), unchanged: CMA-ES, 96 cells a generation, ten of one kind in a pool on 8
starts, two a world, 400 generations; the score is the mean of the ten first cells' reserves to the second sunrise; the champion is chosen
on 12 pools a world (seed 91), asked every 10 generations; the compiled pool. **They meet** the hunter 19011, which does not change
(`docs/data/stage20/cells.json`).

**The first step** of every gene is the largest at which the middle one of 48 samples keeps 0.8 of what the start cell scores on the same 8 pools
(`docs/data/stage20/step-probe/`):

| the middle sample's score | the start's | 0.005 | 0.01 | 0.02 | 0.05 | 0.1 | the first step |
|---|---|---|---|---|---|---|---|
| to hide or run, grown together | 0.346 | 0.328 | 0.292 | 0.213 | 0.164 | 0.148 | **0.01** |
| to hide or run, bolted on | 0.346 | 0.330 | 0.313 | 0.268 | 0.178 | 0.165 | **0.01** |
| as it was, grown together | 0.126 | 0.116 | 0.107 | 0.096 | 0.087 | 0.081 | **0.01** |

**What was measured before this was written,** on the pools the champions are chosen on (48; `docs/data/stage20/yardsticks/`), on the reference:

| | score | eaten | starved | the hunter's lives that last | catches a day |
|---|---|---|---|---|---|
| the light-eater 18121 as it is | 0.083 | 98% | 2% | 100% | 36.0 |
| the same with its scent hushed | 0.270 | 35% | 53% | 0% | 3.4 |
| that, and its dial set by hand to stop when the hunter is within 900 R | 0.362 | 11% | 48% | 0% | 0.9 |
| as it is, with no hunter in the pool | 0.557 | | 8% | | |

## 5. How it is read

`experiments/stage20_look.py`, written now. On the reference, on **pools 1 to 25 of each world** (seed 95), the ones the turns before were judged
on, which no search has used and no champion is chosen on: the light-eater all three began as; the same with its scent hushed; that, and its dial
set by hand to stop when the hunter is within 900 R; and the three champions. Paired by pool, with 95% bootstrap intervals.

- **A light-eater works** if it beats the cell it began as, the interval above 0: the first two arms the one with its scent hushed, which has learned
  nothing yet, the third the one as it was.
- **It gets away** if under half of the hunter's lives last. For the first two arms that says nothing about learning: their hushed scent does it alone.
- **What is of its own is worth,** to a light-eater that can evolve: `hide-grown` less `twin-grown`; and beside it the same before anything evolved.
- **Growing together:** `hide-grown` less `hide-bolted`.
- **Do two systems work as one?** Three marks, D150's two and D153's third:
  1. *Each keeper is its own swimmer's:* with the grown one's swimmer its own keeper does better than the bolted one's, and with the swimmer they
     began with the bolted one's does better than the grown one's.
  2. *More together than apart:* what the grown one's two parts are worth together, over the cell both began as, is more than what each is worth
     alone, added up.
  3. *At work from moment to moment:* with its keeper's three working neurons held still at their averages the grown one does worse. Beside it the
     hunter 19011 is held the same way, whose keeper is known to be a setting.
  Each needs its interval above 0. The first two are asked on 100 other pools a world (seed 7205), the third on 50 more (seed 7206); nothing has used
  either seed, checked in the code and in every manifest.
- **Read beside them, with no mark:** where the dial stands and how fast each swims, by how near the hunter is; what each has with no hunter about.

## 6. Guesses

Nine, with their odds and controls, in `docs/prereg/stage20-guesses.md`, sealed by the prediction loop's script before any of the runs. A guess that
fails stays failed; the marks above are read whatever becomes of the guesses.

## 7. What follows

- **If a light-eater works,** it is the hunter's turn again, against the better one. What a hunter could be given to find prey that does not smell is then
  the owner's to say.
- **If the keeper has become a setting** here too, that is said first: a contest in which nothing has to be decided from moment to moment will not make two
  systems work as one, whoever wins it. Harder times, or more varied ones, are then put to the owner.
- **If neither hiding arm works,** a rule by hand does as well as 400 generations, and that is put to the owner.

## 8. What it cannot show

- **There is one run an arm,** as in every turn so far.
- **Hiding is strong here:** lying still is not being smelled at all. That the hunter starves is the rule's doing and not evolution's.
- The hushed scent and the dial are given together. What each does can be looked at afterwards.
- One hunter, one set of rules, four worlds.

## 9. The terms (the owner's word, "1", to the choice put in D154)

A pod a run, 16 vCPU at $0.56/h for up to 3.5 h or 8 vCPU at $0.28/h for up to 7 h; at most $1.96 a pod and **$6.40 for the whole launch**, by a
ledger that charges every failed start; $4 to $5 expected. A run cut by its deadline is read as it stands and said to be cut.
