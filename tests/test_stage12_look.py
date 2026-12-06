"""Stage 12's look (experiments/stage12_look.py; docs/prereg/stage12.md), at the smoke test's sizes."""

from __future__ import annotations

import protocell  # noqa: F401
import numpy as np

from experiments import stage12_look as look
from protocell.cell import batched_matvec, sigmoid
from tests.test_stage10b_test import fake_rich, fake_runs, fake_small
from tests.test_stage11_test import fake_stage11


def test_the_gain_of_a_known_loop() -> None:
    """Two neurons exciting each other with weight w, both at output 1/2: W.D has eigenvalues +-w/4, so g = w/4."""
    class C:  # a stand-in controller with the attributes the observer reads
        pass
    c = C()
    w = 6.0
    c.Wt = np.array([[[0.0, w], [w, 0.0]]])
    c.output = np.array([[0.5, 0.5]])
    c.y = np.zeros((1, 2))
    c.params = C()
    c.params.tau = np.array([[1.0, 4.0]])
    gain = look.Gain(1, 1)
    gain(0, {"active": np.array([True]), "alive": np.array([True]), "controller": c})
    assert abs(gain.g[0][0] - w / 4) < 1e-12 and gain.unstable[0] == [True]  # 1.5 > 1, and the loop grows
    assert np.allclose(batched_matvec(c.Wt, c.output), [[w / 2, w / 2]]) and sigmoid(np.zeros(1))[0] == 0.5


def test_the_look_runs_end_to_end(tmp_path) -> None:
    fake_runs(tmp_path)
    fake_rich(tmp_path)
    fake_small(tmp_path)
    fake_stage11(tmp_path / "s11")
    out = tmp_path / "look"
    look.run(out, 1, True, runs_10b=tmp_path, runs_11=tmp_path / "s11")
    rows = look._rows(out / "per_start.csv")
    cells = {r["cell"] for r in rows}
    assert len(cells) == 61 and look.REFERENCE in cells and {r["condition"] for r in rows} == set(look.CONDITIONS)
    s = look.read(out, True, files=())
    assert [p["number"] for p in s["predictions"]] == list(range(1, 8)) and len(s["cells"]) == 61
    e = s["cells"]["grown 11011 (11)"]
    assert {"g", "above_1", "unstable", "variability", "sensor noise off", "both off"} <= set(e) and e["readings"] > 0
    # the lives with both noises off do not depend on the noise draw
    both = [r for r in rows if r["condition"] == "both off"]
    assert both and all(0.0 <= float(r["fitness"]) <= 1.0 for r in both)
