# Plan: stage 13 — a critical layer between the swimmers and the master, and noise in its place

**Written:** 2026-12-06, after stage 12's look (D116), on the owner's word (D115). Before anything is built or run.
**A draft until the owner has seen it:** the arms, the layer's settings and the terms (§9) are his to agree; nothing
here is built or spends money without his word.

## 1. The question

The owner's hypothesis: a critical layer between the core networks and a master network will help the cell, and it
will help by introducing noise. Two claims, tested apart:
- **Does a layer at the critical point help more than the same layer ordered or chaotic, and more than no layer?**
- **If it helps, is noise enough?** The same place filled with noise matched to the critical layer's output.

What stage 12 found shapes it. Every evolved cell is ordered (loop gain 0.03 to 0.80), so a critical layer puts the
network where no search here went by itself. Noise costs the good cells (29 of 60 do better without it) and helps
nine weaker ones through the body's random turning.

## 2. The cell: chapter 2's master, with a layer

- **The base is the master wiring** (stage 10b): two complete swimmers share the wall, and a master of 4 neurons senses
  the body and mixes their beats. It is the best wiring of chapter 2 in the trained worlds (0.526), and the only one
  with a network to put a layer in front of.
- **The layer:** 32 neurons of the cell's own kind (sigmoid, with a time constant), between the swimmers' cores and the
  master.
  - **What it hears:** both swimmers' 8 core neurons, through fixed random weights.
  - **Its own links:** fixed random weights among its 32, scaled so that at the middle of each neuron's range (slope
    1/4) the loop gain is a set number: **g₀ = 0.5 (ordered), 1.0 (critical) or 1.5 (chaotic)**.
  - **Its biases** put each neuron at the middle of its range when every core neuron outputs 0.5.
  - **Its time constants** are fixed, spread evenly in logarithm from 1 to 60 seconds.
  - Everything above is drawn once from one fixed seed and is not searched: the layer is a fixed reservoir, and its
    regime is the one setting that differs between the arms.
- **What evolves:** the master cell's genes as in stage 10b, and a **readout**, from the layer's 32 neurons to the
  master's 4 (128 numbers). The readout starts at zero, so every run starts as stage 10b's master started: the
  reference generalist in both swimmers, the master silent, a cell that lives the generalist's life bit for bit.
- **The readout's first step is small** (0.02 of its range, as the seekers'), the lesson of stage 10d: links into the
  master that start large drown the body's signal.

## 3. The five arms

| arm | between the cores and the master | runs |
|---|---|---|
| **A0: no layer** | nothing; stage 10b's master | stage 10b's five, already run and tested |
| **A1: ordered** | the layer at g₀ = 0.5 | five new |
| **A2: critical** | the layer at g₀ = 1.0 | five new |
| **A3: chaotic** | the layer at g₀ = 1.5 | five new |
| **A4: matched noise** | no layer: 32 noise signals in its place, each matched in mean, spread and timescale to one neuron of A2's layer | five new |

**A4's noise is fixed before any run:** each of A2's layer neurons is recorded in the starting cell (the generalist in
both swimmers, the readout silent) on stage 10b's validation starts, and its noise signal is an Ornstein–Uhlenbeck
process with that neuron's mean, standard deviation and autocorrelation time, from a noise stream of its own.

## 4. The searches

As stage 10b's master runs, so that A0 is comparable: CMA-ES, 96 cells a generation on 8 starts (2 in each trained
world), 400 generations, both harms eased in over the first 100, the champion chosen from generation 101 on stage 10b's
validation starts. First steps 0.02 of range for the seekers and the readout, 0.3 for the master's own genes (stage
10b's steps variant). New seeds for the new arms.

## 5. The test

- **Stage 10b's test** on every champion: seed 95, starts 51 to 150 in the four trained worlds, the same bars; and stage
  10e's five held-back worlds (seed 97). Both paired by start with A0's records.
- **Readings** on starts 51 to 100:
  - the layer's measured loop gain during the lives (stage 12's measure), to see where the layer actually sits;
  - the readout cut (the master hears nothing from the layer);
  - **the swap:** each A2 champion with its layer replaced by A4's matched noise, the readout unchanged. If the
    critical champion keeps its fitness on noise, noise is what it uses.

## 6. Criteria (fixed now)

A wiring's median champion is the third of its five by mean fitness over the four trained worlds; differences are of
that mean, paired by start, with 95% bootstrap intervals.

- **C1, criticality helps:** A2 beats A0, and beats A1 and A3.
- **C2, by noise:** A4 beats A0, and A4 is level with A2 (the interval spans 0).

| C1 | C2 | reading |
|---|---|---|
| holds | holds | the critical layer helps, and matched noise does as well: noise is the mechanism, as the owner expects |
| holds | fails | the critical layer helps, but not through noise: through its sensitivity or memory |
| fails | holds | noise helps, and criticality adds nothing to it |
| fails | fails | neither helps here |

The swap reading (§5) is the second, direct test of the mechanism: a critical champion that keeps its fitness on
matched noise uses the layer as noise.

## 7. Predictions (mine)

1. **C1 fails:** A2 is within 0.02 of A0, and of A1.
2. **A3, chaotic, is below A0:** its irregular signal is something the search has to learn to ignore.
3. **A4, matched noise, is below A0,** since noise costs good cells (D116).
4. **The layer sits below its nominal gain during the lives:** the measured median g of A2's layer is between 0.5 and
   1.0, because the cores' drive pushes its neurons away from the middle of their range.
5. **The readouts stay small** in every arm: cutting them costs each median champion less than 0.03.
6. **If any arm gains, it gains under flickering clouds,** the master's weakest world (0.407).

## 8. What it cannot show

- Criticality as power laws: 32 neurons are too few. g₀ is a setting, and the measured g says where the layer sits.
- Anything about a layer that is searched, not fixed. A sixth arm in which evolution sets g₀ itself (one gene) would ask
  whether it goes to the critical point; it is left as an option.
- Any other place for the layer, or any wiring but the master.

## 9. The build, and the terms (the owner's word before anything)

- **Build, here and free:** a new mode `k-masterlayer` in `protocell/keeper.py` (the layer fixed from the seed and g₀,
  the readout in the genome); a noise source for A4 in the reference and the compiled life (`tools/make_fast2.py`),
  each held bit for bit to the other by tests; A4's matching measured from the starting cell; the runner and the test as
  stage 10b's.
- **A pilot:** one run each of A2 and A4 on two cpu5c 16-vCPU pods at $0.56/h. The layer makes a cell about 1.6 times
  as long to simulate as the master (84 neurons against 52), so a run takes about 80 minutes: about $1.60 expected,
  worst $2.80 with 2.5 h deadlines. Rule: each pilot run's champion must survive at least half the validation starts in
  three of four worlds, as the master's did.
- **The runs:** the other 18 (A1 and A3 five each, A2 and A4 four more each, the pilot pair standing as replicate 1),
  two a pod with 3.5 h deadlines: about $14 expected, worst about $18.
- **The test:** one pod, about $1, worst $1.68.

**The owner's word on this plan** (2026-12-21): "Agreed proceed". I read it as the build and the pilot on §9's terms;
the other runs on his word after the pilot's reading (D117).

## 10. Amendment A1: the critical layer calibrated in operation (2026-12-21; before any run)

**What the build found.** In the starting cell (the reference generalist in both swimmers, the readout zero, so the
layer changes nothing the cell does), on stage 10b's validation starts, the layers as §2 set them do not operate at their
settings. Five of the generalist's eight core neurons sit at 0 or 1 throughout its lives, and the layer's own links push
its neurons away from the middle of their range. Read as stage 12 reads a network, the layer's own loop gain in
operation has median 0.32 at setting 0.5, 0.54 at 1.0 and 0.74 at 1.5, at home and under flicker: all three ordered,
none critical. Raising the setting raises it only so far. At home the median is 0.90 at setting 2, 0.98 at 3 and 0.85
at 4, and then falls as the layer's neurons pin at 0 or 1: 0.21 at 6 (74% of their outputs pinned) and 0.13 at 8 (82%). A
layer of this kind limits itself near 1. An operating gain of 1.5 cannot be reached with it.

**The change, for the pilot's two arms:**
- **The critical layer's setting is calibrated:** of the settings tried, the one whose median operating loop gain in the
  starting cell, in the four worlds, lies nearest 1. That is 2.5: median 0.992, quartiles 0.85 to 1.10
  (`--part calibrate`, `docs/data/stage13/calibration.json`, the settings 0.5 to 3.0). Disclosed: an exploratory sweep
  in scratch chose it first; the recorded calibration is the same runs and gives the same numbers.
- **Master-noise's spec is measured from this layer,** as §3 says, now at 2.5 (`--part noise-spec`).
- **The spec's estimates:** each neuron's mean and spread over every living tick, and its lag-one autocorrelation as the
  correlation of each tick's output with the tick's before, kept at most 0.9999 so that the process is stationary;
  both the measured and the used value are recorded.
- **The noise processes' increments are uniform** with mean 0 and variance 1, from a counter-based hash so that the
  reference and the compiled life make the same bits. Each process has the mean, spread and lag-one autocorrelation
  of an Ornstein–Uhlenbeck process with those settings; its values are not exactly normal.
- **Prediction 4 is restated before any run,** since its setting has changed: during the runs' lives, the critical
  arm's layer operates at a median loop gain between 0.7 and 1.3.
- **The ordered and chaotic arms do not run** until their settings are put to the owner with the pilot's outcome. The
  ordered arm can stay at 0.5 (operating 0.32) or be calibrated to operate at 0.5. A chaotic arm cannot be an operating
  gain above 1 with this layer. The choices are an over-driven layer (setting 6: operating 0.21, mostly pinned, beyond
  the critical point and frozen), or chaos measured by how fast nearby states part, a Lyapunov exponent, with a layer of
  another kind.
- **The pilot's terms are unchanged** (§9: two pods, worst $2.80).

### 10a. The pilot's outcome (2026-12-21; not a result)

**Ran:** the calibration and master-noise's spec here (`f97f89d`'s data: the recorded calibration gives the exploratory
sweep's numbers exactly; over the four worlds the first settings 0.5, 1.0 and 1.5 operate at 0.299, 0.544 and 0.736); then
replicate 1 of master-critical and master-noise on two pods at `f97f89d` (77 and 78 minutes, about $1.50); the data
`4b665c6`; `--part pilot-read` (`docs/data/stage13/run/pilot-summary.json`).

**Both work by the rule** (compiled validation, 12 starts a world, full harm):

| champion | home | flicker | the spot | shaded | all |
|---|---|---|---|---|---|
| master-critical 13021 (generation 380) | 0.571 (100%) | 0.508 (75%) | 0.494 (100%) | 0.617 (100%) | 0.548 (94%) |
| master-noise 13041 (generation 390) | 0.596 (100%) | 0.530 (83%) | 0.477 (67%) | 0.342 (42%) | 0.486 (73%) |

For scale only: stage 10b's five master runs (A0) validated at 0.484 to 0.557 on the same starts. One run each and the
compiled life's numbers: the test (§5) makes the comparison.

**What is left to settle before the other runs** (the owner's):
- **The ordered arm's setting:** 0.5 (operating at 0.30) as first written, or 1.0, which operates at 0.54, nearest the
  plan's "0.5".
- **The arm beyond the critical point:** with this layer the operating gain goes no higher than about 1.07 (setting 3.0),
  so a chaotic arm in the plan's sense cannot be made. Options: an over-driven layer (setting 6: at home it operates
  at 0.21 with most outputs pinned, beyond the critical point and frozen; to be calibrated in the four worlds first), the
  edge just past it (setting 3.0, 1.07), or no third layered arm.
- **The terms:** each run took about 77 minutes, so the other 18 (two a pod, 3.5 h deadlines) are about $14 expected and
  $17.64 at worst, and the test $1.68 at worst. The balance is $16.31.

## 10b. Amendment A2: the owner's settings for the other arms (2026-12-21; before their runs)

**The owner's word** on §10a's three questions: "proceed with your recommendations" (D119).

- **The ordered arm, master-ordered, at setting 1.0:** in the starting cell it operates at a median loop gain of 0.544
  (`docs/data/stage13/calibration.json`), nearest the plan's 0.5.
- **The arm beyond the critical point is over-driven, not chaotic:** `master-overdriven` (the plan's A3, renamed from
  `master-chaotic`, its seeds 13031 to 13035 unchanged) at setting 6.0. Its operating gain in the four worlds is recorded
  before its runs (`--part calibrate --settings 6.0`, `docs/data/stage13/calibration-more.json`).
- **Prediction 2 reads for this arm:** A3, over-driven, is below A0. C1 reads as written: A2 beats A0, A1 and A3.
- **The other runs go in two halves,** the balance not covering the whole at its worst. The first, before the
  over-driven layer's calibration is in: master-ordered 1 to 5, master-critical 2 to 5 and master-noise 2, on five pods,
  two runs each with 3.5 h deadlines (worst $9.80). The second: master-noise 3 to 5 and master-overdriven 1 to 5, on
  four pods (worst $7.84). Then the test.
- **The over-driven layer's calibration** (recorded before its runs, `docs/data/stage13/calibration-more.json`): at setting
  6.0 its operating loop gain has median 0.258 (quartiles 0.207 to 0.367): 0.21 at home, under flicker and under the
  spot, 0.48 when shaded, with 67% to 75% of its outputs pinned. Past the critical point and largely frozen, as intended.
  Disclosed: the calibration wrote its file under the last world's name, `shaded`, because the loop's world name hid the
  file's name in `calibrate_part`; the file was renamed by hand, its contents unchanged, and the bug fixed and tested.


## 11. Outcome (2026-12-21)

**Ran:** the pilot pair (`f97f89d`), the first half (`35527ae`) and the second half (`3c68828`) on pods: twenty runs,
the cells and search of each arm the same across those commits. The test on one pod at `4dae99c` (1 h 51 min); the data
`9d85932`; the reading here (`docs/data/stage13/test/summary.json`). Sitting still matched stage 10b's and stage 10e's
bit for bit.

**Each arm's median champion** (mean fitness; A0 is stage 10b's master on the same starts):

| arm | trained worlds | its five | held-back worlds | layer's loop gain in the runs' lives |
|---|---|---|---|---|
| A0, no layer (master 10153; held-back 10155) | 0.526 | 0.488 to 0.567 | 0.508 | |
| A1, ordered (setting 1.0) | 0.509 | 0.354 to 0.547 | 0.505 | 0.54 |
| A2, critical (setting 2.5) | 0.503 | 0.340 to 0.559 | 0.487 | 0.99 |
| A3, over-driven (setting 6.0) | 0.523 | 0.496 to 0.554 | 0.492 | 0.21 |
| A4, matched noise | 0.490 | 0.348 to 0.507 | 0.512 | |

**The criteria (trained worlds, median against median, paired by start):**
- **C1 fails.** A2 against A0: −0.023 [−0.039, −0.006], below it. A2 against A1: −0.005 [−0.011, +0.000], level. A2
  against A3: −0.019 [−0.033, −0.006], below it.
- **C2 fails.** A4 against A0: −0.037 [−0.055, −0.018], below it. A4 against A2: −0.014 [−0.027, −0.002], below it.
- **Each arm against A0:** A1 −0.017 [−0.034, −0.001]; A3 −0.003 [−0.019, +0.013], level.
- **In the held-back worlds:** A2 against A0 −0.021 [−0.034, −0.007]; A4 against A0 +0.005 [−0.007, +0.018], level;
  A4 against A2 +0.025 [+0.012, +0.039]; A1 level with A0; A3 −0.016.

**The readings** (starts 51 to 100):
- **The layers operated where they were set:** median loop gain 0.54, 0.99 and 0.21 in the champions' lives, as in the
  starting cell.
- **Few champions use their layer.** With the readout cut, most lose under 0.05. The exceptions are critical 13024
  (0.477 to 0.194), ordered 13013 (0.503 to 0.236) and over-driven 13031 and 13035 (about 0.10 each).
- **The swap, in the one critical champion that relies on its layer:** with matched noise in the layer's place, 13024
  scores 0.374. It keeps about two-thirds of what its layer is worth: (0.374 − 0.194) / (0.477 − 0.194) = 0.64. The other
  four critical champions' layers are worth almost nothing, so their swap says nothing.
- **A trade between worlds:** A1's, A2's and A4's median champions do better than A0's under flickering clouds (+0.133,
  +0.134, +0.116) and at home, and much worse when shaded (−0.22 each), where A0's lead came from. A3's median keeps
  A0's shaded coping (+0.010).

**Predictions:** 3 and 4 hold. **1, 2 and 5 fail:** A2 is 0.023 below A0, not within 0.02; A3 is level with A0, not
below it; one arm's median, A3's, uses its readout (0.107). Prediction 6 has no arm to read: none gains over A0 overall.

**Reading:**
1. **A critical layer does not help this cell,** and a layer at the critical point does no better than one ordered or
   over-driven. The layers did operate where set, so this is a test of a critical layer, not of a mislabelled one.
2. **Noise does not stand in for the layer across the arm:** matched noise is below both A0 and the critical layer in
   the worlds trained in. Where one critical champion relies on its layer, matched noise gives back about two-thirds of
   what the layer gives it. In that one cell, much of the layer's effect is what noise also gives.
3. **Adding the layer changes what the search finds more than how well it does:** three of the four arms' median
   champions trade the master's coping in the shaded world for better scores under flicker.

**Cost:** the pilot about $1.50, the eighteen runs about $14 from the pods' times, the test about $1.10.
