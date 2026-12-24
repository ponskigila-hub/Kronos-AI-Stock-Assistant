# Evaluation details

The short version, with charts, is in the [README](../README.md#how-accurate-is-it). This page has every test behind it.

Measured 19 December 2026 on live Yahoo Finance data, on a 12-thread CPU without a GPU.
**The software works and its calculations are correct, but no feature was shown to predict which way a price will go.**
Use Kronos to organise research and see a realistic price range, not as a source of buy signals.

## Does it predict anything?

| Feature | Test | Result | Verdict |
|---|---|---|---|
| **Forecast, centre line** | 180 forecasts, 22 tickers, 2010–2026, 14 days | 5.1% average error; "price stays the same" 4.9%. Direction right 50% of the time | No better than no change |
| **Forecast, range** | 5,724 windows, 18 tickers not used for tuning, 14 days | 79.5% of real prices inside (target 80%) | ✅ Well calibrated |
| **Screener score** | 227 US stocks, 119 monthly screens, 2017–2026 | Rank correlation with next-month return −0.003 (t = −0.2) | No predictive power |
| **Invest plan odds, percentages** | 2,160 past plans per target, 40 US/IDX tickers, 42 days | 1R target: 47.2% predicted, 44.7% happened. 2R: 25.8% vs 23.9% | ✅ Close; about 2 points optimistic, and too optimistic for its highest odds |
| **Invest plan odds, verdict** | Same plans | "Past moves favour this plan" averaged +0.07R (1R) and 0.00R (2R); all other plans +0.11R and +0.16R | No benefit from the label |
| **Day trade breakout** (15-min range, stop at range low, 2R target) | 1,125 trades, 35 US stocks, 58 sessions, before costs | +0.03R per trade, −0.01% return, 51% winners (t = −1.1 by day) | No edge |
| **Day trade scanner**, 5 patterns | 40 tickers, about 105,000 stock-days, next 5 days vs the average | Differences from −0.16% to +0.25%; no pattern reliably positive | No edge |
| **News sentiment** | 169 real headlines labelled by hand | 57% correct (always "neutral" would score 51%); finds 29% of positive and 27% of negative headlines | Weak: misses most tone |
| **DCF / Graham value** | Dow 30 + 14 IDX stocks | DCF available for 31 of 44, Graham for 43. Only 22% (US) and 12% (IDX) of DCF values are within 25% of the price | Wide sanity range; not tested against returns |

## In bull, bear and sideways markets

Range test on 12,848 windows of 14 days, 22 US and IDX tickers, 2010–2026. A market is *bear* when its index is under its 200-day
average, *bull* when it is above both the 50- and 200-day averages, and *sideways* otherwise. Target: 80% of real prices inside.

| Market when the forecast is made | Inside the range | | What the index then did in those 14 days | Inside the range |
|---|---|---|---|---|
| Bear | 80.4% | | Moved less than 5% | 81.7% |
| Bull | 79.0% | | Rose 5% or more | 66.5% |
| Sideways | 76.0% | | **Fell 5% or more** | **49.4%** |

**Kronos centre line**, 180 forecasts on random dates (60 per market type, one model run each, analyst and drift blending off):

| Market | Kronos error | "Price stays the same" error | Direction right | Kronos said "up" | Price went up |
|---|---|---|---|---|---|
| Bear | 5.9% | 5.9% | 50% | 70% | 50% |
| Bull | 5.5% | 4.7% | 40% | 18% | 52% |
| Sideways | 3.9% | 4.1% | 60% | 43% | 53% |

Kronos tends to bet against the current trend. In bull markets that made it clearly worse than assuming no change (t = 3.1); elsewhere
the difference is small enough to be chance. The model may have seen some of these years in training; on the 26 forecasts from July 2024 on,
direction was right 35% of the time. This test also showed that centring the range on the model's line lowered coverage (73% vs 77%),
so the range is now centred on the last price, the way the table above measures it.

The range suits established bull and bear markets, but **it does not protect against a sudden crash**.
Invest plan odds for the 1R target are too high in bull markets (48% predicted, 42% happened) and too low in bear markets (44% vs 48%).
The Screener score showed no reliable predictive power in any of the three.

**Market status warning** (Home, Forecast and Chat: "market status"). It measures crash *risk*, not direction. Daily closes since 1997:

| Index | Usual chance of a 5% dip within 14 trading days | In a bear market with unusually large daily swings | In a calm bull market |
|---|---|---|---|
| S&P 500 | 13% | 27% | 7% |
| IHSG | 20% | 36% | 12% |

Bear markets and large swings were each followed by more dips both before and after 2013. Even then the index still ended higher
more often than not, so the warning is a reason to size positions smaller, not a signal to sell. The 14-day windows overlap, so
they are not independent observations.

## Does it work?

| Feature | Live checks passed | Typical time |
|---|---|---|
| Pages, ticker search, legal, delete my data | 25/25 | under 0.1 s |
| Stock (10 tickers: US, IDX, crypto) | 50/50 | 0.5 s |
| News | 10/10 responses, but **no headlines for either IDX stock** | 0.8 s |
| Fundamentals | 18/18 | 1 s |
| Valuation | 4/4 | 1.6 s |
| Screener (Dow 30, 3 presets) | 3/3, plus 1/1 with Kronos re-rank | 1.2 s; 67 s with Kronos |
| Watchlist, notes, correlation, export/import | 11/11 | under 0.1 s (prices up to 2 s) |
| Research desk | 18/18 | 0.4 s; 33–50 s when it needs a forecast |
| Chat | 11/11 | 1 s; 39 s for a forecast |
| Forecast | 2/2 | 45 s |
| Invest plan | 1/1 | 68 s |
| Demo trade (preview, buy, sell) | 3/3 | 49 s for the preview |
| Backtest (5 windows) | 1/1 | 6.6 min |
| Day trade | 8/9: the live breakout scan could not run on a Saturday | 0.2 s |

**Chat understanding:** 25/25 intents and 24/25 tickers on new English sentences. An earlier, harder set scored 41/47 intents.
**Indonesian** works for common requests ("prediksi BBCA", "berita TSLA"), with replies in English. On 24 new casual sentences
it understood 15 the first time and found 23 of the 24 tickers; most misses have since been added. Unusual wording can still fall back to a forecast.

**Calculations:** RSI, MACD, ATR, moving averages and Bollinger bands match separately written textbook formulas on 10 tickers;
the correlation matrix matches a separate calculation.

## Limits of this evaluation

- The stock lists are today's large companies (survivorship bias), so historical average returns look better than they were.
- Headline and chat labels were written by one labeller (Claude), before looking at the app's word lists. Another person may disagree on some.
- Breakout results cover only about three months, because free 5-minute data goes back 60 days.
- The range was measured without news or earnings widening.
- Not tested: Discord and WhatsApp bots, the 8-path forecast, CSV upload, the Demo trade "Find ideas" button, GPU speed and many users at once.
- Only the forecast test in the README can be repeated from this repository (`evaluate_forecasts.py`). The other tests here were one-off scripts.

## Why the forecast settings changed

64 forecasts on AAPL, MSFT, NVDA, SPY, JPM, XOM, BBCA.JK and TLKM.JK, 14 trading days ahead, before the range-width update:

| Setup | Avg. error | Avg. bias | Real price inside range |
|---|---|---|---|
| "Price stays the same" | 5.8% | — | 80% |
| Old settings (400-day context, full move) | 11.6% | predicted a fall 66% of the time | 41% |
| **Current** (128-day context, 20% of the move, tested on unseen tickers) | **5.8%** | −0.2% | ~80% |

The old settings mostly pulled the price back toward its 400-day average.
