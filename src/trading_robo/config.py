"""Configuration models for the trading bot."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Optional


ExchangeName = Literal["binance", "bybit", "kraken"]


@dataclass(slots=True)
class ExchangeConfig:
    """Runtime options for an exchange connection.

    Attributes:
        name: Exchange identifier supported by :mod:`ccxt`.
        api_key: API key for the exchange.
        api_secret: Secret for the exchange.
        password: Optional password (required by some exchanges).
        sandbox: If ``True`` the bot connects to the exchange sandbox/testnet.
        symbol: Trading pair symbol (e.g. ``"BTC/USDT"``).
        quote_balance: Maximum notional quote balance to allocate.
    """

    name: ExchangeName = "binance"
    api_key: str = ""
    api_secret: str = ""
    password: Optional[str] = None
    sandbox: bool = True
    symbol: str = "BTC/USDT"
    quote_balance: float = 1000.0


@dataclass(slots=True)
class PerplexityConfig:
    """Settings for the Perplexity news summariser."""

    api_key: str = ""
    model: str = "sonar-small-online"
    base_url: str = "https://api.perplexity.ai"
    max_headlines: int = 8


@dataclass(slots=True)
class RiskConfig:
    """Parameters controlling risk management."""

    max_position_fraction: float = 0.3
    max_drawdown_pct: float = 5.0
    atr_window: int = 14
    news_risk_weight: float = 0.5
    macro_correlation_weight: float = 0.3
    technical_risk_weight: float = 0.2


@dataclass(slots=True)
class StrategyConfig:
    """Parameters controlling the trading strategy."""

    cost_average_steps: int = 3
    support_lookback: int = 60
    resistance_lookback: int = 60
    min_breakout_volume_ratio: float = 1.2
    min_sentiment_score: float = -0.2
    max_sentiment_score: float = 0.5


@dataclass(slots=True)
class BotConfig:
    """Aggregate configuration container."""

    exchange: ExchangeConfig = field(default_factory=ExchangeConfig)
    perplexity: PerplexityConfig = field(default_factory=PerplexityConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    cache_dir: Path = field(default_factory=lambda: Path(".cache"))


__all__ = [
    "BotConfig",
    "ExchangeConfig",
    "PerplexityConfig",
    "RiskConfig",
    "StrategyConfig",
]
