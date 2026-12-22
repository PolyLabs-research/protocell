# Plan: stage 14 — two looks before a supervisor: where a signal can act, and what can be read

**Written:** 2026-12-21, on the owner's word (D121: "Two free looks"), before anything is built or run. Looks, not
results: they decide nothing on their own, and they inform the design of a supervisor over frozen cells.

**Where the methods come from.** Both are borrowed from the owner's Geometric AI research, which attaches small readers
and exact parts to a frozen network: (1) write a signal known to be right at each place it could enter, and see where the
network follows it; (2) fit linear readers on recorded states, in place of searching for them. Only the methods are
used here; no result of that programme is.

## 1. Why these two

Chapter 2 found by accident that where a second system's signal enters decides where it works: into the core it fails
when the cell shades itself, onto the beats it works (D103). Chapter 3 found that how reliably a search finds a
working cell separates the wirings (D113). A supervisor over frozen cells needs to know where to write and what it can
read. Both can be measured on cells already made, with no search.

## 2. Look A: the sockets. The exact body rule, written into the swimmer at each place

**The cell:** the reference generalist, 8219 at 800, untouched: the swimmer every chapter 2 run started from. Under
both harms it scores 0.13 to 0.28 on these starts (D102), because nothing tells it to leave harmful light.

**The signal:** the body rule's own decision, computed exactly from the cell's reserve and damage as the bars compute
it (`protocell.sim.BodyRule`): the cell is *feeding* until its reserve reaches 0.98 and again once it has fallen 0.02
below; it is *hurt* while its damage is at least a level. The signal is on, "go dim", while the cell is not feeding or
is hurt. The hurt level is the rule's own 0.7, or 0.3 (the warning D100's hand-built cell used).

**The writes,** each applied only while the signal is on:

| site | the write | count |
|---|---|---|
| the senses | what the wall takes in is multiplied by 0 (blind) or by −1 (rising light reads as falling) | 2 |
| the wall | a constant added to every wall neuron's input: −4, −2, +2, +4 | 4 |
| the core, one neuron | a constant added to one core neuron's input: −6 or +6, each of the eight | 16 |
| the core, a wire | D100's wire to the eight core neurons (found for this cell at home by a search), at half and full size | 2 |
| the beats | every cilium's beat multiplied by 0 (stop) or 0.5; or each cilium beats as the one opposite would (the push reversed) | 3 |

27 writes at two hurt levels, 54 candidates, and the swimmer untouched.

**The lives:** the reference simulator, the four trained worlds under both harms, the starts of stage 10b's test (seed
95): starts 1 to 16 choose, starts 51 to 82 report, so the bars and chapter 2's champions are on record for the same
reporting starts. A written cell whose signal is never on must live the untouched cell's life bit for bit, and the
untouched cell's lives must equal the test's records (checks).

**The measure.** For each site, the candidate with the highest mean fitness over the four worlds on the choosing
starts is that site's write. On the reporting starts, in each world, its *share* is (written − untouched) / (bar −
untouched). **A signal acts at a site in a world when the share is at least 0.5.** Beside it: the best candidate per
site chosen world by world, survival, and how the lives end (burnt or starved).

## 3. Look B: the readers. What a cell's own states say about its world

**The cells:** the reference generalist (8219) in the four trained worlds without harm; and under both harms two
champions that live there, grown 10135 and master 10151 (D108's reference cells).

**The states:** once a minute while the cell lives and it is day, the outputs of every neuron that is not a wall
neuron (the core; with it the keeper's or the master's four, and for the master both swimmers' cores), now and averaged
over about the last ten minutes (a running mean with a time constant of 600 ticks).

**What is read, each by a linear reader** (least squares on standardised states, each world weighted equally; fitted on
the lives of starts 1 to 16, tested on those of starts 51 to 66):
- **which world** of the four (the reader's largest output), scored as the mean over the worlds of the share of
  samples read right, where chance is 25%;
- **shaded or not;**
- **the light at the wall** (its logarithm), scored as the share of variance explained.

**Beside the cell's states, three plain summaries of what the wall takes in:** the mean of the relative light over the
wall, its size without its sign, and how lopsided it is across the wall (the size of its first mode), each now and over
ten minutes. A supervisor could be handed these with no reader at all.

## 4. Predictions (mine; written before anything is built or run)

**The sockets:**
1. **The beats act in all four worlds,** the shaded one among them (share at least 0.5 in each).
2. **The core acts at home and under the spot, and not when shaded** (one neuron or the wire: share at least 0.5 at
   home and under the spot, under 0.5 when shaded), as D103 read it.
3. **The senses reversed act in all four worlds;** it is the senses site's chosen write.
4. **Stopping does not act:** beats times 0 has a share under 0.5 in at least three worlds. Stopping in the light is
   not leaving it.
5. **No site matches chapter 2's evolved cells:** the best site's write has a mean fitness over the four worlds
   between 0.40 and 0.53 (the master's median champion is 0.526 on the whole test).
6. **The earlier warning does better:** at three or more of the five sites the chosen candidate uses the hurt level 0.3.

**The readers:**
7. **The world from the generalist's core now:** between 40% and 65% right. With the ten-minute averages: at least 65%.
8. **Shaded or not, with the ten-minute averages:** at least 90% right in all three cells.
9. **The light's level is not in the generalist's core:** variance explained under 0.3 from its states now (it senses
   light relative to its recent level, D100).
10. **The core says more than the plain summaries:** for the generalist's world with ten-minute averages, the core's
    reader is at least 10 points above the summaries' reader.
11. **Home and the spot are the hardest pair** for the generalist: with ten-minute averages, they are confused with
    each other more than any other pair.

## 5. What they cannot show

- That a supervisor would work: a site that follows an exact signal may still be hard for a search to use, and a state
  that can be read may not be the one a supervisor needs.
- Any site not on the list, or any write but these. One swimmer; three cells for the readers.
- More than a linear reader can read.

## 6. Where it runs

Here, on the reference simulator, one unit beside the governor, free. About 10,600 lives for the sockets and 384 for the
readers. Data in `docs/data/stage14/`.

## 7. Outcome (2026-12-22; looks)

**Ran:** here at `104302f` from a clean tree, one unit beside the governor (paused for six hours behind another job on
this machine, then about two hours); the data `5781cd9`; the reading here (`docs/data/stage14/summary.json`). The written
cell that is never written equals the plain network on every life, and the untouched swimmer's 128 reporting lives equal
stage 10b's test's records of it.

### The sockets (reporting starts 51 to 82; fitness, lives surviving, share of the gap from the untouched swimmer to the bar)

The untouched swimmer: home 0.127, flicker 0.184, the spot 0.176, shaded 0.280. The bars: 0.587, 0.601, 0.550, 0.603.

| site | its write (chosen on starts 1 to 16) | home | flicker | the spot | shaded | mean |
|---|---|---|---|---|---|---|
| **the senses** | **reversed, hurt at 0.7** | 0.574 (100%, 0.97) | 0.539 (88%, 0.85) | 0.530 (97%, 0.95) | 0.602 (100%, 1.00) | **0.561** |
| the wall | every wall neuron +4, hurt at 0.3 | 0.462 (69%, 0.73) | 0.452 (59%, 0.64) | 0.503 (91%, 0.87) | 0.307 (28%, 0.09) | 0.431 |
| the core, one neuron | core neuron 4 +6, hurt at 0.7 | 0.135 (0%, 0.02) | 0.189 (3%, 0.01) | 0.540 (100%, 0.97) | 0.280 (19%, 0.00) | 0.286 |
| the core, a wire | D100's wire, hurt at 0.3 | 0.512 (91%, 0.84) | 0.469 (66%, 0.68) | 0.448 (25%, 0.73) | 0.335 (38%, 0.17) | 0.441 |
| the beats | stop, hurt at 0.3 | 0.325 (25%, 0.43) | 0.217 (12%, 0.08) | 0.514 (97%, 0.90) | 0.525 (84%, 0.76) | 0.395 |

- **Only the senses act in all four worlds,** and with one number: while the body rule says "go dim", what the wall
  takes in is multiplied by −1. The untouched generalist then scores 0.561, against 0.585 for the bars. On the same 32
  starts chapter 2's best champions score 0.566 (master 10151) and 0.561 (master 10155), its median master 0.526, grown
  10135 0.518 and bolted 10123 0.516.
- **Measured from sitting still, as the tests measure the bar's job,** the reversed senses close 0.97 of the gap at home,
  0.86 under flicker, 0.95 under the spot and 1.00 when shaded: the bar's job in three worlds on these 32 starts, which
  no evolved champion did in more than three.
- **When shaded, only the senses and the beats act.** The push reversed is exact there (share 1.00) and does nothing in
  the other three worlds, where the cell circles. Nothing written to the core or added to the wall turns the shaded
  cell (shares 0.00 to 0.17), as D103 read it.
- **Under the spot almost any write acts** (stopping, halving, a core neuron, the wall: shares 0.87 to 1.00): the light
  moves on by itself.
- **The beats do not act at home or under flicker** (0.43 and 0.08 at best). The master's mix worked in chapter 2 because
  it mixes in another swimmer's beats, not because the beats are a place where any signal acts.
- **The earlier warning (hurt at 0.3) is worse for the best write:** reversed at 0.3 scores 0.510, and under the spot 94%
  of its lives starve.

### The readers (tested on the lives of starts 51 to 66)

| read from | which world (chance 25%) | shaded or not | the light's level, variance explained |
|---|---|---|---|
| the generalist's core, now | 52.9% | 98.1% | 0.36 |
| the same, with ten minutes | 78.1% | 99.5% | 0.74 |
| three plain summaries of the light at the wall, now | 55.4% | 98.5% | 0.19 |
| the same, with ten minutes | 84.5% | 99.2% | 0.73 |
| grown 10135, with ten minutes | 81.3% | 99.4% | 0.80 |
| master 10151, with ten minutes | 82.2% | 99.4% | 0.85 |

- **Shaded or not can be read from anything,** even from how lopsided the light is across the wall at one moment.
- **The world can be read about four times in five with ten minutes of memory,** from the plain summaries as well as
  from the cells' own states (the summaries are 6 points better for the generalist and 6 to 7 worse for the two
  champions). The error is the spot read as home: 58% of the generalist's spot samples.
- **The light's level is partly there:** a third of its variance from the generalist's core at one moment, three-quarters
  with ten minutes. This look cannot tell the level from the time of day, which goes with it.

### Predictions

3, 6, 7, 8 and 11 hold. **1, 2, 4, 5, 9 and 10 fail:** the beats act in two worlds, not four (1); the core's wire acts at
home and the spot and not when shaded, as predicted, but a single core neuron acts only under the spot (2, scored as
failed); stopping acts under the spot and when shaded (4); the best write scores 0.561, above the 0.53 I set as its
ceiling (5); the light's level is partly in the core (9); the plain summaries read the world as well as the core (10).

### Reading

1. **The socket is the sign of what the swimmer senses.** Reversing it turns the swimmer's whole way of seeking into a
   way of leaving, in every world, where a push at its core or its wall works in some worlds only. It is how the body
   rule's own motor backs out of the light (`HoldLevel`: "above the target the signs turn"), and what stage 3c's mirrored
   senses did to an evolved cell (D14).
2. **No wiring of chapter 2 had this socket.** The keeper could add to the core's inputs (wire, bolted, grown), reach the
   wall by adding (one), or mix in another swimmer's beats (master). None could change the sign or size of the senses.
3. **A supervisor needs no fitted reader for the shading,** and plain summaries with ten minutes of memory tell it the
   world as well as a reader of the cell's states would.

## 8. A follow-up, before it runs: the one write on the whole test

The look's best write is one number on 32 starts and one swimmer. Before anything rests on it:

- **The write:** the senses reversed while the body rule says "go dim", hurt at 0.7, as §2; nothing chosen again.
- **The cells:** the reference generalist (8219 at 800) and the best generalist (8224 at 800, D94 C.2), each untouched and
  written.
- **The lives:** every reporting start of stage 10b's test, 51 to 150, in the four trained worlds under both harms. For
  8219 the lives of starts 51 to 82 must equal the look's (a check).
- **The measures, as stage 10b's test:** in each world the share of the gap from sitting still to the bar, the bar's job
  at 0.9; and the difference of the mean over the four worlds from chapter 2's cells on the same starts (master 10151,
  its best; master 10153, the master's median; grown 10135), paired by start, 95% intervals (bootstrap seed 141, 10,000
  resamples).

**Predictions (mine):**
12. Written 8219 does the bar's job at home, under the spot and when shaded, and not under flicker (its share there
    between 0.80 and 0.90).
13. Written 8219 is level with master 10151 (the interval spans 0) and beats master 10153 and grown 10135.
14. Written 8224 scores within 0.03 of written 8219 (mean of the four worlds): the socket is the swimmer kind's, not one
    cell's.

### 8a. The follow-up's outcome (2026-12-22)

**Ran:** here at `b7678b6` from a clean tree (11 minutes); the data `095b058`; `--part read-confirm`
(`docs/data/stage14/confirm/summary.json`). The 256 lives shared with the look equal the look's, and the untouched 8219
equals the test's record of the reference generalist on all 400.

**On the 100 reporting starts** (fitness, lives surviving, share of the gap from sitting still to the bar with its 95%
interval; the bar's job is 0.9):

| cell | home | flicker | the spot | shaded | mean |
|---|---|---|---|---|---|
| 8219 untouched | 0.108 (0%) | 0.172 (4%) | 0.173 (0%) | 0.262 (19%) | 0.179 |
| **8219, senses reversed on "go dim"** | 0.578 (100%, 0.95) | 0.533 (87%, 0.83 [0.79, 0.88]) | 0.529 (99%, 0.94) | 0.606 (100%, 1.00) | **0.561** |
| 8224 untouched | 0.109 (0%) | 0.161 (2%) | 0.160 (0%) | 0.228 (7%) | 0.165 |
| **8224, senses reversed on "go dim"** | 0.573 (98%, 0.94) | 0.558 (93%, 0.89 [0.86, 0.92]) | 0.535 (100%, 0.96) | 0.607 (100%, 1.00) | **0.568** |

- **The bar's job in three of four worlds, for both swimmers;** under flicker they close 0.83 and 0.89 of the gap. No
  evolved champion of chapters 2 and 3 does the bar's job in all four either.
- **Against chapter 2's cells on the same starts** (the difference of the mean over the four worlds): written 8219 is
  0.006 below the chapter's best cell, master 10151 (−0.006 [−0.009, −0.002]), and written 8224 is level with it (+0.001
  [−0.004, +0.007]). Both beat the master's median champion (+0.035 and +0.042) and grown's (+0.054 and +0.061).
- **The two swimmers agree** (8224 less 8219: +0.007 [+0.003, +0.011]).

**Predictions:** 12 and 14 hold. **13 fails:** written 8219 is not level with master 10151 but 0.006 below it, the
interval clear of zero; it beats the other two as predicted.

**Reading:** a finished chapter 1 swimmer, with the exact body rule deciding and one multiplier on its senses, does as
well as the best of the eighty cells evolved in chapters 2 and 3, and better than their typical cells. What those
searches had to find through the core or a second swimmer, the senses give in one number. Flickering light is where it,
like every evolved cell, falls short.
