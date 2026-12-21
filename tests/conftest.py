"""Shared test set-up."""

from __future__ import annotations

import json

import numpy as np
import pytest

from protocell import keeper


@pytest.fixture(autouse=True, scope="session")
def _a_noise_spec_for_the_tests(tmp_path_factory):
    """Stage 13's master-noise reads a spec measured before its runs (docs/data/stage13/noise.json); the tests use a
    made-up one, so they run before it exists and do not depend on it."""
    path = tmp_path_factory.mktemp("stage13") / "noise.json"
    r = np.arange(keeper.LAYER) / keeper.LAYER
    path.write_text(json.dumps({"mean": (0.3 + 0.4 * r).tolist(), "sd": (0.05 + 0.1 * r).tolist(), "a": (0.5 + 0.49 * r).tolist()}))
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(keeper, "NOISE_SPEC", path)
        yield path
