"""End-to-end trading bot orchestration."""
from __future__ import annotations

import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, List

import numpy as np

from .config import BotConfig
from .exchange import ExchangeClient, MarketData
from .news import Headline, PerplexityNewsClient
from .risk import RiskEngine
from .strategy import StrategyEngine

_LOGGER = logging.getLogger(__name__)


class TradingBot:
    """Glue component combining exchange, risk and strategy layers."""

    def __init__(self, config: BotConfig) -> None:
        self._config = config
        self._exchange = ExchangeClient(
            name=config.exchange.name,
            api_key=config.exchange.api_key,
            api_secret=config.exchange.api_secret,
            password=config.exchange.password,
            sandbox=config.exchange.sandbox,
        )
        self._news_client = PerplexityNewsClient(config.perplexity)
        self._risk_engine = RiskEngine(config.risk)
        self._strategy_engine = StrategyEngine(config.strategy)
        self._cache_dir = config.cache_dir
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def fetch_market_data(self, limit: int = 120) -> List[MarketData]:
        return list(
            self._exchange.fetch_ohlcv(
                self._config.exchange.symbol,
                timeframe="1h",
                limit=limit,
            )
        )

    def load_cached_headlines(self, path: Path) -> List[Headline]:
        if not path.exists():
            return []
        with path.open("r", encoding="utf8") as handle:
            entries = json.load(handle)
        return [Headline(**item) for item in entries]

    def save_headlines(self, path: Path, headlines: Iterable[Headline]) -> None:
        with path.open("w", encoding="utf8") as handle:
            json.dump([asdict(h) for h in headlines], handle, indent=2)

    def analyse_news(self, headlines: List[Headline]) -> float:
        sentiment = self._news_client.analyse(headlines)
        _LOGGER.info(
            "News summary: %s (score=%.2f, confidence=%.2f)",
            sentiment.summary,
            sentiment.sentiment,
            sentiment.confidence,
        )
        candles = self.fetch_market_data(limit=200)
        macro_correlation = self._estimate_macro_correlation(candles)
        risk = self._risk_engine.calculate(candles, sentiment, macro_correlation)

        ticker = self._exchange.fetch_ticker(self._config.exchange.symbol)
        quote_balance = self._exchange.fetch_balance()["free"].get(
            self._config.exchange.symbol.split("/")[1],
            self._config.exchange.quote_balance,
        )
        plans = self._strategy_engine.generate_plan(
            candles,
            quote_balance=quote_balance,
            price=float(ticker["last"]),
            risk=risk,
            sentiment_score=sentiment.sentiment,
        )

        for plan in plans:
            _LOGGER.info("Plan: %s %s (reason=%s)", plan.side, plan.quantity, plan.rationale)
        return sentiment.sentiment

    def _estimate_macro_correlation(self, candles: List[MarketData]) -> float:
        closes = np.array([c.close for c in candles], dtype=float)
        if len(closes) < 30:
            return 0.0
        synthetic_macro = np.gradient(closes)
        asset_returns = np.gradient(closes)
        correlation = float(np.corrcoef(asset_returns[-60:], synthetic_macro[-60:])[0, 1])
        return 0.0 if np.isnan(correlation) else correlation


__all__ = ["TradingBot"]
