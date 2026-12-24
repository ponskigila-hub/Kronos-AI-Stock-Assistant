"""Compare past Kronos forecasts with the real prices, for the README tables and charts.

    python evaluate_forecasts.py run     # a few hours on CPU, resumes if stopped; add tickers to run only those
    python evaluate_forecasts.py report  # prints the tables, writes docs/evaluation-*.png

Prices are fetched when needed and not stored; only the forecasts and outcomes go to backtest_results/.
"""
import os
import sys

# The tested settings, whatever the local .env says.
os.environ.update(FORECAST_DRIFT_BLEND="0", FORECAST_ANALYST_NUDGE="0", FORECAST_NEWS_NUDGE="0")
ROOT = os.path.dirname(os.path.abspath(__file__))

import pandas as pd

STOCKS = ["AAPL", "NVDA", "TSLA", "JPM", "KO", "XOM", "WMT", "SPY"]
STARTS = [f"{year}-{month}-01" for year in range(2022, 2027) for month in ("02", "08")]
DAYS = 30
HISTORY = 400
RESULTS = os.path.join(ROOT, "backtest_results", "evaluation.csv")


def run():
    from assistant import data_fetcher, forecaster

    stocks = sys.argv[2:] or STOCKS
    os.makedirs(os.path.dirname(RESULTS), exist_ok=True)
    done = set()
    if os.path.exists(RESULTS):
        done = set(pd.read_csv(RESULTS)[["stock", "start"]].itertuples(index=False, name=None))
    prices = {s: data_fetcher.fetch_history(s, lookback_days=1800).reset_index(drop=True) for s in stocks}
    for start in STARTS:
        for stock in stocks:
            if (stock, start) in done:
                continue
            df = prices[stock]
            first = int((pd.to_datetime(df["timestamps"]) < start).sum())  # index of the first forecast day
            past, future = df.iloc[first - HISTORY:first].reset_index(drop=True), df.iloc[first:first + DAYS]
            if len(past) < HISTORY or len(future) < DAYS:
                print("skipped, not enough prices:", stock, start, flush=True)
                continue
            fc = forecaster.run_forecast(past, pred_len=DAYS, n_runs=1)
            pd.DataFrame({
                "stock": stock, "start": start, "day": range(1, DAYS + 1),
                "date": pd.to_datetime(future["timestamps"]).dt.date.values,
                "last": past["close"].iloc[-1], "forecast": fc["pred_df"]["close"].values,
                "low": fc["low_df"]["close"].values, "high": fc["high_df"]["close"].values,
                "actual": future["close"].values,
            }).to_csv(RESULTS, mode="a", header=not os.path.exists(RESULTS), index=False)
            print(stock, start, flush=True)


def score(df):
    """One row per forecast and day: how far off, and whether the real price landed in the range."""
    df = df.copy()
    df["kronos"] = (df["forecast"] - df["actual"]).abs() / df["last"] * 100
    df["no_change"] = (df["last"] - df["actual"]).abs() / df["last"] * 100
    df["in_range"] = df["actual"].between(df["low"], df["high"]) * 100.0
    df["direction"] = ((df["forecast"] > df["last"]) == (df["actual"] > df["last"])) * 100.0
    df["year"] = df["start"].str[:4]
    return df


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from assistant import data_fetcher
    from backtesting.significance import random_timing_test

    df = score(pd.read_csv(RESULTS))
    picked = df[df["day"].isin([5, 10, 20, 30])]
    for title, part, by in (("Days ahead", picked, "day"), ("Stock", df[df["day"] == 20], "stock"),
                            ("Year", df[df["day"] == 20], "year")):
        groups = part.groupby(by, sort=by != "stock")
        table = groups[["kronos", "no_change", "direction", "in_range"]].mean()
        print(f"\n| {title} | Forecasts | Kronos missed by | \"No change\" missed by | Direction right | Real price in range |")
        print("|---|---|---|---|---|---|")
        for name, row in table.iterrows():
            print(f"| {name} | {len(groups.get_group(name))} | {row.kronos:.1f}% | {row.no_change:.1f}% "
                  f"| {row.direction:.0f}% | {row.in_range:.0f}% |")

    print("\nSkill or luck: how often the same buys and sells on shuffled dates did at least as well")
    for day, part in picked.groupby("day"):
        moves = part.assign(signal=(part["forecast"] > part["last"]) * 2 - 1, change=part["actual"] / part["last"] - 1)
        table = moves.pivot(index="start", columns="stock")
        # Only 10 dates: enough to print, too few to prove a small edge.
        p = random_timing_test(table["signal"], table["change"], min_origins=10)["p_value"]
        print(f"  {day} days ahead: {p * 100:.0f}%")

    ink, muted, grid, blue, orange = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": ink, "axes.edgecolor": grid,
                         "axes.labelcolor": muted, "xtick.color": muted, "ytick.color": muted,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True})
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)

    # 1. Every forecast drawn over the real price, one panel per stock.
    fig, axes = plt.subplots(4, 2, figsize=(14, 15), sharex=True)
    for ax, stock in zip(axes.flat, STOCKS):
        mine = df[df["stock"] == stock]
        prices = data_fetcher.fetch_history(stock, lookback_days=1300)
        prices = prices[pd.to_datetime(prices["timestamps"]) >= "2022-01-01"]
        ax.plot(pd.to_datetime(prices["timestamps"]), prices["close"], color=ink, lw=1.1, label="Real price")
        for i, (_, one) in enumerate(mine.groupby("start")):
            dates = pd.to_datetime(one["date"])
            ax.fill_between(dates, one["low"], one["high"], color=blue, alpha=0.3, lw=0,
                            label=None if i else "Kronos range, 30 trading days")
            ax.plot(dates, one["forecast"], color=blue, lw=2, label=None if i else "Kronos centre line")
        inside = mine[mine["day"] == 20]["in_range"].mean()
        ax.set_title(f"{stock}   in range on day 20: {inside:.0f}%", loc="left", fontsize=12, color=ink)
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.yaxis.set_major_formatter("${x:,.0f}")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.suptitle("Kronos forecasts against the real price", x=0.02, ha="left", fontsize=17, fontweight="bold")
    fig.legend(handles, labels, loc="upper right", ncol=3, frameon=False, bbox_to_anchor=(0.985, 0.992))
    fig.tight_layout(rect=(0, 0, 1, 0.975))
    fig.savefig(os.path.join(ROOT, "docs", "evaluation-prices.png"), dpi=110)

    # 2. The latest forecast of every stock, close up.
    latest = df[df["start"] == df["start"].max()]
    fig, axes = plt.subplots(2, 4, figsize=(14, 6.6), sharex=True)
    for ax, stock in zip(axes.flat, STOCKS):
        one = latest[latest["stock"] == stock]
        days, last = [0, *one["day"]], one["last"].iloc[0]
        ax.fill_between(days, [last, *one["low"]], [last, *one["high"]], color=blue, alpha=0.2, lw=0, label="Kronos range")
        ax.plot(days, [last, *one["forecast"]], color=blue, lw=2, label="Kronos centre line")
        ax.plot(days, [last, *one["actual"]], color=ink, lw=2, label="Real price")
        ax.set_title(stock, loc="left", fontsize=12, color=ink)
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.yaxis.set_major_formatter("${x:,.0f}")
    for ax in axes[1]:
        ax.set_xlabel("Trading days ahead")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.suptitle(f"Latest test: forecasts made {pd.Timestamp(df['start'].max()):%B %Y}", x=0.02, ha="left",
                 fontsize=17, fontweight="bold")
    fig.legend(handles, labels, loc="upper right", ncol=3, frameon=False, bbox_to_anchor=(0.985, 0.985))
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(ROOT, "docs", "evaluation-latest.png"), dpi=110)

    # 3. Does it get worse further ahead, and is the range honest?
    by_day = picked.groupby("day")[["kronos", "no_change", "in_range"]].mean()
    fig, (left, right) = plt.subplots(1, 2, figsize=(14, 5))
    spots = range(len(by_day))
    for offset, column, colour, label in ((-0.2, "kronos", blue, "Kronos centre line"),
                                          (0.2, "no_change", orange, '"Price stays the same"')):
        bars = left.bar([s + offset for s in spots], by_day[column], width=0.36, color=colour, label=label)
        left.bar_label(bars, fmt="%.1f%%", padding=3, color=ink)
    left.set_title("Average miss (lower is better)", loc="left", fontsize=13, fontweight="bold", pad=30)
    left.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(-0.02, 1.0))
    bars = right.bar(spots, by_day["in_range"], width=0.5, color=blue)
    right.bar_label(bars, fmt="%.0f%%", label_type="center", color="white", fontsize=14, fontweight="bold")
    right.axhline(80, color=muted, lw=1.2)
    right.text(len(by_day) - 0.45, 80, "Goal\n80%", va="center", color=muted)
    right.set_ylim(0, 100)
    right.set_title("Real price landed inside the range", loc="left", fontsize=13, fontweight="bold", pad=30)
    for ax in (left, right):
        ax.set_xticks(list(spots), [f"{d} days" for d in by_day.index])
        ax.set_xlabel("Trading days ahead")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
    fig.tight_layout(w_pad=4)
    fig.savefig(os.path.join(ROOT, "docs", "evaluation-days.png"), dpi=110)


if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]]()
