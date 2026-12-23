# Chapter 3, so far: both systems grown from nothing, criticality, where a signal can act, the second system given the senses, and flicker (stages 11 to 16)

**Written:** 2026-12-05, from the decisions log (D107, D110 to D113) and the data under `docs/data/stage11/`; stages 12
and 13 added 2026-12-21 (D115 to D120, `docs/data/stage12/`, `docs/data/stage13/`); stage 14 added 2026-12-22 (D121,
D122, `docs/data/stage14/`); stages 15 and 16 added 2026-12-23 (D123 to D133, D137, D140, `docs/data/stage15/`,
`docs/data/stage16/`). It adds no result; each number is from the entry named beside it.

## The question

Chapter 2 grew every wiring onto a finished swimmer, so "grown together" was grown onto a part (D108 B.3). The thesis in
its strong form says that systems which grow together from the start do better than finished parts with connectors, and
better than a master (D85). Stage 11 grows the seeker and the keeper from random genomes together, in three wirings:
grown together, one network, and a master over two swimmers.

## The short answer

| question | answer | where |
|---|---|---|
| can both systems be grown from nothing in this world | Not with the harm from the start: by generation 400 neither pilot run works. With the world chapter 2's lineage had (no harm for 800 generations, then the harm), yes | D110, D112 |
| does growing together beat building parts first | No. At the same budget every wiring grown from nothing is below its chapter 2 twin, grown together furthest (−0.151) | D113 |
| does grown together beat a master, both from nothing | No. The master beats it by 0.130, and one network beats it by 0.074 | D113 |
| are the systems integrated | Yes, in all three wirings | D113 |
| what does the master grown from nothing build | One complete swimmer and a partner that only modifies it, in every run | D113 |
| do the evolved cells sit near criticality | No. All 60 champions are ordered: their networks' loop gain is 0.03 to 0.80, where 1 is critical | D116 |
| does noise help them | It costs the good cells and helps nine weaker ones, through the body's random turning | D116 |
| does a critical layer between the swimmers and the master help | No: 0.503 against 0.526 with no layer, level with an ordered layer and below an over-driven one | D120 |
| does noise do the layer's job | No across the arm (0.490). In the one cell that relies on its critical layer, matched noise gives back about two-thirds of it | D120 |
| where can a second system's signal act | In every world only at the senses: reversing the sign of what the swimmer senses. No wiring of chapter 2 could reach it | D122 |
| how good is an untouched swimmer with the exact body rule written there | 0.561 to 0.568 on the test, level with the best evolved cell (0.567) and above the typical ones | D122 |
| does a search find and use that place when it is offered | Yes. A keeper of 32 numbers with a valve on the senses, bolted onto the untouched generalist, gives 0.575 to 0.593 in all five runs, against 0.502 for chapter 2's bolted on and 0.561 for the rule written by hand | D132 |
| with that place, does grown together beat bolted on | No: level (+0.001). Four of five grown runs left the swimmer as it was; the fifth never used the valve and scores 0.359 | D132 |
| why does every cell fall short under flicker | The clouds spoil the sense, not the meal: on the senses alone they cost 0.135, on the body alone 0.005, and the journey to the light takes 1.74 times as long. Taking a cloud's sudden jump out of the sense gives back 0.023 of the 0.060 that is lost through it, and eight of nine champions then do the bar's job in all four worlds; most of the rest is dim light lost in the sensors' noise | D137, D140 |

## 1. The first pilot: the harm from the start (D110)

Grown and master from random genomes, the harm eased in right after chapter 1's path (generations 101 to 200). By 400
neither works: each survives half its starts only when shaded, and both die on every start at home. Grown burns there,
the master starves. They had learned neither to follow the light nor to keep out of harm.

## 2. The lineage's schedule (D111, D112)

The amended schedule is the one chapter 2's cells had. Chapter 1's path, then the four worlds without harm to generation
800, then the harm eased in over 100 generations, then full to 1200. The one difference from chapter 2 is the thesis's:
the keeper and the links are there from generation 1. Grown and master both work by the pilot's rule in all four worlds.

## 3. Fifteen runs and the test (D113)

| wiring from nothing | its five runs (mean fitness over the four trained worlds) | median | chapter 2's median |
|---|---|---|---|
| grown | 0.148, 0.302, 0.357, 0.453, 0.488 | 0.357 | 0.507 |
| one | 0.147, 0.307, 0.430, 0.456, 0.472 | 0.430 | 0.467 |
| master | 0.368, 0.428, 0.487, 0.507, 0.530 | 0.487 | 0.526 |

- Grown from nothing against chapter 2's bolted: −0.145 [−0.161, −0.130]. The master from nothing against grown from
  nothing: +0.130 [+0.110, +0.150]. The thesis in its strong form does not hold here.
- The master from nothing is level with chapter 2's bolted cell (−0.016 [−0.034, +0.002]).
- In the five held-back worlds the order is the same.
- All three wirings are integrated: told a fixed state, or with their senses held, they lose 0.10 to 0.25.
- Every master grown from nothing has one complete swimmer (0.44 to 0.60 alone; corrected 2026-12-06) and one that is not (about 0.09 alone).

## 4. Where the evolved cells sit, and what noise does to them (stage 12; D115, D116)

The owner's hypothesis: criticality will help the cell, and it will help by introducing noise. A look first, at the
sixty champions of chapters 2 and 3 and the reference generalist.

- **Every champion is ordered.** A network's loop gain is 1 at the critical point; theirs lie between 0.03 and 0.80.
  Closeness to 1 goes with neither fitness nor how varied a cell's outcomes are.
- **With all noise off, 29 champions do better and 9 do worse.** The nine are weaker cells (no links, masters that never
  came to use the body, runs from nothing), and what they rely on is the body's random turning. None of the 35
  champions of chapter 2's stronger wirings needs noise.

## 5. A critical layer, and noise in its place (stage 13; D117 to D120)

A fixed random layer of 32 neurons between the master's two swimmers and the master, with a readout to the master that
starts silent; and the same place filled by noise matched to the critical layer's output. Five arms, five runs each, as
stage 10b's master runs.

- **The plan's first settings did not make the regimes they named** (amendment A1): in operation all three were
  ordered, and a layer of this kind limits itself near a loop gain of 1. The critical layer was calibrated to operate at
  0.99, the ordered one at 0.54, and the third arm became an over-driven layer (0.21, most of its neurons pinned).
- **Medians in the trained worlds:** no layer 0.526, ordered 0.509, critical 0.503, over-driven 0.523, noise 0.490.
  The critical arm is below no layer (−0.023 [−0.039, −0.006]); noise is below both.
- **Few champions use their layer.** One critical champion does (0.477, and 0.194 with its readout cut); with matched
  noise in the layer's place it keeps about two-thirds of what the layer is worth.
- **A trade between worlds:** the ordered, critical and noise arms' median cells do better under flickering clouds
  (+0.12 to +0.13) and much worse when shaded (−0.22), where the plain master's lead came from.

## 6. Where a signal can act, and what can be read (stage 14; D121, D122)

Two looks on cells already made, with no search. Their methods are borrowed from the owner's Geometric AI research:
write a signal known to be right at each place it could enter, and fit linear readers on recorded states.

- **The sockets.** The body rule's exact decision, "go dim", was written into the untouched generalist at five places.
  Only the senses act in all four worlds: reversing the sign of what the wall takes in. A wire to the core or a constant
  at the wall fails when the cell shades itself; the beats act only under the spot and when shaded.
- **On the whole test** the generalist written this way scores 0.561, and the best generalist 0.568, against 0.179 and
  0.165 untouched, 0.567 for chapter 2's best cell and 0.526 for its median master. They do the bar's job in three
  worlds and fall short under flicker, as every evolved cell does.
- **The readers.** Whether the cell is shaded reads from anything (98% or more). Which of the four worlds reads about
  four times in five with ten minutes of memory, from plain summaries of the light as well as from the cell's states.
- **What it means for chapter 2:** its wirings all lacked the one place where the signal works everywhere. The keeper
  could add to the core or the wall, or mix in another swimmer's beats; it could not change what the swimmer senses.

## 7. The second system given the senses (stage 15; D123 to D132)

One new thing: a valve. What the wall takes in is multiplied by a number from +1 through 0 to −1, set by the keeper's
first neuron; nothing else crosses between the keeper and the swimmer. Two arms, five runs each, searched as chapter
2's were: bolted on (only the keeper's 32 numbers, the swimmer the untouched generalist) and grown together (all 167).

| | mean on the test | where |
|---|---|---|
| bolted on with the valve, five champions | 0.575 to 0.593 (median 0.589) | D132 |
| grown together with the valve, five champions | 0.589 to 0.594 in four, 0.359 in one (median 0.589) | D132 |
| the generalist with the rule written by hand | 0.561 | D122 |
| chapter 2: bolted median, grown median, best cell | 0.502, 0.507, 0.567 | D102, D108 |
| the body rule's bars, their mean | 0.591 | D122 |

- **The search finds and uses the place:** bolted on with the valve beats chapter 2's bolted on by 0.086 [+0.067,
  +0.107] and the hand-written rule by 0.027 [+0.020, +0.034].
- **Grown together is level with bolted on:** +0.001 [−0.006, +0.008]; in the held-back worlds +0.008 [−0.000, +0.017].
- **Two champions, one in each arm, do the bar's job in all four trained worlds,** the first cells to. The others are
  above the bar at home, under the spot and when shaded, and short of it under flicker.
- **In the five held-back worlds** the valve's cells score 0.511 to 0.555 (the failed run 0.339), against 0.508 for the
  hand-written rule and for chapter 2's best cell, and 0.577 for the bars. None does the bar's job in all five.
- **The valve is used in grades:** below 1 for about a third of the day, reversed for 8% to 10%. Shut out, or with
  the keeper told a fixed state, each cell falls back to the untouched generalist's 0.18.
- **Left free, the search mostly rebuilt bolted on:** in four grown runs the swimmer alone is still the reference
  generalist (0.601 to 0.607 against 0.605). In the fifth the valve is never used and the swimmer changed instead.
- **Of seven predictions five hold.** The two that fail: the search beat the hand-written rule by more than I allowed,
  and one grown run's swimmer did not stay a swimmer.

## 8. Where the light is lost under flicker (stage 16; D133, D137)

A free look at cells already made: the nine champions that use their valve, the hand-written generalist and the two rules,
under four skies (clouds on the senses and the body, on one of them only, and none).

- **The loss is the senses'.** Against a clear sky the nine lose 0.065 [0.048, 0.084]. With the clouds on the senses only
  they lose 0.135; on the body only, 0.005. They take 1.44 hours to reach the light, against 0.83 under a clear sky.
- **The clouds also shield.** On the senses only, 28% of the lives burn, in a clear sky's light: a cell whose sense keeps
  jumping cannot hold its distance. In the world as it is the same clouds shade the body, and 3% burn.
- **Those that starve** began in 19 of the 100 starts. About half die in the morning before they reach the light; the other
  half reach it, feed too little, and die at the end of the night after.
- **The mends tried fail, and half of the test was not fair.** Four ways to change the sense were tried on the hand-written
  generalist, and none helps. But two of them also took away the steady reading by which a cell knows the dark and rests.
- **A fairer test found a mend, in part** (D140). When the wall's light jumps from one tick to the next, let the level it is read
  against jump with it. The hand-written generalist gains nothing by it, but the nine champions rise by 0.023 [+0.015,
  +0.032] under flicker, all of them, and nothing changes in worlds without clouds. **Eight of the nine then do the bar's job
  in all four trained worlds.** They no longer burn there.
- **Most of what is left is dimness:** a cloud cuts the light to 0.3 and the sensors' noise stays. With the noise off, 0.009 of
  the 0.037 is left. No rule for the level gives that back.
- **Of eight predictions four hold,** one of them by its letter only; of the fairer test's six, two.

## What this does and does not show

- **Shown:** in this cell, world and search, building both systems together from the start gives worse cells than
  growing one part first, in every wiring. The wiring that does best from nothing grows a part first by itself.
- **Shown:** evolution here left every cell ordered, and a layer held at the critical point between the swimmers and
  the master does not help; nor does matched noise in its place.
- **Shown:** the place a second system needs is the swimmer's senses, and an exact rule writing one number there makes
  a chapter 1 swimmer as good as the best cell evolved since.
- **Shown:** offered that place, a search finds and uses it, better than the rule written by hand; the cells it gives
  are the best of the project and sit at the mean of the body rule's bars. Grown together is then level with bolted
  on, and less sure.
- **Shown:** under flicker the clouds cost what they cost through the senses; the food they take away costs next to nothing.
- **Not shown:** why the grown runs fail more often, here or from nothing; how to close the rest of the gap under flicker, or what a search
  given the mend would do; a
  master or chapter 2's other wirings with this place; a valve of another form; whether another search (per-part
  steps, a larger population, more generations) would change the order; anything beyond five runs a wiring;
  criticality anywhere else in the cell, or as power laws (the networks are too small); noise put into the cell's
  beating directly.

## Cost

Stage 11: the first pilot $0.58; the amended pilot $2.31; the other thirteen runs about $11.40; the test $0.60. Stage
12 ran here. Stage 13: the pilot about $1.50, the other eighteen runs about $14, the test about $1.10. Stage 14 ran
here. Stage 16 ran on one pod beside stage 17's look (chapter 4), about $0.37 for both. Stage 15: $6.71 (the pilot $0.85, the other eight runs $4.80, the last pod's three launches $1.06), against $5.32
first stated: the second launch overspent its stated worst by $1.44 (D126). Every launch agreed first.
