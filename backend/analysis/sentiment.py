"""FinBERT sentiment scoring pipeline.

The model is lazy-loaded on first use to avoid importing torch at startup.
Texts are always stored alongside scores for full traceability.
"""

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from core.config import settings

if TYPE_CHECKING:
    from transformers import Pipeline

logger = logging.getLogger(__name__)

_pipeline: "Pipeline | None" = None

# FinBERT label → numeric score mapping
_LABEL_TO_SCORE: dict[str, float] = {
    "positive": 1.0,
    "negative": -1.0,
    "neutral": 0.0,
}


@dataclass
class SentimentResult:
    """Scored sentiment for a single piece of text."""

    text: str
    label: str    # positive | negative | neutral
    score: float  # [-1.0, 1.0]; sign matches label, magnitude is model confidence


def _get_pipeline() -> "Pipeline":
    """Lazy-load the FinBERT pipeline (downloads model on first call)."""
    global _pipeline
    if _pipeline is None:
        from transformers import pipeline  # heavy import — deferred intentionally

        logger.info("Loading FinBERT model: %s", settings.finbert_model)
        _pipeline = pipeline(
            "text-classification",
            model=settings.finbert_model,
            top_k=1,
        )
        logger.info("FinBERT model loaded.")
    return _pipeline


def score_texts(texts: list[str]) -> list[SentimentResult]:
    """Score a batch of texts with FinBERT.

    Args:
        texts: Raw text strings (headlines, posts, etc.). Empty strings are
               returned as neutral with score 0.0 without hitting the model.

    Returns:
        List of SentimentResult in the same order as the input.
    """
    if not texts:
        return []

    pipe = _get_pipeline()
    results: list[SentimentResult] = []

    # Process in configured batch sizes
    batch_size = settings.finbert_batch_size
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        # Truncate to model max length to avoid runtime errors on long texts
        outputs = pipe(batch, truncation=True, max_length=512)
        for text, output in zip(batch, outputs):
            top = output[0] if isinstance(output, list) else output
            label: str = top["label"].lower()
            confidence: float = float(top["score"])
            # Scale confidence by sign so score lives in [-1.0, 1.0]
            numeric_score = _LABEL_TO_SCORE.get(label, 0.0) * confidence
            results.append(SentimentResult(text=text, label=label, score=numeric_score))

    logger.debug("Scored %d text(s) with FinBERT.", len(results))
    return results


def aggregate_scores(results: list[SentimentResult]) -> float:
    """Return the mean sentiment score across a list of results.

    Args:
        results: Non-empty list of SentimentResult.

    Returns:
        Mean score in [-1.0, 1.0], or 0.0 if results is empty.
    """
    if not results:
        return 0.0
    return sum(r.score for r in results) / len(results)
