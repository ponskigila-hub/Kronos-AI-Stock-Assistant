import numpy as np
import pandas as pd
import pytest

from assistant import timemachine as tm


def _walk(n=600, vol=0.01, drift=0.0, seed=0):
    rng = np.random.default_rng(seed)
    z = rng.normal(0, vol, n)
    c = 100 * np.exp(np.cumsum(z - z.mean() + drift))  # exact drift, so "symmetric" really is
    prev = np.concatenate([[100.0], c[:-1]])
    return pd.DataFrame({"open": prev, "high": np.maximum(prev, c) * 1.002,
                         "low": np.minimum(prev, c) * 0.998, "close": c})


def test_symmetric_plan_is_close_to_a_coin_flip():
    r = tm.odds(_walk(), entry=100, stop=95, target=105, days=60)
    assert abs(r["replays"]["target_first_pct"] - r["replays"]["stop_first_pct"]) < 10
    assert r["breakeven_win_pct"] == 50.0
    assert r["history"]["n"] > 400


def test_unreachable_target_is_never_hit_and_seed_repeats():
    h = _walk()
    a = tm.simulate(h, 100, 99, 1000, days=5, replays=2000, seed=7)
    assert a["target_first_pct"] == 0.0
    assert a == tm.simulate(h, 100, 99, 1000, days=5, replays=2000, seed=7)


def test_gap_through_stop_fills_at_the_open():
    o, hi, lo, c = np.array([90.0]), np.array([92.0]), np.array([89.0]), np.array([91.0])
    s, t, px = tm._resolve(o, hi, lo, 95.0, 110.0, np.ones(1, bool))
    assert s[0] and not t[0] and px[0] == 90.0


def test_rejects_invalid_long_plan():
    with pytest.raises(ValueError):
        tm.simulate(_walk(), entry=100, stop=105, target=110, days=10)


def test_verdict_uses_the_less_favourable_of_replays_and_history(monkeypatch):
    monkeypatch.setattr(tm, "simulate", lambda *a, **k: {"target_first_pct": 60.0, "stop_first_pct": 30.0})
    monkeypatch.setattr(tm, "history", lambda *a, **k: {"target_first_pct": 10.0, "stop_first_pct": 60.0})
    r = tm.odds(None, 100, 95, 105, 20)
    assert "against" in r["verdict"]
