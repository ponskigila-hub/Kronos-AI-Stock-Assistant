# Kronos features — what each one does

Every feature below was exercised against the running app on 12 December 2026 and again on 19 December 2026
(real Yahoo Finance data, Kronos-base model on CPU). Measured results are in the README under *Evaluation*. "Tested" shows the result;
🔧 marks bugs the test found and that are now fixed (each has a regression test in `tests/test_regressions.py`).

**New here? Use three things:** type a ticker on the home page → read the **Stock** page →
press **Forecast**. Everything else is optional.

## Start here (top menu)

| Feature | Where | What it does | Tested |
|---|---|---|---|
| **Ticker lookup** | Home page box | Type any ticker (AAPL, NVDA, BBCA.JK, BTC-USD) and jump to its Stock page. | ✅ |
| **Stock** | `/stock/<TICKER>` | Price, chart (1D–5Y), returns for 1W–5Y, key stats (market cap, P/E, EPS, beta, dividend yield, 52-week range), analyst consensus, and a technical read (trend, RSI, VWAP, support/resistance). A **Next steps** bar links to every other tool for that ticker. | ✅ |
| **Forecast** | `/forecast` | Runs the Kronos model on the last ~400 days of prices and draws a price path for 1 week to 2 months ahead, with a high / centre / low range. Adds news tone, earnings-date warnings and the analyst target as context. Shows the current market status and crash risk. Optional multi-path mode samples 8 futures (slower). CSV upload forecasts a list of tickers. | ✅ standard (about 45 s on a 12-thread CPU) · ⚠️ 8-path mode not re-run: too slow on CPU · 🔧 fixed: crash when two forecasts ran at once; range was far too narrow |
| **Watchlist** | `/watchlist` | Save tickers with a note and a buy zone (low–high); a strip under the menu shows today's % moves. Also a correlation matrix and heatmap, and JSON export/import. | ✅ |
| **Chat** | `/chat` | Ask in plain language: "forecast NVDA", "compare AAPL and MSFT", "why", "risks", "news", "fundamentals". Understood intents run the same tools as the pages; other questions go to Google Gemini when a key is set. Common Indonesian requests work too ("prediksi BBCA", "berita TSLA"); replies are in English. Chats are saved as sessions you can reopen or delete. | ✅ · 🔧 fixed: ordinary words read as tickers ("going down" → Dow Jones) |

## Research deeper (More menu)

| Feature | Where | What it does | Tested |
|---|---|---|---|
| **Screener** | `/screener` | Filters the S&P 500, NASDAQ-100, Dow 30 or your own list by trend, momentum, liquidity and risk, then scores and ranks a short list. Presets: momentum, breakout, trend-following, pullback, conservative, Kronos candidates. Can re-rank the finalists with Kronos forecasts. The score describes the chart; in testing it did not predict returns. | ✅ |
| **Valuation** | `/valuation` | Compares a company with 3–5 competitors you choose on growth, margins, profitability and multiples (P/E, EV/EBITDA…), and spells out where it leads or lags. | ✅ · 🔧 fixed: the result page always crashed |
| **Fundamentals** | `/insights` | Earnings cues, multi-period income/balance/cash-flow statements, relative multiples, a simple DCF value range and headline sentiment; optional macro panel. | ✅ |
| **News** | `/news` | Latest headlines for a ticker (Yahoo, plus Finnhub/NewsAPI if configured), each scored positive / negative / neutral. The scoring is simple and misses most tone; IDX tickers usually have no headlines. | ✅ · 🔧 fixed: no news when Yahoo's main feed is down |
| **Research desk** | `/research` | Side-by-side comparison table, 9 prompt templates (financials, Wall Street breakdown, overview, forecast, compare, long-term, news, risk, pre-earnings), saved thesis notes per ticker, and options positioning (put/call tilt) where options are listed. | ✅ |

## Plan & practice (More menu)

| Feature | Where | What it does | Tested |
|---|---|---|---|
| **Invest plan** | `/invest` | For a multi-week hold: a buy zone, protective stop and staged sell targets (T1–T3) from price structure, the forecast and analyst targets, plus a position size from your account size and risk %. A fundamentals checklist is included. Inputs are not stored. | ✅ (about 1 min on CPU, it runs a forecast) · 🔧 fixed: position size could exceed the account |
| **Demo trade** | `/simulation` | Paper portfolio with virtual money and live prices. Preview a ticker, buy or sell, and see P&L. Each buy records the forecast so it can be graded later (direction right? how far off?). | ✅ · 🔧 fixed: opening the page started up to 12 forecasts |
| **Backtest** | `/backtest` | Replays history: at each past date Kronos sees only earlier prices, forecasts, and is scored against what happened and against simple baselines (naive, drift, moving average). Shows error and direction accuracy. | ✅ (about 7 min for 5 windows on CPU) · 🔧 fixed: crashed when finishing ("outside of application context") |
| **Day trade** (advanced) | `/daytrade` | Intraday tools: a trade ticket (opening-range breakout check, stop, size), a gappers scanner, an entry timer for a setup, and an exit planner. Pure calculations — no broker. | ✅ · 🔧 fixed: exit planner always crashed |

## Everywhere

| Feature | What it does |
|---|---|
| **Tool search** (Ctrl+K) | Jump to any page by name. |
| **Light / dark theme** | Toggle in the top-right corner; remembered in your browser. |
| **Market clocks** | US and IDX (Indonesia) session status in the header. |
| **Legal & privacy** | Footer links to Privacy, Terms, Cookies, Refunds and **Delete my data**. See `COMPLIANCE.md`. |

## Command line and bots

| Tool | What it does |
|---|---|
| `python chat_cli.py` | The chat assistant in a terminal. |
| `python run_backtest.py --tickers AAPL MSFT` | The full walk-forward backtesting framework with benchmarks and charts (see `BACKTEST_README.md`). |
| `integrations/discord_bot.py`, `integrations/whatsapp_bot.py` | Optional bots that share the same assistant (need their own tokens). |

## Things to know

- Forecasts on CPU take from under a minute to several minutes. A GPU makes them much faster.
- Data comes from Yahoo Finance and may be delayed or occasionally wrong.
- Nothing here places orders. Forecasts are scenarios, not advice.
- **Measured accuracy:** over 64 historical 14-day forecasts (6 US + 2 IDX stocks), the old settings averaged 11.6% error and predicted a fall two times out of three. The current settings (128-day context, 20% of the move) average 5.8%, the same as "price stays the same", with no bias and ~80% of real prices inside the range. Use the range, not the centre line.
- **Forecast range:** width comes from a volatility forecast (recent + long-run, calibrated to ~80% of past outcomes), so it widens after market shocks and narrows when markets are calm.
- **Invest plan → Odds check (Time Machine):** how often this stock's own past daily moves reached each target before the stop. No model, so no up/down lean.
- **Fundamentals → DCF:** values the company from approximate owner earnings (operating cash flow − capex − stock pay), with a low/base/high range and a 2/3 "buy below" price. Not shown for banks, or when statements and share price use different currencies.
- **Fundamentals → Graham value:** Graham's formula value, Graham Number and a 2/3 "buy below" price; not shown for loss-making companies.
