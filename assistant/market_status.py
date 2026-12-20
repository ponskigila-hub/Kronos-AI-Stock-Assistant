"""Where the US and Indonesian markets stand now, and how often a sharp drop followed the same conditions."""
import numpy as np

from .data_fetcher import fetch_history
from .screener.scoring import get_regime_adjusted_weights

# (state, jumpy) -> (% of days followed by a 5%+ dip within 14 trading days, % where the index ended higher).
# Measured December 2026 on daily closes, S&P 500 since 1997 and IHSG since 1997; same pattern before and after 2013.
MARKETS = {
    "US": {"symbol": "^GSPC", "name": "S&P 500", "usual": 13, "history": {
        ("bear", True): (27, 63), ("bear", False): (25, 48), ("sideways", True): (25, 64),
        ("sideways", False): (10, 66), ("bull", True): (14, 68), ("bull", False): (7, 63)}},
    "IDX": {"symbol": "^JKSE", "name": "IHSG", "usual": 20, "history": {
        ("bear", True): (36, 56), ("bear", False): (23, 50), ("sideways", True): (40, 49),
        ("sideways", False): (22, 56), ("bull", True): (32, 50), ("bull", False): (12, 65)}},
}


def describe(df, market):
    """df: ~1,400 daily bars. Same bull/bear/sideways rule as the Screener."""
    close = df["close"].astype(float)
    _, state = get_regime_adjusted_weights(None, df)
    vol = np.log(close).diff().ewm(alpha=0.06).std()
    jumpy = bool(vol.iloc[-1] > 1.5 * vol.tail(1260).median())
    drop, up = market["history"][(state, jumpy)]
    usual = market["usual"]
    return {
        "name": market["name"], "state": state, "jumpy": jumpy,
        "risk": "high" if drop >= 1.5 * usual else "low" if drop <= 0.75 * usual else "normal",
        "drop_pct": drop, "usual_pct": usual, "up_pct": up,
        "price": round(float(close.iloc[-1]), 1),
        "vs_sma200_pct": round((close.iloc[-1] / close.tail(200).mean() - 1) * 100, 1),
        "vs_high_pct": round((close.iloc[-1] / close.tail(252).max() - 1) * 100, 1),
        "as_of": str(df["timestamps"].iloc[-1])[:10],
    }


def market_status():
    """One entry per market. A market whose data cannot be loaded is left out."""
    out = []
    for market in MARKETS.values():
        try:
            out.append(describe(fetch_history(market["symbol"], lookback_days=1400), market))
        except Exception:
            continue
    return out


def as_text(m):
    side = "above" if m["vs_sma200_pct"] >= 0 else "below"
    return (f"{m['name']}: {m['state']} market, daily swings {'larger than usual' if m['jumpy'] else 'normal'}. "
            f"Crash risk: {m['risk']}. The index is {abs(m['vs_sma200_pct'])}% {side} its 200-day average and "
            f"{abs(m['vs_high_pct'])}% under its one-year high ({m['as_of']}). In past markets like this it dipped 5% or more "
            f"within 14 trading days {m['drop_pct']}% of the time (usually {m['usual_pct']}%), and still ended higher "
            f"{m['up_pct']}% of the time.")
