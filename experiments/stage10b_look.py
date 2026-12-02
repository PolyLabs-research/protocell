"""Looks at stage 10b's pilot before any further run (docs/prereg/stage10b.md §13). Not results.

  ``files``   where the searches went, from the runs' own files: how far each block of the genome moved, the search's
              learned step for each block, the training scores as the harm came in, each world's validation.
  ``lives``   what the reference generalist and the two champions do, every tick, on fresh starts under the full harm.
  ``switch``  the grown champion with its keeper's signal to the core let through only while the cell is full or hurt.

    .venv/bin/python -W error::RuntimeWarning -m experiments.stage10b_look --part files
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

import numpy as np

from experiments import stage8, stage10b
from protocell import cell, fast, keeper
from protocell.cmaes import Strategy
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import BURNT, Network, simulate
from protocell.rng import stream
from experiments import stage10a
from protocell.world import clamp, daylight, mouth_position, sample_starts

SEED = 93  # fresh
PILOT = {"grown": 10001, "apart": 10002}
DEFAULT_OUT = stage10b.DEFAULT_OUT
TRAINED = stage10b.TRAINED
SWITCH_GRID = {"full": (0.9, 0.98), "band": (0.02, 0.1), "hurt": (0.2, 0.5), "scale": (1.0, 2.0)}
AVOID_SEED, AVOID_HOUR, AVOID_POPULATION, AVOID_GENERATIONS, AVOID_STEP = 94, 3600, 32, 40, 0.3
# a hand-set sense for the wire's one keeper neuron: its weights from the reserve and the damage, and its bias. With
# the damage alone it is half on at damage 0.1, 0.2, 0.3 and 0.5; with the reserve too, half on when full at 0.1 and 0.2.
HAND_SENSES = ((0.0, 8.0, -0.8), (0.0, 8.0, -1.6), (0.0, 8.0, -2.4), (0.0, 8.0, -4.0), (8.0, 8.0, -8.8), (8.0, 8.0, -9.6))


def champion(out_root: Path, wiring: str) -> np.ndarray:
    return np.asarray(json.loads((out_root / "pilot" / f"{wiring}-{PILOT[wiring]}" / "champion.json").read_text())["genome"], dtype=np.float64)


def rows_of(path: Path) -> List[Dict[str, str]]:
    with path.open() as f:
        return list(csv.DictReader(f))


# --- files ------------------------------------------------------------------------------------------------------------------

def gene_groups(cfg: Config, mode: str) -> Dict[str, np.ndarray]:
    """The genome's genes by what they are: the seeker's, and the keeper's block split into its parts."""
    lay = keeper.layout(cfg, mode)
    idx = {name: np.arange(sl.start, sl.stop) for name, sl in lay.blocks.items()}
    k = idx.pop("keeper")
    q = keeper.KEEPER * keeper.KEEPER
    idx.update({"keeper's own links": k[:q], "keeper's biases": k[q:q + keeper.KEEPER], "keeper's time constants": k[q + keeper.KEEPER:q + 2 * keeper.KEEPER],
                "keeper's senses of the body": k[q + 2 * keeper.KEEPER:]})
    return idx


def files_look(out_root: Path) -> Dict[str, Any]:
    ref, out = stage10b.reference_genome(), {}
    for wiring in PILOT:
        mode, cfg, run = "k-" + wiring, stage10b.world("home", wiring), out_root / "pilot" / f"{wiring}-{PILOT[wiring]}"
        lo, hi = cell.genome_ranges(cfg, mode)
        start = keeper.embed(cfg, mode, ref)
        with np.load(run / "checkpoint.npz", allow_pickle=False) as z:
            step = float(z["sigma"]) * np.sqrt(np.diag(z["C"]))  # the search's last step for each gene, as a share of its range
        moved = {"champion": (champion(out_root, wiring) - start) / (hi - lo), "last mean": (np.load(run / "mean.npy").reshape(-1) - start) / (hi - lo)}
        blocks = {}
        for name, i in gene_groups(cfg, mode).items():
            blocks[name] = {"genes": int(i.size), "last_step": float(step[i].mean()),
                            **{f"{who}_rms": float(np.sqrt(np.mean(m[i] ** 2))) for who, m in moved.items()},
                            **{f"{who}_largest": float(np.abs(m[i]).max()) for who, m in moved.items()}}
        hist = rows_of(run / "generations.csv")
        spans = [(a, a + 9) for a in range(1, 100, 10)] + [(101, 150), (151, 200), (201, 300), (301, 400)]
        training = [{"generations": f"{a}-{b}", "harm_share": [stage10b.harm_share(a, stage10b.EASE), stage10b.harm_share(b, stage10b.EASE)],
                     **{k: float(np.mean([float(r[k]) for r in hist[a - 1:b]])) for k in ("best_fitness", "median_fitness", "best_survival", "share_surviving_all", "sigma")}}
                    for a, b in spans]
        vw = rows_of(run / "validation_worlds.csv")
        top = max(int(r["rank"]) for r in vw)  # the last candidate is the search's mean: no pick of the best of a generation
        by_world = {w: {r["generation"]: [float(r["validation_fitness"]), float(r["validation_survival"])] for r in vw
                        if r["world"] == w and int(r["rank"]) == top and int(r["generation"]) in (10, 30, 50, 70, 100, 150, 200, 300, 400)} for w in TRAINED}
        out[wiring] = {"blocks": blocks, "training": training, "mean_validation_by_world": by_world}
        print(f"[{wiring}] moved from the start, as a share of each gene's range (rms; largest), and the search's last step:")
        for name, b in blocks.items():
            print(f"   {name:28s} {b['genes']:3d} genes: champion {b['champion_rms']:.3f}; {b['champion_largest']:.3f}   last mean {b['last mean_rms']:.3f}; "
                  f"{b['last mean_largest']:.3f}   step {b['last_step']:.4f}")
        print(f"[{wiring}] training, by generations (the harm's share): best, median, the best cell's survival, cells surviving every start")
        for t in training:
            print(f"   {t['generations']:>8s} ({t['harm_share'][0]:.2f}-{t['harm_share'][1]:.2f}): {t['best_fitness']:.3f} {t['median_fitness']:.3f} "
                  f"{t['best_survival']:.0%} {t['share_surviving_all']:.0%}   sigma {t['sigma']:.4f}")
        print(f"[{wiring}] the search's mean on the validation starts (full harm), by generation: fitness (surviving)")
        for w in TRAINED:
            print(f"   {w:8s} " + "  ".join(f"{g}: {v[0]:.3f} ({v[1]:.0%})" for g, v in by_world[w].items()))
    (out_root / "look").mkdir(parents=True, exist_ok=True)
    (out_root / "look" / "files.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


# --- lives ------------------------------------------------------------------------------------------------------------------

class Watch:
    """What a batch of lives did by day, kept as running sums (an observer for ``simulate``)."""

    def __init__(self, cfg: Config, population: int, wired: Optional[np.ndarray]) -> None:
        self.cfg, self.n, self.per, self.down = cfg, cfg.n_wall, cfg.n_wall + cfg.n_core, wired  # down: (P, K, KEEPER) or None
        z = lambda *shape: np.zeros((population, *shape))  # noqa: E731
        self.ticks, self.light, self.log_light, self.over, self.reserve, self.full, self.brim, self.damage = (z() for _ in range(8))
        self.first = {level: np.full(population, -1, dtype=np.int64) for level in (0.1, 0.5)}  # the tick the damage first reached a level
        self.reserve_at = {level: np.full(population, np.nan) for level in (0.1, 0.5)}
        if wired is not None:
            self.o, self.oo, self.oe, self.od, self.e, self.ee, self.d, self.dd = z(keeper.KEEPER), z(keeper.KEEPER), z(keeper.KEEPER), z(keeper.KEEPER), z(), z(), z(), z()
            self.u, self.uu = z(cfg.n_core), z(cfg.n_core)

    def __call__(self, t: int, s: Dict[str, Any]) -> None:
        day = s["active"] & s["alive"] & (daylight(self.cfg, s["time"]) > 0.0)
        wall, e, d = s["light"].mean(axis=1), s["energy"], s["damage"]
        self.ticks += day
        self.light += np.where(day, wall, 0.0)
        self.log_light += np.where(day, np.log10(wall + 1e-3), 0.0)
        self.over += day & (wall > self.cfg.damage_threshold)
        self.reserve += np.where(day, e, 0.0)
        self.full += day & (e >= 0.99)
        self.brim += day & (e >= 0.999)
        self.damage += np.where(day, d, 0.0)
        for level in self.first:
            new = s["alive"] & (self.first[level] < 0) & (d >= level)
            self.first[level] = np.where(new, t, self.first[level])
            self.reserve_at[level] = np.where(new, e, self.reserve_at[level])
        if self.down is not None:
            o = s["controller"].output[:, self.per:]
            w = day[:, None]
            self.o += np.where(w, o, 0.0)
            self.oo += np.where(w, o * o, 0.0)
            self.oe += np.where(w, o * e[:, None], 0.0)
            self.od += np.where(w, o * d[:, None], 0.0)
            self.e += np.where(day, e, 0.0)
            self.ee += np.where(day, e * e, 0.0)
            self.d += np.where(day, d, 0.0)
            self.dd += np.where(day, d * d, 0.0)
            u = np.einsum("pk,pjk->pj", o, self.down)
            self.u += np.where(w, u, 0.0)
            self.uu += np.where(w, u * u, 0.0)

    def summary(self, r: Any) -> Dict[str, Any]:
        n = np.maximum(self.ticks, 1.0)
        burnt = r.death_cause == BURNT
        warn = {str(level): float(np.median((r.death_tick[burnt] - self.first[level][burnt]) / 60.0)) if burnt.any() else None for level in self.first}
        out = {"fitness": float(r.fitness.mean()), "survival": float(r.survived.mean()), "burnt": int(burnt.sum()), "starved": int(((~r.survived) & ~burnt).sum()),
               "light_by_day": float(np.median(self.light / n)), "light_by_day_geometric": float(np.median(10 ** (self.log_light / n))),
               "day_above_threshold": float(np.mean(self.over / n)), "reserve_by_day": float(np.mean(self.reserve / n)), "day_full_099": float(np.mean(self.full / n)),
               "day_full_0999": float(np.mean(self.brim / n)), "burnt_day_full_0999": float(np.mean((self.brim / n)[burnt])) if burnt.any() else None,
               "minutes_of_warning": warn, "reserve_when_damage_reached": {str(level): float(np.nanmedian(self.reserve_at[level][burnt])) if burnt.any() else None
                                                                             for level in self.first}}
        if self.down is not None:
            sd = np.sqrt(np.maximum(self.oo / n[:, None] - (self.o / n[:, None]) ** 2, 0.0))  # (P, KEEPER): each neuron's sd over a life's days
            def corr(xy: np.ndarray, x: np.ndarray, xx: np.ndarray) -> np.ndarray:
                cov = xy / n[:, None] - (self.o / n[:, None]) * (x / n)[:, None]
                sx = np.sqrt(np.maximum(xx / n - (x / n) ** 2, 0.0))[:, None]
                return np.where((sd > 1e-9) & (sx > 1e-9), cov / np.maximum(sd * sx, 1e-18), 0.0)
            usd = np.sqrt(np.maximum(self.uu / n[:, None] - (self.u / n[:, None]) ** 2, 0.0))
            out.update({"keeper_mean": np.median(self.o / n[:, None], axis=0).tolist(), "keeper_sd": np.median(sd, axis=0).tolist(),
                        "keeper_corr_reserve": np.median(corr(self.oe, self.e, self.ee), axis=0).tolist(),
                        "keeper_corr_damage": np.median(corr(self.od, self.d, self.dd), axis=0).tolist(),
                        "to_core_mean_size": float(np.median(np.abs(self.u / n[:, None]).mean(axis=1))), "to_core_sd": float(np.median(usd.mean(axis=1)))})
        return out


def lives_look(out_root: Path, quick: bool, only: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    cells = {"reference": ("fourier1", stage10b.reference_genome()), "grown": ("k-grown", champion(out_root, "grown")), "apart": ("k-apart", champion(out_root, "apart"))}
    out: Dict[str, Any] = {}
    t0 = time.time()
    for w in only or TRAINED:
        cfg = stage10b.world(w, "grown", quick)
        starts = sample_starts(cfg, "cave", 2 if quick else 12, SEED)
        out[w] = {}
        for name, (mode, genome) in cells.items():
            genomes = np.repeat(genome[None], len(starts), axis=0)
            down = cell.decode(cfg, mode, genomes).W[:, cfg.n_wall:cfg.n_wall + cfg.n_core, cfg.n_wall + cfg.n_core:].copy() if mode != "fourier1" else None
            watch = Watch(cfg, len(starts), down)
            r = simulate(cfg, starts, {"controller": "network", "mode": mode, "genomes": genomes}, seed=SEED, cell_ids=[NOISE_CELL_ID] * len(starts), observe=watch)
            s = out[w][name] = watch.summary(r)
            print(f"{time.time() - t0:6.0f}s {w:8s} {name:9s} {s['fitness']:.3f} ({s['survival']:.0%}; burnt {s['burnt']}, starved {s['starved']}); light by day {s['light_by_day']:.2f} "
                  f"(geometric {s['light_by_day_geometric']:.2f}), {s['day_above_threshold']:.0%} of the day above the threshold; reserve by day {s['reserve_by_day']:.3f}, "
                  f"full (0.99) {s['day_full_099']:.0%}, at the brim (0.999) {s['day_full_0999']:.0%}; warning before a burn {s['minutes_of_warning']} min; "
                  f"reserve then {s['reserve_when_damage_reached']}" +
                  (f"; keeper sd {np.round(s['keeper_sd'], 3).tolist()}, corr with reserve {np.round(s['keeper_corr_reserve'], 2).tolist()}, with damage "
                   f"{np.round(s['keeper_corr_damage'], 2).tolist()}; to the core: size {s['to_core_mean_size']:.3f}, sd {s['to_core_sd']:.4f}" if "keeper_sd" in s else ""), flush=True)
    (out_root / "look").mkdir(parents=True, exist_ok=True)
    (out_root / "look" / ("lives-quick.json" if quick else "lives.json")).write_text(json.dumps(out, indent=1) + "\n")
    return out


# --- switch -----------------------------------------------------------------------------------------------------------------

class Switched(Network):
    """A wired cell whose keeper's signal reaches its core only while the cell is full or hurt, by an ideal switch on the
    true reserve and damage: full from the reserve reaching ``full`` until it falls ``band`` below; hurt while the damage is
    at least ``hurt``. ``scale`` multiplies the signal while it is let through. ``always`` (1 on, 0 off) overrides the
    switch for a cell; -1 leaves it to the switch. Each a number a cell."""

    def __init__(self, cfg: Config, params: cell.Params, full: np.ndarray, band: np.ndarray, hurt: np.ndarray, scale: np.ndarray, always: np.ndarray) -> None:
        n, per = cfg.n_wall, cfg.n_wall + cfg.n_core
        self.core = slice(n, per)
        self.down = params.W[:, n:per, per:].copy()
        cut = params.take(range(len(params)))
        cut.W[:, n:per, per:] = 0.0
        super().__init__(cfg, cut)
        self.per, self.full, self.band, self.hurt, self.scale, self.always = per, full, band, hurt, scale, always
        self.latched = np.zeros(len(params), dtype=bool)
        self.gate = np.zeros(len(params))
        self.extra = np.zeros_like(params.bias)

    def body(self, energy: np.ndarray, damage: np.ndarray) -> None:
        super().body(energy, damage)
        self.latched = np.where(energy >= self.full, True, np.where(energy < self.full - self.band, False, self.latched))
        on = np.where(self.always >= 0, self.always > 0, self.latched | (damage >= self.hurt))
        self.gate = np.where(on, self.scale, 0.0)

    def beats(self, sensed: np.ndarray, tick: int) -> np.ndarray:
        self.extra[:, self.core] = self.gate[:, None] * np.einsum("pk,pjk->pj", self.output[:, self.per:], self.down)
        return super().beats(sensed, tick)


def switch_settings() -> List[Dict[str, float]]:
    grid = [dict(zip(SWITCH_GRID, v), always=-1.0) for v in itertools.product(*SWITCH_GRID.values())]
    return [{"full": 2.0, "band": 0.0, "hurt": 2.0, "scale": 1.0, "always": 1.0}, {"full": 2.0, "band": 0.0, "hurt": 2.0, "scale": 1.0, "always": 0.0}] + grid


def switch_look(out_root: Path, quick: bool, only: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """The first two settings are the champion (always on) and the champion with its links cut (always off). Starts 1 to
    12 choose a world's setting, 13 to 24 report it."""
    genome, settings = champion(out_root, "grown"), switch_settings()
    half = 2 if quick else 12
    out: Dict[str, Any] = {"settings": settings, "worlds": {}}
    t0 = time.time()
    table = {}
    for w in only or TRAINED:
        cfg = stage10b.world(w, "grown", quick)
        starts = sample_starts(cfg, "cave", 2 * half, SEED)
        rows = np.tile(np.arange(2 * half), len(settings))
        per = {k: np.repeat([s[k] for s in settings], 2 * half) for k in settings[0]}
        params = cell.decode(cfg, "k-grown", np.repeat(genome[None], rows.size, axis=0))
        make = lambda c, p, params=params, per=per: Switched(c, params, per["full"], per["band"], per["hurt"], per["scale"], per["always"])  # noqa: E731
        r = simulate(cfg, starts.take(rows), {"controller": "made", "make": make}, seed=SEED, cell_ids=[NOISE_CELL_ID] * rows.size)
        fit, live = r.fitness.reshape(len(settings), 2 * half), r.survived.reshape(len(settings), 2 * half)
        table[w] = (fit, live)
        best = 2 + int(np.argmax(fit[2:, :half].mean(axis=1)))
        res = {"on": [float(fit[0, half:].mean()), float(live[0, half:].mean())], "off": [float(fit[1, half:].mean()), float(live[1, half:].mean())],
               "switch": [float(fit[best, half:].mean()), float(live[best, half:].mean())], "switch_setting": settings[best],
               "all_report": fit[:, half:].mean(axis=1).tolist(), "all_report_survival": live[:, half:].mean(axis=1).tolist()}
        out["worlds"][w] = res
        print(f"{time.time() - t0:6.0f}s {w:8s} the champion {res['on'][0]:.3f} ({res['on'][1]:.0%}); links cut {res['off'][0]:.3f} ({res['off'][1]:.0%}); "
              f"the switch at its best {res['switch'][0]:.3f} ({res['switch'][1]:.0%}) with {settings[best]}", flush=True)
    if not only:
        choose = np.mean([table[w][0][2:, :half].mean(axis=1) for w in TRAINED], axis=0)
        one = 2 + int(np.argmax(choose))
        out["one_setting"] = {"setting": settings[one], **{w: [float(table[w][0][one, half:].mean()), float(table[w][1][one, half:].mean())] for w in TRAINED}}
        print("one setting for all four worlds " + json.dumps(settings[one]) + ": " +
              "; ".join(f"{w} {out['one_setting'][w][0]:.3f} ({out['one_setting'][w][1]:.0%})" for w in TRAINED), flush=True)
    (out_root / "look").mkdir(parents=True, exist_ok=True)
    (out_root / "look" / ("switch-quick.json" if quick else "switch.json")).write_text(json.dumps(out, indent=1) + "\n")
    return out


# --- avoid ------------------------------------------------------------------------------------------------------------------

def wire_genome(cfg: Config, said: np.ndarray, sense: Sequence[float] = (0.0, 0.0), bias: float = 8.0) -> np.ndarray:
    """The reference generalist in the wire wiring, its one heard keeper neuron given ``sense`` (its weights from the
    reserve and the damage) and ``bias``, and ``said`` on the wire to the eight core neurons. With no sense and a bias of
    8 the neuron is on (0.9997) all the time, so the core takes in ``said`` as a constant."""
    lay = keeper.layout(cfg, "k-wire")
    g = keeper.embed(cfg, "k-wire", stage10b.reference_genome())
    k, q = g[lay.blocks["keeper"]].copy(), keeper.KEEPER * keeper.KEEPER
    k[q] = bias
    k[q + 2 * keeper.KEEPER:q + 2 * keeper.KEEPER + 2] = sense
    g[lay.blocks["keeper"]] = k
    g[lay.blocks["wire"]] = said
    return g


def at_the_mouth(cfg: Config, n: int, seed: int) -> Any:
    """The ``n`` starts nearest noon of 200 drawn, set down at the light's source."""
    drawn = sample_starts(cfg, "cave", 200, seed)
    starts = drawn.take(np.argsort(np.abs(drawn.phase - cfg.day_ticks // 4), kind="stable")[:n].tolist())
    return starts.with_pos(clamp(cfg, mouth_position(cfg, starts.phase)))


def soaked(cfg: Config, genomes: np.ndarray, starts: Any, rows: Sequence[int], ticks: int) -> np.ndarray:
    """Each genome's mean light soaked a tick (photosynthesis's share, 0 to 1) over ``ticks``, averaged over the starts."""
    specs = [fast.LifeSpec(cfg, "k-wire", g, starts, r, AVOID_SEED) for g in genomes for r in rows]
    return fast.run_specs(specs, ticks=ticks).light_soaked.reshape(len(genomes), len(rows)).mean(axis=1)


def avoid_look(out_root: Path, quick: bool) -> Dict[str, Any]:
    t0 = time.time()
    cfg = stage8.world("home", quick)
    hour = 300 if quick else AVOID_HOUR
    generations, population = (3, 8) if quick else (AVOID_GENERATIONS, AVOID_POPULATION)
    starts = at_the_mouth(cfg, 16, AVOID_SEED)
    search, report = list(range(8)), list(range(8, 16))
    lo, hi = cfg.weight_range
    strategy = Strategy(cfg.n_core, population, np.full(cfg.n_core, 0.5), AVOID_STEP)  # from nothing said
    best, best_score, history = np.zeros(cfg.n_core), np.inf, []
    for g in range(generations):
        samples = strategy.ask(stream(AVOID_SEED, "stage10b-avoid", (g,)))
        y = np.mod(samples, 2.0)
        said = lo + np.where(y > 1.0, 2.0 - y, y) * (hi - lo)
        score = soaked(cfg, np.stack([wire_genome(cfg, u) for u in said]), starts, search, hour)
        strategy.tell(samples, -score)
        if score.min() < best_score:
            best, best_score = said[int(np.argmin(score))].copy(), float(score.min())
        history.append({"generation": g + 1, "least": float(score.min()), "median": float(np.median(score))})
    untouched, told = soaked(cfg, np.stack([wire_genome(cfg, np.zeros(cfg.n_core)), wire_genome(cfg, best)]), starts, report, hour)
    out: Dict[str, Any] = {"said": best.tolist(), "search_least": best_score, "hour": {"untouched": float(untouched), "told": float(told)},
                           "history": history, "elsewhere": {}, "under_harm": {}}
    print(f"{time.time() - t0:5.0f}s at the mouth at noon at home, an hour, no harm: untouched soaks {untouched:.3f}, told {told:.3f} "
          f"({told / untouched:.2f} of it); said {np.round(best, 2).tolist()}", flush=True)
    for w in TRAINED:  # the same input in each world, at its light's source, for an hour and for three
        wcfg = stage8.world(w, quick)
        ws = at_the_mouth(wcfg, 8, AVOID_SEED + 1)
        for label, ticks in (("hour", hour), ("three hours", 3 * hour)):
            a, b = soaked(wcfg, np.stack([wire_genome(wcfg, np.zeros(cfg.n_core)), wire_genome(wcfg, best)]), ws, list(range(8)), ticks)
            out["elsewhere"].setdefault(w, {})[label] = [float(a), float(b)]
        print(f"{time.time() - t0:5.0f}s {w:8s} untouched and told: an hour {out['elsewhere'][w]['hour'][0]:.3f}, {out['elsewhere'][w]['hour'][1]:.3f}; "
              f"three hours {out['elsewhere'][w]['three hours'][0]:.3f}, {out['elsewhere'][w]['three hours'][1]:.3f}", flush=True)
    # the input switched by a hand-set sense of the body, under the full harm, on the looks' starts (12 choose, 12 report)
    half = 2 if quick else 12
    grown = champion(out_root, "grown")
    for w in TRAINED:
        hcfg = stage10b.world(w, "wire", quick)
        hs = sample_starts(hcfg, "cave", 2 * half, SEED)
        cells = [("k-wire", wire_genome(hcfg, best, s[:2], s[2])) for s in HAND_SENSES] + [("k-wire", wire_genome(hcfg, best)),
                                                                                           ("fourier1", stage10b.reference_genome()), ("k-grown", grown)]
        r = fast.run_specs([fast.LifeSpec(hcfg, mode, g, hs, i, SEED) for mode, g in cells for i in range(2 * half)])
        fit, live = r.fitness.reshape(len(cells), 2 * half), r.survived.reshape(len(cells), 2 * half)
        pick = int(np.argmax(fit[:len(HAND_SENSES), :half].mean(axis=1)))
        rep = lambda i: [float(fit[i, half:].mean()), float(live[i, half:].mean())]  # noqa: E731
        out["under_harm"][w] = {"switched": rep(pick), "sense": list(HAND_SENSES[pick]), "always_told": rep(len(HAND_SENSES)), "reference": rep(len(HAND_SENSES) + 1),
                                "grown": rep(len(HAND_SENSES) + 2), "every_sense": [rep(i) for i in range(len(HAND_SENSES))]}
        u = out["under_harm"][w]
        print(f"{time.time() - t0:5.0f}s {w:8s} under the full harm: the reference {u['reference'][0]:.3f} ({u['reference'][1]:.0%}); always told {u['always_told'][0]:.3f} "
              f"({u['always_told'][1]:.0%}); told when hurt or full {u['switched'][0]:.3f} ({u['switched'][1]:.0%}) with sense {u['sense']}; grown's champion "
              f"{u['grown'][0]:.3f} ({u['grown'][1]:.0%})", flush=True)
    (out_root / "look").mkdir(parents=True, exist_ok=True)
    (out_root / "look" / ("avoid-quick.json" if quick else "avoid.json")).write_text(json.dumps(out, indent=1) + "\n")
    return out


# --- path -------------------------------------------------------------------------------------------------------------------

PATH_SENSE, PATH_SHARES = (0.0, 8.0, -2.4), (0.0, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0)


def path_look(out_root: Path, quick: bool) -> Dict[str, Any]:
    """The hand-built cell of the fourth look along three straight lines from less of itself: its wire grown from
    nothing with its sense in place, its sense grown from nothing with its wire in place, and both grown together."""
    said = np.asarray(json.loads((out_root / "look" / ("avoid-quick.json" if quick else "avoid.json")).read_text())["said"])
    w_e, w_d, bias = PATH_SENSE
    lines = {"the links": lambda a: (said * a, (w_e, w_d), bias), "the sense": lambda a: (said, (w_e * a, w_d * a), bias * a),
             "both": lambda a: (said * a, (w_e * a, w_d * a), bias * a)}
    n = 4 if quick else 24
    out: Dict[str, Any] = {"shares": list(PATH_SHARES), "sense": list(PATH_SENSE), "worlds": {}}
    t0 = time.time()
    for w in TRAINED:
        cfg = stage10b.world(w, "wire", quick)
        starts = sample_starts(cfg, "cave", n, SEED)
        genomes = [wire_genome(cfg, *line(a)) for line in lines.values() for a in PATH_SHARES]
        r = fast.run_specs([fast.LifeSpec(cfg, "k-wire", g, starts, i, SEED) for g in genomes for i in range(n)])
        fit = r.fitness.reshape(len(lines), len(PATH_SHARES), n).mean(axis=2)
        live = r.survived.reshape(len(lines), len(PATH_SHARES), n).mean(axis=2)
        out["worlds"][w] = {name: {"fitness": fit[k].tolist(), "survival": live[k].tolist()} for k, name in enumerate(lines)}
        for k, name in enumerate(lines):
            print(f"{time.time() - t0:5.0f}s {w:8s} {name:10s} " + "  ".join(f"{a:g}: {fit[k, j]:.3f} ({live[k, j]:.0%})" for j, a in enumerate(PATH_SHARES)), flush=True)
    (out_root / "look" / ("path-quick.json" if quick else "path.json")).write_text(json.dumps(out, indent=1) + "\n")
    return out


# --- deaf (the second pilot's prediction 4, plan §14) ----------------------------------------------------------------------

def deafened(cfg: Config, mode: str, genome: np.ndarray, which: str = "both") -> np.ndarray:
    """The genome with senses of the body cut: the keeper's weights from the reserve and the damage ("both"), or from
    one of them ("reserve", "damage"), and in the one wiring the core's too."""
    lay = keeper.layout(cfg, mode)
    g = np.asarray(genome, dtype=np.float64).copy()
    cols = {"both": [0, 1], "reserve": [0], "damage": [1]}[which]
    block = lay.blocks["keeper"]
    k = g[block].copy()
    senses = k[keeper.KEEPER * keeper.KEEPER + 2 * keeper.KEEPER:].reshape(keeper.KEEPER, 2)
    senses[:, cols] = 0.0
    k[keeper.KEEPER * keeper.KEEPER + 2 * keeper.KEEPER:] = senses.reshape(-1)
    g[block] = k
    if "core_body" in lay.blocks:
        core = g[lay.blocks["core_body"]].reshape(-1, 2)
        core[:, cols] = 0.0
        g[lay.blocks["core_body"]] = core.reshape(-1)
    return g


def deaf_look(out_root: Path, quick: bool) -> Dict[str, Any]:
    """Every pilot champion of the grown wiring on the validation starts under the full harm (the compiled life, as the
    searches validated), whole and with its senses of the body cut."""
    found = [("plain", out_root / "pilot" / "grown-10001")] + [(v, out_root / "pilot2" / f"grown-{v}-10001") for v in stage10b.VARIANTS[1:]]
    out: Dict[str, Any] = {}
    for variant, run in found:
        if not (run / "champion.json").exists():
            continue
        g = np.asarray(json.loads((run / "champion.json").read_text())["genome"], dtype=np.float64)
        res: Dict[str, Any] = {}
        home = stage10b.world("home", "grown", quick)
        for label, genome in (("whole", g), ("senses cut", deafened(home, "k-grown", g)), ("reserve cut", deafened(home, "k-grown", g, "reserve")),
                              ("damage cut", deafened(home, "k-grown", g, "damage"))):
            parts = [fast.validation_job({"cfg": wcfg, "mode": "k-grown", "seed": stage10b.VALIDATION_SEED, "starts": wstarts,
                                                                              "genome": genome}) for _, wcfg, wstarts in stage10b.validation_worlds("grown", quick)]
            res[label] = {w: [p["fitness"], p["survival"]] for w, p in zip(TRAINED, parts)}
            res[label]["all"] = [float(np.mean([p["fitness"] for p in parts])), float(np.mean([p["survival"] for p in parts]))]
        res["cost"] = res["whole"]["all"][0] - res["senses cut"]["all"][0]
        res["keeper"] = {"senses": np.round(g[keeper.layout(home, "k-grown").blocks["keeper"]][keeper.KEEPER * keeper.KEEPER + 2 * keeper.KEEPER:]
                                            .reshape(keeper.KEEPER, 2), 3).tolist(),
                         "biases": np.round(g[keeper.layout(home, "k-grown").blocks["keeper"]][keeper.KEEPER * keeper.KEEPER:keeper.KEEPER * keeper.KEEPER
                                                                                                 + keeper.KEEPER], 3).tolist()}
        out[variant] = res
        print(f"{variant:7s} whole {res['whole']['all'][0]:.3f} ({res['whole']['all'][1]:.0%}); senses cut {res['senses cut']['all'][0]:.3f} "
              f"({res['senses cut']['all'][1]:.0%}); the senses are worth {res['cost']:+.3f}; reserve cut {res['reserve cut']['all'][0]:.3f} "
              f"({res['reserve cut']['all'][1]:.0%}), damage cut {res['damage cut']['all'][0]:.3f} ({res['damage cut']['all'][1]:.0%}); "
              f"keeper senses (reserve, damage) {res['keeper']['senses']}, biases {res['keeper']['biases']}   by world: " +
              "  ".join(f"{w} {res['whole'][w][0]:.3f}/{res['senses cut'][w][0]:.3f}" for w in TRAINED), flush=True)
    (out_root / "look").mkdir(parents=True, exist_ok=True)
    (out_root / "look" / ("deaf-quick.json" if quick else "deaf.json")).write_text(json.dumps(out, indent=1) + "\n")
    return out


# --- shade (plan §19) -------------------------------------------------------------------------------------------------------

SHADE_HOURS, SHADE_BIN = 3, 3000  # the first three hours of each life, in five-minute bins
SHADE_TOLD = (0.5, 0.9)  # told from the start that it is hurt
MEDIANS = {"grown": 10135, "bolted": 10123, "one": 10143, "master": 10153}  # the test's median champions (D102)


class Course:
    """Each life's course in bins: light at its wall, distance from the light's source, damage, beat, and the heard
    neurons' mean output (an observer for ``simulate``)."""

    def __init__(self, cfg: Config, population: int, ticks: int, heard: Sequence[int]) -> None:
        bins = ticks // SHADE_BIN
        self.cfg, self.heard = cfg, list(heard)
        self.sums = {k: np.zeros((population, bins)) for k in ("light", "distance", "damage", "beat", "heard")}
        self.count = np.zeros((population, bins))

    def __call__(self, t: int, s: Dict[str, Any]) -> None:
        b = t // SHADE_BIN
        if b >= self.count.shape[1]:
            return
        on = s["active"] & s["alive"]
        source = mouth_position(self.cfg, s["time"])
        values = {"light": s["light"].mean(axis=1), "distance": np.hypot(*(s["pos"] - source).T), "damage": s["damage"],
                  "beat": s["beats"].mean(axis=1)}
        values["heard"] = s["controller"].output[:, self.heard].mean(axis=1) if self.heard else np.zeros(on.shape[0])
        for k, v in values.items():
            self.sums[k][:, b] += np.where(on, v, 0.0)
        self.count[:, b] += on

    def means(self) -> Dict[str, np.ndarray]:
        n = np.where(self.count > 0, self.count, np.nan)
        return {k: v / n for k, v in self.sums.items()}


def shade_look(out_root: Path, quick: bool) -> Dict[str, Any]:
    from experiments import stage10b_test as test
    ticks = (300 if quick else SHADE_HOURS * 36_000)
    ticks -= ticks % SHADE_BIN if not quick else 0
    out: Dict[str, Any] = {"hours": SHADE_HOURS, "bin_ticks": SHADE_BIN, "told": list(SHADE_TOLD), "worlds": {}}
    bars = json.loads((out_root / "test" / "bars" / "summary.json").read_text()) if not quick else None
    t0 = time.time()
    for w in ("shaded", "home"):
        _, rep, _ = test.starts_for(w, quick)
        starts = rep.take(range(0, 4 if quick else 40))
        n = len(starts)
        lives: Dict[str, Dict[str, Any]] = {}

        def record(label: str, cfg: Config, spec: Dict[str, Any], heard: Sequence[int]) -> None:
            course = Course(cfg, n, max(ticks, SHADE_BIN), heard)
            r = simulate(cfg, starts, spec, seed=test.TEST_SEED, cell_ids=[NOISE_CELL_ID] * n, ticks=ticks, observe=course)
            m = course.means()
            lives[label] = {"burnt": (np.asarray(r.death_cause) == BURNT).tolist(), "death_tick": np.asarray(r.death_tick).tolist(),
                            **{k: np.round(v, 5).tolist() for k, v in m.items()}}

        ref_cfg = test.test_world(w, "grown", quick)
        record("reference", ref_cfg, {"controller": "network", "mode": "fourier1", "genomes": np.repeat(stage10b.reference_genome()[None], n, axis=0)}, [])
        if bars is not None:
            b11 = bars[w]["B11"]["setting"]
            record("B11", ref_cfg, {"controller": "bodyrule", "rest_below": ref_cfg.rest_below, "floor": stage10a.FLOOR, "alpha": 0.0, **b11}, [])
        for wiring, seed in MEDIANS.items():
            cfg = test.test_world(w, wiring, quick)
            genome = np.asarray(json.loads((out_root / "run" / stage10b.run_dir("run", wiring, seed, stage10b.RUN_VARIANT) / "champion.json").read_text())["genome"])
            params = cell.decode(cfg, "k-" + wiring, np.repeat(genome[None], n, axis=0))
            heard = test.heard_neurons(cfg, wiring)
            record(wiring, cfg, {"controller": "made", "make": lambda c, p, params=params, heard=heard: test.Altered(c, params, heard)}, heard)
            if wiring != "master":
                fixed = np.tile(SHADE_TOLD, (n, 1)).astype(np.float64)
                record(f"{wiring} told hurt", cfg, {"controller": "made", "make": lambda c, p, params=params, heard=heard, fixed=fixed:
                                                    test.Altered(c, params, heard, body=fixed)}, heard)
        danger = np.asarray(lives["reference"]["burnt"])
        cells_burn = np.asarray(lives["grown"]["burnt"])
        summary = {}
        for label, v in lives.items():
            burnt, dt = np.asarray(v["burnt"]), np.asarray(v["death_tick"], dtype=float)
            light = np.asarray(v["light"], dtype=float)
            heard = np.asarray(v["heard"], dtype=float)
            on = cells_burn if cells_burn.any() else danger

            def med(x: np.ndarray) -> Optional[float]:
                x = x[np.isfinite(x)]
                return float(np.median(x)) if x.size else None

            col = lambda j: med(light[on, j]) if on.any() and light.shape[1] > j else None  # noqa: E731
            summary[label] = {"burnt_on_danger": float(burnt[danger].mean()) if danger.any() else None,
                              "burnt_on_cells_burn": float(burnt[cells_burn].mean()) if cells_burn.any() else None,
                              "minutes_to_burn": float(np.median(dt[burnt] / 600.0)) if burnt.any() else None,
                              "light_first_5": col(0), "light_5_10": col(1), "light_25_30": col(5),
                              "heard_moves": med(np.nanmax(heard[on], axis=1) - heard[on, 0]) if on.any() else None,
                              "heard_range": med(np.nanmax(heard[on], axis=1) - np.nanmin(heard[on], axis=1)) if on.any() else None}
        out["worlds"][w] = {"starts": starts.index.tolist(), "danger": int(danger.sum()), "cells_burn": int(cells_burn.sum()), "summary": summary, "lives": lives}
        print(f"{time.time() - t0:6.0f}s {w}: the reference burns on {int(danger.sum())} of {n} starts within {SHADE_HOURS} h, grown on {int(cells_burn.sum())}", flush=True)
        for label, x in summary.items():
            print(f"   {label:18s} burnt on the reference's danger starts {x['burnt_on_danger']}; on grown's {x['burnt_on_cells_burn']}; minutes to burn {x['minutes_to_burn']}; "
                  f"light 0-5 min {x['light_first_5']}, 5-10 {x['light_5_10']}, 25-30 {x['light_25_30']}; heard moves {x['heard_moves']}, range {x['heard_range']}", flush=True)
    (out_root / "look").mkdir(parents=True, exist_ok=True)
    (out_root / "look" / ("shade-quick.json" if quick else "shade.json")).write_text(json.dumps(out) + "\n")
    return out


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=["files", "lives", "switch", "avoid", "path", "deaf", "shade"])
    parser.add_argument("--worlds", nargs="+", choices=list(TRAINED))
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes and a 2,000-tick day")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    manifest = build_manifest(protocol=f"stage10b/look/{args.part}", settings={"part": args.part, "worlds": args.worlds, "quick": args.quick,
                                                                              "switch_grid": {k: list(v) for k, v in SWITCH_GRID.items()}}, seeds=[SEED])
    t0 = time.time()
    result = {"files": lambda: files_look(args.out), "lives": lambda: lives_look(args.out, args.quick, args.worlds),
              "switch": lambda: switch_look(args.out, args.quick, args.worlds), "avoid": lambda: avoid_look(args.out, args.quick),
              "path": lambda: path_look(args.out, args.quick), "deaf": lambda: deaf_look(args.out, args.quick),
              "shade": lambda: shade_look(args.out, args.quick)}[args.part]()
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(args.out / "look" / f"manifest-{args.part}{'-quick' if args.quick else ''}.json", manifest)
    return result


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
