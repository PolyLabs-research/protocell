# Plan: stage 12 — criticality, and noise: a look at the cells we have

**Written:** 2026-12-06, on the owner's word (D115), before anything is built or run. A look, not a result: it
decides nothing on its own, and it informs the plan for a test (§8).

## 1. The question

The owner's hypothesis: criticality will help the cell, and it will help by introducing noise. Before building a
critical layer, what do the cells already evolved say?

- **How near to criticality do they sit?** A recurrent network is ordered when a small change in its state dies away,
  critical when it neither dies away nor grows, and chaotic when it grows.
- **What does the noise in the cell do to them?** The cell has two kinds: noise on what each wall node senses
  (standard deviation 0.01 a tick) and noise on how the body turns (0.05 rad a tick).
- **Do the cells nearer criticality turn that noise into more varied outcomes?** That is the mechanism the
  hypothesis names.

## 2. The cells

Every champion of chapters 2 and 3, sixty in all: stage 10b's thirty (six wirings), stage 10c's ten (masterhears,
mastershapes), stage 10d's five (masterhears started small) and stage 11's fifteen (grown, one and master from nothing).
Beside them, the reference generalist (8219 at 800), the cell every chapter 2 run started from.

## 3. The lives

- **Worlds and starts:** the four trained worlds under both harms, starts 51 to 66 of seed 95: the first sixteen of the
  tests' reporting starts, so a cell's lives as they are must equal its test's lives on those starts, bit for bit to
  the records' twelve digits (a check).
- **Six conditions,** each on the same starts:
  1. as it is (the tests' noise draw);
  2. the sensor noise off;
  3. the rotation noise off;
  4. both off;
  5. and 6. as it is, with two other noise draws (cell numbers 1 and 2 in place of 0).
- 61 cells × 4 worlds × 16 starts × 6 = 23,424 lives on the reference simulator, one throttled process here.

## 4. The measures

- **The loop gain, g.** The network's update is y ← y + (−y + W σ(y + b) + input)/τ. Near its state, a small change δy
  grows through the loop by the matrix W·D, with D the slope of each neuron's sigmoid there, σ(1 − σ). g is the largest
  real part of that matrix's eigenvalues. Below 1 the loop damps a change (ordered); at 1 it neither damps nor grows
  it (critical); above 1 it amplifies it. g does not depend on the time constants. It is read every 300 ticks of each
  life as it is, while the cell lives; a cell's g is the median of all its readings over its 64 lives, with the share
  of readings above 1 beside it.
- **Beside it, the local stability with the time constants:** whether the linearised update, diag(1/τ)(−I + W·D), has
  an eigenvalue with a positive real part (a share of readings). With time constants that differ, this need not agree
  with g above or below 1.
- **What the noise does:** each condition's fitness against the lives as they are, paired by start, with a 95%
  bootstrap interval (seed 121, 10,000 resamples, resampled by start).
- **How varied the outcomes are:** for each start, the standard deviation of fitness over the three noise draws
  (conditions 1, 5 and 6); a cell's variability is its mean over the 64 starts.

Only the network's own loop is measured. The cell's other loops, through its body and the light, and relative
sensing's running mean, are not part of g.

## 5. Predictions (mine; written before anything is built or run)

1. **Most cells are ordered:** the median g is below 1 in at least 40 of the 60 champions.
2. **Closeness to criticality does not go with fitness:** across the 60 champions, the rank correlation between
   |log g| and the mean fitness of the lives as they are lies between −0.3 and 0.3.
3. **The masters sit nearer criticality than grown together:** the median |log g| of stage 10b's five masters is below
   that of its five grown-together champions. (Low confidence.)
4. **The sensor noise costs:** with it off, at least 40 of the 60 champions score higher, as stage 3c's champion did.
5. **The rotation noise costs little:** with it off, the mean change over the 60 champions is under 0.01.
6. **Noise rarely helps:** with both noises off, at most 3 of the 60 champions score lower with an interval clear of
   zero.
7. **Cells nearer criticality vary more:** the rank correlation between |log g| and variability is below −0.3 (nearer
   g = 1, more varied outcomes). This is the hypothesis's mechanism, and I expect it to hold.

## 6. What it cannot show

- That criticality helps or hurts: these cells were not evolved for it, and a look can only say where they sit.
- Criticality in the strict sense of power laws: a network of 24 to 52 neurons is too small for avalanche statistics.
  g near 1 is the working definition.
- Anything about the whole cell's chaos (body, light, sensing), only the network's loop.

## 7. Where it runs

Here, on the reference simulator, one process beside the governor (`governor2.sh`), free. Data in
`docs/data/stage12/look/`.

## 8. What follows

The plan for the five-arm test, a draft for the owner, written after this look has been read: no layer, a fixed random
layer between the swimmers' cores and the master at three gains (ordered, critical, chaotic), and that layer replaced by
noise matched to the critical layer's output.

## 9. Outcome (2026-12-06; a look)

**Ran:** here at `f6bd632` from a clean tree, one unit beside the governor, 2 h 38 min; the data `c360893`; the reading
here (`docs/data/stage12/look/summary.json`). **Every life as it is equals its test's record** (3,904 of 3,904, to
twelve digits). Disclosed: a timing run of one job before the look showed me eight lives' median g (0.10 to 0.21, stage
10b's grown at home); the predictions were already committed.

**Where the cells sit:**
- **Every champion is ordered.** The median loop gain g lies between 0.03 and 0.80, and none of the 60 is near 1.
  The share of readings with g above 1 runs from 1% to 29%.
- **By group:** stage 10b's wirings 0.03 to 0.42; the richer masters 0.09 to 0.39; grown from nothing 0.07 to 0.46,
  one 0.08 to 0.29, and the master from nothing 0.21 to 0.80. The cells from nothing sit a little nearer 1: median g
  0.213 against chapter 2's 0.174, and above 1 for 8% of readings against 4%. The reference generalist: 0.141.
- **Closeness to criticality goes with nothing measured here:** with fitness, rank correlation −0.064; with how varied
  the outcomes are across noise draws, +0.018.

**What the noise does** (64 paired lives a cell, starts 51 to 66 in the four worlds):
- **The sensor noise off:** 44 of 60 champions score higher, most by under 0.03. The effect is much smaller than stage
  3c's (0.364 to 0.651), where the cell read direction across its wall.
- **The rotation noise off:** the mean change is −0.002, but it hides a wide spread: master 11032 loses 0.277, one
  11023 0.144, grown 11012 0.112, masterhears 10163 0.107 and one 11024 0.084.
- **Both off:** 29 champions score higher with an interval clear of zero, and **9 score lower**: apart 10101 and 10105,
  masterhears 10161 and 10163 (stage 10c, which never came to use the body), and from nothing grown 11012, one 11021,
  11023 and 11024, and master 11032. **None of the 35 champions of chapter 2's other wirings** (one wire, bolted,
  grown, one, master, mastershapes, masterhears started small) is worse without noise.

**Predictions:** 1 to 5 hold (1 more strongly than written: 60 of 60 below 1; 5 holds on average only). **6 and 7
fail:** noise helps 9 champions, not at most 3; and cells nearer g = 1 are no more varied.

**After the fact, not predicted:** how much a cell relies on the noise does not go with its g (rank correlation
−0.052), and goes weakly with its share of readings above 1 (−0.29: cells that are above 1 more often lose a little
more without noise).

**Reading:**
1. **Evolution did not choose criticality here.** Every cell it made, in every wiring and both chapters, damps a
   change in its network's state strongly. A critical layer would put the network where none of these searches went.
2. **The noise that helps is in how the body turns, not in what it senses, and it helps the weaker cells.** The cells
   that rely on it are those without the body-using solution: no links, the masters that never came to use the body,
   and runs from nothing. The good cells all do better without noise. One reading, not tested: random turning is
   part of how a cell without direction searches.
3. **For the owner's hypothesis:** nothing here links criticality to noise, or to fitness, in these cells. That says
   where evolution left them, not what a critical layer would do. The five-arm test is the way to ask it.
