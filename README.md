# 24/7 Equity Price Discovery on Solana: Tokenized U.S. Stocks (`xStocks`) vs. Nasdaq/NYSE

**Paper #8** · Live hourly collector & baseline empirical study by **Dr. Tsz Leung Lam** (*Independent Researcher, Hong Kong*)  
Full working paper: [`paper/PAPER.md`](paper/PAPER.md) · Typeset PDF: [`paper/PAPER.pdf`](paper/PAPER.pdf) · arXiv source: [`paper/arxiv/arxiv_submission.tar.gz`](paper/arxiv/arxiv_submission.tar.gz)

## Tracked Universe (`13` Liquid `xStocks` Pools on Raydium / Orca)
- **ETFs:** `SPYx` (`SPY`, `1 bps` fee), `QQQx` (`QQQ`, `10 bps`)
- **Single-Name Tech & Crypto Beta:** `TSLAx` (`10 bps`), `NVDAx` (`10 bps`), `AAPLx` (`25 bps`), `METAX` (`15 bps`), `MSFTx` (`10 bps`), `AMZNx` (`25 bps`), `GOOGLx` (`5 bps`), `COINx` (`16 bps`), `MSTRx` (`25 bps`), `CRCLx` (`10 bps`), `HOODx` (`100 bps`)

## Key Pilot Findings ($N = 65$ Initial Observations Ahead of Dec 24–27 Christmas Closure)
- **Off-Hours Dislocation Expansion:** Mean hourly pool volume falls `~5x` outside cash hours (`$89.93k/hr` `REGULAR_CASH` vs. `$17.23k/hr` `OVERNIGHT_CLOSED`), while mean absolute basis more than doubles from `38.67 bps` (`53.8%` clearing LP fees) to **`79.70 bps`** (`80.8%` clearing LP fees).
- **Fee-Tier Arbitrage Bounds (`1`–`100 bps`):** Low-fee liquid trackers (`SPYx` `+99.70 bps`, `MSFTx` `+72.03 bps`, `NVDAx` `+63.32 bps` net edge) clear swap fees across `100%` of bars, whereas high-fee pools (`HOODx` `100 bps` → `-61.17 bps` net edge; `AMZNx` `25 bps` → `-14.54 bps`) remain `0%` actionable inside no-arbitrage bounds.

## Automated Collector & Full Reproducibility
- Hourly GitHub Actions collector: `.github/workflows/collect_hourly.yml` (cron `17 * * * *`)
- Refresh analysis, tables, and figures as archive grows:
```bash
pip install -r requirements.txt
python scripts/01_collect_xstocks_hourly.py
python run_all.py
pytest -v
```
