# How Kronos works

## 1. Kronos foundation model (core forecast engine)
- Transformer architecture specialized for financial time series (“language of markets”).
- **Hybrid tokenization** with Binary Spherical Quantization (BSQuantizer) that compresses continuous OHLCV into discrete tokens.
- Autoregressive multi-step prediction of future OHLCV bars.
- Supports multi-sample generation (temperature / top-p) to produce distribution of paths → confidence bands.
- Small inference tweaks in this fork: GPU auto-detect (CUDA/MPS), CPU thread limiting, continuity bias correction (anchor first predicted close to last observed close), one inference at a time (the model's rotary cache is shared), and a range floored at a calibrated volatility forecast (see below).
- **Range width** (`forecaster._band_half`): volatility = 50/50 blend of EWMA (RiskMetrics, λ = 0.94) and the long-run standard deviation, because volatility clusters but mean-reverts over weeks (the idea behind GARCH). A conformal factor then rescales it so ~80% of the last 150 known 14-day outcomes would have landed inside. Checked on 18 US, IDX, crypto and commodity tickers that were not used to design it (5,724 overlapping 14-day windows, range centred on the last close): 79.5% of real prices landed inside, versus 83.6% with the old fixed 400-day volatility. By market state the new range covers 88% / 79% / 76% (volatile / normal / calm) versus 77% / 82% / 90%, so it errs on the wide side after shocks and slightly narrow in calm markets. On a combined width-and-misses score the two methods tie (26.6 vs 26.5): the gain is calibration, not extra accuracy.
- Only **completed** daily candles are used: during market hours today's unfinished bar is dropped.
- News and analyst targets **do not** move the forecast centre by default (`FORECAST_NEWS_NUDGE`, `FORECAST_ANALYST_NUDGE` = 0): neither has been validated, and past news cannot be replayed for a backtest. They still appear as context and can widen the range.
- Model weights loaded from Hugging Face (`NeoQuasar/Kronos-base` by default; mini/small variants configurable).

## 2. Data pipeline
- Provider abstraction (`assistant/providers/`): yfinance (default, no key) + optional Twelve Data fallback.
- Normalized schema expected by Kronos: `timestamps, open, high, low, close, volume, amount`.
- Short-lived in-memory history cache + on-disk forecast cache.
- Ticker validation and multi-ticker concurrent fetch.

## 3. Technical analysis
- Classic indicators (SMA, EMA, RSI, MACD, Bollinger Bands, ATR, volume metrics).
- Support / resistance levels.
- Simple market-regime detection (trend + volatility) used both for explanation and for historical accuracy notes.

## 4. Explainability
- Rule-based narrative generator (`assistant/explain.py`) that turns indicator readings + forecast delta + news into readable text.
- Optional **Gemini** when `GEMINI_API_KEY` is set:
  - `polish_explanation()` — rewrites rule-based forecast notes into smoother prose (numbers/facts unchanged).
  - `general_chat()` — answers free-form questions that did not match a structured intent (e.g. “how does this app work?”), steered toward real app features (screener, forecast, …).
  - Without a key, or on any API failure/timeout, the app stays fully rule-based offline.
- Beginner vs advanced language mode.

## 5. NLP / intent routing
- Lightweight regex + keyword intent classifier (`assistant/nlp.py`) — no heavy NLU model required.
- Conversation context (last tickers, beginner mode) for follow-ups (“why”, “risks”, “compare them”).

## 6. Screener pipeline
```
Universe → concurrent download (cached) → metrics → filters → weighted score → Top-N
         → (optional) Kronos forecast re-rank → final ranking + reasons
```
- Metrics are price and volume only: trend, momentum, volatility, liquidity, risk, relative strength.
- Presets + fully custom filters/weights.
- Designed to be free of look-ahead bias within a single screen (all computed as-of latest bar).
- **The score does not predict returns** (tested December 2026 without the Kronos stage: 227 current US large caps, 119 monthly screens, 2017–2026). Rank correlation between score and next-month return was −0.003 (t = −0.2). The top fifth returned 1.39% a month and the bottom fifth 1.46%. None of the six presets beat the universe average significantly, and 3-month results agree. The test can rule out a strong edge, not a very small one. It uses today's index members (survivorship bias) and ignores dividends and costs. Treat the score as a description of the chart, useful for narrowing a list.

## 7. Backtesting
- Walk-forward validation (rolling train / test windows).
- Multiple baseline forecasters sharing the same `predict_fn` interface (naive, drift, moving average, linear regression, ARIMA).
- Metrics: MAE, RMSE, MAPE, directional accuracy, Sharpe-like stats, drawdown, etc.
- Regime splitting and residual diagnostics (normality, autocorrelation, heteroscedasticity).
- **Diebold–Mariano** test for paired forecast-error comparison vs baselines (see `backtesting/significance.py` and [BACKTEST_README.md](../BACKTEST_README.md)).
- **Range check**: how often the real price landed inside the forecast range (well calibrated ≈ 80%). Kronos runs with a fixed seed so results repeat, and the report warns when fewer than 30 forecasts were tested.
- See [BACKTEST_README.md](../BACKTEST_README.md) for full details.

## 8. Additional modules
- **Relative valuation**: peer-group multiples; transparent and offline-testable.
- **Graham value** (`assistant/deep_research.py`): V = EPS × (8.5 + 2g) × 4.4 / Y, with g the yearly revenue growth over the available annual reports (about 3 years), capped at 0–15%, and Y the AAA-grade bond yield (`GRAHAM_BOND_YIELD_US` / `_ID`). Skipped for loss-making companies or when the financial-statement currency differs from the price currency. Least meaningful for banks and fast-growing tech.
- **Research notes (Dec 2026)**: BlackRock's systematic teams combine many signals into return forecasts and warn about overfitting; Berkshire values businesses from owner earnings (cash a business returns) with a margin of safety; the academic literature finds price direction hard to forecast but volatility forecastable. Kronos applies part of this: a shrunk centre, an EWMA-based calibrated range (not a full GARCH model), a Graham value with a margin of safety, and a DCF on approximate owner earnings (annual operating cash flow − capex − stock pay) with a 2/3 margin of safety. The DCF deducts all capex, because companies do not report how much is maintenance, and its values have not been tested against later returns. The Screener combines several signals, but its weights are hand-picked and showed no predictive power. Quantum computing is **not** used: banks' quantum finance work (option pricing, portfolio optimisation) is still at the prototype stage with no practical advantage yet.
- **Time Machine** (`assistant/timemachine.py`): a no-model odds check for a long plan. Gaps through the stop fill at the open; a day that touches both levels counts as the stop. The verdict uses the less favourable of the replays and the real history.
- **Sentiment log**: each day's headline sentiment per ticker is saved to the `news_sentiment` table, so whether sentiment predicts returns can be tested once enough days are collected.
- **Paper trading simulation**: “buy” at real price today, track P&L against future real prices (complements historical backtests).
- **Portfolio helpers**: correlation matrix + heatmap for the watchlist, basic multi-ticker analysis.
- **Watchlist annotations**: per-ticker free-text notes and entry zones (low/high buy range) on the Watchlist page (`assistant/watchlist_extras.py`).

## 9. Web & integrations
- Flask webapp with background job queue for long-running forecasts (so the browser can leave the chat page).
- Persistent sessions → stable per-user identity for watchlist / paper positions / conversation history.
- Discord & WhatsApp bots are pure adapters over `StockAssistant.handle_message()`.



## SQLite persistence

| Piece | Role |
|-------|------|
| `assistant/db.py` | Connection, schema, one-time JSON→SQLite migration |
| `assistant/storage.py` | `load_json` / `save_json` — **SQLite first**, then file, then backups |
| `assistant_data/kronos.db` | Primary database file |
| `kv_documents` table | Document store keyed by the same paths as the old JSON files |
| JSON mirror + `assistant_data/backups/` | Crash-safe mirror and restore UI |

Inspect:

```bash
sqlite3 assistant_data/kronos.db "SELECT path FROM kv_documents;"
```
