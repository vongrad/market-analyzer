"""Tests for analysis.sentiment — FinBERT pipeline is mocked throughout."""

import pytest

from analysis.sentiment import SentimentResult, aggregate_scores, score_texts


@pytest.fixture(autouse=True)
def mock_pipeline(mocker):
    """Replace _get_pipeline so no model is downloaded during tests."""
    fake_output = [[{"label": "positive", "score": 0.9}]]

    mock = mocker.MagicMock(return_value=fake_output)
    mocker.patch("analysis.sentiment._get_pipeline", return_value=mock)
    return mock


class TestScoreTexts:
    def test_returns_results_for_each_text(self):
        results = score_texts(["Markets rally on Fed pivot hopes."])
        assert len(results) == 1

    def test_result_is_typed_dataclass(self):
        results = score_texts(["Good news for investors."])
        assert isinstance(results[0], SentimentResult)

    def test_score_range(self):
        results = score_texts(["Stocks surge amid positive earnings."])
        assert -1.0 <= results[0].score <= 1.0

    def test_empty_input_returns_empty_list(self):
        assert score_texts([]) == []

    def test_label_is_lowercase(self):
        results = score_texts(["Economy grows."])
        assert results[0].label in {"positive", "negative", "neutral"}

    def test_text_preserved_in_result(self):
        text = "Unique headline for traceability."
        results = score_texts([text])
        assert results[0].text == text


class TestAggregateScores:
    def test_mean_of_single_result(self):
        r = SentimentResult(text="x", label="positive", score=0.8)
        assert aggregate_scores([r]) == pytest.approx(0.8)

    def test_mean_of_mixed_results(self):
        results = [
            SentimentResult(text="a", label="positive", score=0.6),
            SentimentResult(text="b", label="negative", score=-0.4),
        ]
        assert aggregate_scores(results) == pytest.approx(0.1)

    def test_empty_returns_zero(self):
        assert aggregate_scores([]) == 0.0
