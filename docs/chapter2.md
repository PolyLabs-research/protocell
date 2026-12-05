# Chapter 2: a second system, and how it is wired (stages 10a to 10d)

**Written:** 2026-12-02, at the owner's request ("Agree on all", D102 C), from the decisions log (D95 to D103) and the
data under `docs/data/stage10a/` and `docs/data/stage10b/`; stages 10c and 10d added 2026-12-03 (D105, D106); closed
2026-12-05 (D108). It adds no result; each number is from the entry named beside it.

## The question

The first chapter ended with one system doing one job, and a rule of six numbers doing it as well (D94). The
hypothesis is about systems interacting, so the cell was given a second system and a world in which the first cannot
cope alone. The owner's thesis has two parts:

1. **The systems integrate:** the whole does what neither part does, and what each does depends on the other.
2. **How they are wired matters:** systems that grow together in one network do better than finished parts with
   connectors, and better than a master over complete controllers, which "is effectively daisy chaining and the
   network won't learn the relationships" (D85).

## The short answer

| question | answer | where |
|---|---|---|
| is there a world where the right light depends on the cell's own state | Yes: light above a threshold harms, and so does light a full cell cannot store. Under both, a rule that reads the body survives where one that reads only the light does not, in three of four worlds | D95–D97 |
| can a search find a second system that is used | Not as first set up: the cells became timid and their keeper's senses went unused. With larger first steps for the keeper and its links, or a keeper that starts sensing, yes | D99–D101 |
| do the two systems integrate | Yes, by every reading the plan named, in every wiring with a link | D102 |
| does the wiring decide how well they do, as the thesis expects | No. Grown together is level with bolted on and a little ahead of one wire; the master over two swimmers does best, by its swimmers specialising | D102 |
| does a richer master do better | No: one that shapes its mix is level; one that hears its swimmers came to use the body in no run, and in two of five once its hearing started small | D105, D106 |
| why the wirings through the core fail when the cell shades itself | The swimmer then steers by its lit side, at its wall, and nothing said to its core turns it away; the master's mix acts on the beats | D103 |

## 1. A world for a second system (stage 10a; D95–D97)

- **Two harms:** the cave's threshold (light above 4 damages), and overflow (light a full cell cannot store damages it).
  Both off by default; every earlier life is unchanged by them, bit for bit.
- **The cell reduced to its reserve and damage** (exact, by dynamic programming): under the threshold's harm one light
  level held does what the best policy does; under overflow no single level does, and one switch on the reserve is all
  that reduced cell needs.
- **In the simulator,** stage 8's four trained worlds under each harm, with rules that may read the body: under both
  harms together, the best body rule beats the best light-only rule by 0.16 to 0.23 at home, under flicker and when
  shaded, and under the travelling spot a level held by loops is enough (D97). Today's generalists die there: none of
  their lives survive at home, under flicker or under the spot.
- **The owner chose both harms together** (D93).

## 2. The cells (stage 10b; D98)

- **The seeker** is the cell of the first chapter. **The keeper** is four neurons that sense the reserve and the damage,
  with no cilia: it can act only through the seeker.
- **Six wirings,** the same parts with only what crosses changed: apart (nothing), wire (one keeper neuron to the
  core), bolted (keeper and core linked both ways, the seeker held fixed), grown (the same links, everything free),
  one (no boundary: the keeper also reaches the wall and the core senses the body), master (two complete seekers on one
  wall, a third network sensing the body and mixing their beats).
- **Every search starts from the reference generalist** (8219 at 800) set in its wiring, which lives exactly its own
  life until a link grows.

## 3. Two pilots (D99–D101)

- **The first** (grown and apart, the search as stage 8's): both climbed while the harm came in, then stalled at 0.38
  and 0.35 against bars near 0.6. They escaped the burn by becoming timid, and starved under the travelling spot.
  Grown's keeper hardly used what it sensed.
- **A reading before any further run** (D100): the generalist burns by too-bright light, with its reserve far from full,
  so for this cell the damage is the sense that matters. A cell built by hand (the untouched generalist, one keeper
  neuron sensing the damage, one wire) survives where no evolved cell did. But there was no slope toward it from where
  the searches start, and the search's steps were the same small size for every gene.
- **The second** (grown with larger first steps for the keeper and its links; with a keeper that starts sensing; with
  both): each lifted the champion from 0.380 to 0.49 to 0.51, and cutting its senses of the body dropped each to about
  0.18. The thirty runs used the larger steps, with nothing set by hand.

## 4. Thirty runs and the test (D102)

Five runs a wiring, 400 generations each; the test on the reference, the bars chosen on fresh starts.

| wiring | median champion, mean of the four worlds | home | flicker | the spot | shaded |
|---|---|---|---|---|---|
| master | **0.526** | 0.549 | 0.407 | 0.551 | **0.598** |
| grown | 0.507 | 0.591 | 0.539 | 0.526 | 0.374 |
| bolted | 0.502 | 0.553 | 0.541 | 0.542 | 0.373 |
| wire | 0.485 | 0.601 | 0.545 | 0.529 | 0.266 |
| one | 0.467 | 0.545 | 0.447 | 0.501 | 0.374 |
| apart | 0.353 | 0.239 | 0.399 | 0.406 | 0.366 |
| *the bar (best body rule)* | | *0.598* | *0.609* | *0.552* | *0.605* |

- **No champion of any wiring does the bar's job in all four worlds** (K fails). All but the master's fall short when
  shaded; the master's falls short under flicker.
- **The thesis's comparisons (T) fail:** grown is level with bolted, beats wire by 0.022, and is beaten by the master by
  0.019.

## 5. The systems integrate (D102)

| wiring | whole | told it is hungry | told it is full and hurt | links cut | senses held at their means |
|---|---|---|---|---|---|
| grown | 0.505 | 0.207 | 0.286 | 0.193 | 0.215 |
| master | 0.527 | 0.189 | 0.208 | 0.194 (the mix held) | 0.187 |
| apart | 0.356 | 0.356 | 0.356 | 0.356 | 0.356 |

- **The same light, a different state, different behaviour.** Told it is hungry, every linked cell holds brighter light
  by day; told it is full and hurt, dimmer. Told any fixed state, it loses most of its fitness.
- **Neither system does the job alone.** Cut the links, or hold the senses at their means, and every linked cell falls
  below a cell with no keeper.
- **What crosses is graded:** two levels in its place keep at most three quarters of what the links are worth.
- **The master's two swimmers specialised:** alone, without harm, they score 0.36 to 0.43 where the generalist they
  began as scores 0.605. They became parts of one behaviour, switched by the cell's state through the master.
- **One network moved the body's sense into its core:** its keeper's links are worth nothing.

## 6. Why the wirings through the core fail when shaded (D103)

- **Seen in the test's own lives:** when shaded, bolted, grown and one burn on the same starts, and so do the cell with
  no keeper and the untouched generalist; the master survives 95 of 100.
- **A look** (plan §19): on those starts the cells through the core reach the light's source within ten minutes and burn
  in about 21. Told from the start that they are badly hurt, they do exactly the same. At home the same telling keeps
  them in dim light far from the source. The master's light falls from 4.6 to 1.4 within half an hour.
- **Reading:** when the cell shades itself, its swimmer steers by its lit side, at its wall, and a second system that
  speaks only to its core cannot turn it away. The master's mix acts on the beats, after the wall. So the wiring
  matters, though not on the axis the thesis named: what matters is where the second system's signal enters the first.

## 7. Two richer masters (stage 10c; D104, D105)

- **Masterhears** (its master also hears both swimmers' cores) and **mastershapes** (its mix varies around the wall),
  five runs each, tested on stage 10b's starts beside the master.
- **Neither beats the master** (0.526): mastershapes is level (0.513), masterhears far below (0.356).
- **Masterhears never came to use the body:** what it is told, or hears, changes it by at most 0.03, and it scores as the
  cell with no keeper does. My hypothesis: its 64 new links began large and random under the search's first step and
  drowned the body's signal.
- **Mastershapes integrates as the master does,** reaches the bar at home and comes close under flicker, and copes when
  shaded less often (2 of 5 champions, against the master's 4 of 5).

## 8. The master that hears, again, its hearing started small (stage 10d; D106)

- **The same five seeds as stage 10c's masterhears,** one change: its hearing links' first step small.
- **Two of five runs came to use the body** (about 0.50, falling to about 0.20 when told any fixed state), one partly,
  two not at all; in stage 10c none did. So the large first step was part of the cause.
- **It still falls short of the master** (median 0.380 against 0.526), and no master that hears copes when shaded.

## What this does and does not show

- **Shown:** in this cell and world, two systems integrate under evolution: behaviour depends on the cell's state, and
  neither part does the job alone. Evolution learned the relationships across a master's boundary as well as across
  links into a core.
- **Shown, against the thesis as stated:** grown together is not better than bolted on, and a master over two swimmers
  does best. "Daisy chaining" did not happen: the master's parts stopped being complete.
- **Shown, by a look:** what decides is where the second system's signal enters the first. Into the core it works where
  the body gives no direction and fails where the cell shades itself; onto the beats it works in both.
- **Not shown:** that any wiring reaches the best body rule in every world; that the rankings hold in other worlds or
  under other searches; that a richer master, or the master's lead of 0.019, holds up.
- **Designed by hand:** the keeper's senses (what it may sense), the six wirings, the start from a finished generalist,
  and the search's per-part steps (chosen after the pilots).

## Cost and conduct

- **RunPod:** the pilots $0.64 and $0.86; the thirty runs $8.38; the test $0.74; stage 10c's runs $4.23 and its test
  $0.36; stage 10d's runs $2.17 and its test $0.41. Every launch agreed first.
- **This machine:** the economy, the probes, the looks, and the reading of every pod's data.
- **Errors of mine, disclosed where they happened:** a commit made with a failing test, because the command read the
  test run's last lines and not its exit (D100's looks); an expectation that the reserve sits at the brim before a burn
  (it was the threshold's harm); a reading that neither change to the search alone would give a slope (D101); a pilot
  launch delayed by one slow host chosen five times running, mended by holding slow hosts.

## Where the chapter ends (2026-12-05; D107, D108)

The owner agreed (D102 C): this write-up, the shaded-world look (§6), and a richer master (§7); then the hearing check
(§8). All are done, and with them the chapter's wiring experiments. It closed on 2026-12-05 at his word (D107), tagged
`chapter-2`; the reference cells and rules are named in D108 C.

- **What the chapter leaves open:** whether the ranking of the wirings holds in worlds the cells were not trained in,
  and the thesis in its strong form. Every arm here started from a finished swimmer, so grown together was grown onto
  one; neither system was grown from nothing with the other.
- **What follows (D107):** stage 10e, the chapter's champions in the five worlds held back from training, under both
  harms; then both systems grown from nothing.

## After the close: the worlds held back (stage 10e; D109, 2026-12-05)

- **Every champion of the chapter in stage 8's five held-back worlds,** under both harms, with the rules re-chosen there.
  None of the five is shaded.
- **The master's lead is gone:** it is level with grown (−0.009 [−0.022, +0.003]). **Grown together beats bolted on**
  (+0.015 [+0.004, +0.026]) and wire (+0.030). Every linked wiring beats apart.
- **No champion does the body rule's job in more than two of the five worlds,** and none does it where the economy is
  tighter or the light flickers.

