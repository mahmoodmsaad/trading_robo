"""Risk assessment based on price action and sentiment."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from typing import Iterable, List

import numpy as np

from .config import RiskConfig
from .exchange import MarketData
from .news import SentimentResult


@dataclass(slots=True)
class RiskBreakdown:
    """Risk components used to drive position sizing."""

    technical: float
    news: float
    macro: float

    @property
    def composite(self) -> float:
        """Aggregate risk score in the range ``[0, 1]``."""

        return max(0.0, min(1.0, self.technical + self.news + self.macro))


class RiskEngine:
    """Combine technical, macro and sentiment risk components."""

    def __init__(self, config: RiskConfig) -> None:
        self._config = config

    def _atr(self, candles: Iterable[MarketData]) -> float:
        highs, lows, closes = [], [], []
        for candle in candles:
            highs.append(candle.high)
            lows.append(candle.low)
            closes.append(candle.close)
        if len(highs) < 2:
            return 0.0
        tr = []
        prev_close = closes[0]
        for high, low, close in zip(highs[1:], lows[1:], closes[1:]):
            tr.append(max(high - low, abs(high - prev_close), abs(low - prev_close)))
            prev_close = close
        return float(mean(tr)) if tr else 0.0

    def _support_resistance_distance(self, candles: List[MarketData]) -> float:
        if len(candles) < 2:
            return 0.0
        closes = np.array([c.close for c in candles], dtype=float)
        recent_close = closes[-1]
        support = np.min(closes)
        resistance = np.max(closes)
        distance = min(abs(recent_close - support), abs(resistance - recent_close))
        return float(distance / recent_close)

    def _macro_risk(self, correlation: float) -> float:
        return float(max(0.0, correlation))

    def calculate(
        self,
        candles: List[MarketData],
        sentiment: SentimentResult,
        macro_correlation: float,
    ) -> RiskBreakdown:
        """Return the weighted risk score."""

        technical_component = self._technical_risk(candles)
        news_component = self._news_risk(sentiment)
        macro_component = self._macro_risk(macro_correlation)

        return RiskBreakdown(
            technical=self._config.technical_risk_weight * technical_component,
            news=self._config.news_risk_weight * news_component,
            macro=self._config.macro_correlation_weight * macro_component,
        )

    def _technical_risk(self, candles: List[MarketData]) -> float:
        atr = self._atr(candles[-(self._config.atr_window + 1) :])
        distance = self._support_resistance_distance(candles[-self._config.atr_window :])
        return float(min(1.0, atr + distance))

    def _news_risk(self, sentiment: SentimentResult) -> float:
        sentiment_component = 1 - ((sentiment.sentiment + 1) / 2)
        confidence_penalty = max(0.0, 1 - sentiment.confidence)
        return float(max(0.0, min(1.0, sentiment_component + confidence_penalty / 2)))


__all__ = ["RiskBreakdown", "RiskEngine"]
