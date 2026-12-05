# The plan: a single cell that manages light

**Agreed:** 2026-11-01, by the owner ("agree on all"), after the quantum-rat project's part 2 had three times failed to
test what it was built to (quantum-rat `docs/decisions.md` G58, G60, G62). There a whole of thirteen parts, each tuned
on its own, produced results through interactions no one had looked at in advance: the body's motor noise found the
food, a smell field covered two thirds of the floor, a measure could not register memory's benefit. This project starts
from first principles instead: the simplest organism, few parts, each understood, and complexity added only when a test
needs it. The hypothesis is the same: behaviour emerges from the interaction of parts.

## The organism

A single cell whose wall and brain are one neural structure.

```
          o — o — o
        /     |     \          o   wall node: senses light, beats a cilium
       o    ┌───┐    o         —   ring links: each node to its two neighbours (a closed loop)
       |  — │ C │ —  |         C   core: a small recurrent network
       o    └───┘    o         every wall node ↔ core, both ways
        \     |     /
          o — o — o
```

- **One network.** Wall nodes and core neurons are neurons of one continuous-time recurrent network (a CTRNN; Beer
  1995), with one weight matrix and a mask that allows only the ring's links, the spokes to and from the core, and the
  core's own links.
- **The wall senses and moves.** Each wall node receives the light at its place on the membrane and drives a cilium.
  The core steers by feeding back into the wall: sensing, integrating and moving are one loop.
- **Repeated membrane units.** Every wall node has the same wiring, tiled around the ring.
- **Low Reynolds number.** At a cell's scale there is no momentum: velocity is proportional to the summed push of the
  cilia, rotation to their summed torque.
- **Light is food, and too much light harms.** Energy comes from light absorbed, saturating as photosynthesis does;
  resting and beating cost energy; light above a threshold damages, and damage is repaired slowly. Death comes at zero
  energy or full damage. The cell must manage its exposure, not only maximise it.

## How it is optimised

**Evolution first.** Single cells are wired by evolution, not taught. A population of cells, each scored on its lifetime
energy over several light layouts, evolves the network's weights. Learning within a lifetime comes later, possibly by
evolving the learning rule. Gradient-based training only as a performance ceiling, if at all.

## Lessons carried over from quantum-rat

1. **Baselines before any optimisation:** a cell that does not move, a randomly wired cell, and a hand-wired reflex
   cell (each node's light drives its own cilium). The network matters only where it beats the reflex.
2. **The world's geometry and economy are checked before anything runs:** the light's difference across one cell
   body against the sensor noise, the distance to the light against the lifetime, whether moving pays at all.
3. **Every source of randomness is listed and can be switched off on its own.**
4. **For an agent in balance, effort per unit of light is measured beside the light gained.**
5. **The same discipline:** a preregistration before every build and run, design probes on fresh seeds, a decisions
   log, bit-for-bit determinism, runs from a clean tree with numerical warnings as errors.

## Stages (each ends with the owner's go or stop)

| stage | question | what decides it |
|---|---|---|
| 0 | The repository, CI, determinism, the physics, the light fields, energy, the baselines | Moving pays; the light can be sensed and reached; the reflex cell's score is known (`docs/prereg/stage0.md`) |
| 1 | Light seeking: does an evolved cell beat the reflex cell, including on layouts it never saw? | Removals: cut the ring links, open the loop, remove the core, remove the core's recurrence |
| 2 | Light management: with damage, does it hold position at the safe edge? | Time at the optimum against the baselines |
| 3 | Shallow gradients, too faint to sense across the body: does comparing over time evolve? | Removing the core's recurrence should break it |
| 4 | Changing light (day and night, moving spots); learning within a lifetime | The owner's call when we get there |

## Compute

Python 3.11 and numpy, as quantum-rat. Each cell is small (16 wall nodes and 8 core neurons to start), so a whole
population is simulated at once in numpy arrays, and populations or seeds spread over the machine's cores with a process
pool. No GPU is needed. RunPod only if runs grow, with the cost confirmed by the owner before every launch.

## As it ran (added 2026-11-30, at the close of the first chapter; D94)

The table above is the plan as agreed on 2026-11-01. What happened to each stage:

| stage | what happened | where |
|---|---|---|
| 0 | Done: the dish, the physics, the baselines, the checks | D2 |
| the cave | Added: a cave's pool on a 24-hour cycle became the world from stage 1 on | D3–D5 |
| 1 | Done: every evolved champion survives, none reaches the reflex; every part matters | D6–D9 |
| 2 | **Deferred, and never run in this chapter** (D8). Damage has been off since stage 4. It becomes the second chapter | D8, D85 |
| 3 | Done: comparing over time evolved only partly; the cell reads the light's direction with its ring | D10–D14 |
| 4 | Became a different question: a world in which the simple rules leave room (4a), and whether evolution reaches a working cell there (4b–4e: no, as the cell was built) | D16–D25 |
| 5 | Added: one change to the cell, sensing light relative to its recent level; a hand-written cell, then a search from it | D26–D31 |
| 6 | Added: evolution from random genomes on that cell | D33, D37 |
| 7 | Added: worlds the cells never saw | D40 |
| 8 | Added: evolution in four worlds at once, its rate, and what more time gives (8, 8b–8e) | D42–D79 |
| 9 | Added: stronger bars. A fifth rule (9), the home champions against it, how a circle climbs, and the rule read from that (9b) | D80–D92 |

- **Learning within a lifetime** (the plan's stage 4) has not been started.
- **Compute** changed: the searches run on a compiled engine (D47–D49) and on RunPod pods, each launch confirmed by the
  owner; every test and reported number is still made by the reference simulator on one core here.
- **Where the chapter ended:** `docs/stages-4-5.md`, "Where the chapter ends".

## The second chapter (the owner's direction; D85, D86, D93)

A second system that manages the cell's own state, its reserve and its damage, and acts only through the first. The
two are to integrate, and how they are wired is the experiment: no links, one wire, bolted on, grown together, one
network, and a master over two complete swimmers. The world is one in which the right light depends on the cell's own
state (stage 10a): light above a threshold harms, and so does light a full cell cannot store. Each stage still ends with
the owner's go or stop.

## The second chapter as it ran (added 2026-12-05, at its close; D108)

| stage | what happened | where |
|---|---|---|
| 10a | Done: the world. Light above a threshold harms, and so does light a full cell cannot store; under both, a rule that reads the body is needed in three of four worlds | D95–D97 |
| 10b | Done: the keeper, wired six ways, thirty runs from the reference generalist. The systems integrate in every wiring with a link; the master does best, grown together is level with bolted on; no wiring does the best body rule's job in all four worlds | D98–D102 |
| the shaded look | Done: the wirings through the core fail when shaded because the swimmer steers by its lit side at its wall; the master's mix acts on the beats | D103 |
| 10c, 10d | Done: two richer masters (one that hears its swimmers, one that shapes its mix), and the one that hears again with its hearing started small; neither beats the master | D104–D106 |

- **Every arm started from a finished swimmer,** so grown together was grown onto one. Next (D107): the chapter's
  champions in the five worlds held back from training (stage 10e), then both systems grown from nothing.
- **Learning within a lifetime** and **more than one cell** (D85) have not been started.
- **Where the chapter ended:** `docs/chapter2.md`, "Where the chapter ends".
