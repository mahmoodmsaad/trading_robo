# Trading Robo

This repository provides a reference implementation for a crypto-focused news and price action trading bot. It combines:

- **Exchange connectivity** via [ccxt](https://github.com/ccxt/ccxt) (Binance testnet by default).
- **News sentiment ingestion** through the Perplexity API with budget-friendly batching.
- **Risk assessment** that blends technical signals, macro correlation and AI-derived sentiment.
- **Strategy logic** for cost averaging around support levels and breakout participation when conditions align.

> ⚠️ The project is designed for demo and paper-trading workflows. Before trading real capital, conduct extensive testing, verify compliance with local regulations, and adapt the risk parameters to your tolerance.

## Project Layout

```
├── examples/
│   └── sample_headlines.txt        # Example headline input file
├── pyproject.toml                  # Python package metadata and dependencies
├── src/
│   └── trading_robo/
│       ├── bot.py                  # Orchestrates exchange, risk and strategy layers
│       ├── cli.py                  # Command line entrypoint
│       ├── config.py               # Dataclasses describing configuration blocks
│       ├── exchange.py             # ccxt wrapper with sandbox helpers
│       ├── news.py                 # Perplexity integration utilities
│       ├── risk.py                 # Risk scoring engine
│       └── strategy.py             # Cost-averaging and breakout logic
└── README.md
```

## Quick Start

1. **Create a virtual environment and install dependencies**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e .
   ```

2. **Gather API credentials**

   - [Binance Testnet](https://testnet.binance.vision/) for paper trading keys.
   - Perplexity API key (the free tier with $5 credit is sufficient when batching headlines).

3. **Prepare a headline file**

   Use the `examples/sample_headlines.txt` format – one headline per line, with optional URL and source separated by `||`.

4. **Run the bot in analysis mode**

   ```bash
   python -m trading_robo.cli examples/sample_headlines.txt \
       --sandbox \
       --exchange binance \
       --symbol BTC/USDT \
       --api-key YOUR_BINANCE_TESTNET_KEY \
       --api-secret YOUR_BINANCE_TESTNET_SECRET \
       --perplexity-key YOUR_PERPLEXITY_KEY
   ```

   The CLI fetches hourly candles, queries Perplexity for a structured sentiment score, estimates risk and prints planned orders instead of executing them.

## Next Steps & Roadmap

- **Automated News Collection** – Poll CryptoPanic, RSS feeds, or social media APIs and store headlines in the `.cache` directory before calling Perplexity. Prioritise events with large potential impact (regulation, hacks, ETF news).
- **Historical Backtesting** – Persist OHLCV data (e.g., with TimescaleDB) and evaluate performance of the risk-adjusted cost averaging vs breakout entries.
- **Macro Correlation Data** – Replace the placeholder macro signal with actual correlations to S&P 500 futures, DXY, or Fed Funds futures (CME FedWatch API).
- **Execution Layer** – Promote order plans to real trades (market/limit orders) once the strategy is validated. Add stop-loss and hedging logic using perpetual swaps.
- **Monitoring & Alerts** – Export metrics (PnL, exposure, news risk) to Prometheus/Grafana and send Telegram alerts on high-risk news triggers.

## Budget-Friendly Tips

- Cache Perplexity responses by headline URL to stay within the $5 credit.
- Combine multiple headlines per API call (the client already batches up to eight).
- Run the stack on a low-cost VPS (Hetzner CX11 or similar) and schedule tasks using systemd timers or a lightweight message queue (Redis streams or RabbitMQ).

## Disclaimer

This codebase is for educational purposes. Trading cryptocurrencies involves significant risk, and past performance is not indicative of future results. Use at your own discretion.
