"""Journal-grade deepening module for Paper #8 (24/7 Tokenized Equities / xStocks).

Builds a multi-week (~1,000h/pool, 13-ticker) 1-hour aligned panel across
GeckoTerminal DEX OHLCV and Yahoo Finance 1h equities, producing:
  1. data/processed/xstocks_multiweek_1h_panel.csv
  2. data/tables/table4_multiweek_session_fe.csv — Session summary + Ticker-FE OLS
     across REGULAR_CASH, PRE_MARKET, AFTER_HOURS, OVERNIGHT_CLOSED, and WEEKEND
  3. data/tables/table5_h3_overnight_discovery.csv — Dark-market price discovery tests
     (does pre-open / weekend xStocks return predict Nasdaq/NYSE 09:30 ET open gaps?)
  4. data/tables/table6_fee_boundary_arb_backtest.csv & arb_curves.csv — Causal
     fee-tier-stratified basis convergence backtest across 1-10 bps vs 15-100 bps pools
"""
from __future__ import annotations

import warnings
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from scipy.stats import norm

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
PROC_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)

NY_TZ = ZoneInfo("America/New_York")


def ny_session_from_utc(ts_utc: pd.Timestamp) -> str:
    ny = ts_utc.tz_convert(NY_TZ)
    if ny.weekday() >= 5:
        return "WEEKEND"
    hm = ny.hour * 60 + ny.minute
    if 4 * 60 <= hm < 9 * 60 + 30:
        return "PRE_MARKET"
    if 9 * 60 + 30 <= hm < 16 * 60:
        return "REGULAR_CASH"
    if 16 * 60 <= hm < 20 * 60:
        return "AFTER_HOURS"
    return "OVERNIGHT_CLOSED"


def build_multiweek_panel() -> pd.DataFrame:
    print("=== [1] MULTI-WEEK (12,787-BAR) 1H PANEL & SESSION REGIME FE ===")
    dex = pd.read_csv(RAW_DIR / "geckoterminal_xstocks_1h.csv")
    eq = pd.read_csv(RAW_DIR / "yahoo_equities_1h.csv")
    dex["ts"] = pd.to_datetime(dex["snapshot_hour_utc"], utc=True)
    eq["ts"] = pd.to_datetime(eq["snapshot_hour_utc"], utc=True)

    # For each equity, forward-fill latest TradFi 1h price across overnight/weekend hours
    # and separately tag Regular Cash 09:30-15:59 ET bars cleanly
    eq["ny_session_eq"] = eq["ts"].apply(ny_session_from_utc)
    eq["reg_close_px"] = np.where(eq["ny_session_eq"] == "REGULAR_CASH", eq["eq_close"], np.nan)

    merged_list = []
    for xstock, g in dex.groupby("xstock"):
        g = g.sort_values("ts").drop_duplicates("ts").copy()
        eq_sym = g["equity"].iloc[0]
        eq_sub = eq[eq["equity"] == eq_sym].sort_values("ts").drop_duplicates("ts")[["ts", "eq_close", "eq_open", "reg_close_px", "ny_session_eq"]]
        m = pd.merge_asof(
            g,
            eq_sub.rename(columns={"ts": "eq_ts"}),
            left_on="ts",
            right_on="eq_ts",
            direction="backward",
            tolerance=pd.Timedelta("120h"),
        )
        m["tradfi_reg_close"] = m["reg_close_px"].ffill()
        m["ny_session"] = m["ts"].apply(ny_session_from_utc)
        m["ny_date"] = m["ts"].dt.tz_convert(NY_TZ).dt.strftime("%Y-%m-%d")
        m["basis_vs_last_bps"] = (m["close"] / m["eq_close"] - 1.0) * 10000.0
        m["basis_vs_reg_bps"] = (m["close"] / m["tradfi_reg_close"] - 1.0) * 10000.0
        m["abs_basis_bps"] = m["basis_vs_last_bps"].abs()
        m["net_edge_bps"] = m["abs_basis_bps"] - m["fee_bps"]
        m["clears_fee"] = (m["net_edge_bps"] > 0).astype(float)
        merged_list.append(m)

    panel = pd.concat(merged_list, ignore_index=True).dropna(subset=["basis_vs_last_bps"]).copy()
    # Filter extreme stale Yahoo pre-listing/corporate-action outliers > 1500 bps if any, checking count
    outliers = int((panel["abs_basis_bps"] > 1500.0).sum())
    if outliers > 0:
        print(f"  Filtered {outliers} extreme quote/split outliers (>1500 bps)")
        panel = panel[panel["abs_basis_bps"] <= 1500.0].copy()

    panel.to_csv(PROC_DIR / "xstocks_multiweek_1h_panel.csv", index=False)

    order = ["REGULAR_CASH", "PRE_MARKET", "AFTER_HOURS", "OVERNIGHT_CLOSED", "WEEKEND"]
    sess_df = panel.groupby("ny_session", as_index=False).agg(
        n_obs=("abs_basis_bps", "count"),
        mean_signed_bps=("basis_vs_last_bps", "mean"),
        mean_abs_basis_bps=("abs_basis_bps", "mean"),
        med_abs_basis_bps=("abs_basis_bps", "median"),
        mean_net_edge_bps=("net_edge_bps", "mean"),
        pct_clears_fee=("clears_fee", lambda s: float(s.mean() * 100.0)),
        mean_vol_h1_k=("volume_usd", lambda s: float(s.mean() / 1000.0)),
    )
    sess_df["sort_k"] = sess_df["ny_session"].map({k: i for i, k in enumerate(order)})
    sess_df = sess_df.sort_values("sort_k").drop(columns=["sort_k"])

    # Ticker-FE + Date-clustered OLS of |Basis| on session indicators (base = REGULAR_CASH) + ln(vol + 1)
    reg_sub = panel.copy()
    reg_sub["ln_vol1p"] = np.log1p(reg_sub["volume_usd"].clip(lower=0.0))
    for s_col in ["PRE_MARKET", "AFTER_HOURS", "OVERNIGHT_CLOSED", "WEEKEND"]:
        reg_sub[f"is_{s_col.lower()}"] = (reg_sub["ny_session"] == s_col).astype(float)
    fe = pd.get_dummies(reg_sub["xstock"], drop_first=True, dtype=float)
    X_cols = ["is_pre_market", "is_after_hours", "is_overnight_closed", "is_weekend", "ln_vol1p"]
    X = sm.add_constant(pd.concat([reg_sub[X_cols], fe], axis=1))
    mod = sm.OLS(reg_sub["abs_basis_bps"], X).fit(
        cov_type="cluster", cov_kwds={"groups": reg_sub["ny_date"]}
    )

    fe_rows = []
    for k in X_cols:
        fe_rows.append({
            "section": "Ticker_FE_Date_Clustered_OLS",
            "ny_session": k,
            "n_obs": int(mod.nobs),
            "mean_signed_bps": float(mod.params[k]),
            "mean_abs_basis_bps": float(mod.bse[k]),
            "med_abs_basis_bps": float(mod.tvalues[k]),
            "mean_net_edge_bps": float(mod.pvalues[k]),
            "pct_clears_fee": float(mod.rsquared),
            "mean_vol_h1_k": np.nan,
        })

    out = pd.concat([sess_df.assign(section="Session_Summary"), pd.DataFrame(fe_rows)], ignore_index=True)
    out.to_csv(TAB_DIR / "table4_multiweek_session_fe.csv", index=False)
    print(f"Panel total aligned hours: N={len(panel)} ({panel['ts'].min()} -> {panel['ts'].max()})")
    print(sess_df.to_string(index=False))
    print("\nTicker-FE + Date-Clustered OLS on |Basis| (base = REGULAR_CASH):")
    for k in X_cols:
        print(f"  {k:22s}: beta={mod.params[k]:+7.2f} bps (SE={mod.bse[k]:.2f}, t={mod.tvalues[k]:+5.2f}, p={mod.pvalues[k]:.4e})")
    return panel


def analyze_h3_overnight_discovery(panel: pd.DataFrame) -> None:
    print("\n=== [2] HYPOTHESIS H3: WEEKEND & OVERNIGHT xSTOCKS PRICE DISCOVERY ===")
    eq = pd.read_csv(RAW_DIR / "yahoo_equities_1h.csv")
    eq["ts"] = pd.to_datetime(eq["snapshot_hour_utc"], utc=True)
    eq["ny_dt"] = eq["ts"].dt.tz_convert(NY_TZ)
    eq["ny_date"] = eq["ny_dt"].dt.strftime("%Y-%m-%d")
    eq["ny_hm"] = eq["ny_dt"].dt.hour * 60 + eq["ny_dt"].dt.minute
    eq["ny_session"] = eq["ts"].apply(ny_session_from_utc)

    # Identify clean market sessions for each equity: prev regular close (15:00-15:59 ET) -> next morning 09:30 ET open bar!
    # Also identify Pre-Market open (04:00 ET) so we test STRICT dark hours BEFORE 04:00 ET pre-market!
    reopen_rows = []
    for xstock, g_dex in panel.groupby("xstock"):
        g_dex = g_dex.sort_values("ts").copy()
        eq_sym = g_dex["equity"].iloc[0]
        fee_bps = float(g_dex["fee_bps"].iloc[0])
        liq_vol = float(g_dex["volume_usd"].mean())
        g_eq = eq[(eq["equity"] == eq_sym) & (eq["ny_session"] == "REGULAR_CASH")].sort_values("ts")
        if g_eq.empty:
            continue
        by_day = g_eq.groupby("ny_date").agg(
            open_ts=("ts", "first"),
            open_px=("eq_open", "first"),
            close_ts=("ts", "last"),
            close_px=("eq_close", "last"),
        ).reset_index().sort_values("open_ts")
        by_day["prev_close_ts"] = by_day["close_ts"].shift(1)
        by_day["prev_close_px"] = by_day["close_px"].shift(1)
        by_day = by_day.dropna(subset=["prev_close_ts", "open_px", "prev_close_px"])

        for ev in by_day.itertuples():
            gap_hrs = (ev.open_ts - ev.prev_close_ts).total_seconds() / 3600.0
            if gap_hrs < 12.0:
                continue
            # Strictly pre-09:00 ET DEX observation (full closure + pre-market)
            d_close = g_dex[g_dex["ts"] <= ev.prev_close_ts].tail(1)
            d_pre = g_dex[(g_dex["ts"] > ev.prev_close_ts) & (g_dex["ts"] < ev.open_ts)].tail(1)
            # STRICT DARK window: prior to 04:00 ET pre-market open on reopen morning!
            pre_mkt_cutoff = pd.Timestamp(f"{ev.ny_date} 04:00:00", tz=NY_TZ).tz_convert("UTC")
            d_dark = g_dex[(g_dex["ts"] > ev.prev_close_ts) & (g_dex["ts"] < pre_mkt_cutoff)].tail(1)
            if d_close.empty or d_pre.empty or d_dark.empty:
                continue
            px_d0 = float(d_close["close"].iloc[0])
            px_d1 = float(d_pre["close"].iloc[0])
            px_dark = float(d_dark["close"].iloc[0])
            tradfi_gap_bps = float(np.log(ev.open_px / ev.prev_close_px) * 10000.0)
            dex_preopen_ret_bps = float(np.log(px_d1 / px_d0) * 10000.0)
            dex_strict_dark_ret_bps = float(np.log(px_dark / px_d0) * 10000.0)
            dex_basis_pre_bps = float((px_d1 / ev.prev_close_px - 1.0) * 10000.0)
            if abs(tradfi_gap_bps) > 2000.0 or abs(dex_preopen_ret_bps) > 2000.0:
                continue
            reopen_rows.append({
                "xstock": xstock,
                "equity": eq_sym,
                "fee_bps": fee_bps,
                "reopen_date": ev.ny_date,
                "closure_hours": gap_hrs,
                "is_weekend_or_holiday": gap_hrs >= 40.0,
                "tradfi_gap_bps": tradfi_gap_bps,
                "dex_dark_ret_bps": dex_preopen_ret_bps,
                "dex_strict_dark_ret_bps": dex_strict_dark_ret_bps,
                "dex_basis_pre_bps": dex_basis_pre_bps,
                "mean_h1_vol": liq_vol,
            })

    ev_df = pd.DataFrame(reopen_rows)
    ev_df.to_csv(PROC_DIR / "xstocks_reopen_events.csv", index=False)

    disc_rows = []
    for cohort, sub, col_x in [
        ("Pre-Open Full (Prev 16:00 -> 09:00 ET, All)", ev_df, "dex_dark_ret_bps"),
        ("Strict Dark (Prev 16:00 -> 04:00 ET, No Pre-Mkt!)", ev_df, "dex_strict_dark_ret_bps"),
        ("Strict Dark: Weeknight (<40h, No Pre-Mkt)", ev_df[~ev_df["is_weekend_or_holiday"]], "dex_strict_dark_ret_bps"),
        ("Strict Dark: Weekend/Holiday (>=40h, No Pre-Mkt)", ev_df[ev_df["is_weekend_or_holiday"]], "dex_strict_dark_ret_bps"),
        ("Pre-Open Full: Weekend/Holiday (>=40h)", ev_df[ev_df["is_weekend_or_holiday"]], "dex_dark_ret_bps"),
        ("Strict Dark: Low-Fee Liquid (<=10 bps)", ev_df[ev_df["fee_bps"] <= 10.0], "dex_strict_dark_ret_bps"),
    ]:
        if len(sub) < 10:
            continue
        fe = pd.get_dummies(sub["xstock"], drop_first=True, dtype=float)
        X1 = sm.add_constant(pd.concat([sub[[col_x]], fe], axis=1))
        m1 = sm.OLS(sub["tradfi_gap_bps"], X1).fit(cov_type="cluster", cov_kwds={"groups": sub["reopen_date"]})
        r_corr, p_corr = stats.pearsonr(sub[col_x], sub["tradfi_gap_bps"])
        nz = sub[(sub[col_x] != 0) & (sub["tradfi_gap_bps"] != 0)]
        hit_rate = float(((nz[col_x] * nz["tradfi_gap_bps"]) > 0).mean() * 100.0) if len(nz) > 0 else np.nan
        disc_rows.append({
            "cohort": cohort,
            "n_reopens": len(sub),
            "corr_dark_vs_gap": float(r_corr),
            "corr_p": float(p_corr),
            "beta_dark_ret": float(m1.params[col_x]),
            "t_dark_ret": float(m1.tvalues[col_x]),
            "p_dark_ret": float(m1.pvalues[col_x]),
            "r2_dark_ret": float(m1.rsquared),
            "directional_hit_pct": hit_rate,
        })

    disc_df = pd.DataFrame(disc_rows)
    disc_df.to_csv(TAB_DIR / "table5_h3_overnight_discovery.csv", index=False)
    print(f"Matched Reopen Events: N={len(ev_df)} ({ev_df['is_weekend_or_holiday'].sum()} weekend/multi-day reopens)")
    print(disc_df.to_string(index=False))


def psr_stat(r: pd.Series) -> float:
    r = r.dropna()
    n = len(r)
    if n < 10 or r.std() == 0:
        return np.nan
    sr = r.mean() / r.std()
    sk = float(stats.skew(r))
    ku = float(stats.kurtosis(r, fisher=False))
    denom = np.sqrt(max(1.0 - sk * sr + ((ku - 1.0) / 4.0) * (sr ** 2), 1e-8))
    val = float(norm.cdf(min(max(sr * np.sqrt(n - 1) / denom, -8.0), 8.0)))
    return val


def analyze_fee_boundary_backtest(panel: pd.DataFrame) -> None:
    print("\n=== [3] EXECUTABLE PAIR ARBITRAGE BACKTEST (CASH/EXTENDED SESSIONS ONLY) ===")
    # Only initiate/mark-to-market hedged pair positions when TradFi equity quotes actively trade
    # (REGULAR_CASH, PRE_MARKET, AFTER_HOURS) AND charge full round-trip DEX fee + 25 bps AMM/ECN slippage!
    df = panel.sort_values(["xstock", "ts"]).copy()
    slippage_rt_bps = 25.0  # conservative 12.5 bps/leg CLMM impact + TradFi short/hedge slippage
    df["tradable"] = df["ny_session"].isin(["REGULAR_CASH", "PRE_MARKET", "AFTER_HOURS"])
    df["d_dex_bps"] = df.groupby("xstock")["close"].pct_change() * 10000.0
    df["d_eq_bps"] = df.groupby("xstock")["eq_close"].pct_change() * 10000.0
    # Pair return on hedged spread only over consecutive tradable bars inside same day
    same_reg = (df["xstock"] == df["xstock"].shift(1)) & df["tradable"] & df["tradable"].shift(1).fillna(False) & ((df["ts"] - df["ts"].shift(1)) <= pd.Timedelta("2h"))
    df["pair_ret_bps"] = np.where(same_reg, df["d_dex_bps"] - df["d_eq_bps"], 0.0)
    df["lag_basis_bps"] = df.groupby("xstock")["basis_vs_last_bps"].shift(1)
    # Require actionable edge >= 2 * fee_bps + slippage_rt_bps (avoid trading thin bounce inside execution friction)
    df["trig_thresh"] = 2.0 * df["fee_bps"] + slippage_rt_bps
    df["pos"] = np.where(df["tradable"] & same_reg & (df["lag_basis_bps"].abs() > df["trig_thresh"]), -np.sign(df["lag_basis_bps"]), 0.0)
    df["prev_pos"] = df.groupby("xstock")["pos"].shift(1).fillna(0.0)
    df["cost_bps"] = (df["pos"] - df["prev_pos"]).abs() * 0.5 * (2.0 * df["fee_bps"] + slippage_rt_bps)
    df["net_ret_pct"] = (df["pos"] * df["pair_ret_bps"] - df["cost_bps"]) / 100.0

    rows = []
    curves = {}
    for lbl, grp_filter in [
        ("All 13 xStocks (Tradable Sessions, 2xFee+25bps Slip)", df[df["tradable"]]),
        ("Low-Fee Liquid Tier (1-10 bps, 7 Pools)", df[df["tradable"] & (df["fee_bps"] <= 10.0)]),
        ("High-Fee Tier (15-100 bps, 6 Pools)", df[df["tradable"] & (df["fee_bps"] >= 15.0)]),
        ("Regular Cash Hours Only (<=10 bps)", df[df["ny_session"] == "REGULAR_CASH"][lambda d: d["fee_bps"] <= 10.0]),
        ("Conservative Static 50 bps Slippage (<=10 bps)", df[df["tradable"] & (df["fee_bps"] <= 10.0)].assign(
            net_ret_pct=lambda d: (d["pos"] * d["pair_ret_bps"] - (d["pos"] - d["prev_pos"]).abs() * 0.5 * (2.0 * d["fee_bps"] + 50.0)) / 100.0
        )),
    ]:
        h_ret = grp_filter.groupby("ts")["net_ret_pct"].mean() / 100.0
        # Clip extreme 1h bar noise only? No — keep exact raw data! Report exact active trades & cumulative net return
        eq = (1.0 + h_ret).cumprod()
        curves[lbl] = eq
        hrs = len(h_ret)
        vol = float(h_ret.std() * np.sqrt(1638.0) * 100.0)  # ~1,638 cash/extended trading hours per year
        sr = float((h_ret.mean() * 1638.0) / (h_ret.std() * np.sqrt(1638.0))) if h_ret.std() > 1e-10 else np.nan
        dd = float((eq / eq.cummax() - 1.0).min() * 100.0)
        act = float((grp_filter["pos"] != 0).mean() * 100.0)
        rows.append({
            "portfolio": lbl,
            "n_hours": hrs,
            "active_signal_pct": act,
            "cum_net_ret_pct": float((eq.iloc[-1] - 1.0) * 100.0),
            "ann_vol_pct": vol,
            "sharpe_ann": sr,
            "max_dd_pct": dd,
            "psr_zero": psr_stat(h_ret),
        })

    bt_df = pd.DataFrame(rows)
    bt_df.to_csv(TAB_DIR / "table6_fee_boundary_arb_backtest.csv", index=False)
    pd.DataFrame(curves).to_csv(PROC_DIR / "xstocks_arb_curves.csv")
    print(bt_df.to_string(index=False))


def main() -> None:
    panel = build_multiweek_panel()
    analyze_h3_overnight_discovery(panel)
    analyze_fee_boundary_backtest(panel)
    print("\n[OK] All Paper #8 deepened tables saved cleanly.")


if __name__ == "__main__":
    main()
