"""Independent scalar re-implementation of the FTMO chain (PREREG §6), compared path by path with ftmo.simulate."""

from __future__ import annotations

import numpy as np
import pytest

from v17.c28 import ftmo


def ref_chain(ret, worst, opened, worst_case=True):  # noqa: ANN001, ANN201
    """One path, plain loop: phase 1 (+$1,000), verification (+$500), funded 126 days."""
    t = len(ret)
    k = 0
    result = {"pass1": False, "pass2": False, "payout": 0.0, "early": 0.0}
    for stage, target in (("pass1", 1000.0), ("pass2", 500.0)):
        eq, tdays, done = 10_000.0, 0, False
        for j in range(252):
            i = min(k + j, t - 1)
            low = eq * (1 + (worst[i] if worst_case else ret[i]))
            limit = eq - 500.0
            eq = eq * (1 + ret[i])
            tdays += opened[i] > 0
            if low < limit or low < 9_000.0:
                return result
            if eq >= 10_000.0 + target and tdays >= 4:
                result[stage] = True
                k = k + j + 1
                done = True
                break
        if not done:
            return result
    eq, first, last = 10_000.0, None, None
    for j in range(126):
        i = min(k + j, t - 1)
        low = eq * (1 + (worst[i] if worst_case else ret[i]))
        limit = eq - 500.0
        eq = eq * (1 + ret[i])
        if low < limit or low < 9_000.0:
            break
        if first is None and opened[i] > 0:
            first = j
        if first is not None and j - first >= 14 and (last is None or j - last >= 14) and eq - 10_000.0 >= 20.0:
            amt = 0.8 * (eq - 10_000.0)
            result["payout"] += amt
            result["early"] += amt if j < 63 else 0.0
            eq, last = 10_000.0, j
    return result


@pytest.mark.parametrize("worst_case", [True, False])
@pytest.mark.parametrize("drift", [0.0, 0.002, 0.004])
def test_vectorised_matches_scalar(worst_case: bool, drift: float) -> None:
    rng = np.random.default_rng(20261203)
    n, t = 400, 700
    ret = drift + 0.012 * rng.standard_t(4, (n, t)) / np.sqrt(2)
    worst = np.minimum(ret, ret - np.abs(0.01 * rng.standard_normal((n, t))))
    opened = (rng.random((n, t)) < 0.3).astype(float)
    o = ftmo.simulate(ret, worst, opened, worst_case=worst_case)
    for p in range(n):
        r = ref_chain(ret[p], worst[p], opened[p], worst_case)
        assert o.pass1[p] == r["pass1"], p
        assert o.pass2[p] == r["pass2"], p
        assert np.isclose(o.payout_total[p], r["payout"]), p
        assert o.payout_3m[p] == (r["early"] > 0), p
    assert 0 < o.pass2.sum() < n or drift == 0.0  # the test exercises both outcomes
