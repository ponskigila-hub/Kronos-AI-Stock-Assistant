# Kronos AI Stock Assistant

<p align="center">
  <img src="docs/demo.webp" width="900"
       alt="Kronos demo: type NVDA on the home page, open its Stock page with chart, stats and next steps, then run a Kronos forecast that shows a high, centre and low price range">
</p>

<p align="center"><em>Type a ticker → read the Stock page → run a forecast. Full tour in <a href="FEATURES.md">FEATURES.md</a>.</em></p>

Conversational AI stock analysis and forecasting app built on top of **Kronos** — a foundation transformer model for financial time series (OHLCV).

The core forecasting engine is the open-source Kronos model. This project wraps it with automatic market data, technical indicators, news sentiment, fundamentals, a stock screener, walk-forward backtesting, paper-trading simulation, relative valuation, interactive charts, and a full web UI + optional Discord/WhatsApp bots.

> **Disclaimer**: This is a research / educational tool. Forecasts are not financial advice. Past performance and model predictions do not guarantee future results.

> **Measured accuracy (December 2026):** walk-forward test, 64 forecasts on AAPL, MSFT, NVDA, SPY, JPM, XOM,
> BBCA.JK and TLKM.JK, 14 trading days ahead.
>
> | Setup | Avg. error | Avg. bias | Real price inside range |
> |---|---|---|---|
> | "Price stays the same" | 5.8% | — | 80% |
> | Old settings (400-day context, full move) | 11.6% | predicted a fall 66% of the time | 41% |
> | **Current** (128-day context, 20% of the move, tested on unseen tickers) | **5.8%** | −0.2% | ~80% |
>
> The old settings mostly pulled the price back toward its 400-day average. The current forecast has
> little overall bias in this test and its range is well calibrated, but it is **not more accurate than "no change"**: treat the
> **range** as the useful output, not the centre line. (This table was measured before the range-width update described below.) Run **Backtest** on any ticker to check it yourself.

---

## Features

| Feature | Description |
|---------|-------------|
| **Kronos forecasting** | Daily OHLCV forecast with a high / centre / low range. The range width comes from a volatility forecast (recent + long-run volatility, calibrated so ~80% of past outcomes land inside), so it widens after shocks and narrows in calm markets |
| **Conversational chat** | Rule-based intents (forecast, compare, why, risks, news, fundamentals, backtest, watchlist, …). Optional **Gemini** for free-form chat + smoother explanations when `GEMINI_API_KEY` is set |
| **Technical indicators** | SMA/EMA, RSI, MACD, Bollinger, ATR, support/resistance, regime detection |
| **News & sentiment** | Aggregated headlines (yfinance primary, optional Finnhub/NewsAPI) with simple word-count sentiment. Sentiment can widen the forecast range but does not move the centre; daily scores are logged so they can be tested later |
| **Fundamentals** | Key ratios, earnings dates, analyst consensus (via yfinance), plus **Graham value**: Benjamin Graham's formula, Graham Number and a 2/3 "buy below" price |
| **Stock screener** | Universe (S&P 500 / NASDAQ-100 / Dow / custom) → metrics → filters → score → optional Kronos re-rank |
| **Watchlist** | Per-user favorites, **per-ticker notes**, **entry zones** (buy range), **correlation matrix** + heatmap |
| **Backtesting** | Walk-forward validation, baselines (naive, drift, MA, linear, ARIMA), metrics, regime analysis; **Diebold–Mariano** pairwise significance (`backtesting/significance.py`) |
| **Invest plan** | Long-term entry zone, stop, T1–T3 targets, fundamental checklist, plus a **Time Machine odds check**: how often the stock's own past daily moves hit each target before the stop (10,000 replays + every real past start day) |
| **Day Trade desk** | Scanner, entry timer, exit planner, risk sizing (pure Python, no Claude, no broker) |
| **Paper trading** | Demo portfolio (preview, buys, P&amp;L) against live prices |
| **Relative valuation** | Peer multiples (P/E, EV/EBITDA, etc.) with scenario ranges |
| **Charts** | Interactive Plotly (history + forecast overlay, indicators, correlation) |
| **Persistence** | **SQLite** primary (`assistant_data/kronos.db`) + JSON file mirror & rotating backups |
| **Multi-interface** | Web app (primary), CLI chat, Discord bot, WhatsApp (Twilio) — all share the same `StockAssistant` core |

---

## Project structure

```
.
├── model/                  # Kronos foundation model (tokenizer + transformer + predictor)
├── assistant/              # All business logic (forecast, NLP, indicators, screener, …)
│   ├── providers/          # Market data providers (yfinance default, Twelve Data optional)
│   ├── screener/           # Universe → download → metrics → filter → score → Kronos
│   └── …
├── webapp/                 # Flask web UI (chat, forecast, screener, backtest, watchlist, valuation)
├── backtesting/            # Walk-forward framework + baseline forecasters
├── integrations/           # Thin Discord & WhatsApp adapters
├── tests/                  # Unit / integration tests
├── chat_cli.py             # Terminal chat for local testing
├── run_backtest.py         # CLI entry for backtesting
├── requirements.txt
├── .env.example
├── BACKTEST_README.md      # Deep-dive on the backtesting framework
└── DEPLOYMENT.md           # Deploy webapp / bots
```

Runtime data (watchlists, notes, entry zones, conversation history, forecast cache, paper positions) is stored under `assistant_data/` (created on first run, git-ignored). **Primary store is SQLite** (`assistant_data/kronos.db` via `assistant/db.py`); JSON files are still written as a durable mirror and for the backup/restore UI. Legacy `*.json` files are imported automatically on first DB init.

---

## Quick start

```bash
# 1. Create & activate virtualenv
python -m venv kronos_env
source kronos_env/bin/activate          # Windows: kronos_env\Scripts\activate

# 2. Install
pip install -r requirements.txt

# 3. (Optional) API keys for news / Discord / WhatsApp / Twelve Data
cp .env.example .env
# edit .env if needed — core forecast works with zero keys

# 4. Run
python chat_cli.py                      # terminal chat
# or
python webapp/app.py                    # web UI at http://127.0.0.1:5050 (override with WEBAPP_PORT)
```

First forecast downloads Kronos weights from Hugging Face and caches them locally.

### Example chat commands
```
forecast AAPL
why is it expected to rise
compare NVDA AMD
add TSLA to watchlist
my watchlist
backtest AAPL
news for MSFT
fundamentals GOOGL
```

---

## Architecture (high level)

```
User message
    │
    ▼
nlp.parse_intent()  ──►  intent + tickers + mode
    │
    ▼
StockAssistant.handle_message()
    │
    ├── data_fetcher (yfinance / Twelve Data) → OHLCV history
    ├── indicators.compute_indicators()
    ├── forecaster.run_forecast()  ──►  KronosPredictor (singleton)
    ├── news / fundamentals / valuation / screener / backtest …
    ├── explain.build_explanation()   (rule-based + optional LLM polish)
    └── charts (Plotly)
    │
    ▼
{ text, chart, image_path, data, suggestions }
```

- **Business logic lives only in `assistant/`**. Web, Discord, WhatsApp, and CLI are thin adapters.
- **Model loading is a process-wide singleton** (`assistant/model_loader.py`) so weights are loaded once.
- **Forecast cache** avoids re-running Kronos for identical (ticker, history, params) requests within a TTL.
- **Screener** is fully isolatable: one bad ticker never aborts the whole screen.

---

## Techniques & approaches used

### 1. Kronos foundation model (core forecast engine)
- Transformer architecture specialized for financial time series (“language of markets”).
- **Hybrid tokenization** with Binary Spherical Quantization (BSQuantizer) that compresses continuous OHLCV into discrete tokens.
- Autoregressive multi-step prediction of future OHLCV bars.
- Supports multi-sample generation (temperature / top-p) to produce distribution of paths → confidence bands.
- Small inference tweaks in this fork: GPU auto-detect (CUDA/MPS), CPU thread limiting, continuity bias correction (anchor first predicted close to last observed close), one inference at a time (the model's rotary cache is shared), and a range floored at a calibrated volatility forecast (see below).
- **Range width** (`forecaster._band_half`): volatility = 50/50 blend of EWMA (RiskMetrics, λ = 0.94) and the long-run standard deviation, because volatility clusters but mean-reverts over weeks (the idea behind GARCH). A conformal factor then rescales it so ~80% of the last 150 known 14-day outcomes would have landed inside. Checked on 18 US, IDX, crypto and commodity tickers that were not used to design it (5,724 overlapping 14-day windows, range centred on the last close): 79.5% of real prices landed inside, versus 83.6% with the old fixed 400-day volatility. By market state the new range covers 88% / 79% / 76% (volatile / normal / calm) versus 77% / 82% / 90%, so it errs on the wide side after shocks and slightly narrow in calm markets. On a combined width-and-misses score the two methods tie (26.6 vs 26.5): the gain is calibration, not extra accuracy.
- Only **completed** daily candles are used: during market hours today's unfinished bar is dropped.
- News and analyst targets **do not** move the forecast centre by default (`FORECAST_NEWS_NUDGE`, `FORECAST_ANALYST_NUDGE` = 0): neither has been validated, and past news cannot be replayed for a backtest. They still appear as context and can widen the range.
- Model weights loaded from Hugging Face (`NeoQuasar/Kronos-base` by default; mini/small variants configurable).

### 2. Data pipeline
- Provider abstraction (`assistant/providers/`): yfinance (default, no key) + optional Twelve Data fallback.
- Normalized schema expected by Kronos: `timestamps, open, high, low, close, volume, amount`.
- Short-lived in-memory history cache + on-disk forecast cache.
- Ticker validation and multi-ticker concurrent fetch.

### 3. Technical analysis
- Classic indicators (SMA, EMA, RSI, MACD, Bollinger Bands, ATR, volume metrics).
- Support / resistance levels.
- Simple market-regime detection (trend + volatility) used both for explanation and for historical accuracy notes.

### 4. Explainability
- Rule-based narrative generator (`assistant/explain.py`) that turns indicator readings + forecast delta + news into readable text.
- Optional **Gemini** when `GEMINI_API_KEY` is set:
  - `polish_explanation()` — rewrites rule-based forecast notes into smoother prose (numbers/facts unchanged).
  - `general_chat()` — answers free-form questions that did not match a structured intent (e.g. “how does this app work?”), steered toward real app features (screener, forecast, …).
  - Without a key, or on any API failure/timeout, the app stays fully rule-based offline.
- Beginner vs advanced language mode.

### 5. NLP / intent routing
- Lightweight regex + keyword intent classifier (`assistant/nlp.py`) — no heavy NLU model required.
- Conversation context (last tickers, beginner mode) for follow-ups (“why”, “risks”, “compare them”).

### 6. Screener pipeline
```
Universe → concurrent download (cached) → metrics → filters → weighted score → Top-N
         → (optional) Kronos forecast re-rank → final ranking + reasons
```
- Metrics are price and volume only: trend, momentum, volatility, liquidity, risk, relative strength.
- Presets + fully custom filters/weights.
- Designed to be free of look-ahead bias within a single screen (all computed as-of latest bar).
- **The score does not predict returns** (tested December 2026 without the Kronos stage: 227 current US large caps, 119 monthly screens, 2017–2026). Rank correlation between score and next-month return was −0.003 (t = −0.2). The top fifth returned 1.39% a month and the bottom fifth 1.46%. None of the six presets beat the universe average significantly, and 3-month results agree. The test can rule out a strong edge, not a very small one. It uses today's index members (survivorship bias) and ignores dividends and costs. Treat the score as a description of the chart, useful for narrowing a list.

### 7. Backtesting
- Walk-forward validation (rolling train / test windows).
- Multiple baseline forecasters sharing the same `predict_fn` interface (naive, drift, moving average, linear regression, ARIMA).
- Metrics: MAE, RMSE, MAPE, directional accuracy, Sharpe-like stats, drawdown, etc.
- Regime splitting and residual diagnostics (normality, autocorrelation, heteroscedasticity).
- **Diebold–Mariano** test for paired forecast-error comparison vs baselines (see `backtesting/significance.py` and `BACKTEST_README.md`).
- **Range check**: how often the real price landed inside the forecast range (well calibrated ≈ 80%). Kronos runs with a fixed seed so results repeat, and the report warns when fewer than 30 forecasts were tested.
- See `BACKTEST_README.md` for full details.

### 8. Additional modules
- **Relative valuation**: peer-group multiples; transparent and offline-testable.
- **Graham value** (`assistant/deep_research.py`): V = EPS × (8.5 + 2g) × 4.4 / Y, with g the yearly revenue growth over the available annual reports (about 3 years), capped at 0–15%, and Y the AAA-grade bond yield (`GRAHAM_BOND_YIELD_US` / `_ID`). Skipped for loss-making companies or when the financial-statement currency differs from the price currency. Least meaningful for banks and fast-growing tech.
- **Research notes (Dec 2026)**: BlackRock's systematic teams combine many signals into return forecasts and warn about overfitting; Berkshire values businesses from owner earnings (cash a business returns) with a margin of safety; the academic literature finds price direction hard to forecast but volatility forecastable. Kronos applies part of this: a shrunk centre, an EWMA-based calibrated range (not a full GARCH model), a Graham value with a margin of safety, and a DCF on approximate owner earnings (annual operating cash flow − capex − stock pay) with a 2/3 margin of safety. The DCF deducts all capex, because companies do not report how much is maintenance, and its values have not been tested against later returns. The Screener combines several signals, but its weights are hand-picked and showed no predictive power. Quantum computing is **not** used: banks' quantum finance work (option pricing, portfolio optimisation) is still at the prototype stage with no practical advantage yet.
- **Time Machine** (`assistant/timemachine.py`): a no-model odds check for a long plan. Gaps through the stop fill at the open; a day that touches both levels counts as the stop. The verdict uses the less favourable of the replays and the real history.
- **Sentiment log**: each day's headline sentiment per ticker is saved to the `news_sentiment` table, so whether sentiment predicts returns can be tested once enough days are collected.
- **Paper trading simulation**: “buy” at real price today, track P&L against future real prices (complements historical backtests).
- **Portfolio helpers**: correlation matrix + heatmap for the watchlist, basic multi-ticker analysis.
- **Watchlist annotations**: per-ticker free-text notes and entry zones (low/high buy range) on the Watchlist page (`assistant/watchlist_extras.py`).

### 9. Web & integrations
- Flask webapp with background job queue for long-running forecasts (so the browser can leave the chat page).
- Persistent sessions → stable per-user identity for watchlist / paper positions / conversation history.
- Discord & WhatsApp bots are pure adapters over `StockAssistant.handle_message()`.

---

### SQLite persistence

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

## Configuration

All settings are overridable via environment variables (see `.env.example`):

| Variable | Default | Purpose |
|----------|---------|---------|
| `KRONOS_MODEL_ID` | `NeoQuasar/Kronos-base` | Hugging Face model |
| `KRONOS_TOKENIZER_ID` | `NeoQuasar/Kronos-Tokenizer-base` | Matching tokenizer |
| `KRONOS_MAX_CONTEXT` | `512` | Context length |
| `DEFAULT_PRED_LEN` | `30` | Forecast horizon (days) |
| `MARKET_DATA_PROVIDER` | `yfinance` | Primary OHLCV source |
| `GEMINI_API_KEY` | — | Optional. Enables Gemini: (1) polish forecast explanations, (2) free-form chat when no rule-based intent matches |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Model id for the Gemini client |
| `KRONOS_DATABASE_PATH` | `assistant_data/kronos.db` | SQLite database path |
| `FINNHUB_API_KEY` / `NEWSAPI_API_KEY` | — | Optional news fallbacks |
| `TWELVEDATA_API_KEY` | — | Optional secondary market-data provider |
| `KRONOS_CONTEXT_DAYS` | `128` | Days of history the model sees (longer windows caused a pull toward the long-run average) |
| `FORECAST_SHRINK` | `0.2` | Share of Kronos's predicted move that is kept (0 = "no change", 1 = raw) |
| `FORECAST_NEWS_NUDGE` | `0` | Max share news sentiment may shift the forecast centre (off: not validated) |
| `FORECAST_ANALYST_NUDGE` | `0` | Pull of the centre toward the analyst target, at a 12-month pace (off: not validated) |
| `GRAHAM_BOND_YIELD_US` / `GRAHAM_BOND_YIELD_ID` | `5.0` / `6.8` | AAA bond yield (%) used in the Graham formula for US / IDX tickers |

---

## Running the web app

```bash
python webapp/app.py
# or with production-ish settings
WEBAPP_DEBUG=false WEBAPP_PORT=8080 python webapp/app.py
```

Main menu: **Home · Forecast · Stock · Watchlist · Chat**. Everything else (Screener, Backtest, Fundamentals, Compare peers, Invest plan, Day trade, Demo trading, News, Research) is under **More**. The footer links to the Privacy, Terms, Cookies and Refunds pages and to "Delete my data". See [FEATURES.md](FEATURES.md) for what each page does.

See `DEPLOYMENT.md` for Heroku / Docker / reverse-proxy notes and bot setup.

---

## Evaluation

Measured 19 December 2026 on live Yahoo Finance data, on a 12-thread CPU without a GPU.
**The software works and its calculations are correct, but no feature was shown to predict which way a price will go.**
Use Kronos to organise research and see a realistic price range, not as a source of buy signals.

### Does it predict anything?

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

### In bull, bear and sideways markets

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

### Does it work?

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

### Limits of this evaluation

- The stock lists are today's large companies (survivorship bias), so historical average returns look better than they were.
- Headline and chat labels were written by one labeller (Claude), before looking at the app's word lists. Another person may disagree on some.
- Breakout results cover only about three months, because free 5-minute data goes back 60 days.
- The range was measured without news or earnings widening.
- Not tested: Discord and WhatsApp bots, the 8-path forecast, CSV upload, the Demo trade "Find ideas" button, GPU speed and many users at once.
- The evaluation scripts are not in this repository. Use **Backtest** or `run_backtest.py` to repeat the forecast check on any ticker.

---

## Testing

```bash
pytest tests/ -q
```

---

## Known limitations

- Kronos reads prices and volume only. News, order books and fundamental surprises are **not** in the numerical forecast; they appear as context and in the range width.
- On CPU it is slow: about 45 seconds for a forecast and 7 minutes for a 5-window backtest on a 12-thread CPU, and several times longer on slower machines. A CUDA GPU is much faster.
- No portfolio optimization or risk-factor neutralization — forecasts are raw signals.
- The Screener score has no measured ability to predict returns (see *Screener pipeline*). IDX stocks, and the optional Kronos re-rank, were not part of that test.
- Free-tier data providers (yfinance, free news APIs) have rate limits and occasional gaps.
- LLM explanations (when enabled) are polishing only; the underlying facts remain rule-based.

---

## Attribution

Kronos model: [Shi et al., 2025 — “Kronos: A Foundation Model for the Language of Financial Markets”](https://arxiv.org/abs/2508.02739)

```bibtex
@misc{shi2025kronos,
  title={Kronos: A Foundation Model for the Language of Financial Markets},
  author={Yu Shi and Zongliang Fu and Shuo Chen and Bohan Zhao and Wei Xu and Changshui Zhang and Jian Li},
  year={2025},
  eprint={2508.02739},
  archivePrefix={arXiv},
  primaryClass={q-fin.ST},
  url={https://arxiv.org/abs/2508.02739},
}
```

Day-trade tools and the Time Machine method are adapted from [day-trader-skill](https://github.com/jakeschincariol/day-trader-skill) by Jake Schincariol (MIT License).

Licensed under the MIT License (see `LICENSE`).
