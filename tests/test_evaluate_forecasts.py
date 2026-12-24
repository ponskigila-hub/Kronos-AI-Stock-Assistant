import pandas as pd

from evaluate_forecasts import score


def test_score_measures_miss_direction_and_range():
    row = {"start": "2024-02-01", "last": 100.0, "forecast": 102.0, "low": 95.0, "high": 105.0}
    result = score(pd.DataFrame([{**row, "actual": 104.0}, {**row, "actual": 90.0}]))
    assert result["kronos"].tolist() == [2.0, 12.0]
    assert result["no_change"].tolist() == [4.0, 10.0]
    assert result["direction"].tolist() == [100.0, 0.0]
    assert result["in_range"].tolist() == [100.0, 0.0]
    assert result["year"].tolist() == ["2024", "2024"]
