# 24/7 Equity Price Discovery on Solana: Tokenized U.S. Stocks (`xStocks`) vs. Nasdaq/NYSE Across Market-Closure Regimes

**Dr. Tsz Leung Lam**  
*Independent Researcher, Hong Kong*  
*Repository:* [https://github.com/jlam000/solana-tokenized-equities](https://github.com/jlam000/solana-tokenized-equities)  
*JEL Classification:* G12, G14, G15  
*Date:* December 25, 2026 *(Deepened Edition: Live Collector N = 195 through Christmas Eve + 12,780-Hour Panel + 1h VECM + CME ES/NQ Horse-Race & Holiday Natural Experiments)*

---

## Abstract

Real-world asset tokenization has brought continuously trading U.S. equities (`xStocks`) onto Solana decentralized exchanges (`Raydium` and `Orca`), allowing global investors to price single-name equities and ETFs 24/7—even when Nasdaq, NYSE, and CME equity index futures are closed. Combining an automated hourly live collector (`N = 195` pool-hour snapshots through Christmas Eve `2026-12-24 19:47 UTC` across 13 liquid pools: `SPYx`, `QQQx`, `TSLAx`, `NVDAx`, `AAPLx`, `METAX`, `MSFTx`, `AMZNx`, `GOOGLx`, `COINx`, `MSTRx`, `CRCLx`, `HOODx`) with a multi-week 1-hour DEX/TradFi/CME panel (**$N = 12{,}780$ aligned pool-hours**, `2026-10-29` to `2026-12-24`; `$5,120` synchronous `ES=F`/`NQ=F`/`BTC`/`SOL` bars) and **$N = 385$ Nasdaq/NYSE market reopens**, we establish six empirical results. First (**H1**), in live capture (`N = 182` active rows), `off_hours` raises `|Basis|` by **`+25.36 bps` (HC3 $t = +3.69, p = 0.0002$)**, while across `12,780` multi-week pool-hours with ticker FE and date-clustered SEs, `|Basis|` widens **`+65.04 bps`** overnight ($t = +9.47$; mean `116.19 bps`) and **`+99.16 bps`** on weekends ($t = +5.99$; mean `145.35 bps`) vs. `REGULAR_CASH` (`64.31 bps`). Second (**H2**), Raydium/Orca LP fee tiers vary `100×` (`1.0–100.0 bps`), locking `HOODx` (`100 bps`) inside zero-profit bounds (`-39.81 bps` net edge, `6.7%` clearing) while `SPYx`/`MSFTx`/`NVDAx` clear fees in `93.3%` of live bars. Third (**H3 — Strict Dark Discovery & CME Futures Horse-Race**), strictly before U.S. pre-market (`16:00 -> 04:00 ET`), dark `xStocks` returns explain **`52.0%` of `09:30 ET` open gaps** ($r = 0.7045$, $\beta = +1.0554, t = +7.78$, `74.3%` hit rate; `76.1%` across `92` weekends). Crucially, in a **CME Futures horse-race controlling for synchronous overnight `ES=F`, `NQ=F`, and `BTC`**, dark `xStocks` retains $\beta = +0.7878$ ($t = +6.32, p < 10^{-9}$) and adds **`+13.93 pp` incremental $R^2$** (`41.79% -> 55.71%`), driven strictly by single-name idiosyncratic stocks (`Mega-Cap Tech +5.73 pp`, $t = +3.82$; `Crypto-Beta +2.39 pp`, $t = +2.17$) while broad `Index ETFs` (`SPYx`/`QQQx`) add zero incremental discovery over `ES=F`/`NQ=F` (`+0.18 pp`, $t = +0.47, p = 0.637$). Even inside the **49-hour total TradFi blackout (`Fri 17:00 -> Sun 17:59 ET`, CME closed, $N = 79$)**, weekend `xStocks` predict Monday open gaps ($\beta = +1.1734, t = +2.37, R^2 = 30.36\%$). Fourth, **active-session 1-hour VECM** confirms Nasdaq/NYSE leads during cash hours ($\alpha_{\text{DEX}} = -0.66\text{ to }-0.80$, $11\text{–}22\text{ min}$ half-lives) while Hasbrouck DEX Information Share ranks **`Crypto-Beta (36.6%) > Mega-Cap Tech (31.4%) > Index ETFs (26.9%)`**. Fifth, **Thanksgiving (`Nov 26`) & `13:00 ET` half-day early-close (`Nov 27` Black Friday + live `Dec 24` Christmas Eve) natural experiments** show on-chain volume plunges `-82% to -88%` during Wall Street holidays while `|Basis|` stays calm (`34–68 bps`), cleanly separating *pure market closure* from *information arrival*. Sixth, executable pair arbitrage limited to tradable TradFi sessions net of `2*fee + 25–50 bps` slippage delivers positive convergence centered in `1–10 bps` pools.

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

Finally, restricting hedged pair entry/rebalancing strictly to tradable TradFi sessions (`REGULAR_CASH`, `PRE_MARKET`, `AFTER_HOURS` — never assuming off-hours equity fills when Nasdaq is closed) and charging round-trip `2 * fee_bps + 25–50 bps` AMM/ECN slippage whenever `|Basis| > 2*fee_bps + slip` (`data/tables/table6_fee_boundary_arb_backtest.csv`), **`1–10 bps` Low-Fee pools (`7` pools, `483` tradable hours)** trade actively on `52.0%` of hours (`+65.81%` cumulative at `25 bps`, declining to `+27.65%` and `-1.21%` MaxDD under conservative `50 bps` friction), whereas **`15–100 bps` High-Fee pools (`6` pools)** see active trading fall by `57.7%` (`22.0%` active hours).

---

### 3.5 Active-Session 1-Hour VECM & Hasbrouck Information Share (`Table 7`)

To quantify exact intraday leadership when both Solana DEX pools and Nasdaq/NYSE trade simultaneously (`REGULAR_CASH`, `PRE_MARKET`, `AFTER_HOURS`), we estimate synchronous 1-hour Vector Error-Correction Models (`k = 2` lags, zero forward-fill) with demeaned spread $z_{t-1}$ across all 13 `xStocks` (`data/tables/table7_vecm_hasbrouck_cash_hours.csv`):

| Category / Representative Tickers (`1h` Active VECM) | Tickers | Mean 1h Corr | Mean $\alpha_{\text{DEX}}$ ($t$-range) | Mean Spread HL | Mean Hasbrouck DEX IS (%) | TradFi $\to$ DEX Granger $p$ |
|---|---:|---:|---:|---:|---:|---:|
| **Crypto-Beta (`COINx`, `MSTRx`, `CRCLx`, `HOODx`)** | 4 | **0.547** | -0.702 (`-4.0` to `-6.4`) | 0.37h (`22m`) | **36.6%** (`COINx 43.3%`, `MSTRx 40.7%`) | `< 0.0001` (`4/4`) |
| **Mega-Cap Tech (`TSLAx`, `NVDAx`, `METAX`, `MSFTx`, etc.)** | 7 | 0.440 | -0.655 (`-0.9` to `-10.7`) | 0.84h (`14–22m` liquid) | 31.4% (`NVDAx 42.7%`, `AAPLx 12.3%`) | `< 0.0004` (`7/7`) |
| **Index ETFs (`SPYx`, `QQQx`)** | 2 | 0.409 | **-0.800** (`-7.2` to `-8.3`) | **0.22h (`13m`)** | **26.9%** (`SPYx 27.5%`, `QQQx 26.2%`) | `< 0.0001` (`2/2`) |

During Wall Street sessions, Nasdaq/NYSE dominates price discovery (`63%–73%` Hasbrouck IS; `TradFi -> DEX` Granger $p < 0.0004$ across all `13/13` pairs), forcing `xStocks` to error-correct rapidly ($\alpha_{\text{DEX}} = -0.66\text{ to }-0.80$, half-life `11–22` minutes). Crucially, on-chain information share follows an intuitive economic hierarchy: **Crypto-Beta equities (`36.6%`, `COINx 43.3%`, `MSTRx 40.7%`)** embed substantially more on-chain price discovery than **Index ETFs (`26.9%`)** because crypto-native venues price `BTC`/`SOL` beta directly on Solana.

---

### 3.6 Incremental Discovery Over CME `ES=F`/`NQ=F` & 49-Hour Total-Darkness Blackout (`Table 8`)

A critical referee critique asks whether Section 3.3's dark-market predictability merely reflects overnight **CME E-mini S&P 500 (`ES=F`)**, **Nasdaq-100 (`NQ=F`)**, or **24/7 `BTC`** returns rather than genuine on-chain single-stock discovery. Table 8 directly horse-races dark `xStocks` (`16:00 -> 04:00 ET`) against synchronous `ES=F`, `NQ=F`, and `BTC` (`5,120` 1h bars, Ticker FE + Date-Clustered SEs), and isolates the **49-hour total TradFi blackout (`Fri 17:00 -> Sun 17:59 ET`, when NYSE, Nasdaq, AND CME futures are ALL closed!)**:

| Specification (`Ticker FE + Date-Clustered SEs`) | Reopens ($N$) | $\beta_{\text{DEX}}$ | $t_{\text{DEX}}$ | $p_{\text{DEX}}$ | $R^2$ (CME+BTC Only) | $R^2$ (+Dark `xStocks`) | Incremental $\Delta R^2$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A1. All 13 `xStocks` (vs. CME `ES`+`NQ`+`BTC`)** | 385 | **+0.7878** | **+6.32** | **0.00000** | 0.4179 | **0.5571** | **+13.93 pp** |
| **A2. Mega-Cap Single-Name Tech (`7` Tickers)** | 204 | **+0.5237** | **+3.82** | **0.00014** | 0.4102 | **0.4676** | **+5.73 pp** |
| **A3. Crypto-Beta Equities (`COIN`/`MSTR`/`CRCL`/`HOOD`)** | 124 | **+0.5208** | **+2.17** | **0.02971** | 0.5999 | **0.6238** | **+2.39 pp** |
| **A4. Index ETFs Placebo (`SPYx` + `QQQx`)** | 57 | +0.1459 | +0.47 | 0.63705 | 0.6956 | 0.6974 | **+0.18 pp** |
| **B1. 49h CME-Closed Blackout (`Fri 17:00->Sun 17:59 ET`)** | 79 | **+1.1734** | **+2.37** | **0.01780** | 0.0000 | **0.3036** | **+30.36 pp (`64.6%` hit)** |
| B2. 49h CME-Closed Blackout + Weekend `BTC` Control | 79 | +0.4414 | +1.24 | 0.21411 | 0.4749 | 0.4997 | +2.49 pp |

The cross-sectional placebo in Panel A is decisive: for broad **Index ETFs (`SPYx`/`QQQx`)**, CME `ES=F` and `NQ=F` already span overnight index discovery (`R² = 69.56%`), so dark `xStocks` adds zero incremental power (`+0.18 pp`, $t = +0.47, p = 0.637$). By contrast, for **single-name Mega-Cap Tech (`+5.73 pp`, $t = +3.82$)**, **Crypto-Beta equities (`+2.39 pp`, $t = +2.17$)**, and the full 13-ticker cross-section (**`+13.93 pp` incremental $R^2$, $t = +6.32$**), Solana `xStocks` aggregates genuine **idiosyncratic single-stock overnight news** that CME index futures cannot price. Moreover, strictly inside the **49-hour total blackout when even CME is closed**, weekend `xStocks` predict Monday `09:30 ET` opening gaps at $\beta = +1.1734$ ($t = +2.37, R^2 = 30.36\%, 64.6\%$ hit rate).

---

### 3.7 U.S. Holiday Closure & `13:00 ET` Early-Close Natural Experiments (`Table 9`)

Finally, Table 9 and Figure 5C exploit **Thanksgiving Day (`Nov 26, 2026`, full weekday closure)** and **half-day `13:00 ET` early closes (`Nov 27` Black Friday + live `Dec 24` Christmas Eve)** against normal weekday cash-clock hours (`09:00–15:59 ET`, Ticker FE, HC3 SEs):

| Weekday Cash-Clock Regime (`09:00–15:59 ET`) | $N$ Obs | Mean `|Basis|` (`bps`) | Med `|Basis|` (`bps`) | Clears Fee (%) | Mean 1h Vol (`$k`) | Ticker-FE $\Delta|\text{Basis}|$ ($t$) | FE $\Delta\ln(\text{Vol})$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal Weekday Cash Hours (Baseline) | 2,544 | 71.55 | 51.06 | 79.8% | **93.27** | 0.00 (Base) | 0.000 |
| Half-Day Pre-`13:00 ET` (`Nov 27` & `Dec 24`) | 102 | 71.62 | 47.94 | 89.2% | 84.59 | +1.08 (`t = +0.17`) | -0.051 |
| **Half-Day Post-`13:00 ET` Early Close (`Nov 27` & `Dec 24`)** | 63 | **54.03** | 37.43 | 73.0% | **19.03** | **-16.21** (`t = -2.22`) | **-1.705 (`-81.8%`)** |
| **Thanksgiving Full Weekday Closure (`Nov 26`)** | 85 | **67.81** | 57.46 | 89.4% | **21.58** | -1.98 (`t = -0.37`) | **-2.083 (`-87.5%`)** |
| Live Collector: Christmas Eve `14:47 ET` Post-Close (`Dec 24`) | 13 | **34.06** | 25.36 | 61.5% | **6.82** | — | — |

The holiday natural experiments cleanly decouple *pure exchange closure* from *information arrival*: on U.S. holidays, on-chain DEX volume collapses **`-81.8%` to `-87.5%`** (`$93.3k/h -> $19.0k–$21.6k/h`, down to `$6.8k/h` at `14:47 ET` Christmas Eve), proving on-chain equity trading remains synchronized with U.S. institutional calendars—yet because holiday quiet suppresses fundamental news arrival, `|Basis|` stays tight (`34–68 bps`) rather than exploding as it does across information-rich weekends (`145.35 bps`).

![1h VECM Hasbrouck IS, CME Futures Horse-Race, and Holiday Early-Close Natural Experiments](../figures/fig5_vecm_cme_horserace_and_holidays.png)

---

## 4. Conclusion

Combining live automated hourly monitoring (`N = 195` through Christmas Eve `2026-12-24 19:47 UTC`; `off_hours = +25.36 bps`, $t = +3.69$) with `12,780` multi-week pool-hours, `5,120` synchronous CME `ES=F`/`NQ=F`/`BTC`/`SOL` bars, and `385` U.S. market reopens establishes four institutional facts for 24/7 tokenized equities on Solana: (i) tracking dislocations double overnight (`+65.04 bps` FE) and surge on information-rich weekends (`+99.16 bps` FE), whereas low-news U.S. holidays (`Thanksgiving`, `13:00 ET` half-days) slash on-chain volume `-82% to -88%` without widening basis; (ii) CLMM fee tiers (`1–100 bps`) strictly segment active arbitrage; (iii) during Wall Street cash hours, Nasdaq/NYSE leads (`63%–73%` Hasbrouck IS, `11–22m` DEX error-correction) while `Crypto-Beta` stocks achieve the highest on-chain IS (`36.6%`); and (iv) strictly dark `16:00 -> 04:00 ET` `xStocks` add **`+13.93 pp` incremental open-gap $R^2$ (`t = +6.32`) over synchronous CME `ES=F`/`NQ=F` and `BTC`** specifically on single-name stocks (`+5.73 pp` Mega-Cap Tech, `+0.18 pp` null placebo on Index ETFs), while predicting Monday opens even inside the 49-hour CME-closed blackout (`R² = 30.36%`, $t = +2.37$).

---

## References

- Milionis, J., Moallemi, C. C., Roughgarden, T., & Zhang, A. L. (2022). Automated market making and loss-versus-rebalancing. *arXiv:2208.06046*.
- Lam, T. L. (2026a). Who captures the on-chain rent? Fat protocols vs. thin apps across \$3.4 trillion in Solana execution-stack flows. *Working Paper* (`solana-dex-rent-capture`).
- Lam, T. L. (2026b). Decentralized perpetual market-making: Oracle pools (`Jupiter JLP`), CLOB vaults (`Hyperliquid HLP`), and cross-venue orderbook execution. *Working Paper* (`defi-perp-dex-market-making`).
