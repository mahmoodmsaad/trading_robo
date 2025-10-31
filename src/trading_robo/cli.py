"""Command line interface for the trading bot demo."""
from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import List

from .bot import TradingBot
from .config import BotConfig, ExchangeConfig, PerplexityConfig
from .news import Headline


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def parse_headlines(path: Path) -> List[Headline]:
    data = path.read_text(encoding="utf8").strip().splitlines()
    headlines: List[Headline] = []
    for line in data:
        if not line:
            continue
        pieces = line.split("||")
        title = pieces[0].strip()
        url = pieces[1].strip() if len(pieces) > 1 else None
        source = pieces[2].strip() if len(pieces) > 2 else None
        headlines.append(Headline(title=title, url=url or None, source=source or None))
    return headlines


def build_config(args: argparse.Namespace) -> BotConfig:
    exchange = ExchangeConfig(
        name=args.exchange,
        symbol=args.symbol,
        sandbox=args.sandbox,
        api_key=args.api_key or "",
        api_secret=args.api_secret or "",
    )
    perplexity = PerplexityConfig(api_key=args.perplexity_key or "")
    return BotConfig(exchange=exchange, perplexity=perplexity)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Demo trading bot orchestrator")
    parser.add_argument("headlines", type=Path, help="Path to newline separated headline file")
    parser.add_argument("--exchange", default="binance", help="Exchange id supported by ccxt")
    parser.add_argument("--symbol", default="BTC/USDT", help="Trading pair symbol")
    parser.add_argument("--sandbox", action="store_true", help="Enable exchange sandbox/testnet mode")
    parser.add_argument("--api-key", dest="api_key", help="Exchange API key")
    parser.add_argument("--api-secret", dest="api_secret", help="Exchange API secret")
    parser.add_argument("--perplexity-key", dest="perplexity_key", help="Perplexity API key")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")

    args = parser.parse_args(argv)
    _configure_logging(args.verbose)
    bot = TradingBot(build_config(args))
    headlines = parse_headlines(args.headlines)
    bot.analyse_news(headlines)


if __name__ == "__main__":  # pragma: no cover
    main()
