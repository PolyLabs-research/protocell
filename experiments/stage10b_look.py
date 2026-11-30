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

from experiments import stage10b
from protocell import cell, keeper
from protocell.config import Config
from protocell.evolve import NOISE_CELL_ID
from protocell.manifest import build_manifest, finish_manifest, write_manifest
from protocell.sim import BURNT, Network, simulate
from protocell.world import daylight, sample_starts

SEED = 93  # fresh
PILOT = {"grown": 10001, "apart": 10002}
DEFAULT_OUT = stage10b.DEFAULT_OUT
TRAINED = stage10b.TRAINED
SWITCH_GRID = {"full": (0.9, 0.98), "band": (0.02, 0.1), "hurt": (0.2, 0.5), "scale": (1.0, 2.0)}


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


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=["files", "lives", "switch"])
    parser.add_argument("--worlds", nargs="+", choices=list(TRAINED))
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes and a 2,000-tick day")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    manifest = build_manifest(protocol=f"stage10b/look/{args.part}", settings={"part": args.part, "worlds": args.worlds, "quick": args.quick,
                                                                              "switch_grid": {k: list(v) for k, v in SWITCH_GRID.items()}}, seeds=[SEED])
    t0 = time.time()
    result = {"files": lambda: files_look(args.out), "lives": lambda: lives_look(args.out, args.quick, args.worlds),
              "switch": lambda: switch_look(args.out, args.quick, args.worlds)}[args.part]()
    finish_manifest(manifest, wall_seconds=time.time() - t0)
    write_manifest(args.out / "look" / f"manifest-{args.part}{'-quick' if args.quick else ''}.json", manifest)
    return result


if __name__ == "__main__":
    sys.exit(0 if main() is not None else 1)
