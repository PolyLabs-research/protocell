# Plan: stage 11 — both systems grown from nothing

**Written:** 2026-12-05, the first stage of the third chapter, on the owner's word (D107: "... then move on to grow both
systems from nothing"). Before anything is built or run. **A draft until the owner has seen it:** the arms, the budget
and the terms (§10) are his to agree; nothing here spends money without his word.

## 1. The question

When the seeker and the keeper start from random genomes together, in the world where both are needed, **does growing
together beat finished parts with connectors, and beat a master?** This is the thesis in its strong form (D85): "systems
that grow together in one network do better than finished parts with connectors, and better than a master".

## 2. What chapter 2 left open (D108 B.3)

Every arm of stage 10b started from the reference generalist, 8219: a swimmer that had 800 generations of its own
(chapter 1, no harm, no keeper), set in the wiring with its keeper silent and its links zero, then 400 generations with
the harm. The bolted wiring keeps that swimmer; the master copies it twice; grown together had to change it. So "grown
together" was grown onto a finished part, and the comparison favoured the wirings that keep finished parts.

## 3. The cells

Three wirings, as `protocell/keeper.py` has them, unchanged, each from a random genome:

| arm | mode | genes | what grows together |
|---|---|---|---|
| grown | k-grown | 231 | the seeker (16 wall + 8 core), the keeper (4 neurons sensing reserve and damage), and full links both ways |
| one | k-one | 271 | one network: a core of 12 with the body's senses into every neuron, no boundary |
| master | k-master | 301 | two swimmers on one wall and a 4-neuron master that senses the body and mixes their beats |

**Not here:** bolted and wire need a finished seeker; they are chapter 2's "parts first" arms and the comparison (§7).
Apart (no links) is not run: it is the generalist under the harm, which dies (D97, D102).

## 4. The search: the same budget as chapter 2's lineage

- **CMA-ES** as chapter 1's searches from nothing (stages 6 and 8): population 96, 8 training starts a generation shared
  between the worlds, a first step of 0.05 of each gene's range for every gene (stage 4c's revision R1, which stages 6
  and 8 kept), the mean starting at a random draw from the run's seed. Nothing is finished, so there are no per-part
  steps (stage 10b's steps variant does not apply).
- **1200 generations a run:** 8219's 800 plus stage 10b's 400, so each arm has the generations the parts-first lineage
  had in all.
- **The world, by generation:**
  - 1–100: stage 4b's path at home, no harm (the shading fades over 1–50, the gain tightens over 51–100): the path
    chapter 1 used to get off the still cell (stage 3b's amendment A1, D11; stage 4b's, D18), as stages 6 and 8 began;
  - 101–200: the four trained worlds at once, both harms rising in a straight line from nothing to full size (as stage
    10b eased them over 100 generations);
  - 201–1200: the four trained worlds under both harms at full size.
- **The champion:** the best on stage 10b's validation starts (seed 91, 12 a world, full harm) from generation 201 on.
  Champions as they stand at 400 and 800 are also kept (400 is stage 10b's own budget).
- **The engine:** the compiled life (`protocell/fast2.py`), as stage 10b's runs.
- **Seeds:** grown 11011–11015, one 11021–11025, master 11031–11035.

## 5. The pilot (not a result)

Replicate 1 of grown and of master (seeds 11011, 11031), to generation 400 on the same schedule. **A run works** if its
champion survives at least half of the validation starts in at least three of the four worlds (stage 8's pilot rule).
- Both work and nothing is amended: each carries on from its checkpoint to 1200 as replicate 1, the same bits as a run
  never stopped (the samples depend only on the seed and the generation).
- Either fails: I look at why before anything else runs, and any amendment goes to the owner first.

## 6. The test (built while the runs run)

- **Stage 10b's test** on every champion: seed 95, starts 51–150, the four trained worlds, the same bars. Its starts and
  luck are stage 10b's, so each comparison with a chapter 2 cell is paired by start.
- **The readings** of stage 10b's plan §16 (told a fixed state; links cut; senses held; a two-level switch; each seeker
  alone).
- **Stage 10e's held-back worlds** (seed 97), paired with stage 10e's cells.
- A wiring's median champion is the third of its five by mean fitness over the four trained worlds.

## 7. Criteria

- **S1, grown together beats parts with connectors:** grown-from-nothing's median champion beats bolted's (stage 10b),
  the difference of the mean over the four worlds, paired by start, its interval above 0.
- **S2, grown together beats a master:** grown-from-nothing's median beats master-from-nothing's.
- **The thesis in its strong form holds** if S1 and S2 both hold.
- **Reported beside them:** each from-nothing arm against its stage 10b twin (grown, one, master); one against grown from
  nothing; how many champions do the bar's job in all four worlds; integration (told any fixed state, or with the senses
  held at their means, the champions lose at least 0.1 on average, as stage 10d's H2).

## 8. Predictions (mine; written before anything is built or run)

1. **The pilot:** grown works by 400; master does not (it has two swimmers to find from nothing, 301 genes).
2. **S1 fails:** at the same budget, grown from nothing is below bolted. A search from nothing loses more than growing
   together gains (chapter 1 needed 800 generations for 63% of its runs to give a generalist, without the harm).
3. **S2 holds:** grown from nothing beats master from nothing. The master's lead in chapter 2 came from two finished
   swimmers it could specialise; from nothing it has neither.
4. **One is level with grown** from nothing (the interval spans 0).
5. **Grown and one from nothing are integrated** (§7's measure).
6. **When shaded, grown from nothing copes better than chapter 2's grown** (its median above 0.45, against 0.374): a
   swimmer grown with its keeper need not steer by its lit side alone (D103).

## 9. What it cannot show

- Whether another schedule (the harm from the first generation, a longer easing) would rank the arms differently.
- Anything about more than five runs an arm, or another search.
- Bolted and wire from nothing: they have no meaning without a finished part.

## 10. Where it runs, and what it costs (the owner's word before any launch)

At stage 10b's pace on cpu5c 16-vCPU pods at $0.56/h (400 generations: grown 26 minutes, one 25, master 49):
- **The pilot:** one pod, grown then master to 400, a 1.75 h deadline: about $0.75, worst $0.98.
- **The runs:** the pilot pair carried on (800 generations each) and thirteen fresh runs to 1200: grown about 80 minutes a
  run, one 75, master 150; about 24 pod-hours in all, about $13.50, on pods of one or two runs each with deadlines set
  per pod; the exact layout and worst case put to the owner with the pilot's outcome.
- **The test:** one pod, about $1.

**The owner's word on the pilot's terms** (2026-12-05; put to him: one cpu5c 16-vCPU pod at $0.56/h, a 1.75 h
deadline, worst $0.98, running grown then master from nothing to generation 400): "Go". The pilot launches from this
commit. The runs' terms go to him with the pilot's outcome.

## 6a. The test as built (2026-12-05; written while the pilot ran, before any run is read)

`experiments/stage11_test.py`; tested in `tests/test_stage11_test.py`. Parts `cells` (trained worlds, seed 95), `readings`
(stage 10b's, starts 51–100) and `held` (stage 10e's worlds, seed 97), one pool on a pod (`--part all`), and `read`.
Sitting still must equal stage 10b's and stage 10e's bit for bit. Chapter 2's median champions are found again by stage
10b's rule from its committed rows (in the trained worlds: bolted 10123, grown 10135, one 10143, master 10153; in the
held-back worlds by their mean there). The bootstrap's seed is 112 (fresh); 10,000 resamples, paired by start. A wiring
is integrated when, told any fixed state or with its senses held, its champions lose at least 0.1 on average (stage
10d's H2). Prediction 1 is read at the pilot.

## 5a. The pilot's outcome (2026-12-05; not a result)

**Ran:** grown and master from nothing to generation 400, one pod at `f0209e7` (grown 20 minutes, master 41; about $0.58
with staging); the data `7384be7`; `--phase pilot-read` (`docs/data/stage11/pilot/summary.json`).

**Neither run works by the rule** (at least half the validation starts surviving in at least three of four worlds):

| champion | home | flicker | the spot | shaded | all |
|---|---|---|---|---|---|
| grown 11011 (generation 320) | 0.105 (0%) | 0.233 (25%) | 0.414 (17%) | 0.444 (75%) | 0.299 (29%) |
| master 11031 (generation 330) | 0.088 (0%) | 0.305 (33%) | 0.403 (42%) | 0.426 (67%) | 0.305 (35%) |

**The training, by generation** (the best sample's fitness on its training starts):
- Both climbed on the path: grown 0.58 at 50, master 0.68.
- Both fell when the four worlds came in at 101, with no harm yet: grown 0.52 to 0.30, master 0.57 to 0.42.
- Both fell further as the harm came in: grown 0.22, master 0.34 at 200.
- After that, grown climbed slowly (0.42 at 400, its best surviving half its starts); the master drifted down (0.29).

**A look at how the champions die** (the reference simulator, the validation starts):
- Grown burns at home (92%) and starves under the spot (100%). The master starves at home (67%) and under flicker (67%).
- Chapter 2's grown 10135 survives every start at home and under the spot.
- At 400 generations, with the harm arriving at 101, the cells from nothing have learned neither to follow the light
  (what chapter 1 needed 400 to 800 generations for, without the harm) nor to keep out of harmful light.

**Prediction 1 fails:** I expected grown to work and the master not to; neither does.

**Per §5, nothing more runs until the owner has chosen** (D110).

## 11. Amendment A1: the lineage's schedule (2026-12-05; before it is built or run)

**The owner's word** on D110 C: "merge and continue". I read it as C.1, the option I recommended (D111).

- **The world, by generation:** 1–100 stage 4b's path at home, no harm (as before); **101–800 the four trained worlds
  with no harm**; 801–900 both harms rising in a straight line to full size; 901–1200 full harm. This is the world 8219's
  lineage had: 800 generations without harm (stages 8c and 8e), then stage 10b's easing and its 300 generations at full
  harm. **The champion** is chosen from generation 901 on, as stage 10b chose from its generation 101. No champion is
  kept at 400 or 800, since there is no harm before 801.
- **Everything else as §4:** the three wirings from random genomes, CMA-ES, population 96, first step 0.05, the seeds.
  So the one difference from chapter 2's arms is the thesis's: the keeper and the links are there and evolving from
  generation 1, where chapter 2 added them at generation 801.
- **The pilot as amended:** replicate 1 of grown and master (seeds 11011, 11031) run to 1200 as runs, and read by §5's
  rule on their champions. If both work, the other thirteen launch on the owner's word on their terms. The pilot as
  first run (`docs/data/stage11/pilot/`, the harm from generation 101) is kept as data and set aside; nothing carries on
  from it.
- **Prediction A1 (mine):** both work by the rule at 1200. Predictions 2 to 6 (§8) stand for the runs.
- **Terms** (put to the owner with D110 C.1: about $2.10, worst about $2.80): two cpu5c 16-vCPU pods at $0.56/h, grown
  with a 2 h deadline ($1.12) and master with 3 h ($1.68), worst $2.80.

### 11a. The amended pilot's outcome (2026-12-05; not a result)

**Ran:** replicate 1 of grown and master to 1200 on the lineage's schedule, two pods at `2609449` (82 and 152 minutes,
$2.31 with staging); the data `e9f0c88`; `--phase pilot2-read` (`docs/data/stage11/run/pilot-summary.json`).

**Both work by §5's rule, in all four worlds** (compiled validation, 12 starts a world, full harm):

| champion | home | flicker | the spot | shaded | all |
|---|---|---|---|---|---|
| grown 11011 (generation 1020) | 0.571 (100%) | 0.451 (75%) | 0.496 (100%) | 0.448 (75%) | 0.491 (88%) |
| master 11031 (generation 1200) | 0.568 (100%) | 0.474 (67%) | 0.488 (92%) | 0.568 (100%) | 0.525 (90%) |

- **The training:** both climbed through the 700 generations without harm (best sample 0.62 and 0.60 by 800), dipped
  as the harm came in (grown 0.53, master 0.46 at 901), and climbed back (0.54 and 0.58 at 1200). The master's champion
  is from the last generation, so it was still improving.
- **Prediction A1 holds.**
- These are the runs' replicate 1 and stand as such. The test (§6) reads them with the other thirteen.

**The other thirteen** launch on the owner's word on their terms: nine cpu5c 16-vCPU pods at $0.56/h; the four masters one
a pod with 3.25 h deadlines; grown 2+3 and 4+5 two a pod with 3.25 h; one 1+2 and 3+4 two a pod with 3.5 h, and one 5
alone with 2 h. Worst $15.96; expected about $13.50 at the pilot's pace. Then the test on one pod (about $0.70, worst
$1.12).

**The owner's word on §11a's terms** (2026-12-05; put to him: the other thirteen runs on nine cpu5c 16-vCPU pods at
$0.56/h, worst $15.96, expected about $13.50; then the test on one pod, worst $1.12): "Yes launch". The thirteen launch
from this commit.

## 12. Outcome (2026-12-05)

**Ran:** fifteen runs from nothing on the lineage's schedule (the pilot pair at `2609449`, the other thirteen at `7d778cb`,
the same code; $2.31 and about $11.40), and the test on one pod at `ed6aca8` (about an hour, $0.60); the data `e9f0c88`,
`ed6aca8`, `98a77d0`; the reading here (`docs/data/stage11/test/summary.json`). Sitting still matched stage 10b's and
stage 10e's bit for bit, and the readings' whole lives the cells'.

**Each wiring's five champions in the trained worlds** (mean fitness over the four; mean survival):

| wiring from nothing | its five, worst to best | median champion |
|---|---|---|
| grown | 0.148 (0%), 0.302 (34%), 0.357 (45%), 0.453 (73%), 0.488 (81%) | grown 11013: home 0.261, flicker 0.336, spot 0.466, shaded 0.364 |
| one | 0.147 (0%), 0.307 (35%), 0.430 (63%), 0.456 (76%), 0.472 (72%) | one 11024: 0.449, 0.431, 0.470, 0.372 |
| master | 0.368 (43%), 0.428 (58%), 0.487 (76%), 0.507 (84%), 0.530 (89%) | master 11033: 0.489, 0.440, 0.482, 0.536 |

Chapter 2's medians (from the finished swimmer), on the same starts: bolted 0.502, grown 0.507, one 0.467, master 0.526.

**The criteria (trained worlds; the difference of the mean over the four, median against median, paired by start):**
- **S1 fails:** grown from nothing against bolted −0.145 [−0.161, −0.130].
- **S2 fails, the other way:** **the master from nothing beats grown from nothing,** +0.130 [+0.110, +0.150].
- **The thesis in its strong form does not hold.**

**Reported beside them:**
- **One from nothing beats grown from nothing,** +0.074 [+0.058, +0.089]. The master from nothing beats one, +0.057.
- **Against their chapter 2 twins:** grown −0.151 [−0.166, −0.135], one −0.036, master −0.040. **The master from nothing
  is level with chapter 2's bolted cell** (−0.016 [−0.034, +0.002]) and below chapter 2's master.
- **Doing the bar's job in all four worlds:** none, in any wiring.
- **Runs that give a cell surviving most of its starts** (mean survival at least 0.5): grown 2 of 5, one 3 of 5, master
  4 of 5. One run each of grown and one gives a cell that dies everywhere.
- **Integrated, all three** (told any fixed state, or with the senses held, they lose 0.10 to 0.25 on average).
- **What the seekers became:** grown's seeker alone, without harm, scores 0.15 to 0.35 and one's 0.15 to 0.47: neither is
  a complete swimmer apart from the rest. **In every master, one swimmer alone is a complete swimmer (0.44 to 0.60; corrected 2026-12-06, D114) and the
  other is not (0.08 to 0.11):** it grows one swimmer and a partner that only modifies it.

**In the held-back worlds** (stage 10e's starts): the same order. Grown from nothing 0.338, one 0.419, master 0.425 at
the medians; grown against bolted −0.164, against the master −0.087; every from-nothing arm below its chapter 2 twin
(−0.18, −0.06, −0.08).

**Predictions:** 2 and 5 hold; **1, 3, 4 and 6 fail** (1 at the first pilot: neither worked; 3: the master beats grown;
4: one beats grown; 6: grown when shaded 0.364, not above 0.45). Prediction A1 (the amended pilot) held.

**Reading:**
1. **Growing both systems together from nothing did not beat building the parts first.** At the same budget and in the
   same world, every wiring grown from nothing scores below the same wiring grown onto a finished swimmer. Grown
   together falls furthest.
2. **The search, more than the wiring, decides the result.** Grown and one from nothing fail outright in one run in
   five and give a good cell in two or three. The master gives a working cell in four of five.
3. **The master grown from nothing builds its own parts first.** One swimmer becomes complete and the other a modifier
   of it. That is close to what "bolted on" does by hand, and it does about as well as bolted.
