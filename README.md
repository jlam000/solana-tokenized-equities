# 24/7 Equity Price Discovery on Solana: Tokenized U.S. Stocks (`xStocks`) vs. Nasdaq/NYSE

Automated hourly data collector & foundational research archive (**Paper #8** pipeline) by **Dr. Tsz Leung Lam** (*Independent Researcher, Hong Kong*).

## Tracked Universe (`13` Liquid `xStocks` Pools on Raydium / Orca)
- **ETFs:** `SPYx` (`SPY`), `QQQx` (`QQQ`)
- **Single-Name Tech & Crypto Beta:** `TSLAx`, `NVDAx`, `AAPLx`, `METAX`, `MSFTx`, `AMZNx`, `GOOGLx`, `COINx`, `MSTRx`, `CRCLx`, `HOODx`

## Automated Collector Architecture
- Runs hourly via GitHub Actions (`.github/workflows/collect_hourly.yml`, cron `17 * * * *`).
- Captures live Solana DEX pool prices, liquidity, hourly volume, buy/sell counts (`api.dexscreener.com`), and pool-specific CLMM LP fee tiers (`fee_bps` via Raydium v3 & Orca v2 APIs: `1 bps`–`100 bps`) matched against Nasdaq/NYSE regular, pre-market, and post-market quotes (`Yahoo Finance`), tagging every bar with Eastern Time trading regime (`REGULAR_CASH`, `PRE_MARKET`, `AFTER_HOURS`, `OVERNIGHT_CLOSED`, `WEEKEND`) and net arbitrage edge (`basis_net_of_fee_bps = |basis_vs_last_bps| - fee_bps`).
- Appends deduplicated snapshots to `data/archive/xstocks_hourly.csv` and `data/archive/collector_health.csv`.

```bash
pip install -r requirements.txt
python scripts/01_collect_xstocks_hourly.py
pytest -v
```
