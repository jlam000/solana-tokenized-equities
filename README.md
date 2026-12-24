# 24/7 Equity Price Discovery on Solana: Tokenized U.S. Stocks (`xStocks`) vs. Nasdaq/NYSE

**Paper #8** · Live hourly collector & baseline empirical study by **Dr. Tsz Leung Lam** (*Independent Researcher, Hong Kong*)  
Full working paper: [`paper/PAPER.md`](paper/PAPER.md) · Typeset PDF: [`paper/PAPER.pdf`](paper/PAPER.pdf) · arXiv source: [`paper/arxiv/arxiv_submission.tar.gz`](paper/arxiv/arxiv_submission.tar.gz)

## Tracked Universe (`13` Liquid `xStocks` Pools on Raydium / Orca)
- **ETFs:** `SPYx` (`SPY`, `1 bps` fee), `QQQx` (`QQQ`, `10 bps`)
- **Single-Name Tech & Crypto Beta:** `TSLAx` (`10 bps`), `NVDAx` (`10 bps`), `AAPLx` (`25 bps`), `METAX` (`15 bps`), `MSFTx` (`10 bps`), `AMZNx` (`25 bps`), `GOOGLx` (`5 bps`), `COINx` (`16 bps`), `MSTRx` (`25 bps`), `CRCLx` (`10 bps`), `HOODx` (`100 bps`)

## Key Empirical Findings (`N = 195` Live through Christmas Eve + `12,780` Multi-Week Pool-Hours + `385` Reopens)
- **Off-Hours & Weekend Dislocation Expansion (H1):** In live capture (`N = 182` active), `off_hours` raises `|Basis|` by **`+25.36 bps`** (HC3 $t = +3.69, p = 0.0002$). Across **`12,780` multi-week pool-hours (`Oct–Dec 2026`)**, mean `|Basis|` jumps from `64.31 bps` (`REGULAR_CASH`) to **`116.19 bps`** (`OVERNIGHT_CLOSED`, FE $+65.04\text{ bps}, t = +9.47$) and **`145.35 bps`** (`WEEKEND`, FE $+99.16\text{ bps}, t = +5.99$).
- **Fee-Tier Arbitrage Bounds (`1`–`100 bps`) (H2):** Low-fee trackers (`SPYx` `+96.20 bps`, `MSFTx` `+67.48 bps`, `NVDAx` `+46.90 bps` net edge) clear swap fees in `93.3%` of live bars, whereas `HOODx` (`100 bps` → `-39.81 bps`) clears only `6.7%`.
- **Strict Dark Discovery & CME `ES=F`/`NQ=F` Horse-Race (H3):** Strictly before U.S. pre-market (`16:00 -> 04:00 ET`), dark `xStocks` predict `09:30 ET` open gaps (`r = 0.7045`, $\beta = +1.0554, t = +7.78, R^2 = 0.520$, `74.3%` hit rate; `76.1%` weekends). Controlling for synchronous overnight **CME `ES=F`, `NQ=F`, and `BTC`**, dark `xStocks` adds **`+13.93 pp` incremental $R^2$ (`41.79% -> 55.71%`, $t = +6.32$)**—driven by single-name stocks (`Mega-Cap Tech +5.73 pp`, $t = +3.82$; `Crypto-Beta +2.39 pp`, $t = +2.17$) while `Index ETFs` (`SPYx`/`QQQx`) act as a clean null placebo (`+0.18 pp`, $t = +0.47$). Even inside the **49-hour CME-closed blackout (`Fri 17:00 -> Sun 17:59 ET`, $N = 79$)**, weekend `xStocks` predict Monday opens ($\beta = +1.1734, t = +2.37, R^2 = 30.36\%$).
- **1h Cash-Hour VECM & Holiday Natural Experiments:** Nasdaq/NYSE leads active sessions (`63%–73%` Hasbrouck IS; `11–22m` DEX error-correction) with on-chain IS ranking **`Crypto-Beta (36.6%) > Mega-Cap Tech (31.4%) > Index ETFs (26.9%)`**. On **Thanksgiving (`Nov 26`)** and **`13:00 ET` half-day early closes (`Nov 27` & live `Dec 24` Christmas Eve)**, DEX volume drops **`-82% to -88%`** while `|Basis|` stays calm (`34–68 bps`), cleanly decoupling pure market closure from news arrival.

## Automated Collector & Full Reproducibility
- Hourly GitHub Actions collector: `.github/workflows/collect_hourly.yml` (cron `17 * * * *`)
- Refresh analysis, tables, and figures as archive grows:
```bash
pip install -r requirements.txt
python scripts/01_collect_xstocks_hourly.py
python run_all.py
pytest -v
```
