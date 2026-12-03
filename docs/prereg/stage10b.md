# Plan: stage 10b — a second system, and six ways of wiring it to the first

**Written:** 2026-11-30, after the first chapter closed (D94) and stage 10a fixed the world (D97), on the owner's word
("Include all six", D93). Before any search ran. **A draft until the owner has seen it:** nothing here spends money
without his word on the exact terms (§10).

## 1. The question

The first chapter gave the cell one job, and a rule of six numbers turned out to do it (D92). The hypothesis is about
systems interacting, so the cell now gets a second system and a world in which the first cannot cope alone.

When a second system that senses the cell's own state is added, **does it matter how the two are wired together?** The
owner's thesis says it does: systems that grow together and share one network should do better than finished parts
with connectors, and better than a master set over complete controllers, which "is effectively daisy chaining and the
network won't learn the relationships" (D85).

## 2. The world (stage 10a; D97)

- Stage 8's four trained worlds (home, flicker, the spot, shaded) under **both harms together:** light above 4 harms,
  and so does light a full cell cannot store. The constants are stage 10a's.
- **What it asks of a cell.** The seeker senses light relative to its recent level. It cannot tell bright light from
  harmful light, and it has no sense of its reserve. Today's generalists die here: no life survives at home, under
  flicker or under the spot, and a quarter when shaded.
- **What the rules say.** A rule that reads the light's level and the body survives every start in all four worlds. The
  body is needed at home, under flicker and when shaded; under the spot a light level held is enough (D97). A rule
  reads the level of the light directly. The cell cannot, so for the cell the damage it senses is its only sign of
  harmful light.

## 3. The cells (`protocell/keeper.py`; tested in `tests/test_keeper.py`)

- **The seeker:** the cell of stages 5 to 9, unchanged: 16 wall neurons, 8 core neurons, 135 numbers.
- **The keeper:** 4 neurons that sense the reserve and the damage, each through a weight of its own, with their own
  links to each other, biases and time constants: 32 numbers. It has no cilia. It can act only through the seeker.
- **Six wirings.** Only what may cross between the two changes:

  | wiring | what crosses | numbers searched |
  |---|---|---|
  | **apart** | nothing: the keeper is there and cannot be heard | 167 |
  | **wire** | one keeper neuron feeds every core neuron; nothing comes back | 175 |
  | **bolted** | every link between keeper and core, both ways, onto a seeker held fixed | 96 |
  | **grown** | the same links, with the seeker free to change too | 231 |
  | **one** | no boundary: the keeper's neurons also reach the wall, and the core's also sense the body | 271 |
  | **master** | two complete seekers share the wall and the light; a third network of 4 neurons senses the body and mixes their beats | 301 |

- **Every cell starts as the reference generalist** (8219 at 800 generations, named by rule in D94): the seeker is that
  cell, and the keeper and every link are zero. Such a cell lives the generalist's life bit for bit, in every wiring
  (tested). In the master both seekers start as it.
- **The master mixes beats:** each cilium beats at the second seeker's level moved toward the first's by the master's
  first neuron. The master senses the body only. The two seekers do not hear each other or the master.

## 4. The searches

- **CMA-ES, as stage 8's:** 96 cells a generation, each on 8 starts (2 in each of the four worlds), the champion chosen
  on fixed validation starts. 400 generations.
- **From the embedded generalist,** not from random genomes. This chapter asks about wiring, not about whether
  seeking evolves (chapter 1 answered that).
- **The harm is eased in:** over the first 100 generations both harms' constants rise in a straight line from nothing
  to their full size, so the start is at home where it begins. The champion is chosen from generation 101 on. An eased
  path is a designed aid, as stage 4b's was.
- **The first step** (sigma, as a share of each number's range) is set by a probe (§6), one value for all six wirings.
- **Five runs a wiring, thirty in all,** on the compiled life, extended for this world and these cells and checked
  against the reference before any use (§9). Every reported number is made on the reference.
- **Search effort is equal in lives,** not in numbers searched: the wirings differ in how many numbers they have, and
  that is part of what a wiring is.

## 5. The test (the reference simulator; stage 7's protocol)

- The four trained worlds under both harms. A fresh seed; starts 1–50 choose the rules' settings, 51–150 report.
- **Cells:** each run's champion; the reference generalist as it is; sitting still.
- **The bar in each world: the best rule that may read the body,** the best of B11 and B14 over stage 10a's grids, chosen
  on starts 1–50. Beside it, the best rule that reads only the light (B10, B13).
- **Measures:** fitness, survival and cause of death; the share of the gap from sitting still to the bar that a
  champion closes; differences with a 95% interval (paired bootstrap over starts, 10,000 resamples).
- **A wiring's score** is its median champion's (the third of five by mean fitness over the four worlds).

## 6. Before the runs: two probes and a pilot (none is a result)

1. **The step probe** (local, free). Around the embedded generalist in the grown wiring, with no harm: 96 samples at
   each of sigma 0.005, 0.01, 0.02 and 0.05, each on stage 8's validation starts at home. The first step is the largest
   at which at least half the samples keep 0.9 of the generalist's own fitness.
2. **The bars again** on fresh starts (local, free): do stage 10a's sixteen starts a world stand at fifty?
3. **The pilot:** one run each of grown and apart, at the plan's sizes. It shows whether the search climbs once the harm
   is in, and what a run costs. If neither climbs above the reference generalist's own score under the harm, the runs
   do not go ahead as planned: the eased path, the step or the keeper's senses are looked at first, as after stage 4b.
   After the pilot the sizes of §4 may be amended, once, before the runs, and the amendment recorded.

**Amended 2026-11-30, before the pilot launched** (the owner: "start the pilot", on the terms in §10): the step probe was
started here and got about a minute of one core in a quarter of an hour, because other jobs hold this machine at its
thermal limit and the governor pauses it. It was stopped before it wrote anything. Each pilot pod now runs the probe
first (about a minute of its 16 cores), then its run, which reads the step the probe gives. The probe is the same code
on the same seeds, so both pods must give the same step and the same numbers; each pod's summary is printed to its own
log, and they are compared when pulled. If they differ, that is reported and the runs of §4 wait. The thirty runs use
the step committed after the pilot.

## 7. Criteria

- **K (a cell that keeps itself):** in the grown wiring at least 3 of the 5 champions do the bar's job, 0.9 of the gap
  from sitting still, in all four trained worlds.
- **T (the thesis, three comparisons):** grown's median champion beats bolted's, wire's and the master's, each with the
  interval of the difference in mean fitness over the four worlds above 0.
- **Reported with no criterion:**
  - every wiring against every other, and against apart: what hearing the keeper is worth;
  - **does behaviour depend on the cell's state in the same light?** Each champion lives again with its keeper told a
    fixed state (hungry: reserve 0.5; full: reserve 1; each with damage 0 and with damage 0.5) while its true body runs
    on. The measure is the mean light at its wall by day under each;
  - **the whole against its parts:** each champion with its links cut (the master's mix held at its lifetime mean), and
    with its body senses held at their lifetime means, without searching again;
  - **is what crosses more than a switch?** Each champion with every keeper neuron's output, as the seeker hears it,
    replaced by one of two levels (its mean below and above its median). If the cell keeps 0.9 of what the links are
    worth, what crosses is a switch;
  - what the seeker became: each champion's seeker alone, in stage 8's worlds without harm, against the reference
    generalist.

## 8. Predictions (mine; written before anything ran)

1. **Apart fails:** its median champion closes less than half of the bar's gap at home, and survives on fewer than half
   of its starts under the spot. A seeker that cannot hear its keeper has no sign of harm.
2. **A wire is enough to live:** wire's median champion survives on at least 0.9 of its starts at home.
3. **K holds.**
4. **Grown beats bolted** (T's first comparison holds): a seeker held fixed has no way to back out of the light that
   links into its core can find in 400 generations.
5. **Grown does not beat wire** (T's second fails): the rules needed one switch on the reserve, and one neuron can carry
   one switch.
6. **Grown beats the master** (T's third holds), and the master's median champion closes less than 0.9 of the bar's gap
   at home.
7. **One is level with grown:** their median champions differ by less than 0.05 in mean fitness.
8. **What crosses in grown's champions is a switch,** by §7's test, in at least 3 of the 5.

Predictions 5 and 8 go against the owner's thesis, and 4 and 6 with it.

## 9. The compiled life (`protocell/fast.py`, `protocell/fast2.py`), before any search uses it

- **Added** (2026-11-30, before anything ran): overflow harm; the body's two signals as inputs to a network; networks of
  up to 64 neurons; the master's second wall and its mix. A second kernel, generated from the first by exact
  replacements (`tools/make_fast2.py`), so the lines the two share are the same lines; lives of the earlier stages
  still run on the first, untouched.
- **Checked:** under the C library's maths a life on it is the reference's bit for bit, for the plain cell and every
  wiring, in the four worlds under both harms, under overflow alone and with no harm, and for full cells that burn
  (`tests/test_fast2.py`). The earlier engine's tests pass unchanged.
- **Still to do before the runs are read:** the same outcomes on fresh starts with the libraries' own maths (as D49's
  check: survival and fitness, paired with the reference), for the pilot's champions.
- **Double precision on the CPU only.** The single-precision and GPU forms refuse this world and these cells.

## 10. Where it runs, and what it costs (the owner's word before any launch)

- **Local and free:** the probes of §6, the engine's check, the test and every reading.
- **Pods:** the pilot (2 runs) and the thirty runs. A stage 8 run of 400 generations costs about 25 cents on a 16-vCPU
  pod with the compiled life. Timed here on whole lives, these cells cost 1.2 times the plain cell a tick, and the
  master's 1.9 times. So I expect about 30 cents a run and about 50 for a master's: **under $1 for the pilot and $10 to
  $12 for the thirty,** to be put to him as exact terms (flavour, rate, hours, worst cost) before the pilot, and again
  before the thirty.
- **Here instead:** a run is about six core-hours, and this machine gives one core. The thirty would take weeks.

## 11. What it cannot show

- That a wiring is better in general. It is one world, one keeper of four neurons, one search and one start.
- That integration needs evolution from nothing: every cell starts as a finished seeker, so "grown together" here means
  grown together from that point on.
- Anything about learning within a lifetime.
- The master tested is one master: one that mixes beats and senses only the body. A master that hears its swimmers, or
  switches by more than a mix, is a different one.

## 12. The pilot's outcome (2026-11-30; not a result)

**Ran:** the step probe and one run each of grown (seed 10001) and apart (10002) at the plan's sizes, on two cpu5c pods
(code `82bb2e1`, 16 workers, 27 minutes a run); the reading `--phase pilot-read` here; data in `docs/data/stage10b/`.

- **The step:** both pods gave the same summary; the first step is 0.02 (§6, amendment).
- **Both searches climb, so by §6.3 the runs may go ahead.** On the validation starts under the full harm the
  reference generalist scores 0.150, surviving 8% (none at home, under flicker or under the spot). Grown's champion
  scores 0.380, surviving 46%; apart's 0.345, 33%.

  | world | the reference | grown's champion (generation 250) | apart's champion (generation 150) |
  |---|---|---|---|
  | home | 0.084 (0%) | 0.312 (42%) | 0.419 (67%) |
  | flicker | 0.118 (0%) | 0.484 (83%) | 0.291 (8%) |
  | the spot | 0.090 (0%) | 0.333 (0%) | 0.280 (0%) |
  | shaded | 0.308 (33%) | 0.393 (58%) | 0.390 (58%) |

- **Almost all of the climb came while the harm came in.** The best validation under the full harm went from about
  0.17 at generation 10 to 0.34 (grown) and 0.32 (apart) at generation 100, then barely moved: grown 0.36 to 0.38,
  apart 0.32 to 0.35, over the 300 generations at the full harm.
- **Far below the bar.** The best rules that read the body scored 0.58 to 0.64 on stage 10a's starts (D97). Neither
  champion survives any validation start under the spot.

**A look at the two champions** (the compiled life, the same starts; not in the plan, not a result):
- **They escaped the burn by starving.** The reference burns in every world within about an hour. Grown's champion
  burns less at home and when shaded, and under the spot all twelve of its lives starve, at about 2.7 hours; apart's
  starve under flicker (11 of 12) and the spot (12 of 12).
- **Grown's keeper hardly uses what it senses.** With its links to the core cut, the champion falls to 0.154 at home
  (8% surviving) and 0.315 when shaded. With its senses of the reserve and the damage cut instead, it scores 0.309 at
  home, 0.469 under flicker and 0.392 when shaded, within 0.015 of itself. So the links matter, but what crosses them
  is close to a constant, not the body's state.
- **How noisy a generation's score is:** the grown champion's mean over a generation's 8 training starts, over 20
  fresh draws of starts, has a standard deviation of 0.079 (0.21 to 0.53); over 24 starts, 0.042. The cells of one
  generation share their starts, so the noise in their ranking is smaller than this.

**What it means for the thirty runs (the owner's call):** as planned they would compare six wirings in which the second
system's sense of the body is barely used, which cannot answer whether the systems integrate. I recommend one change
before them, as §6.3 allows once: more training starts a generation, and a second pilot pair to see whether the
keeper's senses come into use.

## 13. A reading of the pilot's data before any further run (2026-11-30; looks, not results)

**Why:** the owner, asked whether to launch a second pilot: "First, let's consider if there's anything additional to be
gleaned from the data that might warrant a change prior to the next big run." Written before these looks ran; the
pilot's outcome (§12) and its first look were already seen.

**The looks** (`experiments/stage10b_look.py`; local and free; fresh starts where lives are run, seed 93):
1. **Where the searches went** (the runs' files only): how far each block of the genome moved from the start, in shares
   of its range; what the search learned about each block's step; the training scores against the share of the harm,
   generation by generation; each world's validation by generation.
2. **What the champions do** (the reference, every tick): the light they hold by day, their reserve and damage by day,
   how long before a burn the damage gives warning, what their keeper's neurons put out and how that moves with the
   body, and what reaches the core through the links.
3. **Would a switch pay through the links the search found?** The grown champion, with its keeper's signal to the core
   let through only while the cell is full or hurt (an ideal switch on the true reserve and damage, in place of what
   its keeper sensed), over a small grid of thresholds. With the signal always on it is the champion; always off, the
   champion with its links cut.

**What each could change:** (1) the search's step or its starts a generation; (2) what the keeper senses, or how the
harm is brought in; (3) whether the keeper should start silent and unsensing, as now, or sensing.

**Expectations:**
1. The keeper's and the links' genes moved less than a tenth of their range, and the search's learned steps differ
   little between blocks: 400 generations are too few for it to learn that the seeker needs small steps and the keeper
   large ones.
2. In the daylight before a burn the reserve sits within 0.01 of full: the reserve as sensed has almost no range where
   it matters, while the damage rises over tens of minutes and can be read.
3. The grown champion's keeper neurons vary by less than 0.05 (standard deviation) over a life.
4. The ideal switch beats the champion at home by at least 0.1, and does not help under the spot.

### 13a. What the three looks found (2026-11-30)

**Ran:** code `b437032`; the files look at once, the other two on the reference here, one core, 60 minutes; seed 93, 12
starts a world (the switch: 12 to choose, 12 to report); data in `docs/data/stage10b/look/`.

1. **Where the searches went.**
   - The search's last step is the same for every gene (0.011 of its range in grown, 0.014 in apart): it learned
     nothing about which genes need large steps.
   - Grown's keeper and link genes moved 0.03 to 0.06 of their range (root mean square; the largest link 0.16).
     Its keeper's senses of the body moved 0.029. In apart, where those genes do nothing, they drifted 0.064. So there
     is no sign that the senses were selected.
   - Training scores held (median 0.58) until the harm reached about 0.3 of its size, and fell from there to 0.28 at
     its full size; the share of cells surviving every start went from a half to none between 0.3 and 0.5.
   - The search's mean cell traded the worlds against each other: grown's survived the spot on 42% of its validation
     starts at generation 100 and on none from 200 on, as flicker rose from 58% to 83%.
2. **What the cells do.**
   - **The reference generalist burns by the threshold's harm, with its reserve far from full.** At home it spends 59%
     of the day in light above 4 (67% under the spot), and its reserve is 0.29 when its damage reaches 0.1 and 0.40
     at 0.5. It is full (0.99) for 1% of the day. Overflow is not what kills it.
   - **The damage gives long warning:** from 0.1 to death takes 2.4 hours at home, from 0.5 over an hour.
   - **The champions hold a little less light:** at home 49% (grown) and 43% (apart) of the day above the threshold, and
     35% and 28% under the spot, where they starve.
   - **Grown's keeper:** its neurons vary by 0.01 to 0.085 (standard deviation over a life's days) and do follow the
     damage (correlation up to −0.72), but what reaches the core through the links is 1.69 in size and varies by 0.06.
     Apart's unheard keeper, shaped by drift alone, follows the body more closely (correlations of 0.9).
3. **An ideal switch on grown's own links does not clearly pay.** On the reporting starts:

   | world | the champion | its links cut | the switch, chosen per world | one switch setting for all four |
   |---|---|---|---|---|
   | home | 0.434 (75%) | 0.261 (25%) | 0.429 (75%) | 0.515 (92%) |
   | flicker | 0.386 (50%) | 0.382 (42%) | 0.375 (33%) | 0.402 (42%) |
   | the spot | 0.392 (0%) | 0.449 (25%) | 0.435 (0%) | 0.413 (0%) |
   | shaded | 0.504 (83%) | 0.431 (58%) | 0.433 (58%) | 0.509 (83%) |

   With the signal at twice its size while switched on, the cell gains up to 0.08 at home; at its own size the switch
   is worse than leaving the signal on. Twelve starts a world: differences under about 0.1 are not to be trusted.

**Expectations:** 1 holds in part (the steps are the same for every block; the genes moved under a tenth of their range
by root mean square, one link more). **2 fails:** the reserve is nowhere near full before a burn; I had the wrong harm
in mind. 3 fails as written (two of the four neurons vary by more than 0.05), though the signal to the core is nearly
constant. **4 fails** at home (the switch chosen there does not beat the champion; the best single setting gains 0.08);
its second half holds (no help under the spot).

**What they say together:** the cell's first problem here is light that is too bright, which it cannot sense: it
senses light relative to its recent level, and its only sign of harmful light is damage already done. The searches
answered by making the seeker hold slightly less light at all times. What they did not find is a way for the seeker
to back out of the light, and without one a signal from the keeper, even an ideal one, has nothing to switch on.

### 13b. One more look, prompted by these (written before it ran)

4. **Can anything said to the core make the seeker back out of the light?** (`--part avoid`; the compiled life; local,
   minutes.) The reference generalist with a constant input to its eight core neurons (the wire wiring, its one
   keeper neuron held on), set down at the mouth at noon at home with no harm, for an hour. A small search (CMA-ES
   over the eight inputs, 32 samples, 40 generations, 8 starts; seed 94) for the input under which it soaks the least
   light. Then that input switched by a hand-set sense of the damage (and of the reserve), six settings, scored under
   the full harm in the four worlds on the looks' starts (12 choose, 12 report), beside the reference and grown's
   champion.
   - **What it could change:** if the seeker can be told to leave, the wirings are able to do the job and the search is
     what to mend (a keeper that starts sensing; larger steps for the keeper and the links). If it cannot, wirings that
     speak only to the core cannot manage light with this seeker, and the cell or the world is what to change.
   - **Expectations:** 5. Some constant input makes the generalist leave: over the hour it soaks less than a quarter of
     what it soaks untouched. 6. Switched by the damage, it survives on more than half of its reporting starts at home
     under the full harm. I hold 5 at about six in ten and 6 at about four in ten.

5. **Is there a slope from where the searches start to the hand-built cell?** (`--part path`; the compiled life;
   minutes; written after look 4's numbers were seen, before this ran.) The hand-built cell of look 4 (its sense of the
   damage half on at 0.3, its input on the wire), under the full harm on the looks' 24 starts a world, along three
   straight lines, each at 0, 0.05, 0.1, 0.25, 0.5, 0.75 and 1 of the way: **the links** (the keeper already sensing,
   the wire growing from nothing), **the sense** (the wire already there, the sense growing from nothing) and **both**
   (the searches' start: neither there).
   - **What it could change:** whether the next runs should start with a keeper that already senses.
   - **Expectation 7:** with the keeper already sensing, a quarter of the wire is worth at least 0.05 at home over the
     reference; with neither there, a quarter of both is worth less than 0.02.

### 13c. What the fourth and fifth looks found (2026-11-30)

**Ran:** the fourth at code `946844c`, the fifth at `99dd1ab`, on the compiled life here, about four minutes each; data in
`docs/data/stage10b/look/` (`avoid.json`, `path.json`). Looks, not results: 12 or 24 starts a world.

4. **The seeker can be told to back out, slowly, and a cell built by hand on that does what no evolved cell did.**
   - The search over a constant input to the core (40 generations of 32) found one under which the generalist, set down
     at the mouth at noon with no harm, soaks 0.84 of what it soaks untouched over an hour, and about half over three
     hours at home and under the spot (0.48 against 0.90; 0.42 against 0.89). When shaded it changes nothing. The input
     is large: six of its eight numbers are beyond half the weights' range.
   - **The cell built by hand:** the generalist untouched, one keeper neuron with a hand-set sense of the damage (half
     on at damage 0.3), and that input on the wire. Under the full harm, on 24 fresh starts a world:

     | world | the reference | grown's champion (12 starts) | the cell built by hand |
     |---|---|---|---|
     | home | 0.143 (0%) | 0.408 (67%) | 0.495 (83%) |
     | flicker | 0.223 (4%) | 0.386 (50%) | 0.409 (54%) |
     | the spot | 0.190 (0%) | 0.383 (0%) | 0.491 (92%) |
     | shaded | 0.355 (29%) | 0.503 (83%) | 0.425 (54%) |

   - **Told all the time, it dies** as the reference does (0.13 to 0.14 at home, under flicker and under the spot). The
     gain is in being told only when hurt: the cell's state, through one wire.
   - Of the six hand-set senses, the damage alone was chosen in three worlds and the damage with the reserve in one.
     For the rules it was the reserve that mattered (D97); for a cell that cannot sense the light's level it is the
     damage.
5. **There is no slope to that cell from where the searches start.** Fitness at home (surviving), by the share of the
   way along each line:

   | line | 0 | 0.1 | 0.25 | 0.5 | 0.75 | 1 |
   |---|---|---|---|---|---|---|
   | the links (the keeper already sensing) | 0.143 (0%) | 0.143 | 0.143 | 0.145 | 0.179 (4%) | 0.495 (83%) |
   | the sense (the wire already there) | 0.143 (0%) | 0.148 | 0.238 (21%) | 0.393 (58%) | 0.390 | 0.495 (83%) |
   | both (the searches' start) | 0.143 (0%) | 0.143 | 0.142 | 0.143 | 0.159 (0%) | 0.495 (83%) |

   Under the spot the same: nothing until three quarters of the wire. Under flicker and when shaded there are gentle
   slopes, and those are the two worlds in which the searches gained most.

**Expectations:** 5 fails (0.84 of the light over the hour, not under a quarter; about half over three hours). 6 holds
(83% at home). 7 fails in its first half (a quarter of the wire is worth nothing even with the keeper sensing) and
holds in its second.

**What the five looks say together:**
- **The wirings can do the job.** One keeper neuron and one wire, set by hand, take the untouched generalist from none
  surviving to 83% at home and 92% under the spot. Sensing the body pays, and it pays through the second system.
- **The searches could not have found it.** The seeker ignores anything said to its core below about three quarters of
  the weights' range, so there is nothing to climb; the searches stepped 1 to 2% of the range a generation, the same
  for every gene; and a keeper that starts unsensing makes every link a constant, which harms.
- **What that points to changing, before any further run:**
  1. **Steps that fit the parts:** the seeker's genes at the probe's 0.02, the keeper's and the links' at about 0.3 (the
     step at which the small search found the input in 40 generations).
  2. **A keeper that starts sensing and silent:** its neurons hand-set to sense the damage and the reserve, each nearly
     off while the cell is well, every link still zero. The cell is still the generalist bit for bit; a strong link
     then says nothing while the cell is well and something only when it is hurt or full, so trying links costs
     little.
  The fifth look says neither alone gives a slope at home. A second pilot of the grown wiring with each change alone
  and both together (four runs) would say which is needed.
- **Not supported by these data:** my earlier recommendation of more training starts a generation (§12). The noise is
  real, but it is not what stopped the searches.

## 14. The second pilot (2026-11-30; written before it ran)

**The owner's word** on D100's two changes and the second pilot as described: "Go ahead as described." The keeper's
senses are set by hand at the start and remain genes the search may change; the links still start at zero.

**The runs:** the grown wiring, seed 10001 (the first pilot's grown run's, so all four see the same training starts each
generation and the comparisons are paired), every other setting as the first pilot's:

| variant | the keeper at the start | the first step |
|---|---|---|
| plain (the first pilot's grown run, not run again) | silent and unsensing | 0.02 for every gene |
| steps | silent and unsensing | 0.02 for the seeker's genes, 0.3 for every other (the keeper's and the links') |
| senses | sensing, nearly off while the cell is well | 0.02 for every gene |
| both | sensing, nearly off while the cell is well | 0.02 for the seeker's, 0.3 for every other |

- **The keeper's start in senses and both** (`experiments/stage10b.py` `SENSES`; its weights from the reserve and the
  damage, and its bias): two neurons sense the damage, half on at 0.3 and at 0.5; one the reserve and the damage
  together, half on when full; one the reserve, half on at 0.95. While the cell is well (reserve about a half, no damage)
  each puts out under 0.1. The links are zero, so the cell is still the generalist bit for bit (tested).
- **The steps** (`protocell.cmaes`, `scales`): the search's covariance starts diagonal, at the squares of each gene's
  first step; from there it adapts as before. Without scales a run is the same bits as before (tested).

**Read as the first pilot was** (`--phase pilot-read`): each champion against the reference under the full harm, world
by world. Beside it a look: each champion with its keeper's senses of the body cut.

**Predictions** (plain's champion: 0.380 over the four worlds, 46% surviving; none under the spot):
1. Both's champion scores at least 0.05 above plain's (0.430 or more) and survives on at least a quarter of the spot's
   validation starts. (About an even chance.)
2. Steps alone is within 0.05 of plain: without a sense there is nothing for a link to carry but a constant.
3. Senses alone is within 0.05 of plain: at a step of 0.02 the links cannot grow to the three quarters of the wire at
   which the look found the seeker moves.
4. Cutting the senses of both's champion costs it at least 0.05 over the four worlds: its behaviour depends on its
   state.

**What follows:** the variant that passes prediction 1's bar goes into the thirty runs, re-planned and put to the
owner with their terms. If none does, the next lever is how the harm comes in (the eased path), then what the keeper
senses.

**Terms** (the owner's, as described in D100): three cpu5c 16-vCPU pods at $0.56/h, a 1.5 h deadline each, worst $2.52,
about $1 expected; one run a pod; slow hosts held and given back (`HOLD_SLOW`).

### 14a. The second pilot's outcome (2026-11-30; not a result)

**Ran:** steps, senses and both, one run each, on three cpu5c pods (code `9e1d1e3`, 16 workers, 24 to 27 minutes a run);
the reading (`--phase pilot-read`) and the senses-cut check (`stage10b_look --part deaf`, code `7e23df1`, and after the
numbers were seen, `5eb338f`, which also cuts each sense alone) here; data in `docs/data/stage10b/pilot2/`,
`docs/data/stage10b/pilot/summary.json` and `docs/data/stage10b/look/deaf.json`.

On the validation starts under the full harm (fitness, surviving):

| world | the reference | plain (first pilot) | steps | senses | both |
|---|---|---|---|---|---|
| home | 0.084 (0%) | 0.312 (42%) | 0.576 (100%) | 0.588 (100%) | 0.590 (100%) |
| flicker | 0.118 (0%) | 0.484 (83%) | 0.484 (67%) | 0.521 (83%) | 0.512 (67%) |
| the spot | 0.090 (0%) | 0.333 (0%) | 0.467 (58%) | 0.491 (100%) | 0.510 (100%) |
| shaded | 0.308 (33%) | 0.393 (58%) | 0.426 (67%) | 0.396 (58%) | 0.434 (67%) |
| **all four** | **0.150 (8%)** | **0.380 (46%)** | **0.488 (73%)** | **0.499 (85%)** | **0.512 (83%)** |
| with the senses of the body cut | | 0.377 (42%) | 0.192 (12%) | 0.183 (12%) | 0.165 (12%) |
| with only the reserve cut | | 0.363 | 0.329 (46%) | 0.385 (58%) | 0.200 (17%) |
| with only the damage cut | | 0.365 | 0.238 (27%) | 0.190 (12%) | 0.175 (10%) |

- **Every change works, alone or together.** Each variant's champion is 0.11 to 0.13 above plain's, survives every
  validation start at home, and survives under the spot (58% to 100%), where plain's survived none.
- **Their behaviour depends on the cell's state.** Cut the keeper's senses of the body and each falls to 0.17 to 0.19,
  below plain; plain's senses are worth 0.003. The damage is the sense each needs most; in steps and both the reserve
  matters too.
- **Steps grew its senses from nothing:** its keeper's weights from the damage went from 0 to 6.5 and 6.1 in two
  neurons; nothing was set by hand.
- **The climb went on at the full harm:** the best validation rose from generation 100 to 400 by 0.04 (steps), 0.11
  (senses) and 0.01 (both), against plain's 0.02.
- **Still below the rules:** at home the champions reach 0.58 to 0.59; under flicker 0.48 to 0.52 and when shaded 0.40 to
  0.43, where the best body rules scored 0.64 and 0.60 on stage 10a's starts.

**Predictions:** 1 holds (both: 0.512, surviving all of the spot's starts). 4 holds (cutting both's senses costs 0.347).
**2 and 3 fail:** I expected each change alone to stay within 0.05 of plain; each is 0.11 to 0.12 above it. They rested
on the fifth look (§13c), which found no slope along straight lines to one cell built by hand. The searches found other
cells, by other paths; that look said nothing about those.

**What follows (§14):** all three variants pass prediction 1's bar, where I expected one. Which goes into the thirty runs
is the owner's call (D101).

## 15. The thirty runs (2026-12-01; written before they launch)

**The owner's word** on D101 C: "Agree, go with your recommendations."

- **The search: the steps variant** (D101 C.1): every cell starts as the reference generalist set in its wiring, with a
  silent, unsensing keeper; the first step is 0.02 for the seeker's genes and 0.3 for every other gene. Nothing is set
  by hand. Everything else is §4's: CMA-ES, 96 cells a generation, 8 training starts, 400 generations, the harm eased
  in over the first 100, the champion chosen on the validation starts from generation 101.
- **Five runs a wiring,** the seeds already fixed (`SEEDS["run"]`), run directories `run/<wiring>-steps-<seed>`.
- **In two halves of 15** (D101 C.2): the account holds $10.12, below the whole's worst case.
  - **The first half:** replicates 1 and 2 of every wiring, and 3 of grown, bolted and wire (the wirings of T's first
    two comparisons). Five pods, three runs each, one after another:

    | pod | runs | deadline |
    |---|---|---|
    | 1 | master 1, apart 1, wire 1 | 2.5 h |
    | 2 | master 2, apart 2, wire 2 | 2.5 h |
    | 3 | grown 1, bolted 1, one 1 | 2 h |
    | 4 | grown 2, bolted 2, one 2 | 2 h |
    | 5 | grown 3, bolted 3, wire 3 | 2 h |

  - **The second half:** replicate 3 of apart, one and master, and 4 and 5 of every wiring; terms put to the owner
    again first, with the balance then.
- **Terms of the first half:** five cpu5c 16-vCPU pods at $0.56/h, deadlines as above, worst $6.16, about $4.50
  expected; slow hosts held and given back (`HOLD_SLOW`).
- **Nothing is read until all thirty are in** and the test of §5 and the readings of §7 are built and committed. The
  criteria (K, T) and the eight predictions of §7 and §8 stand as written; this section changes the search only, as
  §6.3 allowed once after the pilot, and two pilots have run.

## 16. The test and the readings as built (2026-12-01; written before any part ran, and before any of the thirty runs is read)

`experiments/stage10b_test.py`, on the reference simulator; tested in `tests/test_stage10b_test.py`. It settles what §5
and §7 left open, and changes nothing they fixed:

- **Starts:** seed 95 (fresh), drawn in each trained world under the full harm; 1–50 choose the rules' settings, 51–150
  report. The bootstrap's own seed is 96; 10,000 resamples.
- **The bars** (part `bars`; it needs no run, so it runs first): B10 and B11 over stage 10a's grids, B11 with B10's chosen
  motor settings; B13 and B14 likewise; the body bar is the better of B11 and B14 on the choosing starts, the light-only
  bar the better of B10 and B13. Beside them, sitting still and the reference generalist.
- **The cells** (part `cells`): the thirty champions on the reporting starts; sitting still again, which must be the bars'
  part's, bit for bit.
- **K and T** as §7 wrote them. A wiring's median champion is the third of its five by mean fitness over the four worlds.
  T's differences are of the mean over the four worlds, paired by start number and resampled by start number.
- **The readings** (part `readings`), on starts 51–100, every champion:
  - **its keeper told a fixed state** (hungry: reserve 0.5; full: 1; each with damage 0 and 0.5), every sense of the body
    it has told the same, while its true body lives on. The measure is the mean light at its wall by day; beside it,
    fitness and survival.
  - **the whole against its parts:** its links between the systems cut (`keeper.free_links`: the wire, the links
    between keeper and core, and in the one wiring the keeper's links with the wall), the master's mix held at its own
    lifetime mean in place of links; and its senses of the body held at their lifetime means in that life.
  - **more than a switch:** each heard neuron's output (the wire's one, the keeper's four where links run from them, the
    master's mixer), as the seeker hears it, replaced by two levels: its mean below its median in that life and its mean
    above it (from a histogram of a thousand bins); the keeper's own links still take the true output. What crosses is
    a switch if the cell keeps at least 0.9 of what its links are worth: (switch − links cut) / (whole − links cut).
  - **what the seeker became:** each champion's seeker alone (the master's two; the bolted wiring's is the reference) in
    the four worlds without harm, beside the reference generalist.
  - The readings' whole lives must equal the cells' on the same starts (checked when read).
- **Run here,** one world at a time beside the governor, free: the bars now, the cells and the readings once all thirty
  runs are in.

## 17. The second half, and the test on a pod (2026-12-02; written before they launch)

**The owner's word** on both, put to him with their terms: "Launch".

- **The second half** (§15): replicate 3 of apart, one and master, and 4 and 5 of every wiring, on five cpu5c 16-vCPU pods at
  $0.56/h, three runs each: master with apart and one (3) or wire (4, 5), deadlines 2.5 h; grown, bolted and one (4, 5),
  deadlines 2 h; worst $6.44. It stages the branch as it now stands. **The runs' code is the first half's:** between
  `999d2a1` and this commit nothing changed in `protocell/`, `experiments/stage10b.py`, `cloud/` or `tools/`; what changed
  is data and the test.
- **The test** (§16) moves to a pod: here the bars part had 32 minutes of one core in four hours (other jobs hold this
  machine at its thermal limit), and the whole test is about fifteen hours of one core. It was stopped before it wrote
  anything. After the second half is in, one cpu5c 16-vCPU pod at $0.56/h, a 3 h deadline (worst $1.68), runs the
  bars, the cells and the readings together, split into jobs by world and wiring (and the bars by world and rule
  family). Splitting changes no life: a life is the same bits in any batch (tested).

## 18. Outcome (2026-12-02)

**Ran:** the thirty runs on ten cpu5c pods (the first half at `999d2a1`, the second at `dd96184`, the same runs' code), and
the test on one pod (`535120f`, 72 minutes, from a clean tree with warnings as errors); the reading here. Data in
`docs/data/stage10b/run/` and `docs/data/stage10b/test/`. Sitting still matched the bars' bit for bit, and the
readings' whole lives the cells'.

**The bars** (starts 51–150; fitness, surviving): home B11 0.598 (98%); flicker B14 0.609 (97%); the spot B14 0.552
(100%); shaded B11 0.605 (100%). The reference generalist scores 0.108 to 0.262 under the harm.

**Each wiring's median champion** (fitness, surviving, share of the bar's gap from sitting still):

| wiring | home | flicker | the spot | shaded | mean of the four | its five champions' means |
|---|---|---|---|---|---|---|
| apart | 0.239 (23%, 0.19) | 0.399 (55%, 0.54) | 0.406 (2%, 0.64) | 0.366 (56%, 0.48) | 0.353 | 0.345 to 0.366 |
| wire | 0.601 (100%, 1.01) | 0.545 (87%, 0.86) | 0.529 (98%, 0.94) | 0.266 (20%, 0.26) | 0.485 | 0.344 to 0.496 |
| bolted | 0.553 (91%, 0.90) | 0.541 (82%, 0.85) | 0.542 (100%, 0.98) | 0.373 (57%, 0.50) | 0.502 | 0.497 to 0.510 |
| grown | 0.591 (98%, 0.98) | 0.539 (84%, 0.85) | 0.526 (97%, 0.94) | 0.374 (57%, 0.50) | 0.507 | 0.494 to 0.517 |
| one | 0.545 (92%, 0.88) | 0.447 (68%, 0.65) | 0.501 (78%, 0.87) | 0.374 (57%, 0.50) | 0.467 | 0.464 to 0.486 |
| master | 0.549 (92%, 0.89) | 0.407 (58%, 0.56) | 0.551 (100%, 1.00) | 0.598 (95%, 0.98) | 0.526 | 0.488 to 0.567 |

**The criteria:**
- **K fails:** no grown champion does the bar's job in all four worlds; none of any wiring does. Every one but the
  master's falls short when shaded (0.50 of the gap or less there).
- **T fails:** grown against bolted +0.005 [−0.004, +0.016] (level); against wire +0.022 [+0.012, +0.033] (grown
  beats it); against the master −0.019 [−0.035, −0.003] (**the master beats grown**).
- Every wiring with a link beats apart, by 0.11 to 0.17. The master's median beats every other wiring's; grown beats
  wire and one, and is level with bolted.

**The readings** (starts 51–100; means over the five champions and the four worlds):

| wiring | whole | told hungry | told full and hurt | links cut | senses held at their means | two-level switch |
|---|---|---|---|---|---|---|
| apart | 0.356 | 0.356 | 0.356 | 0.356 | 0.356 | |
| wire | 0.459 | 0.266 | 0.298 | 0.246 | 0.270 | 0.267 |
| bolted | 0.505 | 0.191 | 0.241 | 0.181 | 0.195 | 0.238 |
| grown | 0.505 | 0.207 | 0.286 | 0.193 | 0.215 | 0.342 |
| one | 0.473 | 0.205 | 0.233 | 0.477 | 0.233 | 0.479 |
| master | 0.527 | 0.189 | 0.208 | 0.194 (the mix held) | 0.187 | 0.174 |

- **Behaviour depends on the cell's state in the same light.** Told it is hungry, every linked cell holds more light by
  day (grown 3.93 → 4.61; the master 3.88 → 4.56); told it is full and hurt, less (grown 3.53, the master 2.82, one
  1.79). Told any fixed state, each loses most of its fitness. Apart's cells are untouched by what their keeper is told.
- **The whole is more than its parts.** Cut the links, or hold the senses at their lifetime means, and every linked
  wiring falls to 0.18 to 0.27, below apart. **One** is the exception for the links: its core senses the body itself,
  and with the keeper's links cut it keeps everything (0.477).
- **What crosses is more than a switch** in all five grown champions: two levels keep 0.16 to 0.74 of what the links
  are worth (the plan's mark is 0.9). In the master, two levels for the mix do worse than holding it at its mean.
- **What the seekers became** (alone, without harm; the reference alone 0.605): grown's and one's stay within 0.02 of
  it, wire's within 0.12; apart's have lost 0.08 to 0.13; **the master's two seekers alone score 0.36 to 0.43**, so
  neither is a complete swimmer any more.
- **When shaded** the linked cells of bolted, grown and one score alike (0.373 to 0.374, 57%) and the light they hold
  hardly moves with what their keeper is told: their keeper does nothing there. The master's does.

**Predictions:** 1, 2 and 7 hold (apart fails; wire survives every home start; one is within 0.05 of grown, though
grown beats it). **3, 4, 5, 6 and 8 fail:** K fails; grown does not beat bolted; grown does beat wire; the master beats
grown; and what crosses is more than a switch in every grown champion.

**Cost:** the thirty runs $8.38 (first half $4.08, second $4.30), the test $0.74, from the pods' own times.

## 19. Why the keeper's signal through the core fails when shaded (2026-12-02; a look, written before it ran)

**The owner's word** on D102 C ("Agree on all"): this look first, then the write-up, then a richer master (planned and
put to him with its terms before any run).

**Seen before this was written** (the test's own per-start lives, `docs/data/stage10b/test/`): when shaded, bolted's,
grown's and one's median champions burn on the same 43 of the 100 reporting starts, and so do apart's and the
reference generalist, most of them early (fitness 0.02 to 0.12). The master survives 95 of the 100, and the bar's rule
B11 all of them. So on those starts the keeper's signal through the core saves no one.

**The look** (`experiments/stage10b_look.py --part shade`; the reference; here, free): shaded under the full harm, the
test's starts 51–90, the first three hours of each life. The median champions of grown, bolted, one and the master, the
reference generalist and B11 at its chosen setting; grown, bolted and one also told from the start that they are hurt
(reserve 0.5, damage 0.9), every sense of the body they have told the same. The same at home, for comparison. Each
life's light at its wall, distance from the light's source, damage, beat, the heard keeper's output (the master's mix),
in five-minute bins, and when it dies.

**Expectations:**
- 9. On the starts where they burn, grown's, bolted's and one's keepers do sense the damage: the heard output moves by
  more than 0.1 before the burn.
- 10. Told from the start that they are hurt, grown, bolted and one still burn on most of those starts when shaded, and
  on few at home: what the core hears cannot make a shaded seeker leave the light in time.
- 11. On those starts the master's light at its wall falls within the first half hour, and its mix moves by more than
  0.2.
- 12. B11 leaves: its light at its wall falls below 4 within ten minutes on those starts.

### 19a. What the look found (2026-12-02)

**Ran:** code `7931ae6`, on the reference here, one core beside the governor, 2.5 hours (most of it paused for other
jobs); the test's starts 51–90; data in `docs/data/stage10b/look/shade.json`.

- **When shaded, the cells through the core go to the light's source and stay.** On the 16 of 40 starts where grown's
  median champion burns within three hours, it is 3 cell radii from the source after five to ten minutes, in light of
  4.8 at its wall (the threshold is 4), and burns after 21 minutes. Bolted and one do the same on the same starts; the
  reference generalist burns there too, in 64 minutes.
- **Told from the start that it is hurt, it does exactly the same:** the light at its wall is 4.80 and then 4.72, as
  untold, and it burns on all 16 starts. Its beat is a little stronger (0.24 against 0.19), its course the same.
- **At home the same telling works:** told hurt from the start, grown, bolted and one keep to light of 0.02 to 0.09,
  some 6,500 cell radii from the source, and burn on 0 to 2.5% of the 40 starts on which the reference burns.
- **The master leaves:** on those shaded starts its light falls from 4.6 (five to ten minutes) to 1.4 (25 to 30
  minutes), its mix moves by 0.63, and it burns on 2 of the reference's 32. B11 leaves faster (light 0.6 by half an
  hour, 1,100 cell radii away).
- **The keepers do sense the damage:** grown's heard output moves by 0.42, bolted's by 0.37. One's keeper does not move
  (0.0003): one senses the body in its core, not through its keeper.

**Expectations:** 10, 11 and 12 hold (12 narrowly: B11's light is 3.98 in the five to ten minutes). 9 holds for grown and
bolted and fails for one, whose keeper is not what senses.

**Reading:** when the cell shades itself, its swimmer steers by its lit side, at its wall, and nothing said to its core
turns it away from the light in time; at home, where the body gives no direction, the core decides where it goes and the
keeper's signal works. The master's mix acts on the beats themselves, after the wall, so it can turn the cell away
either way.

## 20. Stage 10c: a richer master (2026-12-02; a plan, before anything is built or run)

**The owner's word** (D102 C, "Agree on all"): a richer master, "one that hears its swimmers, or switches by more than
blending their beats", planned and put to him with its terms before any run.

**What the look says first (D103):** a signal into a swimmer's core cannot turn it away from the light when the cell shades
itself; the master's mix, which acts on the beats, can. So the two richer masters act on what the swimmers do, not on
their cores:

| wiring | what it adds to stage 10b's master | numbers searched |
|---|---|---|
| **masterhears** | the master's four neurons hear both swimmers' cores (a link to each master neuron from each of the 16 core neurons) | 365 |
| **mastershapes** | the mix varies around the wall: at each cilium it is the first master neuron's output plus the second's and third's (less a half) times the cosine and sine of the cilium's angle, kept within 0 and 1 | 301 |

Each is one change from the master, and at its start (no links, the master's neurons at rest) it is stage 10b's master
bit for bit, so it lives the reference generalist's life (to be tested, on both engines).

**The runs:** five of each, the steps variant (the seekers' genes at 0.02, every other gene at 0.3), everything else as
§15; fresh seeds. **The test:** the ten champions on stage 10b's test starts (seed 95; sitting still must match its own,
bit for bit), against stage 10b's bars and stage 10b's master champions on the same starts; the readings as §16 (the
links cut is, for masterhears, its links from the swimmers cut; for mastershapes, its mix held at its lifetime means).

**Criteria:**
- **R1:** masterhears's median champion beats the master's (stage 10b) in mean fitness over the four worlds, the
  interval above 0.
- **R2:** mastershapes's likewise.
- **K':** at least 3 of either variant's 5 champions do the bar's job in all four worlds.

**Predictions (mine):**
1. R1 holds: knowing what each swimmer is doing lets the master time its mix, above all under flicker, where the master
   fell short (0.56 of the gap).
2. R2 fails: one number for the mix already turns the cell away; a pattern adds little.
3. K' fails for both.
4. In masterhears, cutting its links from the swimmers costs its champions at least 0.05 over the four worlds.

**Where it runs, and its terms (to be put to the owner before any launch):** the ten runs on five cpu5c 16-vCPU pods at
$0.56/h, two runs each (a master's run took about 45 minutes), deadlines 2.5 h: worst $7.00, about $4.80 expected. The
test on one pod after them, a 1.5 h deadline: worst $0.84. Together worst $7.84.

**The owner's word on §20's terms** (2026-12-02): "Yes launch". The ten runs launch on the terms above from this commit;
the test's pod after they are in.

### 20a. Stage 10c's outcome (2026-12-03)

**Ran:** ten runs on five cpu5c pods (code `cfced97`; three of the pods found no free host at first and were placed by a
patient relaunch, on the same terms); the test's cells and readings on one pod (`17e0adb`, 29 minutes); the reading
here. Data in `docs/data/stage10b/rich/` and `docs/data/stage10b/test10c/`. Sitting still matched stage 10b's test
bit for bit.

**Median champions** (fitness, surviving, share of the bar's gap), beside stage 10b's master on the same starts:

| wiring | home | flicker | the spot | shaded | mean of the four | its five champions' means |
|---|---|---|---|---|---|---|
| master (stage 10b) | 0.549 (92%, 0.89) | 0.407 (58%, 0.56) | 0.551 (100%, 1.00) | 0.598 (95%, 0.98) | 0.526 | 0.488 to 0.567 |
| masterhears | 0.342 (52%, 0.42) | 0.379 (54%, 0.50) | 0.345 (0%, 0.49) | 0.360 (57%, 0.47) | 0.356 | 0.352 to 0.371 |
| mastershapes | 0.608 (100%, 1.02) | 0.556 (87%, 0.89) | 0.522 (96%, 0.93) | 0.365 (54%, 0.48) | 0.513 | 0.466 to 0.548 |

- **R1 fails:** masterhears less the master −0.170 [−0.196, −0.145]. **R2 fails:** mastershapes less the master −0.013
  [−0.030, +0.004]. **K' fails for both:** no champion of either does the bar's job in all four worlds.
- **Masterhears never came to use the body.** Told any fixed state, or with its senses held at their means, it scores
  0.355 to 0.361, as whole (0.356); what it hears from its swimmers is worth −0.003 to 0.027. It scores as the cell
  with no keeper does (0.353), and like that cell it does not survive the spot.
- **Mastershapes integrates as the master does:** told any fixed state it falls to about 0.22; its mix held at its
  means, to 0.22. It copes when shaded in 2 of its 5 champions (0.617, 0.622), where the master does in 4 of 5.
- **Their seekers alone, without harm,** score 0.37 to 0.43 (masterhears) and 0.27 to 0.42 (mastershapes); the
  reference alone 0.605.

**Predictions:** 2 and 3 hold. **1 and 4 fail:** I expected hearing its swimmers to make the master better, above all
under flicker, and the hearing to be worth at least 0.05; it made it much worse, and was worth nothing.

**Cost:** the runs $4.23, the test $0.36, from the pods' own times.

## 21. Stage 10d: masterhears again, its hearing links started small (2026-12-03; before anything is built or run)

**The owner's word** on D105 C.1: "Let's do that extra hearing check."

**The question:** did hearing its swimmers fail in itself, or because of how the search started (D105 B.1)? In stage 10c
every gene outside the seekers took a first step of 0.3 of its range, so masterhears's 64 links from the swimmers'
cores began large and random.

**One change:** masterhears again with its hearing links' first step at the seekers' 0.02; every other gene as stage
10c's (the master's own genes at 0.3, the seekers at 0.02). The links still start at zero, so the cell starts as the
master, which lives the reference generalist's life. **The same five seeds as stage 10c's masterhears** (10161 to
10165), so each run meets the same training starts as its stage 10c twin: the comparison is paired.

**The test:** the five champions' cells and readings on stage 10b's test starts, as stage 10c's; sitting still must
match bit for bit. Compared with masterhears (stage 10c) and the master (stage 10b), median against median, the
difference of the mean over the four worlds, paired by start.

**Criteria:**
- **H1:** its median champion beats masterhears's (stage 10c), the interval above 0.
- **H2:** it is integrated: told any fixed state, or with its senses held at their means, its champions lose at least
  0.1 on average over the four worlds.
- **R1 again:** its median champion beats the master's.

**Predictions (mine):**
1. H1 and H2 hold: the large first step was the cause.
2. R1 fails: hearing adds nothing over the master.
3. What it hears is worth less than 0.05 (links from the swimmers cut).
4. Its median is within 0.05 of the master's.

**Where it runs:** five runs on cpu5c pods and the test on one, the exact terms put to the owner before any launch.

**The owner's word on §21's terms** (2026-12-03; put to him: five runs on three cpu5c 16-vCPU pods at $0.56/h, deadlines
2.5, 2.5 and 1.5 h, worst $3.64; the test on one, 1 h, worst $0.56): "Yes". The runs launch from this commit.

### 21a. Stage 10d's outcome (2026-12-03)

**Ran:** five runs on three cpu5c pods (`bee6d85`; four slow hosts were held and given back on the way, 12 minutes in
all), the test's cells and readings on one pod (`fb78882`, 34 minutes), the reading here. Data in
`docs/data/stage10b/rich/masterhears-hearsmall-*` and `docs/data/stage10b/test10d/`. Sitting still matched stage 10b's
test bit for bit.

Each run beside its stage 10c twin (the same seed, so the same training starts), mean fitness over the four worlds, and
the readings on starts 51–100:

| seed | stage 10c (hearing started large) | stage 10d (started small) | told it is hungry | told it is full and hurt | senses held | hearing cut |
|---|---|---|---|---|---|---|
| 10161 | 0.352 | **0.496** | 0.230 | 0.205 | 0.227 | 0.464 |
| 10162 | 0.371 | **0.508** | 0.202 | 0.205 | 0.200 | 0.203 |
| 10163 | 0.356 | 0.376 | 0.194 | 0.297 | 0.256 | 0.355 |
| 10164 | 0.353 | 0.347 | 0.353 | 0.353 | 0.348 | 0.348 |
| 10165 | 0.357 | 0.352 | 0.351 | 0.355 | 0.346 | 0.364 |

- **H1 holds:** the median champion (10163, 0.380) beats stage 10c's masterhears by +0.024 [+0.015, +0.033].
- **H2 holds on average:** told any fixed state, or with its senses held, its champions lose 0.12 to 0.15. Two of five
  use the body fully (10161, 10162), one partly (10163), two not at all (10164, 10165).
- **R1 fails:** against the master −0.146 [−0.171, −0.122].
- **What it hears is worth +0.069 on average,** almost all of it in 10162, which falls to 0.203 without it; 10161 uses
  the body and hardly what it hears (0.464).
- **No champion copes when shaded** (0.366 to 0.374), where four of the master's five do.

**Predictions:** 1 and 2 hold. **3 and 4 fail:** what it hears is worth more than 0.05 on average (through one
champion), and its median is 0.146 below the master's, not within 0.05.

**Cost:** the runs $2.06 and the held slow hosts $0.11; the test $0.41.
