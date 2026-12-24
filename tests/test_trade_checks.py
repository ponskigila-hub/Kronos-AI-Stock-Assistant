import numpy as np
import pandas as pd
import pytest

from backtesting import portfolio_metrics, significance
from backtesting.runner import _trade_check_lines
from backtesting.trading_simulator import TradingSimulator


def _forecasts(predicted, actual):
    dates = pd.date_range("2020-01-01", periods=len(actual), freq="30D")
    return pd.DataFrame({"split_date": dates, "date": dates + pd.Timedelta(days=30), "prev_actual": 100.0,
                         "entry_price": 100.0, "predicted": predicted, "actual": actual})


def test_first_trade_counts_in_drawdown_and_sharpe():
    _, equity = TradingSimulator(transaction_cost=0).run(_forecasts(110.0, [50.0, 101.0, 102.0]))
    assert portfolio_metrics.max_drawdown(equity) == pytest.approx(-0.5)
    assert portfolio_metrics.sharpe_ratio(equity) < 0
    assert portfolio_metrics.total_return(equity) == pytest.approx(0.5 * 1.01 * 1.02 - 1)


def test_random_timing_finds_real_skill():
    returns = np.random.default_rng(1).normal(0, 0.05, 60)
    assert significance.random_timing_test(np.sign(returns), returns)["p_value"] < 0.001


def test_random_timing_rarely_flags_noise():
    rng = np.random.default_rng(2)
    flagged = [significance.random_timing_test(rng.choice([-1, 1], 40), rng.normal(0.02, 0.05, 40), 200)["p_value"] < 0.05
               for _ in range(400)]
    assert 0.02 < np.mean(flagged) < 0.09


def test_random_timing_gives_no_verdict_without_enough_to_test():
    assert np.isnan(significance.random_timing_test([1, -1], [0.1, 0.1])["p_value"])
    assert np.isnan(significance.random_timing_test(np.ones(30), np.ones(30))["p_value"])


def test_trade_checks_costs_sides_and_text():
    simulator = TradingSimulator(transaction_cost=0.0005)
    forecasts = _forecasts([110.0, 90.0] * 15, [104.0, 98.0] * 15)
    trades, equity = simulator.run(forecasts)
    checks = significance.trade_checks(forecasts, trades, simulator)
    assert checks["breakeven_cost_pct"] == pytest.approx(1.5)  # buys gain 4%, sells gain 2%, half of the 3% average
    assert (checks["long_trades"], checks["short_trades"]) == (15, 15)
    assert checks["long_average_pct"] == pytest.approx(3.9)
    assert checks["likely_return_low_pct"] < portfolio_metrics.total_return(equity) * 100 < checks["likely_return_high_pct"]
    text = "\n".join(_trade_check_lines({**checks, "num_trades": len(trades)}))
    assert "a sign of timing skill" in text and "15 buys averaged +3.9%" in text


def test_trade_checks_when_nothing_was_traded():
    simulator = TradingSimulator(threshold=0.5)
    forecasts = _forecasts(101.0, [100.0] * 30)
    trades, _ = simulator.run(forecasts)
    checks = significance.trade_checks(forecasts, trades, simulator)
    assert len(_trade_check_lines({**checks, "num_trades": 0})) == 2
