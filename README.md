# 24/7 Equity Price Discovery on Solana: Tokenized U.S. Stocks (`xStocks`) vs. Nasdaq/NYSE

**Paper #8** · Live hourly collector & baseline empirical study by **Dr. Tsz Leung Lam** (*Independent Researcher, Hong Kong*)  
Full working paper: [`paper/PAPER.md`](paper/PAPER.md) · Typeset PDF: [`paper/PAPER.pdf`](paper/PAPER.pdf) · arXiv source: [`paper/arxiv/arxiv_submission.tar.gz`](paper/arxiv/arxiv_submission.tar.gz)

## Tracked Universe (`13` Liquid `xStocks` Pools on Raydium / Orca)
- **ETFs:** `SPYx` (`SPY`, `1 bps` fee), `QQQx` (`QQQ`, `10 bps`)
- **Single-Name Tech & Crypto Beta:** `TSLAx` (`10 bps`), `NVDAx` (`10 bps`), `AAPLx` (`25 bps`), `METAX` (`15 bps`), `MSFTx` (`10 bps`), `AMZNx` (`25 bps`), `GOOGLx` (`5 bps`), `COINx` (`16 bps`), `MSTRx` (`25 bps`), `CRCLx` (`10 bps`), `HOODx` (`100 bps`)

## Key Empirical Findings (`N = 143` Live + `12,785` Multi-Week Pool-Hours + `381` Reopens)
- **Off-Hours & Weekend Dislocation Expansion (H1):** In live capture (`N = 143`), `off_hours` raises `|Basis|` by `+16.12 bps` (HC3 $t = +2.30, p = 0.0217$). Across **`12,785` multi-week pool-hours (`Oct–Dec 2026`)**, mean `|Basis|` jumps from `64.52 bps` (`REGULAR_CASH`) to **`116.65 bps`** (`OVERNIGHT_CLOSED`, FE $+65.10\text{ bps}, t = +9.41$) and **`145.35 bps`** (`WEEKEND`, FE $+99.01\text{ bps}, t = +5.95$).
- **Fee-Tier Arbitrage Bounds (`1`–`100 bps`) (H2):** Low-fee trackers (`SPYx` `+95.04 bps`, `MSFTx` `+63.80 bps`, `NVDAx` `+50.51 bps` net edge) clear swap fees across `100%` of live bars, whereas high-fee pools (`HOODx` `100 bps` → `-48.20 bps`) stay `0%` actionable.
- **Strict Dark-Market Price Discovery (`04:00 ET` Cutoff) (H3):** Even strictly before U.S. pre-market opens (`16:00 -> 04:00 ET`), dark `xStocks` returns predict `09:30 ET` Nasdaq/NYSE opening gaps across `381` reopens (`r = 0.7022`, $\beta = +1.0510, t = +7.55, R^2 = 0.521$, **`74.3%` hit rate**; across `93` weekends $\ge 40\text{h}$: $r = 0.6989, R^2 = 0.522$, **`76.3%` hit rate**).

## Automated Collector & Full Reproducibility
- Hourly GitHub Actions collector: `.github/workflows/collect_hourly.yml` (cron `17 * * * *`)
- Refresh analysis, tables, and figures as archive grows:
```bash
pip install -r requirements.txt
python scripts/01_collect_xstocks_hourly.py
python run_all.py
pytest -v
```
