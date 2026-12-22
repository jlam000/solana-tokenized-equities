"""
Step 2 (Paper #8): Econometric & arbitrage-band analysis of 24/7 tokenized U.S. equities
on Solana (xStocks) vs. Nasdaq/NYSE reference quotes across market-closure regimes.
Re-runnable as data/archive/xstocks_hourly.csv grows across Dec 24-27 and beyond.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_CSV = ROOT / "data" / "archive" / "xstocks_hourly.csv"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
PROC_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)


def run_analysis() -> None:
    df = pd.read_csv(ARCHIVE_CSV)
    # Map known static CLMM fee_bps per pair_address back to earlier pre-upgrade rows if missing
    fee_lookup = df.dropna(subset=["fee_bps"]).groupby("pair_address")["fee_bps"].last().to_dict()
    df["fee_bps_filled"] = df["fee_bps"].fillna(df["pair_address"].map(fee_lookup))
    df["abs_basis_bps"] = df["basis_vs_last_bps"].abs()
    df["net_edge_bps"] = df["abs_basis_bps"] - df["fee_bps_filled"]
    df["clears_lp_fee"] = (df["net_edge_bps"] > 0).astype(float)
    df["off_hours"] = (df["ny_session"] != "REGULAR_CASH").astype(float)
    df["ln_liq"] = np.log(df["dex_liq_usd"].clip(lower=1.0))
    df["vol_h1_k"] = df["vol_h1_usd"] / 1000.0
    df.to_csv(PROC_DIR / "xstocks_analysis_panel.csv", index=False)

    # Table 1: Ticker-level Microstructure & Fee-Bounded Arbitrage Table
    t1 = df.groupby("xstock", as_index=False).agg(
        equity=("equity", "first"),
        dex_id=("dex_id", "first"),
        n_obs=("dex_price_usd", "count"),
        mean_liq_k=("dex_liq_usd", lambda s: round(float(s.mean() / 1e3), 1)),
        mean_vol24_k=("vol_h24_usd", lambda s: round(float(s.mean() / 1e3), 1)),
        fee_bps=("fee_bps_filled", "mean"),
        mean_abs_basis_bps=("abs_basis_bps", "mean"),
        max_abs_basis_bps=("abs_basis_bps", "max"),
        mean_net_edge_bps=("net_edge_bps", "mean"),
        pct_clears_fee=("clears_lp_fee", lambda s: round(float(s.mean() * 100.0), 1)),
    ).sort_values("mean_net_edge_bps", ascending=False)
    for c in ["fee_bps", "mean_abs_basis_bps", "max_abs_basis_bps", "mean_net_edge_bps"]:
        t1[c] = t1[c].round(2)
    t1.to_csv(TAB_DIR / "table1_universe_fee_bounds.csv", index=False)

    # Table 2: Market-Session Regime Comparison (Regular vs Pre-Market vs After-Hours vs Overnight/Weekend)
    order = ["REGULAR_CASH", "PRE_MARKET", "AFTER_HOURS", "OVERNIGHT_CLOSED", "WEEKEND"]
    t2 = df.groupby("ny_session", as_index=False).agg(
        n_obs=("dex_price_usd", "count"),
        mean_signed_basis_bps=("basis_vs_last_bps", "mean"),
        mean_abs_basis_bps=("abs_basis_bps", "mean"),
        med_abs_basis_bps=("abs_basis_bps", "median"),
        mean_net_edge_bps=("net_edge_bps", "mean"),
        pct_clears_fee=("clears_lp_fee", lambda s: round(float(s.mean() * 100.0), 1)),
        mean_vol_h1_k=("vol_h1_usd", lambda s: round(float(s.mean() / 1e3), 2)),
    )
    t2["sort_k"] = t2["ny_session"].map({k: i for i, k in enumerate(order)}).fillna(99)
    t2 = t2.sort_values("sort_k").drop(columns=["sort_k"])
    for c in ["mean_signed_basis_bps", "mean_abs_basis_bps", "med_abs_basis_bps", "mean_net_edge_bps"]:
        t2[c] = t2[c].round(2)
    t2.to_csv(TAB_DIR / "table2_session_regime_basis.csv", index=False)

    # Table 3: HC3 Microstructure Determinants of |Basis|
    sub = df.dropna(subset=["abs_basis_bps", "fee_bps_filled", "ln_liq", "off_hours", "vol_h1_k"]).copy()
    X = sm.add_constant(sub[["fee_bps_filled", "ln_liq", "off_hours", "vol_h1_k"]])
    mod = sm.OLS(sub["abs_basis_bps"], X).fit(cov_type="HC3")
    reg_rows = []
    for var in mod.params.index:
        reg_rows.append({
            "variable": var,
            "coef": round(float(mod.params[var]), 3),
            "se_hc3": round(float(mod.bse[var]), 3),
            "t_hc3": round(float(mod.tvalues[var]), 2),
            "p_hc3": round(float(mod.pvalues[var]), 4),
            "n": int(mod.nobs),
            "r2": round(float(mod.rsquared), 4),
        })
    t3 = pd.DataFrame(reg_rows)
    t3.to_csv(TAB_DIR / "table3_basis_determinants_ols.csv", index=False)

    print("=== TABLE 1: xSTOCKS UNIVERSE, FEE TIERS & NET ARBITRAGE EDGES ===")
    print(t1.to_string(index=False))
    print("\n=== TABLE 2: BASIS & VOLUME ACROSS U.S. EQUITY TRADING SESSIONS ===")
    print(t2.to_string(index=False))
    print("\n=== TABLE 3: DETERMINANTS OF |BASIS| (HC3 OLS) ===")
    print(t3.to_string(index=False))


if __name__ == "__main__":
    run_analysis()
