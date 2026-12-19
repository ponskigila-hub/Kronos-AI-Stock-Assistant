"""
Daily Time Machine: honest odds for a long plan (entry, stop, target) from the
stock's OWN past daily moves -- no model, so no directional lean.

Method adapted from the Time Machine in the MIT-licensed day-trader-skill pack
(Copyright (c) 2026 Jake Schincariol), rebuilt for daily bars so it works for any
market (US, IDX, crypto):

1. Replays: every past day becomes four ratios to the previous close
   (open, high, low, close). A replay starts at the entry and draws random past
   days, one per trading day, until the target, the stop, or the horizon.
2. History: the same plan (same % distances) run on every real past start day.

It is a simulation of what this stock's recent behaviour allows, not a forecast.
"""
import numpy as np


def _ratios(hist, max_days=500):
    h = hist.tail(max_days + 1)
    prev = h["close"].shift(1)
    r = np.column_stack([h["open"] / prev, h["high"] / prev, h["low"] / prev, h["close"] / prev])[1:]
    return r[np.isfinite(r).all(axis=1)]


def _resolve(o, hi, lo, stop, target, alive):
    """One day for every live path. Gaps fill at the open; if a day touches both
    levels the order is unknown, so it counts as the stop (the cautious read)."""
    gap_stop = alive & (o <= stop)
    gap_tgt = alive & ~gap_stop & (o >= target)
    hit_stop = alive & ~gap_stop & ~gap_tgt & (lo <= stop)
    hit_tgt = alive & ~gap_stop & ~gap_tgt & ~hit_stop & (hi >= target)
    exit_px = np.where(gap_stop | gap_tgt, o, np.where(hit_stop, stop, target))
    return gap_stop | hit_stop, gap_tgt | hit_tgt, exit_px


def _summarise(target_hit, stop_hit, exit_px, entry, stop, n):
    neither = ~(target_hit | stop_hit)
    r = (exit_px - entry) / (entry - stop)
    return {
        "n": int(n),
        "target_first_pct": round(float(target_hit.mean() * 100), 1),
        "stop_first_pct": round(float(stop_hit.mean() * 100), 1),
        "neither_pct": round(float(neither.mean() * 100), 1),
        "avg_r": round(float(r.mean()), 2),
    }


def simulate(hist, entry, stop, target, days, replays=10000, seed=19):
    """Monte Carlo replays from the stock's own daily ratios. Long plans only."""
    if not (stop < entry < target):
        raise ValueError("need stop < entry < target for a long plan")
    pool = _ratios(hist)
    if len(pool) < 60:
        raise ValueError("need at least 60 days of history")
    rng = np.random.default_rng(seed)
    price = np.full(replays, float(entry))
    alive = np.ones(replays, bool)
    tgt_hit, stp_hit = np.zeros(replays, bool), np.zeros(replays, bool)
    exit_px = price.copy()
    for _ in range(int(days)):
        o, hi, lo, c = (pool[rng.integers(0, len(pool), replays)] * price[:, None]).T
        s, t, px = _resolve(o, hi, lo, stop, target, alive)
        stp_hit |= s
        tgt_hit |= t
        exit_px = np.where(s | t, px, exit_px)
        alive &= ~(s | t)
        price = np.where(alive, c, price)
        exit_px = np.where(alive, price, exit_px)  # still open: marked at the latest close
    out = _summarise(tgt_hit, stp_hit, exit_px, entry, stop, replays)
    out["final_p10"], out["final_p50"], out["final_p90"] = (round(float(x), 2) for x in np.percentile(exit_px, [10, 50, 90]))
    out["seed"] = seed
    return out


def history(hist, entry, stop, target, days, max_days=500):
    """The same plan, as % distances, started on every real past day (overlapping windows)."""
    h = hist.tail(max_days + days)
    o, hi, lo, c = (h[k].values.astype(float) for k in ("open", "high", "low", "close"))
    s_frac, t_frac = stop / entry, target / entry
    starts = range(0, len(c) - days - 1)
    tgt_hit, stp_hit, exits = [], [], []
    for i in starts:
        e = c[i]
        s_lvl, t_lvl = e * s_frac, e * t_frac
        res = (False, False, c[i + days])
        for j in range(i + 1, i + days + 1):
            s, t, px = _resolve(o[j:j + 1], hi[j:j + 1], lo[j:j + 1], s_lvl, t_lvl, np.ones(1, bool))
            if s[0] or t[0]:
                res = (bool(t[0]), bool(s[0]), float(px[0]))
                break
        tgt_hit.append(res[0])
        stp_hit.append(res[1])
        exits.append(res[2] / e * entry)  # rescale to this plan's prices
    if not tgt_hit:
        raise ValueError("not enough history for this horizon")
    return _summarise(np.array(tgt_hit), np.array(stp_hit), np.array(exits), entry, stop, len(tgt_hit))


def odds(hist, entry, stop, target, days, replays=10000, seed=19):
    """Replays + history + a one-line honest verdict."""
    mc = simulate(hist, entry, stop, target, days, replays, seed)
    past = history(hist, entry, stop, target, days)
    # Win rate needed to break even if every trade ends at the stop or the target.
    breakeven = (entry - stop) / (target - stop) * 100
    def _win(r):
        d = r["target_first_pct"] + r["stop_first_pct"]
        return (r["target_first_pct"] / d * 100 if d else 0.0), d

    (win_mc, decided), (win_hist, _) = _win(mc), _win(past)
    win = min(win_mc, win_hist)  # judge by the less favourable of replays and real history
    if decided < 30:
        verdict = "Mostly unresolved: within this horizon the price usually reaches neither level."
    elif win >= breakeven + 10:
        verdict = "Past moves favour this plan: they reach the target first more often than the break-even rate. In testing, plans with this label did not do better than others."
    elif win <= breakeven - 10:
        verdict = "Past moves go against this plan: the stop is hit first more often than this plan can afford."
    else:
        verdict = "Close to a coin flip after accounting for the reward-to-risk."
    return {"replays": mc, "history": past, "breakeven_win_pct": round(breakeven, 1),
            "win_pct_when_decided": round(win, 1), "verdict": verdict, "days": int(days)}
