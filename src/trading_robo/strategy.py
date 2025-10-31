"""Strategy layer containing cost averaging and breakout logic."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence

import numpy as np

from .config import StrategyConfig
from .exchange import MarketData
from .risk import RiskBreakdown


@dataclass(slots=True)
class OrderPlan:
    """Represents an intended order."""

    side: str
    quantity: float
    rationale: str


class StrategyEngine:
    """Generate trading plans based on market structure and risk."""

    def __init__(self, config: StrategyConfig) -> None:
        self._config = config

    def _support_levels(self, candles: Sequence[MarketData]) -> np.ndarray:
        lows = np.array([c.low for c in candles], dtype=float)
        return np.sort(np.unique(lows))[-self._config.support_lookback :]

    def _resistance_levels(self, candles: Sequence[MarketData]) -> np.ndarray:
        highs = np.array([c.high for c in candles], dtype=float)
        return np.sort(np.unique(highs))[: self._config.resistance_lookback]

    def _volume_ratio(self, candles: Sequence[MarketData]) -> float:
        volumes = np.array([c.volume for c in candles], dtype=float)
        if len(volumes) < 2:
            return 1.0
        recent = np.mean(volumes[-5:])
        baseline = np.mean(volumes[:-5]) if len(volumes) > 5 else volumes[0]
        return float(recent / baseline) if baseline else 1.0

    def generate_plan(
        self,
        candles: List[MarketData],
        quote_balance: float,
        price: float,
        risk: RiskBreakdown,
        sentiment_score: float,
    ) -> List[OrderPlan]:
        """Return a sequence of order plans based on market context."""

        if not candles:
            return []

        plans: List[OrderPlan] = []
        position_fraction = max(0.0, 1.0 - risk.composite)
        max_notional = quote_balance * position_fraction

        if max_notional <= 0:
            return []

        unit_size = max_notional / self._config.cost_average_steps
        if sentiment_score < self._config.min_sentiment_score:
            return []

        volume_ratio = self._volume_ratio(candles)
        last_close = candles[-1].close

        supports = self._support_levels(candles)
        for idx, level in enumerate(supports[-self._config.cost_average_steps :], start=1):
            if level >= last_close:
                continue
            quantity = (unit_size / last_close) * (0.5 + 0.5 * idx / self._config.cost_average_steps)
            plans.append(
                OrderPlan(
                    side="buy",
                    quantity=float(quantity),
                    rationale=f"Cost-average step {idx} near support {level:.2f}",
                )
            )

        resistances = self._resistance_levels(candles)
        breakout_condition = (
            sentiment_score >= self._config.max_sentiment_score
            and volume_ratio >= self._config.min_breakout_volume_ratio
        )
        if breakout_condition:
            quantity = max_notional / price
            plans.append(
                OrderPlan(
                    side="buy",
                    quantity=float(quantity),
                    rationale="Breakout momentum entry",
                )
            )

        return plans


__all__ = ["OrderPlan", "StrategyEngine"]
