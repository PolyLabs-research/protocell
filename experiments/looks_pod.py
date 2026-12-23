"""Stage 16's and stage 17's looks on one pod, side by side (D135): their parts in their own order, their jobs through one
pool of processes, so that neither waits for the other. It adds nothing to either: the parts, the lives and the files are the
looks' own (experiments/stage16_look.py, experiments/stage17_look.py). The reading is done where the data is committed.

    python3 -W error::RuntimeWarning -m experiments.looks_pod --phase looks --workers 16
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

import protocell  # noqa: F401  # pins the BLAS thread counts before numpy loads

from experiments import stage15, stage16_look, stage17_look


def run_name(spec: str) -> str:
    """The pod leaves no champion (cloud/launch_stage8b.sh): the looks' files are checked when read."""
    return ""


def looks(workers: int, quick: bool, out16: Path = stage16_look.DEFAULT_OUT, out17: Path = stage17_look.DEFAULT_OUT, records: Mapping[str, Path] = stage16_look.RECORDS,
          runs: Path = stage15.DEFAULT_OUT) -> bool:
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool, ThreadPoolExecutor(max_workers=2) as both:
        def sixteen() -> None:
            for part in ("skies", "choose", "report", "champions"):
                stage16_look.run_part(part, out16, workers, quick, records, pool.map)
            stage16_look.record_part(out16, quick, records)

        def seventeen() -> None:
            for part in ("living", "choose", "alarms"):
                stage17_look.run_part(part, out17, workers, quick, runs, pool.map)

        for done in [both.submit(sixteen), both.submit(seventeen)]:
            done.result()  # a look that failed says so here
    return True


def main(argv: Optional[Sequence[str]] = None) -> Any:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--phase", required=True, choices=["looks"])
    parser.add_argument("--replicate", type=int, nargs="+", default=[1], help="ignored: the pod runner may pass it")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--quick", action="store_true", help="the smoke test's sizes: not a result")
    args = parser.parse_args(argv)
    return looks(args.workers, args.quick)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
