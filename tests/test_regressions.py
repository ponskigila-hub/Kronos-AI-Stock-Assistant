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
    assert width > 0.15  # 2 * 1.28 * ~2% * sqrt(14) ≈ 19%; the raw run spread was < 1%


def test_media_url_works_outside_a_request(tmp_path, monkeypatch):
    from webapp import app as webapp_app
    monkeypatch.setitem(webapp_app.SERVABLE_ROOTS, "tmp", str(tmp_path))
    assert webapp_app._to_url(str(tmp_path / "chart.png")) == "/media/tmp/chart.png"
