"""The current-season guard is bypassed only by an explicit backtest flag."""
import pytest

from openfooty.prediction_request import PredictionRequestError, validate_request

HISTORICAL_REQUEST = {
    "request_id": "hist:740745:2025-12-06",
    "competition_id": "eng-pl",
    "season_id": "eng-pl:2025-26",
    "home_team": "Aston Villa",
    "away_team": "Arsenal",
    "kickoff_date": "2025-12-06",
}


def test_historical_request_requires_the_explicit_flag():
    with pytest.raises(PredictionRequestError):
        validate_request(HISTORICAL_REQUEST)

    normalized = validate_request(HISTORICAL_REQUEST, enforce_current_season=False)
    assert normalized["season_id"] == "eng-pl:2025-26"
