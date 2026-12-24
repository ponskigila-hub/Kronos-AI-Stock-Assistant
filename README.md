# Kronos AI Stock Assistant

<p align="center">
  <img src="docs/demo.webp" width="900"
       alt="Kronos demo: type NVDA on the home page, open its Stock page with chart, stats and next steps, then run a Kronos forecast that shows a high, centre and low price range">
</p>

<p align="center"><em>Type a ticker → read the Stock page → run a forecast. Full tour in <a href="FEATURES.md">FEATURES.md</a>.</em></p>

Conversational AI stock analysis and forecasting app built on top of **Kronos** — a foundation transformer model for financial time series (OHLCV).

The core forecasting engine is the open-source Kronos model. This project wraps it with automatic market data, technical indicators, news sentiment, fundamentals, a stock screener, walk-forward backtesting, paper-trading simulation, relative valuation, interactive charts, and a full web UI + optional Discord/WhatsApp bots.

> **Disclaimer**: This is a research / educational tool. Forecasts are not financial advice. Past performance and model predictions do not guarantee future results.

## How accurate is it?

**In short: trust the range, not the line.** The real price usually ended inside the range Kronos drew.
The centre line did not beat simply assuming the price stays the same, so do not use it to decide whether to buy or sell.

**How we tested:** we went back to 10 past dates (each February and August, 2022–2026), showed Kronos only the prices up to that day,
and let it forecast the next 30 trading days for 8 stocks. Then we compared all 80 forecasts with what really happened.

**How to read the charts:** black is the real price, blue is Kronos. The black line should stay inside the light blue area.

<p align="center">
  <img src="docs/evaluation-latest.png" width="900"
       alt="Close-up of the latest test for eight stocks: the real price, the Kronos centre line and the Kronos range over 30 trading days">
</p>

The same comparison for every test date since 2022:

<p align="center">
  <img src="docs/evaluation-prices.png" width="900"
       alt="Real prices of eight stocks from 2022 to 2026 with ten Kronos forecasts and ranges drawn over each">
</p>

### By forecast length

<p align="center">
  <img src="docs/evaluation-days.png" width="900"
       alt="Average miss at 5, 10, 20 and 30 days: Kronos 3.9, 4.3, 5.6 and 7.5 percent, no change 4.0, 4.3, 5.2 and 7.1 percent. Real price inside the range: 69, 84, 85 and 76 percent">
</p>

- **Average miss** is how far the forecast was from the real price. A 5% miss on a $100 stock is $5.
- **"Price stays the same"** is the simplest possible guess. A useful centre line has to beat it.
- **Inside the range** should be about 80%. At 5 days it was 69%, so treat the range as too narrow for the first week.

**Skill or luck?** We also shuffled the dates of Kronos's up and down calls 5,000 times. The shuffled calls did at least as well
22%, 11%, 63% and 25% of the time (5, 10, 20 and 30 days ahead). Real timing skill would score under 5%, so this test found none.

### By stock and by year

All at 20 trading days ahead (about one month). For direction, 50% is a coin flip.

| Stock | Kronos missed by | "Stays the same" missed by | Direction right | Real price in range |
|---|---|---|---|---|
| AAPL | 3.9% | 3.9% | 60% | 80% |
| NVDA | 11.1% | 8.6% | 20% | 90% |
| TSLA | 9.0% | 11.8% | 70% | 90% |
| JPM | 4.7% | 3.6% | 20% | 90% |
| KO | 4.7% | 4.2% | 50% | 70% |
| XOM | 3.4% | 2.7% | 50% | 90% |
| WMT | 4.8% | 4.0% | 30% | 80% |
| SPY (US market) | 2.8% | 2.8% | 50% | 90% |
| **All 80 forecasts** | **5.6%** | **5.2%** | **44%** | **85%** |

| Year | Kronos missed by | "Stays the same" missed by | Direction right | Real price in range |
|---|---|---|---|---|
| 2022 | 4.3% | 3.7% | 31% | 94% |
| 2023 | 5.3% | 5.2% | 69% | 94% |
| 2024 | 7.1% | 6.6% | 31% | 69% |
| 2025 | 5.8% | 5.6% | 56% | 81% |
| 2026 | 5.4% | 4.9% | 31% | 88% |

Each stock has only 10 forecasts and each year 16, so read those rows as examples, not as proof that Kronos is better on one stock.

Repeat the test with `python evaluate_forecasts.py run`, then `python evaluate_forecasts.py report`. Prices are fetched when needed and not saved as a dataset.
The tests of the other features, bull and bear markets, and the limits are in [docs/EVALUATION.md](docs/EVALUATION.md).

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
| **Backtesting** | Walk-forward validation, baselines (naive, drift, MA, linear, ARIMA), metrics, regime analysis, a **skill-or-luck test** with likely range and break-even cost; **Diebold–Mariano** pairwise significance (`backtesting/significance.py`) |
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
├── evaluate_forecasts.py   # Makes the accuracy tables and charts in this README
├── docs/                   # How it works, evaluation details, images
├── requirements.txt
├── .env.example
├── FEATURES.md             # What every page does
├── COMPLIANCE.md           # Privacy and legal notes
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

Details: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

- **Business logic lives only in `assistant/`**. Web, Discord, WhatsApp, and CLI are thin adapters.
- **Model loading is a process-wide singleton** (`assistant/model_loader.py`) so weights are loaded once.
- **Forecast cache** avoids re-running Kronos for identical (ticker, history, params) requests within a TTL.
- **Screener** is fully isolatable: one bad ticker never aborts the whole screen.

---

## Configuration

All settings are overridable via environment variables (see `.env.example`):

| Variable | Default | Purpose |
|----------|---------|---------|
| `KRONOS_MODEL_ID` | `NeoQuasar/Kronos-base` | Hugging Face model |
| `KRONOS_TOKENIZER_ID` | `NeoQuasar/Kronos-Tokenizer-base` | Matching tokenizer |
| `KRONOS_MAX_CONTEXT` | `512` | Context length |
| `DEFAULT_PRED_LEN` | `14` | Forecast horizon (days) |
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

## Testing

```bash
pytest tests/ -q
```

---

## Known limitations

- Kronos reads prices and volume only. News, order books and fundamental surprises are **not** in the numerical forecast; they appear as context and in the range width.
- On CPU it is slow: about 45 seconds for a forecast and 7 minutes for a 5-window backtest on a 12-thread CPU, and several times longer on slower machines. A CUDA GPU is much faster.
- No portfolio optimization or risk-factor neutralization — forecasts are raw signals.
- The Screener score has no measured ability to predict returns (see [evaluation details](docs/EVALUATION.md)). IDX stocks, and the optional Kronos re-rank, were not part of that test.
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
