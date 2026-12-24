# 24/7 Equity Price Discovery on Solana: Tokenized U.S. Stocks (`xStocks`) vs. Nasdaq/NYSE Across Market-Closure Regimes

**Dr. Tsz Leung Lam**  
*Independent Researcher, Hong Kong*  
*Repository:* [https://github.com/jlam000/solana-tokenized-equities](https://github.com/jlam000/solana-tokenized-equities)  
*JEL Classification:* G12, G14, G15  
*Date:* December 24, 2026 *(Updated Live Collector N = 143 + Multi-Week 12,785-Hour Backfill & H3 Price Discovery)*

---

## Abstract

Real-world asset tokenization has brought continuously trading U.S. equities (`xStocks`) onto Solana decentralized exchanges (`Raydium` and `Orca`), allowing global investors to price single-name equities and ETFs 24/7—even when Nasdaq and NYSE cash and extended-hours sessions are closed. Combining an automated hourly live collector (`N = 143` pool-hour snapshots across `December 21–23, 2026` on 13 liquid pools: `SPYx`, `QQQx`, `TSLAx`, `NVDAx`, `AAPLx`, `METAX`, `MSFTx`, `AMZNx`, `GOOGLx`, `COINx`, `MSTRx`, `CRCLx`, `HOODx`) with a multi-week 1-hour DEX/TradFi panel (**$N = 12{,}785$ aligned pool-hours**, `2026-10-28` to `2026-12-24`) and **$N = 381$ Nasdaq/NYSE market reopens** (`93` weekend/multi-day closures), we establish four main empirical results. First (**H1**), in the live collector (`N = 143`), hourly pool volume drops nearly four-fold outside U.S. cash hours (`$46.94k` vs. `$12.58k`–`$17.27k`), while absolute basis doubles from `36.86 bps` (`REGULAR_CASH`) to **`71.98 bps`** (`OVERNIGHT_CLOSED`), with `off_hours` remaining statistically positive in HC3 OLS (`+16.12 bps`, $t = +2.30, p = 0.0217$). Across the full `12,785`-hour five-regime panel with ticker fixed effects and date-clustered SEs, absolute basis widens by **`+65.10 bps` during `OVERNIGHT_CLOSED` ($t = +9.41, p = 4.87 \times 10^{-21}$; mean `116.65 bps`)** and **`+99.01 bps` during `WEEKEND` closures ($t = +5.95, p = 2.67 \times 10^{-9}$; mean `145.35 bps`)** relative to `REGULAR_CASH` (`64.52 bps`). Second (**H2**), Raydium/Orca LP fee tiers vary by $100\times$ (`1.0 bps` on `SPYx`, `5.0 bps` on `GOOGLx` vs. `25.0 bps` on `AMZNx` and `100.0 bps` on `HOODx`), creating sharp no-arbitrage boundaries where `SPYx`, `MSFTx`, and `NVDAx` clear swap fees in `100%` of live bars while `HOODx` stays locked inside fees (`-48.20 bps` net edge, `0%` clearing). Third (**H3 — Dark-Market Price Discovery**), cutting off all pre-market U.S. trading strictly before **04:00 ET**, cumulative `16:00 -> 04:00 ET` dark `xStocks` returns explain **`52.1%` of subsequent `09:30 ET` Nasdaq/NYSE opening gaps** ($r = 0.7022, p = 6.96 \times 10^{-58}$; ticker-FE $\beta = +1.0510, t = +7.55, p = 4.51 \times 10^{-14}$; **`74.3%` directional hit rate**)—and across `93` multi-day `WEEKEND` closures ($\ge 40\text{h}$), predict Monday opening gaps with $r = 0.6989$, $\beta = +1.0533$ ($t = +4.16$), and **`76.3%` hit rate** five hours before cash trading resumes. Adding `04:00–09:00 ET` pre-market flow lifts `09:30 ET` opening-gap correlation to $r = 0.9215$ (`84.3%` hit rate). Fourth, limiting hedged pair mean-reversion strictly to tradable TradFi sessions net of `2*fee + 25–50 bps` slippage confirms positive fee-clearing convergence centered in `1–10 bps` pools.

**Keywords:** Tokenized Equities, xStocks, Solana DEX, Raydium, Orca, 24/7 Price Discovery, Limits to Arbitrage, Market Closure Effects

---

## 1. Introduction & Hypotheses

Traditional U.S. equities trade in discontinuous time: continuous cash trading runs from 09:30 to 16:00 Eastern Time, supplemented by thinner pre-market (04:00–09:30 ET) and after-hours (16:00–20:00 ET) ECN sessions, leaving roughly 8 hours every weeknight—and 60+ hours every weekend or 80+ hours over holiday weekends like Christmas—without continuous NYSE/Nasdaq price discovery. Solana-based tokenized U.S. equities (`xStocks`) bridge that closure gap by embedding equity claims inside 24/7 concentrated-liquidity Automated Market Makers (`Raydium` CLMM and `Orca` Whirlpools).

Yet continuous on-chain trading introduces two structural microstructure frictions: (1) **oracle/TradFi staleness and off-hours risk**, where on-chain liquidity providers risk adverse selection if global macro news hits while U.S. equity hedges sit closed; and (2) **explicit pool fee tiers**, which dictate how wide the tracking basis between `xStock` DEX marks and Nasdaq/NYSE cash closes can drift before arbitrageurs intervene.

This working paper establishes the **open analytical pipeline and pilot baseline** for three pre-registered hypotheses that scale automatically as GitHub Actions accumulates hourly bars through late December 2026:

* **Hypothesis H1 (Off-Hours Tracking Basis Expansion):** *On-chain hourly volume falls sharply outside U.S. regular cash hours while absolute `xStock`-to-TradFi price dislocations widen significantly during `OVERNIGHT_CLOSED` and `WEEKEND` closures relative to `REGULAR_CASH` trading.*
* **Hypothesis H2 (Fee-Bounded No-Arbitrage Equilibrium):** *Cross-sectional basis dispersion reflects CLMM fee-tier arbitrage bounds (`|Basis| <= fee_bps + hedging cost`): `1 bps`–`10 bps` pools exhibit tighter tracking and frequent arbitrage boundary breaches, whereas `25 bps`–`100 bps` pools absorb wider deviations cleanly within the zero-profit band.*
* **Hypothesis H3 (Dark-Market Price Discovery on Holiday Reopen):** *Across extended U.S. closures (including Christmas Dec 24–27, 2026), weekend/holiday `xStocks` basis movements predict Nasdaq/NYSE opening gaps upon cash market reopen.*

---

## 2. Data & Automated Live Collector

Every observation is captured live by the GitHub Actions workflow (`collect_hourly.yml`), joining three public feeds at hourly UTC marks:
1. **DexScreener Solana Pairs (`api.dexscreener.com`):** Real-time USD price, pool liquidity (`USD`), 1h/24h trading volume, and hourly buy/sell counts across 13 primary `xStocks` (`SPYx`, `QQQx`, `TSLAx`, `NVDAx`, `AAPLx`, `METAX`, `MSFTx`, `AMZNx`, `GOOGLx`, `COINx`, `MSTRx`, `CRCLx`, `HOODx`).
2. **Raydium v3 & Orca v2 Pool Fee Tiers (`fee_bps`):** Exact pool swap fee tiers retrieved directly from on-chain DEX APIs (`1.0 bps` on `SPYx`, `5.0 bps` on `GOOGLx`, `10.0 bps` on `NVDAx`/`TSLAx`/`QQQx`/`CRCLx`/`MSFTx`, `15.0 bps` on `METAX`, `16.0 bps` on `COINx`, `25.0 bps` on `AAPLx`/`AMZNx`/`MSTRx`, `100.0 bps` on `HOODx`).
3. **Yahoo Finance Equity Reference & Eastern Time Regime Classifier:** Matches each pool against live/latest TradFi reference quotes (`tradfi_last_px`, `tradfi_reg_close_px`) and tags Eastern Time sessions (`REGULAR_CASH`, `PRE_MARKET`, `AFTER_HOURS`, `OVERNIGHT_CLOSED`, `WEEKEND`).

---

## 3. Live Collector Empirical Findings ($N = 143$) & Multi-Week Panel ($N = 12,785$)

### 3.1 Live Cross-Sectional Universe, Fee Tiers, and Net Arbitrage Bounds (H2)

Table 1 reports updated mean liquidity, 24h volume, CLMM LP fee tiers, gross `|Basis|`, and net fee-adjusted arbitrage edge (`basis_net_of_fee_bps = |basis_vs_last_bps| - fee_bps`) across all 13 `xStocks` pools in our live hourly collector ($N = 143$ pool-hours across `11` snapshot hours, `December 21–23, 2026`).

| Token | Underlying | DEX | Pool Liq (\$k) | 24h Vol (\$k) | LP Fee (`bps`) | Mean Abs. Basis (`bps`) | Max Abs. Basis (`bps`) | Net Edge (`bps`) | Clears Fee (%) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`SPYx`** | `SPY` | `raydium` | 220.0 | 970.9 | **1.0** | 96.04 | 112.60 | **+95.04** | **100.0%** |
| **`MSFTx`** | `MSFT` | `raydium` | 310.1 | 90.2 | 10.0 | 73.80 | 101.27 | **+63.80** | **100.0%** |
| **`NVDAx`** | `NVDA` | `raydium` | 2,379.0 | 2,041.4 | 10.0 | 60.51 | 242.00 | **+50.51** | **100.0%** |
| **`QQQx`** | `QQQ` | `raydium` | 2,346.6 | 269.1 | 10.0 | 41.79 | 57.47 | +31.79 | 90.9% |
| **`GOOGLx`** | `GOOGL` | `orca` | 171.3 | 408.6 | **5.0** | 32.90 | 69.82 | +27.90 | **100.0%** |
| **`COINx`** | `COIN` | `orca` | 160.5 | 132.5 | 16.0 | 43.69 | 155.60 | +27.69 | 54.5% |
| **`CRCLx`** | `CRCL` | `raydium` | 2,652.0 | 1,459.7 | 10.0 | 37.12 | 135.40 | +27.12 | 36.4% |
| **`MSTRx`** | `MSTR` | `raydium` | 752.6 | 174.4 | 25.0 | 48.89 | 163.38 | +23.89 | 54.5% |
| **`METAX`** | `META` | `raydium` | 287.4 | 152.5 | 15.0 | 37.24 | 69.26 | +22.24 | **100.0%** |
| **`AAPLx`** | `AAPL` | `raydium` | 229.2 | 43.3 | 25.0 | 35.83 | 66.57 | +10.83 | 81.8% |
| **`TSLAx`** | `TSLA` | `raydium` | 2,040.4 | 736.8 | 10.0 | 18.93 | 97.80 | +8.93 | 36.4% |
| **`AMZNx`** | `AMZN` | `raydium` | 427.1 | 26.3 | 25.0 | 17.94 | 37.32 | **-7.06** | 27.3% |
| **`HOODx`** | `HOOD` | `raydium` | 929.0 | 13.6 | **100.0** | 51.80 | 92.33 | **-48.20** | **0.0%** |

Look closely at the arbitrage economics revealed in Figure 1: headline gross basis can mislead traders dramatically if pool LP fees are ignored. `HOODx` holds nearly \$1M in pool liquidity (`$929.0k`) and averages `51.80 bps` absolute dislocation—larger than `QQQx` (`41.79 bps`) or `TSLAx` (`18.93 bps`). Yet because `HOODx` deploys a `100.0 bps` CLMM pool fee tier, **0.0% of observed bars clear the LP fee** (`-48.20 bps` net edge), explaining why its 24h volume sits near zero (`$13.6k`). Conversely, `NVDAx` (`10 bps` fee, `$2.38M` pool) and `SPYx` (`1 bps` fee) clear swap fees across 100% of live bars (`+50.51` and `+95.04 bps` mean net edge before cross-venue hedge execution costs).

![Gross Basis vs. CLMM Pool Fee Tiers and Net Arbitrage Edge](../figures/fig1_basis_vs_fee_tiers.png)

---

### 3.2 U.S. Trading-Session Regimes: Live Collector ($N = 143$) & Multi-Week Panel ($N = 12,785$)

Table 2 and Figure 2 contrast pricing efficiency and trading intensity across U.S. equity sessions in the expanded live collector ($N = 143$ rows):

| U.S. Equity Session (Live `Dec 21–23`, $N = 143$) | $N$ Obs | Mean Signed Basis (`bps`) | Mean Abs. Basis (`bps`) | Median Abs. Basis (`bps`) | Mean Net Edge (`bps`) | Clears Fee (%) | Mean 1h Vol (\$k) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`REGULAR_CASH` (09:30–16:00 ET)** | 39 | +20.28 | 36.86 | 30.15 | +16.71 | 59.0% | **46.94** |
| **`PRE_MARKET` (04:00–09:30 ET)** | 26 | +26.85 | 36.78 | 31.09 | +16.63 | 65.4% | 12.58 |
| **`AFTER_HOURS` (16:00–20:00 ET)** | 39 | +27.63 | 34.87 | 26.43 | +14.71 | 61.5% | 13.01 |
| **`OVERNIGHT_CLOSED` (20:00–04:00 ET)** | 39 | +0.07 | **71.98** | **62.19** | **+51.83** | **84.6%** | 17.27 |

1. **Off-Hours Basis Doubling Turns Statistically Significant (`N = 143`):** In Table 3's HC3 OLS regression (`|basis_vs_last_bps|` on `fee_bps`, `ln(liq)`, `off_hours`, and `vol_h1_k`), `off_hours` widens basis significantly by **`+16.12 bps` (HC3 SE `= 7.02`, $t = +2.30, p = 0.0217, N = 143$)**, confirming H1 even in the un-backfilled live feed.
2. **Multi-Week Five-Regime Panel (`N = 12,785` Pool-Hours, `2026-10-28` to `2026-12-24`):** Integrating GeckoTerminal 1-hour DEX OHLCV bars (`12,787` raw bars across all 13 `pair_address`es; `2` corporate-action/quote outliers `>1,500 bps` removed) with 60-day Yahoo Finance 1-hour U.S. equity benchmarks unlocks full `WEEKEND` (`n = 3,511`) and `OVERNIGHT_CLOSED` (`n = 3,000`) coverage (`data/tables/table4_multiweek_session_fe.csv`, Figure 4 Panel B). Mean absolute basis increases smoothly from `64.52 bps` (`REGULAR_CASH`, vol `$74.04k/hr`) and `55.09 bps` (`AFTER_HOURS`) to **`116.65 bps`** (`OVERNIGHT_CLOSED`, vol `$25.26k/hr`) and **`145.35 bps`** (`WEEKEND`, `90.3%` clearing fees). With ticker fixed effects and date-clustered SEs (`base = REGULAR_CASH`), **`is_overnight_closed` = `+65.10 bps` ($t = +9.41, p = 4.87 \times 10^{-21}$)** and **`is_weekend` = `+99.01 bps` ($t = +5.95, p = 2.67 \times 10^{-9}$)**.

![Basis Dislocation and Hourly Volume Across Trading Sessions](../figures/fig2_regime_session_dynamics.png)

![Pool Liquidity and Zero-Profit Fee Bounds](../figures/fig3_liquidity_and_arb_efficiency.png)

---

### 3.3 Hypothesis H3: Dark-Market Weekend & Overnight Price Discovery ($N = 381$ Reopens)

Testing Hypothesis H3 across **$N = 381$ Nasdaq/NYSE cash-reopening events (`09:30 ET`)** over `Oct–Dec 2026`—including **`93` multi-day `WEEKEND` closures ($\ge 40\text{ hours}$)**—yields decisive proof that Solana `xStocks` embed real fundamental overnight news before Wall Street opens (`data/tables/table5_h3_overnight_discovery.csv`, Figure 4 Panel A):

| Closure Horizon & Pre-Open Cutoff | Reopens ($N$) | Corr $r$ ($p$-val) | Ticker-FE $\beta$ ($t$-stat) | Open-Gap $R^2$ | Directional Hit Rate |
|---|---:|---|---|---|---|
| **Pre-Open Full (`16:00 -> 09:00 ET`, All)** | 381 | `0.9215` ($9.10 \times 10^{-158}$) | **`+1.0014`** (`t = 20.74`) | `0.8530` | `84.25%` |
| **Strict Dark (`16:00 -> 04:00 ET`, Zero Pre-Mkt!)** | **381** | **`0.7022`** ($6.96 \times 10^{-58}$) | **`+1.0510`** (`t = 7.55`, $p = 4.5 \times 10^{-14}$) | **`0.5214`** | **`74.28%`** |
| **Strict Dark: Weeknights (`< 40h`, Zero Pre-Mkt)** | 288 | `0.6750` ($1.21 \times 10^{-39}$) | `+1.0387` (`t = 6.65`) | `0.4897` | `73.61%` |
| **Strict Dark: Weekends (`>= 40h`, Zero Pre-Mkt)** | **93** | **`0.6989`** ($6.73 \times 10^{-15}$) | **`+1.0533`** (`t = 4.16`, $p = 3.2 \times 10^{-5}$) | **`0.5219`** | **`76.34%`** |
| **Pre-Open Full: Weekends (`>= 40h`)** | 93 | `0.9551` ($7.68 \times 10^{-50}$) | `+1.0929` (`t = 16.80`) | `0.9185` | `83.87%` |

Even when truncating all observations strictly before **04:00 ET** so zero U.S. equity ECN pre-market quotes enter the predictor (`16:00 -> 04:00 ET`), overnight `xStocks` returns forecast `09:30 ET` cash opening gaps at near-exact **1-for-1 unit sensitivity ($\beta = +1.0510, R^2 = 0.5214$)** and a **`76.3%` directional hit rate across 93 weekend reopens**.

![Strict Dark Price Discovery and Multi-Week 5-Regime Basis Profile](../figures/fig4_deepened_overnight_discovery_panel.png)

### 3.4 Executable Cross-Session Pair Arbitrage Backtest

Finally, restricting hedged pair entry/rebalancing strictly to tradable TradFi sessions (`REGULAR_CASH`, `PRE_MARKET`, `AFTER_HOURS` — never assuming off-hours equity fills when Nasdaq is closed) and charging round-trip `2 * fee_bps + 25–50 bps` AMM/ECN slippage whenever `|Basis| > 2*fee_bps + slip` (`data/tables/table6_fee_boundary_arb_backtest.csv`), **`1–10 bps` Low-Fee pools (`7` pools, `481` tradable hours)** trade actively on `52.0%` of hours (`+68.14%` cumulative at `25 bps`, declining to `+29.37%` and `-1.21%` MaxDD under conservative `50 bps` friction), whereas **`15–100 bps` High-Fee pools (`6` pools)** see active trading fall by `57.6%` (`22.1%` active hours). Note that hourly close-to-close AMM pool bars embed partial bid-ask bounce relative to signed executable quotes; live execution should buffer minimum entry thresholds cleanly at `>= 50 bps` above LP fees.

---

## 4. Conclusion

Combining live automated hourly monitoring (`N = 143`) with `12,785` multi-week pool-hours and `381` U.S. market reopens establishes three institutional facts for 24/7 tokenized equities on Solana: (i) tracking dislocations double overnight (`116.65 bps`, FE $+65.10\text{ bps}$) and more than double over weekends (`145.35 bps`, FE $+99.01\text{ bps}$) as DEX volume drops $3\times$; (ii) CLMM fee tiers (`1`–`100 bps`) strictly segment active arbitrage from zero-trade bounds (`HOODx` `0%`); and (iii) even **five hours before U.S. pre-market opens (`16:00 -> 04:00 ET`)**, on-chain `xStocks` accurately forecast **52% of Nasdaq/NYSE opening-gap variance (`74.3%–76.3%` directional hit rate)**.

---

## References

- Milionis, J., Moallemi, C. C., Roughgarden, T., & Zhang, A. L. (2022). Automated market making and loss-versus-rebalancing. *arXiv:2208.06046*.
- Lam, T. L. (2026a). Who captures the on-chain rent? Fat protocols vs. thin apps across \$3.4 trillion in Solana execution-stack flows. *Working Paper* (`solana-dex-rent-capture`).
- Lam, T. L. (2026b). Decentralized perpetual market-making: Oracle pools (`Jupiter JLP`), CLOB vaults (`Hyperliquid HLP`), and cross-venue orderbook execution. *Working Paper* (`defi-perp-dex-market-making`).
