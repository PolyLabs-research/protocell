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
