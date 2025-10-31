"""News sentiment utilities integrating Perplexity."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Iterable, List, Sequence

import requests

from .config import PerplexityConfig

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class Headline:
    """Normalised representation of a news item."""

    title: str
    url: str | None = None
    source: str | None = None
    category: str | None = None


@dataclass(slots=True)
class SentimentResult:
    """Structured response from Perplexity containing sentiment metadata."""

    sentiment: float
    risk_keywords: List[str]
    summary: str
    confidence: float


class PerplexityNewsClient:
    """Query Perplexity's API for structured sentiment analysis."""

    def __init__(self, config: PerplexityConfig) -> None:
        self._config = config

    def build_prompt(self, headlines: Sequence[Headline]) -> str:
        """Generate the prompt used to query Perplexity."""

        lines = [
            "You are an assistant that rates crypto news events on a -1 to +1 sentiment scale",
            "and estimates risk keywords that imply potential drawdowns.",
            "Return JSON with fields sentiment (float), summary (string),",
            "confidence (0-1 float) and risk_keywords (list of strings).",
        ]
        for idx, headline in enumerate(headlines, start=1):
            lines.append(
                f"Headline {idx}: {headline.title}"
                + (f" (source: {headline.source})" if headline.source else "")
                + (f" [{headline.url}]" if headline.url else "")
            )
        return "\n".join(lines)

    def analyse(self, headlines: Iterable[Headline]) -> SentimentResult:
        """Call Perplexity and return a :class:`SentimentResult`."""

        items = list(headlines)[: self._config.max_headlines]
        if not items:
            raise ValueError("No headlines provided for sentiment analysis")

        payload = {
            "model": self._config.model,
            "return_related_questions": False,
            "temperature": 0.1,
            "return_draft": False,
            "top_p": 0.8,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a crypto trading risk analyst.",
                },
                {
                    "role": "user",
                    "content": self.build_prompt(items),
                },
            ],
        }

        headers = {
            "Authorization": f"Bearer {self._config.api_key}",
            "Content-Type": "application/json",
        }

        _LOGGER.debug("Sending Perplexity request with %d headlines", len(items))
        response = requests.post(
            f"{self._config.base_url}/chat/completions",
            headers=headers,
            data=json.dumps(payload),
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()

        content = result["choices"][0]["message"]["content"]
        if isinstance(content, str):
            data = json.loads(content)
        else:
            raise ValueError("Unexpected Perplexity response format")

        return SentimentResult(
            sentiment=float(data.get("sentiment", 0.0)),
            risk_keywords=list(data.get("risk_keywords", [])),
            summary=str(data.get("summary", "")),
            confidence=float(data.get("confidence", 0.0)),
        )


__all__ = ["Headline", "PerplexityNewsClient", "SentimentResult"]
