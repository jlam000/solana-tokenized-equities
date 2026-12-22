# 24/7 Equity Price Discovery on Solana: Tokenized U.S. Stocks (`xStocks`) vs. Nasdaq/NYSE Across Market-Closure Regimes

**Dr. Tsz Leung Lam**  
*Independent Researcher, Hong Kong*  
*Repository:* [https://github.com/jlam000/solana-tokenized-equities](https://github.com/jlam000/solana-tokenized-equities)  
*JEL Classification:* G12, G14, G15  
*Date:* December 22, 2026 *(Live Pilot Pipeline — Updating Through Dec 24–27 Christmas Closure)*

---

## Abstract

Real-world asset tokenization has brought continuously trading U.S. equities (`xStocks`) onto Solana decentralized exchanges (`Raydium` and `Orca`), allowing global investors to price single-name equities and ETFs 24/7—even when Nasdaq and NYSE cash and extended-hours sessions are closed. Using an automated hourly collector tracking 13 liquid `xStocks` concentrated-liquidity pools (`SPYx`, `QQQx`, `TSLAx`, `NVDAx`, `AAPLx`, `METAX`, `MSFTx`, `AMZNx`, `GOOGLx`, `COINx`, `MSTRx`, `CRCLx`, `HOODx`) matched against Yahoo Finance reference quotes and live Raydium v3 / Orca v2 pool fee tiers (`1.0` to `100.0 bps`), we present our initial pilot empirical baseline ($N = 65$ pool-hour observations across `REGULAR_CASH`, `PRE_MARKET`, `AFTER_HOURS`, and `OVERNIGHT_CLOSED` sessions ahead of the December 24–27 Christmas shutdown). Three preliminary microstructure findings stand out. First, on-chain trading activity drops nearly five-fold outside Wall Street hours (`$89.93k/hr` pool volume during `REGULAR_CASH` vs. `$16.93k`–`$19.39k/hr` off-hours), while absolute DEX-to-TradFi price dislocations double when traditional quotes go dark (`38.67 bps` in `REGULAR_CASH` and `32.11 bps` `AFTER_HOURS` vs. **`79.70 bps`** in `OVERNIGHT_CLOSED`, median `69.54 bps`). Second, concentrated-liquidity LP fee tiers vary by $100\times$ across contracts (`1.0 bps` on `SPYx` and `5.0 bps` on `GOOGLx` vs. `25.0 bps` on `MSTRx`/`AAPLx`/`AMZNx` and `100.0 bps` on `HOODx`), creating sharp no-arbitrage boundaries: low-fee liquid trackers (`SPYx` `+99.70 bps`, `MSFTx` `+72.03 bps`, `NVDAx` `+63.32 bps` net edge) routinely clear LP fees (`80%–100%` of observations), whereas high-fee pools (`HOODx` `-61.17 bps`, `AMZNx` `-14.54 bps`) remain locked inside profitable arbitrage bounds (`0%` fee-clearing observations). Third, the automated replication pipeline and GitHub Actions collector are engineered to accumulate continuous hourly snapshots across the December 24–27 U.S. holiday closure for full event-study reopening inference.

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

Every observation is captured live by `.github/workflows/collect_hourly.yml` (`scripts/01_collect_xstocks_hourly.py`), joining three public feeds at hourly UTC marks:
1. **DexScreener Solana Pairs (`api.dexscreener.com`):** Real-time USD price, pool liquidity (`USD`), 1h/24h trading volume, and hourly buy/sell counts across 13 primary `xStocks` (`SPYx`, `QQQx`, `TSLAx`, `NVDAx`, `AAPLx`, `METAX`, `MSFTx`, `AMZNx`, `GOOGLx`, `COINx`, `MSTRx`, `CRCLx`, `HOODx`).
2. **Raydium v3 & Orca v2 Pool Fee Tiers (`fee_bps`):** Exact pool swap fee tiers retrieved directly from on-chain DEX APIs (`1.0 bps` on `SPYx`, `5.0 bps` on `GOOGLx`, `10.0 bps` on `NVDAx`/`TSLAx`/`QQQx`/`CRCLx`/`MSFTx`, `15.0 bps` on `METAX`, `16.0 bps` on `COINx`, `25.0 bps` on `AAPLx`/`AMZNx`/`MSTRx`, `100.0 bps` on `HOODx`).
3. **Yahoo Finance Equity Reference & Eastern Time Regime Classifier:** Matches each pool against live/latest TradFi reference quotes (`tradfi_last_px`, `tradfi_reg_close_px`) and tags Eastern Time sessions (`REGULAR_CASH`, `PRE_MARKET`, `AFTER_HOURS`, `OVERNIGHT_CLOSED`, `WEEKEND`).

---

## 3. Pilot Baseline Empirical Findings ($N = 65$ Observations)

### 3.1 Cross-Sectional Universe, Fee Tiers, and Net Arbitrage Bounds (H2)

Table 1 reports mean liquidity, 24h volume, CLMM LP fee tiers, gross `|Basis|`, and net fee-adjusted arbitrage edge (`basis_net_of_fee_bps = |basis_vs_last_bps| - fee_bps`) across all 13 `xStocks` pools in our baseline sample ($N = 65$ pool-hours).

| Token | Underlying | DEX | Pool Liq (\$k) | 24h Vol (\$k) | LP Fee (`bps`) | Mean Abs. Basis (`bps`) | Max Abs. Basis (`bps`) | Net Edge (`bps`) | Clears Fee (%) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`SPYx`** | `SPY` | `raydium` | 255.7 | 784.0 | **1.0** | 100.70 | 112.60 | **+99.70** | **100.0%** |
| **`MSFTx`** | `MSFT` | `raydium` | 310.4 | 80.5 | 10.0 | 82.03 | 101.27 | **+72.03** | **100.0%** |
| **`NVDAx`** | `NVDA` | `raydium` | 2,408.8 | 2,261.9 | 10.0 | 73.32 | 242.00 | **+63.32** | **100.0%** |
| **`MSTRx`** | `MSTR` | `raydium` | 740.2 | 245.9 | 25.0 | 79.86 | 163.38 | +54.86 | 80.0% |
| **`COINx`** | `COIN` | `orca` | 152.4 | 141.8 | 16.0 | 66.49 | 155.60 | +50.49 | 40.0% |
| **`CRCLx`** | `CRCL` | `raydium` | 2,643.3 | 1,443.9 | 10.0 | 56.17 | 135.40 | +46.17 | 40.0% |
| **`GOOGLx`** | `GOOGL` | `orca` | 159.3 | 304.5 | **5.0** | 42.02 | 69.82 | +37.02 | **100.0%** |
| **`QQQx`** | `QQQ` | `raydium` | 2,349.4 | 271.0 | 10.0 | 40.58 | 57.47 | +30.58 | 80.0% |
| **`METAX`** | `META` | `raydium` | 323.1 | 228.0 | 15.0 | 42.22 | 69.26 | +27.22 | **100.0%** |
| **`TSLAx`** | `TSLA` | `raydium` | 2,038.1 | 880.9 | 10.0 | 24.39 | 97.80 | +14.39 | 40.0% |
| **`AAPLx`** | `AAPL` | `raydium` | 231.8 | 66.9 | 25.0 | 34.50 | 66.57 | +9.50 | 80.0% |
| **`AMZNx`** | `AMZN` | `raydium` | 426.5 | 25.6 | 25.0 | 10.46 | 21.47 | **-14.54** | **0.0%** |
| **`HOODx`** | `HOOD` | `raydium` | 924.5 | 5.2 | **100.0** | 38.83 | 63.06 | **-61.17** | **0.0%** |

Look closely at the arbitrage economics revealed in Figure 1: headline gross basis can mislead traders dramatically if pool LP fees are ignored. `HOODx` holds nearly \$1M in pool liquidity (`$924.5k`) and averages `38.83 bps` absolute dislocation—larger than `TSLAx` (`24.39 bps`) or `AAPLx` (`34.50 bps`). Yet because `HOODx` deploys a `100.0 bps` CLMM pool fee tier, **0.0% of observed bars clear the LP fee** (`-61.17 bps` net edge), explaining why its 24h volume sits near zero (`$5.2k`). Conversely, `NVDAx` (`10 bps` fee, `$2.41M` pool) and `SPYx` (`1 bps` fee) actively clear swap fees across 100% of pilot bars (`+63.32` and `+99.70 bps` mean net edge before cross-venue hedge execution costs).

![Gross Basis vs. CLMM Pool Fee Tiers and Net Arbitrage Edge](../figures/fig1_basis_vs_fee_tiers.png)

---

### 3.2 U.S. Trading-Session Regimes and Determinants (H1)

Table 2 and Figure 2 contrast pricing efficiency and trading intensity across all four U.S. equity trading sessions captured to date:

| U.S. Equity Session | $N$ Obs | Mean Signed Basis (`bps`) | Mean Abs. Basis (`bps`) | Median Abs. Basis (`bps`) | Mean Net Edge (`bps`) | Clears Fee (%) | Mean 1h Vol (\$k) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`REGULAR_CASH` (09:30–16:00 ET)** | 13 | +21.75 | 38.67 | 26.88 | +18.51 | 53.8% | **89.93** |
| **`PRE_MARKET` (04:00–09:30 ET)** | 13 | +31.08 | 35.80 | 30.57 | +15.65 | 61.5% | 16.93 |
| **`AFTER_HOURS` (16:00–20:00 ET)** | 13 | +21.62 | 32.11 | 25.19 | +11.95 | 53.8% | 19.39 |
| **`OVERNIGHT_CLOSED` (20:00–04:00 ET)** | **26** | +16.04 | **79.70** | **69.54** | **+59.55** | **80.8%** | 17.23 |

1. **Volume Drops $5\times$ Off-Hours While Basis Doubles:** Average hourly pool volume peaks at \$89.93k during `REGULAR_CASH` and compresses to \$16.93k–\$19.39k across extended and overnight windows. Simultaneously, mean absolute basis jumps from `32.11–38.67 bps` (when Nasdaq/NYSE or ECN quotes update continuously) to **`79.70 bps`** (`69.54 bps` median) during `OVERNIGHT_CLOSED`, raising fee-clearing dislocations from `53.8%` to `80.8%`.
2. **Preliminary HC3 Regression & Liquidity Plot (Table 3 & Figure 3):** In our initial pilot OLS regression (`|basis_vs_last_bps|` on `fee_bps`, `ln(liq)`, `off_hours`, and `vol_h1_k`), `off_hours` enters positively (`+20.97 bps`, HC3 SE `= 15.06`, $t = +1.39$, $N = 65$, $R^2 = 0.0468$). While statistical precision awaits multi-day accumulation through the December 24–27 Christmas closure, the directional contrast already matches theoretical H1 predictions cleanly.

![Basis Dislocation and Hourly Volume Across Trading Sessions](../figures/fig2_regime_session_dynamics.png)

![Pool Liquidity and Zero-Profit Fee Bounds](../figures/fig3_liquidity_and_arb_efficiency.png)

---

## 4. Roadmap Through Christmas 2026 & Conclusion

This repository is live and self-updating. Once GitHub Actions completes continuous hourly snapshots across the December 24–27 Christmas U.S. exchange holiday, executing `python run_all.py` automatically recomputes Tables 1–3, refreshes Figures 1–3, and unlocks full event-study tests of **Hypothesis H3** (whether dark-market holiday `xStocks` returns predict Monday Dec 28 Nasdaq/NYSE open gaps).

---

## References

- Milionis, J., Moallemi, C. C., Roughgarden, T., & Zhang, A. L. (2022). Automated market making and loss-versus-rebalancing. *arXiv:2208.06046*.
- Lam, T. L. (2026a). Who captures the on-chain rent? Fat protocols vs. thin apps across \$3.4 trillion in Solana execution-stack flows. *Working Paper* (`solana-dex-rent-capture`).
- Lam, T. L. (2026b). Decentralized perpetual market-making: Oracle pools (`Jupiter JLP`), CLOB vaults (`Hyperliquid HLP`), and cross-venue orderbook execution. *Working Paper* (`defi-perp-dex-market-making`).
