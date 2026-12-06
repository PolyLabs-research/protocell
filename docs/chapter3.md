# Chapter 3, so far: both systems grown from nothing (stage 11)

**Written:** 2026-12-05, from the decisions log (D107, D110 to D113) and the data under `docs/data/stage11/`. It adds no
result; each number is from the entry named beside it.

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

## What this does and does not show

- **Shown:** in this cell, world and search, building both systems together from the start gives worse cells than
  growing one part first, in every wiring. The wiring that does best from nothing grows a part first by itself.
- **Not shown:** why the grown runs fail more often; whether another search (per-part steps, a larger population, more
  generations) would change the order; anything beyond five runs a wiring.

## Cost

The first pilot $0.58; the amended pilot $2.31; the other thirteen runs about $11.40; the test $0.60. Every launch
agreed first.
