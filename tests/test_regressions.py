"""Regressions found by the end-to-end feature test (December 2026)."""
import threading

from assistant import ticker_utils
from assistant.daytrade import service


def test_ratio_terms_are_not_tickers(monkeypatch):
    monkeypatch.setattr(ticker_utils, "validate_ticker", lambda s, use_cache=True: (True, s.upper()))
    assert ticker_utils.extract_tickers("what is a P/E ratio?") == []
    assert ticker_utils.extract_tickers("compare EV/EBITDA for AAPL") == ["AAPL"]


def test_exit_plan_runs_with_explicit_opening_range():
    plan = service.plan_exit("TEST", 100.0, stop_rule="or_low", or_high=101.0, or_low=98.0, target_param=2.0)
    assert float(plan["stop"]) < 100.0 < float(plan["target"])


def test_inference_is_serialized(monkeypatch):
    import numpy as np
    import pandas as pd
    from assistant import forecaster

    active, peak = [0], [0]
    gate = threading.Lock()

    class FakePredictor:
        max_context = 512

        def predict(self, df, x_timestamp, y_timestamp, pred_len, **kw):
            with gate:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            threading.Event().wait(0.05)
            with gate:
                active[0] -= 1
            last = df.iloc[-1]
            return pd.DataFrame([last.values] * pred_len, columns=df.columns)

    monkeypatch.setattr(forecaster, "get_predictor", lambda: FakePredictor())
    monkeypatch.setattr(forecaster.forecast_cache, "get", lambda k: None)
    monkeypatch.setattr(forecaster.forecast_cache, "put", lambda *a, **k: None, raising=False)
    n = 120
    hist = pd.DataFrame({
        "timestamps": pd.bdate_range("2026-01-01", periods=n),
        "open": np.linspace(100, 110, n), "high": np.linspace(101, 111, n),
        "low": np.linspace(99, 109, n), "close": np.linspace(100, 110, n),
        "volume": np.full(n, 1e6), "amount": np.full(n, 1e8),
    })
    threads = [threading.Thread(target=forecaster.run_forecast, args=(hist,), kwargs={"pred_len": 3, "n_runs": 1})
               for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert peak[0] == 1


def test_definition_question_goes_to_general_chat(monkeypatch):
    from assistant import nlp
    monkeypatch.setattr(ticker_utils, "validate_ticker", lambda s, use_cache=True: (True, s.upper()))
    assert nlp.parse_intent("what is a P/E ratio?")["intent"] == "unknown"
    assert nlp.parse_intent("fundamentals AAPL")["intent"] == "fundamentals"


def test_multi_run_band_is_at_least_historical_volatility(monkeypatch):
    import numpy as np
    import pandas as pd
    from assistant import forecaster

    class TightPredictor:  # three near-identical averaged paths, like real sample_count averaging
        max_context = 512
        calls = 0

        def predict(self, df, x_timestamp, y_timestamp, pred_len, **kw):
            TightPredictor.calls += 1
            last = df.iloc[-1].values.astype(float) * (1 + 0.0001 * TightPredictor.calls)
            return pd.DataFrame([last] * pred_len, columns=df.columns)

    monkeypatch.setattr(forecaster, "get_predictor", lambda: TightPredictor())
    monkeypatch.setattr(forecaster.forecast_cache, "get", lambda k: None)
    rng = np.random.default_rng(0)
    n = 200
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))  # ~2% daily vol
    hist = pd.DataFrame({
        "timestamps": pd.bdate_range("2026-01-01", periods=n),
        "open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
        "volume": np.full(n, 1e6), "amount": np.full(n, 1e8),
    })
    fc = forecaster.run_forecast(hist, pred_len=14, n_runs=3)
    width = (fc["high_df"]["close"].iloc[-1] - fc["low_df"]["close"].iloc[-1]) / close[-1]
    middle = (fc["high_df"]["close"] + fc["low_df"]["close"]) / 2
    assert np.allclose(middle, close[-1])  # centred on the last price, not on the model path
    assert width > 0.15  # 2 * 1.28 * ~2% * sqrt(14) ≈ 19%; the raw run spread was < 1%


def test_media_url_works_outside_a_request(tmp_path, monkeypatch):
    from webapp import app as webapp_app
    monkeypatch.setitem(webapp_app.SERVABLE_ROOTS, "tmp", str(tmp_path))
    assert webapp_app._to_url(str(tmp_path / "chart.png")) == "/media/tmp/chart.png"


def test_walk_forward_scores_band_coverage():
    import numpy as np
    import pandas as pd
    from backtesting import metrics
    from backtesting.walk_forward import WalkForwardValidator

    n = 80
    df = pd.DataFrame({"timestamps": pd.bdate_range("2026-01-01", periods=n),
                       "open": np.arange(n, dtype=float) + 100, "close": np.arange(n, dtype=float) + 100})

    def predict_fn(train_df, h):
        last = float(train_df["close"].iloc[-1])
        path = np.full(h, last)
        predict_fn.last_band = (path - 1000, path + 0.5)  # misses the steady uptrend from above
        return path

    res = WalkForwardValidator(min_train_size=40, step_size=10, horizons=(5,)).run(df, predict_fn, verbose=False)[5]
    assert {"pred_low", "pred_high"} <= set(res.columns)
    assert metrics.compute_all_metrics(res)["band_coverage"] == 0.0


def test_news_sentiment_is_logged_once_per_day(tmp_path, monkeypatch):
    import sqlite3
    from assistant import db
    monkeypatch.setattr(db, "DATABASE_PATH", str(tmp_path / "t.db"))
    db.record_news_sentiment("aapl", 0.2, ["Apple beats estimates"])
    db.record_news_sentiment("AAPL", -0.1, ["Apple misses", "Apple cuts guidance"])
    rows = sqlite3.connect(str(tmp_path / "t.db")).execute(
        "SELECT ticker, avg_score, n_items FROM news_sentiment").fetchall()
    assert rows == [("AAPL", -0.1, 2)]


def test_graham_value_formula_and_guards():
    from assistant.deep_research import graham_value
    info = {"trailingEps": 5.0, "bookValue": 20.0, "earningsGrowth": 1.11,
            "currentPrice": 100.0, "currency": "USD", "financialCurrency": "USD"}
    growth = lambda **revenue: graham_value("X", info=info, annual={"revenue": revenue})
    g = growth(y2024=100.0, y2025=130.0)
    # growth capped at 15%: 5 * (8.5 + 30) * 4.4 / 5.0 = 169.4 ; sqrt(22.5*5*20) = 47.43
    assert g["formula_value"] == 169.4 and g["graham_number"] == 47.43
    assert g["assumptions"]["growth_pct"] == 15.0
    # multi-year revenue growth, not the 111% quarter; shrinking -> 0%, no history -> 5%
    assert growth(y2023=100.0, y2024=90.0, y2025=121.0)["assumptions"]["growth_pct"] == 10.0
    assert growth(y2024=100.0, y2025=80.0)["assumptions"]["growth_pct"] == 0.0
    assert growth()["assumptions"]["growth_pct"] == 5.0
    assert not graham_value("X", info={"trailingEps": -1.0})["available"]
    assert not graham_value("X", info={"trailingEps": 2.0, "currency": "USD", "financialCurrency": "TWD"})["available"]


def test_forecast_uses_short_context_and_shrinks_the_move(monkeypatch):
    """Bias fix: Kronos sees KRONOS_CONTEXT_DAYS, and only FORECAST_SHRINK of its move is kept."""
    import numpy as np
    import pandas as pd
    from assistant import forecaster

    seen = {}

    class JumpPredictor:  # predicts +10% flat, so the kept move is easy to read
        max_context = 512

        def predict(self, df, x_timestamp, y_timestamp, pred_len, **kw):
            seen["rows"] = len(df)
            return pd.DataFrame([df.iloc[-1].values.astype(float) * 1.10] * pred_len, columns=df.columns)

    monkeypatch.setattr(forecaster, "get_predictor", lambda: JumpPredictor())
    monkeypatch.setattr(forecaster.forecast_cache, "get", lambda k: None)
    monkeypatch.setattr(forecaster, "FORECAST_SHRINK", 0.2)
    monkeypatch.setattr(forecaster, "FORECAST_DRIFT_BLEND", 0.0)
    monkeypatch.setattr(forecaster, "KRONOS_CONTEXT_DAYS", 128)
    n = 400
    close = np.full(n, 100.0)
    hist = pd.DataFrame({
        "timestamps": pd.bdate_range("2025-01-01", periods=n),
        "open": close, "high": close, "low": close, "close": close,
        "volume": np.full(n, 1e6), "amount": np.full(n, 1e8),
    })
    fc = forecaster.run_forecast(hist, pred_len=5, n_runs=1, anchor_to_last_close=False)
    assert seen["rows"] == 128
    assert abs(fc["pred_df"]["close"].iloc[-1] - 102.0) < 1e-6  # 20% of the +10% move


def test_band_tracks_volatility_and_stays_calibrated():
    """Range width: EWMA/long-run blend + conformal factor (see forecaster._band_half)."""
    import numpy as np
    from assistant import forecaster

    rng = np.random.default_rng(1)
    calm = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 400)))
    half = forecaster._band_half(calm, calm[-1], 14)
    assert abs(half[-1] / (calm[-1] * 1.2816 * 0.01 * np.sqrt(14)) - 1) < 0.35  # ~1% vol -> ~P10/P90 of 1%
    assert np.all(np.diff(half) > 0)  # widens with horizon

    shock = np.concatenate([calm, calm[-1] * np.exp(np.cumsum(rng.normal(0, 0.04, 15)))])
    assert forecaster._band_half(shock, shock[-1], 14)[-1] / shock[-1] > 1.5 * half[-1] / calm[-1]  # reacts to a vol spike


def test_screener_labels_describe_the_chart_and_old_history_is_relabelled(monkeypatch):
    """The score does not predict returns, so no label may read like a buy recommendation."""
    from assistant.screener import history, scoring
    assert [scoring.classify_signal(s, 50) for s in (85, 70, 50, 30)] == \
        ["Strong chart", "Good chart", "Neutral", "Weak chart"]
    assert scoring.classify_signal(85, 10) == "High Risk"
    old = {"u": [{"id": "1", "tickers": [{"ticker": "AAPL", "signal": "Strong Candidate"},
                                         {"ticker": "KO", "signal": "High Risk"}]}]}
    monkeypatch.setattr(history.storage, "load_json", lambda p: old)
    assert [t["signal"] for t in history.get_history("u")[0]["tickers"]] == ["Strong chart", "High Risk"]


def test_dcf_inputs():
    """DCF: no double-counted debt, owner earnings, multi-year growth, currency and bank guards."""
    from assistant.deep_research import simple_dcf
    info = {"sharesOutstanding": 100.0, "currentPrice": 10.0, "beta": 1.2, "earningsGrowth": 1.11,
            "currency": "USD", "financialCurrency": "USD", "sector": "Energy"}
    annual = {"fcf": {"2024-12-31": 50.0, "2025-12-31": 120.0}, "sbc": {"2025-12-31": 20.0},
              "revenue": {"2023-12-31": 100.0, "2024-12-31": 90.0, "2025-12-31": 121.0}}
    d = simple_dcf("X", info=info, annual=annual)
    assert d["assumptions"]["owner_earnings"] == 100.0  # latest year, minus stock pay
    assert d["assumptions"]["growth_rate"] == 0.1       # two-year CAGR, not the 111% last-quarter jump
    assert d["assumptions"]["discount_rate"] == 0.1
    # g == r == 10%: five payments of 1.00 plus 1.00 * 1.025 / (0.10 - 0.025)
    assert abs(d["per_share"]["base"] - (5 + 1.025 / 0.075)) < 0.01
    assert d["per_share"]["low"] < d["per_share"]["base"] < d["per_share"]["high"]
    assert abs(d["margin_of_safety_price"] - d["per_share"]["base"] * 2 / 3) < 0.01
    # cash flow is after interest, so debt must not change the value again
    indebted = simple_dcf("X", info={**info, "totalDebt": 5000.0}, annual=annual)
    assert indebted["per_share"] == d["per_share"]
    assert "Caution" in indebted["notes"][0] and "Caution" not in d["notes"][0]
    idx = simple_dcf("X.JK", info={**info, "beta": 0.02}, annual=annual)  # rupiah bond yield, floored
    assert abs(idx["assumptions"]["discount_rate"] - 0.088) < 1e-9
    for bad in ({"financialCurrency": "TWD"}, {"sector": "Financial Services"}):
        assert not simple_dcf("X", info={**info, **bad}, annual=annual)["available"]
    assert not simple_dcf("X", info=info, annual={"fcf": {}, "sbc": {}, "revenue": {}})["available"]


def test_valuation_result_page_renders(monkeypatch):
    """m.values in Jinja is dict.values, so every finished valuation returned a 500 page."""
    from webapp import app as webapp
    result = {"ticker": "AAA", "peer_tickers": ["BBB"], "warnings": [], "edges": [], "threats": [],
              "table": [{"key": "pe", "label": "P/E", "values": {"AAA": 12.34, "BBB": None}}],
              "relative_valuation": None}
    monkeypatch.setattr(webapp._valuation_jobs, "get_result", lambda job_id: result)
    page = webapp.app.test_client().get("/valuation/result/x")
    assert page.status_code == 200 and "12.3" in page.get_data(as_text=True)


def test_chat_does_not_read_ordinary_words_as_tickers(monkeypatch):
    from assistant import ticker_utils
    monkeypatch.setattr(ticker_utils, "validate_ticker", lambda s, use_cache=True: (True, s.upper()))
    extract = ticker_utils.extract_tickers
    assert "^DJI" not in extract("why is it going down")
    assert extract("which is better, NVDA or CSCO?") == ["NVDA", "CSCO"]
    assert extract("what's the latest news for AMZN") == ["AMZN"]
    assert extract("forecast csco") == ["CSCO"]


def test_news_falls_back_to_yahoo_search(monkeypatch):
    import yfinance as yf
    from assistant import news

    class Down:
        def __init__(self, ticker): pass
        @property
        def news(self): raise RuntimeError("Yahoo news feed is down")

    class Search:
        def __init__(self, *a, **k):
            self.news = [{"title": "Tagged", "relatedTickers": ["KO"]}, {"title": "Unrelated", "relatedTickers": ["PEP"]}]
    monkeypatch.setattr(yf, "Ticker", Down)
    monkeypatch.setattr(yf, "Search", Search)
    assert [i["title"] for i in news._from_yfinance("KO")] == ["Tagged"]


def test_position_size_never_exceeds_the_account():
    tight = service.suggest_size(10000, 1, entry=100, stop=99.7)  # uncapped: 333 shares, $33,300
    assert tight["shares"] == 100 and tight["risk_dollars"] == 30.0
    assert service.suggest_size(10000, 1, entry=100, stop=98)["shares"] == 50


def test_chat_understands_indonesian(monkeypatch):
    from assistant import nlp
    monkeypatch.setattr(ticker_utils, "validate_ticker", lambda s, use_cache=True: (True, s.upper()))
    for text, intent, tickers in [
        ("prediksi harga bbca minggu depan", "forecast", ["BBCA.JK"]),
        ("berita terbaru tentang NVDA", "news", ["NVDA"]),
        ("hapus KO dari watchlist", "watchlist_remove", ["KO"]),
        ("apakah AAPL layak dibeli", "opinion", ["AAPL"]),
        ("halo", "greeting", []),
        ("forecast HALO", "forecast", ["HALO"]),
        ("forecast DAN", "forecast", ["DAN"]),  # Dana Inc: a capitalised Indonesian word is still a symbol
        ("forecast BTC", "forecast", ["BTC-USD"]),
        ("forecast BTC-USD", "forecast", ["BTC-USD"]),
    ]:
        got = nlp.parse_intent(text)
        assert (got["intent"], got["tickers"]) == (intent, tickers), text


def test_market_status_flags_a_falling_jumpy_market():
    import numpy as np
    import pandas as pd
    from assistant.market_status import MARKETS, describe

    n = 1400
    ups = np.where(np.arange(n) % 2, 0.006, -0.005)      # calm, slowly rising
    crash = ups.copy()
    crash[-30:] = np.where(np.arange(30) % 2, 0.03, -0.05)  # 30 wild days, falling
    for returns, state, risk in ((ups, "bull", "low"), (crash, "bear", "high")):
        df = pd.DataFrame({"timestamps": pd.bdate_range("2020-01-01", periods=n), "close": 100 * np.exp(returns.cumsum())})
        got = describe(df, MARKETS["US"])
        assert (got["state"], got["risk"]) == (state, risk)
