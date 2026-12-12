import numpy as np
import pandas as pd

from assistant.context_signal import widen_forecast_bands


def test_widening_never_changes_central_forecast_path():
    forecast = {
        "pred_df": pd.DataFrame({"close": [100.0, 110.0]}),
        "low_df": pd.DataFrame({"close": [90.0, 95.0]}),
        "high_df": pd.DataFrame({"close": [110.0, 125.0]}),
        "band_source": "analytical_vol",
    }
    widened = widen_forecast_bands(forecast, 1.3)
    np.testing.assert_allclose(widened["pred_df"]["close"], [100.0, 110.0])
    np.testing.assert_allclose(widened["low_df"]["close"], [87.0, 90.5])
    np.testing.assert_allclose(widened["high_df"]["close"], [113.0, 129.5])


def test_analyst_nudge_paces_12_month_target_not_full_jump():
    from assistant.context_signal import apply_analyst_nudge

    forecast = {"pred_df": pd.DataFrame({"close": [100.0] * 14})}
    out, applied = apply_analyst_nudge(forecast, {"target_mean": 125.2, "current_price": 100.0}, alpha=0.1)
    assert applied
    # 14 of ~252 trading days toward +25.2 -> +1.4, weighted by alpha=0.1 -> +0.14
    np.testing.assert_allclose(out["pred_df"]["close"].iloc[-1], 100.14)
