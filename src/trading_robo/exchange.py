"""Exchange connectivity helpers built on top of ccxt."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Optional

try:
    import ccxt  # type: ignore
except ImportError as exc:  # pragma: no cover - optional dependency
    raise SystemExit(
        "The ccxt package is required to use trading_robo.exchange. Install it via 'pip install ccxt'."
    ) from exc


_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class MarketData:
    """Simple container for OHLCV candles."""

    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float


class ExchangeClient:
    """Thin wrapper over :mod:`ccxt` exchanges with sandbox helpers."""

    def __init__(
        self,
        name: str,
        api_key: str = "",
        api_secret: str = "",
        password: Optional[str] = None,
        sandbox: bool = True,
        **kwargs: Any,
    ) -> None:
        exchange_cls = getattr(ccxt, name)
        self._exchange = exchange_cls(
            {
                "apiKey": api_key,
                "secret": api_secret,
                "password": password,
                "enableRateLimit": True,
                **kwargs,
            }
        )

        if sandbox and hasattr(self._exchange, "set_sandbox_mode"):
            _LOGGER.info("Enabling sandbox mode for %s", name)
            self._exchange.set_sandbox_mode(True)

        if sandbox and name == "binance":
            # Binance requires an alternate API endpoint for testnet usage.
            # Users must generate API keys from https://testnet.binance.vision/
            self._exchange.urls["api"] = {
                "public": "https://testnet.binance.vision/api",
                "private": "https://testnet.binance.vision/api",
            }

    @property
    def client(self) -> "ccxt.Exchange":
        return self._exchange

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 200,
    ) -> Iterable[MarketData]:
        """Fetch OHLCV data and yield :class:`MarketData` rows."""

        candles = self._exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        for ts, open_, high, low, close, volume in candles:
            yield MarketData(ts, float(open_), float(high), float(low), float(close), float(volume))

    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        """Return the exchange ticker for ``symbol``."""

        return self._exchange.fetch_ticker(symbol)

    def fetch_balance(self) -> Dict[str, Any]:
        """Return the account balance."""

        return self._exchange.fetch_balance()

    def create_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        order_type: str = "market",
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Submit an order to the exchange."""

        _LOGGER.info("Creating %s %s order for %s units", side, order_type, quantity)
        return self._exchange.create_order(symbol, order_type, side, quantity, params=params or {})


__all__ = ["ExchangeClient", "MarketData"]
