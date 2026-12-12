"""
Wraps assistant.forecaster.run_forecast so Kronos can be plugged into
WalkForwardValidator.run() as a `predict_fn(train_df, horizon) -> np.array`,
exactly like every benchmark function in backtesting/benchmarks.py.
"""
import numpy as np
import torch

from assistant.forecaster import run_forecast


def make_kronos_predict_fn(lookback=None, T=None, top_p=0.9, n_runs=1,
                            sample_count=None, anchor_to_last_close=True):
    """
    Returns a predict_fn closure with fixed Kronos hyperparameters -- used
    directly by hyperparam_search.py to evaluate different settings.

    sample_count: Kronos's own internal per-call sample averaging (reduces
                  single-sample noise -- see assistant.forecaster.run_forecast).
    anchor_to_last_close: continuity correction that removes the level-jump
                  between the last real price and the first forecasted step
                  (on by default; see assistant.forecaster._anchor_to_last_close).
    """
    def predict_fn(train_df, horizon):
        # Kronos samples randomly; seed per window so the same backtest gives the same numbers.
        torch.manual_seed(len(train_df))
        fc = run_forecast(
            train_df, pred_len=horizon, n_runs=n_runs,
            lookback=lookback, T=T, top_p=top_p,
            sample_count=sample_count, anchor_to_last_close=anchor_to_last_close,
        )
        low, high = fc.get("low_df"), fc.get("high_df")
        # Read by WalkForwardValidator to score how often the shown range contains the price.
        predict_fn.last_band = (None if low is None or high is None
                                else (low["close"].values, high["close"].values))
        return fc["pred_df"]["close"].values

    predict_fn.name = "Kronos"
    predict_fn.params = {"lookback": lookback, "T": T, "top_p": top_p, "n_runs": n_runs,
                          "sample_count": sample_count, "anchor_to_last_close": anchor_to_last_close}
    return predict_fn
