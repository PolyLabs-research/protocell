# protocell

A single cell whose wall and brain are one neural network, evolved to manage light.

The cell's wall is a ring of neural nodes daisy-chained in a closed loop; each node senses the light at its place on
the membrane, beats a cilium, and connects both ways into a small central network. Wall and core are one recurrent
network. Light is food, too much light harms, and the cell has to find and hold a good place in it. The wiring is
evolved, as a single cell's is.

The project tests, from first principles, the hypothesis that behaviour emerges from the interaction of parts:
starting with the simplest organism and few parts, each understood, and adding complexity only when a test needs it.

- `docs/plan.md`: the plan and its stages
- `docs/decisions.md`: the decisions log (D1, D2, ...)
- `docs/chapter2.md`: chapter 2, stages 10a to 10d: a second system that senses the cell's own state, wired six ways
- `docs/chapter3.md`: chapter 3 so far, stages 11 to 16: both systems grown from nothing; criticality and noise; where a second system's signal can act; the keeper given the senses; flicker
- `docs/chapter4.md`: chapter 4 so far, stage 17: a second lifeform that lives by catching the first
- `docs/stages-4-5.md`: stages 4 to 9b written up: the cells that beat the simple rules first tried, how far that travels, the rule read from them that matches them, and where the first chapter ends
- `docs/prereg/`: a preregistration before every build and run
- `docs/determinism.md`: what is claimed about reproducibility, and the rules

**Status:** stage 0 built and checked (D2). The cave pool, the world from stage 1 on, built and checked (D4, 2026-11-01): a south-facing
cave's pool on a 24-hour cycle, at a 1 s tick, with damage and the sun's sweep as switches. All four configurations pass
K1–K7 after one amendment to the damage reflex's rule (`docs/prereg/cave.md` §17; `docs/data/cave/`). The owner's decisions
(D5): the cave is stage 1's world, evolved in day first, both spoke modes, fitness as the bar. Stage 1 ran (D7, 2026-11-02): evolution
in the cave's day configuration on RunPod, three runs per spoke mode. Every champion survives, but none reaches the
reflex's fitness (the best falls 0.011 short), and every one depends on its core, the core's recurrence and the ring's
links. Stage 1b (D9): holding any of those parts at
its average also breaks every champion, so each part's moment-to-moment signal matters. Stage 3a (D10): the translucent cell's
world passes every check; without shading the reflex survives a third of its starts, while a cell that compares
its light over time (B5) survives all of them. Stage 3b (D11): comparing over time
evolved only sometimes and partly (the best champion recovers 39% of what memory is worth over the reflex), and its
best form scores far below B5. Stage 3c (D14): the uniform cell reads the light's direction with
its ring, confirmed by changing what it senses; neither stage 3b champion compares over time (D11 corrected). Stage 4's
probes (D16): changing light alone leaves no room above the simple rules, a tighter economy does. Stage 4a (D17):
that world passes its checks. Stage 4b's pilots (D18, D19): this search does not
reach a working cell there, even one change at a time. Stage 4c's pilot (D20): CMA-ES, a stronger search, does no
better; neither search makes a working cell thrifty. The thrift probe (D22): the working cells die mainly by finding
too little light, about half of B8's, not by spending. Stage 4d (D23): a cell fitted to B8's beats by CMA-ES stalls at a
match of 0.31 and does not carry B8, which leaves open whether the cell could. Stage 4e (D25): cells written by hand in both modes
do not carry B8 either; the notebooks point at the cell's wiring (it senses only through its beats and has no gain
control). Stage 5 (D26): a cell that senses light relative to its recent level. Stage 5b (D27): written by hand on that cell, a fourier1 cell carries B8 on fresh starts, narrowly (0.909 of the gap, interval 0.850–0.965), and a uniform cell partly (0.618). Stage 5c (D28, D29): a search that starts at that hand-written cell and moves each gene about 1% finds cells that beat B8 on fresh starts in 2 of 3 runs (0.593 and 0.610 against 0.557), the first result for the hypothesis's strong sense, from a designed start. The explaining probe (D31): the search retuned the hand-written mechanism, mostly the core's links, into a cell that crosses the dark about twice as fast and holds a rising run more firmly. Stages 4 to 8 are written up in `docs/stages-4-5.md`. Stage 6 (D33): evolution from random genomes on that cell, in fourier1 mode, finds a cell that does B8's job in 2 of 3 runs, and one of them beats B8 (0.588 against 0.538); the uniform mode still fails. Stage 6b (D37): five more such runs at 400 generations: 4 of 5 do B8's job and 2 of 5 beat it (the best scores 0.642 against 0.558), and every run is better at 400 generations than at 200. Stage 7 (D40): in six worlds they never saw, the cells match each world's best simple rule where the world is like home and mostly fail where it is not (flickering clouds, a circling spot, self-shading); one evolved cell holds up in all of them. Stage 8 (D42): evolved from random genomes in four of those worlds at once, one run in five gives a generalist, a cell that does the best simple rule's job in eight of nine worlds and beats it in five, two of them worlds it never met. The reading of that cell (D45): where its body gives no direction it swims in circles, and where it shades itself it steers by the shading; the same network does both. Next (D46): whether a generalist emerges in more than one run of five, run on the owner's laptop in place of RunPod. For that the searches have a second engine, the compiled life (D47–D49): the reference's model as compiled scalar code, checked against the reference and 11.7 times faster on a core, so a stage 8 generation takes seconds on a few cores. Stage 8b (D50, D58), made on it on pods for $3.74: carried on to 800 generations, three of stage 8's five runs are generalists and all five are better; of ten fresh runs five give a generalist; every generalist also copes with worlds it never met. All three criteria hold, two of them exactly at their bar. Stage 8c (D63): thirty more fresh runs to pin the rate. Seven give a generalist, so over all 45 runs the rate at 400 generations is 29% (18% to 43%), about three runs in ten and not a half; eight more fall just short under flicker alone. Stage 8d (D69): carried on to 800 generations, all eight of those become generalists, well over the line, and one of four runs that did not follow the spot does; the other three still do not. The near-misses move as the generalists do (D66). The circlers swim faster while the light they feel rises, at the same turning per distance (D75, D77); that alone moves no circle (corrected in D84). They climb by dwelling (D89): the path turns more slowly while the cell heads for the light, because the pattern of its beating travels round the wall against the body's turn. Stage 8e (D79): all thirty of stage 8c's runs carried on to 800 generations, 19 give a generalist, 63% (46% to 78%), against 7 at 400. Every run that followed the spot at 400 is one, and 4 of the 15 that did not now follow it, none of which circled at 400, so circling at 400 does not foretell it. Stage 9 (D83): a fifth simple rule, B9 (swim faster while the light rises), tuned per world, is level with the nineteen generalists at home and comes within a tenth of them in eight of the nine worlds; under the travelling spot no setting of it survives, and there and under the slow spot every generalist beats every rule tried. No single setting of any rule covers the four trained worlds, as each generalist does. The champions made at home do not beat B9 there either: the best, 6402, is level with it (D88). Stage 9b (D92): the generalists' own way of climbing, written as a rule of six settings (B12: loops that turn more slowly while the light rises) and tuned per world, reaches the median generalist in all four trained worlds, the spot among them, and is the best rule in eight of the nine worlds; under the spot 5 of the 19 generalists still beat it, and in seven worlds none does. So these cells do not do better than every simple rule; the rule that matches them was read from them. One setting of it would count as a generalist, and each evolved generalist sits a little above that one setting. The first chapter, one system with one job, is closed (D94; tag `chapter-1`). Next (D85, D93): a second system that manages the cell's reserve and damage, wired to the first in six ways. Chapter 2 (D95–D108, `docs/chapter2.md`): in a world where light above a threshold harms and so does light a full cell cannot store, a second system, a keeper that senses the cell's reserve and damage, was wired to the generalist six ways and searched from it. The two systems integrate in every wiring with a link: the cell's behaviour depends on its state, and neither part does the job alone. The wiring does not rank as expected: grown together is level with bolted on, and a master over two swimmers does best, its swimmers specialising; no wiring does the best body rule's job in all four worlds. The second chapter is closed (D108; tag `chapter-2`). In the five worlds held back from training (stage 10e, D109) the master's lead is gone and grown together beats bolted on, by a little; no champion does the body rule's job where the economy is tighter or the light flickers. Chapter 3, stage 11 (D110–D113, `docs/chapter3.md`): both systems grown from random genomes together, in the world chapter 2's lineage had. Every wiring grown from nothing is below the same wiring grown onto a finished swimmer, grown together furthest. A master over two swimmers is best from nothing, and it grows one complete swimmer and a partner that modifies it. Stage 12 (D116): every evolved cell is ordered, far from criticality, and noise helps only weaker cells, through the body's random turning. Stage 13 (D120): a layer held at the critical point between the master's swimmers and the master does not help (0.503 against 0.526 with no layer), and matched noise in its place does no better. Stage 14 (D122): two looks with no search. The one place where a second system's "go dim" acts in every world is the sign of what the swimmer senses, which no wiring of chapter 2 could reach; an untouched chapter 1 generalist with the exact body rule written there scores 0.561 to 0.568 on the test, level with the best evolved cell. Stage 15 (D132): the second system given that place, a valve on the senses set by a keeper of 32 numbers. Bolted onto the untouched generalist it gives 0.575 to 0.593 in all five runs, above every cell of chapter 2 (best 0.567) and the rule written by hand (0.561), and at the mean of the body rule's bars (0.591); two champions are the first to do the bar's job in all four trained worlds. Grown together is level with bolted on (+0.001), and one of its five runs fails. The thesis in its strong form does not hold here. Stage 16 (D137): a look at flicker, the one world where every cell falls short: the clouds spoil the sense, not the meal. Letting the level the light is read against follow a cloud's sudden jump (D140, one change by hand) lifts all nine champions there, and eight of them then do the bar's job in all four trained worlds; most of the rest is dim light lost in the sensors' noise. Stage 17 (D138), chapter 4: a second lifeform, the same cell living by catching the first. With a nose for the light-eaters it lives, comfortably in three worlds of four, and eats nearly all of those that cannot smell it; an exact alarm that turns them from its scent early, in the light's place, saves enough of them to starve it.

## Running

    uv venv --python 3.11 .venv && uv pip install --python .venv/bin/python -e ".[dev]"
    .venv/bin/python -m pytest -q
    .venv/bin/python -W error::RuntimeWarning -m experiments.stage0 --workers 16   # stage 0's checks, from a clean tree
    .venv/bin/python -W error::RuntimeWarning -m experiments.cave --config all --workers 16   # the cave's checks (about 95 min)

## The compiled life, and another machine

The searches can run on a second engine, `protocell/fast.py`: one cell's life as scalar code, compiled by Numba for
the CPU or for an Nvidia GPU (`docs/prereg/fast.md`). It is the reference's model with the reference's own noise; the
library functions differ in a last bit, so single lives part and the distributions do not. Every test and reported
number is still made by the reference.

    uv pip install --python .venv/bin/python -e ".[dev,fast]"    # the CPU; ".[dev,gpu]" adds an Nvidia GPU (it needs NVIDIA's driver only)
    .venv/bin/python -m experiments.fastcheck --part same        # the same bits as the reference, under the C library's maths
    .venv/bin/python -W error::RuntimeWarning -m experiments.fastcheck --part agree   # the same outcomes on fresh starts (about 45 min)
    python laptop.py                                             # on another machine (Windows, Linux or macOS): set up, test, time the CPU and the GPU if there is one

## Watching a cell

    .venv/bin/python -m tools.replay --config burn --start 51 --cells b0 b2r b2rr
    xdg-open replays/burn-start51-B0-B2r-B2rr.html

A replay reruns up to three cells from one start of the cave pool, with the checks' code, seed and noise, and writes
a page that plays their lifetimes back: the pool with its light and each cell's track, the chosen cell's body (the
light at each wall node, each cilium's beat, the core's activity), and the reserve and damage over the lifetime.
`.venv/bin/python -m tools.replay --help` lists the cells: the baselines, the cave's random genomes, and genomes from
a `.npy` file (stage 1's evolved cells). Replays go to `replays/`, which git ignores. A link ending `#h10` opens a
replay ten hours in.

`docs/network.html` shows the network's structure: who connects to whom, the mask, which number of the genome sets
which weight, and one tick of the dynamics. It is generated from the code; regenerate it after any change to the
cell with `.venv/bin/python -m tools.network_doc`.

## Running on RunPod

Stage 1's runs go on RunPod CPU pods (docs/prereg/stage1.md §13), under the chess project's lifecycle library: the
pod's deadline watchdog, the sweeper timer on this box, the budget check and the ledger. The owner confirms the
flavour, the rate ceiling, the hours and the worst cost before every launch.

    .venv/bin/python cloud/cpu_pod.py launch --tag protocell-pilot --flavor cpu5c --vcpu 32 --hours 4 --max-rate 2.24   # dry run; --yes creates it
    (cd ~/Documents/dev/chess && .venv/bin/python scripts/runpod_pod.py wait-ssh POD_ID)
    bash cloud/stage_pod.sh POD_ID     # pushes this commit, installs, runs the tests, measures the cost a tick

The chess tool's `status`, `ssh`, `push`, `pull` and `terminate POD_ID` work on any `taz-` pod. Never use its
`terminate --all-ours` here: the chess project's own pods carry the same prefix.

## The code

The package: `protocell/config.py` (every preregistered number: `STAGE0`, and `CAVE` at a 1 s tick), `world.py` (the
dish, stage 0's spot and lamp, the cave's mouth with its day and sweep, the starts and their phases), `cell.py` (the
genome, the topology mask, the two spoke modes, the CTRNN's step), `motion.py` (the cilia), `energy.py` (with damage
and the cave's matched reserve), `sim.py` (a whole population at once; the baselines and the network cell as
controllers; keyed noise; an observer for replays). `experiments/stage0.py` and `experiments/cave.py` run the checks
and write their tables, `summary.json` and `manifest.json` to `docs/data/stage0/` and `docs/data/cave/`.
