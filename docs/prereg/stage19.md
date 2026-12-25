# Plan: stage 19 — the hunter's turn, with a dial on its speed

**Written:** 2026-12-25, after the light-eaters' turn was read (D150) and the hunter's characteristics were looked at against the light-eater
that got away (D151), and before any search of this stage is run. The owner's word is "1" (D152): the three runs and the terms of §9.

## 1. The questions

Hunter and light-eater have been one body with one set of senses. A hunter grown together made a living in that body (D148). Then the
light-eater was given its turn, and the one grown together got away (D150): 2% of that hunter's lives last on it.

- **The owner's question** (D147): is it fair to expect the two to part ways "with identical capabilities"? Put so that it can be measured:
  what is a characteristic of its own worth to a hunter that can evolve? The twin did part from its prey once. Now its prey has
  answered.
- **This project's question:** grown together, or bolted on? A dial on the speed is a new part whose use depends on how the body swims,
  so the swimmer may have to change to make the best of it.
- **Do the two parts of the grown one fit one another,** as the light-eater's did (D150)? There it was found by looking and asked again.
  Here it is asked beforehand.
- **Is a dial used as one?** The owner asked for control "between levels, rather than giving it a 'fast' switch". By hand a dial was
  ahead of the best steady speed, but not clearly (D151).

## 2. The hunter

- **It begins as** hunter 18141's swimmer with a silent keeper. What that hunter's own keeper had come to be is worth nothing against this
  prey (-0.001 [-0.041, +0.038], D151's pools), and its third neuron, which now holds the dial, was never asked to hold one.
- **The dial** (`Rules.sprint`, D147). The third keeper neuron's output m multiplies the way the hunter makes: nothing at a quarter or
  less, as it is at a half, twice at three-quarters or more, and everything between, from tick to tick. Its spin is as it was, and
  swimming costs the square: 4 times at twice.
- **What works it** (`Rules.told_scent`): its keeper is told how strong its prey's scent is, x / (1 + x), in the place of the harm a hunter never
  takes. The two are one characteristic here: a hunter that is not told when its prey is near could only hold a dial still.
- **At rest it is the same hunter, bit for bit,** with the dial or without (tested on both engines).
- Everything else is as in D148: ten light-eaters to one hunter, half of what the prey held, seized at 5 R (the second rules).

## 3. Three arms

| arm | the dial | what is searched | numbers | seed |
|---|---|---|---|---|
| **grown together, with the dial** (`dial-grown`) | yes | the swimmer and the keeper | 185 | 19011 |
| **bolted on, with the dial** (`dial-bolted`) | yes | the keeper; the swimmer is held still | 50 | 19021 |
| **its prey's twin, grown together** (`twin-grown`) | no | the swimmer and the keeper | 185 | 19031 |

One run each. The first two differ in nothing but whether the swimmer may change; the first and the third in nothing but the dial and what
works it. A twin with its new parts bolted on is left out: in D148 it did not make a living even on easier prey.

## 4. The search

Stage 18's second hunters' (`docs/prereg/stage18.md` §14), unchanged: CMA-ES, 96 cells a generation, each the one hunter in a pool of its own on
8 starts, two a world, 400 generations; the score is its mean reserve to the second sunrise; the champion is chosen on 36 pools a
world (seed 91), asked every 10 generations; the compiled pool. **They meet** the light-eater that got away, `eaters-grown` 18121, which does not
change (`docs/data/stage19/cells.json`).

**The first step** of every gene is the largest at which the middle one of 48 samples keeps 0.8 of what the start hunter scores on the same 32
pools (`docs/data/stage19/step-probe/`):

| the middle sample's score (the start hunter's: 0.128) | 0.005 | 0.01 | 0.02 | 0.05 | 0.1 | the first step |
|---|---|---|---|---|---|---|
| with the dial, grown together | 0.152 | 0.098 | 0.070 | 0.062 | 0.054 | **0.005** |
| with the dial, bolted on | 0.176 | 0.161 | 0.069 | 0.064 | 0.064 | **0.01** |
| the twin, grown together | 0.149 | 0.110 | 0.087 | 0.052 | 0.052 | **0.01** |

**What was measured before this was written,** on the pools the champions are chosen on (144; `docs/data/stage19/yardsticks/`):

| on the reference | score | its lives that last | catches a day | the light-eaters' score |
|---|---|---|---|---|
| the hunter all three begin as | 0.161 | 7% | 4.9 | 0.292 |
| the same with the dial set by hand | 0.614 | 76% | 18.1 | 0.167 |
| one that lies still | 0.061 | 0% | 0 | 0.546 |

**The searches' kernel with the dial at work.** On those same pools the compiled pool gives the second hunter 0.570. So it was asked on 400
others (seed 1904, `docs/data/stage19/engines/`), beside the exact kernel, which is the reference's arithmetic: 0.594 and 0.606, a
difference of -0.012 [-0.046, +0.023]; and for the hunter all three begin as, +0.003 [-0.015, +0.020]. It shows no lean.

## 5. How it is read

`experiments/stage19_look.py`, written now. On the reference, on **pools 1 to 25 of each world** (seed 95), the ones the turns before were judged
on, which no search has used and no champion is chosen on: the hunter all three began as, the same with the dial set by hand (as today far
off, 1.5 times when near), and the three champions. Paired by pool, with 95% bootstrap intervals.

- **A hunter works** if it beats the one it began as, the interval above 0.
- **It makes a living** if at least half of its lives last.
- **What the dial is worth** to a hunter that can change everything: `dial-grown` less `twin-grown`.
- **Growing together:** `dial-grown` less `dial-bolted`.
- **Do its parts fit?** D150's two marks, on 100 other pools a world (seed 1902, used by nothing: checked, this time, for every place a seed is
  set). *Each keeper is its own swimmer's* if with the grown one's swimmer its own keeper does better than the bolted one's, and with the
  swimmer they began with the bolted one's does better than the grown one's, both intervals above 0. *More together than apart* if what
  the grown one's two parts are worth together, over the hunter it began as, is more than what each is worth alone, added up, the
  interval above 0.
- **Read beside them, with no mark:** how fast each swims and where its dial and its valves stand, by how near its nearest prey is; how the
  light-eaters fare.

## 6. Predictions (mine; written before any of the runs)

1. **All three work.**
2. **Both hunters with the dial make a living, and the twin does not.**
3. **The dial is worth at least 0.20** to a hunter that can change everything, the interval clear of 0.
4. **Growing together is ahead of bolting on,** the interval clear of 0.
5. **The grown one uses it as a dial:** within 400 R of its prey it stands at least 1.2 times as high as beyond 1,000 R.
6. **The grown one's two parts fit one another:** both marks hold.
7. **The grown one beats the dial set by hand,** the interval clear of 0.

## 7. What follows

- **If a hunter makes a living,** it is the light-eaters' turn again, against the better one. Whether they get a characteristic of their own is
  then the owner's to say: the hunter would have one and they none.
- **If one works and none makes a living,** carrying on is put to the owner.
- **If none works,** the light-eaters have won this turn, and that is put to the owner.

## 8. What it cannot show

- **There is one run an arm.** What a second run would give is not known, here or in the turns before.
- **With the dial a hunter can go faster than any body here could,** up to twice 10 R a tick. If it wins by that alone it shows what speed is
  worth, not that two systems work as one. The bolted arm and the marks of the fit are there to tell the two apart.
- The dial and being told the scent are one thing here. Which of the two does what can be looked at afterwards.
- One light-eater, one set of rules, four worlds.

## 9. The terms (the owner's word, "1", to the choice put in D151)

A pod a run, 16 vCPU at $0.56/h for up to 3.5 h or 8 vCPU at $0.28/h for up to 7 h; at most $1.96 a pod and **$6.40 for the whole launch**, by a
ledger that charges every failed start; $4 to $5 expected. A run cut by its deadline is read as it stands and said to be cut.
