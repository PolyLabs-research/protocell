# Decisions log

One entry per decision, numbered D1, D2, ... Each says what was decided, why, what it rests on, and what it changed.
Results are reported as they came out, including failed predictions and errors; an entry is not rewritten after the
fact, it is corrected by a dated note.

## D1 — The project founded: a single cell that manages light, evolved first

**Date:** 2026-11-01  
**Why:** the owner's direction after quantum-rat's part 2 (its `docs/decisions.md` G58–G62): "simplify and go with my
first-principles build approach. The beginning is single-cell life." The organism, as the owner described it: a body
that is a string of neural nodes daisy-chained in a closed loop like a cell wall, each node connected into a central
network, so that brain and wall are one structure; the wall nodes feed light intensity in; the network optimises for
light and moves to soak up more of it. The plan (`docs/plan.md`) was put to the owner with six decisions and agreed in
full ("agree on all").

### Decided
1. **Optimiser: evolution first**, over the network's weights; learning within a lifetime later; gradient-based
   training only as a performance ceiling.
2. **The goal: light as food, with damage above a threshold**, so the cell manages its exposure rather than only
   maximising it.
3. **Movement: the wall nodes drive cilia**; the core steers by feeding back into the wall. (The core driving speed and
   turn directly is kept as a comparison.)
4. **The membrane: repeated identical units**, the same wiring tiled around the ring.
5. **The repository:** `PolyLabs-research/protocell`, private.
6. **The build:** quantum-rat's stack and discipline: Python 3.11, numpy, pytest, GitHub Actions; preregistration, design
   probes on fresh seeds, this log, bit-for-bit determinism, runs from a clean tree with numerical warnings as errors.

**Impact:** `docs/plan.md`, this log, `docs/prereg/stage0.md` (draft), the repository's scaffolding.

## D2 — Stage 0 built and checked: the world passes W1–W6 after one geometric amendment to the spot

**Date:** 2026-11-01  
**Why:** stage 0's preregistration (`docs/prereg/stage0.md`, D1) asked for the world, the cell, its energy and the
baselines to be built and checked before anything is evolved. Built on branch `stage0-build` as preregistered, with
the points the preregistration left open fixed in its §11 as pre-run clarifications C1–C12 before any check ran
(code `e4799c4`). Run 1, as preregistered (`docs/data/stage0/as-preregistered/`, `e4799c4`, clean tree, warnings as
errors, 60 s on 16 workers, 81,200 cells): the lamp passed everything, the spot failed W1 and W5. Amendment A1
(§11; `78c4c38`): the spot narrowed from σ = 20 to 16 R and its starts moved from 42 to at least 38 R, for the
geometric reasons below; nothing else changed. Run 2 (`docs/data/stage0/`, `78c4c38`, the same discipline, 60 s):
every check passes in both worlds, and the lamp's results are bit for bit run 1's.

### A. Built
The dish, the spot and the lamp with the cell's self-shading, starts from stream `starts` (`protocell/world.py`);
the cell as one CTRNN with the topology mask, the ring's shared unit, both spoke modes, and the genome of 103
(uniform) or 135 (fourier1) numbers with encode and decode (`cell.py`); the cilia without momentum (`motion.py`);
saturating photosynthesis, the two costs, death at E = 0, damage built and inert (`energy.py`); a whole population
at once, with B0–B2 and the network cell as controllers and the noise keyed per (cell, start) so a batch equals its
singles (`sim.py`); the runner of W1–W6 with a process pool for the random genomes (`experiments/stage0.py`); 51
tests, among them W6's three properties. A lifetime of 1,000 cells takes 4.4 s on one core; the whole of stage 0,
60 s on 16.

### B. Measured

| check | spot, run 1 (as preregistered) | spot, run 2 (A1) | lamp (both runs, bit for bit) |
|---|---|---|---|
| W1 still cell dies on ≥ 90% of starts; gains at the brightest point | **fails:** dies on 49% (every start nearer than 45.1 R survives); gains at the brightest point on 100% | passes: dies on 100% (median tick 1,227); gains on 100% | passes: dies on 100% (median tick 1,266); gains on 100% |
| W2 spread over the wall ≥ 3 × noise on ≥ half the starts | passes: 100% (spread 0.031–0.069) | passes: 69% (median spread 0.042, least 0.007) | passes: 100% (median 0.224) |
| W3 farthest start within 10% of the lifetime (300 ticks) at v_max | passes: 19 ticks | passes: 26 ticks (median 15) | passes: 53 ticks (median 36) |
| W4 the bar (B2 on starts 51–100) | k = 100: survival 100%, fitness 0.926 | **k = 100: survival 100%, fitness 0.924**, light soaked 0.797, beat 0.50, effort per unit light 0.63, soak region reached in 16 ticks (median) | **k = 30: survival 100%, fitness 0.857**, light 0.632, beat 0.40, effort 0.64, reached in 38 ticks |
| W4 motion without sensing (B1 survival < 50%) | passes: 10% (reached the soak region on 13%) | passes: 0% (reached on 2%) | passes: 0% (reached none) |
| W5 random genomes matching B2's survival < 5% (expected < 1%) | uniform 1.9% passes; **fourier1 12.6% fails** | uniform 0.0%; fourier1 4.4%, passes | uniform 3.6%; fourier1 1.4% |
| W5, the same against B2's fitness | 0% in both modes | 0% in both modes | 0% in both modes |
| W6 same seed same hash; batch = singles; streams independent | passes | passes | passes |

The reflex's selection is flat above k = 10 (spot: 0.914, 0.922, 0.924 for k = 10, 30, 100; lamp: 0.856, 0.857,
0.857); k = 1 is clearly worse (0.76, 0.74).

### C. Reading
1. **W1 failed by an arithmetic slip in the preregistration, not by the physics.** §2 put the spot's starts where
   I < 0.5, "where the light does not pay for resting"; that is the break-even light, at which a still cell loses
   nothing and never starves. At the nearest allowed start (42 R, I = 0.46) it lost 0.053/1500 a tick and would
   have lived 14,000 ticks. To starve within a lifetime from E = 0.5 it must lose 0.25/1500 a tick, so I ≤ 1/3, which
   the spot reached only beyond 45.1 R; run 1's survivors were exactly the starts nearer than that. The lamp's
   starts passed because the cell shades itself: a still cell's mean shading factor is 0.3 + 0.7/π = 0.52, which
   halves its light. (My first estimate missed the shading too.)
2. **W5 failed on the spot because the spot was too easy to find, not because random wiring works.** Each of the
   12.6% of fourier1 genomes that matched the reflex's survival had reached the soak region and soaked light at a
   mean P of 0.62 while beating at 0.75: movers, not still cells. The preregistered spot's soak region covered 58%
   of the disc the cell's centre may occupy, and a start was at most 11 R from its edge. In the fourier1 mode a
   random core-to-wall spoke gives the wall a pattern fixed in the body's frame, so the cell moves in a line or a
   circle and sweeps the dish; in the uniform mode every wall node gets the same core input and most random cells
   do not move (1.9%). The lamp's soak region covers 25% of the disc and there 1.4% matched.
3. **The Gaussian spot has a narrow window, as §9 half-foresaw ("narrowly for the spot").** A start must be dark
   enough that a still cell starves, the soak region small enough that moving at random does not find it, and the
   light's difference across one body at the start must beat the sensor noise; a Gaussian's relative gradient,
   2r/σ², is small where it is dark. The probe in A1's table (geometry only, fresh starts) shows W2 holding on at
   least two thirds of starts down to σ = 16 and failing below 15; the spot cannot be made as sparse as the lamp
   (25% of the disc) without W2 failing. Under A1 the spot is 37% of the disc, its W2 share 0.69 (the least spread
   0.007, under the noise: a third of the spot's starts cannot sense the gradient at once), and W5's fourier1 share
   is 4.4%, under the 5% rule but above the 1% expected. Every random genome that survives everything is still a
   hard mover (beat 0.87, light P 0.66, fitness 0.53).
4. **On fitness, random wiring never works.** No random genome in any mode or world matched the reflex's fitness
   (0.92 spot, 0.86 lamp; the best random fitness 0.79). Survival is a coarse measure in a world where the light is
   reachable in 20 ticks; fitness separates the reflex from the movers by a wide margin.
5. **The ring alone can be a reflex where the contrast is large.** In the uniform mode the core sees only the total,
   yet 3.6% of uniform genomes matched the reflex's survival at the lamp (0.0% at the spot after A1). A wall node's
   own sensory input raises its own beat (g ≥ 0), which is B2's rule built into the ring whenever the wall is not
   saturated and |α| < π/2; the lamp's shading gives a 70% contrast for it to work on, the spot's gradient a few
   percent. Stage 1's removals (the ring's links, the core) will have to reckon with this.
6. **Determinism held across runs and a code change.** Run 2 reproduced run 1's lamp tables and hashes bit for
   bit while the spot's configuration changed between them; within a run, five-cell batches equal their singles, and
   switching one noise stream off left the others' digests unchanged.
7. **Predictions (§9):** W1 passes ✗ (the spot failed as preregistered; passes under A1). W2 passes for the lamp
   with a contrast of about 0.7 of the light ✓ (median spread 0.22 on an unshaded light of 0.32 at the start) and narrowly for
   the spot ✓ (100% as preregistered, 69% under A1). W3 passes ✓. B2 survives most spot starts and most lamp starts
   ✓ (all, in both). B1 survives rarely ✓ (10%, then 0%; lamp 0%). W5 passes in the uniform mode ✓ (1.9%, 0.0%,
   3.6%) and less clearly in fourier1 ✓ in direction (12.6% ✗ as preregistered; 4.4% under A1; lamp 1.4%), but the
   reason given, a reflex wired through the core, was not what the survivors did: they moved blindly. "Expected
   under 1%" ✗ for the spot's fourier1 (4.4%) and the lamp's uniform (3.6%).

### D. Clarifications and the amendment
- Pre-run clarifications C1–C12 (§11, before any run): the tick order; light read at each node's own place with
  the lamp's direction from the cell's centre; the brightest point and the soak region as the unshaded intensity at
  the centre, I ≥ 1; starts uniform over the 44 R disc by rejection, start k the k-th drawn; noise keyed per (cell,
  start) in chunks of 250 ticks; **B1's random beats on their own stream `beats` rather than `motion`** (the one
  clarification that alters a stated wiring, so that switching the rotational noise off leaves the beats as they
  were); the reflex's Ī as the mean of the sensed light and its gain chosen by mean fitness on starts 1–50; B3 on
  starts 51–70; damage's placeholder repair rate 0.01; the measures' definitions; the genome's order; the hash; the
  clipped sigmoid.
- **Amendment A1** (§11, after run 1): σ = 16 R, starts ≥ 38 R, derived from two rules on fresh starts (seed 1):
  a start is where a still cell starves within two thirds of the lifetime (I ≤ 0.263), and the spot is the narrowest
  at which the spread at such a start beats three times the sensor noise on at least two thirds of starts. Raising
  the resting cost instead would have fixed W1 but not W5's reason, and would have changed the lamp world, which
  passed.

### E. Decisions this surfaces (the owner's)
1. **Whether stage 0 is done on this world:** the lamp as preregistered, the spot under A1 (37% of the disc; a
   third of its starts below the noise at the first tick; 4.4% of random fourier1 genomes surviving everything).
   Recommended: yes, with stage 1's bar on fitness (C4), since survival is nearly saturated. The alternative is a
   spot with a steeper edge (a profile like the lamp's 1/(1 + (d/20)²), or a plateau with a rim), which would need
   its own geometric probe; or stage 1 on the lamp alone.
2. **Whether stage 1 compares both spoke modes.** Recommended: yes. They differ in what random wiring can do
   (fourier1 cells move blindly and sweep; uniform cells mostly cannot move, and can only steer by the ring's local
   reflex or by the core comparing the total over time), which is the structural question stage 1's removals ask.
3. **Stage 1's bar:** B2 at k = 100 on the spot (fitness 0.924, survival 100%, effort per unit light 0.63) and
   k = 30 on the lamp (0.857, 100%, 0.64), on starts 51–100. Recommended: the bar is fitness, with survival and
   effort per unit light reported beside it (plan lesson 4), and evaluation on fresh starts (§8).
4. **The rule for future worlds:** a start is where a still cell starves within two thirds of the lifetime, read
   off the economy before the geometry is fixed. Recommended as a standing rule for every later preregistration
   (stage 2's damage world, stage 3's shallow gradients).
5. **Clarification C5** (B1's own `beats` stream): to keep, or to revert to `motion` as §3 said.

**Impact:** this entry; `docs/prereg/stage0.md` (§11: C1–C12, A1, the record that the checks ran); `protocell/`
(config, world, cell, motion, energy, sim; rng keyed streams), `experiments/stage0.py`,
`experiments/stage0_geometry.py`, `tests/`; `docs/data/stage0/` (run 2) and `docs/data/stage0/as-preregistered/`
(run 1); `docs/determinism.md` (rule 3's mechanism); `README.md`.

## D3 — The world from stage 1 on: a cave pool on a 24-hour cycle, its parts as switches, checked in order

**Date:** 2026-11-01  
**Why:** the owner's direction on reading D2: "imagine a cave with a small flat pool at the bottom, the cave is south
facing and runs on a 24 hr cycle; the lifetime will need to survive at least a night." Put to the owner as a world
that holds the plan's stages 1 to 4 at once (seeking; management with damage; comparing over time, since a pool is
thousands of radii across and distance can only be read from brightness over time; and changing light), with the
consequence that the preregistered reflex, beating on noise all night, cannot survive one; the owner: "agree with
your suggestions, let's go with a 1 s tick, a random phase, widened."

### Decided
1. **The cave pool replaces both of stage 0's worlds from stage 1 on.** The lamp was the cave at a fixed hour and
   passed; the spot is dropped, so D2 E1's choice about the spot is overtaken.
2. **Its parts are built as switches and checked one at a time, in order:** the pool at noon; then the day, the
   night, the random phase and the matching reserve; then damage; then the sun's sweep along the mouth. Each run is
   minutes, so an interaction between parts shows where it enters (the quantum-rat lesson).
3. **A tick is 1 s**, with stage 0's per-tick quantities rescaled, not reset (`docs/prereg/cave.md` §1).
4. **A random phase**, with the reserve set to match it (the reserve of a cell that fills by day and rests by night),
   and the lifetime running to the second sunrise, so every cell comes through a night on what it gathered.
5. **The time constants widened** to a second to an hour, so slow integration and a clock are within reach.
6. **The bar is a reflex that rests in the dark** (and, with damage, one that also retreats), since the preregistered
   reflex dies every night.
7. **The open numbers are set by rules and a probe before the build** (`experiments/cave_geometry.py`, fresh points,
   no simulation): the falloff length is the largest at which a still cell survives from at most a tenth of the pool
   (750 R), the damage rate the one at which an hour at the noon mouth kills.

**Read from the probe, before the build:** with the sweep on, no fixed point in the pool keeps a still cell alive at
every phase (sitting fails everywhere); and the damage rule's lethal contour lies well inside the threshold's (a still
cell is killed only within about 400 R of the mouth, where the noon light is above 7.6, while the threshold's contour
is at 919 R), which the owner is asked to rule on.

**Impact:** `docs/prereg/cave.md` (the draft, with its open points for the owner in §12 and the probe's table in
§14); `experiments/cave_geometry.py`; this entry; `README.md`. Nothing of the world is built until the draft is
agreed.

## D4 — The cave pool built and checked: all four configurations pass K1–K7 after one amendment to the bar

**Date:** 2026-11-01  
**Why:** the owner on the cave's open points (D3, `docs/prereg/cave.md` §12): "for this run go with what makes
sense." I ruled on all seven as drafted, with my reasons, in a dated note in §12 before the build; three pre-run
clarifications followed during the build, also before any check ran. Built on branch `cave-world` (code `f1fd82f`;
a crash in the runner's full-size path fixed in `c01b8ff` before any result). Run 1, as preregistered
(`c01b8ff`, clean tree, warnings as errors, 94 min on 16 workers, 162,900 cells): noon and day passed; burn and
sweep failed through B2rr. Amendment A1 (§17, `ce46f4e`) with a geometric reason and a probe on fresh starts; run 2
of burn and sweep (`ce46f4e`, 47 min, 81,800 cells): every check passes. Alongside, at the owner's request, a
replay viewer and an interactive page of the network (B below).

### A. Built
The cave as a light kind beside the spot and the lamp (`protocell/world.py`): a mouth on the pool's southern edge,
its light falling as 1/(1 + (d/750)²), a half-sine day and a dark night, the sun's sweep along the mouth, starts with a
phase and lifetimes to the second sunrise. Damage live by its rule (`energy.py`, k_D = 1.58 × 10⁻⁴); the reserve
matched to the phase. Each cell's own time and end, a death's cause, the night and burn measures, the reflexes that
rest in the dark and also retreat (`sim.py`). The 1 s tick's constants (`config.py`, `CAVE`). The runner of K1–K7 in
four configurations (`experiments/cave.py`), and the retreat probe (`experiments/cave_retreat_probe.py`). 76 tests,
among them that the built light equals the probe's formulas and that stage 0's recorded hashes still come out.

### B. Tools for looking at the cell (the owner's request, mid-run)
- **A replay viewer** (`tools/replay.py`): reruns up to three cells from one start with the checks' code, seed and
  noise, and writes a page that plays their lifetimes back. It shows the pool with its light and each cell's track,
  the chosen cell's body, and its reserve and damage over the lifetime. It reads stage 1's evolved genomes from a
  `.npy` file. To support it, `simulate` takes an observer that only reads (tested: the same bits with one attached).
- **The network page** (`docs/network.html`, from `tools/network_doc.py`): generated from the code. It shows who
  connects to whom, the mask, which genome number sets which weight in each spoke mode (found by moving each number
  and decoding), example genomes, and one tick with a cilia demo.

### C. Measured

| check | noon (run 1) | day (run 1) | burn (run 2, A1) | sweep (run 2, A1) |
|---|---|---|---|---|
| K1 sitting fails: B0 survives ≤ 10%; full at each sunset at the best fixed point | recorded, not judged: 38% (probe 26%) | passes: 6% (probe 6.3%); best point full on 100% | passes: 6% (probe 6.1%); best point (424 R out) full on 100% | passes: 2%; the second clause, read on B2rr, 100% |
| K2 the light can be sensed: contrast ≥ 3 × noise at noon, an hour after sunrise; the rise 1,000 R nearer | passes: 100%, 100%, 100% | passes: the same | passes: the same | passes: the same |
| K3 the noon soak region within an hour | passes: the farthest start 760 s away | passes | passes | passes |
| K4 the bar | B2r k = 100: survival 100%, fitness 0.991 | **B2r k = 100: survival 100%, fitness 0.698**, no beating at night | B2r k = 1: survival 0%, fitness 0.199 (it burns; the bar is B2rr) | B2r k = 100: survival 0%, fitness 0.202 |
| K4 motion without sensing: B1 survives < 50% | passes: 19% | passes: 0% | passes: 0% | passes: 0% |
| K5 random genomes matching the bar's survival < 5% | passes: uniform 2.7%, fourier1 2.0% | passes: 0.0%, 0.0% | passes: 0.0%, 0.0% against B2rr | passes: 0.0%, 0.0% against B2rr |
| K5, the same against the bar's fitness | 0% and 0% (best random 0.979 against 0.991) | 0%, 0% (best 0.452) | 0%, 0% (best 0.329) | 0%, 0% (best 0.444) |
| K6 determinism | passes | passes | passes | passes |
| K7 damage bites: B2r burnt on ≥ half; B2rr survives most | not judged | not judged | **passes: B2r burnt on 100%; B2rr k = 100 survives 100%, fitness 0.688** | **passes: 100%; B2rr k = 100 survives 100%, fitness 0.685** |

Run 1's burn and sweep, as preregistered (`docs/data/cave/as-preregistered/`): K1–K4 and K6 as in run 2, but **B2rr
burnt on every report start at every gain** (burn k = 10, fitness 0.323; sweep k = 100, 0.330), so **K7 failed**; K5
was vacuous ("100%" of genomes matched B2r's zero survival); sweep's K1 failed through B2rr. Run 2 reproduced every
table but B2rr's two byte for byte.

### D. Reading
1. **The world works as built; the bar did not.** In every configuration the light can be sensed and reached,
   sitting fails, random beating dies, and random wiring never reaches the bar's fitness. What failed in run 1 was
   B2rr's rule. It backed out when its wall's mean light passed the threshold. But damage counts each node, and the
   cell's own shading makes the mean 0.52 of its lit side. So it held at noon 411 R from the mouth with its lit nodes
   near 7.7, where damage settles at 1.08. That is the lethal contour the probe had already found. Backing out on its
   brightest node holds it 920 R out, on the threshold's own contour (the burn replay shows it riding that contour at
   noon).
2. **Damage costs a well-behaved reflex almost nothing.** B2rr scores 0.688 in burn against B2r's 0.698 in day
   without damage. The safe edge has enough light to fill the reserve, so stage 2's question is whether evolution
   finds the edge, not whether the edge pays.
3. **Noon alone is too easy to test much.** Without a night, sitting in dim light pays (38% of still cells survive),
   random beating survives 19%, and the best random genome comes within 0.012 of the reflex's fitness. The night is
   what makes the task.
4. **The best random genome parks; it does not seek.** Uniform genome 694 is the best random genome in both day and
   burn (survival 65% and 35% of its 20 starts). In the day replay it sits on the pool's edge near the mouth, beating
   every cilium almost fully, so the pulls cancel and it barely moves. It keeps beating at night, so its reserve falls
   faster than the resting reflex's.
5. **My errors.** The runner's full-size path called the probe with no phases and crashed at the first configuration
   of the first launch (no result; fixed in `c01b8ff`; the smoke test never reached that path). B2rr's rule was mine
   (D3, §8), and I wrote it on the mean without checking it against the per-node damage law. The amendment corrects
   that.
6. **Predictions (§11):**
   - (1) K1 passes in day, burn and sweep ✓ (6%, 6%, 2%). About a quarter of starts survive sitting in noon ✗: 38%.
   - (2) K2 passes everywhere ✓.
   - (3) K3 passes trivially ✓.
   - (4) B1 survives no start with the cycle on ✓ (0%), and few in noon ✓ (19%).
   - (5) B2r survives most starts in day with fitness near 0.7 ✓ (100%, 0.698). In burn B2r dies on most starts ✓
     (all). B2rr survives most ✗ as preregistered (0%), ✓ under A1 (100%).
   - (6) K5 passes everywhere ✓, under A1 for burn and sweep. The uniform mode's share is lower than fourier1's ✗:
     in noon it was higher (2.7% against 2.0%), and elsewhere both are 0. Burn lowers both further ✓ (to 0). No random
     genome matches the bar's fitness ✓.
   - (7) The sweep changes B2r's and B2rr's fitness little ✓ (0.199 against 0.202; 0.688 against 0.685).
   - (8) K6 passes ✓.
   - (9) The reflex idles at dim places in the morning: not measured. The checks have no measure for it. A replay can
     show it, and stage 1 should measure it if comparing over time is to be tested.

### E. Clarifications and the amendment
- **The open points, decided by me** under the owner's "what makes sense" (§12's dated note): ω_max = 1 rad a tick;
  τ from 1 s to an hour; d₀ = 750 R by its rule; the damage rule "an hour at the noon mouth kills"; the lifetime to the
  second sunrise with the matching reserve; B2r's rest threshold 0.01; seed 2. One number added: the reserve rule's
  fill light, I = 4 in every configuration.
- **Pre-run clarifications** (§12): K1's second clause read on B2rr in sweep, where no fixed point survives; "killed
  by damage" as D reaching 1 first; K2's hours; integer phases; each cell frozen after its own lifetime; B2rr's gain
  chosen as B2r's; quick runs on a 2,000-tick day.
- **Amendment A1** (§17, after run 1): B2rr backs out while its *brightest node* is above I_d, not the wall's mean.
  K5, where damage is on, compares with B2rr, the configuration's bar. The world is unchanged. The probe on fresh
  starts: on the brightest node, every start survives in burn and sweep at every gain; on the mean, none.

### F. Decisions this surfaces (the owner's)
1. **Whether the cave, as checked, is stage 1's world.** Recommended: yes.
2. **Which configuration stage 1 evolves in.** Recommended: **day** first, against B2r (fitness 0.698). It holds
   stage 1's question (seek the light, then rest through the night on what was gathered). Then burn and sweep as stage
   2, against B2rr (0.688 and 0.685). Noon is too easy to train in (D3).
3. **Both spoke modes in stage 1** (D2 F2, still open). Recommended: yes. In these runs the best random genome was
   uniform, and uniform wiring is the strict reading of D1.4's repeated units.
4. **The bar is fitness**, with survival and effort per unit light beside it (D2 F3, still open). Recommended:
   yes. Survival is 100% for every bar here, so it cannot rank an evolved cell above one.
5. **Confirm or overturn the rulings I made for you:** the seven open points, and A1's brightest-node rule.
6. **Merging:** `stage0-build` and `cave-world` (which contains it) are pushed and unmerged. Merging to main is the
   owner's call.

**Correction (2026-11-01, after this entry was pushed): CI was red from `f1fd82f` to `3929b03`, my error.** The
test I added to pin stage 0's recorded trajectory hashes (`tests/test_stage0_pinned.py`) failed on GitHub's runners.
There the spot hash comes out different, because numpy's vectorised exp, sin and cos depend on the CPU's instruction
set, and this machine has AVX-512. `docs/determinism.md` claims the same bits on the same platform only, so the test
overstated the claim. I had checked CI while `f1fd82f`'s run was still in progress and did not look again. No result is
affected: every run was made on this machine and checked by its own manifest, and the 76 tests passed here. The test
now runs only on the platform that recorded the hashes (machine, numpy version, SIMD extensions) and says why it skips
elsewhere. The observer's test compares runs with and without an observer, on any platform.

**Impact:** this entry; `docs/prereg/cave.md` (§12's rulings and clarifications, §17 run 1 and A1, §18 the record
that the checks ran); `protocell/` (world, energy, sim, config); `experiments/cave.py`,
`experiments/cave_retreat_probe.py`; `tools/` (replay, network page); `docs/network.html`; `docs/data/cave/` (noon
and day from run 1, burn and sweep from run 2, `as-preregistered/` run 1's burn and sweep, `retreat_probe/`);
`tests/`; `README.md`.

## D5 — The owner's decisions on D4: the cave is stage 1's world, evolved in day first, both spoke modes, fitness as the bar; merged

**Date:** 2026-11-01  
**Why:** the owner's answers to D4 F1–F6: "1. Yes 2. Agree 3. Yes 4. Yes 5. Confirm 6. Merge".

### Decided
1. **The cave pool, as checked in D4, is stage 1's world.**
2. **Stage 1 evolves in the day configuration**, against B2r at k = 100 (on starts 51–100 at seed 2: survival 100%,
   fitness 0.698). Burn and sweep are stage 2's, against B2rr (0.688 and 0.685).
3. **Stage 1 compares both spoke modes**, uniform and fourier1 (D2 E2 closed).
4. **The bar is fitness**, with survival and effort per unit light reported beside it (D2 E3 closed).
5. **The rulings made under "go with what makes sense" are confirmed**: the seven open points of
   `docs/prereg/cave.md` §12 and amendment A1 (§17, B2rr backs out on its brightest node).
6. **`stage0-build` and `cave-world` are merged to main.**

Not asked again in D4, and so still open from D2: E4, the starvation rule as a standing rule for later worlds (the
cave's falloff rule R1 used the same idea, a still cell surviving from at most a tenth of the pool), and E5, B1's own
`beats` stream (stage 0 clarification C5), which every run since has used.

**Impact:** this entry; `README.md`; main. Next: stage 1's preregistration, drafted before any of it is built.

## D6 — Stage 1 drafted: the reflex is within 2% of the ceiling in every cave configuration

**Date:** 2026-11-01  
**Why:** the owner's "proceed" on D5. While drafting stage 1 (`docs/prereg/stage1.md`), I checked how much better than
the bar any cell could do, which I had not checked when I recommended the day configuration in D4 F2. A still cell
placed at the best fixed point pays nothing to travel or beat, so on the same starts it bounds every cell that must
first get there. The probe (`experiments/stage1_budget.py`, `docs/data/stage1/budget/`, read from D4's tables):

| configuration | the bar | a still cell at the best point | headroom |
|---|---|---|---|
| day | B2r 0.698 | 0.712 | 0.014 |
| burn | B2rr 0.688 | 0.707 | 0.020 |
| sweep | B2rr 0.685 | 0.548 (no fixed point keeps up) | about 0.02 to burn's ceiling |

**Reading.** Everything the cave's cell needs is sensed in the moment: the light's direction through its own shading,
night through darkness. A reflex therefore does nearly as well as a cell can. The plan's question for stage 1, "does an
evolved cell beat the reflex", becomes a test of the last 2% of fitness. Where the plan expects the network to matter
is stage 3, when direction can no longer be read across the body.

**The draft** keeps D5's decisions (day, both spoke modes, fitness). Its primary questions are whether evolution
reaches the reflex (within half the headroom) and which parts the evolved cell uses (the plan's removals). Whether it
beats the reflex is reported, and predicted not to happen. The draft also covers a pilot run per mode, then three
confirmatory runs per mode, about 8 h of compute in all, and 7 predictions.

### Decisions this surfaces (the owner's; `stage1.md` §13)
1. **The question:** reaches the bar plus the removals as primary (recommended), or "beats the reflex" as primary.
2. **The budget:** eight runs, about 8 h here (recommended); fewer replicates; or RunPod, with the cost confirmed
   first.
3. **The optimiser:** a simple genetic algorithm (recommended), or CMA-ES.
4. **The swept day** as a light it never saw: kept as a description (recommended), or dropped.

**Impact:** this entry; `docs/prereg/stage1.md` (draft); `experiments/stage1_budget.py` and its data; `README.md`.

## D7 — Stage 1 ran: evolved cells survive but fall short of the reflex, and every one depends on its core, the core's recurrence and the ring's links

**Date:** 2026-11-02  
**Why:** the owner's answers to `docs/prereg/stage1.md` §13: "1. the first 2. runpod 3. agree 4. agree". Then the
owner's go for each launch: the pilot ("yes go", at most $8.96) and the confirmatory runs ("go on the three pods", at
most $10.08).

**Built.**
- The genetic algorithm and its runner (`protocell/evolve.py`, `experiments/stage1.py`; code `dccf0c3`). A resumed
  run is the same bits as one run straight through.
- The removals (`protocell.cell.apply_removal`).
- RunPod CPU pods under the chess project's lifecycle library (`cloud/`).

**Ran.**
- The pilot: one pod, both modes side by side, code `b5cdd84`, 83 min a run.
- The confirmatory runs: three pods, code `923e8d6`, 80–94 min a run. All four pods were AMD EPYC 9575F with
  32 vCPUs.
- The test: here, code `d7ef2ff`, 4.5 min.
- RunPod cost about $9 in all: the pilot's pod $3.45 (1.6 h of it idle before the job started, my delay), and the
  three confirmatory pods about $5.50.

### A. Measured (the test: 100 fresh starts at seed 5, every controller sharing the noise on a start)

| controller | fitness | against B2r (95% interval) | survival | effort per unit light | beat at night | median time to the soak region | swept day |
|---|---|---|---|---|---|---|---|
| B2r, k = 100 | 0.707 | — | 100% | 0.58 | 0 | 3,802 s | 0.702 |
| the still cell at the best point | 0.720 | — | 100% | — | — | — | — |
| uniform 2001 | 0.697 | −0.011 (−0.013, −0.008) | 100% | 1.08 | 0.012 | 5,464 s | 0.582 |
| uniform 2002 | 0.695 | −0.012 (−0.014, −0.010) | 100% | 1.24 | 0.017 | 4,557 s | 0.580 |
| uniform 2003 | 0.695 | −0.012 (−0.013, −0.011) | 100% | 1.29 | 0.013 | 5,128 s | 0.673 |
| fourier1 3001 | 0.671 | −0.037 (−0.048, −0.028) | 99% | 1.29 | 0.018 | 7,726 s | 0.645 |
| fourier1 3002 | 0.688 | −0.020 (−0.023, −0.017) | 100% | 1.38 | 0.014 | 5,621 s | 0.643 |
| fourier1 3003 | 0.686 | −0.022 (−0.024, −0.020) | 100% | 1.41 | 0.021 | 5,464 s | 0.654 |
| the pilot's uniform 1001 | 0.672 | −0.036 | 100% | 1.46 | 0.013 | 6,985 s | 0.605 |
| the pilot's fourier1 1002 | 0.690 | −0.017 | 100% | 1.31 | 0.013 | 5,473 s | 0.625 |

**The removals** (drop in fitness against the intact champion, the confirmatory champions; "breaks" = the interval's
lower bound above δ = 0.007):

| removal | uniform (3 champions) | fourier1 (3 champions) | breaks |
|---|---|---|---|
| R0, blind | 0.47–0.49 | 0.45–0.48 | all 6 |
| R1, the ring's links cut | 0.012–0.017 | 0.016–0.062 | all 6 (the pilot's fourier1: 0.008, just under) |
| R2, the loop opened | at most 0.001 | at most 0.003 | none |
| R3, the core removed | 0.19–0.53 | 0.09–0.54 | all 6 |
| R4, the core's recurrence removed | 0.08–0.19 | 0.31–0.33 | all 6 |

**The verdicts (§9).**
- **Q1 fails in both modes:** 0 of 3 champions reach the bar in either. The closest, uniform 2001, falls 0.011 short
  against δ = 0.007.
- **Q3 fails in both modes.**
- **Q2:** in both modes the ring's links, the core and the core's recurrence are needed, and the loop's closure is
  not.

### B. Reading
1. **Evolution gets close, not level.** From random wiring (fitness about 0.1, 1% surviving), 100 generations give
   cells that survive every test start and score within 1.5% of the reflex in the uniform mode (3–5% in fourier1).
   They lose the rest in two ways. They arrive later: the median time to the soak region is 4,600–7,700 s, against
   3,800. And they beat about twice as hard per unit of light, including a little at night. The replay shows why: a
   champion that has reached the mouth parks there and beats every cilium at once, and the pulls cancel. The
   reflex's own waste, pressing half its cilia against the edge, is smaller. Four of the six validation curves were
   still rising at generation 90–100.
2. **The evolved cells are built on the interaction of their parts.** Removing the core, the core's recurrence or
   the ring's links breaks every confirmatory champion. Only the loop's closure does nothing. Two cautions limit how
   far this goes:
   - Removing a part also removes its steady drive. A wall neuron that received a constant push from the core has
     its operating point shifted when the core is cut, whatever the core was computing. "Needed" here means the
     evolved solution is built on the part, not that the task requires it.
   - The reflex, with no core, no recurrence and no ring links, does better and generalises better.
3. **They generalise worse than the reflex.** When the sun sweeps along the mouth, a light they never saw in
   training, the champions lose 0.02–0.12 while the reflex loses 0.006. Whatever the evolved cells rely on is tuned
   to a fixed mouth. The reflex follows the light wherever it is.
4. **For the hypothesis:** this is the weak sense of "behaviour emerges from the interaction of parts". The evolved
   behaviour is a property of the interactions, since removing any internal part breaks it. It is not the strong
   sense, in which interacting parts do better than a simpler mechanism. D6 found that this world cannot show the
   strong sense, because the reflex is within 2% of the ceiling. The test confirms that evolution did not find a way
   around it.
5. **The uniform mode did better than fourier1** (0.695–0.697 against 0.671–0.688), as the cave's random genomes
   suggested.
6. **My errors.**
   - The pilot's pod idled 1.6 h before its job started (`cloud/launch_phase.sh` now chains every step).
   - Setup's cost line was mis-quoted, and the SSH call that started the pilot's job hung, harmlessly.
   - Most predictions about the removals and the effort were wrong (below).
   - The campaign's 10-minute pull interval left two pods up to 10 minutes after their jobs ended (about $0.40).
7. **Predictions (§11):**
   - (1) Evolution climbs ✓.
   - (2) Both modes reach the bar ✗ (0 of 3 in each).
   - (3) Neither beats it ✓.
   - (4) The removals:
     - R0 breaks every champion ✓.
     - R1 breaks none ✗ (it breaks all six).
     - R2 breaks none ✓.
     - R4 breaks none ✗ (it breaks all six).
     - R3 breaks fourier1 champions ✓ but not uniform ones ✗ (it breaks all three).
   - (5) The champions' effort per unit light is below B2r's ✗ (it is twice B2r's).
   - (6) The uniform champions are at least as fit as fourier1's ✓.
   - (7) The swept day costs each less than 0.02: ✓ for B2r (0.006), ✗ for the champions (0.02–0.12).

### C. Clarifications and amendments
- The owner's answers and the pre-pilot clarifications are recorded in `stage1.md`: RunPod CPU pods, two runs side by
  side, hourly pulls, the test on this machine, and the noise keys.
- No amendment was made after the pilot.

### D. Decisions this surfaces (the owner's)
1. **Whether stage 1 stands as it is, or the runs go longer.** The decision table (§12) leaves it to the owner.
   Running longer (300 generations, three pods, about 4.5 h, about $15) would show whether evolution closes the last
   1.5%. Recommended: stand as it is. Matching a reflex to the third decimal is not the project's question.
2. **A sharper reading of Q2 before it is used.** Repeat the removals with each part clamped at its average activity
   instead of zeroed. This separates what a part computes from the steady drive it supplies. It is cheap: the six
   champions, here, minutes, and needs no evolution. Recommended: yes, preregistered as a short stage 1b.
3. **The next world.** The plan puts damage next (stage 2: burn, then sweep). But there the reflex is again within 2%
   of the ceiling (D6), so stage 2 would show the same limit. Stage 3's question needs a world where direction cannot
   be read across the body and must be compared over time. That is the cave with the cell made translucent (no
   self-shading), and there a reflex should fail. Recommended: stage 3's world next; stage 2 after it, or folded in.
4. **Merging** `stage1-prereg` and `stage1-build` (which contains it) to main.

**Impact:** this entry; `docs/prereg/stage1.md` (the owner's answers, the clarifications, the pilot's outcome, §16);
`protocell/` (evolve, tables, cell, sim, world); `experiments/stage1.py`, `experiments/stage1_budget.py`; `cloud/`;
`tools/replay.py`; `docs/data/stage1/` (budget, pilot, confirm, test); `tests/`; `README.md`.

## D8 — The owner's decisions on D7: stage 1 stands, a clamped-removal stage 1b, stage 3's translucent cell next; merged

**Date:** 2026-11-02  
**Why:** the owner's answers to D7 D1–D4: "1. let it stand 2. agree 3. agree 4. yes merge".

### Decided
1. **Stage 1 stands as it ran.** No longer runs.
2. **Stage 1b:** the removals repeated with each part's input held at its average instead of zeroed, preregistered
   first (`docs/prereg/stage1b.md`), run here on the existing champions.
3. **The next world is stage 3's:** the cave with the cell made translucent, so the light's direction cannot be read
   across the body and must be compared over time. Stage 2 (damage) comes after it, or folded in.
4. **`stage1-build` (with `stage1-prereg`) is merged to main.**

**Impact:** this entry; main; next, `docs/prereg/stage1b.md` and stage 3's draft.

## D9 — Stage 1b: every pathway of the evolved cells computes; none can be replaced by its average

**Date:** 2026-11-02  
**Why:** D8 2. Preregistered in `docs/prereg/stage1b.md` (`9cee8a5`), before any build. Code `e293b37`, run here in
5 minutes (`docs/data/stage1b/`).

### A. Measured
Each pathway was held at its average: its weights set to zero, and each receiving neuron fed its mean input from the
intact champion's living ticks on stage 1's validation starts. The test used stage 1's 100 test starts, with shared
noise. The intact and zeroed versions reproduce stage 1's test bit for bit.

| pathway | drop when held, uniform (3) | drop when held, fourier1 (3) | breaks | drop when zeroed (stage 1) | held worse than zeroed |
|---|---|---|---|---|---|
| the core's drive to the wall | 0.37–0.41 | 0.27–0.33 | all 6 | 0.09–0.54 | 3 of 6 |
| the core's recurrence | 0.02–0.35 | 0.05–0.32 | all 6 | 0.08–0.33 | 2 of 6 |
| the ring's links | 0.05–0.29 | 0.02–0.05 | all 6 | 0.012–0.062 | 4 of 6 |

With the core's drive held at its average:
- The uniform champions barely beat (mean beat 0.07–0.10, against 0.30–0.35 intact). They never beat at night, and
  only 22–30% survive.
- Two fourier1 champions beat more at night (0.024 and 0.17, against 0.018 and 0.021 intact), and one stops
  altogether.

### B. Reading
1. **No part of the evolved networks can be replaced by a constant.** As registered, all three pathways compute in
   both modes. Their moment-to-moment signals matter, not only their averages. Stage 1's zeroed removals did not
   just measure lost steady drive.
2. **The averages are inputs the intact cells rarely see.** In half the cases, holding a pathway at its average hurt
   more than removing it. The pathways carry signals that differ sharply between the cell's states (day and night,
   near the mouth and far from it), and their average falls between the states. A neuron fed that average sits at
   an operating point the intact cell seldom visits. With the core's drive held, the uniform champions cannot switch
   their wall on by day. That suggests the core's drive is what turns the wall on in the light, though stage 1b does
   not show it directly.
3. **For the hypothesis:** stage 1b strengthens D7's weak sense. The evolved cells' behaviour depends on the
   time-varying interaction of their core, its recurrence and the ring. It still does not show the strong sense (D6,
   D7).
4. **A sharper probe, not run:** hold each pathway at its typical value in each state, its day average by day and its
   night average by night. That would show whether the pathways carry more than the day-and-night state. It is noted
   for a later design, not preregistered.
5. **Predictions (`stage1b.md` §4):**
   - (1) The check holds ✓.
   - (2) The core's drive computes in both modes ✓.
   - (3) Night beating rises when the core's drive is held ✗: it fell to zero in four champions and rose in two.
   - (4) The core's recurrence computes in both modes ✓.
   - (5) The ring's links supply steady drive only ✗: holding them breaks all six, worse than zeroing in four.

**Impact:** this entry; `docs/prereg/stage1b.md` (§7); `protocell/cell.py` (pathways, `hold_at_average`),
`protocell/sim.py`; `experiments/stage1b.py`; `docs/data/stage1b/`; `tests/test_stage1b.py`.

## D10 — Stage 3a: the translucent cell's world passes every check; comparing over time pays, and its simplest form is near the ceiling

**Date:** 2026-11-02  
**Why:** the owner's "agree on all, go" on `docs/prereg/stage3.md` §9: the falloff 600 R by the cave's rule, B5 as the
bar, the run here. Built at `55b0092`; checked in 27 minutes (`docs/data/stage3/`).

### A. Measured (starts 1–100 at seed 8; the bars on starts 51–100)

| | B0 | B1 | B2r, the spatial reflex (k = 100) | B5, run and wait (τₘ = 30 s) | the still cell at the best point |
|---|---|---|---|---|---|
| survival | 4% | 0% | 34% | 100% | 100% |
| fitness | — | — | 0.317 | 0.709 | 0.730 |
| effort per unit light | — | — | 1.08 | 0.06 | 0 |
| median time to the soak region | — | — | 20,577 s | 14,886 s | — |

- **The checks:** T1–T7 all pass.
  - T2: the direction is readable at once on 1% of starts.
  - T3: its rise over 100 R is readable on 65%.
  - T5: B5 is above B2r by 0.392, interval 0.323 to 0.459.
  - T6: no random genome of 2,000 matches B5. The best scores 0.18 (uniform) and 0.24 (fourier1).
- **B5's memory:** its choice of time constant hardly matters between 10 and 100 s (fitness 0.706–0.710). At 3 s and
  at 300 s it loses some starts.

### B. Reading
1. **The world tests what stage 3 asks.** Without its shading the cell cannot read the light's direction at once.
   The reflex that worked in the cave now survives only a third of its starts, and the simplest memory, one
   remembered number, takes every start. Comparing over time pays by 0.39 of fitness, about thirty times stage 1's
   whole headroom.
2. **The simplest comparator is again near the ceiling:** B5 is 0.021 below the still cell at the best point.
   It wins by thrift. It beats only while the light rises (2% of the time) and waits the rest, so it arrives slowly
   but spends almost nothing. As in stage 1, beating the bar is a last-2% question.
3. **What stage 3b can now show** is the one D6 found missing: a contrast a network has to work for. A cell with no
   memory (B2r) scores 0.32. A cell that compares over time can reach 0.71. Whether evolution finds comparison over
   time, and where in the network it puts it (the core's recurrence, or the slow time constants of the wall), is
   the plan's stage 3 question. It has a large signal here.
4. **Random wiring finds almost nothing.** Uniform random genomes all die, and in fourier1 0.4% of starts survive.
   Evolution starts from a harder place than in stage 1.
5. **Predictions (§5):**
   - (1) T1, T2, T3, T6 and T7 pass ✓.
   - (2) B2r survives under 30% ✗ (34%), with fitness under 0.35 ✓ (0.317).
   - (3) B5 survives over 80% ✓ (100%), fitness over 0.55 ✓ (0.709), τₘ at 30 or 100 s ✓ (30).
   - (4) T5 by more than 0.2 ✓ (0.392).
   - (5) B5's headroom over 0.05 ✗ (0.021).

### C. Decisions this surfaces (the owner's)
1. **Stage 3b's preregistration:** evolution in this world against B5, both spoke modes, with the removals. The
   primary questions:
   - does evolution find comparison over time (above B2r by a wide margin, and near B5)?
   - which parts carry it?
   A draft follows.
2. **Merging** `stage1b`, `stage3-prereg` and `stage3-build` (each contains the one before) to main.

**Impact:** this entry; `docs/prereg/stage3.md` (the owner's answers, §11); `protocell/sim.py` (`RunAndWait`);
`experiments/stage3.py`, `experiments/stage3_geometry.py`, `experiments/cave.py` (`check_k6`'s seed);
`docs/data/stage3/`; `tests/test_stage3.py`.

## D11 — Stage 3b: comparing over time evolved only sometimes and partly, and its best evolved form is far below a one-number memory

**Date:** 2026-11-02  
**Why:**
- The owner's go on stage 3b's draft ("Happy with all that, go") and on the pilot's pod ("Launch").
- After the pilot failed, the owner chose amendment A1, the shading fading, among three ("agree with 1. proceed").
- The owner then approved the confirmatory pods ("Yes, proceed").

**Ran.**
- Built at `841ff1f`; A1 built at `fca8740`.
- The pilots and the confirmatory runs on RunPod: about $9 for stage 3b (the failed pilot $2, A1's pilot $1.85, the
  three confirmatory pods $5.15).
- The test here at `8ae8f3f`, in 10 minutes.

### A. Measured
1. **The pilot as preregistered** collapsed onto still cells in both modes. In the translucent world every part of
   comparing over time scores below sitting still when it stands alone.
2. **Under A1** every run first built a working shaded cell: the best training fitness was 0.5–0.7 while shaded.
   Every run then lost most of it as the shading vanished near generation 50.
3. **The test** (100 fresh starts, seed 11):

| controller | fitness | survival | above B2r (95% interval) | share of B5's lead over B2r recovered | mean beat |
|---|---|---|---|---|---|
| B5, run and wait | 0.715 | 100% | — | — | 0.020 |
| B2r, the spatial reflex | 0.332 | 35% | — | — | 0.113 |
| the still cell at the best point | 0.733 | 100% | — | — | 0 |
| fourier1 3202 | 0.483 | 63% | +0.151 (0.111, 0.193) | 39% | 0.284 |
| uniform 2203 | 0.397 | 50% | +0.065 (0.023, 0.108) | 17% | 0.175 |
| fourier1 3201, 3203 | 0.263, 0.267 | 20–22% | below | — | 0.08–0.13 |
| uniform 2201, 2202 | 0.240, 0.242 | 11% | below, almost still | — | 0.01–0.02 |

4. **The verdicts:**
   - Q1 (recover at least half of B5's lead, 0.191) fails in both modes: 0 of 3 each.
   - Q3 fails.
   - Q2: in the fourier1 mode the sensors, the core, its recurrence, the core's slow decay (R6) and the core's drive
     held at its average are needed. In the uniform mode only the core is.
5. **The two working champions** lose 0.15–0.37 to each of the six removals and to two of the holds. Holding the
   core's recurrence at its average costs them only 0.03–0.05.

### B. Reading
1. **Comparing over time evolved only sometimes and partly.** The fading shading gave evolution its path: every run
   built a working shaded cell. Only 2 of 6 kept a working cell once the cue was gone, one per mode, recovering 39%
   and 17% of what memory is worth over the reflex. Two uniform runs sank to near stillness, and two fourier1 runs
   settled below the reflex. Which outcome a run reaches depends on its seed. Three runs per mode cannot say how
   often it succeeds.
2. **The working cells are not B5.** B5 beats 2% of the time and spends almost nothing. The evolved cells beat most
   of the day. In the replay they reach the mouth and park there, beating every cilium, as stage 1's champions did.
3. **Where their memory lives: everywhere.**
   - Making either the core or the wall fast breaks them.
   - So does zeroing the core's recurrence, cutting the ring's links, or removing the core.
   - Stage 3b asked whether memory sits in loops or in slow decay; the answer is both, and in the ring. Holding the
     recurrence at its average costs little, so its steady drive matters more than its fluctuations.
4. **My uniform-mode prediction was wrong.** A uniform cell with no front found a working strategy (2203, above the
   reflex). How it holds a course is not yet understood.
5. **For the hypothesis.** In the one world built so that memory pays, evolution sometimes found cells whose
   behaviour depends on all their interacting parts. The best of them scores 0.48, far below a one-number memory
   (0.715). The strong sense, interacting parts doing better than a simple mechanism, is still not shown.
   - In stage 1 the world gave it no room.
   - Here, too, the simple mechanism (B5) is within 0.02 of the ceiling, so there is no room above it either.
   - And evolution as configured does not reliably reach even the simple mechanism.
6. **A pattern across every world so far.** In the shaded cave, with damage, and in the translucent world, a simple
   rule sits within 2–3% of the ceiling:
   - the reflex in the shaded cave;
   - the reflex that backs out, with damage;
   - run and wait, in the translucent world.

   A world where interacting parts can beat every simple rule has not been built yet. Building one is a design
   question, to be probed before any more evolution.
7. **Predictions (§8):**
   - (1) The fourier1 pilot climbs ✗: as preregistered neither did, and under A1 the uniform one did.
   - (2) The uniform mode does not find comparison over time ✓ (0 of 3); the fourier1 mode does ✗ (0 of 3).
   - (3) Neither reaches B5 ✓.
   - (4) In the fourier1 mode:
     - R0 breaks every champion ✓.
     - Holding the core's drive breaks every champion ✗ (2 of 3).
     - R6 breaks at least 2 of 3 ✓.
     - R4 breaks fewer than R6 ✗ (2 and 2).
   - (5) The champions spend more than B5 ✓.
   - Under A1:
     - (1) ✗.
     - (2) ✗.
     - (3) training fitness falls with the shading and partly recovers ✓.
     - (4) ✗.

### C. A clarification
Q1's "exceeds B2r's by at least half the gap" was read as the interval's lower bound. The best champion's mean
(+0.151) is also below the 0.191 bar, so no reading of the criterion would have passed it.

### D. Decisions this surfaces (the owner's)
1. **Whether stage 3b stands as it ran.** Recommended: yes. Comparing over time is reachable by this evolution
   sometimes and partly; that is the result.
2. **What comes next.** Recommended: design a world where every simple rule leaves real room below the ceiling, and
   probe the baselines' headroom before any evolution, as D6 and stage 3a did.
   - Candidates come from the plan's stage 4: light that changes in ways a rule cannot follow. Examples are a sun
     whose track shifts from day to day, a mouth that moves, or damage that rises with the hour, so a cell has to
     anticipate rather than react.
   - The alternatives: more search in stage 3b's world (longer runs or more runs per mode, about $15–20), or a
     stronger optimiser (CMA-ES, deferred in D6). Neither would show the strong sense while B5 sits at the ceiling.
3. **Merging.** The branch chain is `stage1b` ⊂ `stage3-prereg` ⊂ `stage3-build` ⊂ `stage3b-prereg` ⊂
   `stage3b-build`. Merging the last brings everything to main.

**Impact:** this entry; `docs/prereg/stage3b.md` (the owner's answers, the pilot's outcome, A1, the amended pilot's
outcome, §14); `protocell/evolve.py` (a world per generation, the champion's first generation), `protocell/cell.py`
(the time removals); `experiments/stage3b.py`, `experiments/stage1.py` (seeds as options); `cloud/` (any stage);
`tools/replay.py` (the translucent world, B5); `docs/data/stage3b/`; `tests/`.

**Correction (2026-11-03, read in D14).**
- **Reading B.1 said comparing over time evolved, only sometimes and partly. That is wrong.** Stage 3c tested it
  (`docs/prereg/stage3c.md`, C5) and found that neither working champion compares over time as B5 does.
  - The uniform champion's lead over the reflex comes from reading the light's direction across its body with its
    ring (stage 3c's C1–C3).
  - The fourier1 champion's pull follows the light's level. It has a brief transient of about a minute after a step:
    when the light rises it slows more than the new level dictates. That transient is below C5's threshold and
    opposite in sign to B5's.
- **So stage 3b found no evolved comparison over time.** The numbers in B.1 stand, but the share of "what memory is
  worth" was not memory for comparing.
- **B.3 stands as measured.** Its slow parts and loops are needed, but in the uniform champion they serve the ring's
  timing and its reading, not a comparison.
- **B.4's open question is answered in D14.**

## D12 — The owner's decisions on D11: stage 3b stands; the next world is built to expose how a cell with no front navigates; merged

**Date:** 2026-11-03  
**Why:** the owner on D11's unexplained observation, that uniform champion 2203 found a working strategy although a
uniform cell has no front: "im always interested in observations we can't explain - lets have our next world try and
expose how its managing this. agree with your points, proceed".

### Decided
1. **Stage 3b stands as it ran.**
2. **The next world is built to expose how uniform 2203 reaches and holds the light** (stage 3c). It starts with a
   design probe that describes the champion's movement on fresh starts in its own world. Then a preregistration
   follows: worlds built so that the candidate mechanisms predict different behaviour, with a simple rule for each
   mechanism run beside the champion as a positive control.
3. **D11 D2's principle stands** for any world built for evolution: probe the baselines' headroom first. Stage 3c's
   worlds are for observation, not evolution.
4. **`stage3b-build` (with `stage1b`, `stage3-prereg`, `stage3-build` and `stage3b-prereg`) is merged to main.**

**Impact:** this entry; main; next, stage 3c's design probe and draft.

## D13 — Stage 3c's design probe: the cell with no front reads the light's direction with its ring

**Date:** 2026-11-03  
**Why:** D12, the owner's "lets have our next world try and expose how its managing this".  
**Ran:**
- The probe (`experiments/stage3c_probe.py`) at `fcc8f4c`, from a clean tree with warnings as errors, in 63 s on this
  machine. The data are at `c4cc055`.
- Stage 3's translucent world, fresh starts 1–100 at seed 13, and the champion's network held in place.

### A. Measured
1. **Movement in the pool:**

| cell | fitness | survival | parked | running | runs |
|---|---|---|---|---|---|
| uniform 2203 | 0.420 | 56% | 18% | 25% | 57,154 |
| fourier1 3202 | 0.456 | 59% | 27% | 8% | 2,217 |
| B5, run and wait | 0.708 | 100% | 0% | 4% | 19,526 |
| B2r, the spatial reflex | 0.349 | 39% | 0% | 10% | 107,199 |

2. **The champion's runs start toward the mouth, more so in brighter light.**

| light where the run began | mean cosine to the mouth |
|---|---|
| night | −0.004 |
| 0.1–0.3 | +0.206 |
| 0.3–1 | +0.483 |
| 1–3 | +0.708 |

3. **Held in place, the champion's network is a relaxation oscillator.**
   - In even light below 3, three or four neighbouring nodes beat together for 35–49 s, 27–37 times an hour.
   - At 3–4 they beat without a break.
   - From 5 every node beats, and the cell parks.
4. **Fed light slightly brighter on one side, its runs start toward that side.**
   - The mean cosine is +0.37 when the per-tick signal is 0.13 of the noise of the wall's first Fourier mode, at light
     0.3.
   - It is +0.94 at a signal of 0.89, at light 2.
   - With even light it is 0.
   - These match a reader that sums the first mode over 7–21 ticks.
5. **During runs the body spins and the beating creeps back.** The body spins at −0.037 rad/s from the cilium angle.
   The beating creeps around the wall at +0.024 rad/s, from the ring's stronger link from the clockwise neighbour. So a
   run turns at −0.013 rad/s.
6. **Readability at noon at the probe's starts:**
   - By stage 3a's T2 criterion, 2%.
   - By the first mode in one tick, 3%; over 10 ticks, 7%.
   - Where the per-tick signal is at least 0.13 of the noise, 27%.
7. **Held in place, the fourier1 champion is a switch by the light's level.**
   - It is idle below 0.03, swims without a break from 0.1 to 1, and parks from 2.
   - It swims in tight circles, turning at −0.17 rad/s, whether the light is rising or falling.
   - Its runs show no consistent aim toward the mouth.

### B. An exploratory peek, disclosed
Before writing the probe, I ran scratch code outside the repository on stage 3a's report starts 51–100 (seed 8). It
changed what the cells sense through a monkeypatch, changed single parameters, and tried two candidate controls. These
runs are not results. They shaped stage 3c's draft, so they are in `docs/prereg/stage3c.md` §1.
- **The champion without the direction:** with every node sensing the wall's mean, it fell from 0.361 to 0.189.
- **With the direction mirrored:** 0.141, and no survivor.
- **With the direction ten times stronger:** 0.555. With the sensor noise off: 0.634.
- **The other cells barely changed:** B5 and the fourier1 champion stayed within 0.03 of their score in every case.
- **The candidate controls:** a simple rule that reads the wall before each run moved as the champion did, 0.463 in
  the pool as it is. The same rule running in random directions scored 0.205, the still cell's level.

### C. Reading
1. **How the champion manages, as a hypothesis for stage 3c to test.**
   - It reads the light's direction across its body at the start of each run.
   - A slow loop through the core releases the wall every couple of minutes. The ring's strong links between
     neighbours, with the core's even feedback, let one patch of neighbours win.
   - The patch forms where the light is brightest and pulls the cell that way. Its creep cancels a third of the body's
     spin.
   - In bright light every node is driven and the cell parks.
   - No part has a front: the front forms in the ring each time, and the light decides where.
2. **Stage 3a's T2 understated how readable the direction is.** This is my design error. I built T2 around comparing
   two nodes in one tick. A cell can read all sixteen and add ticks, and many weakly aimed runs add up.
   - A dated correction is in `docs/prereg/stage3.md` §12.
   - So the translucent world does not leave comparing over time as the only way to find the light.
   - Any later world meant to hide the direction must be checked against a reader of the whole wall over several
     seconds.
3. **Why my stage 3b prediction was wrong.** I assumed a uniform cell has no front. It has none in its wiring, but
   its ring makes one.
4. **D11's reading B.1 is in doubt.** It said comparing over time evolved only sometimes and partly.
   - The working uniform champion reads the direction instead.
   - The fourier1 champion's turning does not follow the light's change, and held in place it follows the level.
   - Stage 3c's flat pool tests whether either compares over time. If neither does, a dated correction to D11 follows.
5. **The fourier1 champion's approach is not understood.** It circles tightly and, in the peek, does not use the
   direction across its body. Yet in dim light it drifts toward the mouth at 0.87 R/s. The dish's edge is not how: in
   a scratch recording of 20 starts it spent 6% of its life there, and none of its first parkings were there.
6. **For the owner's hypothesis.** The champion is emergence in a plain sense: a front that no part has, made by the
   parts together. The removals in D11 showed it needs the ring's links, the core, and the slow decay of both. In the
   peek, the simple rule built on the same principle scored above the champion: 0.463 against 0.361. Stage 3c tests
   that.

### D. Decisions this surfaces (the owner's)
Stage 3c's draft, `docs/prereg/stage3c.md` §10: the worlds (the goggles and the flat pool), the controls B6 and B7,
the lesions, and running here.

**Impact:**
- this entry;
- `docs/prereg/stage3.md` §12 (the correction) and `docs/prereg/stage3c.md` (the draft);
- `experiments/stage3c_probe.py` and its tests;
- `docs/data/stage3c/probe/`.

## D14 — Stage 3c: the cell with no front reads the light's direction with its ring; neither stage 3b champion compares over time

**Date:** 2026-11-03  
**Why:** the owner's "agree, go" on stage 3c's draft (D13 D).  
**Ran:**
- Built at `a3539fc`, with three pre-run clarifications in `docs/prereg/stage3c.md`.
- The run took 6.6 minutes here, from a clean tree with warnings as errors.
- The data are at `d4cdb78`; the tables are in `docs/prereg/stage3c.md` §14.

### A. Measured
1. **The champion with what it senses changed** (starts 1–100 at seed 14):

| world | fitness | survival | onset bias toward the mouth |
|---|---|---|---|
| the pool as it is | 0.364 | 43% | +0.657 |
| the direction removed | 0.233 | 14% | +0.006 |
| the direction mirrored | 0.155 | 0% | −0.435 |
| the direction ten times stronger | 0.596 | 88% | +0.810 |
| the sensor noise off | 0.651 | 98% | +0.723 |

2. **The controls behaved as designed.**
   - B6, which reads the wall before each run, moved as the champion did: 0.547, 0.226, 0.156 and 0.703 in those
     worlds.
   - B5 and B7 were unchanged to the last digit.
   - B7, which runs anywhere, scored 0.214, below the still cell's 0.240.
3. **The lesions:**
   - No spin: −0.021, interval through 0.
   - No creep: −0.054, interval below 0.
   - Both: −0.003.
4. **The flat pool:**
   - Only B5 compares over time, with T near 4.8 R/s at every level and step.
   - The champion's T lies between −0.08 and +0.01.
   - The fourier1 champion follows the level. After a rise at light 1 its pull falls from 8.13 to 5.31 R/s in the
     first minute, then settles at 6.77 (T = 0.79, below C5's 1).
5. **The verdicts:**
   - C1, C2 and C3 hold.
   - C4 fails.
   - C5 holds only for B5.
   - 8 of 12 predictions hold.

### B. Reading
1. **How the cell with no front manages: it reads the light's direction across its body.** H's reading is
   confirmed.
   - Without the direction it scores at the still cell's level.
   - With the direction mirrored it flees the light, and none survive.
   - With the direction magnified or its noise off, it comes within 0.06–0.12 of B5.
   - Its front is made by its ring at each run, where the light is brightest (D13).
2. **The course part of H is only partly supported, and C4 fails as preregistered.**
   - The creep does cancel part of the spin: a run turns at −0.013 rad/s against −0.037 without it.
   - Without the creep, the spin's bend costs 0.054.
   - The creep's bend alone costs too little to measure, and straight runs change nothing. The peek's gain for straight
     runs did not replicate.
3. **Neither champion compares over time.** D11's reading B.1 is corrected by a dated note there. In stage 3b's world,
   evolution found two other ways past the reflex:
   - the uniform champion reads the direction with a ring;
   - the fourier1 champion swims in tight circles while the light is dim and stops once it is bright. It has a brief
     transient and uses the direction weakly: magnified, it gains 0.021; mirrored, it loses 0.015.
4. **The translucent world rewards reading the direction too.**
   - B6, the simple rule that reads the wall before each run, scores 0.547 in the pool as it is, 0.164 below B5.
   - With the noise off it scores 0.718. That is above B5 with the noise off (0.675), and about B5's score in the
     pool as it is (0.711).
   - Stage 3a's premise, that the direction cannot be read, was wrong (D13 C2). Stage 3c shows how much a reader gains.
5. **For the owner's hypothesis.** The champion is emergence in the plain sense: a front that no part has, made at
   each run by the parts together. But the simple rule built on the same principle beats it by 0.183. Again the weak
   sense holds and the strong sense does not.
6. **My failed predictions and errors:**
   - Prediction 3: the onset bias with the direction magnified is 0.81, not above 0.85.
   - Prediction 8: running anywhere is worse than sitting still, not level with it.
   - Prediction 9: it failed on my own scoring rule, for a difference of 0.003. The three turning rates were as
     predicted.
   - Prediction 11: I did not expect the fourier1 champion's brief transient.
   - In D13 I called the fourier1 champion direction-blind on the strength of the peek. It uses the direction weakly.

### C. Decisions this surfaces (the owner's)
1. **Whether stage 3c stands as it ran.** Recommended: yes.
2. **Merging `stage3c` to main.** Recommended: yes.
3. **What comes next.**
   - Recommended: return to D11 D2. Design a world where every simple rule leaves real room below the ceiling, and
     probe the baselines' headroom before any evolution. Stage 3c adds B6 to the simple rules such a world must leave
     room for: reading the direction across the body is cheap and strong.
   - The alternative: explain how the fourier1 champion approaches, with a probe like D13's.

**Impact:**
- this entry, and a dated correction in D11;
- `docs/prereg/stage3c.md`: the owner's answers, the pre-run clarifications and §14;
- `protocell/config.py` (the senses), `protocell/sim.py` (the senses, B6 and B7) and `protocell/rng.py`;
- `experiments/stage3c.py`; `tools/replay.py` (`b6`, `b7`, `@K`); `tests/`;
- `docs/data/stage3c/test/`.

## D15 — The owner's decisions on D14: stage 3c stands; merged; next, a world with headroom for every simple rule

**Date:** 2026-11-03  
**Why:** the owner on D14 C: "agree - go for it".

### Decided
1. **Stage 3c stands as it ran.**
2. **`stage3c` is merged to main.**
3. **Next: a world where every simple rule leaves real room below the ceiling** (D11 D2), probed before any evolution.
   - The simple rules now include B6, the rule that reads the wall before each run, besides B2r and B5.
   - The plan's stage 4 names the direction: changing light, moving spots.
   - The design probe comes first, then a preregistration draft with the owner's open points.

**Impact:** this entry; main; next, stage 4's design probe and draft.

## D16 — Stage 4's design probes: changing light alone leaves no room above the simple rules; a tighter economy does

**Date:** 2026-11-03  
**Why:** D15 3, a world where every simple rule leaves real room below the ceiling, probed before any evolution.  
**Ran:**
- The first probe (`experiments/stage4_probe.py`) at `9eb1bde`, from a clean tree with warnings as errors: 28 minutes
  here, data at `222f36b`.
- A design check in scratch code (not a result, disclosed here) between the probes.
- The second probe (`experiments/stage4_economy.py`) at `331d0c2`: 21 minutes here, data at `8845d7b`.
- Both used fresh starts 1–100 at seed 16. Each simple rule had its parameter chosen on starts 1–50 and was reported on
  51–100.
- The ceiling is a still cell put at the brightest point every tick: no cell can get more light, and it pays nothing
  to move.

### A. Measured
1. **Changing light alone leaves little room.** The headroom is the ceiling less the best simple rule, start by start,
   with its 95% interval:

| world (stage 3's translucent pool with one change) | ceiling | best simple rule | headroom |
|---|---|---|---|
| none | 0.736 | B5, 0.716 | +0.020 (0.016, 0.025) |
| clouds, slow (sun 10 min, shade at 0.3 for 5) | 0.730 | B5, 0.700 | +0.030 |
| clouds, fast (2 and 1 min) | 0.730 | B5, 0.664 | +0.065 (0.042, 0.097) |
| the mouth sweeping along the edge through the day | 0.736 | B5, 0.686 | +0.049 |
| a spot circling the pool's centre at 2,500 R: daily, every 6 h, every 2 h | 0.736 | B8 or B6, 0.709–0.719 | +0.017 to +0.027 |

2. **The check between the probes.** B5 spent 68% of its daylight ticks with a full reserve. The ceiling survives every
   start down to 0.40 of the cave's photosynthetic gain, 44% at 0.35 and none at 0.30.
3. **A tighter economy opens room.** For each world, this is the mildest gain probed at which the best simple rule
   leaves about a quarter of the room or more between the still cell (B0) and the ceiling. The ceiling survives every
   start in each:

| world, gain | ceiling | best simple rule (survival) | headroom | share of the room | perfect reading recovers |
|---|---|---|---|---|---|
| the sweep, 0.55 | 0.692 | B5, 0.544 (88%) | +0.148 (0.114, 0.186) | 28% | 78% |
| fast clouds, 0.55 | 0.678 | B8, 0.545 (86%) | +0.134 (0.090, 0.184) | 26% | 84% |
| spot every 2 h, 0.45 | 0.659 | B6, 0.512 (80%) | +0.148 (0.131, 0.165) | 29% | 53% |
| spot every 6 h, 0.45 | 0.659 | B6, 0.535 (84%) | +0.124 (0.092, 0.162) | 24% | 66% |
| the fixed mouth, 0.40 | 0.588 | B5, 0.431 (66%) | +0.157 (0.128, 0.190) | 34% | 46% |

   - At 0.45 the sweep and the clouds leave about half the room, but their best rules survive only 40–50% of starts.
   - "Perfect reading" is B6 with the direction across the body magnified 10,000 times and no sensor noise. The
     column is the share of the headroom it recovers.
4. **Each kind of world has its own best simple rule.**
   - Comparing over time (B5) is best with the mouth, fixed or sweeping.
   - B5's trigger with B6's aim (B8) is best under clouds.
   - Reading the wall (B6) is best with the spot. With the spot circling every 2 hours, comparing over time fails:
     0.166 at 0.45.
5. **Running anywhere (B7) scores below sitting still** in every world and economy.

### B. Reading
1. **The ceiling problem was the economy, not the light.**
   - The reserve stops at full. In the cave's economy a few hours of good light fill it, and light after that is
     wasted.
   - So any rule that reaches good light for part of the day ends the day near the ceiling.
   - This is what D6 and D11 saw in every world: the reflex within 2% of the ceiling in the shaded cave, run and wait
     within 3% in the translucent one.
2. **When light is worth more, every hour counts, and room opens above every simple rule.** It opens most where the
   light moves, and differently in each kind of world.
3. **The room is mostly about information.** Perfect reading of the direction recovers 53–84% of it. A cell could
   claim it by reading the direction better than B6, as uniform 2203's ring does, or by combining reading with
   comparing over time better than B8 does.
4. **For the owner's hypothesis.** This is the first world built where no simple rule known here is near the ceiling.
   The strong sense, interacting parts doing better than every simple mechanism, can now be tested.
5. **A lesson.** I built the first probe's candidates around the light's dynamics, as D11 suggested. Checking first
   whether the reserve saturates would have saved a probe.

### C. Decisions this surfaces (the owner's)
Stage 4a's draft, `docs/prereg/stage4.md` §10:
- the world, with the sweep at 0.55 of the cave's gain recommended;
- the bar;
- the checks' thresholds;
- running here.

**Impact:**
- this entry and the draft;
- `protocell/config.py` and `protocell/world.py` (the circling spot, the clouds, the translucent cell's shading),
  `protocell/sim.py` (the sky, B8), `protocell/rng.py`;
- `experiments/stage4_probe.py` and `experiments/stage4_economy.py`; `tests/`;
- `docs/data/stage4/`.

## D17 — Stage 4a: the world with room above every simple rule passes its checks

**Date:** 2026-11-03  
**Why:** the owner on stage 4a's draft: "agree on all, proceed".  
**Ran:** built at `3f70b42`; the checks here in 26 minutes, from a clean tree with warnings as errors; data at
`0201ab2`. The world is stage 3's translucent pool, with the mouth sweeping along the edge through the day and
photosynthesis at 0.55 of the cave's gain. The starts are fresh: 1–100 at seed 18.

### A. Measured
**Every check passes** (`docs/prereg/stage4.md` §12):
- No still cell survives, and the ceiling survives every start.
- The bar is B8, run toward the light while it rises, at 0.576, surviving 90% of starts.
- The ceiling is 0.694, so the room above the bar is +0.118 (0.099, 0.139), 22% of the room between sitting still and
  the ceiling.
- B6 with perfect reading recovers 73% of that room.
- No random genome comes near the bar: the best of 2,000 scores 0.165, against the still cell's 0.162.
- Determinism holds.
- Five of six predictions hold. The headroom fell just below the range I predicted.

### B. Reading
1. **This is the world stage 4 asked for.** No simple rule known here comes near its ceiling. For the first time in the
   project, a cell that beats every simple rule has room to show it.
2. **On fresh starts the bar is B8,** which combines B5's trigger with B6's aim, ahead of B5 (0.540). In the probe it
   was the other way round. Both rules are close, and both are simple.
3. **The landscape is as deceptive as stage 3b's.** The best random genome is no better than sitting still, so evolution
   from random wiring will likely collapse onto still cells, as stage 3b's first pilot did. It will need a path.
4. **The stage 3b champions fail here:** 0.216 and 0.164. They beat their cilia for much of the day, which this economy
   cannot pay for.

### C. Decisions this surfaces (the owner's)
Stage 4b's draft, `docs/prereg/stage4b.md` §10:
- the path for evolution;
- the generations;
- the criteria;
- the cost on RunPod.

**Impact:** this entry; `docs/prereg/stage4.md` (the owner's answers, §12); `experiments/stage4a.py` and its tests;
`docs/data/stage4a/`; next, stage 4b's draft.

## D18 — Stage 4b's pilot: evolution does not climb in stage 4a's world; the amendment is the owner's

**Date:** 2026-11-03  
**Why:** the owner's "agree, go" on stage 4b's draft, the pilot pod confirmed at most $3.90.  
**Ran:**
- The pilot ran on one RunPod pod at `93c97b2`, 2.1 hours a run, about $2.58. The data are at `293faf9`.
- The outcome and its diagnosis are in `docs/prereg/stage4b.md`, "The pilot's outcome".

### A. Measured
1. **Neither mode climbs.** Both champions validate at the still cell's level and survive no validation start:
   uniform 0.148, fourier1 0.155.
2. **Both runs peaked in their first ten generations,** at 0.43 and 0.55. The world was then still close to the shaded,
   generous cave. Both declined from the moment the world began to tighten, and sat at the still cell's level through
   generations 51–150.
3. **The pull campaign stopped once on a failed status call** while the pod ran on. It was restarted and every run was
   pulled. The campaign now needs three misses in a row (`df75a63`).

### B. Reading
1. **The path failed.** Changing the shading and the economy together left no working cell to carry into stage 4a's
   world. In stage 3b, where only the shading faded, every run first built a working cell and two of six kept one.
2. **Stage 4a's world has no gradient for this search at the still cell's level.** A hundred generations there found
   nothing better. This is what stage 4a's random genomes showed (D17 B3).
3. **Prediction 1 (the pilot climbs in at least one mode) was wrong.** The other predictions wait for a test.

### C. Decisions this surfaces (the owner's)
1. **The amendment.** Each option changes the method, so it is the owner's choice:
   - **A1, one change at a time, slower (recommended).**
     - Generations 1–50: the shading fades in the cave's economy, as stage 3b's amendment A1.
     - Generations 51–100: the gain falls to 0.55 with the cell translucent.
     - Generations 101–200: stage 4a's world, with the champion from generation 101.
     - It keeps the preregistered method, from random wiring, and asks whether two changes at once were the failure.
     - About 2.9 hours a pod. The pilot about $3.20, at most $4.48 with a 4-hour cap.
   - **A2, start from stage 3b's working cells.** The population is seeded with mutants of uniform 2203 and fourier1
     3202, and only the gain eases in. Those cells already read the light without shading; what they lack is thrift.
     It no longer evolves from random wiring. About $2.70 for the pilot.
   - **A3, a stronger search,** CMA-ES or a larger population. It is a new method with its own draft and build.
   - **Stop here** and record that evolution as configured does not climb in this world.
2. **The balance:** $13.94. The chess project's pod is drawing $2.03 an hour from it. A1's pilot fits; its three
   confirmatory pods, at most about $13.40, would need a top-up.

**Impact:** this entry; `docs/prereg/stage4b.md` (the owner's answers, the pilot's outcome); `cloud/campaign.sh`;
`docs/data/stage4b/pilot/`.

## D19 — Stage 4b's amended pilot: still no climb; this search does not reach a working cell in stage 4a's world

**Date:** 2026-11-03  
**Why:** the owner's "go with option 1" (amendment A1, one change at a time).  
**Ran:**
- One RunPod pod at `91e2c5b`, 2.85 hours a run, about $3.36. The first launch found no instance; the retry got one.
- The data are at `c203bf8`. The outcome is in `docs/prereg/stage4b.md` §13.

### A. Measured
1. **Neither mode meets the pilot's rule.** Uniform validates at 0.155 and survives none of the validation starts.
   Fourier1 validates at 0.241 and survives a quarter.
2. **Both runs built working cells while the shading faded,** peaking at 0.65 and 0.56. They then lost most of it: as
   the shading went, and more as the gain fell.
3. **In stage 4a's world, uniform sat at the still cell's level.** Fourier1 climbed slowly to 0.241 by generation 160,
   then stopped.

### B. Reading
1. **One change at a time did not save the path.** The cells this search builds find the light, but they spend too much
   to live in stage 4a's economy. Over 50 generations of the economy tightening, it did not make them thrifty.
2. **Across the project, this search has never matched the best simple rule in any world:**
   - stage 1, 0.011 below the reflex;
   - stage 3b, 0.23 below B5;
   - here, 0.33 below B8.

   The world now leaves room. The search is what is missing.
3. **What the owner's hypothesis needs next is a cell that beats B8,** found by some means. Without one, the strong sense
   stays untested: this neither shows it false nor shows it true.

### C. Decisions this surfaces (the owner's)
1. **A stronger search (recommended).** CMA-ES, deferred in D6, adapts its steps to the landscape, where this search
   mutates every gene by the same small step. It needs its own draft and build, here first, then on RunPod with costs
   confirmed. The test, the criteria and stage 4a's world stay.
2. **Seed from stage 3b's working cells** and ease only the gain in. This is cheap, about $3, but A1's middle part
   suggests the same search will not make them thrifty either.
3. **Run the fourier1 line on** from its checkpoint, at about $3.20 for 200 more generations. Its champion stopped
   improving after generation 160.
4. **Stop stage 4b here** and record the result as it stands.

The balance is $52.56; it has been topped up.

**Impact:** this entry; `docs/prereg/stage4b.md` §13; `experiments/stage4b.py`, `tests/test_stage4b.py`;
`docs/data/stage4b/`.

## D20 — Stage 4c's pilot: CMA-ES does no better; neither search makes a working cell thrifty

**Date:** 2026-11-05  
**Why:** the owner's "happy with all" on stage 4c's draft with revision R1, and "go with 1" for the cpu3c pod.  
**Ran:**
- One RunPod pod (cpu3c, AMD EPYC 9965, 32 vCPUs, $0.96 an hour) at `e53a4f6`, 3.8 hours a run. It cost about $3.90,
  within the $5.76 cap.
- It launched at 20:26 UTC on the third night try, so the fallback to this machine was not used. The campaign pulled
  every run and the pod deleted itself.
- The data are at `4b5b4d8`. The outcome is in `docs/prereg/stage4c.md`, "The pilot's outcome".

### A. Measured
1. **Neither mode meets the pilot's rule.**
   - Uniform validates at 0.149 and fourier1 at 0.160.
   - Neither survives any of the 24 validation starts.
   - Both are below the GA's amended pilot (0.155 and 0.241), so prediction 2 fails. Prediction 3 holds.
2. **The fourier1 run built working cells while shaded,** peaking at 0.565, and lost most of them as the shading went and
   the gain fell, as the GA's runs did.
3. **The uniform run built little while shaded** (peak 0.494, mean 0.266, against the GA's 0.533). The second check's
   uniform run, on another seed, climbed to 0.575 over generations 16–25, so the seed matters and one run cannot say
   how much.
4. **While the gain fell, the uniform population went still and stayed still.**
   - The median equalled the best.
   - The step size grew to about 0.3 on that plateau.
   - Its champion barely beats (mean beat 0.001).
5. **Validation never moved in either run:** between 0.135 and 0.160 at all 20 validations.

### B. Reading
1. **A stronger search did not help.** Six pilot runs, two per pilot, now share one shape:
   - stage 4b's pilot and its amended pilot, with the GA;
   - this pilot, with CMA-ES.

   Every run builds or half-builds a working cell where the world is generous. It loses that cell as the economy
   tightens, and ends at or near the still cell's level in stage 4a's world. The one exception is the GA's fourier1
   amended run, at 0.241.
2. **The obstacle is the step from a working cell to a thrifty one.** The cells both searches build find the light but
   beat too much for stage 4a's economy. As the economy tightens, a cell that does less ranks better, so selection runs
   toward stillness. Neither search crossed from spending to thrift.
3. **A flat landscape defeats CMA-ES's adaptation.** On the uniform plateau, with each ranking resting on 8 noisy
   training starts, its step size widened instead of narrowing. It ended sampling near-random genomes, as in the first
   local check.
4. **Q1 stays unanswered.** There is still no cell to test against B8, so the strong sense is neither shown nor refuted.
   The weak sense stands from stages 1b and 3b (D9, D11).

### C. Decisions this surfaces (the owner's)
1. **A probe of thrift first (recommended).** It asks why the working cells fail before buying another search.
   - **The cells:** stage 3b's two working champions (uniform 2203, fourier1 3202).
   - **The worlds:** the translucent world, at gain 1.0, 0.8, 0.65 and 0.55 of the cave's, the last being stage 4a's world.
   - **Measured** beside B5 and B8 on the same starts:
     - where they die;
     - how much of the day they beat;
     - the light earned per unit of effort.
   - **What it shows:** whether they fail by spending (a small change, within a search's reach) or by finding too little
     (a different behaviour).
   - **Cost:** about an hour on this machine, nothing on RunPod. It needs a small probe script, with its own tests.
2. **Seed from working cells.**
   - **The run:** CMA-ES with its first mean at a stage 3b champion and a small first step, in the translucent world
     while only the gain falls (50 generations), then 100 generations in stage 4a's world.
   - **What it asks:** the narrow question every pilot has stalled on.
   - **The trade-off:** it no longer evolves from random wiring, so a cell it finds would answer Q1 only for staged
     evolution.
   - **Cost:** one pod, about 3 hours, about $3, at most about $4.50. It needs a small build: a run that starts from
     given genomes.
3. **Run the GA's fourier1 line on** from its checkpoint (D19 C3).
   - It is the only evolved cell above the still cell in this world.
   - Its champion stopped improving after generation 160.
   - About $3.20.
4. **Stop stage 4 here and record:** two searches and three paths do not reach a working cell in stage 4a's world from
   random wiring.

The balance is $18.22. A pod not of this project (`lattice-lab-census-4d`) is drawing $0.96 an hour from it, and was
left alone.

**Impact:** this entry; `docs/prereg/stage4c.md` ("The pilot's outcome"); `docs/data/stage4c/pilot/`.

## D21 — The owner's decision on D20: the thrift probe first; its plan and predictions, before it runs

**Date:** 2026-11-05  
**Why:** the owner on D20 C: "Agree, go", the recommended option 1.

### Decided
1. **The thrift probe runs here,** before any further search. It asks why the working cells die in stage 4a's world:
   by spending, beating more than the light they find repays, or by finding too little light.
2. **Nothing on RunPod.**

### The probe (`experiments/stage4_thrift.py`), written before it runs
- **The cells:**
  - stage 3b's two working champions, uniform 2203 and fourier1 3202, as they are;
  - beside them B0, B5 (τ 3 s) and B8 (τ 10 s), stage 4a's choices.
- **The worlds:** stage 3's translucent pool, with the mouth fixed and sweeping, at 1, 0.8, 0.65 and 0.55 of the cave's
  photosynthetic gain.
  - The fixed mouth at 1 is the champions' home, the world stage 3b tested them in.
  - The sweeping mouth at 0.8 and 0.65 is the gain's fall along stage 4b's path.
  - The sweeping mouth at 0.55 is stage 4a's world.
- **Free beating, the probe's lever.** Each cell runs twice in each world: as the world is, and with beating free
  (c1 = 0).
  - No cell senses its reserve, so free beating leaves every move the same while the cell lives (tested); only what
    beating costs is gone.
  - A cell that still starves with beating free found too little light.
- **Starts:** fresh starts 1–100 at seed 23, the same in every world, with shared noise.
- **Measured per start,** over the ticks the cell lived:
  - the light it soaked per daylight tick;
  - its beat by day and by night;
  - survival and fitness;
  - when it died, and whether by night.
- **Context:** the light a still cell must soak on average over the daylight to pay a day's resting cost. It is 0.33 at
  the cave's gain and 0.61 at 0.55.

### The verdict, per champion in stage 4a's world
| survival with beating free | the verdict | what it would mean |
|---|---|---|
| at least 80% | **spending** | it finds enough light; thrift is the missing part, a change a search might make |
| below 50% | **finding** | even beating for nothing it starves; it needs to find more light, a different behaviour |
| between | **both** | |

### Predictions (written before the run)
1. **At home, each champion survives within 15 points of stage 3b's test:** U2203 50%, F3202 63%.
2. **In stage 4a's world, with beating free, both champions survive fewer than half the starts.** Both verdicts are
   "finding". In stage 4a's checks they beat 2.7 and 3.7 times as much as B8, but soaked about a third of its light.
3. **In stage 4a's world each champion soaks less than half B8's light per daylight tick lived.**
4. **For each champion, the gain's fall to 0.55 costs more survival than the sweep does at the cave's gain.**

**Cost:** about 10 minutes here with 16 workers, from a clean tree with warnings as errors.

**Impact:** this entry; `experiments/stage4_thrift.py`, `tests/test_stage4_thrift.py`; next, `docs/data/stage4/thrift/`
and the probe's outcome.

## D22 — The thrift probe: the working cells die by finding too little light, not mainly by spending

**Date:** 2026-11-05  
**Why:** D21, the owner's choice of the thrift probe.  
**Ran:**
- `experiments/stage4_thrift.py` at `b085920`, from a clean tree with warnings as errors. It took 9 minutes here with
  16 workers.
- The data are at `2d97f91`, in `docs/data/stage4/thrift/`.

### A. Measured
Survival is shown as paid / free: with beating at the world's cost, and with beating free. The light is P(I) soaked
per daylight tick lived; the beat is the mean by day.

| world | cell | survival, paid / free | light per daylight tick | beat by day |
|---|---|---|---|---|
| home: the mouth fixed, the cave's gain (a still cell breaks even at 0.33) | B8 | 100% / 100% | 0.750 | 0.138 |
| | B5 | 91% / 93% | 0.649 | 0.097 |
| | U2203 | 50% / 54% | 0.345 | 0.348 |
| | F3202 | 64% / 80% | 0.434 | 0.657 |
| stage 4a's: the mouth sweeping, 0.55 of the gain (break-even 0.61) | B8 | 90% / 93% | 0.596 | 0.099 |
| | B5 | 79% / 84% | 0.537 | 0.073 |
| | U2203 | 12% / 43% | 0.314 | 0.271 |
| | F3202 | 0% / 19% | 0.287 | 0.538 |

1. **The verdict is "finding" for both champions.** With beating free, in stage 4a's world, U2203 survives 43% of the
   starts and F3202 19%, both below D21's 50%.
2. **The champions find about half of B8's light in every world:** between 0.40 and 0.58 of it per daylight tick
   lived, across all eight worlds. Their light hardly changes with the gain, since no cell senses its reserve.
3. **Spending is a real but smaller part.**
   - Beating free adds 31 points of survival to U2203 and 19 to F3202 in stage 4a's world, but leaves both below half.
   - By day they beat 2.7 and 5.4 times as much as B8, for half its light.
   - U2203 also beats at night, 0.10, when there is nothing to find.
4. **The gain's fall kills them, not the sweep.**
   - At the cave's gain, the sweep costs U2203 2 points of survival and F3202 24.
   - The fall to 0.55 with the mouth fixed costs them 42 and 63.
5. **The predictions:**

| prediction | outcome |
|---|---|
| 1. at home within 15 points of stage 3b's test | ✓: 50% and 64% |
| 2. with beating free, both below half in stage 4a's world | ✓: 43% and 19% |
| 3. less than half of B8's light in stage 4a's world | ✗ narrowly: U2203 0.53 of B8's, F3202 0.48 |
| 4. the gain's fall costs more than the sweep | ✓ |

### B. Reading
1. **The working cells fail mainly by finding too little.** Thrift alone would not save them: with beating free, most
   still starve. To live in stage 4a's world a cell must find light nearly as well as B8; stage 3b's champions find
   about half as much, even at home.
2. **This is why every pilot had the same shape (D20 B1).** A still cell breaks even at 0.33 at the cave's gain, and
   at 0.61 at 0.55. A cell finding half of B8's light lives on about half the starts in the generous world and dies as
   the gain falls.
   - Even at home, where half of them died, the champions' search did not find a better finder.
   - No search here has made a cell that finds more than about half of B8's light, in any world.
3. **Seeding from these cells (D20 C2) would need the search to double their light while the economy tightens.** That
   is the step every pilot failed, so it is unlikely to work.
4. **The open question is whether this cell can find light as well as B8 at all.** Either the cell is the limit, or the
   searches are. Nothing so far tells them apart.

### C. Decisions this surfaces (the owner's)
1. **A representation check: teach a cell B8's behaviour directly (recommended).**
   - **How:** fit a cell's genome so that its beats match B8's on B8's recorded senses, with CMA-ES on that match rather
     than on survival. Then run the cell in stage 4a's world beside B8.
   - **If it matches B8:** the cell can carry a good finder and the searches are what fail. Evolution can then start
     from it, and the strong sense gets a fair test: can the interacting parts improve on the best simple rule?
   - **If it cannot:** the cell's design is the limit, and that is the next thing to change.
   - **The trade-off:** a cell started from B8 no longer evolves from random wiring.
   - **The risk:** a match on recorded senses may drift once the cell's own moves change what it senses. The closed
     run in the world is the judge.
   - **Cost:** a short draft and a build, then a check here. Any RunPod pilot after it would be costed first.
2. **Seed from the champions** (D20 C2): about $3, now expected to fail.
3. **Stop stage 4 here and record** what it shows: the world has room, and the evolved cells find about half the light
   it takes to use it.

**Impact:** this entry; `docs/data/stage4/thrift/`.

## D23 — Stage 4d: this fit did not put B8 in the cell; whether the cell can hold it stays open

**Date:** 2026-11-05  
**Why:** the owner's "Agree with 1, proceed" on D22, then "go with the runpod" and "Ok switch to the new Pod now".  
**Ran:**
- **The first run, here** at `758c8e5`, 12 workers per mode: it crashed the host at 11:59 UTC, 26 minutes in, and left
  nothing (see A1).
- **Two RunPod pods:** `e4df26b` on an EPYC 7713, then `8688994` on an EPYC 7702P resuming from the first's checkpoints.
  About $2.82 in all. The fit's code is the same in both.
- The data are at `af5a563`. The plan, every note on the run and the outcome are in `docs/prereg/stage4d.md`.

### A. Measured
1. **This work crashed the host.** The two runs tripped the CPU's thermal limit.
   - In 23 logged boots, the reset register's thermal bit is set only after this crash and after the freeze of 10-27. It
     is not set after the freeze of 10-23.
   - The CPU holds 98°C under sustained load whatever the number of workers (4 and 8 in all were tried), as October's traces
     show too. Fewer workers do not cool it. So the standing limit of 24 workers is not safe on this machine.
   - The run moved to RunPod. Fits now checkpoint and resume, and a stopped and resumed fit is the same bits (tested).
2. **The verdict is "does not" in both modes.** The judged cells close -0.003 and -0.022 of the gap from B0 to B8.
   They score 0.142 and 0.135 against B8's 0.555, and survive no start.
3. **The match stalled at about 0.31 in both modes,** with the step size collapsed long before generation 8,000.
4. **No candidate survived a single start in any of the 128 validations.** The fit's rule judged early, nearly idle cells,
   since nothing beat them in the world.
5. **In the uniform mode a closer copy did worse in the world** (correlation -0.91 over the validations): 0.145 at a match
   of 0.16, 0.109 at 0.31. Fourier1 shows no such link (-0.11).
6. **Held-out and training matches agree** (0.150 and 0.158, 0.171 and 0.173), so this is not overfitting.
7. **Predictions 1, 2 and 4 fail; 3 holds.** I expected at least half the gap in the fourier1 mode. It closed none.

### B. Reading
1. **This does not answer D22's question.** Under `stage4d.md` §5, a low match means the fit failed before the world had
   a say. Stage 4d shows that CMA-ES on the beats could not put B8 in the cell. It does not show that the cell cannot
   hold B8.
2. **Copying a third of B8 is no use.** Running at the wrong moments costs energy and finds nothing, which fits D22: this
   world pays only for finding light nearly as well as B8.
3. **One explanation worth testing, not yet tested: the cell cannot read light relative to its level.**
   - B8 compares the light with its own recent average, and takes a direction from a ratio. Both work at any brightness.
   - The cell takes in its gain times the light, through sigmoids that saturate, with no gain control. The light runs over
     three orders of magnitude here (0.01 to 10), and the changes B8 acts on are about 2% a tick.
   - It would also account for the evolved cells' half measure of the light. That is a hypothesis, not a finding.

### C. Decisions this surfaces (the owner's)
1. **A stronger fit: gradient descent through the network (recommended).** The same record, the same cell and the same
   judge, with the fit changed.
   - **Why:** matching a known signal is what gradients do well, and CMA-ES has no gradient. It is the direct test D22 asked
     for: if the cell can hold B8, this should show it.
   - **If the match climbs and the gap closes:** the cell can hold B8 and the searches are what fail. Evolution can then
     start from that cell, as D22 C1 planned.
   - **If it stalls too:** the cell is the likely limit, and option 2 follows.
   - **Cost:** a short draft and a build, then one process on one core here, or a small pod if it needs more.
2. **Give the cell relative sensing,** a compressed or adapting input, then refit. It tests B3 directly and it is what
   real cells do, but it changes the organism, so it needs its own draft and new checks.
3. **Stop stage 4 here and record** what it shows: the world has room, and neither evolution nor fitting has put a good
   finder in this cell.

**Impact:** this entry; `docs/prereg/stage4d.md`; `experiments/stage4d.py`, `tests/test_stage4d.py`; `cloud/launch_phase.sh`
(`RESUME=1`); `docs/data/stage4d/fit/`.

## D24 — The owner's decision on D23: write the cell by hand

**Date:** 2026-11-07  
**Why:** the owner asked whether a new approach, frontier language models reading and writing a network's weights
directly, could help with a model this small, then: "Yes draft away".

### Decided
1. **Stage 4e: a cell written by hand, weight by weight, to do B8's job in stage 4a's world.** It replaces D23's options
   for now. It tests the same open question more directly: can this cell do what B8 does?
2. **The draft** is `docs/prereg/stage4e.md`. Its open points (the budget of world checks, the order of the modes,
   open-loop probes) are the owner's, before any weight is written.

### The reasons, from the draft
1. **The precedent:** MIT CSAIL's "Weight-Space Programming" (about 2 November 2026; a blog post, not peer-reviewed). A
   language model wrote a 17,000-weight game policy by reasoning that far outscored the policy-gradient search, and
   repaired others, within a budget of about 50 test runs. That is this project's situation: a good policy exists, B8,
   and the searches do not find it.
2. **The cell is small enough to reason about whole:** 103 or 135 numbers.
3. **Writing it exposes three constraints of the wiring** that may block B8, each checked in the code:
   - the core learns of the light only through the beats;
   - the wall shares one time constant;
   - there is no gain control.

   A failed attempt would say which one blocked it, where a stalled fit says nothing.

**Impact:** this entry; `docs/prereg/stage4e.md`; next, the owner's answers, then the build.

## D25 — Stage 4e: neither hand-written cell does B8's job; the notebooks point at the cell's wiring

**Date:** 2026-11-07  
**Why:** D24, the owner's answers ("1. ok 50, 2. agree 3. agree. 4. go").  
**Ran:**
- The tool: `experiments/stage4e.py`, committed before each check.
- The data:
  - fourier1 at `30470ef`: 11 designs, 170 probes, 5 checks;
  - uniform at `f0c9e2f`: 2 designs, 34 probes, 1 check.
- The outcome is in `docs/prereg/stage4e.md`.
- One process on this machine; nothing on RunPod.

### A. Measured
1. **Both verdicts are "does not".** The written cells score 0.152 (fourier1) and 0.149 (uniform) against B0's 0.156 and
   B8's 0.554, on 100 fresh starts.
2. **All six world checks sat at B0's level** (0.136–0.144 against 0.148), whatever the mechanism:
   - B5's comparator;
   - a lock-in dither;
   - higher gain;
   - a ring bump.
3. **Three blockers, each quantified in the notebooks:**
   - **The cell senses only through its beats.** Any move floods the sum the core reads 20–100 times beyond the far-field
     light it gained, so nothing remembers light across a move. Seen in the world: B5's behaviour in probes became
     undirected motion (check 5).
   - **It has no gain control.** Covering the bright light the economy demands caps the gain near 2.5, where far-field
     light reads almost like night. Raising the gain saturates the wall in bright light.
   - **Eight core neurons** are too few for a read-then-run design that keeps its memory clean.
4. **Predictions 1 and 3 fail; 2 and 4 hold.**
5. **The evolved cells did better than mine:** stage 3b's uniform champion reached 42% of starts in stage 4a's checks;
   my best reached 21%, and the judged cells sit at B0's level.

### B. Reading
1. **This is the strongest evidence yet that the cell is the limit, not only the searches.**
   - Two searches (D18–D20) and a fit (D23) stalled.
   - Writing by hand stalled on the same three parts of the wiring, at every attempt.
   - It remains weaker evidence than a success: my design skill is in the result too.
2. **The far field decides this world.** Every validation start begins far from the mouth, where B8 relies on comparing
   light across its own moves and on exact relative sensing. This cell can do neither, for reasons in its wiring.
3. **The strong sense cannot be tested with this cell in this world.** The cell cannot reach the bar, by evolution, by
   fitting or by hand, so whether interacting parts beat every simple rule is not reached.

### C. Decisions this surfaces (the owner's)
1. **Change the cell, aimed at the blockers (recommended).** Two changes, each with a clear test:
   - **Relative sensing.** The wall senses light relative to its own recent level, an adapting input, as real
     photoreceptors do. This answers constraint 3.
   - **Sensing apart from beating.** For example, the core reads the wall neurons' states rather than their beats, or a
     sensor layer sits between the light and the wall. This answers constraint 1.

   Either changes the organism, so each needs a draft, new checks, and then the hand-writing test again, cheaply, before
   any evolution. Relative sensing first: it is one change at the input, and the dither notes say the information is
   there.
2. **Stop stage 4 here and write it up:** the world has room, and this cell, as wired, cannot use it, by search or by hand.
3. **More hand-writing on this cell,** with 94 checks left. Not recommended: the blockers are structural.

**Impact:** this entry; `docs/prereg/stage4e.md`; `experiments/stage4e.py`, `tests/test_stage4e.py`; `docs/data/stage4e/`.

## D26 — The owner's decision on D25: change the cell, relative sensing first

**Date:** 2026-11-07  
**Why:** the owner on D25 C: "Agree, 1, proceed".

### Decided
1. **Stage 5: the cell senses light relative to its recent level.** One adaptation level for the whole wall, an average
   of the light it senses; each node's input is the log of its light over that level, with a floor.
   - **What it answers:** no gain control, and no memory across motion. B5's comparison then happens in the sensor, which
     the cell's own runs cannot flood.
   - **What it leaves:** eight core neurons.
   - Sensing apart from beating waits for this change's result.
2. **The plan** is the draft `docs/prereg/stage5.md`:
   - 5a, checks before any writing;
   - 5b, stage 4e's hand-writing test on the new cell;
   - then evolution, as the owner's call.
3. **It proceeds on the draft's defaults** (its §7), open to the owner's change.

**Impact:** this entry; `docs/prereg/stage5.md`; next, the build and the 5a checks.


## D27 — Stage 5b: with relative sensing, a hand-written cell carries B8 (fourier1, narrowly); the uniform cell partly

**Date:** 2026-11-10  
**Why:** D26; `docs/prereg/stage5.md` §4. The owner, along the way: "pick up from here"; "carry on with the analysis and
s08"; "option 2" (a bounded push for 0.9, ~3 designs or checks) and "commit the data now"; "option 2, go ahead" (one more
design and check before the judge); "start the uniform mode"; "option 1" (a bounded uniform push, then the judge).  
**Ran:**
- The tool: `experiments/stage5b.py` over `experiments/stage4e.py`; the probe log keeps each probe's means (`39a97ab`).
- A calculator, not the world: `experiments/stage5b_walk.py` (`55b5600`), a radial walk in the cave's 1/d² field.
- The data, committed during the mode at the owner's request, the judges at `fecfb65` (fourier1) and `2ebe244` (uniform):
  - fourier1: 16 designs, 5 checks;
  - uniform: 8 designs and benches, 2 checks.
- One process on this machine; nothing on RunPod.

### A. Measured
1. **fourier1: "carries B8", narrowly.**
   - Design 16 on 100 fresh starts (seed 29): 0.527 (survival 84%) against B8's 0.563 (91%) and B0's 0.163.
   - Share of the gap closed: 0.909, 95% interval [0.850, 0.965]. The verdict reads the point share, and the interval
     reaches below 0.9.
   - It does not beat B8. It is above B8 on 50 of 100 starts; 9 starts die only for it, 2 only for B8, 7 for both.
   - On the 24 validation starts it closed the whole gap (check 5): the drop is the cost of choosing among five checked
     designs on the same starts.
2. **uniform: "partly".** Design 6: 0.410 (36%); share 0.618 [0.565, 0.670]. Above B8 on 7 of 100 starts; 55 die only
   for it.
3. **All four predictions hold:**
   - 1, fourier1 at least partly;
   - 2, it does not beat B8;
   - 3, uniform at least a quarter of the gap and less than fourier1;
   - 4, half the gap on the validation starts within 15 checks (at check 2).
4. **What the world asks.** Every failure in the checks was the same skill: crossing the dark pool.
   - The mouth sweeps 120° along the edge in a day, so each dawn the light rises up to ~8,000 R away.
   - Waiting for the sweep takes ~9 h, and a full reserve lasts ~5 h after a night.
   - Running at the mouth from 6,000 R raises the light ~0.25% a tick, against ~10% sensor noise per node.
5. **What carried B8's job in the fourier1 cell,** found one notebook entry at a time:
   - **Relative sensing,** stage 5's change.
   - **An efference copy matched to the wall's response:**
     - in time: a core neuron with the wall's time constant;
     - by light level: its bias set through a dimness neuron read from SL;
     - in size: a twin copy once the drive grew.
   - **An exploring rhythm:** a relaxation oscillator (R2 bistable, Q slow) that runs often in dim light and rarely in
     bright.
   - **A rise detector** (R1) that holds a climbing run and ends a falling one.
   - **A drive strong enough** to swim at 0.6–0.9 of v_max in dim light. The calculator showed design 9 decided nearly
     as well as B5 but swam at 0.34–0.45 of v_max.
   - All 8 core neurons are used.
6. **The uniform cell.**
   - A run is a ring bump placed by noise, held by ring links and a global inhibitor (G).
   - Each problem was found and fixed in turn:
     - ringing: a slower wall;
     - slow symmetry breaking: stronger ring links;
     - bumps outliving the drive: the copy ending each bump;
     - all-on locks: a fixed-bias copy;
     - a copy that cannot follow a bump whose size triples with the light: G's share of the copy.
   - Its best checked cell explores heavily and with little selectivity in dim light. It finds the light, then neither
     follows the sweep nor keeps its reserve. A cleaner copy explored less and did worse (check 2: 0.31 of the gap).
7. **Process, disclosed in the notebooks:**
   - Most probes ran through scratch helpers calling the tool's probe function and bypassed `probes.log`.
   - The scratch calculator used a falloff of 750 R where the world uses 600; a dated correction gives the committed
     calculator's numbers, and the ranking held.
   - The copies' calibrations were single least-squares calculations against computed or measured wall responses; no
     automated search over behaviour.

### B. Reading
1. **With relative sensing, the cell can do B8's job.** D25 named the wiring as the limit: senses only through beats, no
   gain control, eight neurons. Relative sensing removed the first two, and a hand-written fourier1 cell then closes ~0.9
   of the gap on fresh starts. In fourier1 mode, the cell is no longer what stops the strong sense from being tested.
2. **It took parts no search in stages 1–4 found:**
   - a copy calibrated by light level;
   - a relaxation-oscillator rhythm gated by dimness;
   - a strong drive.

   Whether a search can keep them, or improve on them from this start, is the question stage 4e's table sends next
   (§6: "evolution starting from this cell, with the strong sense as its question").
3. **Caveats:**
   - The interval reaches below 0.9, so "carries" is narrow.
   - My design skill is in the result.
   - Five designs were compared on the same 24 validation starts.
   - It still dies on 16 of 100 starts against B8's 9.
4. **The uniform cell is harder, not impossible.** Its front must be made by its own ring, and that bump fights the copy
   its comparator needs. It reaches "partly"; the next step does not need it.

### C. Decisions this surfaces (the owner's)
1. **Evolution starting from design 16 (recommended, as stage 4e's §6 sets for "carries").**
   - A draft first.
   - The question, the strong sense: can a search seeded at design 16 beat B8 in stage 4a's world?
   - The method: stage 4c's CMA-ES (or the GA) seeded at design 16, with no curriculum (it starts at the bar).
   - Its own checks:
     - the seed reproduces design 16's score;
     - removals and holds test whether the hand-written parts survive.
   - The cost (local, one process, or RunPod) to be estimated in the draft.
2. **Write up stages 4 and 5 and merge `stage4` into `main`.** The branch holds stages 4a–5b and has been unmerged since
   D16.
3. **More hand-writing for the uniform mode,** with 48 checks left. Not recommended: the fourier1 result answers stage
   5's question, and the uniform cell's difficulty is in its bump, not its sensing.

**Impact:** this entry; `docs/prereg/stage5.md` (5b's outcome); `experiments/stage5b.py`, `experiments/stage5b_walk.py`,
`tests/test_stage5b_walk.py`; `docs/data/stage5b/`; `README.md` status.

## D28 — The owner's decision on D27: a search from design 16; the start is narrow, and the draft sets its step by a probe

**Date:** 2026-11-11  
**Why:** the owner on D27 C: "Go with 1" (evolution starting from design 16, a draft first).  
**Ran:** `experiments/stage5c_probe.py` (code `e473dc3`, part 2 `7b5a0bf`), seed 31, one process on this machine, from a
clean tree with warnings as errors; data in `docs/data/stage5c/probe/`. A design probe for the draft, not a result.

### A. Measured
1. **Design 16 stands only very small changes.** 48 neighbours a step size, every gene moved at once, on 8 fresh starts
   (design 16 0.587, B8 0.589, B0 0.179):

   | step (share of each range) | share of the gap kept | survival |
   |---|---|---|
   | 0.002 | 0.93 | 92% |
   | 0.005 | 0.63 | 57% |
   | 0.01 | 0.27 | 23% |
   | 0.02, the GA's mutation | 0.10 | 7% |
   | 0.05, stage 4c's first step | −0.04 | 1% |
2. **8 training starts rank the closest neighbours weakly.** The same neighbours on 8 more starts: the two sets of starts
   correlate +0.42 at step 0.002 and +0.92 at 0.005, where half the neighbours are broken.
3. **The selected half does not beat design 16** on the second starts at either step (0.516 and 0.497 against 0.538).
4. **Cost:** a batch of 48 cells takes 23 s on one core here, so a generation is about 6 core-minutes, as in stage 4c.

### B. Reading
1. **The start is a narrow peak.** The searches of stages 4b and 4c, at their own step sizes, would have made almost
   only broken cells from it. This fits D27 B.2: the design rests on calibrated parts.
2. **A search from here is a fine local one.** Its first step has to be about a tenth of the GA's, and at that size
   the ranking is noisy. Whether it can climb is what the pilot shows.

### C. Decided
1. **Stage 5c is drafted:** `docs/prereg/stage5c.md`.
   - Stage 4c's CMA-ES with its mean started at design 16, in stage 4a's world throughout, fourier1 only.
   - The pilot runs the first steps 0.002 and 0.005 side by side; its rule is that a run holds the start.
   - Validation and the test are on fresh starts (seeds 32 and 33); design 16 is tested as a cell beside the champions.
   - Predictions: the search holds and polishes the design, and no champion beats B8.
2. **Open for the owner** (the draft's §12): the search and the pilot's second run, fourier1 only, the criteria, and the
   pilot pod's cost (at most $5.04 on cpu5c, or $5.76 on cpu3c).

**Impact:** this entry; `docs/prereg/stage5c.md`; `experiments/stage5c_probe.py`, `tests/test_stage5c_probe.py`;
`docs/data/stage5c/probe/`; `README.md` status.

## D29 — Stage 5c: a search from the hand-written cell beats B8 (2 of 3 champions); the strong sense shown, from a designed start

**Date:** 2026-11-12  
**Why:** D28; `docs/prereg/stage5c.md`. The owner: "i approve all 4" (the draft and the pilot's pod), then "Go" (the
confirmatory runs).  
**Ran:**
- The pilot (code `17d6766`): two runs on one cpu3c pod, first steps 0.002 and 0.005; about $3.50.
- The confirmatory runs (code `055ed05`): seeds 3601–3603 at first step 0.005, one cpu5c 16-vCPU pod each; about $5.90
  with a slow pod that was stopped (the draft's dated note).
- The test (code `dbd83f0`): here, one process, 70 minutes, 100 fresh starts at seed 33.
- Stage 5c on RunPod: about $9.40.

### A. Measured
1. **Q1 holds: 2 of the 3 champions beat B8 on fresh starts.**

   | cell | fitness | survival | less B8 [95%] |
   |---|---|---|---|
   | champion 3603 | 0.610 | 100% | +0.053 [+0.039, +0.068] |
   | champion 3602 | 0.593 | 96% | +0.035 [+0.016, +0.055] |
   | champion 3601 | 0.574 | 93% | +0.016 [−0.009, +0.040] |
   | B8 | 0.557 | 95% | |
   | design 16 | 0.537 | 82% | −0.020 [−0.042, +0.001] |

   The ceiling is 0.683; the champions claim 0.13, 0.28 and 0.42 of the headroom above B8.
2. **Q1b holds: all 3 improve on design 16** (+0.036, +0.055, +0.073, each interval above 0).
3. **The pilot:** both first steps held the start and climbed; most of the gain came within 40–50 generations; the step
   sizes stayed where they began (0.0020, 0.0042).
4. **Every part design 16 needs, the champions still need** (senses, core, core recurrence, slow core, the wall's time
   constant, the core's signals); the ring's links are needed by neither.
5. **The search moved every group of genes a little:** 0.8–1.0% of each range on average.
6. **The gain is survival and light:** 93–100% survive against design 16's 82% and B8's 95%; light soaked 0.262–0.283
   against 0.245 and 0.239. The champions beat more than B8 (0.055–0.066 against 0.039).
7. **Mechanism, as far as the instruments read it:** no cell reads the direction across its body. The champions' runs
   begin aimed at the mouth (onset bias about +0.5) with the direction intact, removed or mirrored; design 16's begin
   unaimed.
8. **Predictions:** 1, 2 and 5 hold. 3 and 4 fail: I predicted the search would polish the design without clearing
   design 16 by the criterion or beating B8.
9. **A scoring error of mine,** corrected before the outcome was written: the added summary misread the verdict column
   and first printed "Q1 False (0/3)". The first file is in `a21764a`; no measured number changed.

### B. Reading
1. **The strong sense is shown here, once, with its caveats.** In stage 4a's world a cell of interacting parts does
   better than every simple rule tried (B8, B5, B6), on fresh starts, in 2 of 3 runs.
2. **The caveats:**
   - The start was designed by hand. This shows the cell's parts can beat the best simple rule and that a search gets
     there from a designed start. It does not show such a cell emerging from nothing.
   - One spoke mode (fourier1), one world, one sensor (relative sensing, stage 5's change).
   - The third champion does not clear the criterion.
   - B8 is the best of the simple rules tried, tuned in stage 4a; another simple rule could sit higher.
3. **The search polished; it did not rebuild.** The champions are design 16 with every gene nudged about 1%, and they
   need the same parts. The peak the hand found was narrow (D28), and the improvement lay within reach of steps that
   small.
4. **What changed in behaviour is not explained yet.** Runs that begin aimed at the mouth without reading the direction
   across the body point to the comparison over time doing the aiming, but that is a guess until it is probed.

### C. Decisions this surfaces (the owner's)
1. **Explain the champions (recommended first):** a short probe of champion 3603 against design 16, as stage 3c did for
   stage 3b's: which nudged genes carry the gain, and how its runs come to start aimed. Local, one process.
2. **Write up stages 4 and 5 and merge `stage4` into `main`.** The branch has been unmerged since D16 and now holds the
   project's first positive result on the strong sense.
3. **Evolution from nothing on the relative-sensing cell:** stage 4c's search with its path, unchanged but for the
   sensor. This is the test the caveat asks for. A draft first; RunPod, about the pilot's cost to begin.
4. **A longer run from the champions,** to see how much of the headroom (0.126) a search can claim.

**Impact:** this entry; `docs/prereg/stage5c.md` (the answers, the pilot's and the test's outcomes);
`experiments/stage5c.py`, `protocell/cmaes.py` (a run may start at a genome), `experiments/stage4b.py` (its test takes a
world, seeds and extra cells), `tests/test_stage5c.py`; `docs/data/stage5c/`; `README.md` status.

## D30 — The owner's decision on D29: explain the champions first; the probe's plan and predictions, before it runs

**Date:** 2026-11-12  
**Why:** the owner on D29 C: "agree, proceed with 1".

### Decided
1. **A probe of champion 3603 beside design 16** (`experiments/stage5c_explain.py`): 100 fresh starts at seed 35,
   bootstrap at seed 36, stage 4a's world with stage 5's cell, one process here. A probe, as stage 3c's was: it
   explains a result and sets no criterion of the stage.
2. **Part A, the genes.**
   - For each of the seven groups of genes, design 16 given the champion's group, and the champion with design 16's
     group put back.
   - The line through the two cells, at 0.25, 0.5, 0.75 and 1.5 of the way.
   - The other two champions; the cosines between the three champions' moves away from design 16; a cell at their
     mean move.
3. **Part B, the movement** of design 16 and the champion, with stage 3c's observer: by light band, the time parked,
   running and idle, the speed toward the mouth, and the runs. Each onset also keeps the idle ticks before its run:
   fewer than 10 makes it a run **resumed**, otherwise **fresh**.
4. **Part C, the network alone,** with noise: how much each cell runs in steady light at five levels, and while the
   light rises and falls by 0.25% a tick.

### Predictions (written before the probe runs)
1. **The gain is spread:** at most one group, given to design 16 alone, carries half of the gain or more.
2. **The line is smooth:** halfway along it the cell scores at least design 16 and at most the champion plus 0.01.
3. **The champions moved the same way:** each pair's cosine is above 0.17 (two standard deviations for unrelated moves
   in 135 genes), and the cell at their mean move scores at least the worst champion.
4. **The aimed onsets are runs resumed, not runs aimed.** A climbing run that flickers and resumes is counted as a new
   onset already pointing up the light. The champion's fresh onsets in light 0.3–3 have a bias within 0.15 of 0.
5. **In dim light (0.01–0.1) the champion runs for more of the time than design 16:** the gain is a faster crossing of
   the dark pool, where design 16's deaths were (D27 A.4).

**Impact:** this entry; `experiments/stage5c_explain.py`, `tests/test_stage5c_explain.py`; `experiments/stage4e.py`
(a probe may take a genome); next, the run and D31.

## D31 — The explaining probe: the search made the cell bolder in the dark and steadier on a rise, mostly through the core's links

**Date:** 2026-11-12  
**Why:** D30.  
**Ran:** `experiments/stage5c_explain.py` (code `003da5e`), seed 35, 100 fresh starts, one process here, 18 minutes, from a
clean tree with warnings as errors; data in `docs/data/stage5c/explain/`. A probe, not a criterion.

### A. Measured
1. **The result repeats on a third set of starts.** Design 16 0.528 (82% survive), B8 0.531 (85%); champions 3601
   0.555, 3602 0.584, 3603 0.605 (100%). Champion 3603's gain over design 16 is +0.077 [+0.055, +0.101].
2. **The genes: the core's links carry most of it, and the rest only works together.**

   | group of genes | design 16 given the champion's group | the champion with design 16's group back |
   |---|---|---|
   | the core's links | +0.050 [+0.034, +0.068], 0.65 of the gain | keeps 0.28 of the gain |
   | the core's biases | −0.012 | keeps 0.57 |
   | the spokes in | −0.038 | keeps 0.86 |
   | the spokes out | +0.008 | keeps 0.92 |
   | the wall | +0.010 | keeps 0.90 |
   | the core's time constants | +0.006 | keeps 0.92 |
   | the cilium angle | −0.027 | keeps 0.99 |

   - The biases and the spokes in hurt design 16 when given alone, yet the champion loses by having them taken back:
     they fit the champion's links, not design 16's.
3. **The line between the two cells is smooth:** +0.034 at a quarter of the way, +0.048 at half, +0.081 at three
   quarters, +0.077 at the champion, +0.052 at half as far again. The search stopped near the top of its own slope.
4. **The three champions moved the same way.** Their moves' cosines are 0.29, 0.20 and 0.19, where unrelated moves
   would give 0 ± 0.09. A cell at their mean move scores 0.601, level with the best champion.
5. **The movement, in the world:**

   | | design 16 | champion 3603 |
   |---|---|---|
   | dim light (0.01–0.1): share of time running | 41% | 61% |
   | dim light: speed toward the mouth (R a tick) | 0.44 | 0.83 |
   | dim light: a run's mean length (ticks) | 16 | 36 |
   | dim light: share of its life spent there | 5.7% | 3.7% |
   | light 1–3: share of time running | 19% | 11% |
   | light 5 and above: share of time running | 14% | 8% |
   | light 5 and above: share of its life spent there | 18.7% | 22.0% |
6. **The network alone** agrees:

   | | design 16 | champion 3603 |
   |---|---|---|
   | steady light 0.03: time running | 38% | 60% |
   | steady light 0.1 | 23% | 41% |
   | steady light 1 | 7% | 0% |
   | light rising 0.25% a tick, from 0.05 | 66% | 93% |
   | the same, from 1 | 62% | 93% |
   | light falling 0.25% a tick | 24%, 2% | 25%, 3% |
7. **The aimed onsets are real, not runs resumed.** In light 0.3–3 the champion's fresh onsets (after 10 or more idle
   ticks) have a bias of +0.57 (2,183 runs); its resumed ones +0.23 (660). Design 16's fresh onsets have none (0.00,
   4,951 runs). In dim light the champion's onsets lean away from the mouth (−0.22).
8. **Predictions:** 1, 2, 3 and 5 hold. 4 fails: I expected the aim to be an artefact of counting resumed runs.

### B. Reading
1. **What the search did, in behaviour:** three changes, all in the direction D27 A.4 named as the world's demand.
   - It explores more in dim light, with longer runs, so the dark pool is crossed about twice as fast.
   - It holds a rising run much more firmly.
   - It wanders less once the light is bright, so it stays in the best light longer.
2. **Where it did it:** mainly the core's links (the comparator, the rhythm and the copies are all there), with the
   biases and the spokes in retuned to match. The change is a direction in gene space that three independent runs
   share, and its slope is smooth. This is a retuning of the hand-written mechanism, not a new one.
3. **How fresh runs begin aimed is not shown.** The stage's test found the bias unchanged with the direction across the
   body removed or mirrored, so the body does not read it. A cell that follows a rise this firmly could turn a small
   drift toward the mouth into a run, which would aim its onsets by time alone. That is a guess; the lean away from
   the mouth in dim light is not explained by it.

### C. Decisions this surfaces (the owner's)
1. **Write up stages 4 and 5 and merge `stage4` into `main` (recommended now).** The result has held on two fresh sets
   of starts and has a behavioural account.
2. **Evolution from nothing on the relative-sensing cell (recommended next):** the test the result's main caveat asks
   for. A draft first; RunPod, on cpu5c 16-vCPU pods, one run each.
3. **A short probe of the aimed onsets:** the light's change in the ticks before each fresh onset, set against its
   direction. Local, minutes. It would settle B.3.
4. **A longer run from the champions,** or from the cell at their mean move.

**Impact:** this entry; `docs/data/stage5c/explain/`.

## D32 — The owner's decision on D31: the write-up and the merge now, then evolution from nothing

**Date:** 2026-11-13  
**Why:** the owner on D31 C: "Agree, continue as suggested".

### Decided
1. **Stages 4 and 5 are written up:** `docs/stages-4-5.md`, from this log and the data; it adds no result.
2. **`stage4` is merged into `main`** (fast-forward; the branch held D16–D32).
3. **Next, a draft for evolution from nothing on the relative-sensing cell** (D31 C2), on a new branch. The probe of
   the aimed onsets (C3) and a longer run from the champions (C4) stay open.

**Impact:** this entry; `docs/stages-4-5.md`; `README.md`.

## D33 — Stage 6: evolution from nothing, on the cell with relative sensing, finds B8's job (2 of 3 runs) and beats B8 once

**Date:** 2026-11-14  
**Why:** D32; `docs/prereg/stage6.md`. The owner: "Continue as recommended" (the draft and the pilot), then "Go on both"
(the fourier1 confirmatory runs and an extension of the pilot's run).  
**Ran:**
- The pilot (code `9e494e1`): one run per mode, a cpu5c 16-vCPU pod each; about $3.90.
- The confirmatory runs, fourier1 seeds 6301–6303, and the extension of seed 6102 to 400 generations (code `aa73029`):
  four such pods; about $7.50.
- The test (code `9615083`): here, one process, 100 fresh starts at seed 37.
- Stage 6 on RunPod: about $11.40.

### A. Measured
1. **fourier1, from random genomes** (the test; B8 0.538, design 16 0.509, stage 5c's champion 3603 0.596):

   | champion | fitness | survival | less B8 [95%] | share of the gap closed |
   |---|---|---|---|---|
   | 6301 | 0.588 | 99% | +0.050 [+0.032, +0.069] | 1.13 |
   | 6302 | 0.510 | 86% | −0.029 [−0.053, −0.004] | 0.92 |
   | 6303 | 0.165 | 0% | −0.373 | 0.00 |

   - **Q0 holds:** 2 of 3 carry B8.
   - **Q1 does not hold:** 1 of 3 beats B8.
2. **The uniform mode failed at the pilot,** as in stage 4c: its champion is the still cell.
3. **The sensor is what changed.** Stage 4c was this search, path and world on the old cell; its pilots ended at the
   still cell's level in both modes.
4. **More generations help.** The pilot's fourier1 run scores 0.489 at generation 200 and 0.573 at 400 (+0.035
   [+0.016, +0.054] over B8). This run was chosen for extending because it was climbing; it is descriptive.
5. **The evolved cells differ from the hand-written one:** they need their ring's links (0.17–0.33 lost without them),
   which design 16 does not use. Their fresh runs begin aimed at the mouth, as stage 5c's champions' do.
6. **Predictions:** 1, 2 and 5 hold; 3 and 4 fail. I predicted that no mode would carry B8 and no champion would beat
   it.
7. **An error of mine,** corrected before the outcome was written: the extension's champion shared the pilot's run name
   and was overwritten in the first test (`44855d9`); the test was run again with distinct names. The confirmatory rows
   are the same in both.

### B. Reading
1. **The main caveat of D29 is largely answered.** A cell that does the best simple rule's job emerges from random
   genomes in this world, in two runs of three, and one of those beats every simple rule tried. No part of it was
   written by hand.
2. **What remains of the caveat:**
   - The strong sense by the preregistered criterion (2 of 3 beat B8) is not met from nothing: one of three does, and
     the extended pilot run does, outside the criteria.
   - The search is unreliable: one fourier1 run in four (with the pilot) and the uniform run ended as the still cell.
   - One world, one spoke mode, one sensor; B8 is the best simple rule tried.
   - The path that eases the world in was designed by hand (stage 4b's amendment), as was the sensor.
3. **Stages 4b–4e read differently now.** The searches were not what failed there; the old cell's sensing was. With a
   sensor that adapts to the light's level, the same search gets through the same path.
4. **Evolution found another way to build it.** The evolved cells use the ring, which the hand design ignores. What
   that way is has not been read.

### C. Decisions this surfaces (the owner's)
1. **Merge `stage6` into `main` and add stage 6 to the write-up (recommended now).**
2. **Read the evolved cell (recommended next, local, free):** champion 6301 beside design 16 with the explaining
   probe's tools: what the ring does, and whether its runs are aimed the same way.
3. **How reliable is it, and does time close the gap? A preregistered stage 6b:** fresh fourier1 runs at 400
   generations, say five, asking how many carry and how many beat B8. About $3.50 a run on cpu5c 16-vCPU pods, about
   $18 for five.
4. **The uniform mode:** left as failed, or its own question later.

**Impact:** this entry; `docs/prereg/stage6.md` (the answers and outcomes); `experiments/stage6.py`,
`tests/test_stage6.py`; `experiments/stage4b.py` (runs that share a name); `docs/data/stage6/`; `README.md` status.

## D34 — The owner's decision on D33: the merge, the evolved cell read, and a reliability stage

**Date:** 2026-11-14  
**Why:** the owner on D33 C: "go on all" (items 1 to 3).

### Decided
1. **Stage 6 is added to the write-up** (`docs/stages-4-5.md`, now stages 4 to 6) **and `stage6` is merged into `main`.**
2. **The evolved cell is read:** champion 6301 beside design 16, with the explaining probe's tools; its plan and
   predictions come before it runs (D35).
3. **Stage 6b is drafted:** fresh fourier1 runs at 400 generations, asking how reliably evolution from nothing does B8's
   job and beats B8. The launch waits for the owner's cost confirmed against the draft's caps.
4. **Left for later:** the uniform mode, and a longer run from stage 5c's champions.

**Impact:** this entry; `docs/stages-4-5.md`; `README.md`.

## D35 — The reading probe's plan and predictions, before it runs

**Date:** 2026-11-14  
**Why:** D34, item 2; D31 C3 (the aimed onsets) is taken up in the same probe.

### Decided
1. **Four cells on 100 fresh starts at seed 39** (`experiments/stage6_read.py`), one process here: design 16, stage 5c's
   champion 3603, stage 6's champion 6301, and champion 6301 with its ring's links cut. A probe: it explains results and
   sets no criterion.
2. **For each onset, what came before it:**
   - the idle ticks before the run (10 or more makes it fresh, as D30);
   - the direction and the length of the run before that;
   - the change in the wall's mean light over the 10 ticks before the run began (within 2% is level).
3. **Read from these,** in light 0.3–3: the onset bias by the length of the rest; how far an onset's direction follows
   the previous run's; the bias by whether the light was rising, level or falling before.
4. **Beside them:** each cell's budget by light band, the three intact cells' networks alone, and their wall's genes.

### The idea being tested
A body keeps its heading while it rests: the turning noise is 0.05 rad a tick, so a heading lasts some hundreds of
ticks. A cell that holds a climbing run and cuts a falling one ends its climbing runs still pointing up the light. If it
then rests briefly, its next run begins aimed, with nothing read across the body. This replaces D31 B.3's guess (a
drift that makes the light rise).

### Predictions (written before the probe runs)
1. **Champion 3603's fresh onsets are aimed more after short rests (10–100 ticks) than after long ones (300 or more),**
   by more than 0.2.
2. **After short rests an onset follows the previous run's direction:** a correlation above 0.3, for both champions.
3. **The evolved cell does the same:** prediction 1's difference is also above 0.2 for champion 6301.
4. **The light was rising before fewer than 60% of either champion's fresh onsets:** the aim does not come from a rise
   just before the run.
5. **With its ring's links cut, champion 6301 runs for less of the time in dim light, and its fresh onsets lose at
   least half their bias.**

**Impact:** this entry; `experiments/stage6_read.py`, `tests/test_stage6_read.py`; next, the run and D36.

## D36 — The reading probe: the searched cell starts its runs on a rise; the evolved cell swims in circles and never rests

**Date:** 2026-11-14  
**Why:** D35.  
**Ran:** `experiments/stage6_read.py`, seed 39, 100 fresh starts, one process here, about 4 minutes a run, from a clean tree
with warnings as errors; data in `docs/data/stage6/read/`. A probe, not a criterion.
- It ran four times. The first run was D35's plan (code `a8fe09d`, data `81dbb7c`). Each later run added a measure the
  look before it had shown was needed, committed before it ran (`33cb5a3`, `baf5312`, `f8262de`); no earlier number
  changed. D35's predictions are scored on the plan's own measures.

### A. Measured
1. **On these starts:** design 16 0.536 (83% survive), champion 3603 0.612 (99%), champion 6301 0.601 (100%), champion
   6301 with its ring's links cut 0.270 (25%).
2. **How champion 3603's runs come to begin aimed** (light 0.3–3, fresh onsets):
   - **Its runs are aimed from their first tick** (+0.56 over 2,238 starts; design 16's 0.00 over 5,063). Almost no
     start dies in its first two ticks (33, and 5), so the aim is not an effect of counting only runs that last.
   - **It is not the heading kept from the last run.** Runs end pointing away from the mouth in both cells (design 16
     −0.4 to −0.7; the champion −0.4 to −0.5 before rests of 30 ticks or more), because a run is cut once the light
     falls. After rests of 100 ticks or more the next run points toward it
     (+0.57 to +0.61; design 16 +0.36 to +0.42).
   - **It is a rise before the run.** A resting cell creeps a little and turns at random. Over the 10 ticks before a
     fresh run the light on the wall changes by a few tenths of a percent, and an onset's direction follows that change
     (correlation +0.45 and +0.51):

     | | fresh runs begun while the light was rising | their onset bias | begun while falling | their onset bias |
     |---|---|---|---|---|
     | design 16 | 51% | +0.26 | 49% | −0.28 |
     | champion 3603 | 86% | +0.62 | 14% | +0.10 |
   - **So the hand-written cell starts runs whichever way it is drifting, and the searched cell starts them when its
     drift is climbing.** This is D31 B.3's guess, now measured, and it is why the goggles left the bias unchanged:
     nothing is read across the body.
3. **Champion 6301, evolved from random genomes, does not run and rest at all.**
   - By day it is running 92–93% of the time at every light level, at 5.2–6.4 R a tick (design 16 moves at 1.2–2.6).
     At night it is still (running 1%).
   - It turns as it goes: its body spins −0.23 rad a tick while its beating pattern creeps +0.15 the other way, about
     −0.08 net, a circle about every 77 ticks. Its cilium angle is −1.18 rad, and its ring's links are strong and
     one-sided (7.2 from one neighbour, 2.0 from the other); design 16's are zero.
   - It still closes on the light: 0.63 R a tick toward the mouth in dim light (design 16 0.39, champion 3603 0.81),
     falling to 0.01 in the brightest, where it circles in place. It spends 24.8% of its life in light 5 and above,
     the most of the three.
   - Alone, its network moves about three times as fast while the light is changing, up or down, as in steady light.
   - It made 5 fresh onsets in 100 lifetimes, so the run-and-rest readings do not apply to it.
4. **With its ring's links cut,** champion 6301 still runs 80% of the time but slower (3.9), turns differently (spin
   −0.16, creep +0.03), and no longer closes on the light in dim light (0.05 R a tick toward the mouth, from 0.63).
5. **D35's predictions:**

   | prediction | outcome |
   |---|---|
   | 1. champion 3603 is aimed more after short rests than after long | ✗: the other way (+0.44 against +0.57) |
   | 2. after short rests an onset follows the previous run's direction, above 0.3 | ✗: +0.23 for champion 3603; not readable for 6301 |
   | 3. champion 6301 does the same | ✗: it does not rest |
   | 4. the light was rising before fewer than 60% of fresh onsets | ✗ in what it meant. With the plan's 2% edge nearly every change counted as level, so the measure said nothing; by sign, 86% of champion 3603's begin on a rise |
   | 5. ring cut: less running in dim light, and the onsets lose half their bias | ✓ for the running (93% to 50%); the second half is hollow, with 5 onsets |

### B. Reading
1. **Two different ways of beating the best simple rule.**
   - The searched cell is the hand design made selective: it rests, drifts, and commits to a run when the drift climbs.
     Random turning with a run begun and held on a rise is how swimming bacteria climb a gradient.
   - The evolved cell swims in circles all day and biases the circling toward the light, using its ring. Evolution did
     not rediscover the hand-written mechanism; it found another.
2. **How the circling is biased is not shown.** The network moves faster while the light changes, a little more on a
   rise than on a fall (0.65 against 0.58 of full speed from light 0.05; 0.59 against 0.58 from light 1), which would
   stretch the arc that climbs. That is a guess.
3. **My idea in D35 was wrong,** and so was its premise that champion 6301 runs and rests. Reading four cuts in turn
   is not a preregistered test; the result in A.2 stands on its size (86% against 51% over thousands of runs), and the
   route to it is recorded above.

### C. Decisions this surfaces (the owner's)
1. **Stage 6b's cost** (the draft `docs/prereg/stage6b.md`, D34 item 3).
2. **Read the circling** (optional, local): champion 6301's speed and turning around one loop against the light's
   change, to show how the circle is biased.

**Impact:** this entry; `experiments/stage6_read.py`, `tests/test_stage6_read.py`; `docs/data/stage6/read/`.

## D37 — Stage 6b: from random genomes, 4 of 5 runs do B8's job and 2 of 5 beat B8; more generations help every run

**Date:** 2026-11-15  
**Why:** D34 item 3; `docs/prereg/stage6b.md`. The owner: "happy with max possible so go".  
**Ran:**
- Five fourier1 runs from random genomes, seeds 6401–6405, 400 generations (code `d2daec8`), a cpu5c 16-vCPU pod each;
  about $18.30. The launch's failure and recovery are in the draft's dated note.
- The test (code `804704e`): here, one process, about 2.5 hours, 100 fresh starts at seed 40.

### A. Measured
1. **Q0 holds: 4 of 5 champions carry B8** (they close 0.99 to 1.21 of the gap from sitting still; the fifth 0.66).
2. **Q1 does not hold: 2 of 5 beat B8** (+0.084 and +0.065, intervals clear of 0); the criterion asked for 3. Two more
   are level with B8 (+0.011 and −0.002).
3. **Q2 holds: all 5 are better at 400 generations than at 200,** by +0.027 to +0.301, every interval above 0.
4. **No run ended as the still cell.** Two that looked lost at generation 200 recovered.
5. **Champion 6402 scores 0.642,** the best cell so far: B8 0.558, the ceiling 0.689, stage 5c's champion 3603 0.611,
   stage 6's champion 6301 0.605, design 16 0.560.
6. **All five need their ring's links,** as stage 6's evolved cells did and design 16 does not.
7. **Predictions:** 1, 4 and 5 hold; 2 and 3 fail. I expected 3 to carry and 3 to beat; 4 carry and 2 beat.
8. **Across stages 6 and 6b, on their own fresh starts:** of the 8 preregistered fourier1 runs from random genomes, 6
   carry B8 and 3 beat it (1 of 3 at 200 generations, 2 of 5 at 400).

### B. Reading
1. **That a cell doing the best simple rule's job emerges from random genomes is now a reliable result** in this world
   and mode: 4 of 5 by a criterion fixed beforehand, with no failed run.
2. **That it beats the best simple rule is real but not the rule.** It happens in 2 of 5 runs at 400 generations, as it
   did in 1 of 3 at 200. The strong sense, by the majority criterion, is not shown from nothing.
3. **Time helps, and had not run out.** Every run improved over its second 200 generations. Whether the runs level
   with B8 would pass it with more is not known; the two that beat it gained least (they were already high).
4. **The spread between runs is large:** 0.425 to 0.642 from the same search and world. What separates a run that
   beats B8 from one that matches it has not been read.

### C. Decisions this surfaces (the owner's)
1. **Add stage 6b to the write-up and merge `stage6b` into `main` (recommended now).**
2. **Do the cells hold up in worlds they never saw? (recommended next; local, free.)** The champions, design 16 and the
   simple rules in stage 4's other worlds (a fixed mouth, clouds, a circling spot, other gains), as the plan asked of
   stage 1. A cell that beats B8 only in the world it was evolved in is a narrower result.
3. **More time for the same five runs:** carried on from their checkpoints to 800 generations, asking whether the
   three that do not beat B8 get there. About $18, at most $22.40.
4. **Read champion 6402** beside 6301: whether the best cell is the circling kind, and what it does better.

**Impact:** this entry; `docs/prereg/stage6b.md` (the answers, the launch note, the outcome); `experiments/stage6b.py`,
`tests/test_stage6b.py`; `protocell/cmaes.py` (a run may keep its champion at named generations); `cloud/campaign.sh`;
`docs/data/stage6b/`; `README.md` status.

## D38 — The owner's decision on D37: the write-up and the merge, then worlds the cells never saw

**Date:** 2026-11-15  
**Why:** the owner on D37 C: "Go with 1 and 2 for now".

### Decided
1. **Stage 6b and the two readings (D31, D36) are added to the write-up,** and `stage6b` is merged into `main`.
2. **Next, the cells in worlds they never saw** (D37 C2): a plan with predictions first (D39), then the run here.
3. **Left open:** more generations for the five runs (C3), reading champion 6402 (C4), how champion 6301's circling is
   biased (D36 C2).

**Impact:** this entry; `docs/stages-4-5.md`.

## D39 — Stage 7's plan and predictions, before it runs

**Date:** 2026-11-15  
**Why:** D38, item 2.

### Decided
1. **Stage 7 is preregistered:** `docs/prereg/stage7.md`. Five cells, unchanged, in their home world and six they never
   met (a fixed mouth, a tighter economy, flickering clouds with and without the sweep, a circling spot, a shaded
   cell), against each world's own best simple rule, tuned there on separate starts.
2. **It reports counts, not a pass:** for each cell, in how many unseen worlds it does the bar's job and in how many it
   beats the bar. Six predictions are in the document.
3. **It runs here,** one process, detached, about 3 to 4 hours (`experiments/stage7.py`; seed 42, bootstrap 43).

**Impact:** this entry; `docs/prereg/stage7.md`; `experiments/stage7.py`, `tests/test_stage7.py`;
`experiments/stage4_probe.py` (the ceiling takes the seed of its sky).

## D40 — Stage 7: away from home the cells mostly match the best simple rule where the world is like home, and fail where it is not; one evolved cell holds up everywhere

**Date:** 2026-11-15  
**Why:** D39; `docs/prereg/stage7.md`.  
**Ran:** `experiments/stage7.py` (code `cfb0c7a`), here, one process, 2.8 hours; five cells in the home world and six unseen
ones, starts 51–150 at seed 42, each world's best simple rule tuned on starts 1–50. Data in `docs/data/stage7/`.

### A. Measured
1. **At home all four champions beat the best simple rule again** (+0.060 to +0.099), against a rule re-tuned there.
2. **Across the six unseen worlds** (the share of the gap from sitting still to that world's best simple rule):

   | world | design 16 | champion 3603 | champion 6301 | champion 6402 | champion 6405 |
   |---|---|---|---|---|---|
   | fixed mouth | 0.83 | 0.93 | 0.93 | 1.00 | 0.97 |
   | tighter economy | 0.89 | 1.24, beats | 0.99 | 1.40, beats | 1.26, beats |
   | flicker | 0.22 | 0.29 | 0.36 | 0.95 | 0.63 |
   | sweep and flicker | 0.12 | 0.17 | 0.22 | 0.93 | 0.52 |
   | circling spot | 0.04 | 0.02 | 0.30 | 0.82 | 0.84 |
   | shaded cell | 1.04, beats | 1.05, beats | 0.87 | 0.81 | −0.04 |
3. **Counts in the six:** the champions do the rule's job in 11 of 24 cell-and-world pairs and beat it in 4, three of
   those in the tighter economy.
4. **Champion 6402 closes at least 0.81 everywhere;** every other cell collapses in at least one world.
5. **The two lines fail in different places.** The hand-written line (design 16, champion 3603) starves under
   flickering clouds and under the spot, and does best of all when shaded. The evolved cells are weaker when shaded
   (champion 6405 starves on every start), and two of the three fail under flicker.
6. **Predictions:** 1 to 4 hold; 5 and 6 fail. I expected no champion to cope with shading and the searched cell to be
   the most robust.

### B. Reading
1. **Beating the best simple rule is, so far, a result about one world.** Away from home it survives only where the
   world is home made harder (the tighter economy) and, for the hand-written line, when shaded. The simple rules, with
   one parameter re-tuned for each world, are robust; the cells were tuned to one world and are not re-tuned.
2. **The comparison is a hard one for the cells,** and it should be: a simple rule with a knob that is set once per
   world is still a simple rule. A cell evolved in one world has been asked nothing about the others.
3. **The failures fit the mechanisms read in D36.** A cell that starts runs on a rise is fooled by a cloud passing.
   Shading gives the hand-written line a direction across the body that its design can use and the circling cells
   were never shaped around.
4. **Champion 6402 shows a single cell can hold up across all seven worlds** without having met six of them. Why it
   does, where its sibling 6405 from the same search does not, has not been read.

### C. Decisions this surfaces (the owner's)
1. **Merge `stage7` into `main` and add it to the write-up (recommended now).**
2. **Evolve in several worlds at once (recommended next): a stage 8.** The same search from random genomes, each
   generation's starts drawn from a set of worlds, asking whether a generalist emerges that beats each world's best
   simple rule, tested also on worlds held back. A draft first; RunPod, about $3.50–4 a run at 400 generations.
3. **Read champion 6402** beside 6405 (local): what makes one sibling robust.
4. **Still open:** more generations for stage 6b's five runs (about $18); how champion 6301's circling is biased.

**Impact:** this entry; `docs/prereg/stage7.md` (the outcome); `docs/data/stage7/`; `README.md` status.

## D41 — The owner's decision on D40: the merge, then evolution in several worlds at once

**Date:** 2026-11-15  
**Why:** the owner on D40 C: "Merged and move on as recommended".

### Decided
1. **Stage 7 is added to the write-up and `stage7` is merged into `main`.** The branch was not yet in `main` when the
   owner wrote; the merge was made here, as the earlier ones were.
2. **Stage 8 is drafted next** (D40 C2): the same search from random genomes with each generation's starts drawn from
   several worlds, tested in those worlds and in worlds held back. The launch waits for the owner's answers and cost.
3. **Left open:** reading champion 6402 beside 6405; more generations for stage 6b's runs; champion 6301's circling.

**Impact:** this entry; `docs/stages-4-5.md`; `README.md`.

## D42 — Stage 8: asked to cope with four worlds at once, evolution produces one generalist in five runs; that one beats the best simple rule in five of nine worlds

**Date:** 2026-11-16  
**Why:** D41; `docs/prereg/stage8.md`. The owner: "I'm happy to go with your recommendations here" (the draft and the
pilot), then "Ok given, proceed" (runs 3 to 5).  
**Ran:**
- Five fourier1 runs from random genomes, seeds 8101–8105, 400 generations, the training starts from four worlds after
  generation 100 (code `55c603c` and `9179ce2`), a cpu5c 16-vCPU pod each; about $18.
- The test (code `414afed`): here, one process, 3.2 hours, nine worlds, each world's best simple rule re-tuned there.

### A. Measured
1. **G1 does not hold: 1 of 5 champions does the job in all four trained worlds** (the criterion asked for 3).
2. **G2 does not hold: 2 of 5 do the job in at least 3 of the 5 held-back worlds.**
3. **Champion 8102 is a generalist that travels.** It closes at least 0.89 of the gap in all nine worlds, does the job
   in 8, and beats the bar in 5: home (+0.056), the spot (+0.058), shaded, the tighter economy and the slow spot.
4. **Its generality costs little at home:** 0.017 below champion 6402, the home specialist, and above home's bar.
5. **The other four are partial:** every champion handles the shaded world (four beat its bar) and home (four of five
   close 0.9 or more); the spot and the clouds are where they fall. Two never find the spot.
6. **The runs' order on validation is their order on the test** (8102, 8104, 8103, 8101, 8105).
7. **Champion 6402, made at home only, again holds up well:** the job in 7 of the 9 worlds, the bar beaten in 4.
8. **Predictions:** 1, 2, 4 and 5 hold; 3 fails. I expected no cell to beat the bar in more than two worlds.

### B. Reading
1. **A cell of interacting parts can beat the best simple rule across different worlds,** including a world built
   around a different light (the spot), and worlds it never met. One evolved cell does, against rules re-tuned for
   each world. That answers stage 7's limit for what is possible.
2. **Evolution does not find it reliably:** one run in five, by the criterion; a second comes close (8104: the job in
   6 of 9). The other runs settle for the worlds nearest their start, the shaded cell and home.
3. **The spot is the dividing line.** The runs that found it are the three best; the two that did not are the two
   worst everywhere else too. Whether more generations would bring them there is not known; four of the five
   champions come from the last generation, so the runs had not levelled off.
4. **The specialist's sturdiness is its own puzzle.** Champion 6402 was never shown clouds or a spot and copes with
   most of them. What it and 8102 share has not been read.

### C. Decisions this surfaces (the owner's)
1. **Merge `stage8` into `main` and add it to the write-up (recommended now).**
2. **Read champion 8102 (recommended next; local, free):** how one cell handles a sweeping mouth, clouds, a spot and
   shading, beside 6402 and a run that failed (8105). The reading probes of D31 and D36 are built.
3. **Rebuild the progress page** with stages 6b to 8 (local).
4. **Reliability of the generalist:** the same five runs carried on to 800 generations (about $18–20), or five more
   runs; a spend decision once 8102 is read.
5. **Still open:** more generations for stage 6b's runs; how champion 6301's circling is biased; the uniform mode.

**Impact:** this entry; `docs/prereg/stage8.md` (the answers and outcomes); `experiments/stage8.py`,
`tests/test_stage8.py`; `protocell/evolve.py`, `protocell/cmaes.py` (several worlds); `experiments/stage7.py` (its test
takes worlds and seeds); `docs/data/stage8/`; `README.md` status.

## D43 — The owner's decision on D42: the merge, the generalist read, the progress page

**Date:** 2026-11-16  
**Why:** the owner on D42 C: "Merge, write up and go with your recommendations."

### Decided
1. **Stage 8 is added to the write-up and `stage8` is merged into `main`.**
2. **Champion 8102 is read** beside champion 6402 and a run that failed (8105): a plan with predictions first (D44).
3. **The progress page is rebuilt** with stages 6b to 8 (outside the repository, as before).
4. **The generalist's reliability** (more generations, or more runs) waits for the reading.

**Impact:** this entry; `docs/stages-4-5.md`; `README.md`.

## D44 — The reading of champion 8102: its plan and predictions, before it runs; the cloud tooling on RunPod's new API

**Date:** 2026-11-16  
**Why:** D43, item 2. The owner also asked that the RunPod API be checked.

### Decided
1. **The probe** (`experiments/stage8_read.py`): 60 fresh starts in each of the four trained worlds at seed 48, one
   process here. A probe: it explains a result and sets no criterion.
   - **How it moves,** beside champion 6402 and champion 8105 (a stage 8 run that failed): the time running and the
     speed toward the light by light band, the turning during runs, how often it rests.
   - **Which parts it needs in each world:** stage 4b's removals, world by world.
   - **Whether it reads the direction across its body:** the goggles in each world.
   - **What a cloud does to it:** its network alone through a cloud's shadow and the sun's return, beside champions
     6402 and 3603.
2. **Predictions (written before the probe runs):**
   1. Champion 8102 is of the circling kind, as champion 6301 was: by day at home it runs more than 80% of the time
      and turns more than 0.03 rad a tick.
   2. It needs its ring's links in all four worlds (more than 0.1 lost in each).
   3. A cloud moves champion 3603 and not champion 8102: 3603's share of ticks moving changes by more than 0.3 at some
      cloud event, 8102's by less than 0.15 at every one.
   4. It reads the direction across its body only when shaded: removing it costs more than 0.05 in the shaded world
      and less than 0.02 at home.
   5. Under the spot, champion 8105 runs less than half as much of its time in dim light as champion 8102.
3. **RunPod's API.** RunPod retired its REST v1 (`rest.runpod.io` no longer resolves). The chess repository's shared
   client was already moved to v2. This repository's own pieces are moved here (`a5d0818`): the CPU pod request
   (`cloud/cpu_pod.py`), the reading of a pod's rate, and the pod's own delete call (`cloud/pod_job.sh`).
   - Checked: the request's fields against RunPod's published v2 schema; the read-only prices call; the tests.
   - Not checked: a live CPU launch. The next real launch is that proof; until then the launcher is unproven on v2.

**Impact:** this entry; `experiments/stage8_read.py`, `tests/test_stage8_read.py`; `cloud/cpu_pod.py`,
`cloud/pod_job.sh`, `tests/test_cloud.py`.

## D45 — The reading of champion 8102: one cell with two ways of moving, a circler where it cannot see direction and a steerer where it can

**Date:** 2026-11-16  
**Why:** D44.  
**Ran:** `experiments/stage8_read.py` (code `2048c7e`), seed 48, 60 fresh starts in each trained world, one process here,
28 minutes, from a clean tree with warnings as errors; data in `docs/data/stage8/read/`. A probe, run once as planned.

### A. Measured
1. **In three of its four worlds champion 8102 swims in circles almost all day,** as stage 6's champion 6301 did:

   | world | fitness (survival) | running by day | turning during runs (rad a tick) | rests a life |
   |---|---|---|---|---|
   | home | 0.622 (100%) | 95% | −0.075 | 19 |
   | flicker | 0.562 (90%) | 82% | −0.092 | 215 |
   | spot | 0.570 (100%) | 95% | −0.078 | 11 |
   | shaded | 0.623 (100%) | 62% | −0.011 | 23 |
2. **As a shaded cell it moves differently.** It runs less, hardly turns, and heads for the light at 3.5 R a tick in
   dim light (1.0 at home).
3. **It uses different parts in the two cases** (fitness lost with each removed):

   | removed | home | flicker | spot | shaded |
   |---|---|---|---|---|
   | its senses | 0.50 | 0.44 | 0.46 | 0.51 |
   | the ring's links | 0.36 | 0.31 | 0.43 | 0.00 |
   | the core | 0.45 | 0.41 | 0.42 | 0.08 |
   | the core's recurrence | 0.25 | 0.25 | 0.40 | 0.00 |
   | the direction across the body | 0.00 | 0.00 | 0.00 | 0.14 |

   Translucent, it needs its ring and core and reads nothing across its body. Shaded, it needs neither the ring nor the
   core's loops, and loses 0.14 when the direction across its body is taken away.
4. **A cloud slows it and does not stop it.** The network alone, through a cloud's shadow and the sun's return (the
   share of ticks moving, before and in the 60 ticks after):

   | | shadow, from light 1 | sun returns | shadow, from light 0.1 | sun returns |
   |---|---|---|---|---|
   | champion 8102 | 0.98 to 0.65 | 0.97 to 0.77 | 0.96 to 0.58 | 0.94 to 0.95 |
   | champion 6402 | 0.77 to 0.47 | 0.72 to 0.53 | 0.67 to 0.27 | 0.52 to 0.83 |
   | champion 3603 | 1.00 to 0.00 | 1.00 to 0.62 | 1.00 to 0.00 | 0.95 to 0.48 |

   The hand-written line stops dead in a shadow, every time.
5. **The three cells are three kinds of mover at home.** Champion 8102 circles. Champion 6402 runs 84% of the day in
   straight lines (turning −0.002) with about 180 short rests a life. Champion 8105, the failed run, runs 24% of the
   day with 256 rests, and is at its best only when shaded (0.637).
6. **Predictions:** 1, 4 and 5 hold; 2 and 3 fail. I expected the ring to matter in every world, and the generalist to
   ignore clouds; it needs no ring when shaded, and it does react to clouds, though it keeps moving.

### B. Reading
1. **The generalist is two mechanisms in one network.** Where the body gives no direction it circles and biases the
   circle, with its ring and core. Where shading gives a direction across the body it steers by it and the circling
   machinery goes idle. Nothing switches between them but the light itself.
2. **Why the spot divides the runs** (D42 B.3) fits this. A spot that crosses the pool has to be followed all day, and
   only a cell that keeps moving follows it. The failed run rests most of the day; it never became a circler, and the
   shaded world, where it began, never asked it to.
3. **Coping with clouds is not ignoring them.** Every cell here responds to a shadow. The cells that survive clouds
   are the ones that keep most of their movement through one; the hand-written line, built to start runs on a rise
   and stop on a fall, stops.
4. **How the circle is biased is still not shown** (D36 B.2), for this cell or champion 6301.

### C. Decisions this surfaces (the owner's)
1. **Merge `stage9` into `main`** (this reading and the RunPod update; recommended now).
2. **Reliability of the generalist** (D42 C4): the five stage 8 runs carried on to 800 generations, about $18–20, or
   five more runs. It would also be the first live launch on RunPod's new API.
3. **Read the circle** (local, free): speed and turning around one loop against the light's change, for champions
   8102 and 6301, to show how circling climbs a gradient.
4. **Still open:** more generations for stage 6b's runs; the uniform mode.

**Impact:** this entry; `docs/data/stage8/read/`.

## D46 — The owner's decision on D45: the merge; the reliability run moves from RunPod to the owner's laptop

**Date:** 2026-11-24  
**Why:** the owner on D45 C: "Merge. I want to shift the training to my Nvidia GPU laptop rather than the cloud for
this one." He also asked about the project being set up for that.

### Decided
1. **The reading of champion 8102 is added to the write-up and `stage9` is merged into `main`** (D45 C1).
2. **The generalist's reliability run** (D45 C2) **is to run on the owner's laptop, which has an Nvidia GPU, and not on
   RunPod.** Whether it is more generations for stage 8's five runs or more runs is not chosen yet.
3. **What the laptop needs is worked out before anything is drafted.** As the project stands nothing in it uses a GPU:
   the simulation is NumPy on the CPU, and a generation's work is spread over processes.

**Impact:** this entry; `docs/stages-4-5.md`; `README.md`.

## D47 — A compiled life for the searches: its plan, criteria and predictions, before its check runs

**Date:** 2026-11-24  
**Why:** D46. The owner wants the next runs on his laptop, which has an Nvidia GPU. Nothing in the project could use
one: the simulation is NumPy on the CPU.

### Decided
1. **What was found first** (scratch runs on one core here, not results): the reference costs 4–8 microseconds a
   cell-tick in a batch of 48, most of it the overhead of a hundred small array operations a tick. The same life
   written as scalar code and compiled costs 0.5–0.9.
2. **So a second engine is built, for the searches only** (`protocell/fast.py`, plan in `docs/prereg/fast.md`): one
   cell's life as scalar code, compiled by Numba for the CPU, and the same function compiled for an Nvidia GPU
   (`protocell/fast_cuda.py`).
   - It is the reference's model, operation for operation, with the reference's own noise, sky and light source.
   - It differs in the library functions (`exp`, `log`, `sin`, `cos`), so single lives part from the reference's; the
     claim is agreement in distribution and in ranking.
   - The searches' code is not changed: a mapper swaps the two jobs.
   - Every test and reported number stays on the reference.
3. **The check, its four criteria and four predictions are in the plan (§4, §5), written before it runs,** with what
   I had already seen (§6): a scratch version of part A passed, and I chose B's tolerances after 16 scratch lives.
4. **The GPU form has not run on a GPU.** This machine has none. Here it is compiled (NVIDIA's compiler needs no
   device) and run in Numba's simulator. Whether it beats the laptop's CPU cores is to be measured on the laptop: it
   computes in double precision, which consumer GPUs do slowly.
5. **Numba becomes an optional dependency** (`.[fast]`, and `.[gpu]` for an Nvidia GPU); CI installs `.[dev,fast]`.
   It is installed in this machine's environment beside the same numpy (2.4.6).

**Impact:** this entry; `docs/prereg/fast.md`; `protocell/fast.py`, `protocell/fast_cuda.py`, `experiments/fastcheck.py`,
`tests/test_fast.py`, `tests/test_fastcheck.py`; `pyproject.toml`, `.github/workflows/ci.yml`.

## D48 — The compiled life's check: the same model, the same outcomes but for one pair's survival, which misses the tolerance I set; a follow-up on that pair, planned before it runs

**Date:** 2026-11-24  
**Why:** D47.  
**Ran:** `experiments/fastcheck.py` (code `820119e`), parts `same`, `agree` and `speed`, one process here (the speed
part's generation on 8, for 5 s), 26 minutes in all, from a clean tree; data in `docs/data/fast/` (`1a0fb85`).

### A. Measured
1. **A, the same model: holds.** Under the C library's maths all 24 whole lives are the reference's in every number,
   in the six worlds (lifetimes of 106,885 and 139,909 ticks; one life starved at tick 56,922).
2. **B, the same outcomes,** on 1,800 paired lives (three cells, 100 fresh starts, six worlds):

   | criterion | result |
   |---|---|
   | B1: every pair's mean fitness within 0.01, survival within 5 points | **fails.** Fitness holds in all 18 pairs (largest 0.0027). Survival misses in one |
   | B2: the interval holds 0 in all but 2 pairs | holds: in all 18 |
   | B3: the mean difference over all lives within 0.003 | holds: −0.00002 [−0.0006, +0.0006] |
   | B4: the engines rank a population alike | holds: Spearman 0.977 and 0.991, against 0.898 for the reference under two draws of luck |

3. **The one miss: champion 6402 under the spot.** The reference has 20 of 100 lives survive, the compiled life 28.
   Fitness 0.4301 and 0.4327 (+0.0027 [−0.0067, +0.0116]).
   - 26 of those 100 lives survive in one engine and not the other: 9 in the reference only, 17 in the compiled life
     only (a sign test gives p = 0.17).
   - No other pair has any such life: in the other 1,700 lives the two engines agree on every survival.
4. **How far single lives part:** 74% of the paired lives agree to within 0.001 in fitness and 92% to within 0.01.
   It depends on the cell. Champion 8105 (a rester) has every life within 0.001 in every world; champion 6402 under
   the spot has 2 in 100.
5. **The ranking a search sees** (run 8102's last population, a generation's 8 starts, two draws of luck): the step
   the search would take agrees 0.988 and 0.951 between the engines (cosine), against 0.70 for the reference between
   the two draws of luck.
6. **C, the cost.** One core: 3.82 microseconds a cell-tick on the reference, 0.33 on the compiled life (11.7 times).
   A generation as a search scores it, one process: 252–265 s against 28–29 s. On 8 processes: 4.5 s, so 400
   generations in half an hour. Stage 8's pods took 83–111 s a generation on 16 vCPUs.
7. **Predictions:** 1 fails (it said B1 to B4 would all hold); 2, 3 and 4 hold.

### B. Reading
1. **The kernel computes the model** (A), and where lives stay close or survival is not in doubt the two engines give
   the same numbers.
2. **B1 failed as I wrote it, and the plan says what follows:** the compiled life is not used for a search until the
   miss is understood.
3. **What the miss may be, not yet shown.** In that one pair the lives part completely and survival is marginal. A
   life that survives in one engine and starves in the other is then a coin's fall. With 26 such lives and no
   direction to them, a gap of more than 5 points comes about three times in ten. I set the 5 points as if lives stayed
   paired. But 17 against 9 could also be a direction, and a hundred starts cannot tell which.

### C. Decided: the follow-up, before it runs
1. **F:** champion 6402 under the spot on 600 fresh starts (seed 56; intervals 57), by three engines: the reference,
   the compiled life as the searches use it, and the compiled life in its strict form (the reference's own formulas
   with the C library's functions). `experiments/fastcheck.py --part follow`, one process, about five minutes.
2. **Criteria:**
   - **F1:** on the 600 starts the compiled life's survival is within 5 points of the reference's and its mean fitness
     within 0.01. (With no direction the gap's spread is about 2 points here, so 5 is wide; a true gap of 8 would most likely fail it.)
   - **F2:** the lives that survive in one engine only split with no direction: a two-sided sign test above 0.05.
3. **What follows.** If F1 and F2 hold, the miss was the fall of parted lives and my tolerance was wrong for them; I
   recommend the searches may run on the compiled life, and the owner decides (plan §8). If either fails, the compiled
   life leans one way in that regime and is not used until the lean is found.
4. **Predictions:**
   1. F1 and F2 hold.
   2. The strict kernel parts from the reference about as often as the default does: its count of lives that survive
      in one engine only is within a third of the default's. (So the angle-sum rule is not what moves lives.)
5. **Also changed with this entry, none of it in parts A or B:** the follow-up part; the check's GPU part takes a
   number of starts and both GPU parts now run in Numba's simulator (a wrong setting in the GPU timing's warm-up,
   found that way); `laptop.sh` says so when the machine's Python is too old.

**Impact:** this entry; `docs/data/fast/`; `experiments/fastcheck.py`, `protocell/fast.py`, `tests/test_fastcheck.py`,
`laptop.sh`.

## D49 — The follow-up to the check's one miss: on 600 fresh starts the two engines' survival is the same, and the lives that part split evenly

**Date:** 2026-11-24  
**Why:** D48 C.  
**Ran:** `experiments/fastcheck.py --part follow` (code `68d7c78`), one process here, 5 minutes, from a clean tree;
data in `docs/data/fast/follow/` (`c0c797a`).

### A. Measured
Champion 6402 under the spot, 600 fresh starts:

| engine | fitness | survival | lives that survive in the reference only, and in this engine only |
|---|---|---|---|
| the reference | 0.4394 | 25.3% | |
| the compiled life | 0.4362 (−0.0033 [−0.0070, +0.0005]) | 25.3% | 82 and 82 |
| the compiled life, strict | 0.4394 (−0.0001 [−0.0034, +0.0033]) | 26.3% | 72 and 78 |

1. **F1 holds:** the survival is the same to the life (152 of 600 in each engine) and the fitness is within 0.01.
2. **F2 holds:** 164 lives survive in one engine and not the other, 82 each way (sign test p = 1.0).
3. **Both predictions hold.** The strict kernel parts from the reference in 150 lives, the default in 164.

### B. Reading
1. **The miss in B1 was the fall of parted lives, with no direction to it.** On six times the starts the gap of 8
   points is a gap of none.
2. **B1 stays failed as written.** Its 5 points on survival were mine, and wrong for a pair whose lives part
   completely and survive about one time in four. Its limit on fitness held in every pair.
3. **A last bit is enough.** The strict kernel is the reference with the C library's functions in place of numpy's
   and nothing else changed (D48 A.1), and for this cell it parts from the reference in a quarter of the lives. So the
   reference would part from itself as much on a machine whose library differed in a last bit. The angle-sum rule
   adds nothing that shows.
4. **What the check and the follow-up show together:** the compiled life is the reference's model; over 2,400 paired
   lives its outcomes are the reference's in distribution; it ranks a population as the reference does, far more
   closely than one engine agrees with itself under different luck; and it is 11.7 times faster on a core.
5. **Not shown:** anything on a GPU; a second cell whose lives part this completely (champion 6402 under the spot was
   the only pair of the 18 that did).

### C. Decisions this surfaces (the owner's)
1. **May the searches run on the compiled life?** Recommended: yes. Champions are still judged by the reference.
2. **Merge `fast` into `main`** when he has looked.
3. **The reliability run** (D45 C2, D46): drafted and built as stage 8b (D50).

**Impact:** this entry; `docs/data/fast/follow/`; `docs/prereg/fast.md` (its outcome); `README.md`.

## D50 — Stage 8b drafted and built: the generalist's reliability, with more time and with more runs, on the owner's machine

**Date:** 2026-11-24  
**Why:** D45 C2 and D46. A draft: nothing runs before the owner's answers.

### Decided
1. **The draft** (`docs/prereg/stage8b.md`): stage 8's five runs carried on from generation 400 to 800, and ten fresh
   runs of stage 8's design at 400 generations (seeds 8201–8210), all on the compiled life; stage 8's test, on the
   reference, at fresh seeds (54, 55).
   - **Criteria:** R1, at least 3 of the 5 carried-on runs are generalists at 800 generations; R2, at least 4 of the 5
     are better at 800 than at 400; R3, at least 5 of the 10 fresh runs give a generalist.
   - **A carried-on run changes engine at generation 400,** so its champion is validated again on the compiled life
     before generation 401 and later candidates must beat that number. Tried on run 8102 at full size (a trial, not
     kept): 0.6084 on the reference, 0.6083 on the compiled life.
2. **The runner** (`experiments/stage8b.py`): phases `extend`, `fresh`, `test` and `status`; `--device cuda` for a GPU;
   the test's nine worlds side by side with `--workers`.
3. **The cost is time on his machine, and less than it was:** a generation late in run 8102 took 9 s on 4 processes
   here, against 109 s on its pod. The fifteen runs are 7 to 15 hours on 4 to 8 processes.
4. **For the laptop:** `bash laptop.sh` sets it up, tests the compiled life and times its CPU and its GPU. That
   timing chooses between them.

### For the owner (the draft's §8)
1. Both kinds of run, or one. Recommended: both.
2. Ten fresh runs.
3. The criteria.
4. The carried-on runs' change of engine.
5. CPU or GPU, after `laptop.sh` has run there.

**Impact:** this entry; `docs/prereg/stage8b.md`; `experiments/stage8b.py`, `tests/test_stage8b.py`.

## D51 — The owner's laptop runs Windows: the set-up script becomes Python, and the laptop's commands are tried here with Windows' way of starting processes

**Date:** 2026-11-24  
**Why:** the owner cloned `fast` on the laptop and ran `bash laptop.sh`. The laptop is Windows and has no bash. I had
assumed Linux, from the laptop on his network that reports Linux; I had not asked.

### Decided
1. **`laptop.py` does the set-up script's work** on Windows, Linux and macOS, with nothing outside Python's own
   library: the environment, the compiled life's tests, the CPU's timing and the GPU's. `laptop.sh` stays as a way in
   on Linux and macOS.
2. **Tried here:**
   - `laptop.py` in a fresh copy, with only `venv` and `pip` (what a Windows machine has);
   - every command the laptop will run (the timing, a stage 8b run carried on, a fresh run, the test) and their tests,
     with worker processes started afresh rather than forked, which is the only way Windows starts them, and with
     numerical warnings as errors. All pass, and a run's numbers are the same either way.
3. **Not tried: anything on Windows itself.** Its C library is Microsoft's, so the laptop's bits will not be this
   machine's. The tests compare the two engines on one machine, so they should hold there; their first run on the
   laptop is that check.
4. **Stage 8b's runner asks Windows not to sleep** while a run or the test is in flight.

**Impact:** this entry; `laptop.py`, `laptop.sh`, `tests/test_laptop.py`; `experiments/stage8b.py`; `README.md`,
`docs/prereg/stage8b.md`.

## D52 — On the laptop: the tests pass on Windows and its CPU is timed; the GPU's packages clash with numpy 2.5; the GPU now runs lives in short launches

**Date:** 2026-11-24  
**Why:** the owner ran the laptop's steps by hand on it (Windows; an NVIDIA RTX 2000 Ada laptop GPU) and sent what
they printed.

### A. What he reported
1. **The compiled life's tests on Windows:** 20 passed, 2 skipped, in 131 s. The bit-for-bit tests against the
   reference are among those that passed.
2. **The CPU:** the reference 31.73 microseconds a cell-tick, the compiled life 0.79 (40 times faster); a generation on
   8 processes 18.9 s, so 400 generations in 2.1 hours. This machine does a generation in 4.5 s on 8.
3. **The GPU did not get as far as a life.** NVIDIA's `numba-cuda` (0.30.4, its newest) calls `numpy.row_stack` when
   it compiles a kernel, and numpy 2.5 removed it. Python 3.12 and later are given numpy 2.5; this machine's Python
   3.11 is given 2.4, which is why it did not show here.
4. **One of his two skipped tests was the GPU's compile test.** I had written it to skip on any error, so it hid this.

### B. Decided
1. **The `gpu` extra holds numpy below 2.5.** Reproduced here on Python 3.13 with his install command (the same
   error); with the pin the life compiles for the GPU and the tests pass (32 of 32 there).
2. **The compile test fails, and no longer skips, when NVIDIA's packages are installed.**
3. **The GPU runs lives in short launches, not a whole life in one.**
   - *Why:* Windows resets a GPU that does not answer for about two seconds, and a whole life in one launch could
     hold his for longer. Microsoft's and NVIDIA's pages do not say whether a compute job is spared; I did not want
     to find out on his display.
   - *How:* the life (`protocell.fast._life`) now runs a range of ticks and keeps its state, so a later call goes on
     from where the last stopped. The CPU still runs a life in one call. The GPU's launches are steered toward a
     fifth of a second each.
4. **What shows the change is safe:**
   - a life run in pieces is the life run whole, bit for bit: whole lives to their ends and to their deaths, in pieces
     of 1,000, 251 and 7 ticks, both forms of the kernel (a test);
   - the kernel after the change is the kernel before it, bit for bit, on 720 whole lives at full size in the six
     worlds (162 of them deaths) and on a generation's 768 lives through each version's mapper (a scratch run here,
     not kept). So what D48 and D49 found stands for it;
   - part A of the check, run again at this commit (`a3ff7f3`; `docs/data/fast/same-pieces/`), holds: 24 of 24
     whole lives are the reference's in every number.
5. **Still not shown:** a life on a GPU.

**Impact:** this entry; `protocell/fast.py`, `protocell/fast_cuda.py`, `tests/test_fast.py`, `pyproject.toml`.

## D53 — The laptop's network: the set-up script installs with pip; a job's size becomes a setting

**Date:** 2026-11-24  
**Why:** the owner ran `python laptop.py` on the laptop. It has `uv`, the script preferred it, and `uv` could not
install: the laptop's network re-signs HTTPS, which the system's certificate store knows and `uv`, left alone, does
not read. pip reads it, and had installed everything there by hand before. Nothing in his environment was changed.

### Decided
1. **`laptop.py` makes the environment with Python's own `venv` and installs with pip;** `uv` only where there is no
   pip, and then told to read the system's certificates.
2. **The script names its output `laptop` unless told otherwise,** not the machine's host name, which would go into
   the repository with the numbers.
3. **A job's size is a setting** (`--chunk`, in the timing and in stage 8b's runner). The laptop has 20 cores (an
   Intel chip with cores of two speeds) and a generation was 16 jobs of 48 genomes: at most 16 cores busy, the slow
   ones holding the generation up. Jobs of 12 make 64. The size of a job changes no life (a test; and a run's
   champion here is the same number either way). The script times both.

**Impact:** this entry; `laptop.py`, `tests/test_laptop.py`; `experiments/fastcheck.py`, `experiments/stage8b.py`,
`tests/test_fast.py`; `docs/prereg/stage8b.md`.

## D54 — The first lives on a GPU: the same model, and too slow in double precision to help; on the laptop the CPU runs the searches

**Date:** 2026-11-24  
**Why:** D52, D53. The owner ran the tests, the CPU's timing and the GPU's part on the laptop (20 cores; an NVIDIA RTX
2000 Ada laptop GPU, 8 GB) and sent what they printed. The files are on the laptop and come with the runs' data.

### A. What he reported
1. **The tests on Windows:** 23 passed, 1 skipped (the one that needs a machine with no GPU). The GPU's compile test
   passes there now.
2. **The CPU:** the reference 22.78 microseconds a cell-tick on one core, the compiled life 1.23; a generation on 20
   processes 15.7 s, so 400 generations in 1.7 hours.
3. **The GPU computes the same model.** Over the first 100 ticks its positions differ from the CPU kernel's by at most
   7.5e-12 R.
4. **And gives the same outcomes.** Over 450 whole lives (three cells, 25 starts, six worlds) the mean fitness
   differs by +0.0012. The largest difference for one cell in one world is 0.013: champion 6402 under the spot, the
   pair whose lives part (D49).
5. **It is slow.** 75 whole lives take 36 to 40 s on the GPU, in every world. One CPU core of the laptop does the same
   75 in 6 to 15 s.

### B. Reading
1. **The GPU form is right, and lives in short launches run on a real device.** Windows did not interfere.
2. **In double precision this GPU does not help.** A launch carries its lives forward at about 110 microseconds a
   tick; a CPU core takes about 1 for one life's tick. By that arithmetic the GPU would take about 20 s over a
   generation's 768 lives, if it spreads them over all its processors: no better than the CPU's 15.7 s. That is an
   estimate; the generation's own timing on the GPU has not come back.
3. **This is what the plan allowed for** (`docs/prereg/fast.md` §7): the kernel is double precision, and this kind of
   card does double precision at a small fraction of its single-precision speed. It is now measured for this card.
4. **So on the laptop the CPU runs the searches.** Stage 8b's fifteen runs are 6,000 generations: 26 hours there at
   15.7 s a generation.
5. **The reference is slow on the laptop** (22 to 32 microseconds a cell-tick; 3.8 here), so the test, which is the
   reference's, belongs on this machine, as every stage's test has been.

### C. Decisions this surfaces (the owner's)
1. **Where stage 8b's runs are made:**
   - the laptop's CPU: about 26 hours for all fifteen, perhaps fewer in smaller jobs (not yet timed there);
   - this machine: 4.5 s a generation on 8 processes, so about 7.5 hours; an all-core load has tripped its thermal
     limit before (D23), so only on his word, and at a number of processes he chooses;
   - RunPod on the compiled life: an estimate of about $10 for all fifteen (the pods' recorded 83–111 s a generation,
     divided by this machine's 11.7), not measured on a pod.
2. **A single-precision kernel for the GPU.** The card's single precision is many times faster than its double. It
   would be a different instrument with its own plan and check: positions near 5,000 R, a heading that grows without
   bound and small energy steps would have to stay in double precision. Not started.
3. **Stage 8b's draft** (D50), still to be answered.

**Impact:** this entry; `docs/prereg/fast.md` (its outcome); `docs/prereg/stage8b.md` (where it runs).

## D55 — The owner chooses pods for stage 8b; the pods' scripts for the compiled life; the plan put to him before any launch

**Date:** 2026-11-24  
**Why:** the owner on D54 C1: "actually, lets go with a pod for this one as its short".

### Decided
1. **Stage 8b's runs are made on RunPod, on the compiled life,** not on the laptop.
2. **The pods' scripts are made ready for it:**
   - the pod's set-up installs Numba (0.68.1, the version checked here) and can run named tests in place of the
     whole suite;
   - `cloud/run_stage8b.sh` makes a pod's runs one after another, so a pod that reaches its deadline leaves one run
     unfinished and not three;
   - `cloud/launch_stage8b.sh` is `launch_phase.sh` for this stage, with two things learnt since: it asks a new
     host its speed before staging anything on it and gives a slow one back, and it tries again when RunPod's API
     refuses a call;
   - the pull campaign is unchanged.
   - *Tried here:* the pod's job at the smoke test's size, a failing run among its runs included; the pod's tests with
     warnings as errors (27 pass); the launcher's dry run, which creates nothing.
3. **The plan, put to the owner before any launch** (his rule: the rate, the hours and the worst cost, each time):
   - five cpu5c pods of 16 vCPUs at $0.56 an hour, each with a deadline 3.6 hours from its launch: **at most $10.08**;
   - pod k makes three runs one after another: run k carried on to 800 generations, then fresh runs k and k + 5;
   - *expected:* a generation in 6 to 10 s (an estimate: the pods' recorded 83–111 s divided by this machine's ratio,
     not measured on a pod), so 2 to 3.4 hours a pod and $6 to $9.50 in all.
4. **If a pod reaches its deadline with a run unfinished,** the run's checkpoint is already here (the campaign pulls
   every three minutes) and it is finished on this machine in one process.
5. **Nothing is launched before his OK.**

**Impact:** this entry; `cloud/setup_pod.sh`, `cloud/stage_pod.sh`, `cloud/run_stage8b.sh`, `cloud/launch_stage8b.sh`,
`cloud/speed_gate.py`.

## D56 — The owner's OK on the launch: stage 8b's fifteen runs, on five pods

**Date:** 2026-11-24  
**Why:** D55, item 3. The plan was put to the owner with its terms: five cpu5c pods of 16 vCPUs at $0.56 an hour, each
deleted 3.6 hours after its launch, at most $10.08 in all, expected $6 to $9.50; the draft as written.

### Decided
1. **The owner: "Launch all 15 (Recommended)".** Recorded in `docs/prereg/stage8b.md` §9 before any run.
2. **The draft stands as written:** both kinds of run, ten fresh runs, the criteria R1 to R3, the carried-on runs'
   champion validated again on the compiled life before generation 401.
3. **Pod k makes runs `extend k`, `fresh k` and `fresh k + 5`,** one after another, with 16 workers.
4. **The launcher reads the pod's tests' line** and runs nothing on a pod whose tests did not pass (staging itself
   does not fail on it).
5. **The launcher itself has not launched on RunPod's new API before** (D44): this launch is that proof. The pods'
   deadlines and this machine's sweeper hold whatever it does.

**Impact:** this entry; `docs/prereg/stage8b.md`; `cloud/launch_stage8b.sh`.

## D57 — Stage 8b's runs are made: fifteen runs on five pods in an hour and a quarter, for $3.74

**Date:** 2026-11-24  
**Why:** D56.  
**Ran:** `experiments/stage8b.py` phases `extend` and `fresh` (code `3449d5c`, a clean tree on every pod), on five cpu5c
pods of 16 vCPUs, on the compiled life (Numba 0.68.1, numpy 2.4.6, Python 3.12.3), jobs started 16:14 to 16:30 UTC and
ended 17:24 to 17:42; data in `docs/data/stage8b/` (`extend/`, `fresh/`).

### A. The launch, as it went
1. **Seven of the twelve pods launched came up on a slow host** (the speed gate read 13.8 to 19.5 s, where a sound host
   read 0.18 to 0.22 and this machine reads 0.18). Each was given back within a minute. Pods 4 and 5 took four tries.
2. **The five that ran:** three on an EPYC 9575F, two on an EPYC 4564P. Each passed the compiled life's tests there
   (27 of 27) before its job began.
3. **A generation took 2.3 to 4.8 s** (the run's mean; I had estimated 6 to 10). A pod's three runs took 66 to 79
   minutes.
4. **Cost: $3.74** (the balance, $58.10 before and $54.36 after), against a ceiling of $10.08. The slow hosts are in it.
5. **Every pod's job ended with exit 0, was pulled, and the pod deleted itself.** No pod is left. This was the
   launcher's first use of RunPod's new API (D44): it works.
6. **The compiled life gives the same bits on a pod as here:** run 8102's champion at generation 400 validates at
   0.6082508764890563 on the pod and in the trial on this machine (D50).

### B. The runs, on validation (the compiled life; 12 fixed starts in each of the four worlds)
Not the test: the criteria are read on the reference, on fresh starts.

| run | champion from generation | mean (survival) | home | flicker | spot | shaded |
|---|---|---|---|---|---|---|
| 8101, carried on | 700 | 0.482 (71%) | 0.611 | 0.518 | 0.153 (0%) | 0.645 |
| 8102, carried on | 740 | 0.627 (100%) | 0.633 | 0.623 | 0.607 | 0.645 |
| 8103, carried on | 780 | 0.626 (100%) | 0.638 | 0.618 | 0.605 | 0.641 |
| 8104, carried on | 790 | 0.621 (100%) | 0.639 | 0.613 | 0.595 | 0.639 |
| 8105, carried on | 740 | 0.489 (75%) | 0.599 | 0.553 | 0.156 (0%) | 0.646 |
| 8201, fresh | 390 | 0.453 (67%) | 0.598 | 0.431 | 0.149 (0%) | 0.635 |
| 8202, fresh | 390 | 0.617 (100%) | 0.636 | 0.617 | 0.586 | 0.629 |
| 8203, fresh | 400 | 0.604 (100%) | 0.626 | 0.598 | 0.561 | 0.629 |
| 8204, fresh | 400 | 0.151 (2%) | 0.152 | 0.175 | 0.141 | 0.136 |
| 8205, fresh | 400 | 0.592 (98%) | 0.615 | 0.563 | 0.559 | 0.630 |
| 8206, fresh | 400 | 0.589 (98%) | 0.618 | 0.541 | 0.556 | 0.643 |
| 8207, fresh | 400 | 0.390 (50%) | 0.522 | 0.259 | 0.142 (0%) | 0.638 |
| 8208, fresh | 390 | 0.564 (96%) | 0.605 | 0.503 | 0.565 | 0.585 |
| 8209, fresh | 400 | 0.326 (35%) | 0.369 | 0.157 | 0.136 (0%) | 0.639 |
| 8210, fresh | 390 | 0.610 (100%) | 0.634 | 0.590 | 0.583 | 0.634 |

1. **Carried on:** every run's champion comes from after generation 700, and every one validates higher than its
   champion at 400 did (0.443, 0.608, 0.502, 0.544 and 0.363 on the compiled life). Runs 8103 and 8104 now survive
   every validation start in all four worlds, as 8102 does. Runs 8101 and 8105 still never survive under the spot.
2. **Fresh:** six of the ten (8202, 8203, 8205, 8206, 8208, 8210) survive at least ten of the twelve starts in every
   world.
   One (8204) is a still cell. The other three do not survive the spot.
3. **The champion at 400, validated again on the compiled life before generation 401** (stage 8b §3): within 0.002 of
   the reference's number for four runs, and 0.012 below it for run 8104 (0.544 against 0.556, the same survival).

### C. Next
The test, on the reference, on this machine: 22 cells in nine worlds on fresh starts (seeds 54, 55), one process,
about 8 hours. The criteria R1 to R3 and the six predictions are read from it and from nothing above.

**Impact:** this entry; `docs/data/stage8b/extend/`, `docs/data/stage8b/fresh/`.

## D58 — Stage 8b: a generalist emerges in about half the runs, and more time makes more of them; all three criteria hold, two of them exactly at their bar

**Date:** 2026-11-25  
**Why:** D56, D57.  
**Ran:** `experiments/stage8b.py --phase test` (code `be35cae`), on the reference, one process here, 5.4 hours, from a
clean tree with warnings as errors; seeds 54 and 55; data in `docs/data/stage8b/test/` (`2447913`).

### A. Measured
Nine worlds, 150 fresh starts in each: each world's simple rules tuned on the first 50 and the best the bar, every cell
reported on the other 100. A generalist does the bar's job in all four worlds it was trained in.

1. **The criteria:**

   | criterion | result |
   |---|---|
   | R1: at least 3 of the 5 carried-on runs are generalists at 800 generations | **holds:** 3 (8102, 8103, 8104) |
   | R2: at least 4 of the 5 are better at 800 generations than at 400 | **holds:** 5, by +0.012 to +0.113, every interval above 0 |
   | R3: at least 5 of the 10 fresh runs give a generalist | **holds:** 5 (8202, 8203, 8205, 8206, 8210) |

2. **The cells** (worlds in which each does the bar's job, of the 4 trained in and the 5 held back; worlds in which it
   beats the bar, of the 9):

   | cell | trained | held back | beats the bar |
   |---|---|---|---|
   | 8102 at 800 (at 400) | 4 (4) | 5 (5) | 6 (6) |
   | 8103 at 800 (at 400) | 4 (2) | 5 (2) | 8 (0) |
   | 8104 at 800 (at 400) | 4 (2) | 5 (3) | 8 (3) |
   | 8101 at 800 (at 400) | 2 (2) | 1 (0) | 1 (1) |
   | 8105 at 800 (at 400) | 2 (1) | 1 (0) | 1 (1) |
   | fresh 8202, 8210 | 4 | 5 | 6 |
   | fresh 8203, 8205, 8206 | 4 | 4 | 5 |
   | fresh 8208 | 3 | 2 | 3 |
   | fresh 8201 | 2 | 1 | 1 |
   | fresh 8207, 8209 | 1 | 0 | 1 |
   | fresh 8204 (a still cell) | 0 | 0 | 0 |
   | champion 6402 (home's specialist) | 2 | 5 | 4 |
   | champion 3603 (the hand-written line) | 2 | 2 | 3 |

3. **Time turned two runs into generalists.** Runs 8103 and 8104 did the bar's job in two of their four worlds at 400
   generations (not under flicker, not under the spot). At 800 they do it in all nine worlds and beat the bar in eight.
4. **Two runs improved and did not arrive.** Runs 8101 and 8105 are better at 800 (+0.043 and +0.113) and still do
   not do the bar's job under flicker or the spot.
5. **At 400 generations, from random genomes:** 6 generalists in 15 runs (stage 8's five and the ten fresh): 40%, with
   a 95% interval of 20% to 64%.
6. **Every generalist travels:** each does the bar's job in 4 or 5 of the 5 held-back worlds and beats the bar in 5 to
   8 of the nine. None beats it with the mouth fixed, where the bar (0.661) is within 0.03 of the ceiling.
7. **Generality costs little at home now:** five of the eight generalists score 0.629 to 0.637 there and the other
   three 0.596 to 0.608; the home specialist scores 0.639, the bar 0.543.
8. **Fresh run 8208 is not a generalist on the test** (0.81 of the gap under flicker, 74% surviving), though its
   validation had it surviving in every world (D57). The other fourteen runs stand on the test as validation showed.
9. **Stage 8's champions stand on these fresh starts as stage 8 found them:** 8102 a generalist at 400 generations,
   the other four not.
10. **Predictions:** 2, 3, 5 and 6 hold. 1 and 4 fail: I expected R1 and R3 to fail, with fewer than three generalists
    at 800 generations and one to three among the ten fresh runs.

### B. Reading
1. **A generalist was not a one-in-five accident.** Asked to cope with four worlds at once, evolution from random
   genomes gives one in about four runs of ten at 400 generations, and in three of five at 800.
2. **R1 and R3 hold exactly at their bar** (3 of 5, 5 of 10). One run fewer in either and it would not have held, and
   the rate's interval is wide. "About half" is as much as these runs say.
3. **Time is a lever, and not for every run.** Every run improved; two crossed over; the two that never survive under
   the spot at 400 still do not at 800.
4. **The spot and the flickering clouds divide the runs,** as D45 read it: every cell that is not a generalist fails
   under one or both, and all but the still cell cope with the shaded world.
5. **The strong sense, across worlds:** the generalists beat each world's own best simple rule, re-tuned there, in
   most of the nine worlds, held-back ones among them.
6. **As before:** one spoke mode, one sensor, a path into the worlds designed by hand. New here: the runs were made on
   the compiled life and judged on the reference, and the carried-on runs changed engine at generation 400.

### C. Decisions this surfaces (the owner's)
1. **Merge `fast` into `main`** (his pull request #1): the compiled life, the laptop's set-up, stage 8b.
2. **Add stage 8b to the write-up** (`docs/stages-4-5.md`). Recommended with the merge.
3. **What next.** A run now costs about 25 cents on a pod ($3.74 for these fifteen), so runs are no longer what is
   scarce.
   - Read the new generalists beside 8102 (local, free): are 8103 and 8104 circlers too, and what do 8101 and 8105
     lack under the spot?
   - Pin the rate: 30 more fresh runs would cost about $8.
   - Still open: the uniform mode; a single-precision kernel for the GPU (D54 C2).

**Impact:** this entry; `docs/data/stage8b/test/`; `docs/prereg/stage8b.md` (its outcome); `README.md`.

## D59 — The owner's decisions on D58: merged, the write-up, the reading, thirty more runs; and a correction to stage 8b's third criterion

**Date:** 2026-11-25  
**Why:** the owner on D58 C: "Merged, please write up then continue as you suggest with the cheap runs". Asked whether
the cheap runs meant the thirty fresh runs on pods, and shown the launch's terms, he chose "Yes, 30 runs
(Recommended)".

### Decided
1. **`fast` is in `main`:** the owner merged his pull request #1 (`35d91ce`).
2. **The compiled life and stage 8b are added to the write-up** (`docs/stages-4-5.md` §13, §14).
3. **Thirty more fresh runs pin the rate: stage 8c,** preregistered in `docs/prereg/stage8c.md` before any run.
   - Seeds 8211 to 8240, each exactly one of stage 8b's fresh runs, on the compiled life.
   - Criteria: E1, at least 15 of the 30 give a generalist; E2, at least 18 of the 30. Seven predictions.
   - On RunPod, on the terms he was shown: six cpu5c pods of 16 vCPUs at $0.56 an hour, five runs each, each pod
     deleted 2.8 hours after its launch, at most $9.41.
   - The test on this machine, on the reference, at seeds 65 and 66.
4. **The new generalists are read beside champion 8102** on this machine, with a plan and predictions of their own
   first.
5. **A correction to stage 8b, mine.** Its draft called the bar of R3, 5 of the 10 fresh runs, "the same share as
   stage 8's bar". It is not: stage 8's bar was 3 of 5.
   - R3 held as registered, at 5 of 10. At stage 8's share, 6 of 10, it would not have.
   - D58 stands for the criteria as they were registered; its B.2 ("exactly at their bar") is to be read with this.
   - Stage 8c carries both bars: E1 is a half, E2 is three in five.

**Impact:** this entry; `docs/stages-4-5.md`; `docs/prereg/stage8c.md`, `experiments/stage8c.py`, `tests/test_stage8c.py`;
`experiments/stage8b.py` (its runner takes another stage's seed and name), `cloud/launch_stage8b.sh` and
`cloud/run_stage8b.sh` (they take the stage); `docs/prereg/stage8b.md` (the correction, dated).

## D60 — The reading of stage 8b's cells: its plan and predictions, before it runs

**Date:** 2026-11-25  
**Why:** D59, item 4.

### Decided
1. **The probe** (`experiments/stage8b_read.py`): 60 fresh starts in each of the four trained worlds at seed 67, one
   process here, on the reference. A probe: it explains a result and sets no criterion.
   - **How nine cells move,** as stage 8's reading measured it (D44): the share of the day running, the turning during
     runs, the running and the speed toward the light in dim light, the fresh onsets a life.
     - the five strongest generalists: runs 8102, 8103 and 8104 at 800 generations, fresh runs 8202 and 8210;
     - runs 8103 and 8104 as they stood at 400 generations, before they were generalists;
     - runs 8101 and 8105 at 800 generations, which still never survive the spot.
   - **For the five generalists, world by world:** what removing the ring's links costs, and what removing the
     direction across the body costs.
2. **A circler is what D44 called one:** at home it runs more than 80% of the day and turns more than 0.03 rad a tick
   during runs.
3. **Predictions (written before the probe runs):**
   1. At least 3 of the 4 new generalists (8103 and 8104 at 800; 8202; 8210) are circlers at home, as champion 8102 is.
   2. At least 3 of the 4 need their ring's links where the cell is translucent and not when it is shaded: more than
      0.1 lost at home, under flicker and under the spot, less than 0.05 when shaded.
   3. At least 3 of the 4 read the direction across the body only when shaded: removing it costs more than 0.05 there
      and less than 0.02 at home.
   4. Time made circlers of runs 8103 and 8104: neither was one at 400 generations and both are at 800.
   5. The two runs that never survive the spot (8101 and 8105 at 800) are not circlers.
   6. Under the spot each of those two runs less than half as much of the day as champion 8102 does.
4. **What I know going in:** D45's reading of champion 8102 at 400 generations, and these cells' validation and test
   numbers (D57, D58). Nothing about how the new cells move.

**Impact:** this entry; `experiments/stage8b_read.py`, `tests/test_stage8b_read.py`.

## D61 — The reading of stage 8b's cells: five runs found the same kind of cell; time did not make circlers of two runs, it made their circling unbroken

**Date:** 2026-11-25  
**Why:** D60.  
**Ran:** `experiments/stage8b_read.py` (code `3a01205`), seed 67, 60 fresh starts in each of the four trained worlds,
one process here, 54 minutes, from a clean tree with warnings as errors; data in `docs/data/stage8b/read/`. A probe,
run once as planned.

### A. Measured
1. **All five generalists are circlers at home,** and the two runs that never survive the spot are not:

   | cell | fitness at home | running by day | turning during runs (rad a tick) | fresh onsets a life |
   |---|---|---|---|---|
   | 8102 at 800 | 0.624 | 94% | −0.068 | 8 |
   | 8103 at 800 | 0.632 | 95% | −0.046 | 11 |
   | 8104 at 800 | 0.623 | 98% | +0.079 | 16 |
   | fresh 8202 | 0.622 | 93% | −0.056 | 5 |
   | fresh 8210 | 0.625 | 96% | −0.081 | 12 |
   | 8103 at 400 | 0.559 | 93% | −0.059 | 600 |
   | 8104 at 400 | 0.590 | 95% | +0.056 | 84 |
   | 8101 at 800 | 0.551 | 36% | −0.013 | 332 |
   | 8105 at 800 | 0.553 | 34% | −0.014 | 390 |

   Run 8104 circles the other way from the other four.
2. **All five use the same parts in the same places** (fitness lost with each removed):

   | removed | home | flicker | spot | shaded |
   |---|---|---|---|---|
   | the ring's links | 0.31 to 0.45 | 0.25 to 0.37 | 0.39 to 0.46 | 0.004 to 0.009 |
   | the direction across the body | 0.00 | 0.003 to 0.008 | 0.001 | 0.12 to 0.15 |

3. **Runs 8103 and 8104 were circlers already at 400 generations.** What differs at 800 is that their running is
   hardly ever broken:

   | run | fresh onsets a life at home, at 400 and at 800 | under the spot | fitness under the spot (surviving) |
   |---|---|---|---|
   | 8103 | 600, then 11 | 579, then 4 | 0.468 (47%), then 0.585 (100%) |
   | 8104 | 84, then 16 | 75, then 4 | 0.475 (75%), then 0.572 (100%) |

4. **The two runs that never survive the spot** run a third of the day there (35% and 34%; champion 8102, 93%), turn
   less than 0.01 rad a tick, and all starve (fitness 0.158 and 0.160).
5. **When shaded the five do not all move alike:** four run 31% to 46% of the day; fresh run 8202 runs 82% of it,
   turning. All five lose 0.12 to 0.15 there without the direction across the body, and nothing without the ring's
   links.
6. **Predictions:** 1, 2, 3, 5 and 6 hold. 4 fails: I expected time to have made circlers of runs 8103 and 8104.

### B. Reading
1. **Five runs, from five random beginnings, arrived at the same kind of cell** that D45 found in champion 8102: where
   its body gives no direction it swims in circles, with its ring's links; where it shades itself it steers by the
   shading. One of them circles the other way, as arrivals that owe nothing to each other may.
2. **So the generalist is what this cell and these four worlds select,** and not an accident of one run's history.
3. **What time gave runs 8103 and 8104 was not the mechanism.** They had it at 400 generations. At 800 their circling
   is unbroken, and with that they follow the spot and outlast the clouds. That the one causes the other is not
   shown: the probe measured both and removed neither.
4. **The runs that fail are the other kind,** as D45 B.2 read run 8105 at 400: cells that run a third of the day and
   do not circle. Four hundred more generations improved them and left them that kind.
5. **Still not shown:** how a circle is biased toward the light (D36 B.2, D45 B.4). It is now a question about five
   cells.

### C. What this surfaces (the owner's)
1. **Is every generalist a circler?** Stage 8c's thirty runs will say how many generalists there are; the same
   measures on each would say whether there is any other kind. About a minute and a half a cell and world here.
2. **How the circle climbs** (D45 C3) is the open mechanism, and worth more now that five runs share it.

**Impact:** this entry; `docs/data/stage8b/read/`.

## D62 — Stage 8c's runs are made: thirty fresh runs on six pods in under two hours, for $6.44

**Date:** 2026-11-25  
**Why:** D59, item 3.  
**Ran:** `experiments/stage8c.py --phase fresh` (a clean tree on every pod), on six cpu5c pods of 16 vCPUs, on the
compiled life (Numba 0.68.1, numpy 2.4.6, Python 3.12.3), jobs from 15:18 to 17:17 UTC; data in
`docs/data/stage8c/fresh/`.

### A. The launch, as it went
1. **All six pods came up on the first try,** none on a slow host (the speed gate read 0.18 to 0.24 s). Five ran on an
   EPYC 9575F and one on an EPYC 4564P. Each passed the compiled life's and the stage's tests there (29 of 29).
2. **A pod's five runs took 97 to 117 minutes;** a generation 2.1 to 4.1 s (a run's mean).
3. **Cost: $6.44** (the balance, $54.36 before and $47.92 after), against a ceiling of $9.41: about 21 cents a run.
4. **Every job ended with exit 0, was pulled, and its pod deleted itself.** No pod is left.
5. **Two commits ran, with the same stage code.** Pods 1 to 3 ran `1e1f85b` and pods 4 to 6 `3a01205`: I committed the
   reading probe (D60) while the pods were still being set up. The second commit adds only that probe's files and
   log entry; nothing a run uses differs. Each run's manifest names its own commit.
   - *Put right:* the set-up's "staged" line named this checkout's commit at the end of the set-up, not the one it
     had sent, and so said `3a01205` for pods 2 and 3; it now names what it sent. And no commit is made here between
     a launch's first pod and its last pod's set-up.

### B. The runs, on validation (the compiled life; 12 fixed starts in each of the four worlds)
Not the test.

1. **Thirteen of the thirty survive at least ten starts of twelve in every world** (8211, 8213, 8215, 8218, 8219,
   8220, 8223, 8224, 8227, 8231, 8233, 8237, 8240). Two more (8235, 8238) do but for nine of twelve under flicker.
2. **Three are still cells** (8217, 8222, 8228).
3. **The other twelve** survive when shaded and mostly at home, and none of them survives a start under the spot but
   8212 (two of twelve).

### C. Next
The test, on the reference, on this machine: the thirty champions and two references in nine worlds on fresh starts
(seeds 65, 66), one process. E1, E2 and the seven predictions are read from it.

**Impact:** this entry; `docs/data/stage8c/fresh/`; `cloud/stage_pod.sh`.

## D63 — Stage 8c: seven of thirty fresh runs give a generalist; both criteria fail; over forty-five runs the rate at 400 generations is three in ten, not a half

**Date:** 2026-11-26  
**Why:** D59, D62.  
**Ran:** `experiments/stage8c.py --phase test` (code `43163d3`), on the reference, one process here, 6.9 hours, from a
clean tree with warnings as errors; seeds 65 and 66; data in `docs/data/stage8c/test/`.

### A. Measured
1. **The criteria:**

   | criterion | result |
   |---|---|
   | E1: at least 15 of the 30 fresh runs give a generalist | **fails:** 7 (8211, 8215, 8220, 8223, 8227, 8238, 8240) |
   | E2: at least 18 of the 30 do | **fails:** 7 |

2. **The rate at 400 generations from random genomes:** 7 of these 30 (23%; 95% interval 12% to 41%). Over all 45 runs
   made (stage 8's 5, stage 8b's 10, these 30): 13, which is 29% (18% to 43%).
3. **The thirty, by what they do** (the worlds, of the four trained in, in which a cell does the bar's job):

   | | runs | |
   |---|---|---|
   | all four: generalists | 7 | each also does the job in 4 or 5 of the 5 held-back worlds and beats the bar in 5 or 6 of the nine |
   | three: all but flicker | 8 | under flicker they close 0.83 to 0.89 of the gap, where 0.9 is the line |
   | two: home and shaded | 2 | |
   | one: shaded only | 10 | none does the job under the spot |
   | none: still cells | 3 | |

4. **The line under flicker is thin.** The seven generalists close 0.90 to 0.97 of the gap there (fitness 0.520 to
   0.549); the eight that miss close 0.83 to 0.89 (0.491 to 0.516); the bar is 0.559. Four of the seven are within
   0.03 of the line.
5. **Validation saw the fifteen as one group** (D62: thirteen surviving in every world and two nearly). The test
   divides them, seven and eight.
6. **Stage 8b's ten fresh runs gave 5 generalists and these thirty give 7.** By Fisher's exact test two samples of one
   rate differ that much about one time in eight (p = 0.13).
7. **The references stand:** champion 8102 a generalist on these starts too, champion 6402 not.
8. **Predictions:** 1, 2, 5, 6 and 7 hold. 3 and 4 fail: I expected 8 to 16 generalists and a rate over the 45 runs
   between 30% and 50%. It is 7, and 29%.

### B. Reading
1. **A generalist emerges in about three runs of ten at 400 generations,** not in about half, as stage 8b's fifteen
   runs suggested (D58 B.1). With 45 runs the rate lies between 18% and 43%. D58's "about half" is withdrawn for 400
   generations.
2. **What stage 8b said of 800 generations stands on its five runs and no more:** three of five, and every run
   better than at 400.
3. **About half the runs do something less than the criterion asks.** Counted after the fact, and so a description
   and not a result: 22 of the 45 runs do the bar's job under the spot at 400 generations (49%; 35% to 63%), the
   world that divides the runs most sharply. Of the 15 here that do, 8 fall short only under the flickering clouds,
   and by little.
4. **That is the place stage 8b's two late arrivals stood.** Runs 8103 and 8104 at 400 generations failed under
   flicker and the spot while already circling (D61), and 400 more generations carried both over. Whether the same
   holds for these eight is not known: none of them has been carried on, and none has been read.
5. **The count of generalists depends on a line drawn at 0.9 of a gap,** with eleven cells within 0.07 of it under
   flicker. The criteria were registered on that line and are read on it; the fifteen-and-eight picture is the better
   description of what the runs made.

### C. Decisions this surfaces (the owner's)
1. **Carry stage 8c's eight near-misses on to 800 generations** (and, as a control, some of the runs that do not
   follow the spot): does time carry them over, as it did runs 8103 and 8104? Eight runs of 400 generations are about
   $2 on pods. It would need its plan and criterion first.
2. **Read the fifteen** with stage 8b's probe (local, free, about a quarter of an hour): are all of them circlers,
   and do the eight differ from the seven in how often their running breaks (D61 B.3)?
3. **Merge `stage8c`** when he has looked: the write-up, stage 8c, the reading (D61).
4. **Still open:** how a circle climbs toward the light (D45 C3); the uniform mode; a single-precision kernel for
   the GPU (D54 C2).

**Impact:** this entry; `docs/data/stage8c/test/`; `docs/prereg/stage8c.md` (its outcome); `README.md`;
`docs/stages-4-5.md` (the rate, corrected where it is stated).

## D64 — The owner's decisions on D63: all four

**Date:** 2026-11-26  
**Why:** the owner on D63 C: "Yes to all".

### Decided
1. **Stage 8c and the reading of stage 8b's cells are added to the write-up** (`docs/stages-4-5.md` §15, §16), and
   `stage8c` is merged into `main`.
2. **Stage 8d: stage 8c's eight near-misses are carried on to 800 generations,** as stage 8b carried stage 8's runs
   on, to see whether time carries them over as it carried runs 8103 and 8104.
   - The eight: 8213, 8218, 8219, 8224, 8231, 8233, 8235, 8237 (they do the bar's job in all but flicker, D63 A.3).
   - **A control of four runs that do not follow the spot,** chosen by a rule fixed here, before any run: of stage
     8c's runs that neither follow the spot nor are still cells, the four with the highest mean fitness over the four
     trained worlds on stage 8c's test. They are 8212 (0.517), 8226 (0.426), 8230 (0.422) and 8225 (0.419).
   - Its plan, criteria and predictions in `docs/prereg/stage8d.md` before any run; the launch's terms put to the
     owner before it (his standing rule for every launch).
3. **The fifteen runs of stage 8c that follow the spot are read beside each other** (the seven generalists and the
   eight near-misses), with stage 8b's probe's measures; its plan and predictions first.
4. **A single-precision engine for the GPU** (D54 C2): its plan and check first (`docs/prereg/fast32.md`), on a branch
   of its own. Its speed can only be measured on the owner's laptop.

**Impact:** this entry; `docs/stages-4-5.md`.

## D65 — Stage 8d preregistered and built: the near-misses carried on, with a control; the fifteen read beside each other

**Date:** 2026-11-26  
**Why:** D64, items 2 and 3.

### Decided
1. **Stage 8d** (`docs/prereg/stage8d.md`, `experiments/stage8d.py`): stage 8c's eight near-misses and four controls
   carried on from generation 400 to 800 on the compiled life; stage 8's test on the reference at seeds 70 and 71.
   - Criteria: N1, at least 5 of the 8 near-misses are generalists at 800 generations; N2, at most 1 of the 4 controls
     is. Six predictions.
   - Stage 8b's runner carries on any finished run now, not only stage 8's (`source_run`).
2. **The reading of the fifteen** (`experiments/stage8d_read.py`, the draft's §7): stage 8c's seven generalists and
   eight near-misses, movement only, seed 72, one process here. Five predictions.
3. **Tried here:** a quick stage 8c run carried on by stage 8d's runner and read by its test; the probe at the smoke
   test's size (9 tests pass, with stage 8b's and 8c's).
4. **The launch waits for the owner's word on its terms.**

**Impact:** this entry; `docs/prereg/stage8d.md`; `experiments/stage8d.py`, `experiments/stage8d_read.py`,
`tests/test_stage8d.py`, `tests/test_stage8d_read.py`; `experiments/stage8b.py`.

## D66 — The reading of the fifteen: the near-misses move as the generalists do; what keeps them under the line is not broken running

**Date:** 2026-11-26  
**Why:** D65, item 2.  
**Ran:** `experiments/stage8d_read.py` (code `7ac8e0e`), seed 72, 60 fresh starts in each of the four trained worlds,
one process here, 51 minutes, from a clean tree with warnings as errors; data in `docs/data/stage8d/read/`.

### A. Measured
1. **Fourteen of the fifteen are circlers at home** by D44's rule. The fifteenth, generalist 8215, runs 98% of the day
   there but turns only 0.018 rad a tick, under the rule's 0.03.
2. **The eight near-misses move as the seven generalists do** (medians, generalists against near-misses):

   | world | running by day | fresh onsets a life | fitness |
   |---|---|---|---|
   | home | 0.917 / 0.933 | 22.5 / 21.5 | 0.614 / 0.610 |
   | flicker | 0.823 / 0.823 | 285 / 242 | 0.557 / 0.542 |
   | spot | 0.928 / 0.928 | 8.1 / 8.5 | 0.555 / 0.547 |
   | shaded | 0.830 / 0.667 | 124 / 165 | 0.612 / 0.627 |

3. **Under flicker the near-misses do not break their running more often:** their median is lower (242 against 285).
   What differs is fitness, 0.015 lower; survival is alike (77% to 88% against 85% to 93%).
4. **One cell in each group runs in broken spells in every world:** near-miss 8219 (about 440 fresh onsets a life at
   home) and generalist 8238 (about 136).
5. **When shaded they move in two ways,** as stage 8b's did (D61 A.5): some run most of the day with few onsets, some
   run half of it in hundreds of short spells; both kinds are among the generalists and among the near-misses.
6. **Predictions:** 5 holds. 3 holds only nominally: the two medians agree to three digits (0.823). 1, 2 and 4 fail: I
   expected all fifteen to be circlers, and the near-misses' running to break more often under flicker and at home.

### B. Reading
1. **The near-misses are the generalists' kind of cell,** circlers that follow the spot, and fall short of the line
   under flicker by a little fitness, not by moving differently.
2. **So D61's account of runs 8103 and 8104** (time made their running unbroken, and with that they arrived) **does not
   describe what keeps these eight under the line.** Their running is already unbroken.
3. **Whether time carries them over is what stage 8d's runs test.** If it does, it will be by small gains under
   flicker that these measures cannot see.
4. **The line under flicker separates cells that move alike,** as D63 B.5 suspected from the counts.

**Impact:** this entry; `docs/data/stage8d/read/`.

## D67 — The owner's OK on stage 8d's launch; the launch

**Date:** 2026-11-26  
**Why:** D65, item 4. Asked with the launch's terms (four cpu5c pods of 16 vCPUs at $0.56 an hour, three runs each,
each pod deleted 2.2 hours after its launch: at most $4.93), the owner chose "Launch, 12 runs (Recommended)".

### Decided, and done
1. **Launched 11:49 to 11:57 UTC; all four pods up on the first try,** none on a slow host: three on an EPYC 9575F, one
   on an EPYC 4565P. Each passed the tests there (29 of 29) and staged commit `7ac8e0e`.
2. **The answer was given before the launch and is recorded after it** (`docs/prereg/stage8d.md` §8): the commit the
   pods run has the plan and not this answer.

**Impact:** this entry; `docs/prereg/stage8d.md`.

## D68 — Stage 8d's runs are made: twelve runs carried on to 800 generations on four pods, for about $3.56

**Date:** 2026-11-26  
**Why:** D67.  
**Ran:** `experiments/stage8d.py --phase extend` (code `7ac8e0e`, a clean tree on every pod), on four cpu5c pods of 16
vCPUs, on the compiled life, jobs from 11:52 to 13:35 UTC; data in `docs/data/stage8d/extend/`.

### A. The runs, as they went
1. **A pod's three runs took 81 to 99 minutes;** a generation 4.0 to 4.9 s (a run's mean).
2. **Cost: about $3.56,** from each pod's launch to its deletion at $0.56 an hour, against a ceiling of $4.93. The
   balance fell more ($47.92 to $43.40): a lattice-lab pod ran on the account at the same time.
3. **Every job ended with exit 0, was pulled, and its pod deleted itself.** No pod is left.
4. **The re-validation before generation 401 gave stage 8c's own number, to the last digit, for all twelve runs.** The
   compiled life gives the same bits on the three kinds of host these runs met (EPYC 9575F, 4565P, 4564P).

### B. The runs, on validation (the compiled life; 12 fixed starts in each world). Not the test.

| run | at 400: flicker (surviving) | at 800: flicker (surviving) | at 800: the spot (surviving) |
|---|---|---|---|
| near-misses 8213, 8218, 8219, 8224, 8231, 8233, 8235, 8237 | 0.488 to 0.566 (75% to 92%) | 0.601 to 0.633 (100%) | 0.595 to 0.617 (100%) |
| control 8212 | 0.408 (58%) | 0.609 (100%) | 0.601 (100%; at 400, 0.399 and 17%) |
| controls 8226, 8230, 8225 | 0.379 to 0.461 (42% to 67%) | 0.488 to 0.566 (67% to 92%) | 0.141 to 0.167 (0%) |

1. **All eight near-misses survive every validation start in all four worlds at 800 generations,** and gained most
   under flicker (by 0.04 to 0.13).
2. **One control, run 8212, now follows the spot.** At 400 generations it did the bar's job at home and when shaded
   only; at 800 it survives every validation start in all four worlds.
3. **The other three controls still never survive under the spot.**

### C. Next
The test, on the reference, on this machine: the twelve runs' champions at 800 and at 400 and two references in nine
worlds on fresh starts (seeds 70, 71), one process. N1, N2 and the six predictions are read from it.

**Impact:** this entry; `docs/data/stage8d/extend/`.

## D69 — Stage 8d: time carries every near-miss well over the line, and one run of four that did not follow the spot; both criteria hold

**Date:** 2026-11-26  
**Why:** D65, D68.  
**Ran:** `experiments/stage8d.py --phase test` (code `0083e2d`), on the reference, one process here, 6.1 hours, from a
clean tree with warnings as errors; seeds 70 and 71; data in `docs/data/stage8d/test/`.

### A. Measured
1. **The criteria:**

   | criterion | result |
   |---|---|
   | N1: at least 5 of the 8 near-misses are generalists at 800 generations | **holds:** all 8 |
   | N2: at most 1 of the 4 controls is a generalist at 800 generations | **holds:** 1 (8212) |

2. **The near-misses at 800 generations are well over the line, not at it:** under flicker they close 1.07 to 1.16 of
   the gap (0.9 is the line). Each does the bar's job in all five held-back worlds and beats the bar in 6 to 8 of the
   nine. Champion 8102 (stage 8's generalist, at 400) beats it in 6.
3. **Every one of the twelve runs is better at 800 than at 400** over the trained worlds: the near-misses by +0.019 to
   +0.048, the controls by +0.016 to +0.088. Under flicker the near-misses' share of the gap rose by 0.07 to 0.21.
4. **On these starts five of the eight near-misses were generalists already at 400** (8218, 8219, 8224, 8231, 8237),
   where stage 8c's test found none. At 400 they close 0.875 to 1.00 of the gap under flicker. Here the flicker bar
   is a run-and-wait rule at 0.537; on stage 8c's starts it was B8 at 0.559.
5. **The control that crossed, run 8212,** went under the spot from 0.74 of the gap to 1.23, and under flicker from
   0.71 to 1.06. At 400 it was the control nearest to following the spot.
6. **The other three controls still fail under the spot** (0.01 to 0.08 of the gap) and under flicker, though each is
   better at home.
7. **The references stand:** champion 8102 a generalist, champion 6402 not.
8. **Predictions:** 1, 2, 3 and 6 hold. 4 and 5 fail: I expected none of the twelve champions at 400 to be a
   generalist on these starts (five are), and no control to do the bar's job under the spot at 800 (8212 does).

### B. Reading
1. **Time carries the near-misses over, and well over.** At 800 generations all eight are generalists as strong as any
   found, with room to spare under flicker.
2. **"Carried over" says more than the test can at the line.** At 400 these cells sit on it, and which side a test
   puts them depends on its starts and on the bar those starts choose. What is robust is the gain: every one is
   better, and none is near the line at 800.
3. **Time rarely makes a run follow the spot.** One control in four here, the one nearest to doing so already; none of
   two in stage 8b (runs 8101 and 8105). Five of six runs that did not follow the spot at 400 still do not at 800.
4. **What seems to matter at 400 is the kind of cell.** Stage 8b's two late arrivals were circlers that did not yet do
   the job under the spot (D61); its two runs that never arrived were not circlers. Whether the three controls that
   did not cross are circlers, and whether run 8212 was one at 400, has not been read.
5. **No rate at 800 generations follows from these runs.** The twelve were chosen, eight for being near the line.

### C. Decisions this surfaces (the owner's)
1. **Merge `stage8d` into `main`:** stage 8d, the reading of the fifteen (D66), and the single-precision engine (D70).
2. **Add stage 8d and the reading of the fifteen to the write-up.**
3. **What next** (recommended in this order):
   - **Read the controls** (local, free, about 10 minutes): were run 8212 and the three that did not cross circlers at
     400? If circling at 400 is what predicts a generalist at 800, the rate at 800 can be guessed from the readings.
   - **The rate at 800 generations:** carry stage 8c's other eighteen runs on (its seven generalists, eight runs that
     do not follow the spot, and three still cells), so that all thirty are at 800: about $5 on pods.
   - **The single-precision engine on the laptop's GPU** (D70); then whether searches may use it.
   - **How a circle climbs toward the light** (D45 C3), now a question about many cells.

**Impact:** this entry; `docs/data/stage8d/test/`; `docs/prereg/stage8d.md` (its outcome); `README.md`.

## D70 — A single-precision life for the GPU: built, and its check on the CPU holds; its speed on a GPU waits for the owner's laptop

**Date:** 2026-11-26 (the engine was built and checked earlier the same day, on branch `fast32`; this entry waited for
stage 8d's test so the log stays in order).  
**Why:** D64, item 4; D54 C2.

### Decided, and done
1. **What was built** (`protocell/fast32.py`, `protocell/fast32_cuda.py`; plan `docs/prereg/fast32.md`): the compiled
   life with most of its arithmetic in single precision.
   - In double: the cell's place, its heading, its reserve and damage, the light's source, and the outcome's sums.
   - In single: everything else.
   - Specialised to the stages' cell (16 wall nodes, 8 core neurons).
   - The double engine, the searches' mappers and the check take a precision (`precision="single"`).
   - Its GPU code compiles here with 127 of about 2,600 instructions in double, most of them loads, stores and
     conversions.
2. **Its check, part agree, ran on this machine's CPU** before any use, against criteria written first, on the double
   engine's starts and luck (`docs/data/fast/agree-single/`, code `a8792eb`, 37 minutes):
   - S1 to S5 all hold: every pair's mean fitness within 0.006 of the reference's; no interval misses 0; the pooled
     difference +0.0004 [−0.0008, +0.0016]; the ranking alike (Spearman 0.979 and 0.964, against 0.898); 17 lives
     survive in the reference only and 20 in the single-precision life only (p = 0.74).
   - All four predictions hold. Its lives part from the reference sooner than the double engine's: 61% of paired lives
     agree within 0.001 (the double engine 74%).
3. **On a CPU it is about 1.4 times faster than the double engine** (0.24 against 0.34 microseconds a cell-tick here).
4. **The laptop script times it on the GPU** (`python laptop.py`), beside the laptop's CPU. Tested here in a fresh copy
   with Python 3.13, pip only and a stand-in for `nvidia-smi`; not yet on a GPU.
5. **Searches stay on the double engine** until the owner says otherwise (the plan's §4).

**Impact:** this entry; the merge of `fast32` (`protocell/fast32.py`, `protocell/fast32_cuda.py`, `protocell/fast.py`,
`experiments/fastcheck.py`, `laptop.py`, `tests/test_fast32.py`, `tests/test_fastcheck.py`, `docs/prereg/fast32.md`,
`docs/data/fast/agree-single/`).

## D71 — The owner's decisions on D69: merge, the write-up, and on as recommended

**Date:** 2026-11-27  
**Why:** the owner on D69 C: "merge, add stage 8, carry on as recommended".

### Decided
1. **Stage 8d, the reading of the fifteen and the single-precision engine are added to the write-up**
   (`docs/stages-4-5.md` §13, §17), and `stage8d` is merged into `main`.
2. **As recommended, in order:**
   - **The circling of stage 8c's runs that do not follow the spot is read at 400 generations,** with stage 8b's
     runs 8101 and 8105 beside them. From it, before any of them is carried on, each run's outcome at 800 generations
     is foretold: a circler at 400 becomes a generalist at 800, a run that does not circle does not.
   - **Stage 8e: the other eighteen of stage 8c's runs are carried on to 800 generations** (its seven generalists, its
     eight other runs that do not follow the spot, its three still cells), so that all thirty are at 800, and all
     thirty champions at 800 are tested together on fresh starts: the rate at 800 generations from runs nobody chose.
     Its plan, criteria and predictions in `docs/prereg/stage8e.md` before any run; the launch's terms put to the
     owner before it.
   - **Then how a circle climbs toward the light** (D45 C3).
3. **The single-precision engine's speed on a GPU** waits for the owner's laptop.

**Impact:** this entry; `docs/stages-4-5.md`.

## D72 — Stage 8e preregistered and built: all thirty of stage 8c's runs to 800 generations, and a forecast from circling first

**Date:** 2026-11-27  
**Why:** D71, item 2.

### Decided
1. **Stage 8e** (`docs/prereg/stage8e.md`, `experiments/stage8e.py`): the eighteen of stage 8c's runs not carried on
   before, carried on to 800 generations; then all thirty champions at 800 tested together on the reference (seeds 75
   and 76). Criterion H: at least 15 of the 30 are generalists at 800. Six predictions.
2. **The reading first** (`experiments/stage8e_read.py`, the draft's §2, seed 73): the circling at 400 of stage 8c's
   fifteen runs that did not follow the spot and of stage 8b's runs 8101 and 8105. Five predictions.
3. **The forecast** (the draft's §3): from the reading, before any run, each run's outcome at 800 generations is
   written down: a run that followed the spot at 400 will be a generalist at 800; a run that did not will be if and only
   if it circled at 400. The test scores it.
4. **Tried here:** a quick stage 8c run carried on by stage 8e's runner and read by its test, with a stand-in reading;
   the reading at the smoke test's size (5 tests pass).
5. **The launch waits for the reading, the forecast, and the owner's word on its terms.**

**Impact:** this entry; `docs/prereg/stage8e.md`; `experiments/stage8e.py`, `experiments/stage8e_read.py`,
`tests/test_stage8e.py`, `tests/test_stage8e_read.py`.

## D73 — Stage 8e's reading: no run that failed to follow the spot circles at 400; what marks the runs that did, or came to, is running nearly all day; the forecast, before any run

**Date:** 2026-11-27  
**Why:** D72, item 2.  
**Ran:** `experiments/stage8e_read.py` (code `5629e9e`), seed 73, 60 fresh starts at home and under the spot, one
process here, 33 minutes, from a clean tree with warnings as errors; data in `docs/data/stage8e/read/`.

### A. Measured
1. **None of the seventeen is a circler by D44's rule** (at home: running more than 80% of the day, turning more than
   0.03 rad a tick).
2. **The control that crossed, 8212, runs as the generalists do:** 94% of the day at home, 13.5 fresh onsets a life
   (D66's fifteen: 86% to 99%, 2 to 136). It turns 0.018 rad a tick, under the rule's 0.03, as generalist 8215 does.
3. **Every other run that did not follow the spot runs 16% to 67% of the day at home, in broken spells** (104 to 746
   fresh onsets a life): the three controls that did not cross, the eight runs that cope only when shaded, and stage
   8b's runs 8101 and 8105 at 400 (44% and 24%). The still cells do not run.
4. **Predictions:** 2, 3, 4 and 5 hold. 1 fails: I expected 8212 to be a circler at 400 by the rule.

### B. Reading
1. **The runs that followed the spot, or came to with time, run nearly all day in unbroken spells; the others do
   not.** The rule's turning threshold does not separate them: it puts 8212 and generalist 8215 on the wrong side.
2. **The forecast follows the rule as registered** (`docs/prereg/stage8e.md` §3): the fifteen runs that followed the
   spot at 400 will be generalists at 800, the fifteen that did not will not, 8212 among them. Exactly 15 of 30 at 800
   is H's bar. The forecast for 8212 is likely to fail, since stage 8d's test found it a generalist at 800.
3. **A second forecast, written after this reading and so not a prediction:** running more than 80% of the day at home
   at 400 foretells a generalist at 800. It differs from the registered one only for 8212, whose outcome is known.
   For the eleven runs not yet carried on that did not follow the spot, both forecast no generalist.

**Impact:** this entry; `docs/data/stage8e/read/`; `docs/prereg/stage8e.md` §3 (the forecast).

## D74 — Stage 8e's launch; how a circle climbs: its plan and predictions, before it runs

**Date:** 2026-11-27  
**Why:** D72, D73; D71, item 2 (how a circle climbs, the third recommendation).

### Decided, and done
1. **Stage 8e's launch, on the owner's word** ("Launch, 18 runs (Recommended)", given before it and recorded in
   `docs/prereg/stage8e.md` §8): six cpu5c pods of 16 vCPUs at $0.56 an hour, each deleted 2.2 hours after its launch,
   at most $7.39. Launched 16:10 to 16:23 UTC; one slow host given back; all six staged commit `38bb16d` and passed the
   tests there (31).
2. **How a circle climbs** (`docs/prereg/circle.md`, `experiments/circle_read.py`): a probe, no criterion. The five
   circling generalists of D61, at home, 60 fresh starts at seed 77, closed loop (speed, turning and curvature sorted
   by the trend of the light the cell felt) and open loop (the network alone on rising and falling light, dim and
   bright). Four predictions: they curve less while the light rises; speed changes less; the same open loop; all five
   climb.
3. **It runs on this machine while the pods run,** one process.

**Impact:** this entry; `docs/prereg/stage8e.md`; `docs/prereg/circle.md`; `experiments/circle_read.py`,
`tests/test_circle_read.py`.

## D75 — How a circle climbs: by speed, not curvature. The circlers swim faster while the light they feel rises and slower while it falls; the network alone on steady ramps does not, so the response is not yet shown

**Date:** 2026-11-27  
**Why:** D74, item 2.  
**Ran:** `experiments/circle_read.py` (code `255ee3b`), seed 77, the five circling generalists at home (60 fresh starts),
one process here, 7 minutes, from a clean tree with warnings as errors; data in `docs/data/circle/`.

### A. Measured
1. **All five climb at home:** their velocity toward the source while moving averages +0.20 to +0.35 R a tick.
2. **Sorted by the trend of the light each felt, the curvature hardly changes and the speed does** (falling third /
   middle / rising, speed as a share of full speed):

   | cell | speed | curvature, rising over falling |
   |---|---|---|
   | 8102 at 800 | 0.57 / 0.61 / 0.68 | 1.03 |
   | 8103 at 800 | 0.50 / 0.57 / 0.71 | 1.08 |
   | 8104 at 800 | 0.65 / 0.63 / 0.66 | 0.98 |
   | fresh 8202 | 0.52 / 0.59 / 0.78 | 1.05 |
   | fresh 8210 | 0.63 / 0.70 / 0.80 | 1.06 |

   In four of the five the falling third is slower than the middle and the rising third faster, so the difference is
   not just that fast moves make big trends in both directions. Toward the source the rising third moves at 3.7 to 4.3
   R a tick, and away from it the falling third at 2.3 to 2.8: the circle is faster on the side that faces the light.
   The turning rises with the speed (both come from the total beat), so the curvature stays put.
3. **The network alone does not do it on steady ramps:** with the light even across the wall and rising or falling by
   0.2% a tick for 200 ticks, curvature changes by under 6% and speed by under 17%, and in dim light four of the five
   swim slightly slower on a rise, not faster.
4. **Predictions:** 4 holds. 1, 2 and 3 fail: I expected the curvature to fall while the light rises, the speed to
   change little, and the same in open loop.
5. **Disclosed:** part B does not depend on the length of the day, so the smoke test that ran before the plan was
   written gave its real numbers, and I saw them before committing the plan (whose §4 wrongly says those numbers were no
   guide). The predictions had been written in the probe's code before that smoke test and were not changed after it;
   prediction 3 already looked likely to fail there.

### B. Reading
1. **These circles climb by speed, not by curvature:** each cell swims faster on the half of its circle that faces the
   light and slower on the half that faces away, so its circles drift toward the light. That is not how a sea urchin's
   sperm steers.
2. **The response that makes this is not shown.** Steady ramps do not evoke it. In closed loop the felt light rises and
   falls with each turn of the circle (about every 70 to 120 ticks at these turning rates), and a network can answer an
   oscillating light differently from a steady ramp. Or the speed differs around the circle for reasons of the
   network's own rhythm that the light only phase-locks.
3. **So the next probe is the oscillating light:** the network alone, the light rising and falling at a circle's period,
   to see whether its speed locks to the rising half.

### C. Decisions this surfaces (the owner's)
1. **The oscillating-light probe** (local, free, minutes): plan and predictions first.
2. Stage 8e runs on (D74); its test follows.

**Impact:** this entry; `docs/data/circle/`.

## D76 — How a circle climbs, part C: the oscillating light, its plan and predictions before it runs

**Date:** 2026-11-27  
**Why:** D75 C1. Part of the question the owner said to carry on with (D71, "how a circle climbs").

### Decided
1. **The probe** (`experiments/circle_wave.py`, `docs/prereg/circle.md` §5): the network alone under light that rises
   and falls by 4% at the period of the cell's own circle (and at half and twice it), dim and bright. Three predictions:
   faster in the rising third at its own period in dim light, for at least 4 of the 5; the same lean as in closed loop;
   curvature unchanged.
2. **Its smoke test computes real numbers** (part C does not depend on the length of the day), so neither it nor the
   tests run before this is committed. D75 A.5 is the reason.

**Impact:** this entry; `docs/prereg/circle.md` §5; `experiments/circle_wave.py`, `tests/test_circle_wave.py`.

## D77 — How a circle climbs, part C: the network alone answers an oscillating light with oscillating speed, late, so whether it is faster while the light rises depends on how fast the light rises and falls

**Date:** 2026-11-27  
**Why:** D76.  
**Ran:** `experiments/circle_wave.py` (code `3807243`), one process here, 4 seconds, from a clean tree with warnings as
errors; data in `docs/data/circle/wave/`.

### A. Measured
Each network alone, the light even across its wall, multiplied by exp(0.04 sin(2 pi t / P)); speed in the rising third
of the felt trend over speed in the falling third (dim light / bright):

| cell | P = half its circle | P = its circle | P = twice its circle |
|---|---|---|---|
| 8102 at 800 | 1.90 / 2.14 | 1.15 / 1.10 | 0.73 / 0.62 |
| 8103 at 800 | 2.06 / 2.44 | 1.28 / 0.85 | 0.72 / 0.77 |
| 8104 at 800 | 1.32 / 1.82 | 1.01 / 0.97 | 0.75 / 0.77 |
| fresh 8202 | 2.14 / 2.11 | 0.91 / 0.78 | 0.84 / 0.86 |
| fresh 8210 | 1.43 / 1.74 | 1.89 / 1.45 | 0.67 / 0.72 |

1. **Every network answers the oscillating light with oscillating speed,** strongly: at half its circle's period it
   swims 1.3 to 2.4 times as fast in the rising third as in the falling one; at twice the period, 0.62 to 0.86 times.
2. **At its own circle's period the lean is mixed:** 1.15, 1.28, 1.01, 0.91 and 1.89 in dim light; four of the five
   lean the way they lean in closed loop (D75), 8202 the other way.
3. **The curvature changes by up to 12%** between the thirds.
4. **Predictions:** 2 holds. 1 and 3 fail: I expected at least 4 of the 5 to be 10% faster in the rising third at their
   own period, and the curvature to stay within 5%.

### B. Reading
1. **The response the closed loop needs exists, and it is a delayed one.** A network's speed follows the light's
   change late. On a slow swing the peak of speed falls after the rise is over; on a fast one, within it. A steady
   ramp, once the senses have adapted, is no swing at all, which is why D75's ramps showed nothing.
2. **So whether a circle climbs depends on its period and its delay together.** In closed loop the felt light swings
   once a turn, and these cells are faster on the side that faces the light. That fits a delay matched to the circle,
   but the timing in closed loop is set by the geometry of the circle as well, and has not been measured. It is a
   reading, not shown.
3. **Not a sperm's steering, and not a bacterium's either:** neither curvature nor straight runs, but a circling speed
   that swings with the light, late.

### C. Decisions this surfaces (the owner's)
1. **Measure the delay and the circle's timing in closed loop:** the phase of each cell's speed against the felt light
   over one turn, beside the open loop's phase at that period (local, free). It would show whether the delay is matched
   to the circle, which is the claim B.2 stops short of.
2. **Stage 8e** runs on; its test follows.

**Impact:** this entry; `docs/data/circle/wave/`.

## D78 — Stage 8e's runs are made: eighteen runs carried on to 800 generations on six pods, for about $4.70

**Date:** 2026-11-27  
**Why:** D71, D73, D74.  
**Ran:** `experiments/stage8e.py --phase extend` (code `38bb16d`, a clean tree on every pod), on six cpu5c pods of 16
vCPUs, on the compiled life, jobs from 16:14 to 17:48 UTC; data in `docs/data/stage8e/extend/`.

### A. The runs, as they went
1. **A pod's three runs took 69 to 91 minutes** from its campaign's start to the last pull; a generation 3.8 to 4.7 s (a run's mean), 2.1 to 2.3 s for the
   three still cells.
2. **Cost: about $4.70,** from each pod's launch to its deletion at $0.56 an hour, against a ceiling of $7.39. It
   includes a pod turned away after a minute for a slow host (13.7 s on the speed gate) and launched again.
3. **Every job ended with exit 0, was pulled, and its pod deleted itself.** No pod is left.
4. **The re-validation before generation 401 gave stage 8c's own number, to the last digit, for all eighteen runs.**

### B. The runs, on validation (the compiled life; 12 fixed starts in each world). Not the test.

| run | at 400: the spot (surviving) | at 800: the spot (surviving) | at 800: flicker (surviving) |
|---|---|---|---|
| stage 8c's generalists 8211, 8215, 8220, 8223, 8227, 8238, 8240 | (generalists at 400) | 0.594 to 0.613 (100%) | 0.585 to 0.628 (92% to 100%) |
| 8216, 8229, 8234 (coped only when shaded at 400) | 0.134 to 0.142 (0%) | 0.585 to 0.598 (100%) | 0.590 to 0.611 (100%) |
| 8214, 8221, 8232, 8236, 8239 (coped only when shaded at 400) | 0.145 to 0.178 (0%) | 0.135 to 0.175 (0%) | 0.445 to 0.575 (67% to 100%) |
| still cells 8217, 8222, 8228 | 0.135 to 0.141 (0%) | 0.135 to 0.140 (0%) | 0.168 to 0.185 (0% to 8%) |

1. **Stage 8c's seven generalists survive every validation start in all four worlds at 800 generations,** but for
   one start of twelve under flicker (8238).
2. **Three of the eight runs that coped only when shaded now follow the spot.** At 400 generations runs 8216, 8229 and
   8234 never survived it; at 800 they survive every validation start in all four worlds. None of the three circled at
   400 (D73: they ran 22%, 67% and 51% of the day at home), so §3's forecast says none would be a generalist at 800.
3. **The other five still never survive under the spot, and the three still cells are still.**
4. **On these numbers prediction 4 is in doubt and H is not:** if the test agrees with validation, 19 of the 30 are
   generalists. The test decides; validation has differed from it before (D63).

### C. Next
The test, on the reference, on this machine: the thirty champions at 800 and champions 8102 and 6402 in nine worlds on
fresh starts (seeds 75, 76), one process. H, the rate at 800, the forecast's accuracy and the six predictions are read
from it.

**Impact:** this entry; `docs/data/stage8e/extend/`.

## D79 — Stage 8e: given 800 generations, 19 of stage 8c's 30 runs give a generalist, and H holds; circling at 400 does not foretell which runs, so prediction 4 fails

**Date:** 2026-11-28  
**Why:** D71, D73, D78.  
**Ran:** `experiments/stage8e.py --phase test` (code `3739238`), on the reference, one process here, 7.4 hours, from a
clean tree with warnings as errors; seeds 75 and 76; data in `docs/data/stage8e/test/`.

### A. Measured
1. **The criterion:**

   | criterion | result |
   |---|---|
   | H: at least 15 of the 30 runs' champions are generalists at 800 generations | **holds:** 19 |

2. **The rate at 800 generations, from runs nobody chose:** 19 of 30, 63% (95% interval 46% to 78%). The same thirty
   runs at 400 generations, on stage 8c's test: 7.
3. **By what each run was at 400 (stage 8c's test):**

   | at 400 | generalists at 800 |
   |---|---|
   | generalists | 7 of 7 |
   | near-misses (short only under flicker) | 8 of 8 |
   | stage 8d's four controls (did not follow the spot) | 1 of 4 (8212) |
   | the other eight that did not follow the spot | 3 of 8 (8216, 8229, 8234) |
   | still cells | 0 of 3 |

4. **The thirty split cleanly:** under the spot the nineteen generalists close 1.15 to 1.25 of the gap and the other
   eleven 0.11 or less. Every run that follows the spot at 800 is a generalist, and every run that followed it at 400
   is one at 800.
5. **The three runs that crossed are well over the line,** not at it: 8216, 8229 and 8234 close 1.15 to 1.20 of the
   gap under the spot and 1.01 to 1.02 under flicker. At 400 none survived a validation start under the spot (D78);
   at home they ran 22%, 67% and 51% of the day and did not circle (D73).
6. **Every generalist travels:** 18 of the 19 do the bar's job in all five held-back worlds, 8220 in four (0.87 of the
   gap under the sweep with clouds). Each beats the bar in 5 to 8 of the nine worlds; all nineteen beat it at home,
   under the spot, when shaded, in the tighter economy and under the slow spot, and none at the fixed mouth (0.96 to
   0.99 of the gap there). At home they score 0.611 to 0.629, the home specialist 6402 0.631, the bar 0.539.
7. **On fresh starts the earlier verdicts stand:** stage 8d's eight near-misses and control 8212 are generalists
   again and its other three controls are not; champion 8102 is a generalist and 6402 is not.
8. **The forecast (`docs/prereg/stage8e.md` §3) is right for 26 of the 30:** for all fifteen runs that followed the
   spot at 400, and for 11 of the 15 that did not. It is wrong for 8212, as it said it would likely be, and for 8216,
   8229 and 8234. The second forecast written there (running over 80% of the day at 400; not a prediction) is right
   for 8212 and wrong for the other three.
9. **Predictions:** 1, 2, 3, 5 and 6 hold (19 is the top of prediction 2's range). 4 fails: I expected the forecast
   from circling to be right for at least 13 of the 15 runs that did not follow the spot; it is right for 11.

### B. Reading
1. **Given 800 generations, about two runs in three give a generalist** (19 of 30, 46% to 78%), from runs nobody
   chose. Doubling the time took the same thirty runs from 7 to 19.
2. **Circling at 400 does not foretell which runs get there.** No run that failed to follow the spot circled at 400,
   and four of them became generalists anyway: 8212, which ran nearly all day, and three that ran 22% to 67% of it.
   What marks those four at 400, if anything does, is not shown.
3. **Following the spot looks all or nothing.** At 800 no run sits near the line under the spot: it follows the spot as
   well as any generalist or not at all. That fits a search that either finds the mechanism or does not, more than one
   that improves a run by degrees; it is a reading.
4. **Whether the chance of crossing falls with time is not shown.** Half the thirty followed the spot by generation
   400; of the fifteen that had not, four did in the next 400 generations (27%, interval 11% to 52%).
5. **Generality still costs little at home:** the generalists score within 0.02 of the home specialist there.

### C. Decisions this surfaces (the owner's)
1. **Merge `stage8e` into `main`:** stage 8e, the climbing probes (D74–D77) and this.
2. **Add stage 8e and the climbing probes to the write-up.**
3. **What next,** as put to the owner on 2026-11-27 with the progress page, recommended in this order:
   - **A stronger bar** (local, free): a hand-written rule that does what the generalists do (runs all day in loops,
     swims faster after the light rises, steers by its shading where it can), its few parameters tuned per world as
     the other rules' were. If it matches the generalists, evolution found a better simple rule; if not, the network
     does more than the caricature.
   - **A data step** (pods, a few dollars): more training starts a generation (8 to 16), or worlds a circler cannot
     solve.
   - **The circle's timing in closed loop** (D77 C1; local, free).
   - **The single-precision engine on the laptop's GPU** (D70).

**Impact:** this entry; `docs/data/stage8e/test/`; `docs/prereg/stage8e.md` (its outcome); `README.md`.

## D80 — The owner's decisions on D79: merge, and a stronger bar next

**Date:** 2026-11-28  
**Why:** D79 C.

1. **The owner's answer, to D79 C as put to him** (1: merge `stage8e`, with stage 8e and the climbing probes added to
   the write-up; 2: the next step, where I recommended a hand-written rule that copies the generalists as a stronger
   bar, and a data step after it): **"merge, and go with 2"**. I read the 2 as that next step as recommended: the
   stronger bar.
2. **Done:** stage 8e and how a circle climbs added to the write-up (`docs/stages-4-5.md` §18, §19, the short answer,
   what is and is not shown, cost, errors, next); `stage8e` fast-forwarded into `main`.
3. **Next, stage 9: the rule the generalists suggest.** Its plan, criteria and predictions go in `docs/prereg/stage9.md`,
   committed before it runs, on branch `stage9-rule` (the name `stage9` was the branch of D45 and D46, already merged).
   It runs locally, one process.

**Impact:** this entry; `docs/stages-4-5.md`.

## D81 — Stage 9: the rule the generalists suggest (B9); its plan, criterion and predictions, before the pilot and the test run

**Date:** 2026-11-28  
**Why:** D80.

1. **B9** (`protocell.sim.CircleAndSurge`), a simple rule written from what the generalists do. It beats one half of its
   wall at the level base + gain × the light's trend (the log of the wall's mean light over its recent average), so with
   a non-zero cilium angle it swims in loops of a fixed curvature, faster after the light rises; it aims that half by
   (1, 0) + steer × the light's contrast across its body, so where its body shades itself it heads for the brighter
   side; in the dark it rests. Five settings: alpha, base, gain, tau, steer. Nothing in the simulator changes but this
   addition.
2. **The plan** (`docs/prereg/stage9.md`): a pilot on its own starts (seed 80, 16 in each trained world, 480 settings)
   places the test's grid by a rule fixed in the plan; the test, at seeds 82 and 83 in stage 8's nine worlds, sets B9
   tuned per world and B9 general (one setting) beside the old bar, sitting still and stage 8e's nineteen generalists.
   **R:** B9 tuned per world closes at least 0.9 of the gap from sitting still to the median generalist in all four
   trained worlds. Six predictions; the first is that R fails.
3. **Built and tested:** `experiments/stage9.py` and `tests/test_stage9.py` (ten tests, among them that a batch of B9
   settings, and a batch of generalists, gives each cell exactly the life it has alone). The smoke tests ran at quick
   size, with two-thousand-tick days; their numbers are not results.
4. **It runs on this machine, free:** the pilot first, then the test once the pilot's grid is added to the plan.

**Impact:** this entry; `protocell/sim.py` (B9 added); `experiments/stage9.py`; `tests/test_stage9.py`; `docs/prereg/stage9.md`.

## D82 — Stage 9's pilot: the test's grid is 288 settings; on the pilot's starts B9 matches the generalists at home and fails under the spot (not a result)

**Date:** 2026-11-28  
**Why:** D81; `docs/prereg/stage9.md` §3.  
**Ran:** `experiments/stage9.py --phase pilot` (code `3079489`), on the reference, on this machine, 4.0 hours, from a clean
tree with warnings as errors; seed 80, 16 starts a world; data in `docs/data/stage9/pilot/`.

1. **On the pilot's starts, B9 at its best** scores 0.631 at home (the generalists' median 0.629), 0.621 when shaded
   (0.636), 0.512 under flicker (0.594) and 0.205 under the spot (0.583), where it never survives. Not a result: 16
   starts a world, its own seed, and the best of 480 settings.
2. **At home its best does not circle** (alpha 0): it runs at a speed set by the light's trend and is turned only by its
   rotational noise. Every setting with a cilium angle scores 0.209 or less there.
3. **A diagnostic look** (four of the pilot's starts, outside the repository, before the test; not a result): circling
   B9 cells turn as built (0.014 to 0.03 rad a tick on average) and do not climb; no fault found.
4. **The test's grid, by the plan's rule:** 288 settings (alpha 0, 0.8, 1.2; base 0.125, 0.25, 0.5, 0.75; gain 40, 80;
   tau 2, 5, 20; steer 0, 3, 30, 100), with the margin halved to 0.0000049 (at 0.01 the rule kept 1,280).
5. **The plan's criterion and predictions are unchanged.** Its §4 and §7 now say one world at a time (two cores trip
   the CPU governor's pause on this machine; the number of workers changes no result), and that the test takes about a
   day.

**Impact:** this entry; `docs/prereg/stage9.md` (§4, §7, §8); `docs/data/stage9/pilot/`.

## D83 — Stage 9: a simple rule, tuned per world, reaches the generalists in eight of nine worlds and fails under the spot; R fails; the generalists' lead over the best simple rule is under the travelling spot, not at home

**Date:** 2026-11-29
**Why:** D80, D81, D82.
**Ran:** `experiments/stage9.py --phase test` (code `a96b827`), on the reference, one world at a time here, 15.6 hours,
from a clean tree with warnings as errors; seeds 82 and 83; data in `docs/data/stage9/test/`.

### A. Measured
1. **The criterion:**

   | criterion | result |
   |---|---|
   | R: B9 tuned per world closes at least 0.9 of the gap from sitting still to the median generalist in all four trained worlds | **fails:** home 1.01, flicker 0.91, shaded 0.99, the spot 0.22 |

2. **World by world** (starts 51–150; B9's settings as alpha, base, gain, tau, steer):

   | world | still | old bar | B9 tuned here (its setting) | B9, one setting | median generalist | B9 tuned less the median generalist [95%] | share of its gap |
   |---|---|---|---|---|---|---|---|
   | home | 0.160 | B8 (tau 3) 0.553 | 0.632 (0, 0.5, 40, 20, 0) | 0.619 | 0.628 | +0.003 [−0.002, +0.009] | 1.01 |
   | flicker | 0.156 | B8 (tau 10) 0.580 | 0.537 (0, 0.25, 80, 5, 0) | 0.523 | 0.576 | −0.039 [−0.066, −0.014] | 0.91 |
   | the spot | 0.143 | B6 (20, 10) 0.509 | 0.239 (0, 0.5, 80, 2, 3) | 0.150 | 0.584 | −0.344 [−0.360, −0.328] | 0.22 |
   | shaded | 0.144 | B6 (20, 10) 0.591 | 0.628 (1.2, 0.125, 40, 5, 100) | 0.616 | 0.634 | −0.006 [−0.009, −0.004] | 0.99 |
   | fixed mouth | 0.166 | B5 (tau 30) 0.657 | 0.659 (0, 0.125, 80, 20, 0) | 0.656 | 0.652 | +0.007 [+0.004, +0.010] | 1.02 |
   | tighter | 0.132 | B8 (tau 3) 0.397 | 0.517 (0, 0.5, 40, 20, 0) | 0.453 | 0.496 | +0.021 [+0.010, +0.032] | 1.06 |
   | sweep and flicker | 0.151 | B8 (tau 10) 0.522 | 0.470 (0, 0.125, 80, 5, 3) | 0.445 | 0.500 | −0.031 [−0.058, −0.004] | 0.91 |
   | slow clouds | 0.151 | B8 (tau 10) 0.539 | 0.558 (0, 0.5, 40, 20, 3) | 0.550 | 0.566 | −0.008 [−0.024, +0.006] | 0.98 |
   | slow spot | 0.145 | B6 (50, 18) 0.529 | 0.557 (0, 0.25, 40, 5, 3) | 0.214 | 0.587 | −0.030 [−0.043, −0.019] | 0.93 |

3. **B9 tuned per world against the old bar:** it beats it in 5 of the 9 worlds (home +0.079, the tighter economy
   +0.120, shaded +0.037, the slow spot +0.028, the fixed mouth +0.002), is level with it under slow clouds, and is
   below it under flicker (−0.043), the sweep with clouds (−0.053) and the spot (−0.270).
4. **Against the median generalist** it is level at home and under slow clouds, above at the fixed mouth and in the
   tighter economy, a little below when shaded, under flicker, the sweep with clouds and the slow spot, and far below
   under the spot.
5. **Under the spot no setting of B9 works.** Over its 288 settings on the 50 choosing starts, not one life survives;
   the best setting scores 0.247 there. The old bar, B6, scores 0.509 on the reporting starts and the nineteen
   generalists 0.564 to 0.602.
6. **B9's best settings do not circle.** Its cilium angle is 0 in eight of the nine worlds: it swims at a speed set by
   the light's trend and is turned by its rotational noise alone. (When shaded, where every angle scored alike in the
   pilot, it is 1.2.) With an angle of 0.8 or 1.2 its best on the choosing starts is 0.274 at home and 0.308 under
   flicker. The generalists' angles are 0.43 to 1.02 rad in size.
7. **One setting everywhere** (B9 general: alpha 0, base 0.25, gain 40, tau 20, steer 3) does the old bar's job at home
   and when shaded, and not under flicker (0.87 of the gap) or the spot (0.02); under the slow spot 0.18.
8. **The generalists against the new bar** (the better of the old bar and B9 on the choosing starts: B9 in six worlds,
   the old bar under flicker, the spot and the sweep with clouds):
   - All nineteen still do the bar's job in all four trained worlds; 13 in all nine worlds, 3 in eight, 3 in seven.
   - Each beats the new bar in 2 to 6 of the nine worlds, where on these starts each beats the old bar in 5 to 8.
   - All nineteen beat it under the spot (by +0.055 to +0.093) and the slow spot (+0.011 to +0.056); 14 when shaded; 5
     under slow clouds; 1 each at home, under flicker and under the sweep with clouds; none at the fixed mouth or in the
     tighter economy.
   - Below the new bar, with the interval under 0: 8 of the 19 at home, 14 in the tighter economy, all 19 at the fixed
     mouth (by 0.003 to 0.013), 12 under the sweep with clouds, 3 when shaded.
9. **Counted after the fact** (not in the plan): no single setting of any rule does the bar's job in all four trained
   worlds. Of the old rules' settings, the best by its worst world (B6, cycle 50, run 18) closes 0.42 of the new bar's
   gap at home, and the best by its mean on the choosing starts (B8, tau 3) 0.31 under the spot. Each generalist closes
   at least 0.94 of it in every trained world.
10. **Predictions:** 1, 2, 3 and 4 hold (3 exactly: five worlds). 5 and 6 fail: I expected B9 with one setting to do the
    old bar's job in all four trained worlds (it does in two), and B9's setting at home to circle (it does not).

### B. Reading
1. **At home the generalists' lead was a lead over the rules tried.** A simple rule that swims faster while the light
   rises, and lets its noise turn it, is level with the nineteen generalists there, and above most of them in the
   tighter economy and at the fixed mouth. Against it, "a cell of interacting parts does better than every simple rule
   tried" no longer holds at home for these cells. The home specialists (6402 and the others) were not in this test.
2. **That rule is not what the generalists do.** B9 was written to circle as they do. Its circling settings fail and its
   best does not circle. So stage 9 does not show that the generalists' mechanism is a simple rule; it shows that a
   different simple rule does as well, or nearly, wherever the light moves slowly or not at all.
3. **Where the light itself travels across the pool, every generalist beats every rule tried:** widely under the spot,
   and by less under the slow spot. That is where these networks do something no rule here does.
4. **And one cell does all of it.** The bar a generalist is held to in the nine worlds is three differently built rules
   (B9, B8 and B6), each re-tuned per world; no single setting of any of them covers even the four trained worlds
   (after the fact, A.9).
5. **R failed by one world.** In the other three trained worlds the rule reaches the generalists, under flicker only
   just.
6. **Not shown:** that no simple rule could follow the spot. B9 is one caricature, and the reading it was built on is
   corrected in D84.

### C. Decisions this surfaces (the owner's)
1. **Merge `stage9-rule` into `main`,** and add stage 9 to the write-up. A dated correction is added to the write-up's
   list of what is shown now, as after D63.
2. **The public page** (`lattice-lab`'s Protocell page) says the cells beat "the best simple rule" and that B8 is only
   the best tried; it should carry this result.
3. **Champion 6402 against B9 at home** (local, minutes; a plan first): whether the home specialists still beat the best
   simple rule there.
4. **The wrap-up list and the second system,** as put to the owner on 2026-11-28 (D85).

**Impact:** this entry; `docs/data/stage9/test/`; `docs/prereg/stage9.md` (its outcome); `README.md`;
`docs/stages-4-5.md` (a dated correction).

## D84 — A correction to D75 and D77: a circle that is faster on the side facing the light does not thereby climb; how the generalists' circles climb is open again

**Date:** 2026-11-29
**Why:** stage 9 (D82 item 3, D83 A.6). B9 was built on D75's reading, and its circling settings do not climb.

1. **What D75 measured stands.** At home the five circling generalists climb toward the source (+0.20 to +0.35 R a
   tick). Sorted by the trend of the light they feel, they swim faster in the rising third than in the falling third,
   and the body's turning per distance travelled stays the same (0.98 to 1.08 times).
2. **What I concluded from it does not follow** (D75 B.1: "so its circles drift toward the light"). A path that turns by
   a fixed amount per distance travelled is the same circle at any speed: where the cell is faster it also turns faster
   and spends less time. Its speed changes when it is at each point of the circle, not where the circle is.
3. **What showed it.** B9 does exactly what B.1 describes: a fixed curvature and a speed that follows the light's
   trend. Its circling settings turn as built and do not climb (D82 item 3). On the test's choosing starts the best of
   them scores 0.274 at home, where its setting that does not circle scores 0.636 (D83 A.6).
4. **Two things could still make such a circle climb, and D75 measured neither:**
   - the heading's noise, which turns the cell at a rate that does not go with its speed. By a rough calculation, not a
     measurement, it gives about a fiftieth of the climb measured;
   - the direction of the cilia's pull in the body's frame. D75's turning was the body's, from the total beat. If the
     pattern of beating shifts around the wall, the path turns without the body turning, and the path's curvature is
     not what D75 called curvature.
5. **So how the generalists' circles climb is open.** D77's measurements stand: the network alone answers a swinging
   light with a swing of speed, late. Its readings B.1 and B.2 took the same step as D75's and are withdrawn with it.
6. **The write-up (§18) and the README** carried the same conclusion and are corrected, dated.
7. **What would settle it:** a turn of the circle resolved by the direction of travel relative to the light: the time
   spent heading each way, the speed, the body's turning and the pull's direction in the body's frame, at home and under
   the spot, with a circling B9 beside the cells as a check that the method shows no climb where there is none. A plan
   is drafted for the owner's word (`docs/prereg/circle.md` §6); nothing of it is built or run.

**Impact:** this entry; `docs/stages-4-5.md` (the short answer, §18, what is open, the errors listed); `README.md`;
`docs/prereg/circle.md` (§6, a draft).

## D85 — The owner's direction on what follows: a second system, with the systems made to integrate; what was put to him, and what awaits his answer

**Date:** 2026-11-29 (his words, 2026-11-28)
**Why:** D79 C.3, D80. While stage 9's test ran the owner asked where the project can go next, "looking back at its
original objectives".

1. **What the record says he set out to do** (`docs/plan.md`, D1): to test, from the simplest organism up, the
   hypothesis that behaviour emerges from the interaction of parts, adding complexity only when a test needs it. The
   cell's goal was to manage its exposure to light, which is food and above a threshold harm; learning within a lifetime
   was to come later. The plan's stage 2 (management, with damage) was deferred in D8 and never run, and damage has
   been off since stage 4.
2. **Four ways on were put to him** (2026-11-28): a second system (management), learning within a lifetime, more than
   one cell, and closing the chapter in writing.
3. **His direction:** "i want to move onto option 1" (the second system), and: "its important for my thesis that the
   systems integrate, whether this is one network or three (one for each function with a master (although I'm less
   keen on this as its effectively daisy chaining and the network wont learn the relationships - I want to explore
   this)". He also asked what to wrap up on the single system before moving on.
4. **What I put to him in answer** (awaiting his word; nothing of it is built):
   - **The second system, a keeper.** It senses the cell's own state, its reserve and its damage; it has a few neurons
     of its own and a slow pace; and it has no cilia of its own, so it can act only through the first system. The first
     system cannot do its job: it senses light relative to its recent level, so it cannot tell bright light from
     harmful light, and it has no sense of its reserve.
   - **The wiring as the experiment, not a choice.** The same neurons, world and search effort, with only what may
     cross between the two systems changed: no links; one wire from the keeper (the smallest master); full links onto
     today's cell left frozen ("bolted on": finished parts and connectors); full links with everything free ("grown
     together"); one network with no boundary; and, if he wants it, the full master over two complete controllers. His
     thesis predicts scores rising along that list.
   - **How integration would be read, fixed beforehand:** behaviour that depends on the cell's state in the same light;
     the whole against the sum of its parts; whether what crosses the links is more than a switch; and, as the bar, the
     best simple rule that reads reserve and damage.
   - **The world first:** a free probe with damage on in stage 8's worlds, to find a world in which managing depends on
     the cell's state.
   - **Wrapping up the single system first:** stage 9's result (D83); the correction to D75 (D84) and the probe of how
     the circles climb (`docs/prereg/circle.md` §6); one rule written from what that probe finds, tested once; the
     chapter closed (a summary, the plan brought up to date, a tag, the merge); the reference cells named.
5. **His calls, open:** whether those five wirings are the right ones, and whether the full master is a sixth; whether
   the wrap-up includes the one more rule; the probe of D84; and D83 C.1 to C.3.

**Impact:** this entry; `docs/stages-4-5.md` (Next).

## D86 — The owner's answers: merge; the five wirings first, a master to be introduced and tested later; all three wrap-up probes

**Date:** 2026-11-29  
**Why:** D83 C, D85 item 5.

1. **His answer** to the three calls put to him (merge `stage9-rule`; whether the five wirings are right and the full
   master a sixth; and which of these before the next chapter: the probe of how the circles climb, one more rule
   written from what it finds and tested once, champion 6402 against B9 at home): **"merge, lets start with the five
   wirings, but I want to introduce a master to test later. all of 3"**.
2. **Done:** `stage9-rule` fast-forwarded into `main` (`d3f79f5`).
3. **The wrap-up,** on branch `wrapup`, in this order, each with its plan and predictions committed before it runs:
   - the home champions against B9 at home (minutes);
   - the probe of how the circles climb (`docs/prereg/circle.md` §6);
   - one rule written from what that probe finds, tested once on stage 9's design.
   Then the chapter is closed (a summary, the plan brought up to date, a tag) and the reference cells are named.
4. **The second system** starts after the wrap-up, with the world probe (D85 item 4). The five wirings come first: no
   links, one wire, bolted on, grown together, one network. The full master, two complete controllers under a third
   network, is to be introduced and tested after them.

**Impact:** this entry; `main`.

## D87 — The wrap-up's first two probes: the home champions against B9, and a turn of the circle resolved by its direction; their plans and predictions, before they run

**Date:** 2026-11-29  
**Why:** D86 item 3.

1. **The home champions against B9 at home** (`docs/prereg/stage9.md` §11; `experiments/stage9.py --phase home`): stage
   7's four champions made at home (3603, 6301, 6402, 6405) on the test's reporting starts at home, against B9 tuned
   there. The other cells are read from the test's own table of lives; sitting still is run again and must equal the
   table's. Three predictions; the first is that 6402 beats B9, narrowly.
2. **A turn resolved by its direction** (`docs/prereg/circle.md` §6; `experiments/circle_phase.py`): the five circling
   generalists and two forms of B9, at home and under the spot, each moving daylight tick placed by its direction of
   travel relative to the light. The climb is split in two: what the speeds would give if every direction were held
   equally long, and what the time spent in each adds or takes away. Five predictions. The draft of D84 was amended
   before anything was built (the direction from the heading and the pull; two parts in place of three; turning read
   over the tick that follows; the ticks in transit set apart), and the amendments are listed in the plan.
3. **Built and tested:** `tests/test_stage9.py` (two more tests), `tests/test_circle_phase.py` (five, among them that a
   noiseless circle of fixed curvature does not climb and its dwell part cancels its speed part). The smoke tests ran
   at quick size; one of them runs a generalist with two-thousand-tick days, and I did not read its numbers.
4. **They run on this machine, one process, one after the other, free.**

**Impact:** this entry; `docs/prereg/stage9.md` (§11); `docs/prereg/circle.md` (§6); `experiments/stage9.py`;
`experiments/circle_phase.py`; `tests/test_stage9.py`; `tests/test_circle_phase.py`.

## D88 — The home champions against B9 at home: 6402 is level with it, the other three below; one of three predictions fails

**Date:** 2026-11-29
**Why:** D83 C.3, D86, D87.
**Ran:** `experiments/stage9.py --phase home` (code `e9c4393`), on the reference, one process here, 15 minutes (mostly paused
by the CPU governor), from a clean tree with warnings as errors; the test's reporting starts at home (seed 82, starts
51–150); data in `docs/data/stage9/home/`. Sitting still, run again, equalled the test's table, so these are the
test's lives.

### A. Measured

| cell | fitness (surviving) | less B9 [95%] | less the old bar [95%] | less the median generalist [95%] |
|---|---|---|---|---|
| 6402 (stage 6b) | 0.637 (100%) | +0.006 [−0.001, +0.012] | +0.084 [+0.060, +0.113] | +0.009 [+0.006, +0.012] |
| 6405 (stage 6b) | 0.624 (100%) | −0.008 [−0.013, −0.003] | +0.071 [+0.047, +0.097] | −0.005 [−0.008, −0.001] |
| 3603 (stage 5c) | 0.603 (97%) | −0.029 [−0.045, −0.016] | +0.050 [+0.023, +0.080] | −0.025 [−0.041, −0.013] |
| 6301 (stage 6) | 0.602 (100%) | −0.030 [−0.036, −0.023] | +0.049 [+0.027, +0.075] | −0.026 [−0.030, −0.022] |

B9 tuned at home scores 0.632, the old bar (B8) 0.553, the median generalist 0.628, the best generalist (8215) 0.638,
sitting still 0.160.

1. **No home champion beats B9.** 6402 is level with it, its interval just touching 0; the other three are below it.
2. **All four beat the old bar** on these starts, as they did on stage 7's.
3. **6402 beats the median generalist** by 0.009, as in every earlier test; the best generalist scores the same as it.
4. **Predictions:** 2 and 3 hold. 1 fails: I expected 6402 to beat B9 (its lead is +0.006 and the interval reaches
   −0.001).

### B. Reading
1. **At home no evolved cell is shown to beat the best simple rule now known.** The best of them is level with it.
   What stages 5c to 6b showed, cells that beat every simple rule tried at home, stands as written: B9 was not among
   the rules tried.
2. **So the evolved cells' lead over every rule tried is now under the travelling spot and the slow spot** (D83), and in
   being one cell for all nine worlds.

**Impact:** this entry; `docs/data/stage9/home/`; `docs/prereg/stage9.md` (§11's outcome).

## D89 — How a circle climbs, part D: by dwelling. The path turns more slowly while the cell heads for the light, because the pattern of its beating travels round the wall against the body's turn; all five predictions hold

**Date:** 2026-11-29
**Why:** D84, D86, D87.
**Ran:** `experiments/circle_phase.py` (code `e9c4393`), seed 84, on the reference, one process here, 45 minutes, from a
clean tree with warnings as errors; data in `docs/data/circle/phase/`.

### A. Measured
1. **At home, on the ticks in transit** (more than 600 R from the source; R a tick; turning in rad a tick, the body's
   turn counted positive):

   | cell | climb | speed part | dwell part | ticks heading for the light / away | speed, toward over away | body's turning, toward over away | path's turning, toward over away | pull's turning, toward / away |
   |---|---|---|---|---|---|---|---|---|
   | 8102 at 800 | +1.54 | +0.29 | +1.25 | 0.44 / 0.22 | 1.15 | 1.17 | 0.83 | −0.054 / −0.024 |
   | 8103 at 800 | +1.59 | +0.26 | +1.33 | 0.45 / 0.21 | 1.14 | 1.14 | 0.71 | −0.040 / −0.011 |
   | 8104 at 800 | +1.71 | +0.33 | +1.38 | 0.47 / 0.20 | 1.19 | 1.19 | 0.59 | −0.045 / +0.008 |
   | fresh 8202 | +1.60 | +0.51 | +1.09 | 0.44 / 0.24 | 1.32 | 1.36 | 0.94 | −0.107 / −0.064 |
   | fresh 8210 | +1.60 | +0.57 | +1.03 | 0.43 / 0.25 | 1.33 | 1.41 | 0.91 | −0.048 / −0.009 |
   | B9, circling | −0.01 | +0.16 | −0.17 | 0.31 / 0.35 | 1.11 | 1.11 | 1.11 | 0 / 0 |
   | B9, stage 9's at home | +1.61 | +1.15 | +0.46 | 0.35 / 0.27 | 1.67 | (it has no turn of its own) | | 0 / 0 |

2. **The dwell part is 65% to 84% of the climb.** The five spend about twice as long heading for the light (within 60
   degrees) as heading away (beyond 120).
3. **The body turns faster while the cell heads for the light,** as its speed rises: D75's finding again. **The path
   does not:** it turns at 0.59 to 0.94 of the rate it turns heading away.
4. **The difference is the pull.** In the body's frame the direction of the cilia's pull turns against the body's
   turning, in all five more while heading for the light (0.040 to 0.107 rad a tick) than while heading away (−0.008
   to 0.064). The pattern of beating travels round the wall against the body's turn, and faster when the light is
   ahead.
5. **The checks behave.** The circling B9 does not climb: its dwell part cancels its speed part, its pull keeps its
   place, and its path turns as its body does. B9 at stage 9's setting at home, which has no turn of its own, climbs
   mostly by speed.
6. **Under the spot** (every moving daylight tick) all five close on the light at +1.17 to +1.77 R a tick, with a dwell
   part of +0.22 to +1.28; in transit there, +2.10 to +2.21 with a dwell part of +1.39 to +1.78.
7. **On every moving tick at home** the climb is +0.25 to +0.41 R a tick, D75's figure, and the dwell part is small:
   a quarter to a third of those ticks are at the pool's edge by the mouth, where the cells circle in place.
8. **Predictions:** all five hold.

### B. Reading
1. **The generalists' circles climb by dwelling on the headings that face the light:** the path straightens when the
   light is ahead and curls when it is behind. That is steering by the path's curvature, as a sea urchin's sperm steers.
   D75's first prediction said so and was counted as failed, because D75 measured the body's turning, which is not the
   path's.
2. **How one network does it:** its total beat turns the body, and it moves the pattern of that beat round the wall the
   other way. Heading for the light it beats harder, so the body turns faster and the cell swims faster, and the pattern
   takes back more than the body's turn gained.
3. **Speed adds the smaller part,** a sixth to a third of the climb in transit.
4. **This fits what the ring's links are for** where the body gives no direction (D45, D61: without them the circlers
   lose 0.25 to 0.46 of fitness): a pattern that travels round the wall passes from node to neighbour. Fits; it was not
   tested here.
5. **B9 reaches the light at home another way,** by speed alone with its noise to turn it. It closes on the spot too
   while it moves, and starves there all the same (D83); why is not read here.

### C. Decisions this surfaces
1. **The one more rule** (D86 item 3) is now plain: a cell that swims in loops and turns its path more slowly while the
   light rises. Its plan and predictions first.
2. The write-up's §18 and the README carry the answer, dated.

**Impact:** this entry; `docs/data/circle/phase/`; `docs/prereg/circle.md` (§6's outcome); `docs/stages-4-5.md`; `README.md`.

## D90 — Stage 9b: one more rule, B12, written from how the generalists' circles climb; its plan, criterion and predictions, before the pilot and the test run

**Date:** 2026-11-29  
**Why:** D86 item 3, D89 C.1.

1. **B12** (`protocell.sim.LoopAndLean`): it swims in loops, by moving the half of its wall that beats round the wall,
   and it moves that pattern more slowly while the light rises, so that its path straightens toward the light. It may
   swim faster then too, and steer by its shading. Six settings. Nothing else in the simulator changes.
2. **The plan** (`docs/prereg/stage9b.md`): a pilot on its own starts (seed 85, 16 in each trained world, 192 settings)
   places the test's grid by stage 9's rule, capped at 100 settings. The test is stage 9's for this one rule (seeds 82
   and 83, nine worlds), with the old bar, B9, sitting still and the nineteen generalists read from stage 9's own
   table of lives. **R2:** B12 tuned per world closes at least 0.9 of the gap from sitting still to the median
   generalist in all four trained worlds. Five predictions; the first is that R2 fails.
3. **Built and tested:** `experiments/stage9b.py`, `tests/test_stage9b.py` (seven tests, among them that without noise
   a loop that leans climbs and one that does not goes nowhere). The smoke tests ran at quick size.
4. **It is the last rule of this chapter** (the owner: one more, tested once).
5. **It runs on this machine, free,** after stage 10a's probe.

**Impact:** this entry; `protocell/sim.py` (B12 added); `experiments/stage9b.py`; `tests/test_stage9b.py`;
`docs/prereg/stage9b.md`.

## D91 — Stage 9b's pilot: B12 survives the spot on the pilot's starts; its grid rule could not meet the cap I set, and the plan is amended before the test (not a result)

**Date:** 2026-11-29  
**Why:** D90; `docs/prereg/stage9b.md` §3.  
**Ran:** `experiments/stage9b.py --phase pilot` (code `63b549f`), on the reference, one process here, 46 minutes, from a
clean tree with warnings as errors; seed 85, 16 starts a world; data in `docs/data/stage9b/pilot/`.

1. **On the pilot's starts, B12 at its best** scores 0.658 at home, 0.626 under flicker, 0.603 under the spot and 0.600
   when shaded, surviving every start in all four worlds. Not a result: 16 starts a world, its own seed, the best of 192
   settings, and no other cell ran on these starts.
2. **Its best settings lean** (lean 2 in three worlds, 8 under the spot) and swim faster while the light rises (gain 15
   in all four).
3. **The grid rule could not meet its cap.** Each trained world's best values with the next value out at the edges are
   already 480 settings at the smallest margin, where the plan capped the grid at 100. The cap was mine, to keep the
   test short; the rule that chooses the values is stage 9's. **Amended before the test:** the cap is lifted to 480 and
   the rule kept. The test takes about twelve hours of one core in place of three.
4. **The plan's criterion and predictions are unchanged.**

**Impact:** this entry; `docs/prereg/stage9b.md` (§8, §9); `experiments/stage9b.py` (the cap); `tests/test_stage9b.py`;
`docs/data/stage9b/pilot/`.

## D92 — Stage 9b: the generalists' way of climbing, written as a rule of six settings and tuned per world, reaches them in all four trained worlds and is the best rule in eight of nine; R2 holds; two of five predictions fail

**Date:** 2026-11-30  
**Why:** D90, D91.  
**Ran:** `experiments/stage9b.py --phase test` (code `760a188`), on the reference, one process here, 15.9 hours with the
governor's pauses, from a clean tree with warnings as errors; seeds 82 and 83; data in `docs/data/stage9b/test/`.

### A. Measured
1. **The criterion:**

   | criterion | result |
   |---|---|
   | R2: B12 tuned per world closes at least 0.9 of the gap from sitting still to the median generalist in all four trained worlds | **holds:** home 1.04, flicker 1.08, the spot 1.02, shaded 0.97 |

2. **World by world** (starts 51–150; the table with B12's settings is in `docs/prereg/stage9b.md` §10):

   | world | B12 tuned here | B12, one setting | old bar | B9 tuned here | median generalist | B12 tuned less the median generalist [95%] |
   |---|---|---|---|---|---|---|
   | home | 0.648 | 0.592 | 0.553 | 0.632 | 0.628 | +0.020 [+0.017, +0.023] |
   | flicker | 0.609 | 0.561 | 0.580 | 0.537 | 0.576 | +0.033 [+0.020, +0.046] |
   | the spot | 0.593 | 0.586 | 0.509 | 0.239 | 0.584 | +0.009 [+0.007, +0.011] |
   | shaded | 0.620 | 0.582 | 0.591 | 0.628 | 0.634 | −0.013 [−0.017, −0.011] |
   | fixed mouth | 0.666 | 0.628 | 0.657 | 0.659 | 0.652 | +0.014 [+0.011, +0.018] |
   | tighter | 0.575 | 0.436 | 0.397 | 0.517 | 0.496 | +0.080 [+0.072, +0.088] |
   | sweep and flicker | 0.584 | 0.498 | 0.522 | 0.470 | 0.500 | +0.083 [+0.067, +0.101] |
   | slow clouds | 0.620 | 0.509 | 0.539 | 0.558 | 0.566 | +0.054 [+0.044, +0.065] |
   | slow spot | 0.622 | 0.577 | 0.529 | 0.557 | 0.587 | +0.035 [+0.032, +0.038] |

3. **B12 tuned per world is the best rule in eight of the nine worlds** and beats the median generalist in those
   eight. When shaded B9 stays the best rule; B12 is 0.007 below it there and 0.013 below the median generalist.
4. **Under the spot B12 survives every start** and scores 0.593; B9 scores 0.239 there and the old bar 0.509.
5. **The generalists against the best rule now** (B12 in eight worlds, B9 when shaded):
   - None of the nineteen beats it in seven of the nine worlds.
   - Under the spot 5 beat it (by 0.003 to 0.009), 12 are below it (by 0.006 to 0.029), 2 are level. In stage 9 all
     nineteen beat the best rule there by 0.055 to 0.093.
   - When shaded 14 beat it (by up to 0.016), as in stage 9.
   - Below it, with the interval under 0: all 19 at home, at the fixed mouth, in the tighter economy, under the sweep
     with clouds, under slow clouds and under the slow spot; 17 under flicker.
   - All nineteen still do its job (0.9 of the gap) in all four trained worlds. In the worlds held back: 19 at the
     fixed mouth, 18 under the slow spot, 5 under slow clouds, 1 under the sweep with clouds, none in the tighter
     economy.
6. **One setting everywhere** (B12 general: turn 0.04, lean 8, base 0.5, gain 15, tau 5, steer 30) closes 0.92 (home),
   0.97 (flicker), 1.01 (the spot) and 0.89 (shaded) of the median generalist's gap, and 0.84 to 0.99 in the worlds held
   back. It is below the median generalist in six worlds, level in two, above it under the spot by 0.002.
7. **Its settings are of the generalists' kind.** Its chosen setting leans in every world and swims faster on a rise in
   every world. Its loops turn 0.04 rad a tick at home and 0.08 under the spot; the generalists' paths, heading away
   from the light, 0.06 to 0.10 and 0.07 to 0.12 (D89).
8. **Counted after the fact** (not in the plan; means only, no intervals):
   - B12 general does the old bar's job in all nine worlds (0.92 to 1.21 of its gap). By stage 8's test, which every
     generalist was named by, one setting of this rule is a generalist.
   - As one cell for every world each of the nineteen is above it: over the four trained worlds they average 0.595 to
     0.620 and it 0.580; over all nine, 0.568 to 0.597 and it 0.552. It was chosen from a grid of 480 by its mean on 50
     starts, and was not tuned further.
   - Against the best rule now, B12 general closes 0.89 of the gap at home and under flicker, 0.99 under the spot and
     0.91 when shaded.
9. **Predictions:** 2, 3 and 4 hold. 1 and 5 fail: I expected B12 to fall short of the generalists in at least one
   trained world, and every generalist still to beat the best rule under the spot.

### B. Reading
1. **What the generalists do is a simple rule.** Loop, turn the loop more slowly and swim faster while the light rises,
   lean toward the brighter side when shaded: six numbers. Tuned per world it does as well as the nineteen or better
   in eight of nine worlds, and within 0.013 in the ninth.
2. **The strong sense of the hypothesis is not supported by these cells.** "A cell of interacting parts does better
   than every simple rule" held against the rules written before the cells were read. Against the rule read from them
   it holds nowhere but narrowly: 14 of 19 when shaded (against B9, by under 0.02) and 5 of 19 under the spot (by under
   0.01). D83's reading B.3, that under a travelling light the networks do something no rule here does, is withdrawn.
3. **The rule came from the cells.** None of the five rules written before it (B2r, B5, B6, B8, B9) is it; B9, written
   from a wrong reading of the cells (D84), failed under the spot. B12 was written only after part D measured how the
   evolved circles climb (D89). Evolution found the mechanism, from random genomes, in about two runs of three;
   reading it gave the rule.
4. **One cell for all worlds is what is left to the generalists.** Each is above the rule's one setting on average
   (A.8), by 0.015 to 0.04 over the trained worlds. That lead is small, was not a registered measure, and stands against
   a setting that was not tuned beyond a grid; I would not rest a claim on it.
5. **In a world with one job a rule is enough.** Seeking the light, even a light that flickers and travels, did not need
   more than six numbers. That is the case for the second system (D85): the thesis is about systems interacting, and
   this cell has had one.
6. **Not shown:** that no network could beat B12; these nineteen were evolved to do the old bar's job in four worlds,
   never against B12. And B12 reads the light directly, where the cell senses it relative to its recent level.

### C. Decisions
1. **This was the last rule of the chapter** (D90 item 4). None follows.
2. **The write-up and the README carry the result,** with dated corrections where their claims change.
3. **The bar a cell is held to from here on** is the best rule in each world as it stands now: B12 tuned there (B9 when
   shaded).
4. **The owner's:** the public page (`lattice-lab`'s Protocell page) still says the cells beat "the best simple rule";
   it should carry stages 9 and 9b.

**Impact:** this entry; `docs/data/stage9b/test/`; `docs/prereg/stage9b.md` (§10); `README.md`; `docs/stages-4-5.md`.

## D93 — The owner's word on what follows: all six wirings from the start, the chapter wrapped up, and the third case of harm

**Date:** 2026-11-30  
**Why:** D86 (the five wirings first, a master later); stage 10a's probe of three harms (on branch `chapter2`, to be
entered after this chapter's close).

1. **What was put to him** (2026-11-29): stage 10a's three harms side by side, and which of them the second system's
   world should use; I recommended both together.
2. **His answer:** "Include all six. Wrap up. Agree on three."
3. **How I read it, and told him so the same day.** The first two he added unasked:
   - **All six wirings from the start:** no links, one wire, bolted on, grown together, one network, and the master
     (two complete swimmers under a third network). This replaces D86 item 4's order.
   - **Wrap up:** the chapter closed as D86 item 3 set out (a summary, the plan brought up to date, the reference cells
     named, a tag) and `wrapup` merged into `main`. I told him I would take it as his word to merge unless he asked to
     look first.
   - **Three:** the third case of harm, the threshold's and overflow together.
4. **If I have read any of the three wrongly it is mine to put right;** none of it spends money, and the merge is a
   fast-forward.

**Impact:** this entry.

## D94 — The first chapter closed: one system, one job. What it shows and does not, the reference cells and rules named, the plan brought up to date

**Date:** 2026-11-30  
**Why:** D86 item 3, D93 ("Wrap up").

### A. What the chapter shows
1. **Evolution finds a working cell from random genomes, once the cell can use its senses.** Not in the cell as first
   built (D18–D25); after relative sensing (D26), 4 of 5 runs at home do the old bar's job (D37), and 19 of 30 runs
   across four worlds give a generalist at 800 generations (D79).
2. **The generalists work alike, and how is known** (D45, D61, D89): loops whose path turns more slowly while the cell
   heads for the light, made by a pattern of beating that travels round the wall.
3. **That mechanism is a simple rule** (D92). In six numbers, tuned per world, it does as well as the evolved cells or
   better in eight of nine worlds.
4. **The rule was read from the cells.** Four rules written without them did not find it; a fifth, from a wrong
   reading of them, failed under the travelling spot (D83, D84).

### B. What it does not show
1. **The strong sense of the hypothesis,** that interacting parts do better than every simple mechanism. It held
   against the rules written first (D29, D33, D37, D42, D58) and does not hold against B9 at home (D83, D88) or B12
   nearly everywhere (D92).
2. **That one evolved cell covers all worlds better than one setting of the rule:** it does on average, by 0.015 to
   0.04, counted after the fact against a setting chosen from a grid.
3. **That no network could beat B12;** none was evolved against it.
4. **Anything beyond one spoke mode, one sensor and one job.** Damage was off from stage 4 on; the plan's stage 2 was
   never run.

### C. The reference cells and rules, each named by a rule stated here
1. **The reference generalist: 8219 at 800.** Of stage 8e's nineteen, the one whose mean fitness over the four trained
   worlds on stage 9's reporting starts is the median (the tenth of nineteen: 0.6049). A typical generalist, so that
   what is built on it does not rest on an unusual cell. (8240 is next above it by 0.00002.)
2. **The best generalist: 8224 at 800,** the highest by the same measure (0.6197); also the highest over all nine
   worlds.
3. **The generalists that have been read:** 8102, 8103 and 8104 at 800 and 8202 and 8210 (D61, D89). They are stage 8b's,
   not among the nineteen.
4. **The home champion: 6402** (D37), the best of the cells made at home, level with B9 there (D88).
5. **The bar in each world: the best rule there on stage 9's choosing starts,** B12 at its setting for that world, and
   B9 when shaded (`docs/data/stage9b/test/summary.json`).
6. **The rule's one setting: B12 general** (turn 0.04, lean 8, base 0.5, gain 15, tau 5, steer 30).
7. **Sitting still,** the floor every share of a gap is measured from.

### D. Done at the close
1. **The write-up** (`docs/stages-4-5.md`): stages 9 and 9b and the home champions added, its title and its list of what
   is shown corrected with dates, and a closing section.
2. **The plan** (`docs/plan.md`): what happened to each of its stages, and the second chapter.
3. **The README's** status.
4. **`wrapup` fast-forwarded into `main`,** tagged `chapter-1`.

### E. Left open, for the owner
1. The public page (`lattice-lab`'s Protocell page) says the cells beat "the best simple rule" (D92 C.4).
2. Whether the searches may use single precision, and its speed on his laptop's GPU (D70).

**Impact:** this entry; `docs/stages-4-5.md`; `docs/plan.md`; `README.md`; `main`; the tag `chapter-1`.

## D95 — Stage 10a: a world for the second system. Two kinds of harm, the cell reduced to its reserve and damage, and what that reduced model says; the plan and predictions of the probe, before it ran

**Date:** 2026-11-30 (built and run on 2026-11-29, on branch `chapter2`, while the wrap-up's probes held the machine;
entered here after the first chapter closed, D94)  
**Why:** D85 item 4 (the world first), D86.

1. **The question:** the second system is to sense the cell's own state and act through the first. It has a job only
   where the right light depends on that state. Which simple change to stage 8's worlds makes such a world?
2. **Two kinds of harm** (`docs/prereg/stage10a.md` §2), both off by default, with every earlier life unchanged bit for
   bit (tested):
   - **the threshold's** (the founding plan's stage 2): light above 4 harms, at a rate that kills a translucent cell in
     an hour at the mouth at noon;
   - **overflow** (new: `Config.overflow_harm`): the reserve that does not fit under a full cell's cap is added to its
     damage, at a rate that kills a full cell resting at the mouth at noon in twenty minutes.
3. **Rules that may use what the cell cannot sense:** B10, a light level held (B9 that backs out above its level), and
   B11, the level chosen by the body (a high level while feeding and unhurt, a low one otherwise). A controller that
   reads the body is now given the reserve and the damage each tick.
4. **The cell reduced to its reserve and damage** (part "economy"; exact, by dynamic programming; code `45bb62e`, 85
   seconds; `docs/data/stage10a/economy/`). In home's economy:

   | harm | the ceiling | the brightest light | the best level held (surviving) | two levels by the body |
   |---|---|---|---|---|
   | none | 0.684 | 0.688 | 0.688 (100%) | 0.688 |
   | the threshold's | 0.683 | 0.165 | 0.686 (100%) | 0.686 |
   | overflow | 0.684 | 0.162 | 0.398 (67%) | 0.688 |
   | both | 0.683 | 0.110 | 0.398 (67%) | 0.686 |

   - **Under the threshold's harm the body's state is worth nothing:** one level held does what the ceiling does.
   - **Under overflow it is needed, and one switch on the reserve is all this reduced cell needs:** no one level both
     fills the cell by dusk and spares it once full.
   - In the spot's tighter economy the same, by less: a level held 0.554 (92%), two levels 0.656.
   - The ceiling is worked out on a grid, a step a minute; a rule can sit above it by up to 0.011.
5. **The probe's plan** (§4, §5): the four trained worlds under each harm, seed 86 (starts 1–16 choose, 17–32 report);
   sitting still, the nineteen generalists, B9, B10 and B11. Two marks of a world in which managing depends on the
   cell's state: M1, fewer than a tenth of the generalists' lives survive in every trained world; M2, B11 beats the
   best light-only rule by at least 0.05 in at least 3 of the 4. Four predictions.
6. **Amended before the probe ran:** the owner, asked which harm to build on, answered "id like to test a couple of
   harms to compare what changes". Both together became a third case, with a fifth prediction.
7. **The compiled life refuses a world with overflow harm** until it has it (tested), so no search can run there by
   mistake.

**Impact:** this entry; `protocell/config.py`, `protocell/energy.py`, `protocell/sim.py`, `protocell/fast.py`;
`experiments/stage10a.py`; `tests/test_stage10a.py`, `tests/test_stage10_world.py`; `docs/prereg/stage10a.md`;
`docs/data/stage10a/economy/`.

## D96 — Stage 10a's probe: three harms in four worlds. Under the threshold's harm the body adds nothing; under overflow it is needed at home and when shaded; the marks fail as written; three of five predictions fail

**Date:** 2026-11-30 (ran 2026-11-29)  
**Why:** D95.  
**Ran:** `experiments/stage10a.py --part probe` (code `e2dcb31`), on the reference, one world at a time here, 5.9 hours
with the governor's pauses, from a clean tree with warnings as errors; seed 86; data in `docs/data/stage10a/probe/`.

### A. Measured
1. **The table** is in `docs/prereg/stage10a.md` §9. B11 less the better of B9 and B10, on starts 17–32:

   | harm | home | flicker | the spot | shaded |
   |---|---|---|---|---|
   | the threshold's | −0.012 | −0.018 | −0.022 | −0.012 |
   | overflow | +0.234 | +0.031 | −0.022 | +0.231 |
   | both | +0.214 | +0.038 | −0.022 | +0.232 |

2. **The generalists' lives surviving:**

   | harm | home | flicker | the spot | shaded |
   |---|---|---|---|---|
   | the threshold's | 0% | 22% | 0% | 100% |
   | overflow | 7% | 24% | 100% | 32% |
   | both | 0% | 0% | 0% | 27% |

3. **Both marks fail under all three harms,** as written.
4. **Under the spot every rule of the probe starves,** whatever the harm: they are built on B9, which cannot follow the
   spot (D83).
5. **Where the generalists die, they die of the harm,** not of hunger.
6. **Predictions:** 1 and 4 hold. 2, 3 and 5 fail: under overflow the body is needed in two worlds where I expected at
   least three, and the generalists are unharmed under the spot; the body rule falls short of the ceiling under the
   spot because it starves, not for want of more than a switch; both together does not pass the marks.

### B. Reading
1. **The threshold's harm alone gives the second system nothing to say.** A level held is enough, in the reduced model
   and in the simulator.
2. **Overflow gives the reserve a job** where a cell can fill: at home and when shaded.
3. **Under the spot the probe is silent** on the body's worth, for want of a rule that follows the spot.

### C. Decisions
1. **Put to the owner** with the three harms side by side; I recommended both together.
2. **The spot's rows again** once a rule that follows the spot exists (stage 9b's B12).

**Impact:** this entry; `docs/data/stage10a/probe/`; `docs/prereg/stage10a.md` (§9).

## D97 — The second system's world: both harms together (the owner's word). Under it the body is needed at home, under flicker and when shaded, and a level held is enough under the spot; the bar for the cells with a second system

**Date:** 2026-11-30  
**Why:** D93 ("Agree on three"), D96 C.2.  
**Ran:** `experiments/stage10a.py --part loops` (code `5411f5d`), on the reference, one process here, 42 minutes, from a
clean tree with warnings as errors; seed 86; data in `docs/data/stage10a/loops/`.

### A. Measured
1. **Two rules built on B12,** which follows the spot (D92): B13, a level held by loops, and B14, B13 with its level
   chosen by the body as B11 chooses. Plan and four predictions written before the run (`docs/prereg/stage10a.md`
   §10).
2. **Under both harms** (starts 17–32; fitness, with the share of lives surviving):

   | world | B13, a level held | B14, by the body | the body adds | B11 (the probe's) | the generalists' lives surviving |
   |---|---|---|---|---|---|
   | home | 0.426 (50%) | 0.586 (100%) | +0.160 | 0.609 | 0% |
   | flicker | 0.466 (75%) | 0.638 (100%) | +0.172 | 0.512 | 0% |
   | the spot | 0.583 (100%) | 0.544 (100%) | −0.038 | 0.222 | 0% |
   | shaded | 0.365 (56%) | 0.598 (100%) | +0.233 | 0.600 | 27% |

3. **All four predictions hold.**
4. **Counted after the fact,** both families together: the best body rule beats the best light-only rule by 0.183 at
   home, 0.164 under flicker and 0.232 when shaded, and is 0.038 below it under the spot. That is M2's measure (D95
   item 5), met in three of four worlds. M1 still fails when shaded.

### B. Reading
1. **Under both harms the reserve has a job in three of the four trained worlds.** Without it a rule loses a quarter to
   a half of its lives; with it, none.
2. **Under the spot it has none.** A cell that follows the light and holds a level under the threshold survives every
   start; the tight economy there never fills it. So in this world's four parts the right answer differs: read the
   body in three, ignore it in one.
3. **The damage signal has no shown job.** Under the threshold's harm alone the body adds nothing in any world, and
   under both harms the body rule gains what it gained under overflow alone (D96): a level held under the threshold
   already avoids the threshold's harm. The rule's two switches, on the reserve and on the damage, were not tested
   apart. I told the owner the damage signal "should have one under the spot"; it does not.
4. **Today's generalists cannot live here:** no life survives in three worlds and a quarter when shaded. A cell with a
   second system has to change what the first does, not only add to it.
5. **One switch is the most these rules show the body to be worth.** Whether an evolved cell finds more than a switch
   is what the wirings are for.

### C. Decisions
1. **The world of stage 10b: stage 8's four trained worlds under both harms together** (D93).
2. **The bar, world by world: the best rule that may read the body** (B11 at home and when shaded, B14 under flicker,
   B13 under the spot), run again on stage 10b's own starts.
3. **Next: stage 10b, the six wirings** (D93): its plan and predictions before anything runs.

**Impact:** this entry; `protocell/sim.py` (B13, B14); `experiments/stage10a.py`; `tests/test_stage10_world.py`;
`docs/data/stage10a/loops/`; `docs/prereg/stage10a.md` (§10, §11).

## D98 — Stage 10b: a second system and six wirings of it. The cells, the compiled life for them, the searches' runner and the plan, a draft for the owner; nothing run but the step probe

**Date:** 2026-11-30  
**Why:** D85, D93 ("Include all six"), D97 C.3.

1. **The cells** (`protocell/keeper.py`): beside the seeker of stages 5 to 9, a **keeper** of four neurons that senses the
   reserve and the damage and has no cilia. Six wirings say what may cross, each a spoke mode of its own, so the
   searches, the simulator and the compiled life take these cells as they take the others:

   | wiring | what crosses | numbers searched |
   |---|---|---|
   | apart | nothing | 167 |
   | wire | one keeper neuron feeds every core neuron | 175 |
   | bolted | every link between keeper and core, onto a seeker held fixed | 96 |
   | grown | the same links, the seeker free | 231 |
   | one | no boundary: the keeper's neurons also reach the wall, the core's also sense the body | 271 |
   | master | two complete seekers on one wall; a third network senses the body and mixes their beats | 301 |

2. **A seeker set in any wiring lives its own life bit for bit** (tested, with and without the harms; the reference
   generalist set in the master among them). So every search can start from the same finished cell.
3. **The compiled life** (`protocell/fast2.py`): a second kernel for this world and these cells, generated from the first
   by exact replacements (`tools/make_fast2.py`; a test holds the file to the generator). Under the C library's maths a
   life on it is the reference's bit for bit, for the plain cell and every wiring, under both harms, under overflow
   alone and with none, and for full cells that burn. Lives of the earlier stages run on the first kernel, untouched;
   its tests pass unchanged. Single precision and the GPU refuse this world and these cells.
4. **Timed here on whole lives** (a timing, not a result): the wired cells cost 1.2 times the plain cell a tick, the
   master's 1.9 times.
5. **The plan** (`docs/prereg/stage10b.md`), a draft until the owner has seen it:
   - the world is D97's; every cell starts as the reference generalist (8219 at 800, D94) set in its wiring;
   - CMA-ES as stage 8's, 400 generations, the harm eased in over the first 100, five runs a wiring;
   - **K:** in the grown wiring at least 3 of 5 champions do the bar's job in all four trained worlds;
   - **T, the thesis:** grown's median champion beats bolted's, wire's and the master's;
   - reported: whether behaviour depends on the cell's state in the same light, the whole against its parts, and
     whether what crosses is more than a switch, each by a test fixed there;
   - eight predictions. Two go against the thesis: that grown does not beat wire, and that what crosses is a switch.
6. **Built:** `experiments/stage10b.py` (the step probe, the runner, the status), with smoke tests. **Not built yet:**
   the test on the reference and the three readings; they are needed before any run is read, not before the pilot.
7. **Cost,** for the owner's word before any launch: under $1 for the pilot's two runs and $10 to $12 for the thirty.
8. **The pilot launched** (the owner, 2026-11-30: "start the pilot", on the terms of plan §10: two cpu5c 16-vCPU pods at
   $0.56/h, a 2 h deadline each, worst $2.24). Before it:
   - **The step probe ran on the pods, not here** (amendment in plan §6): here it got about a minute of one core in a
     quarter of an hour, other jobs holding this machine at its thermal limit, and was stopped before it wrote
     anything. Each pilot pod ran it before its run. **The two pods' summaries are identical:** the generalist set in
     the grown wiring scores 0.632 at home with no harm; at steps 0.005 and 0.01 every sample keeps 0.9 of that, at
     0.02 82%, at 0.05 24%. **The first step is 0.02.** (Not a result: a setting of the search.)
   - **One slow host, five times running.** The launcher gives back a host whose speed gate is slow. One machine
     (185.226.156.244) measured 13.6 to 15.0 s against 0.17 to 0.22 for the others, and was chosen again each time it
     was freed: five tries, about 7 cents. Stage 8e had met it once. The launcher can now hold a slow host until the
     next try is placed (`HOLD_SLOW`); the next two tries landed on good hosts at once and nothing was held.
   - Both pods staged the same commit (`82bb2e1`); their tests passed (46, one GPU test skipped).

**Impact:** this entry; `protocell/keeper.py`, `protocell/cell.py`, `protocell/config.py`, `protocell/sim.py`,
`protocell/cmaes.py`, `protocell/evolve.py`, `protocell/fast.py`, `protocell/fast2.py`, `protocell/fast32.py`;
`tools/make_fast2.py`; `experiments/stage10b.py`; `cloud/launch_stage8b.sh`, `cloud/run_stage8b.sh`;
`tests/test_keeper.py`, `tests/test_fast2.py`, `tests/test_stage10b.py`, `tests/test_stage10_world.py`;
`docs/prereg/stage10b.md`.

## D99 — Stage 10b's pilot: both searches climb, then stall far below the bar; the champions escape the burn by starving, and the keeper's senses of the body are hardly used (not a result)

**Date:** 2026-11-30  
**Why:** D98, `docs/prereg/stage10b.md` §6.3.  
**Ran:** the step probe and one run each of grown and apart on two cpu5c pods (code `82bb2e1`); the reading here; data
in `docs/data/stage10b/`. The table and the look are in the plan's §12.

### A. Measured
1. **The step probe** gave the same numbers on both pods: the first step is 0.02.
2. **Both climb** above the reference generalist under the full harm (0.150, 8% surviving): grown's champion 0.380
   (46%), apart's 0.345 (33%). By §6.3 the runs may go ahead.
3. **The climb came while the harm came in;** at the full harm it barely moved over 300 generations.
4. **Far below the bar** (0.58 to 0.64), and no champion survives any validation start under the spot.
5. **A look, not in the plan** (the compiled life): the champions starve where the reference burned (under the spot
   all twelve lives of each). Cutting grown's links to its keeper costs 0.16 at home; cutting the keeper's senses of
   the body costs 0.003 at home and under 0.015 elsewhere.
6. **Cost,** from the pods' own times: about $0.64 (the two runs' pods 31.5 and 31.6 minutes at $0.56/h, and 5.5
   minutes on the slow host, given back five times).

### B. Reading
1. **The search found the cheap way out: be timid.** A seeker that goes less far into the light burns less, and
   evolution found that by retuning the seeker, with or without a keeper to hear. It is the "level held" of the rules,
   done badly: it starves where the light travels.
2. **The second system is not yet a second system.** Grown's keeper feeds the core something close to a constant.
   Thirty runs like these would compare wirings of a sense nobody uses.
3. **One pilot run each.** Grown beating apart by 0.035 means nothing yet.

### C. Decisions (the owner's)
1. **Not the thirty runs yet.** My recommendation, data first and one change: a second pilot pair with more training
   starts a generation (24 in place of 8), everything else the same, to see whether the keeper's senses come into use.
2. **If they do not,** the next lever is how the harm is brought in (the eased path), then the keeper's inputs.

**Impact:** this entry; `docs/data/stage10b/`; `docs/prereg/stage10b.md` (§12); `experiments/stage10b.py` (the
pilot's reading).

## D100 — A reading of the pilot before any further run: the wirings can do the job, a cell built by hand shows it, and the searches as set up could not have found it (looks, not results)

**Date:** 2026-11-30  
**Why:** D99 C. The owner, asked whether to launch a second pilot: "First, let's consider if there's anything
additional to be gleaned from the data that might warrant a change prior to the next big run."  
**Ran:** five looks (`experiments/stage10b_look.py`; `docs/prereg/stage10b.md` §13, each written before it ran), here,
free: the runs' files; the cells tick by tick on the reference; an ideal switch on grown's links; a search for an input
that makes the seeker back out; the straight lines from the searches' start to a cell built by hand. Data in
`docs/data/stage10b/look/`.

### A. Found
1. **The generalist burns by light that is too bright, with its reserve far from full** (0.29 to 0.40 when its damage
   builds; 59% of the day above the threshold at home). It cannot sense that light: its senses are relative. Its only
   sign is damage already done, which gives over two hours' warning.
2. **The searches made the seeker hold a little less light at all times,** and nothing else. Their step was the same
   for every gene; the keeper's senses moved less than genes that do nothing drift; an ideal switch on grown's own
   links does not clearly pay.
3. **The seeker can be told to back out,** by a large constant input to its core, slowly (half the light over three
   hours).
4. **A cell built by hand does what no evolved cell did:** the generalist untouched, one keeper neuron sensing the
   damage, one wire. Under the full harm it survives on 83% of its starts at home and 92% under the spot (the
   reference none; grown's champion 67% and none). Told all the time it dies; told only when hurt it lives.
5. **There is no slope to it from where the searches start:** at home and under the spot nothing changes until three
   quarters of the wire is there, with or without a keeper that already senses.
6. **Four of my seven expectations failed in whole or part.** Above all I had the wrong harm in mind: I expected the
   reserve to sit at the brim before a burn.

### B. Reading
1. **For this cell the second system's job is the damage, not the reserve:** the reverse of what the rules showed
   (D97), because a rule reads the light's level and the cell cannot.
2. **State through one wire pays.** That is the first evidence in this chapter that the two systems together do what
   neither does alone: the keeper has no cilia, and the seeker has no sense of harm.
3. **The pilot's failure was the search's, not the cell's.** Small equal steps from an unsensing, silent keeper leave
   the search on flat ground.
4. **Not shown:** that a search finds this cell once the ground is mended; that more than one wire adds anything (the
   thesis's question); anything on the reference at the test's size.

### C. Decisions (the owner's)
1. **Two changes to the searches, which the fifth look says are needed together:** steps that fit the parts (the
   seeker's 0.02; the keeper's and the links' about 0.3), and a keeper that starts sensing and silent.
2. **A second pilot that tells them apart:** the grown wiring with neither, each and both (three new runs beside the
   one made), on pods on terms put to him first.
3. **Withdrawn:** my recommendation of more training starts a generation (D99 C.1). The data do not point there.

**Impact:** this entry; `experiments/stage10b_look.py`; `tests/test_stage10b_look.py`; `protocell/sim.py` (a controller
a caller builds); `docs/prereg/stage10b.md` (§13); `docs/data/stage10b/look/`.

## D101 — Stage 10b's second pilot: either change alone or both make the second system work; the cells' behaviour now depends on their own state; two of four predictions fail (not a result)

**Date:** 2026-11-30  
**Why:** D100 C; the owner: "Go ahead as described."  
**Ran:** the grown wiring's variants steps, senses and both, one run each on three cpu5c pods (code `9e1d1e3`), on the
first pilot's grown run's seed (paired); the reading and a senses-cut check here. The table is in the plan's §14a.

### A. Measured
1. **Every variant beats plain** (0.380, 46% surviving) by 0.11 to 0.13 over the four worlds: steps 0.488 (73%),
   senses 0.499 (85%), both 0.512 (83%). Each survives every validation start at home (plain 42%) and survives under
   the spot (58%, 100%, 100%; plain none).
2. **The senses carry it.** Cutting the keeper's senses of the body drops each champion to 0.17 to 0.19; plain's are
   worth 0.003. The damage is needed in all three; the reserve in steps and both.
3. **Steps evolved its senses from zero** (the damage's weights reached 6.5 and 6.1 in two of its keeper's neurons).
4. **Below the body rules** under flicker and when shaded, near them at home (indicative: the rules' numbers are on
   stage 10a's starts).
5. **Predictions:** 1 and 4 hold; **2 and 3 fail.** I read the fifth look (D100 A.5) as saying neither change alone
   gives a slope; it showed only that there is none along straight lines to one hand-built cell.
6. **Cost,** from the pods' own times: 28.4, 31.7 and 31.5 minutes at $0.56/h, about **$0.86**; no slow host.

### B. Reading
1. **The first pilot's failure was the search's, and either change mends it.** Large first steps for the keeper and
   the links let the search find senses and links that matter; a keeper that starts sensing lets small steps on the
   links find their use.
2. **Two systems, integrated in the sense the plan named:** the same cell behaves differently in the same light
   according to its own state, and without its sense of that state it does worse than a cell that never had one.
3. **One run each.** The three variants' differences (0.024 at most) mean nothing yet.
4. **D100 B.3 stands; its C.1 claim that both changes are needed together is withdrawn.**

### C. Decisions (the owner's)
1. **The variant for the thirty runs.** My recommendation: **steps** (nothing set by hand: the keeper's senses evolve
   with everything else, which the thesis asks for; it is within 0.024 of both). The other choice, both, scored highest
   and survived every start under the spot.
2. **The thirty runs' terms,** to be put to him before any launch. The account's balance ($11.84 at 22:30 UTC, with
   another project's pod drawing $0.52/h) is below their worst case.
3. **The test and the three readings** to be built before the runs are read (plan §5, §7).

**Impact:** this entry; `docs/prereg/stage10b.md` (§14a); `docs/data/stage10b/pilot2/`, `docs/data/stage10b/look/deaf.json`;
`protocell/cmaes.py`, `experiments/stage10b.py`, `experiments/stage10b_look.py`, `cloud/run_stage8b.sh`; the tests.

## D102 — Stage 10b: two systems that integrate. Every linked wiring's behaviour depends on the cell's state and fails without its links or senses; the master does best, by its parts specialising; K and T fail; five of eight predictions fail

**Date:** 2026-12-02  
**Why:** D93, D101; `docs/prereg/stage10b.md` §15–§17; the owner: "Agree, go with your recommendations", then "Launch".  
**Ran:** thirty runs (five a wiring, the steps variant) on ten cpu5c pods; the test on one, on the reference. The tables
are in the plan's §18.

### A. Measured
1. **Medians over the four worlds:** master 0.526, grown 0.507, bolted 0.502, wire 0.485, one 0.467, apart 0.353. The
   bars are 0.552 to 0.609.
2. **K fails:** no champion of any wiring does the bar's job in all four worlds. All but the master's fall short when
   shaded (0.50 of the gap or less); the master's falls short under flicker (0.56).
3. **T fails:** grown is level with bolted (+0.005 [−0.004, +0.016]), beats wire (+0.022 [+0.012, +0.033]), and is
   beaten by the master (−0.019 [−0.035, −0.003]).
4. **Integration, by every reading the plan named:** told a fixed state, each linked cell holds more light when told
   it is hungry and less when told it is full and hurt, and loses most of its fitness; cut its links or hold its senses
   at their means and it falls below a cell with no keeper; a two-level switch keeps at most 0.74 of what the links are
   worth (grown), so what crosses is graded.
5. **One** moved the body's sense into its core: its keeper's links are worth nothing (cut, 0.477 against 0.473).
6. **The master's two seekers alone** score 0.36 to 0.43 without harm (the reference 0.605): they have specialised.
   It is the only wiring that copes when shaded (0.598, 95% surviving).
7. **Predictions:** 1, 2 and 7 hold; **3, 4, 5, 6 and 8 fail.**
8. **Cost:** $9.12 in all for this stage's runs and test ($4.08, $4.30, $0.74), on top of the two pilots ($0.64,
   $0.86).

### B. Reading
1. **The thesis's first claim holds in this cell: the systems integrate.** The same light, a different state,
   different behaviour; and neither system does the job alone.
2. **Its second claim, that how they are wired decides how well they do, is not shown as the owner expected.** Grown
   together is level with bolted on; a single wire comes close; one network with no boundary does worse; and the master
   over two swimmers, which the owner expected to do worst ("effectively daisy chaining"), does best.
3. **The master did not daisy-chain.** Its two seekers stopped being complete swimmers and became parts of one
   behaviour, switched by the cell's state through the master's mix. Evolution learned the relationships across the
   boundary the owner worried about.
4. **Shaded is where the wirings part.** Through the core, the keeper's signal does nothing there for bolted, grown
   and one. Through a mix of two swimmers it works. Why is open.
5. **Not shown:** that these differences hold beyond this world and this search; that the master's lead (0.019 over
   grown) is more than a small margin from five runs each.

### C. Decisions (the owner's)
1. **The write-up and the progress page** carry stage 10b.
2. **Next questions it raises:** why the keeper's signal through the core fails when shaded and the master's mix does
   not (a reading of the champions, free); and whether a master that hears its swimmers, or switches by more than a
   mix, does better again.

**Impact:** this entry; `docs/data/stage10b/run/`, `docs/data/stage10b/test/`; `docs/prereg/stage10b.md` (§15–§18);
`experiments/stage10b_test.py`; `tests/test_stage10b_test.py`; `cloud/launch_stage8b.sh`.

## D103 — Why the wirings through the core fail when shaded: the swimmer steers by its lit side at its wall, and nothing said to its core turns it away in time; the master's mix acts on the beats (a look)

**Date:** 2026-12-02  
**Why:** D102 C.2; the owner: "Agree on all".  
**Ran:** `experiments/stage10b_look.py --part shade` (code `7931ae6`; plan §19, written before it ran), on the
reference here; data in `docs/data/stage10b/look/shade.json`.

1. **On the shaded starts where they burn,** grown's, bolted's and one's median champions reach the light's source in
   five to ten minutes and burn there in about 21 minutes, as the reference does.
2. **Told from the start that it is badly hurt,** grown does the same, to four digits of its light. At home the same
   telling keeps it in dim light, far from the source.
3. **The master's light falls from 4.6 to 1.4 within half an hour** on those starts, its mix moving by 0.63; it burns
   on 2 of 32.
4. **The keepers do sense the damage** (grown's heard output moves by 0.42); one's keeper does not, because one senses
   the body in its core.
5. **Expectations:** three of four hold; the fourth holds for two of the three wirings.
6. **Reading:** where the body gives the cell a direction, its wall steers it, and a second system that can speak only
   to the core cannot overrule that; a second system that acts on the beats can. So the wiring matters, though not on
   the axis the thesis named (grown together against bolted on): what matters is where the second system's signal
   enters the first.
7. **For the richer master (D102 C.2):** a master that speaks to its swimmers' cores would meet the same wall; one that
   hears them, or mixes their beats by more than one number, acts where it works.

**Impact:** this entry; `experiments/stage10b_look.py`; `docs/prereg/stage10b.md` (§19, §19a); `docs/data/stage10b/look/`.

## D104 — Stage 10c: two richer masters, planned and built; awaiting the owner's word on the terms

**Date:** 2026-12-02  
**Why:** D102 C.2, D103 item 7; the owner: "Agree on all".

1. **The plan** (`docs/prereg/stage10b.md` §20), written before anything was built: **masterhears** (the master's
   neurons also hear both swimmers' cores; 365 numbers) and **mastershapes** (the mix varies around the wall, set by the
   master's first three neurons; 301). Each is one change from stage 10b's master and acts on what the swimmers do, where
   D103 says a second system can act; a master that speaks to its swimmers' cores is left out for D103's reason.
   Criteria R1 and R2 (each beats stage 10b's master) and K'; four predictions.
2. **Built** (`protocell/keeper.py`, `protocell/cell.py`, `protocell/sim.py`, `tools/make_fast2.py` and the kernel it
   writes, `protocell/fast.py`; `experiments/stage10b.py` phase `rich`; `experiments/stage10b_test.py` parts `rich` and
   `read-rich`). At its start each richer master is stage 10b's master, which lives the reference generalist's life bit
   for bit (tested); the compiled life is the reference's bit for bit for both under the C library's maths (tested); the
   shaped mix is the formula (tested); stage 10c's test runs beside stage 10b's at the smoke test's sizes (tested).
3. **Terms to put to the owner before any launch:** ten runs on five cpu5c 16-vCPU pods at $0.56/h, two a pod, 2.5 h
   deadlines (worst $7.00, about $4.80 expected); then the test's cells and readings on one pod, 1.5 h (worst $0.84).

**Impact:** this entry; the files named in item 2; `tests/test_keeper.py`, `tests/test_stage10b.py`,
`tests/test_stage10b_test.py`.

## D105 — Stage 10c: neither richer master beats the master. One that hears its swimmers never came to use the body; one that shapes its mix is level with it; two of four predictions fail

**Date:** 2026-12-03  
**Why:** D104; the owner: "Yes launch".  
**Ran:** ten runs on five cpu5c pods (`cfced97`), the test's cells and readings on one (`17e0adb`), the reading here; the
tables in the plan's §20a.

### A. Measured
1. **Medians over the four worlds:** the master (stage 10b) 0.526, mastershapes 0.513, masterhears 0.356.
2. **R1 fails** (−0.170 [−0.196, −0.145]); **R2 fails** (−0.013 [−0.030, +0.004]); **K' fails** for both.
3. **Masterhears is not integrated:** what it is told, its senses held, or what it hears changes it by at most 0.03. It
   scores as the cell with no keeper does, and survives none of the spot's starts.
4. **Mastershapes is integrated as the master is** (told any fixed state, about 0.22), better at home (0.608, every
   start surviving) and under flicker (0.556), worse when shaded: 2 of its 5 champions cope there, against 4 of the
   master's 5.
5. **Predictions:** 2 and 3 hold; **1 and 4 fail.**
6. **Cost:** $4.23 for the runs, $0.36 for the test. Three pods found no free host at first; nothing was spent until
   each was placed.

### B. Reading
1. **Hearing the swimmers did not help as searched.** My hypothesis, not tested: the search's first step for every gene
   outside the seekers is 0.3 of its range (D101), so the 64 new links from the swimmers' cores began large and random,
   and the master's neurons were driven by its swimmers from the first generation; the body's two weak inputs never
   carried. A master that hears, started with those links small, is untried.
2. **Shaping the mix trades worlds:** it reaches the bar at home and comes close under flicker, where the master fell
   short, and copes less often when shaded.
3. **The plain master stands as the best wiring tried.** Across the master's and mastershapes's ten champions, six cope
   when shaded, and every wiring through the core copes in none (D103).

### C. Decisions (the owner's)
1. **Whether to try masterhears again with its hearing links started small** (one change, five runs, about $2.50).
2. **The write-up** (`docs/chapter2.md`) and the progress page carry stage 10c.

**Impact:** this entry; `docs/data/stage10b/rich/`, `docs/data/stage10b/test10c/`; `docs/prereg/stage10b.md` (§20a).

## D106 — Stage 10d: started small, hearing lets two of five runs come to use the body, where none did; it still does not reach the master, and no master that hears copes when shaded

**Date:** 2026-12-03  
**Why:** D105 C.1; the owner: "Let's do that extra hearing check", then "Yes" to its terms.  
**Ran:** masterhears with its hearing links' first step at 0.02, five runs on stage 10c's seeds (`bee6d85`), the test's
cells and readings on one pod (`fb78882`); the tables in the plan's §21a.

### A. Measured
1. **Paired with stage 10c's runs:** two runs rose from 0.35 to about 0.50 and now use the body (told any fixed state,
   they fall to about 0.20); one rose a little and uses it partly; two are as they were and do not use it.
2. **H1 holds** (+0.024 [+0.015, +0.033] against stage 10c's masterhears); **H2 holds** on average; **R1 fails**
   (−0.146 [−0.171, −0.122] against the master).
3. **One champion leans on what it hears** (cut, it falls from 0.508 to 0.203); the other that uses the body hardly
   does (0.496 to 0.464).
4. **No masterhears champion copes when shaded,** in either stage.
5. **Predictions:** 1 and 2 hold; **3 and 4 fail.**
6. **Cost:** $2.17 for the runs (with $0.11 for four slow hosts held and given back), $0.41 for the test.

### B. Reading
1. **The large first step was part of the cause** (D105 B.1): with it no run came to use the body; without it two of
   five did, and one partly.
2. **Hearing still makes the search harder:** every one of the master's five runs came to use the body; here two of
   five, on the same search. The best runs reach about the master's level elsewhere, and none copes when shaded.
3. **The plain master stands as the best wiring tried** (D102, D105).

### C. Decisions (the owner's)
1. The write-up and the progress page carry stage 10d.
2. Chapter 2's wiring experiments are complete unless he wants more.

**Impact:** this entry; `docs/data/stage10b/rich/masterhears-hearsmall-*`, `docs/data/stage10b/test10d/`;
`docs/prereg/stage10b.md` (§21, §21a); `experiments/stage10b.py`, `experiments/stage10b_test.py`; the tests.

## D107 — The owner's word on what follows: chapter 2 closed, its champions tested in the worlds held back, then both systems grown from nothing

**Date:** 2026-12-05  
**Why:** D106 C.2 (the wiring experiments complete unless he wants more).

1. **What was put to him** (2026-12-05): where chapter 2 stands (D95–D106), and four ways on: close the chapter; test
   the existing champions in the five worlds held back from training (one pod, about $1, no new search); grow both
   systems from nothing, since every arm of stage 10b started from a finished swimmer (8219), which favours the bolted
   wiring and the master, so "grown together" was never grown from the start; or one of D85's other ways (learning
   within a lifetime, more than one cell). I recommended the first two now and the third as the next experiment.
2. **His answer:** "close chapter 2, test the existing champions then move on to grow both systems from nothing".
3. **How I read it:**
   - **Close chapter 2 first,** as the first was closed (D94): the write-up, the plan and the README brought up to date,
     the reference cells named, `chapter2` fast-forwarded into `main` and tagged `chapter-2`.
   - **Then the held-back worlds, as stage 10e,** a coda to the chapter on its own branch from `main`: a plan before
     it is built, the test on one pod. His word covers the terms I gave (about $1); I put them as one cpu5c 16-vCPU pod
     at $0.56/h with a 2 h deadline, worst $1.12, and will ask again if the build needs more.
   - **Then both systems grown from nothing:** a plan first, with predictions; its arms and terms go to him before
     anything launches.

**Impact:** this entry.

## D108 — The second chapter closed: a second system, and how it is wired. What it shows and does not, the reference cells and rules named, the plan brought up to date

**Date:** 2026-12-05  
**Why:** D107 item 3.

### A. What the chapter shows
1. **A world in which the right light depends on the cell's own state** (D95–D97): light above a threshold harms, and
   so does light a full cell cannot store. Under both, a rule that reads the body beats the best rule that reads only
   the light by 0.16 to 0.23 in three of four worlds; under the spot a level held is enough.
2. **The two systems integrate under evolution** (D102), in every wiring with a link: told a fixed state, a cell holds
   different light in the same world and loses most of its fitness; cut the links or hold the senses at their means
   and it falls below the cell with no links; what crosses is more than a switch.
3. **The wiring does not rank as the thesis expected** (D102): grown together is level with bolted on (+0.005) and a
   little ahead of one wire (+0.022); the master over two swimmers is best (+0.019 over grown), and its swimmers
   specialised, so it is not daisy chaining.
4. **Where the second system's signal enters decides where it works** (D103): into the core it works where the body
   gives no direction and fails where the cell shades itself, because the swimmer then steers by its lit side at its
   wall; onto the beats (the master's mix) it works in both.
5. **Two richer masters are no better** (D105, D106): one that shapes its mix is level; one that hears its swimmers
   makes the search harder (two of five runs come to use the body, and only once its hearing starts small).

### B. What it does not show
1. **That any wiring does the best body rule's job in all four worlds;** none does (K fails, D102).
2. **That the ranking holds outside the four trained worlds,** or under another search. Stage 10e tests the first.
3. **The thesis in its strong form:** every arm started from a finished generalist (8219), with its second system and
   links added. Bolted on and the master keep or copy that swimmer; grown together had to change it. Neither system was
   grown from nothing with the other.
4. **That the master's lead of 0.019 is a property of masters** and not of five runs; the interval is
   [−0.035, −0.003] for grown against it.
5. **Learning within a lifetime,** and more than one cell (D85), not started.

### C. The reference cells and rules, each named by a rule stated here
1. **The world: the four trained worlds under both harms at full size** (`experiments/stage10b.world`; the harm's
   constants are set once from home's economy, `experiments/stage10a.harms`).
2. **The bar in each world: the better body rule on stage 10b's test's choosing starts** (seed 95, starts 1–50): B11 at
   home and when shaded, B14 under flicker and the spot (`docs/data/stage10b/test/summary.json`); the light-only bars
   B10 and B13 beside them.
3. **The reference wired cell: master 10153,** the master's median champion (the third of five by mean fitness over the
   four worlds on starts 51–150: 0.526). A typical cell of the best wiring.
4. **The best cell of the chapter: master 10151** (0.567 by the same measure).
5. **The thesis's wiring: grown 10135,** grown's median champion (0.507).
6. **The search as run:** CMA-ES from the reference generalist embedded in the wiring, 400 generations, the harm eased
   in over the first 100, first steps 0.02 of range for the seeker and 0.3 for the keeper and the links (the steps
   variant, D101).
7. **The reference generalist (8219 at 800) and sitting still** stay as chapter 1 named them (D94 C).

### D. Done at the close
1. **The write-up** (`docs/chapter2.md`): its title, and its closing section.
2. **The plan** (`docs/plan.md`): what happened to the second chapter's stages, and what follows.
3. **The README's** status.
4. **`chapter2` fast-forwarded into `main`,** tagged `chapter-2`. Stage 10e (D107) follows on its own branch.

**Impact:** this entry; `docs/chapter2.md`, `docs/plan.md`, `README.md`.

## D109 — Stage 10e: in the five worlds held back, the master's lead is gone and grown together beats bolted on; no champion does the body rule's job where the economy is tighter or the light flickers

**Date:** 2026-12-05  
**Why:** D107 item 3 (his word: "test the existing champions").
**Ran:** every champion of stages 10b–10d and the bars, re-chosen on fresh starts (seed 97), in stage 8's five held-back
worlds under both harms, on one pod at `07857d1` (56 minutes, about $0.55); the data `aa2e849`; the tables in
`docs/prereg/stage10e.md` §9.

### A. Measured
1. **Wirings' median champions,** mean over the five worlds: grown 0.517, master 0.508, bolted 0.502, wire 0.486, one
   0.476, apart 0.336.
2. **E1 fails:** the master against grown −0.009 [−0.022, +0.003], level. **E2 fails the other way:** grown beats bolted,
   +0.015 [+0.004, +0.026]. **E3 holds:** grown beats wire, +0.030 [+0.021, +0.041]. **E4 holds:** every linked wiring
   beats apart. **E5 holds:** no champion does the bar's job in more than two worlds, and none in tighter, sweep and
   flicker, or slow clouds.
3. **The richer masters** stay below the master (mastershapes −0.018, masterhears −0.165, masterhears started small
   −0.133).
4. **The master's five champions spread widely here** (0.435 to 0.516); its trained-world median (10153) scores 0.455.
5. **Predictions:** 4, 5 and 6 hold; **1, 2 and 3 fail.**

### B. Reading
1. **The master's lead came from the shaded world** (D102, D103); without one it is level with grown.
2. **Outside training, grown together edges bolted on** (0.015). The thesis predicts that direction, and the trained
   worlds did not show it (+0.005, level). The effect is small and comes from five runs a wiring.
3. **Every wiring generalises badly to a tighter economy and to flicker:** survival there is 28% to 89%, and the body
   rule keeps 93% to 100%.

### C. Decisions (the owner's)
1. Whether `stage10e` merges into `main` as the coda of chapter 2 (it adds a plan, a module, its tests, the data and this
   entry; the seed added to stage 10b's test changes none of its lives).
2. Stage 11, both systems grown from nothing: its plan (`docs/prereg/stage11.md`, on branch `chapter3`) and the pilot's
   terms.

**Impact:** this entry; `docs/prereg/stage10e.md` §9; `docs/data/stage10e/`; `experiments/stage10e.py`;
`experiments/stage10b_test.py` (the seed); `docs/chapter2.md` (after the close).

## D110 — Stage 11's pilot: from nothing, with the harm arriving at generation 101, neither grown nor the master works by generation 400

**Date:** 2026-12-05  
**Why:** D107 item 3; the owner's "Go" to the pilot's terms (`docs/prereg/stage11.md` §10).
**Ran:** grown and master from nothing to generation 400 on one pod at `f0209e7` (about $0.58); the data `7384be7`; the
outcome and a look at how the champions die in the plan's §5a.

### A. Measured
1. **Neither run works:** each survives half its validation starts in one world of four (shaded). Grown 0.299 (29%), the
   master 0.305 (35%). Both die on every start at home.
2. **The training fell twice:** when the four worlds came in (generation 101) and as the harm came in (101 to 200).
   Grown climbed slowly after it; the master did not.
3. **How they die:** grown burns at home and starves under the spot. The master starves at home and under flicker.
4. **Prediction 1 fails.**

### B. Reading
1. **Learning to swim and learning to keep out of harm at the same time is too much for this search in 400
   generations.** Chapter 1's cells needed 400 to 800 generations to learn to swim with no harm at all (D63, D79).
2. **This schedule differs from chapter 2's lineage in two ways,** not one: both systems grow from nothing, and the harm
   comes 700 generations earlier (generation 101 against 801). A failure here cannot say which matters.

### C. Put to the owner (his call; nothing runs until he chooses)
1. **(Recommended) The lineage's schedule:** both systems from nothing as planned, the world as 8219's lineage had it:
   stage 8's path, the four worlds without harm to generation 800, the harm eased in over 801 to 900, full to 1200. The
   one difference from chapter 2's arms is then the thesis's: the keeper and the links are there and evolving from
   generation 1, not added at 801. A new pilot of two runs (grown and master) to 1200 on two pods, about $2.10, worst
   about $2.80, then the thirteen others.
2. **Carry the two pilot runs on to 1200 on the plan as written** (about $1.35): whether the early harm is fatal or only
   slow. It can go alongside 1, as a side look.
3. **A longer easing** of the harm (over 400 generations, say), keeping the early start.

**Impact:** this entry; `docs/prereg/stage11.md` §5a; `docs/data/stage11/pilot/`.

## D111 — The owner's word: stage 10e merged; stage 11 goes on with the lineage's schedule

**Date:** 2026-12-05  
**Why:** D109 C.1, D110 C.
1. **His answer:** "merge and continue".
2. **How I read it:**
   - **Merge:** `stage10e` fast-forwarded into `main` (`fc15217`), the coda of chapter 2 (D109 C.1).
   - **Continue:** D110 C.1, the option I recommended: stage 11 with the lineage's schedule (no harm to generation 800,
     eased in over 801 to 900), its pilot two runs (grown and master) to 1200 on two pods, worst $2.80
     (`docs/prereg/stage11.md` §11, amendment A1). Option C.2 (carrying the first pilot on) is not taken; it stays
     available.
3. **If I have read it wrongly it is mine to put right;** the merge is a fast-forward and the pilot's worst case is
   $2.80.

**Impact:** this entry; `main`; `docs/prereg/stage11.md` §11.

## D112 — Stage 11's amended pilot: from nothing on the lineage's schedule, grown and the master both work in all four worlds

**Date:** 2026-12-05  
**Why:** D111 (amendment A1).
**Ran:** replicate 1 of grown and master to 1200, two pods at `2609449` ($2.31); the data `e9f0c88`; the plan's §11a.

### A. Measured
1. **Both work,** each surviving at least half of the validation starts in all four worlds. Grown 0.491 (88%), master
   0.525 (90%). Under the early harm (D110) each did so in only one world.
2. **The training** climbed through the generations without harm, dipped as the harm came in, and climbed back. The
   master's champion is from the last generation.
3. **Prediction A1 holds.**

### B. Reading
1. **What stopped the first pilot was the early harm, not growing from nothing.** Given chapter 2's lineage's world,
   both systems grown together from random genomes give cells that work everywhere.
2. **Nothing here is yet a comparison with chapter 2.** These numbers are the compiled life's validation; the test
   (§6) on the reference simulator makes the comparison.

### C. Put to the owner
1. The other thirteen runs on the terms in §11a: nine pods, worst $15.96, expected about $13.50. Then the test on one
   pod, worst $1.12.

**Impact:** this entry; `docs/prereg/stage11.md` §11a; `docs/data/stage11/run/`.

## D113 — Stage 11: grown from nothing, the systems do not do better grown together. Every wiring is below its chapter 2 twin, grown together furthest; the master grown from nothing is best and builds its own parts first

**Date:** 2026-12-05  
**Why:** D111, D112; the owner's "Yes launch".
**Ran:** fifteen runs from nothing on the lineage's schedule (about $13.70 with the pilot pair) and the test on one pod
($0.60); the tables in `docs/prereg/stage11.md` §12.

### A. Measured
1. **Medians in the trained worlds:** grown 0.357, one 0.430, master 0.487 (chapter 2's on the same starts: bolted
   0.502, grown 0.507, one 0.467, master 0.526).
2. **S1 fails** (grown against bolted −0.145 [−0.161, −0.130]); **S2 fails the other way** (the master beats grown by
   0.130 [0.110, 0.150]). **The thesis in its strong form does not hold here.**
3. **Each from-nothing wiring is below its chapter 2 twin:** grown −0.151, one −0.036, master −0.040. The master from
   nothing is level with chapter 2's bolted cell.
4. **Runs:** grown gives a cell surviving most of its starts in 2 of 5, one in 3 of 5, master in 4 of 5; one run each
   of grown and one dies everywhere. No champion does the bar's job in all four worlds.
5. **All three wirings are integrated.**
6. **The masters grew one complete swimmer** (0.51 to 0.60 alone) **and a partner that is not one** (0.08 to 0.11 alone),
   in all five runs.
7. **The held-back worlds give the same order.**
8. **Predictions:** 2 and 5 hold; 1, 3, 4 and 6 fail; A1 held.

### B. Reading
1. **Growing together from the start did not beat building the parts first.** At the same budget and in the same world,
   the finished swimmer's lineage gives better cells in every wiring.
2. **The wiring that does best from nothing is the one that lets evolution build a part first:** the master's
   specialised swimmers are close to "bolted on", grown by the search itself.
3. **What decides is how reliably the search finds a working cell.** Grown together fails more often than the master
   does, and so has the lowest median.

### C. Put to the owner
1. The write-up: chapter 3 so far (`docs/chapter3.md`), the README; merging `chapter3` into `main`.
2. What next, his call. **(Recommended first) a free look at the runs:** what separates the grown runs that work from
   those that fail (by generation 800, before the harm, do the good runs already use the keeper?), and what the master's
   partner swimmer does. Or: more grown runs to pin its rate; another search for grown (its per-part steps); or D85's
   other ways (learning within a lifetime, more than one cell).

**Impact:** this entry; `docs/prereg/stage11.md` §12; `docs/data/stage11/`; `docs/chapter3.md`; `README.md`.

## D114 — The owner's word: stage 11 merged; the research holds here for now

**Date:** 2026-12-06  
**Why:** D113 C.
1. **His answer:** "Merge, and hold for now. Give me an html that visually explains where we're up to with this research."
2. **Done:** `chapter3` fast-forwarded into `main` (stage 11: its plan, code, tests, data and write-up). Nothing is
   running and nothing new is planned; D113 C.2's options stay open for when he picks the work up again.
3. **The page he asked for** is made outside the repository: a summary of where the project stands, from this log.

**Impact:** this entry; `main`.
4. **A correction to D113 (2026-12-06), found while checking the numbers for the page.** D113 A.6 gives the masters'
   complete swimmer, alone and without harm, as 0.51 to 0.60. Master 11032's scores 0.437, so the range is **0.44 to
   0.60** (`docs/data/stage11/test/summary.json`, integration, seekers alone). The partner's range (0.08 to 0.11) and
   the reading stand. The plan's §12 and `docs/chapter3.md` carry the corrected range.


## D115 — The owner's word: criticality, a look first; the hold lifted for it

**Date:** 2026-12-06  
**Why:** the owner's idea, put to me: "introducing criticality to the network. one hypothesis I have, thats counter
intuitive, is that criticality will help by introducing noise. I'm thinking this could be a layer between core models
and a master network."

1. **What I put to him:**
   - Criticality and noise are two claims. A critical network adds no noise of its own; it amplifies small
     differences, including the noise already in the cell, into large and varied behaviour.
   - The record has one fact on noise already: in stage 3c, switching the sensor noise off took the evolved cell from
     0.364 to 0.651 (D14). Noise in what the cell senses costs it.
   - A layer between the swimmers' cores and the master is close to masterhears (D105, D106), where hearing the cores
     made the search harder unless its links started small. The search's reliability is what separated the wirings
     in chapter 3 (D113).
   - A test that tells the two mechanisms apart: a fixed random layer between the cores and the master, its regime set
     by one gain (ordered, critical, chaotic), against no layer and a layer replaced by noise matched in size and
     timescale.
   - First, a free look at the cells we have: how near to criticality they sit, and what the noise does to them.
2. **His answer:** "Yes, please": the look, and a plan with predictions for the five-arm test.
3. **How I read it:** the hold (D114) is lifted for these two things only. The look runs here, on the reference, one
   throttled process (`docs/prereg/stage12.md`). The five-arm test is a plan; nothing of it runs without his word on
   its terms.

**Impact:** this entry; `docs/prereg/stage12.md`.

## D116 — Stage 12's look: every evolved cell is ordered, far from criticality; noise helps nine weaker cells through the body's turning, and costs the good ones

**Date:** 2026-12-06  
**Why:** D115.
**Ran:** `experiments/stage12_look.py` here at `f6bd632` (2 h 38 min); the data `c360893`; the outcome in
`docs/prereg/stage12.md` §9.

### A. Measured
1. **The lives as they are equal the tests' records** (3,904 of 3,904).
2. **All 60 champions are ordered:** median loop gain 0.03 to 0.80, none near 1. Cells from nothing sit a little
   nearer (median 0.213 against 0.174).
3. **Closeness to g = 1 goes with neither fitness (−0.064) nor how varied the outcomes are (+0.018).**
4. **Noise:** with both noises off 29 champions do better and 9 worse, the 9 all weaker cells (apart, stage 10c's
   masterhears, five from nothing), and mostly through the rotation noise; none of the 35 champions of chapter 2's
   other wirings does worse.
5. **Predictions:** 1 to 5 hold; 6 and 7 fail.

### B. Reading
1. Evolution in this cell and world did not choose criticality; the hypothesis is not tested by that.
2. The noise that helps is the body's random turning, and it helps cells that lack a better way to find the light.

### C. Next
1. The plan for the five-arm test, a draft for the owner, follows (`docs/prereg/stage13.md`); its arms and terms are
   his to agree.

**Impact:** this entry; `docs/prereg/stage12.md` §9; `docs/data/stage12/look/`.

## D117 — The owner's word on stage 13, and amendment A1: the critical layer calibrated to operate at a loop gain near 1

**Date:** 2026-12-21  
**Why:** D116 C.1; the plan's draft (`docs/prereg/stage13.md`).

1. **His answer:** "Agreed proceed". I read it as the build and the pilot (replicate 1 of master-critical and
   master-noise on two pods, worst $2.80); the other runs and the test on his word after the pilot's reading, as in
   stage 11.
2. **Built:** the layered masters in `protocell/keeper.py` (a fixed random layer of 32 neurons, or noise in its place,
   and a readout to the master), the noise in both the reference and the compiled life (one key a life, each draw a
   hash: the same bits in both, tested), the compiled life's 64-neuron cap kept for the GPU alone, `experiments/stage13.py`
   and tests. The compiled life is the reference bit for bit for every wiring, these four among them.
3. **Amendment A1 (the plan's §10), before any run:**
   - The layers as first set do not operate at their settings in the starting cell: their own loop gain in operation
     has median 0.32, 0.54 and 0.74, none critical.
   - Their operating gain rises to about 1 and then falls as their neurons pin, so an operating gain of 1.5 cannot be
     reached.
   - The critical layer's setting is calibrated to 2.5, where its operating gain has median 0.992; master-noise's
     spec is measured from it.
   - The ordered and chaotic arms wait for the owner with the pilot's outcome.
4. **A check on stage 12, not a correction.** While building I suspected stage 12's stability reading used the wrong
   orientation of the weights; with the slopes and time constants diagonal the two forms have the same eigenvalues, so
   its readings stand (tested). I raised the doubt in conversation before checking it; it was mistaken.

**Impact:** this entry; `docs/prereg/stage13.md` §10; `protocell/keeper.py`, `protocell/sim.py`, `protocell/fast.py`,
`protocell/fast2.py`, `protocell/cell.py`, `tools/make_fast2.py`; `experiments/stage13.py`; the tests.

## D118 — Stage 13's pilot: the critical layer's run and the noise run both work; the other arms' settings and the terms put to the owner

**Date:** 2026-12-21  
**Why:** D117.
**Ran:** the calibration and the noise spec here, then replicate 1 of master-critical and master-noise on two pods
(about $1.50); the data `f97f89d`, `4b665c6`; the plan's §10a.

### A. Measured (not a result)
1. **The recorded calibration repeats the exploratory sweep** to the digit; the critical layer at setting 2.5 operates
   at a median loop gain of 0.992 in the starting cell.
2. **Both pilot runs work:** master-critical 0.548 (94% surviving), master-noise 0.486 (73%), on the compiled life's
   validation. The noise run falls short when shaded (0.342, 42%), the world where the master's lead came from.

### B. Put to the owner
1. **The ordered arm:** setting 0.5 (operating 0.30), or 1.0 (operating 0.54). I recommend 1.0, nearest the plan's 0.5.
2. **Beyond the critical point:** an over-driven layer (setting 6, calibrated in the four worlds first), the edge just
   past it (3.0), or none. I recommend the over-driven layer: it gives the critical setting a neighbour on each side.
3. **The other 18 runs** (two a pod, 3.5 h deadlines; about $14 expected, $17.64 worst) and the test ($1.68 worst). The
   balance is $16.31, so the whole needs a top-up of about $5, or the runs go in two halves.

**Impact:** this entry; `docs/prereg/stage13.md` §10a; `docs/data/stage13/`.

## D119 — The owner's word: the ordered layer at 1.0, an over-driven layer in place of the chaotic one, and the other runs

**Date:** 2026-12-21  
**Why:** D118 B.
1. **His answer:** "proceed with your recommendations".
2. **How I read it:** the ordered arm at setting 1.0; the third layered arm over-driven at setting 6.0, renamed
   `master-overdriven`, calibrated in the four worlds before its runs; the other 18 runs and then the test, in two halves
   since the balance ($16.27) does not cover the whole at its worst ($17.64 and $1.68) and there was no top-up. The
   plan's §10b holds the details.

**Impact:** this entry; `docs/prereg/stage13.md` §10b; `protocell/keeper.py`, `experiments/stage13.py`, the tests.

## D120 — Stage 13: a critical layer between the swimmers and the master does not help, and matched noise does no better; in the one champion that relies on its critical layer, noise gives back two-thirds of it

**Date:** 2026-12-21  
**Why:** D117, D118, D119.
**Ran:** twenty runs and the test (about $16.60 in all); the outcome in `docs/prereg/stage13.md` §11.

### A. Measured
1. **Medians in the trained worlds:** no layer 0.526, ordered 0.509, critical 0.503, over-driven 0.523, matched noise
   0.490.
2. **C1 fails** (critical against no layer −0.023 [−0.039, −0.006]; level with ordered; below over-driven by 0.019).
   **C2 fails** (noise against no layer −0.037; against critical −0.014).
3. **The layers operated at their calibrated gains** in the champions' lives (0.54, 0.99, 0.21).
4. **One of five critical champions relies on its layer;** with matched noise in its place it keeps 0.64 of the layer's
   worth.
5. **Three arms' medians trade the shaded world for flicker** (−0.22 shaded, +0.12 to +0.13 under flicker).
6. **In the held-back worlds** noise is level with no layer and above the critical layer (+0.025).
7. **Predictions:** 3 and 4 hold; 1, 2 and 5 fail; 6 has nothing to read.

### B. Reading
1. **The owner's hypothesis is not supported here:** criticality between the swimmers and the master does not help
   this cell, and noise in its place does no better.
2. **Its mechanism shows in one cell:** the one critical champion that uses its layer gets most of the layer's worth
   from noise of the same mean, spread and timescale.
3. **A disclosure.** The over-driven layer's calibration file was written under the name `shaded`, because
   `calibrate_part`'s loop over the worlds reused the variable that held the file's name. It was renamed by hand with its
   contents unchanged, and the bug was fixed and tested before that arm's runs (`3c68828`).

### C. Put to the owner
1. Whether to merge `stage12` (stages 12 and 13) into `main`, and write chapter 3 up to here.
2. What next. Options: look inside critical champion 13024, the one cell that uses its layer; put the noise directly
   into the cell (in the swimmers' beats, where stage 12 found noise helps weak cells) rather than in the layer's
   place; or hold.

**Impact:** this entry; `docs/prereg/stage13.md` §11; `docs/data/stage13/`.

## D121 — The owner's word: stages 12 and 13 merged; two looks before a supervisor over frozen cells

**Date:** 2026-12-21  
**Why:** D120 C.
1. **What was put to him:** after stage 13 he asked for ideas from his Geometric AI research, where small readers
   and exact parts are attached to a frozen network, and a small supervisor chooses among frozen specialists. Put to
   him: a supervisor over frozen champions here, with two looks first; and a look at the records already made (not a
   result): over all 80 champions, the best cell for each world, picked on starts 51 to 100 and scored on 101 to 150,
   averages 0.586 over the four trained worlds, against 0.567 for the best single cell and 0.591 for the bars.
2. **His answer:** "Two free looks, it's ok for this to be public, merge".
3. **How I read it:**
   - **Merge:** `stage12` (stages 12 and 13) fast-forwarded into `main`, with the chapter 3 write-up and the README
     brought up to date.
   - **Two free looks, as stage 14,** planned with predictions before they run, here and free: where a signal can act
     in a swimmer, and what can be read from a cell's states (`docs/prereg/stage14.md`).
   - **Public:** this record may say where the two methods come from. No result or design of that programme is copied
     here; it stays under its own hold.

**Impact:** this entry; `main`; `docs/chapter3.md`, `README.md`.

## D122 — Stage 14's two looks: the place where a second system acts in every world is the sign of what the swimmer senses, which no wiring of chapter 2 could reach; with it and the exact body rule, an untouched generalist matches the best evolved cell

**Date:** 2026-12-22  
**Why:** D121 (the owner's "Two free looks").
**Ran:** `experiments/stage14_looks.py` here: the sockets and the readers at `104302f` (the data `5781cd9`), then a
follow-up registered before it ran, at `b7678b6` (the data `095b058`). The tables are in `docs/prereg/stage14.md` §7 and
§8a. The unit waited six hours behind another job on this machine; nothing was lost.

### A. Measured
1. **The sockets** (the exact body rule's decision written into the untouched generalist, 54 candidates at five sites,
   32 reporting starts): only the senses act in all four worlds. Reversing the sign of what the wall takes in, while
   the rule says "go dim", closes 0.97, 0.85, 0.95 and 1.00 of the gap from the untouched swimmer to the bar. The core's
   wire and a constant at the wall act at home, under flicker and under the spot, and not when shaded; a single core
   neuron and most writes act under the spot; the beats act under the spot and when shaded only.
2. **On the whole test** (100 starts): the written generalist scores 0.561, and the best generalist written the same
   way 0.568. Untouched they score 0.179 and 0.165; the bars 0.591; chapter 2's best cell 0.567, its median master 0.526,
   grown's median 0.507. Both do the bar's job at home, under the spot and when shaded, and fall short under flicker
   (0.83 and 0.89 of the gap).
3. **The readers:** shaded or not is read 98% to 99.5% right from anything, even one moment's lopsidedness of the light
   across the wall. The world of four is read about four times in five with ten minutes of memory, from plain summaries
   of the light as well as from the cell's states. A third of the variance of the light's level is in the generalist's
   core at one moment, three-quarters with ten minutes.
4. **Predictions:** of fourteen, 7 hold (3, 6, 7, 8, 11, 12, 14) and 7 fail (1, 2, 4, 5, 9, 10, 13).

### B. Reading
1. **Chapter 2's wirings were compared without the place that matters.** The keeper could add to the core, add to the
   wall or mix in another swimmer's beats. It could not change the sign or the size of what the swimmer senses, and that
   is the one place where a "go dim" signal works in every world, with one number.
2. **So chapter 2's verdict on the thesis rests on wirings that all lacked the same thing.** Grown together against
   bolted on, and both against a master, have not been compared with the second system able to reach the senses.
3. **The hand-written cell is a new bar from below:** an untouched swimmer, an exact rule and one multiplier reach the
   best evolved cell. Evolution spent its searches finding ways round a missing socket.
4. **My reading of D103 was too broad.** I took "onto the beats works" to mean the beats are where any signal acts; they
   are not. The master's mix works because it brings in another swimmer's beats.

### C. Put to the owner
1. **(Recommended) Give the second system the senses, and ask chapter 2's question again:** a wiring in which the
   keeper's output multiplies what the swimmer senses, from +1 through 0 to −1. First bolted onto the untouched
   generalist (only the keeper is searched, 32 numbers), against the hand-written rule here; then grown together against
   bolted on, as the thesis asks. A plan with predictions first; pods on his word.
2. The supervisor over frozen cells (D121), now with this socket and the plain summaries as its inputs. Less pressing:
   one swimmer with the right socket already matches the best cell.
3. A look at flicker, the one world where the written cell and every evolved cell fall short.
4. Merging `stage14` into `main`.

**Impact:** this entry; `docs/prereg/stage14.md` §7, §8, §8a; `docs/data/stage14/`; `experiments/stage14_looks.py`; the
tests.

## D123 — The owner's word: stage 14 merged; the second system is given the senses, and chapter 2's question asked again

**Date:** 2026-12-22  
**Why:** D122 C.
1. **What was put to him:** (1) a wiring in which the keeper's output multiplies what the swimmer senses, first bolted
   onto the untouched generalist, then grown together against bolted on, with a plan and predictions first and the pods
   on his word; (2) whether to merge `stage14`.
2. **His answer:** "Agree, proceed".
3. **How I read it:** both. `stage14` fast-forwarded into `main`. Stage 15 is planned and built here, free
   (`docs/prereg/stage15.md`); nothing launches until he has seen its terms.

**Impact:** this entry; `main`; `docs/prereg/stage15.md`.

## D124 — Stage 15 built; the owner's word for the pods

**Date:** 2026-12-22  
**Why:** D123; `docs/prereg/stage15.md` §9.

### A. What was built, here and free
1. **The cell:** the two wirings (`valve-bolted`, `valve-grown`) in `protocell/keeper.py`; the valve in the reference
   (`protocell/sim.py`) and in the compiled life (`tools/make_fast2.py`, which writes `protocell/fast2.py`).
2. **The runner** (`experiments/stage15.py`) and **the test** (`experiments/stage15_test.py`), as stage 13's.
3. **Checks that passed:**
   - the compiled life equals the reference bit for bit for both wirings, and a silent keeper leaves the seeker's life
     unchanged (59 passed, 1 skipped on the engine's and the keeper's test files after the change);
   - each arm's starting cell lives the reference generalist's life under both harms;
   - the write the test lives in the held-back worlds is the one stage 14's follow-up lived, life for life;
   - both arms and the whole test run end to end at the smoke test's sizes (5 new tests).
4. **Not yet in at the launch:** the full suite. It was started under the governor and is slow here, since the governor
   pauses it whenever the CPU reads 95 °C. Its result is recorded when it is in. A pod runs the engine's, the keeper's,
   the search's and this stage's tests itself before any run.
5. **One reading made exact:** the held-back side is read at the median champions the trained worlds name (plan §5);
   its own ranking is kept beside.

### B. The owner's word
1. **What I had told him:** the build was done bar the full suite, nothing had launched, and the terms would follow.
2. **His answer:** "Continue, train on pod".
3. **How I read it:** the searches go on pods now, on the plan's terms (§9), without waiting for the local suite.
   - The pilot: one cpu5c 16-vCPU pod at $0.56/h, a 1.5 h deadline, worst $0.84.
   - The other eight runs, only if both pilot runs meet the pilot's rule: four such pods, two runs each, 1.5 h
     deadlines, worst $3.36.
   - The test's pod (a 2 h deadline, worst $1.12) I take as covered too, since the runs cannot be read without it. He
     is told so in the same message and can stop it.

**Impact:** this entry; `docs/prereg/stage15.md` §10; the build's files and tests.

## D125 — Stage 15's pilot: both arms work; a slow staging, amendment A1, and the other eight runs launched

**Date:** 2026-12-22  
**Why:** D124; `docs/prereg/stage15.md` §9, §11.

### A. What happened
1. **No machine was free for 35 minutes** (seven tries, nothing spent). The pod came up at 09:09 UTC.
2. **Staging took 38 of the pod's 90 minutes.** The code bundle (323 MB) took 31 minutes to upload from this box. The
   link measured 5.7 MB a second afterwards; the cause is not known. The job started at 09:47.
3. **valve-bolted 15011 finished** in 31 minutes. **valve-grown 15021** started at 10:18 and was cut by the pod's
   deadline at 10:39, at generation 265 of 400.
4. **Cost:** $0.85, the stated worst (the balance went from $51.80 to $50.96).

### B. What was changed
1. **Staging** now has the pod take the code straight from the public origin when it holds the commit (16 seconds on
   this pod), with the bundle as the fallback, and refuses a pod whose code is not the commit.
2. **Amendment A1 and its note** (plan §11), written and committed before the cut run was read: the pilot's rule is
   read on the cut run's champion as it stood, and the run is carried on from its checkpoint before the test, on the
   test's pod. No pod's terms change.
3. **The pilot's reading** takes a cut run from its checkpoint, tested against the finished files; **the test's
   module** can carry a run on, tested to give the run straight through bit for bit.
4. **The full local suite,** on the build's commit: 416 passed, 2 skipped. The commits since changed the staging
   scripts, the pilot's reading and the carry-on; their own tests pass.

### C. The pilot's reading (its data committed first)
These are the searches' own validation starts, not the test; nothing is concluded from them beyond the rule.

| run | generations | champion from | validation fitness | surviving | home | flicker | spot | shaded | the rule |
|---|---|---|---|---|---|---|---|---|---|
| valve-bolted 15011 | 400 | 370 | 0.572 | 96% | 0.607 (100%) | 0.504 (83%) | 0.549 (100%) | 0.627 (100%) | met |
| valve-grown 15021 | 265, cut | 210 | 0.575 | 96% | 0.602 (100%) | 0.537 (83%) | 0.533 (100%) | 0.628 (100%) | met, as it stood |

### D. What follows
1. **The other eight runs launch** on the plan's terms: four pods, two runs each, 1.5 h deadlines, worst $3.36. A run
   took 31 minutes on this host, so two runs and the staging leave about 20 minutes of a pod's deadline.
2. **Then the test's pod** carries valve-grown 15021 on from generation 265 and runs the test (2 h deadline, worst
   $1.12). The pilot's rule is read again on that run's final champion and reported either way.

**Impact:** this entry; `docs/prereg/stage15.md` §11; `docs/data/stage15/run/`; `cloud/stage_pod.sh`,
`cloud/setup_pod.sh`; `experiments/stage15.py`, `experiments/stage15_test.py` and their tests.

## D126 — The other eight runs: an overspend, its causes and fixes; the owner's word for the last pod

**Date:** 2026-12-22  
**Why:** D125 D; `docs/prereg/stage15.md` §9, §12.

### A. What happened
1. **The terms were four pods, two runs each, 1.5 h deadlines, worst $3.36** (D124). **The launch cost $4.80** (the
   balance went from $50.96 to $46.16): $1.44 over. The stage so far has cost $5.64, against the $5.32 stated for the
   whole stage with its test, which has not run.
2. **Where it went** (minutes from the launch logs; the total is the balance's):

   | pod | what it did | minutes | about |
   |---|---|---|---|
   | slot 1, first try | a slow host, held | 44 | $0.41 |
   | slot 3, second try | a slow host, held | 35 | $0.33 |
   | slot 2, ninth try | a slow host, held | 2 | $0.02 |
   | slot 4, first try | its setup never finished | 46 | $0.43 |
   | slot 3, third try | its setup never finished | 63 | $0.59 |
   | slot 1 | valve-bolted 15012 and 15013 | 63 | $0.59 |
   | slot 2 | valve-bolted 15014 and 15015 | 78 | $0.73 |
   | slot 4 | 49 minutes of setup, valve-grown 15024, then 15025 cut | 90 | $0.84 |
   | slot 3 | 35 minutes of setup, valve-grown 15022, then 15023 cut | 90 | $0.84 |

3. **Causes.**
   - **Holds:** the launch loop kept a slow host until every pod had passed the speed gate. Other slots found no
     machine free for 40 minutes, so the holds lasted that long.
   - **Setups without a limit:** staging was tried five times with no time limit. Each try hung for 12 to 29 minutes
     and failed (SSH timeouts; "no public SSH endpoint yet"). Two pods never ran anything; two ran late.
   - **A setup that said nothing:** my change to `cloud/stage_pod.sh` earlier the same day printed the setup's lines
     only at its end, so a failed setup did not say how far it got. As far as I can tell this hid the failures and did
     not cause them.
   - **The failures' own cause is not known.** This box was on wifi at 47% signal; two pods of the same launch staged
     in three and five minutes in between.
   - **The worst cost I gave the owner counted one pod a slot** and left out retries and holds. That was my error.
4. **After the stated worst was passed I let the three staged pods run to their own deadlines** (about $0.82 more),
   since stopping them would have thrown away setups already paid for, and told the owner so.

### B. The runs (their data committed before any of it is read)
- **Finished:** valve-bolted 15011 to 15015; valve-grown 15022 and 15024.
- **Cut by a deadline, their checkpoints kept:** valve-grown 15021 (generation 265), 15023 (378), 15025 (226).

### C. What was fixed
1. **A pod's launch is bounded** (`cloud/launch_stage8b.sh`, `cloud/stage_pod.sh`): everything from the launch to the
   job's start must fit in 20 minutes, staging is tried at most twice, the setup has a time limit and shows its lines as
   they come. A pod that cannot be staged is terminated. Tried against a stand-in for the pod tool in four cases: a
   setup that works, one that dies part-way, a wrong commit, one that hangs.
2. **The last pod's launch is capped as a whole** (its launcher, outside the repository): at most two pods get past the
   speed gate, a slow host is terminated at once and none is held, and four slow hosts end the loop.

### D. The owner's word
1. **What was put to him:** the overspend and its causes as above, and the last pod's terms: one cpu5c 16-vCPU pod at
   $0.56/h with a 3 h deadline, worst $1.68, the whole launch capped at $2.10. It carries the cut runs on and then
   runs the test. I gave the launch's cost as "about $4.68" while two pods were still running; it came to $4.80.
2. **His answer:** "Agree, go".
3. **Amendment A2** (plan §12) records the carry-on of the three cut runs and the new terms.

**Impact:** this entry; `docs/prereg/stage15.md` §12; `docs/data/stage15/run/`; `cloud/launch_stage8b.sh`,
`cloud/stage_pod.sh`.

## D127 — The last pod's launch failed at its setup, inside its cap

**Date:** 2026-12-22  
**Why:** D126 D.

1. **What happened.**
   - 13:37 UTC: a slow host (13.8 s on the speed gate, against 0.6 s allowed), terminated at once.
   - 13:44 and 14:05: two pods passed the speed gate and could not be set up within 20 minutes, in two tries each. The
     launcher terminated both.
   - Two pods started was the launch's cap, so the loop stopped at 14:27. No run was carried on and the test did not
     run.
2. **Cost:** $0.39 (the balance went from $46.16 to $45.77). The stage so far: $6.03.
3. **What is known of the cause.**
   - The setups printed none of their summary lines, so each failed before it reported its code: in the clone, in the
     install, or because the pod stopped answering. One try was pushing a bundle when its time ran out, so for that pod
     the check that the origin can serve the commit had failed.
   - This box's link measured clean straight afterwards: four reads of the origin in 1.5 s each, no packet lost.
   - The pilot's pod showed the same pattern in the morning: slow in both directions for half an hour (the upload at
     0.17 MB a second, the install five minutes), then fast (a clone at 20 MB a second).
   - So the pods' own network looks the likelier cause. It is not confirmed: the setup's own words were not kept.
4. **What was changed:** staging now keeps a full, timed log of every step and of everything the setup says
   (`~/protocell-runs/setup-<pod>.log`), tried against the stand-in.
5. **Put to the owner:** whether to start another pod. I had told him the launch would start at most two; a third is
   outside that, though inside the $2.10 he agreed.

**Impact:** this entry; `cloud/stage_pod.sh`, `cloud/setup_pod.sh`.

## D128 — The owner's word: one more pod, inside the $2.10 agreed

**Date:** 2026-12-22  
**Why:** D127.
1. **What was put to him:** (1, recommended) one more pod now, inside the $2.10 agreed ($0.39 used; one full pod at
   worst $1.68), the launcher set to start one pod only and to stop if its setup fails; (2) wait and try later on the
   same terms; (3) run it on this box, free, in about a day and a half.
2. **His answer:** "Agree, proceed".
3. **How I read it:** the first. One pod past the speed gate and at most two slow hosts; then the loop stops whatever
   happened.

**Impact:** this entry.

## D129 — The further pod failed too; the cause found and removed

**Date:** 2026-12-22  
**Why:** D128.

1. **What happened.** No machine was free at 15:18 UTC. One came up at 15:23 and passed the speed gate. Its setup failed
   twice inside the 20 minutes and the launcher terminated it at 15:43. One pod was the cap, so the loop stopped.
   **Cost:** $0.17 (the balance went from $45.77 to $45.60). Nothing ran. The stage so far: $6.20; the last pod's
   launch so far: $0.56 of the $2.10 agreed.
2. **The cause, from the new log** (`~/protocell-runs/setup-xo0ohvb239umsa.log`): the pod's clone of the repository
   from the origin. It ran for eight minutes and was cut off ("RPC failed; curl 92 HTTP/2 stream 5 was not closed
   cleanly"; "early EOF"); the second try was still cloning when the time ran out. The repository is some 320 MB, nearly
   all of it earlier stages' results, with or without its history.
3. **What I had wrong.** I had put the day's failed setups down first to this box's link and then to the pods' network
   in general. The log shows one step: a large download on the pod. Why a pod's link to the origin is that slow today
   is still not known; the same clone took 16 seconds on the pilot's pod in the morning.
4. **What was changed.** A pod can now be given only the tip commit's files that a patterns file names
   (`cloud/sparse-stage15.txt`: the code, stage 15's runs, the reference generalist and two other files): 4.4 MB and
   287 files in place of some 320 MB, fetched over HTTP/1.1 with three tries. The checkout is clean to git and names
   the same commit, so a run's manifest still names a commit that holds its code.
5. **How it was checked, here and free.**
   - The pod's six test files pass in such a checkout (71 passed, 1 skipped).
   - The carry-on and the whole test run in it at the smoke test's sizes and leave it clean.
   - The setup's own block, run here against the origin: 2 seconds, the right commit, clean; with a branch that is not
     there it fails after its three tries.
   - The staging script's path against the stand-in for the pod tool.
6. **Put to the owner:** another pod. I had said I would stop if the setup failed again.

**Impact:** this entry; `cloud/setup_pod.sh`, `cloud/stage_pod.sh`, `cloud/sparse-stage15.txt`.

## D130 — The owner's word: one more pod with a 2.5 h deadline, inside the $2.10 agreed

**Date:** 2026-12-22  
**Why:** D129.
1. **What was put to him:** the cause and the fix (D129), and one more pod with a 2.5 h deadline in place of 3 h (worst
   $1.40), so that the last pod's launch stays inside the $2.10 agreed ($0.56 used, $1.96 in all). The launcher starts
   one pod only; if its setup fails I stop again.
2. **His answer:** "OK go".

**Impact:** this entry.

## D131 — No machine free for eleven hours; the owner's word: either of two sizes

**Date:** 2026-12-23  
**Why:** D130.
1. **What happened.** From 22:07 UTC on 2026-12-22 to 09:23 on 2026-12-23 every try (135 of them, five minutes apart)
   found no cpu5c 16-vCPU machine free. Nothing was spent and no pod started. The last pod's launch has used $0.56 of
   the $2.10 agreed.
2. **What was put to him:** (1, recommended) try two sizes each round and take whichever is free first: cpu5c 16 vCPU
   at $0.56/h with a 2.5 h deadline (worst $1.40, as D130), or cpu5c 8 vCPU at $0.28/h with a 5 h deadline (worst
   $1.40); (2) keep waiting for the 16-vCPU pod only. One pod is started either way, and a failed setup stops the loop.
3. **His answer:** "1".
4. **What the smaller pod changes:** eight workers in place of sixteen, so the same work in about twice the time. The
   searches and the test are the same jobs with the same seeds.

**Impact:** this entry.

## D132 — Stage 15's result: the second system given the senses

**Date:** 2026-12-23  
**Why:** D123; `docs/prereg/stage15.md` §13.

### A. What happened
1. **The last pod ran** (D131): a 16-vCPU machine came free at 12:09 UTC. Its setup took four and a half minutes with
   the small checkout (D129). It carried valve-grown 15021, 15023 and 15025 on to generation 400 and ran the test in 18
   minutes. Cost $0.48.
2. **The stage's cost: $6.68,** against the $5.32 first stated (the pilot $0.85, the other eight runs $4.80, the last
   pod's three launches $1.04 of the $2.10 agreed).
3. **The data was committed before it was read.** The pilot's rule, read again on valve-grown 15021's final champion,
   is met.

### B. What the test says (plan §13 has the tables)
1. **The search finds and uses the place.** Bolted onto the untouched generalist, a keeper of 32 numbers with a valve on
   the senses gives 0.575 to 0.593 on the test in all five runs, against 0.502 for chapter 2's bolted median: +0.086
   [+0.067, +0.107] at the medians (V1 holds).
2. **It does better than the rule I wrote by hand** (0.561): +0.027 [+0.020, +0.034] (V2 holds; my prediction that it
   would land within 0.02 fails).
3. **Both arms' medians beat chapter 2's best cell** (0.567) by 0.022, and sit at the mean of the body rule's bars
   (0.589 against 0.591): above the bar at home, under the spot and when shaded, and short of it under flicker.
4. **Two of the ten champions do the bar's job in all four trained worlds,** one in each arm. No cell of chapter 2
   did.
5. **Grown together is level with bolted on** (T2 fails): +0.001 [−0.006, +0.008], and +0.008 [−0.000, +0.017] in the
   held-back worlds.
6. **Four of the five grown runs left the swimmer as it was** and built the keeper; the fifth never used the valve,
   changed its swimmer instead and scores 0.359. No bolted run failed.
7. **The held-back worlds agree:** the valve's cells are above chapter 2's and above the hand-written rule there too,
   and none does the bar's job in all five.
8. **How the valve is used:** in grades. It is below 1 for about a third of the day and reversed for 8% to 10%. Shut
   out, or with the keeper told a fixed state, each cell falls back to the untouched generalist's 0.18.
9. **Predictions:** five hold (1, 3, 4, 5, 6) and two fail (2, 7).

### C. Reading (mine)
1. **Chapter 2's missing piece was the place, not the manner of growing.** With one multiplier on the senses, the
   smallest and most separate arrangement (a finished swimmer, a 32-number keeper, nothing else crossing) gives the
   best cells of the project.
2. **The thesis's question has the same answer as before.** Grown together does not beat bolted on. Here it is less
   sure as well: left free, the search mostly rebuilt "bolted on" by itself, and once went wrong.
3. **The search used the valve more finely than I did.** My rule only reverses the senses; the evolved keepers mostly
   dim them and seldom reverse them.
4. **Flicker is still the one trained world short of the bar,** for the hand-written cell and for every evolved one.

### D. Put to the owner
1. Merging `stage15` into `main`.
2. What next: (a) a look at flicker, the world every cell falls short in; (b) a master, or chapter 2's other wirings,
   given this socket; (c) why valve-grown 15024 went the other way; (d) bringing the site's pages up to date (they stop
   at stage 11).

**Correction, the same day:** the balance settled at $44.36 after this entry was written. The last pod cost $0.50, not
$0.48; the last pod's three launches $1.06, not $1.04; the stage $6.71, not $6.68.

**Impact:** this entry; `docs/prereg/stage15.md` §13; `docs/data/stage15/`; `docs/chapter3.md`; the README's status.

## D133 — The owner's word: stage 15 merged; next, a look at flicker

**Date:** 2026-12-23  
**Why:** D132 D.
1. **What was put to him:** (1) merging `stage15` into `main`; (2) what next, with a look at flicker recommended first.
   Beside it, that a demo page made for him could go on the site, whose Protocell pages stop at stage 11.
2. **His answer:** "1 then 2".
3. **How I read it:** `stage15` fast-forwarded into `main` (`89d35a1`), then the look at flicker as stage 16: free, on
   this machine, no search and no pods. The site waits for his word; nothing is published there.
4. **The demo.** At his ask ("Can you give me an html that demos this") a page was made that runs the cells live in the
   browser, on a copy of the compiled life. It is outside the repository. The copy went through stage 15's whole test
   on its starts and luck (13 cells, 5,200 lives): within 0.011 of the record for every cell, within 0.005 for 11 of 13.
5. **Two things were seen while making it, and are not on record yet.** Stage 16 puts them there, made with the
   project's own code (its plan, part D):
   - where each keeper's valve settles for every state of the body: nine of ten leave it open until the damage is high,
     then ease it shut, soonest when the reserve is full;
   - when shaded, chapter 2's bolted 10123 and valve-grown 15024 burn in lives that start in the morning and live in
     those that start later.

**Impact:** this entry; `main`; `docs/prereg/stage16.md`.

## D134 — The owner's word: a second lifeform, that lives by catching the first

**Date:** 2026-12-23  
**Why:** the owner's idea, given while stage 16's look at flicker was running.
1. **His words:** "I'd like to introduce a second lifeform, the current model gets its energy from light, I want the
   second one to get its energy from catching the first lifeform".
2. **How I read it:** chapter 4. Until now every cell has lived alone in its pool. Now cells share one: light-eaters,
   and a hunter whose only food is them.
3. **The proposal: the same cell, fed by the other.** The hunter has the first lifeform's body and its finished
   swimmer. Its wall reads the light-eaters' scent as the first's reads the light. The two differ in what feeds them.
4. **A sketch was made before the plan,** outside the repository, on the demo's copy of the compiled life (D133): stage
   15's champion 15012 as the light-eater, the generalist 8219 as the hunter, at home, a few pools of two days each. It
   is no result, and the plan says what it showed. In short:
   - told the scent, the hunter catches 97 a day from ten light-eaters on touch alone; told nothing, none;
   - a tenth of what the eaten one held is enough for it to live;
   - if the light-eaters can smell it and flee, early enough, it starves.
5. **The order I propose:** a free look here first (stage 17: is hunting a living, and can the light-eaters get away);
   then searches on his word and exact terms: each side evolved against the other's finished part, then the two grown
   together against meeting as finished parts, which is the thesis one level up. After that a pool in which both divide
   and die and the numbers set themselves.
6. **Stage 16's look goes on.** Its outcome will be D135.

**Impact:** this entry; `docs/prereg/stage17.md`.

## D135 — The owner's word: the hunter stays the same cell; both looks moved onto a pod

**Date:** 2026-12-23  
**Why:** D134; the two looks were running here one after the other, at half speed beside another session's work.
1. **On the hunter** (I had asked whether it should be the same cell as its prey or something else, and recommended the
   same): "Let's keep it the same cell for now, continue as suggested".
2. **On the looks** I had offered one pod that would finish both in about two hours, for at most $1.40, and recommended
   letting them run here for nothing. His answer: "Move it onto a pod".
3. **How the $1.40 is kept, for the whole launch:** one cpu5c 16-vCPU pod at $0.56/h with a 2 h deadline ($1.12). At most
   two pods get past the speed gate, and the first of them only by failing its setup, which is bounded to 20 minutes
   (about $0.23 with its ending). Three slow hosts end the loop; each is terminated at once.
4. **One run is the record: the pod's.** Stage 16's look goes on here as a fallback and is stopped when the pod's job has
   started. Nothing of either has been read; the local run has written nothing.
5. **What changed for it:** both looks' work is cut into smaller jobs, so that sixteen workers have something to do, and
   `experiments/looks_pod.py` runs the two side by side through one pool of processes. A life, and a shared pool, is the
   same bits alone or in any batch, and a test holds the rows to those each look makes by itself. The plans, the lives,
   the readings and the predictions are untouched.
6. **A correction to D134:** it said stage 16's outcome would be D135. This entry took the number.

**Impact:** this entry; `docs/prereg/stage16.md` §10, `docs/prereg/stage17.md` §11; `experiments/looks_pod.py`;
`experiments/stage16_look.py`, `experiments/stage17_look.py` (the cutting); `cloud/sparse-looks.txt`.

## D136 — The owner's word: the looks' pod may be either of two sizes

**Date:** 2026-12-23  
**Why:** D135's launcher asked for a 16-vCPU machine twelve times in an hour (15:25 to 16:21 UTC) and found none free.
Nothing was spent.
1. **His word.** I had offered to let the launcher take an 8-vCPU machine as well, whichever comes free first, still
   within D135's $1.40. His answer: "Go for the faster option".
2. **The terms:** a cpu5c pod of 16 vCPU at $0.56/h with a 2 h deadline, or of 8 vCPU at $0.28/h with a 4 h deadline.
   Either costs at most $1.12. The whole launch stays within $1.40, now by a ledger: every pod that was up is charged from
   the start of its launch to a minute after its end, and the next one's deadline is cut to what is left. D135's other
   limits stand.
3. **Is four hours enough on the smaller one?** The two looks need five to six hours of one core here: the hunter look 3.0
   to 4.0 (each kind of job timed over 3,000 ticks, no outcome printed or kept), the flicker look about two (from the free
   run). A healthy pod's core has matched one of ours. At half a core for each vCPU, eight need about an hour and a half.
   A look cut by a deadline keeps the parts it has finished, and the rest would run here.
4. **If the free run here finishes the flicker look before a pod's job has started,** that run is the flicker look's
   record, and a pod is asked for the hunter look alone.
5. **Scores seen too early.** Checking how far the free run had got, I saw the mean scores its log prints for finished
   jobs: the four skies, and most of the choosing at home, under flicker and in the spot world. D135 said that nothing
   had been read, and that no longer holds. The plan, its predictions and the code were committed and pushed before it,
   and none of them changes now.

**Impact:** this entry. The launcher is outside the repository, as the others that start pods on his word are.

## D137 — Stage 16's look at flicker, read: the clouds act through the senses, and my mends took away the night

**Date:** 2026-12-23  
**Why:** the look planned in `docs/prereg/stage16.md` ran on the pod of D136 beside stage 17's. Its data was committed unread
(`68ee022`). The outcome in full: its §11.
1. **The loss is the senses'.** Against a clear sky the nine champions lose 0.065 to the clouds. With the clouds on the
   senses only they lose 0.135, on the body only 0.005. The journey to the light takes 1.74 times as long, and all of that is
   the senses'.
2. **The clouds also shield.** On the senses alone they burn 28% of the lives; in the world as it is the same clouds shade
   the body, and 3% burn.
3. **No mend worked, and half of the test was not fair.** I had taken the wall-wide reading for a change. In the dark it is a
   steady −0.38, and the cell rests by it, so my limits below that took away the night. With the night left alone the same
   limits cost nothing at home. What a cloud's sudden jump costs, and whether taking it out mends the sense, is still open.
4. **Predictions:** four of eight hold, and one of the four is empty (the bar's flicker settings burn it under a clear sky,
   so its "loss" compares nothing).
5. **Next for flicker:** a second, free look, here, at mends that leave the dark alone (an amendment, A1, with its own
   predictions before it is built).

**Impact:** this entry; `docs/prereg/stage16.md` §11; `docs/data/stage16/summary.json`; `docs/chapter3.md` §8.

## D138 — Stage 17's look at a second lifeform, read: hunting is a living, and the light-eaters can get away

**Date:** 2026-12-23  
**Why:** the look planned in `docs/prereg/stage17.md`, on the same pod. The outcome in full: its §12.
1. **Hunting is a living, with a nose.** The same cell, smelling the light-eaters instead of sensing the light, lives out
   88% of its lives at home, 84% under flicker, 92% when shaded and 50% under the circling spot. Told nothing, or lying
   still, it never does.
2. **The light-eaters as they are stand no chance:** 97% to 100% of those a pool begins with are eaten.
3. **They can get away,** in all four worlds, if they turn from the hunter's scent when it is within 400 R and stop attending
   to the light meanwhile: the catches fall to 5% to 9% and their score rises from 0.092 to 0.362 (0.593 with no hunter).
   The hunter then starves every time.
4. **Where the alarm enters decides again, more narrowly than I thought.** The same scent on top of the light works at home
   only: the light wins. So a light-eater needs both of the forager's valves at once.
5. **Predictions:** three of eight hold.
6. **What follows, as agreed in D135:** stage 18, each side evolved against the other's finished part, light-eaters first.
   Its plan, with predictions and exact terms, goes to the owner before any pod.
7. **The pod's cost:** up from 16:36 to 17:56 UTC at $0.28/h, about $0.37 of the $1.40 agreed (D135, D136). Nothing was
   spent on failed starts.

**Impact:** this entry; `docs/prereg/stage17.md` §12; `docs/data/stage17/summary.json`; `docs/chapter4.md`.

## D139 — The owner's word: stage 18's pilot

**Date:** 2026-12-23  
**Why:** `docs/prereg/stage18.md` was put to the owner as a draft: what it asks, its main predictions, and the pilot's terms.
1. **The word:** "Yes, start". The plan's Part I stands as written: the arms, the criteria and the ten predictions.
2. **The terms:** run 1 of each light-eaters' arm (`eaters-bolted` 18011, `eaters-grown` 18021), a pod each, on whichever
   cpu5c size is free first: 16 vCPU at $0.56/h with a 3.5 h deadline, or 8 vCPU at $0.28/h with a 7 h deadline. At most
   $1.96 a pod. **The whole launch at most $4.40,** by one ledger for both: a pod that is up is charged to its deadline, a
   failed start to a minute after its end, and the first run leaves $1.96 for the second.
3. **What was rehearsed first:** the pod's own download, tests and both runs at toy size, in a fresh sparse copy with nothing
   compiled beforehand; and the launcher's logic against a stand-in, in eight cases.
4. **After the pilot:** its rule and the length of the other eight runs are read as the plan's §4 says, and their terms and the
   test's are put to the owner. The test is built meanwhile, before any run is read.

**Impact:** this entry. The launcher is outside the repository, as the others that start pods on the owner's word are.

## D140 — Stage 16's amendment A1, read: taking out a cloud's sudden jump mends the evolved cells, in part

**Date:** 2026-12-23  
**Why:** D137, item 5: the first test of the mends also took away the night. The amendment (`docs/prereg/stage16.md` §12) ran here,
free; its data was committed unread (`e948cdd`). The outcome in full: its §13.
1. **One change to the sense mends the nine champions under flicker:** when the wall's mean light jumps from one tick to the
   next, the level it is read against jumps with it. They rise by 0.023 [+0.015, +0.032], all nine of them, and by 0.022 in the
   held-back sweep with flicker. In worlds without clouds nothing changes at all.
2. **Eight of the nine then do the bar's job in all four trained worlds.** Two did before.
3. **The rest is mostly dim light lost in the sensors' noise:** with the noise off, 0.009 is left of the 0.037. That no rule
   for the level gives back.
4. **On the written generalist, which the level was chosen on, it gains only 0.006.** By the plan's rule no family works there.
5. **Predictions:** two of six hold.
6. **What it is not:** a cell that evolved it. The change is written by hand, one number, at the sense. Whether a search given
   it would do better still needs pods and the owner's word. Stage 18's cells do not have it.

**Impact:** this entry; `docs/prereg/stage16.md` §13; `docs/data/stage16/jump/`; `docs/chapter3.md` §8; `README.md`.

## D141 — Stage 18's pilot, read: both runs find a way out, and growing together is behind

**Date:** 2026-12-23  
**Why:** the two runs of D139 are in, each complete, their data committed unread (`fefaa99`, `0a120d8`).
1. **By the plan's rule both work** (the mark is 0.194 on the validation pools; the start cell 0.068, the hand-written alarm
   0.319, no hunter 0.581):

   | | champion's validation | as it stood at 200, 250, 300, 350 | on a pod |
   |---|---|---|---|
   | bolted on, 18011 | **0.327** | 0.275, 0.289, 0.303, 0.307 | 2.40 h on 16 vCPU |
   | grown together, 18021 | **0.261** | 0.249, 0.257, 0.257, 0.257 | 3.84 h on 8 vCPU |

2. **The length rule gives 400 generations,** its longest: the bolted run was still gaining 0.020 in its last fifty. Neither
   search has settled, and the grown one's step is still twice the bolted one's.
3. **A free look at the two champions, not in the plan,** on pools 1 to 25, which the test does not use
   (`docs/data/stage18/pilot-look/`):

   | | score | caught, a day | eaten | starved | way a tick, the hunter within 100 R |
   |---|---|---|---|---|---|
   | the start cell | 0.080 | 93 | 99% | 1% | 2.2 R |
   | with the alarm | 0.350 | 5.2 | 48% | 19% | 6.1 R |
   | bolted on | 0.343 | 2.1 | 24% | 55% | 6.4 R |
   | grown together | 0.276 | 1.8 | 17% | 67% | 7.1 R |

   Both get away better than the alarm and pay for it by starving. **The grown cell did become faster than the bolted one,**
   as predicted, by about a tenth; and it gave up some of its swimming for it: alone, without harm or hunter, its swimmer
   scores 0.466 where the finished one scores 0.613.
4. **What this leaves open:** whether growing together loses here, or is only slower to learn (185 numbers against 50). One run
   an arm says neither. More runs at 400 generations would tell how sure the order is at this budget, not whether it would
   turn with more time.
5. **Put to the owner:** (1, recommended) carry both pilot runs on from their checkpoints to 800 generations first, on the
   pilot's own terms (at most $1.96 a pod, $4.40 for the launch; about $2.70 expected), and set the length of the rest by the
   plan's rule read at 800; or (2) the other eight runs at 400 as planned, about $10, at most $13.50.
6. **The pilot's cost:** about $2.47 (18:45 to 21:12 UTC at $0.56/h; 18:49 to 22:43 at $0.28/h), of the $4.40 agreed.

**Impact:** this entry; `docs/data/stage18/run/`, `docs/data/stage18/pilot-summary.json`, `docs/data/stage18/pilot-look/`.

## D142 — The owner's word: both pilot runs carried on to 800 generations

**Date:** 2026-12-24  
**Why:** D141, item 5, put two ways on. The answer: "1".
1. **What it is:** the two pilot runs go on from their checkpoints to 800 generations, to see whether growing together is losing
   or only slower to learn. `docs/prereg/stage18.md` §12 (amendment A1) says what changes, how the length of every run is then
   read, and what I expect, all written before the runs go on.
2. **The terms are the pilot's:** a pod a run, 16 vCPU for up to 3.5 h or 8 vCPU for up to 7 h, at most $1.96 a pod and $4.40
   for the whole launch, by the same ledger. About $2.70 expected.
3. **Afterwards** the length, the number of further runs and their terms are put to the owner.

**Impact:** this entry; `docs/prereg/stage18.md` §11, §12; `experiments/stage18.py`; `cloud/launch_stage8b.sh`.

## D143 — The pilot runs at 800 generations, read: growing together is not catching up

**Date:** 2026-12-24  
**Why:** D142. Both runs went on to 800 generations and are complete; their data was committed unread (`5ff164e`).
1. **The validation scores:**

   | | at 400 | 500 | 600 | 700 | at 800 | |
   |---|---|---|---|---|---|---|
   | bolted on, 18011 | 0.327 | 0.340 | 0.352 | 0.360 | **0.360** | settled |
   | grown together, 18021 | 0.261 | 0.269 | 0.276 | 0.276 | **0.293** | still gaining, slowly |

   The hand-written alarm is at 0.319 and no hunter at 0.581. **The gap is what it was:** 0.066 at 400, 0.067 at 800. Twice the
   time did not turn it. One run an arm.
2. **The length rule gives 800.** Of the four expectations in the plan's §12 three hold; the grown run did not gain more than
   the bolted one.
3. **The free look again,** on the same pools 1 to 25 (`docs/data/stage18/pilot-look/look-800.json`; at 400 in brackets):

   | | score | caught, a day | eaten | starved | way a tick, the hunter within 100 R | its swimmer alone |
   |---|---|---|---|---|---|---|
   | with the alarm | 0.350 | 5.2 | 48% | 19% | 6.1 R | 0.613 |
   | bolted on | 0.368 (0.343) | 1.8 (2.1) | 21% (24%) | 50% (55%) | 6.1 R (6.4) | 0.613 |
   | grown together | 0.316 (0.276) | 1.5 (1.8) | 16% (17%) | 68% (67%) | 6.8 R (7.1) | 0.579 (0.466) |

   The grown cell won back most of its swimming and kept most of its speed. It is caught least and starves most.
4. **A free probe for the other side:** against these two light-eaters stage 17's hunter scores 0.061, about what lying still
   earns (0.059 in stage 17), and in a first generation of either hunters' arm no hunter lives out its life; the best sample
   scores 0.070. Whether a hunter can be evolved that lives on them is open.
5. **Put to the owner:**
   - **(1, recommended) the hunters' pilot next:** one run of each hunters' arm, 400 generations, against the two light-eaters
     there are, on the terms of the light-eaters' pilot (at most $1.96 a pod and $4.40 for the launch; $1 to $3 expected). It
     would come before Part I is finished, by an amendment with its own rule and predictions. **Why first:** if no hunter can live
     on light-eaters that flee, the pool's rules may want changing, and they are the owner's; repeats made under the old rules
     would then be paid for twice.
   - **(2) the light-eaters' repeats first,** as §12 has it: four more runs of 800 generations, three an arm in all, and the test:
     about $12, at most $15.50.
6. **The cost of this step:** $3.20 (09:50 to 12:43 and 09:57 to 12:46 UTC at $0.56/h), of the $4.40 agreed; I had said about
   $2.70. The later generations were slower than I had allowed for.

**Impact:** this entry; `docs/data/stage18/run/`, `docs/data/stage18/pilot-summary.json` (the reading at 400 is
`pilot-summary-400.json`), `docs/data/stage18/pilot-look/`; `docs/prereg/stage18.md` §12.

## D144 — The owner's word: the hunters' pilot next

**Date:** 2026-12-24  
**Why:** D143, item 5, put two ways on. The answer: "1", the hunters' pilot before the light-eaters' repeats.
1. **What it is:** `docs/prereg/stage18.md` §13 (amendment A2): run 1 of each hunters' arm against the two evolved light-eaters, its
   marks and five predictions, written before it runs.
2. **One thing added to what was put to the owner:** the prey's nose for the hunter is eased in over the first 200 of the 400
   generations. The hunters' yardsticks showed why: among these light-eaters lying still earns 0.062 and hunting 0.051, so a
   search begun at the full nose would learn to lie still. The reading always meets the full nose.
3. **What it took:** one number in the pool's rules (`Rules.nose`), in the reference and both compiled kernels; at its full they
   are what they were, bit for bit.
4. **The terms are Part I's pilot's:** at most $1.96 a pod and $4.40 for the whole launch, by the same ledger. I now expect $2 to
   $3, not the $1 to $3 I had said, since hunters live longer while the prey's nose is weak.

**Impact:** this entry; `docs/prereg/stage18.md` §13; `protocell/pool.py`, `protocell/fastpool.py`, `protocell/poolsearch.py`,
`experiments/stage18.py`; `docs/data/stage18/prey.json`, `docs/data/stage18/yardsticks-hunters/`.

## D145 — The hunters' pilot, read: under these rules the light-eaters have won

**Date:** 2026-12-24  
**Why:** D144. Both runs are complete; their data was committed unread (`f6e5ad9`). The outcome in full: `docs/prereg/stage18.md` §13.
1. **No hunter evolved a living.** At the prey's full nose the bolted hunter validates at 0.071 and the grown one at 0.064; the mark
   was 0.124 and lying still earns 0.062. The bolted one learned to rest until its prey is near and to strike then, at about the
   speed its prey flees at. The grown one lies still. One of my five predictions holds. One run an arm.
2. **What stands in the way** is arithmetic: a hunter spends 1.4 to 2 of a full reserve a day, a meal brings 0.06, and it catches
   about 2 a day.
3. **By the plan** what might change in the pool's rules is put to the owner before anything is repeated. A free scan with the
   cells there are, no search (`docs/data/stage18/levers/`; today's unevolved hunter among the two evolved light-eaters):

   | rule changed | its score | its lives that last | catches a day | the light-eaters' score |
   |---|---|---|---|---|
   | none | 0.06 | 0% | 1.9 | 0.34 |
   | it keeps 0.5 of a meal, not 0.1 | 0.10 | 0% | 1.8 | 0.35 |
   | it is smelt at half strength | 0.09 | 0% | 6.5 | 0.28 |
   | it seizes prey at 5 R, not 2 | 0.07 | 0% | 6.5 | 0.29 |
   | keeps 0.5 and seizes at 5 R | **0.23** | **17%** | 5.8 | **0.30** |
   | keeps 0.5 and is smelt at half strength | 0.18 | 8% | 6.4 | 0.28 |
   | keeps 0.5 and seizes at 10 R | 0.59 | 67% | 12.1 | 0.23 |

   No one rule is enough by itself, short of an extreme.
4. **Put to the owner:**
   - **(1, recommended) change two rules and run the hunters' pilot again:** the hunter keeps **half** of what its prey held, and
     seizes it at **5 R** between centres. The tenth was my proposal and a poor one: it is what passes between whole levels of a
     food web, while one animal keeps well over half of what it eats. A cell's radius is 1 R, so 5 R is an arm of about three
     body radii, as some hunting protists have. Hunting then pays from the start (0.23 against 0.06 for lying still), so nothing
     need be eased in, and the light-eaters still have a life. The pilot's terms again: at most $1.96 a pod and $4.40 for the
     launch; $1.50 to $3 expected.
   - **(2) keep the rules:** the light-eaters have won; go back to their repeats and their test (D143: about $12, at most $15.50).
   - Any other setting of these rules is the owner's to choose; the scan can price it for nothing.
5. **If the rules change, Part I changes with them:** its light-eaters were evolved against a hunter of the old rules. They serve
   as prey now; Part I's own runs would be made anew under the new rules, in place of the repeats.
6. **The cost:** $1.27 (two pods for about an hour each, and two slow hosts given back, $0.03), of the $4.40 agreed.

**Impact:** this entry; `docs/prereg/stage18.md` §13; `docs/data/stage18/run/`, `docs/data/stage18/pilot-summary-hunters.json`,
`docs/data/stage18/pilot-look/hunters.json`, `docs/data/stage18/levers/`; `docs/chapter4.md`.

## D146 — The owner's word: two rules changed, and the hunters' pilot again

**Date:** 2026-12-24  
**Why:** D145, item 4, put two ways on. The answer: "1".
1. **The pool's second rules:** a hunter gains half of what its prey held, not a tenth, and seizes prey at 5 R, not 2. Everything
   made under the first rules stands as it is, and the second rules' runs have numbers of their own.
2. **The hunters' pilot again under them:** `docs/prereg/stage18.md` §14 (amendment A3), its marks and five predictions written before
   it runs.
3. **A correction to how D145 was reached:** the first hunters' pilot searched badly. Its first steps for the keeper were 0.3 of
   range, which takes a working hunter's skill away; found now by a probe of the first step. Under the first rules small steps
   give no living hunter either, so D145's conclusion stands, but on that and on the arithmetic of a meal more than on those two
   runs.
4. **So the search changes too:** first steps of 0.02 (bolted) and 0.01 (grown) by one rule for both; no easing in; champions
   chosen on three times as many pools; and the pilot judged on 100 pools nothing else has used, since a hunter's score swings
   widely from pool to pool.
5. **The terms are the pilots' so far:** at most $1.96 a pod and $4.40 for the whole launch. I now expect $2 to $3.50.

**Impact:** this entry; `docs/prereg/stage18.md` §14; `experiments/stage18.py`, `experiments/stage18_look.py`;
`docs/data/stage18/yardsticks-hunters-2/`, `docs/data/stage18/step-probe/`.

## D147 — The owner's word: the hunter is to have characteristics of its own

**Date:** 2026-12-24  
**Why:** while the hunters' pilot of D146 was starting, the owner wrote: "I think we need to go e the hunter different
characteristics, it's unfair to assume we can diverge at this point with identical capabilities. What can the predator
currently 'sense'?"
1. **The answer given:** its prey's scent at the sixteen points of its wall, as which side is stronger and whether it grows; in the
   evolving hunters also its own reserve, and the light as a second sense, shut at the start. Not how many prey there are, how
   far, which way they move, whether they have noticed it; not touch, nor the pool's edge. In body, costs and swimmer it is its
   prey's twin.
2. **The owner agreed** to a free look at five characteristics, and to let the pilot of D146 run on: it asks whether a twin of its
   prey can make a living, and is what a hunter of its own kind will be measured against.
3. **On speed the owner asked** for control "between levels, rather than giving it a 'fast' switch". So speed is a dial: the
   hunter's own keeper multiplies the way it makes by anything from nothing to twice, from tick to tick, and swimming costs the
   square of it, as swimming at this scale does. Its keeper is told how strong its prey's scent is, in the place of the harm a
   hunter never takes. At rest the dial stands at 1, today's hunter bit for bit.
4. **What was built** (branch `stage19`; `Rules` in `protocell/pool.py`): the dial; a sense of the water its prey stir as they swim;
   its scent's strength; its reserve, costs and width. In the reference and both compiled kernels, the exact one held to the
   reference bit for bit with all of them at work.
5. **The free look** (`experiments/stage19_traits.py`, `docs/data/stage19/traits/`): today's unevolved hunter among stage 18's two evolved
   light-eaters under the second rules, 96 pools a setting, controls set crudely by hand. A guide, not a result.

   | the hunter's own | score | its lives that last | catches a day | the light-eaters' score |
   |---|---|---|---|---|
   | nothing | 0.21 | 12% | 5.6 | 0.30 |
   | speed, always 1.5 times | 0.78 | 95% | 20.2 | 0.16 |
   | speed, always twice | 0.62 | 74% | 24.4 | 0.15 |
   | a dial: as today far off, twice when near | 0.69 | 84% | 23.5 | 0.15 |
   | a dial: half far off, as today when near | 0.28 | 22% | 6.6 | 0.29 |
   | a dial: half far off, three times when near | 0.25 | 15% | 19.2 | 0.17 |
   | a scent 0.7 as strong | 0.39 | 35% | 8.9 | 0.26 |
   | a scent 0.5 as strong | 0.54 | 58% | 18.4 | 0.20 |
   | twice the reserve, at today's costs | 0.36 | 52% | 5.8 | 0.29 |
   | twice as wide, scaled as real bodies are | 0.12 | 0% | 7.3 | 0.27 |
   | a sense of movement, simply switched on | 0.06 | 0% | 0.2 | 0.47 |

   - **Speed is worth most, and its worth has a middle:** 1.5 times beats twice, and three times is ruin. That is what a dial can find
     and a switch cannot.
   - **The sense of movement ruins today's hunter:** what its prey stir comes and goes with their every stroke, and its swimmer
     was made for a steady light. That says it needs a brain to use it, not that it is worth nothing.
   - **The rules of D146 are still needed:** at 1.5 times under the first rules no hunter lives, nor with either rule alone but for
     three lives of 48 with the bigger meal.
   - **A fifth characteristic, a swimmer of its own,** needs evolution to try. The grown arm of the pilot now running is its first test.
6. **A dead end on the way:** the dial first worked on the cilia's whole strength, which spins the body faster too. Held at twice,
   today's hunter then caught nothing: its steering is made for its own spin. The dial is now a push along the way it swims.

**Impact:** this entry; `protocell/pool.py`, `protocell/fastpool.py`, `protocell/keeper.py`, `experiments/stage19_traits.py`, their tests;
`docs/data/stage19/traits/`.

## D148 — The hunters' second pilot, read: a hunter that makes a living, in its prey's own body

**Date:** 2026-12-24  
**Why:** D146. Both runs are complete, their data and the judging pools' committed unread. The outcome in full:
`docs/prereg/stage18.md` §14.
1. **The hunter grown together makes a living:** on 100 fresh pools it scores 0.821 and 97% of its lives last. The bolted one scores
   0.290 and 25% last; the start hunter 0.220 and 12%.
2. **Growing together beats bolting on, for the first time in this project,** by 0.532 [+0.476, +0.583]. One run an arm.
3. **What did it is the swimmer alone.** With its keeper silenced the grown hunter does as well (97% last). Its swimmer became half as
   fast again, in the very body it was given. So this shows what bolting on costs when the first system itself has to change; it
   does not show two systems working as one.
4. **On the owner's point in D147,** that hunter and prey cannot be expected to part ways with identical capabilities: these two have
   the same body, senses of the same make and the same costs, and they have parted. It took a brain free to change, and the rules
   of D146. What the hunter needed of its own was its swimmer, the fifth characteristic of D147's list.
5. **The light-eaters now fare badly:** 0.162, 92% of them eaten.
6. **Predictions:** three of five hold.
7. **What follows,** by the plan: the light-eaters' turn, evolved anew under the second rules, in place of Part I's repeats. Put to the
   owner:
   - **(1, recommended) the light-eaters' turn now,** against this hunter: a run of each arm, 400 generations, each going on from the
     light-eater it has; the pilots' terms (at most $1.96 a pod and $4.40 for the launch; $1.50 to $3 expected).
   - **(2) the hunter's new characteristics first** (D147: the dial, and the sense of movement in the light's place), going on from this
     hunter; the same terms. Against the prey there are it has little left to gain, so what they are worth would hardly show.
8. **The cost:** $2.90 (two pods, 2.4 and 2.8 hours, and two slow hosts given back), of the $4.40 agreed.

**Impact:** this entry; `docs/prereg/stage18.md` §14; `docs/data/stage18/run/`, `docs/data/stage18/pilot-look/`,
`docs/data/stage18/pilot-summary-hunters-2.json`; `docs/chapter4.md`.

## D149 — The owner's word: the light-eaters' turn

**Date:** 2026-12-24  
**Why:** D148, item 7, put two ways on. The answer: "1", the light-eaters' turn against the hunter that makes a living; the hunter's own
characteristics (D147) wait for its next turn.
1. **What it is:** `docs/prereg/stage18.md` §15 (amendment A4), its marks and five predictions written before it runs: run 11 of each
   light-eaters' arm under the second rules, 400 generations.
2. **One change from what D148 put to the owner:** both arms go on from the same light-eater, 18011, and not each from its own, so that
   they differ only in whether the swimmer may change.
3. **The terms are the pilots' so far:** at most $1.96 a pod and $4.40 for the whole launch; $1.50 to $3 expected.

**Impact:** this entry; `docs/prereg/stage18.md` §15; `experiments/stage18.py`, `experiments/stage18_look.py`; `docs/data/stage18/predator.json`,
`docs/data/stage18/step-probe/`, `docs/data/stage18/yardsticks-2/`.

## D150 — The light-eaters' turn, read: the one grown together gets away, and its two parts fit one another

**Date:** 2026-12-25  
**Why:** D149. Both runs are complete, their data and the judging pools' committed unread. The outcome in full:
`docs/prereg/stage18.md` §15.
1. **The light-eater grown together gets away.** On 100 fresh pools it scores 0.320, where the cell both began as scores 0.166, and 2% of
   the hunter's lives last, where 97% did. The bolted one scores 0.219, and 91% of the hunter's lives last.
2. **Growing together beats bolting on again,** by 0.101 [+0.087, +0.116]: under the second rules twice in two turns, one run an arm
   each time. Under the first rules it did not (D143, D145).
3. **This time the swimmer is not all of it.** The new swimmer does most. But each keeper does best with the swimmer it was evolved
   with, and the grown cell's two parts are worth 0.040 [+0.030, +0.050] more together than each alone, added up. Found by looking,
   then asked again on 400 new pools by marks written first; both held. The hunters' parts, put to the same marks, held neither.
   **It is this project's first sign of two systems working as one.**
4. **What that does not show:** that another run would give it; or that the two had to grow at the same time. A keeper evolved
   afterwards on the new swimmer, held still, has not been tried.
5. **It is no trick against one hunter:** none of the three hunters there are can live on it (0%, 0% and 3% of their lives last).
6. **It pays for it.** 44% of its lives starve, and with no hunter about it earns 0.573.
7. **Predictions:** all five hold.
8. **What follows,** by the plan: the hunter's turn again, now with the characteristics of its own that the owner asked for (D147). What
   those are worth against this prey is looked at first (D151, on branch `stage19`), and the choice is put to the owner there.
9. **The cost:** $2.61 (two pods, 4.1 and 2.5 hours), of the $4.40 agreed.

**Impact:** this entry; `docs/prereg/stage18.md` §15; `experiments/stage18_parts.py`, `tests/test_stage18_parts.py`; `docs/data/stage18/run/`,
`docs/data/stage18/pilot-look/`, `docs/data/stage18/pilot-summary-2.json`; `docs/chapter4.md`.

**Corrected 2026-12-25,** item 3: 8 of the "400 new pools" were not new. The step probe had used them to set the searches' first step; no cell
was chosen on them. On the other 392 every mark falls as it did (`docs/prereg/stage18.md` §15, its last note).

## D151 — The hunter's own characteristics, looked at again against the light-eater that got away

**Date:** 2026-12-25  
**Why:** D150, item 8. It is the hunter's turn, and the owner's characteristics for it (D147) now have something to be measured against.
1. **The look** (`experiments/stage19_traits.py --turn 2`, `docs/data/stage19/traits-2/`): the hunter that made a living, 18141, among the
   light-eater grown together, 18121, under the second rules; 96 pools a setting. Its own keeper is worth nothing here either, so it is
   silenced, and one characteristic at a time is set by hand, crudely. Nothing is evolved. A guide, not a result.

   | the hunter's own | score | its lives that last | catches a day | the light-eaters' score |
   |---|---|---|---|---|
   | nothing | 0.15 | 6% | 4.7 | 0.32 |
   | speed, always 1.1 times | 0.22 | 17% | 7.4 | 0.29 |
   | speed, always 1.25 times | 0.42 | 45% | 12.3 | 0.23 |
   | speed, always 1.5 times | 0.54 | 66% | 18.7 | 0.19 |
   | speed, always twice | 0.41 | 44% | 22.7 | 0.16 |
   | **a dial: as today far off, 1.5 times when near** | **0.61** | **75%** | 17.8 | 0.19 |
   | a dial: as today far off, twice when near | 0.48 | 51% | 20.0 | 0.17 |
   | a dial: half far off, 1.5 times when near | 0.43 | 46% | 14.4 | 0.23 |
   | a dial: half far off, twice when near | 0.30 | 21% | 14.6 | 0.23 |
   | a scent 0.7 as strong | 0.22 | 15% | 6.3 | 0.30 |
   | a scent 0.5 as strong | 0.45 | 46% | 9.9 | 0.25 |
   | a scent 0.3 as strong | 0.63 | 73% | 32.6 | 0.19 |
   | twice the reserve, at today's costs | 0.26 | 30% | 4.7 | 0.32 |
   | a sense of movement, beside the scent or in its place | 0.05 | 0% | 0.4, 0.3 | 0.41, 0.44 |

2. **The dial can bring the hunter back,** even set by hand. A dial is now ahead of every speed held still, where in D147 it was
   behind: over the best of them by 0.067 [-0.012, +0.147], so not clearly.
3. **A faint scent does as much,** but it is given, not something the hunter's network could learn to use. The sense of movement still
   ruins a hunter that has not learned to use it. Both wait.
4. **Put to the owner,** the hunter's turn, against the light-eater 18121:
   - **(1, recommended) three runs,** all going on from the hunter 18141: with the dial and everything free; with the dial bolted on,
     its swimmer held still; and with no dial, everything free. The first against the third says what a characteristic of its own is
     worth to a hunter that can evolve, which is the owner's point in D147. The first against the second is this project's question
     again, with a new part whose use depends on how the body swims. At most $1.96 a pod and $6.40 for the launch; $4 to $5 expected.
   - **(2) two runs,** the first and the third: at most $4.40; about $3 expected.
   - **(3) D150 made firm first:** four more runs of each arm of the light-eaters' turn. At most $1.96 a pod and $16.20 for the launch;
     about $10.50 expected.

**Impact:** this entry; `experiments/stage19_traits.py`, `tests/test_stage19_traits.py`; `docs/data/stage19/traits-2/`.

## D152 — The owner's word: the hunter's turn, with a dial on its speed, in three runs

**Date:** 2026-12-25  
**Why:** D151, item 4, put three ways on. The answer: "1", the three runs.
1. **What it is:** stage 19, `docs/prereg/stage19.md`, its marks and seven predictions written before any of its runs. Three hunters go on from
   one cell, hunter 18141's swimmer with a silent keeper, against the light-eater that got away (18121): with the dial and everything
   free (`dial-grown` 19011), with the dial bolted on (`dial-bolted` 19021), and with no dial and everything free (`twin-grown` 19031).
2. **What each pair says:** the first less the third, what a characteristic of its own is worth to a hunter that can evolve, which is the
   owner's point in D147; the first less the second, this project's question. And whether the grown one's two parts fit one another is
   asked beforehand this time, by D150's two marks, on pools nothing has used.
3. **Measured first** (`docs/data/stage19/step-probe/`, `docs/data/stage19/yardsticks/`): the searches' first steps, 0.005, 0.01 and 0.01 of a gene's
   range; and on the pools the champions are chosen on, the hunter they begin as scores 0.161 and 7% of its lives last, the same with
   the dial set by hand 0.614 and 76%, one that lies still 0.061 and none. The searches' fast kernel was held to the exact one with the
   dial at work, on 400 pools more: -0.012 [-0.046, +0.023], no lean.
4. **The terms:** at most $1.96 a pod and $6.40 for the whole launch; $4 to $5 expected.

**Impact:** this entry; `docs/prereg/stage19.md`; `experiments/stage19.py`, `experiments/stage19_look.py`, `tests/test_stage19.py`;
`cloud/sparse-stage19.txt`; `docs/data/stage19/`.

## D153 — The hunter's turn, read: a dial on its speed wins it back its living, and nobody turns the dial

**Date:** 2026-12-25  
**Why:** D152. All three runs are complete, their data and the judging pools' committed unread. The outcome in full: `docs/prereg/stage19.md` §10.
1. **The hunter grown together with the dial lives again:** on 100 pools it scores 0.847 and 96% of its lives last, where the hunter it began as
   scores 0.160 and 8% last. With the dial bolted on: 0.730 and 86%. Its prey's twin, without the dial: 0.335 and 33%.
2. **On the owner's point in D147:** a characteristic of its own is worth 0.513 [+0.458, +0.565] to a hunter that can evolve. Its prey's twin gets
   better too, and does not make a living.
3. **Growing together beats bolting on,** by 0.117 [+0.066, +0.173]: the third turn running under the second rules, one run an arm each time.
4. **Nobody turns the dial.** The grown one holds it at its most, twice, near prey and far off; the bolted one at 1.6. That was my prediction
   that failed. My reading of why, not a test of it: prey is always near here (72% of the time within 400 R) and food is plenty, so
   there is little to save by slowing down.
5. **The two marks of the fit hold, by a long way** (0.425 more together than apart), **and they are not enough.** With their keepers held still at
   their averages both hunters do as well, as far as 200 pools can tell: the second system has become a setting that the first has
   grown to need. Two systems
   working as one must also be at work from moment to moment. That is to be a third mark from here on.
6. **The light-eater of D150 passes the third mark:** its keeper held still, it falls from 0.305 to 0.047. So D150's sign stands.
7. **The light-eaters now score 0.106,** 98% of them eaten.
8. **Predictions:** six of seven hold.
9. **A mend:** the judge had the way a tick wrong for hunters with a dial; `docs/prereg/stage19.md` §10, its last note.
10. **What follows,** by the plan (§7): the light-eaters' turn, against this hunter. Whether they get something of their own is the owner's to say:
   - **(1, recommended) yes, and a free look first** at what a few things would be worth to them against this hunter, set by hand as the hunter's
     were in D147 and D151: giving off less scent when it lies still; a keener nose for the hunter; a dial of its own. Then the paid runs are put
     to the owner with numbers.
   - **(2) no: their turn as they are,** two runs, bolted on and grown together, on the pilots' terms: at most $1.96 a pod and $4.40 for the
     launch; about $2.60 expected.
   - **(3) lean times for the hunter first:** a free look for the rules (smaller meals, fewer light-eaters) under which a dial pays to be turned,
     since a second system that has nothing to decide turns into a setting.
11. **The cost:** $4.53 (three pods, 3.3, 3.0 and 1.8 hours, none lost), of the $6.40 agreed.

**Impact:** this entry; `docs/prereg/stage19.md` §10; `experiments/stage19_after.py`, `experiments/stage18_look.py`, `experiments/stage19_look.py`,
`tests/test_stage19.py`; `docs/data/stage19/`; `docs/chapter4.md`.

## D154 — The owner's word: a free look at what the light-eaters might be given of their own. Hiding is worth the most

**Date:** 2026-12-25  
**Why:** D153, item 10, put three ways on. The answer: "Yes, do the free look for the light-eaters first".
1. **What was built** (branch `stage20`; `Rules` in `protocell/pool.py`, the reference and both compiled kernels): scent that a light-eater gives
   off only by swimming (`hush`), and a dial on its speed (`dash`), from nothing to twice at the square of the cost, as the hunter's. The
   dial is held by a sixth neuron of its keeper's, since its five are all in use. A keener nose was there already. With none of them it is
   the light-eater it was. The exact kernel is the reference bit for bit with all of them at work.
2. **The look** (`experiments/stage20_traits.py`, `docs/data/stage20/traits/`): the light-eater 18121 among the hunter that lives on it now, 19011;
   96 pools a setting; the dial set by hand, by how near the hunter smells. Nothing is evolved. A guide, not a result.

   | the light-eater's own | score | eaten | starved | the hunter's lives that last | catches a day |
   |---|---|---|---|---|---|
   | nothing | 0.106 | 98% | 2% | 98% | 36.9 |
   | a nose 2, 4 or 8 times as keen | 0.096, 0.105, 0.088 | 95% to 98% | 1% to 5% | 99% to 100% | 36 to 38 |
   | a dial, always 1.25, 1.5 or 2 times | 0.156, 0.165, 0.117 | 89%, 67%, 31% | 10%, 33%, 69% | 47%, 6%, 0% | 22, 13, 6 |
   | a dial, 1.5 times when the hunter is near | 0.202 | 69% | 24% | 8% | 12.2 |
   | a dial, twice when the hunter is near | 0.183 | 37% | 58% | 0% | 5.7 |
   | half of its scent comes of swimming | 0.182 | 82% | 15% | 27% | 17.4 |
   | all of its scent comes of swimming | 0.307 | 34% | 52% | 0% | 3.5 |
   | **the same, and it stops when the hunter is within 900 R** | **0.371** | **13%** | 46% | **0%** | **1.0** |
   | it stops just so, but is smelled as ever | 0.059 | 99% | 0% | 100% | 61.2 |
   | all of its scent comes of swimming, and twice when the hunter is near | 0.263 | 9% | 84% | 0% | 0.9 |
   | *no hunter in the pool* | *0.564* | | 8% | | |

   - **Hiding is worth the most:** 0.265 [+0.239, +0.290] over the light-eater as it is, and the hunter starves.
   - **It is the hiding, not the lying still.** The same stop by a light-eater that is smelled as ever makes it easy prey.
   - **Running is worth less than half as much** (0.202 at best), because it is dear: the faster it is the more of its lives starve.
   - **A keener nose is worth nothing** to a light-eater that cannot outrun what it smells.
   - **A caution:** scent that comes only of swimming beats this hunter by itself (0.307, none of the hunter's lives last), before the
     light-eater has learned anything. This hunter was made on prey that smells whatever it does. What evolution can add is the use of it.
3. **My guesses,** five, sealed before the look ran with their odds and controls (`docs/prereg/stage20-look.md`, marked by the prediction loop's
   script in `docs/prereg/protocell-stage20-look-results.md`): four hold; the one that fails had some setting reach 0.40.
4. **The fast kernel** was held to the exact one over whole lives with all three at work: 0.007 [-0.000, +0.014] and 0.003 [-0.011, +0.017] apart
   in the light-eaters' score on 100 pools each. Adding a neuron moved its last digits, so pools lived on an older version of it are lived
   again only by the commit their manifests name.
5. **Put to the owner,** the light-eaters' turn against the hunter 19011:
   - **(1, recommended) hide or run, three runs,** all going on from 18121. Their scent comes only of swimming, and their keepers hold a dial from a
     stop to twice. One with everything free; one with the new parts bolted on, its swimmer held still; and a third with none of it and
     everything free. The first against the third says what characteristics of its own are worth to a light-eater that can evolve; the
     first against the second is this project's question; and whether its keeper then works from moment to moment is D153's third mark.
     At most $1.96 a pod and $6.40 for the launch; $4 to $5 expected.
   - **(2) the first two only:** at most $4.40; about $3 expected.
   - **(3) a milder hiding,** half of their scent, which leaves the hunter some of its living (27% of its lives) before anything is evolved: three
     runs on (1)'s terms.

**Impact:** this entry; `protocell/pool.py`, `protocell/fastpool.py`, `protocell/keeper.py`, `protocell/cell.py`; `experiments/stage20_traits.py`; their
tests; `docs/prereg/stage20-look.md`, `docs/prereg/protocell-stage20-look-results.md`; `docs/data/stage20/traits/`.

## D155 — The owner's word: the light-eaters' turn, to hide or run, in three runs

**Date:** 2026-12-26  
**Why:** D154, item 5, put three ways on. The answer: "1", the three runs.
1. **What it is:** stage 20, `docs/prereg/stage20.md`. Three light-eaters go on from 18121 against the hunter 19011: with scent that comes only of swimming
   and a dial on their speed, everything free (`hide-grown` 20011); the same with the new parts bolted on (`hide-bolted` 20021); and with neither,
   everything free (`twin-grown` 20031).
2. **The dial is held by a sixth neuron** of the keeper's, which the searches now have wirings for (`forage6-bolted`, 66 numbers; `forage6-grown`, 201).
   Silent, it leaves the light-eater what it was.
3. **What each pair says:** the first less the third, what something of its own is worth to a light-eater that can evolve; the first less the second,
   this project's question. And whether two systems work as one is asked by three marks now, the third of them D153's: held still, is the
   keeper missed?
4. **Measured first** (`docs/data/stage20/step-probe/`, `docs/data/stage20/yardsticks/`): a first step of 0.01 for all three; and on the pools the champions
   are chosen on, the light-eater as it is scores 0.083, with its scent hushed 0.270, with its dial also set by hand to stop 0.362, and with
   no hunter 0.557.
5. **Nine guesses,** with their odds and controls, are sealed by the prediction loop's script before any run (`docs/prereg/stage20-guesses.md`).
6. **The terms:** at most $1.96 a pod and $6.40 for the whole launch; $4 to $5 expected.

**Impact:** this entry; `docs/prereg/stage20.md`, `docs/prereg/stage20-guesses.md`; `protocell/keeper.py`, `experiments/stage20.py`, `experiments/stage20_look.py`,
`tests/test_stage20.py`; `cloud/sparse-stage20.txt`; `docs/data/stage20/`.

## D156 — The light-eaters' turn, read: they learn to hide, and the hunter starves. This time bolting on is as good

**Date:** 2026-12-26  
**Why:** D155. All three runs are complete, their data and the judging pools' committed unread. The outcome in full: `docs/prereg/stage20.md` §10.
1. **The two that can hide live as if there were no hunter.** On 100 pools the one grown together scores 0.579 and the one bolted on 0.571, where the cell
   they began as has 0.106 among this hunter and 0.573 with none about. 94% of their lives last to the end, at most 1% are eaten, none of the hunter's
   lives last.
2. **On the owner's question:** something of its own is worth 0.419 [0.404, 0.435] to a light-eater that can evolve. By itself, before anything evolved, it was
   worth 0.196. The one with nothing of its own got faster and no further: 0.160, 87% eaten.
3. **They neither freeze nor run: they steal away,** at about 3 R a tick, turned hard from the hunter's scent. The hunter is near them 0.1% to 0.3% of their time. It is
   the hiding they live by: with their scent as ever they score 0.061.
4. **Growing together did not win.** It is ahead by 0.007 [+0.000, +0.016] on the judging pools and behind by 0.015 [0.011, 0.019] on 1,000 others. The bolted
   one's keeper serves either swimmer as well or better.
5. **A second system is at work in both,** by D153's third mark: held still, their keepers cost them 0.44 and 0.50, nearly all they have; the hunter's, held the same
   way, nothing.
6. **What I make of the six turns so far** (a reading, not a test): growing together pays when the finished part itself has to change, and only then. It won
   where the swimmer had to be faster or be remade for a dial (D148, D150, D153), and not where only the keeper had something to learn (D143, now). In the
   sixth, D145, neither arm made a living.
   That is to be guessed at before the next turn, and tested by it.
7. **Guesses:** six of nine held, two failed, and one is void, its control having passed too (`docs/prereg/protocell-stage20-results.md`).
8. **What follows,** by the plan (§7), is the hunter's turn. The two that hide are level, so it would meet both, in turns. Put to the owner:
   - **(1, recommended) the hunter's turn, a free look first** at what might help it against prey that steals away, set by hand as before: a keener nose for faint
     scent; a cheaper life, so that it can wait; a second hunter beside it; sight, by day. Then the paid runs are put to the owner with numbers.
   - **(2) the hunter's turn as it is,** two runs from 19011, everything free and its swimmer held still: at most $1.96 a pod and $4.40 for the launch; about
     $3 expected.
   - **(3) a rest in the race,** at no cost: chapter 4 finished and merged into main with stages 16 to 20, and a page that shows the contest turn by turn, the
     cells moving.
9. **The cost:** $4.38 (three pods, 2.7, 3.4 and 3.4 hours, none lost), of the $6.40 agreed.

**Impact:** this entry; `docs/prereg/stage20.md` §10, `docs/prereg/protocell-stage20-results.md`; `experiments/stage20_after.py`; `docs/data/stage20/`; `docs/chapter4.md`.
