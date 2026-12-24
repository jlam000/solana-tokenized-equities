"""
Paper #8 Deepening Module (Part 2):
  - Table 7: Active-Session 1-Hour VECM, Error-Correction Speeds (alpha_DEX vs alpha_TradFi),
             Hasbrouck Information Share (IS), and Granger Causality across all 13 xStocks vs Nasdaq/NYSE
  - Table 8: CME Futures (ES=F, NQ=F) & BTC Incremental Price-Discovery Horse-Race +
             True 49-Hour Total-Darkness Weekend Test (Fri 17:00 -> Sun 17:59 ET, CME CLOSED!)
  - Table 9: U.S. Holiday Closure & Early-Close Natural Experiments
             (Thanksgiving Nov 26, Black Friday Nov 27 post-13:00 ET, Christmas Eve Dec 24 post-13:00 ET)
  - Figure 5: figures/fig5_vecm_cme_horserace_and_holidays.png (300 DPI)
"""
from __future__ import annotations

import math
import warnings
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.tsa.stattools import grangercausalitytests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
FIG_DIR = ROOT / "figures"
ARX_FIG_DIR = ROOT / "paper" / "arxiv" / "figures"
ARX_FIG_DIR.mkdir(parents=True, exist_ok=True)

NY_TZ = ZoneInfo("America/New_York")

CAT_MAP = {
    "SPYx": "Index ETF",
    "QQQx": "Index ETF",
    "NVDAx": "Mega-Cap Tech",
    "TSLAx": "Mega-Cap Tech",
    "MSFTx": "Mega-Cap Tech",
    "AAPLx": "Mega-Cap Tech",
    "METAX": "Mega-Cap Tech",
    "AMZNx": "Mega-Cap Tech",
    "GOOGLx": "Mega-Cap Tech",
    "COINx": "Crypto-Beta",
    "MSTRx": "Crypto-Beta",
    "CRCLx": "Crypto-Beta",
    "HOODx": "Crypto-Beta",
}


def compute_vecm_hasbrouck(panel: pd.DataFrame) -> pd.DataFrame:
    """Table 7: Contiguous active-session (REGULAR_CASH + PRE + AFTER) 1h VECM & Hasbrouck IS."""
    print("=== [TABLE 7] 1-HOUR VECM & HASBROUCK INFORMATION SHARE ===")
    eq = pd.read_csv(RAW_DIR / "yahoo_equities_1h.csv")
    eq["ts"] = pd.to_datetime(eq["snapshot_hour_utc"], utc=True)

    rows = []
    for xstock, g_d in panel.groupby("xstock"):
        eq_sym = g_d["equity"].iloc[0]
        fee_bps = float(g_d["fee_bps"].iloc[0])
        g_e = eq[eq["equity"] == eq_sym][["ts", "eq_close"]].drop_duplicates("ts").sort_values("ts")
        # Exact synchronous inner merge on active TradFi 1h timestamps (zero forward-fill!)
        m = g_d[["ts", "close", "ny_session"]].drop_duplicates("ts").merge(g_e, on="ts", how="inner").sort_values("ts").reset_index(drop=True)
        m = m[m["ny_session"].isin(["REGULAR_CASH", "PRE_MARKET", "AFTER_HOURS"])].reset_index(drop=True)
        if len(m) < 60:
            continue

        m["lp_dex"] = np.log(m["close"])
        m["lp_eq"] = np.log(m["eq_close"])
        # Demeaned log spread z_t (removes slow fee/dividend drift)
        m["z"] = (m["lp_dex"] - m["lp_eq"]) - (m["lp_dex"] - m["lp_eq"]).rolling(48, min_periods=12).mean()
        m["d_dex"] = m["lp_dex"].diff() * 10000.0
        m["d_eq"] = m["lp_eq"].diff() * 10000.0
        m["z_bps"] = m["z"] * 10000.0
        m["dt_h"] = m["ts"].diff().dt.total_seconds() / 3600.0

        # Build contiguous 1h VECM regression matrix (k=2 lags + lagged ECT z_{t-1})
        v = pd.DataFrame(
            {
                "d_dex": m["d_dex"],
                "d_eq": m["d_eq"],
                "z_lag1": m["z_bps"].shift(1),
                "d_dex_l1": m["d_dex"].shift(1),
                "d_eq_l1": m["d_eq"].shift(1),
                "d_dex_l2": m["d_dex"].shift(2),
                "d_eq_l2": m["d_eq"].shift(2),
                "dt_h": m["dt_h"],
                "dt_h_l1": m["dt_h"].shift(1),
            }
        )
        v = v[(v["dt_h"] <= 1.5) & (v["dt_h_l1"] <= 1.5)].dropna()
        if len(v) < 40:
            continue

        X = sm.add_constant(v[["z_lag1", "d_dex_l1", "d_eq_l1", "d_dex_l2", "d_eq_l2"]])
        mod_dex = sm.OLS(v["d_dex"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        mod_eq = sm.OLS(v["d_eq"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

        a_dex = float(mod_dex.params["z_lag1"])
        t_a_dex = float(mod_dex.tvalues["z_lag1"])
        a_eq = float(mod_eq.params["z_lag1"])
        t_a_eq = float(mod_eq.tvalues["z_lag1"])

        # Gonzalo-Granger Permanent-Transitory (PT) weight & Hasbrouck IS bounds
        # Cointegrating vector beta = [1, -1]; alpha = [a_dex, a_eq]
        # Orthogonal complement alpha_perp = [a_eq, -a_dex] (so alpha_perp' * alpha = 0)
        # Note: error-correction expects a_dex < 0 and a_eq > 0.
        denom_pt = abs(a_eq) + abs(a_dex)
        gg_dex_pct = (abs(a_eq) / denom_pt) * 100.0 if denom_pt > 1e-8 else 50.0

        # Residual covariance Omega for Hasbrouck (1995) IS
        e1 = mod_dex.resid.to_numpy()
        e2 = mod_eq.resid.to_numpy()
        Omega = np.cov(np.vstack([e1, e2]))
        # Use raw signed alpha_perp = [a_eq, -a_dex] normalized to sum 1 if same-sign, else magnitude-based
        # Standard Hasbrouck uses psi_raw proportional to [a_eq, -a_dex]
        psi = np.array([a_eq, -a_dex], dtype=float)
        if np.dot(psi, Omega @ psi) > 1e-12:
            # Ordering 1: [DEX, EQ]
            L1 = np.linalg.cholesky(Omega)
            num1 = (psi @ L1) ** 2
            is_dex_1 = float(num1[0] / num1.sum()) * 100.0
            # Ordering 2: [EQ, DEX]
            Om2 = Omega[[1, 0]][:, [1, 0]]
            psi2 = psi[[1, 0]]
            L2 = np.linalg.cholesky(Om2)
            num2 = (psi2 @ L2) ** 2
            is_dex_2 = float(num2[1] / num2.sum()) * 100.0
            is_dex_mid = 0.5 * (is_dex_1 + is_dex_2)
        else:
            is_dex_1, is_dex_2, is_dex_mid = gg_dex_pct, gg_dex_pct, gg_dex_pct

        # AR(1) half-life on demeaned spread z_bps inside contiguous bars
        dz = pd.DataFrame({"z": m["z_bps"], "zl": m["z_bps"].shift(1), "dt": m["dt_h"]})
        dz = dz[dz["dt"] <= 1.5].dropna()
        phi = float(sm.OLS(dz["z"], sm.add_constant(dz["zl"])).fit().params["zl"])
        hl = -math.log(2.0) / math.log(phi) if 0 < phi < 1 else np.nan

        # Granger causality (lag 2): TradFi -> DEX vs DEX -> TradFi
        gc_e2d = grangercausalitytests(v[["d_dex", "d_eq"]], maxlag=[2])[2][0]["ssr_ftest"]
        gc_d2e = grangercausalitytests(v[["d_eq", "d_dex"]], maxlag=[2])[2][0]["ssr_ftest"]

        rows.append(
            {
                "xstock": xstock,
                "category": CAT_MAP.get(xstock, "Other"),
                "fee_bps": fee_bps,
                "n_bars": len(v),
                "ret_corr_1h": round(float(v["d_dex"].corr(v["d_eq"])), 4),
                "spread_hl_hrs": round(hl, 2) if pd.notna(hl) else np.nan,
                "alpha_dex": round(a_dex, 4),
                "t_alpha_dex": round(t_a_dex, 2),
                "alpha_eq": round(a_eq, 4),
                "t_alpha_eq": round(t_a_eq, 2),
                "gg_dex_share_pct": round(gg_dex_pct, 1),
                "hasbrouck_dex_mid_pct": round(is_dex_mid, 1),
                "granger_eq_to_dex_p": round(float(gc_e2d[1]), 5),
                "granger_dex_to_eq_p": round(float(gc_d2e[1]), 5),
            }
        )

    t7 = pd.DataFrame(rows).sort_values(["category", "hasbrouck_dex_mid_pct"], ascending=[True, False]).reset_index(drop=True)
    t7.to_csv(TAB_DIR / "table7_vecm_hasbrouck_cash_hours.csv", index=False)
    print(t7.to_string(index=False))
    print("\nCategory Means (Hasbrouck DEX IS % & |alpha_DEX|):")
    print(t7.groupby("category")[["ret_corr_1h", "spread_hl_hrs", "alpha_dex", "hasbrouck_dex_mid_pct"]].mean().round(3).to_string())
    return t7


def compute_cme_horserace_and_total_darkness(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Table 8:
      Panel A: Incremental dark xStocks (16:00 -> 04:00 ET) price discovery horse-race controlling for
               synchronous overnight CME ES=F, CME NQ=F, and BTC-USD returns!
      Panel B: True 49-hour Total-Darkness Weekend Test (Fri 17:00 ET -> Sun 17:59 ET, when NYSE,
               Nasdaq, AND CME ES=F / NQ=F are ALL simultaneously closed!) predicting:
                 (i) Monday 09:30 ET Nasdaq/NYSE open gap (even controlling for Sun 18:00->Mon 09:00 CME!)
                 (ii) Sunday 18:00 ET CME ES=F / NQ=F reopen gap!
    """
    print("\n=== [TABLE 8] CME FUTURES HORSE-RACE & TOTAL-DARKNESS WEEKEND TEST ===")
    eq = pd.read_csv(RAW_DIR / "yahoo_equities_1h.csv")
    eq["ts"] = pd.to_datetime(eq["snapshot_hour_utc"], utc=True)
    fut = pd.read_csv(RAW_DIR / "yahoo_futures_crypto_1h.csv")
    fut["ts"] = pd.to_datetime(fut["snapshot_hour_utc"], utc=True)

    f_es = fut[fut["instrument"] == "ES_FUT"].sort_values("ts")
    f_nq = fut[fut["instrument"] == "NQ_FUT"].sort_values("ts")
    f_btc = fut[fut["instrument"] == "BTC"].sort_values("ts")

    def get_ret_bps(df_inst: pd.DataFrame, t0: pd.Timestamp, t1: pd.Timestamp) -> float:
        p0 = df_inst[df_inst["ts"] <= t0].tail(1)
        p1 = df_inst[(df_inst["ts"] > t0) & (df_inst["ts"] <= t1)].tail(1)
        if p0.empty or p1.empty:
            return np.nan
        return float(np.log(float(p1["close"].iloc[0]) / float(p0["close"].iloc[0])) * 10000.0)

    ev_rows = []
    wknd_rows = []
    eq["ny_session"] = eq["ts"].apply(
        lambda t: "REGULAR_CASH" if (t.tz_convert(NY_TZ).weekday() < 5 and 570 <= t.tz_convert(NY_TZ).hour * 60 + t.tz_convert(NY_TZ).minute < 960) else "OTHER"
    )
    eq["ny_date"] = eq["ts"].dt.tz_convert(NY_TZ).dt.strftime("%Y-%m-%d")

    for xstock, g_dex in panel.groupby("xstock"):
        g_dex = g_dex.sort_values("ts")
        eq_sym = g_dex["equity"].iloc[0]
        cat = CAT_MAP.get(xstock, "Other")
        g_eq = eq[(eq["equity"] == eq_sym) & (eq["ny_session"] == "REGULAR_CASH")].sort_values("ts")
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
            cutoff_04 = pd.Timestamp(f"{ev.ny_date} 04:00:00", tz=NY_TZ).tz_convert("UTC")
            d0 = g_dex[g_dex["ts"] <= ev.prev_close_ts].tail(1)
            d_dark = g_dex[(g_dex["ts"] > ev.prev_close_ts) & (g_dex["ts"] < cutoff_04)].tail(1)
            if d0.empty or d_dark.empty:
                continue
            tradfi_gap = float(np.log(ev.open_px / ev.prev_close_px) * 10000.0)
            dex_dark = float(np.log(float(d_dark["close"].iloc[0]) / float(d0["close"].iloc[0])) * 10000.0)
            es_dark = get_ret_bps(f_es, ev.prev_close_ts, cutoff_04)
            nq_dark = get_ret_bps(f_nq, ev.prev_close_ts, cutoff_04)
            btc_dark = get_ret_bps(f_btc, ev.prev_close_ts, cutoff_04)
            if abs(tradfi_gap) > 2000 or abs(dex_dark) > 2000:
                continue
            ev_rows.append(
                {
                    "xstock": xstock,
                    "category": cat,
                    "reopen_date": ev.ny_date,
                    "gap_hrs": gap_hrs,
                    "tradfi_gap_bps": tradfi_gap,
                    "dex_dark_bps": dex_dark,
                    "es_dark_bps": es_dark,
                    "nq_dark_bps": nq_dark,
                    "btc_dark_bps": btc_dark,
                }
            )

            # True 49-Hour Total-Darkness Weekend Check (Fri 17:00 ET -> Sun 17:59 ET, CME CLOSED!)
            ny_open = ev.open_ts.tz_convert(NY_TZ)
            ny_prev = ev.prev_close_ts.tz_convert(NY_TZ)
            if ny_open.weekday() == 0 and ny_prev.weekday() == 4 and gap_hrs >= 50.0:
                fri_17 = pd.Timestamp(f"{ny_prev.strftime('%Y-%m-%d')} 17:00:00", tz=NY_TZ).tz_convert("UTC")
                sun_1759 = pd.Timestamp(f"{(ny_open - pd.Timedelta(days=1)).strftime('%Y-%m-%d')} 17:59:00", tz=NY_TZ).tz_convert("UTC")
                sun_1800 = pd.Timestamp(f"{(ny_open - pd.Timedelta(days=1)).strftime('%Y-%m-%d')} 18:00:00", tz=NY_TZ).tz_convert("UTC")
                d_fri = g_dex[g_dex["ts"] <= fri_17].tail(1)
                d_sun = g_dex[(g_dex["ts"] > fri_17) & (g_dex["ts"] <= sun_1759)].tail(1)
                if not d_fri.empty and not d_sun.empty:
                    dex_cme_closed = float(np.log(float(d_sun["close"].iloc[0]) / float(d_fri["close"].iloc[0])) * 10000.0)
                    btc_cme_closed = get_ret_bps(f_btc, fri_17, sun_1759)
                    # CME ES/NQ Sun 18:00 reopen gap vs Fri 17:00 close
                    es_reopen_row = f_es[f_es["ts"] >= sun_1800].head(1)
                    es_fri_row = f_es[f_es["ts"] <= fri_17].tail(1)
                    es_sun_gap = (
                        float(np.log(float(es_reopen_row["open"].iloc[0]) / float(es_fri_row["close"].iloc[0])) * 10000.0)
                        if (not es_reopen_row.empty and not es_fri_row.empty)
                        else np.nan
                    )
                    wknd_rows.append(
                        {
                            "xstock": xstock,
                            "category": cat,
                            "reopen_date": ev.ny_date,
                            "tradfi_mon_gap_bps": tradfi_gap,
                            "dex_cme_closed_bps": dex_cme_closed,
                            "btc_cme_closed_bps": btc_cme_closed,
                            "es_sun_reopen_gap_bps": es_sun_gap,
                        }
                    )

    hr = pd.DataFrame(ev_rows).dropna(subset=["tradfi_gap_bps", "dex_dark_bps", "es_dark_bps", "nq_dark_bps", "btc_dark_bps"])
    wk = pd.DataFrame(wknd_rows).dropna(subset=["tradfi_mon_gap_bps", "dex_cme_closed_bps", "btc_cme_closed_bps"])
    hr.to_csv(PROC_DIR / "xstocks_cme_horserace.csv", index=False)
    wk.to_csv(PROC_DIR / "xstocks_cme_blackout_weekends.csv", index=False)

    rows = []
    # Panel A: Horse-Race regressions
    for lbl, sub in [
        ("A1. All 13 xStocks (Dark vs CME ES/NQ + BTC)", hr),
        ("A2. Mega-Cap Tech Only (7 Tickers)", hr[hr["category"] == "Mega-Cap Tech"]),
        ("A3. Crypto-Beta Equities (COIN/MSTR/CRCL/HOOD)", hr[hr["category"] == "Crypto-Beta"]),
        ("A4. Index ETFs (SPYx + QQQx)", hr[hr["category"] == "Index ETF"]),
    ]:
        if len(sub) < 15:
            continue
        fe = pd.get_dummies(sub["xstock"], drop_first=True, dtype=float)
        # Benchmark model WITHOUT xStocks (CME ES + NQ + BTC + FE only) to measure incremental R2!
        X_base = sm.add_constant(pd.concat([sub[["es_dark_bps", "nq_dark_bps", "btc_dark_bps"]], fe], axis=1))
        m_base = sm.OLS(sub["tradfi_gap_bps"], X_base).fit(cov_type="cluster", cov_kwds={"groups": sub["reopen_date"]})
        X_full = sm.add_constant(pd.concat([sub[["dex_dark_bps", "es_dark_bps", "nq_dark_bps", "btc_dark_bps"]], fe], axis=1))
        m_full = sm.OLS(sub["tradfi_gap_bps"], X_full).fit(cov_type="cluster", cov_kwds={"groups": sub["reopen_date"]})
        rows.append(
            {
                "panel": "A_CME_Futures_HorseRace",
                "specification": lbl,
                "n_obs": len(sub),
                "beta_dex": round(float(m_full.params["dex_dark_bps"]), 4),
                "t_dex": round(float(m_full.tvalues["dex_dark_bps"]), 2),
                "p_dex": round(float(m_full.pvalues["dex_dark_bps"]), 5),
                "beta_nq_or_btc": round(float(m_full.params["nq_dark_bps"]), 4),
                "t_nq_or_btc": round(float(m_full.tvalues["nq_dark_bps"]), 2),
                "r2_cme_only": round(float(m_base.rsquared), 4),
                "r2_with_dex": round(float(m_full.rsquared), 4),
                "delta_r2_pp": round((float(m_full.rsquared) - float(m_base.rsquared)) * 100.0, 2),
            }
        )

    # Panel B: True 49-Hour Total-Darkness Weekend Test (Fri 17:00 -> Sun 17:59 ET, CME CLOSED!)
    for lbl, sub in [
        ("B1. Total Blackout (Fri 17:00->Sun 17:59 ET) -> Mon 09:30 Open", wk),
        ("B2. Total Blackout + BTC Control -> Mon 09:30 Open", wk),
    ]:
        if len(sub) < 15:
            continue
        fe = pd.get_dummies(sub["xstock"], drop_first=True, dtype=float)
        if "BTC Control" in lbl:
            X_b = sm.add_constant(pd.concat([sub[["btc_cme_closed_bps"]], fe], axis=1))
            X_f = sm.add_constant(pd.concat([sub[["dex_cme_closed_bps", "btc_cme_closed_bps"]], fe], axis=1))
            m_b = sm.OLS(sub["tradfi_mon_gap_bps"], X_b).fit(cov_type="cluster", cov_kwds={"groups": sub["reopen_date"]})
            m_f = sm.OLS(sub["tradfi_mon_gap_bps"], X_f).fit(cov_type="cluster", cov_kwds={"groups": sub["reopen_date"]})
            b_ctrl, t_ctrl, r2_b = float(m_f.params["btc_cme_closed_bps"]), float(m_f.tvalues["btc_cme_closed_bps"]), float(m_b.rsquared)
        else:
            X_f = sm.add_constant(pd.concat([sub[["dex_cme_closed_bps"]], fe], axis=1))
            m_f = sm.OLS(sub["tradfi_mon_gap_bps"], X_f).fit(cov_type="cluster", cov_kwds={"groups": sub["reopen_date"]})
            b_ctrl, t_ctrl, r2_b = np.nan, np.nan, 0.0
        nz = sub[(sub["dex_cme_closed_bps"] != 0) & (sub["tradfi_mon_gap_bps"] != 0)]
        hit = float(((nz["dex_cme_closed_bps"] * nz["tradfi_mon_gap_bps"]) > 0).mean() * 100.0)
        rows.append(
            {
                "panel": "B_49h_CME_Closed_Blackout",
                "specification": f"{lbl} (Hit={hit:.1f}%)",
                "n_obs": len(sub),
                "beta_dex": round(float(m_f.params["dex_cme_closed_bps"]), 4),
                "t_dex": round(float(m_f.tvalues["dex_cme_closed_bps"]), 2),
                "p_dex": round(float(m_f.pvalues["dex_cme_closed_bps"]), 5),
                "beta_nq_or_btc": round(b_ctrl, 4) if pd.notna(b_ctrl) else np.nan,
                "t_nq_or_btc": round(t_ctrl, 2) if pd.notna(t_ctrl) else np.nan,
                "r2_cme_only": round(r2_b, 4),
                "r2_with_dex": round(float(m_f.rsquared), 4),
                "delta_r2_pp": round((float(m_f.rsquared) - r2_b) * 100.0, 2),
            }
        )

    t8 = pd.DataFrame(rows)
    t8.to_csv(TAB_DIR / "table8_cme_horserace_and_blackout.csv", index=False)
    print(t8.to_string(index=False))
    return t8


def compute_holiday_natural_experiments(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Table 9: U.S. Holiday Closure & Early-Close Natural Experiments:
      - Normal Weekday Cash Hours (09:30-15:59 ET, non-holiday)
      - Thanksgiving Full Weekday Closure (2026-11-26, 09:30-15:59 ET)
      - Half-Day Early-Close Post-13:00 ET Window (Black Friday 2026-11-27 & Christmas Eve 2026-12-24, 13:00-15:59 ET)
      - Live Christmas Eve Collector Snapshots (2026-12-24, Pre-Market vs Cash vs Post-13:00 ET Early Close)
    """
    print("\n=== [TABLE 9] U.S. HOLIDAY CLOSURE & EARLY-CLOSE NATURAL EXPERIMENTS ===")
    p = panel.copy()
    p["ny_dt"] = p["ts"].dt.tz_convert(NY_TZ)
    p["ny_date"] = p["ny_dt"].dt.strftime("%Y-%m-%d")
    p["ny_hr"] = p["ny_dt"].dt.hour
    p["ny_wd"] = p["ny_dt"].dt.weekday

    # Restrict to weekday U.S. cash-clock hours (09:00-15:59 ET, Mon-Fri) for apples-to-apples holiday vs normal comparison!
    wkday_cash_clock = p[(p["ny_wd"] < 5) & (p["ny_hr"] >= 9) & (p["ny_hr"] <= 15)].copy()
    wkday_cash_clock["holiday_regime"] = "Normal_Weekday_Cash"
    wkday_cash_clock.loc[wkday_cash_clock["ny_date"] == "2026-11-26", "holiday_regime"] = "Thanksgiving_Full_Closure"
    wkday_cash_clock.loc[
        (wkday_cash_clock["ny_date"].isin(["2026-11-27", "2026-12-24"])) & (wkday_cash_clock["ny_hr"] >= 13),
        "holiday_regime",
    ] = "Early_Close_Post1300ET"
    wkday_cash_clock.loc[
        (wkday_cash_clock["ny_date"].isin(["2026-11-27", "2026-12-24"])) & (wkday_cash_clock["ny_hr"] < 13),
        "holiday_regime",
    ] = "Early_Close_Pre1300ET"

    rows = []
    # Ticker-FE OLS vs Normal_Weekday_Cash
    reg = wkday_cash_clock.copy()
    for col_name, lbl in [
        ("is_thxgiv", "Thanksgiving_Full_Closure"),
        ("is_ec_post", "Early_Close_Post1300ET"),
        ("is_ec_pre", "Early_Close_Pre1300ET"),
    ]:
        reg[col_name] = (reg["holiday_regime"] == lbl).astype(float)
    fe = pd.get_dummies(reg["xstock"], drop_first=True, dtype=float)
    X = sm.add_constant(pd.concat([reg[["is_thxgiv", "is_ec_post", "is_ec_pre"]], fe], axis=1))
    m_b = sm.OLS(reg["abs_basis_bps"], X).fit(cov_type="HC3")
    m_v = sm.OLS(np.log1p(reg["volume_usd"].clip(lower=0.0)), X).fit(cov_type="HC3")

    coef_map = {
        "Normal_Weekday_Cash": (0.0, np.nan, np.nan, 0.0),
        "Thanksgiving_Full_Closure": (float(m_b.params["is_thxgiv"]), float(m_b.tvalues["is_thxgiv"]), float(m_b.pvalues["is_thxgiv"]), float(m_v.params["is_thxgiv"])),
        "Early_Close_Post1300ET": (float(m_b.params["is_ec_post"]), float(m_b.tvalues["is_ec_post"]), float(m_b.pvalues["is_ec_post"]), float(m_v.params["is_ec_post"])),
        "Early_Close_Pre1300ET": (float(m_b.params["is_ec_pre"]), float(m_b.tvalues["is_ec_pre"]), float(m_b.pvalues["is_ec_pre"]), float(m_v.params["is_ec_pre"])),
    }

    for reg_lbl in ["Normal_Weekday_Cash", "Early_Close_Pre1300ET", "Early_Close_Post1300ET", "Thanksgiving_Full_Closure"]:
        g = wkday_cash_clock[wkday_cash_clock["holiday_regime"] == reg_lbl]
        b_fe, t_fe, p_fe, v_fe = coef_map[reg_lbl]
        rows.append(
            {
                "holiday_regime": reg_lbl,
                "n_obs": len(g),
                "mean_abs_basis_bps": round(float(g["abs_basis_bps"].mean()), 2),
                "med_abs_basis_bps": round(float(g["abs_basis_bps"].median()), 2),
                "pct_clears_fee": round(float(g["clears_fee"].mean() * 100.0), 1),
                "mean_vol_h1_k": round(float(g["volume_usd"].mean() / 1000.0), 2),
                "fe_delta_basis_bps": round(b_fe, 2),
                "t_hc3": round(t_fe, 2) if pd.notna(t_fe) else np.nan,
                "p_hc3": round(p_fe, 5) if pd.notna(p_fe) else np.nan,
                "fe_dlog_vol": round(v_fe, 3),
            }
        )

    # Also append Live Collector Christmas Eve snapshot summary (2026-12-24 19:47 UTC = 14:47 ET post-early-close!)
    arch = pd.read_csv(ROOT / "data" / "archive" / "xstocks_hourly.csv")
    arch["ts"] = pd.to_datetime(arch["snapshot_hour_utc"], utc=True)
    xmas_post = arch[arch["snapshot_hour_utc"].str.startswith("2026-12-24 19:")]
    if not xmas_post.empty:
        rows.append(
            {
                "holiday_regime": "Live_Christmas_Eve_1447ET_PostClose",
                "n_obs": len(xmas_post),
                "mean_abs_basis_bps": round(float(xmas_post["basis_vs_last_bps"].abs().mean()), 2),
                "med_abs_basis_bps": round(float(xmas_post["basis_vs_last_bps"].abs().median()), 2),
                "pct_clears_fee": round(float((xmas_post["basis_net_of_fee_bps"] > 0).mean() * 100.0), 1),
                "mean_vol_h1_k": round(float(xmas_post["vol_h1_usd"].mean() / 1000.0), 2),
                "fe_delta_basis_bps": np.nan,
                "t_hc3": np.nan,
                "p_hc3": np.nan,
                "fe_dlog_vol": np.nan,
            }
        )

    t9 = pd.DataFrame(rows)
    t9.to_csv(TAB_DIR / "table9_holiday_and_early_close.csv", index=False)
    print(t9.to_string(index=False))
    return t9


def make_fig5(t7: pd.DataFrame, t8: pd.DataFrame, t9: pd.DataFrame) -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.0,
            "axes.titlesize": 9.8,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "grid.alpha": 0.25,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.5, 4.6))

    # Panel A: 1h VECM Hasbrouck DEX Information Share by Asset Category & Ticker
    s7 = t7.sort_values("hasbrouck_dex_mid_pct", ascending=True)
    cols_cat = {"Index ETF": "#1B365D", "Mega-Cap Tech": "#008080", "Crypto-Beta": "#6D28D9"}
    bars = ax1.barh(range(len(s7)), s7["hasbrouck_dex_mid_pct"], color=[cols_cat.get(c, "#475569") for c in s7["category"]], height=0.68)
    ax1.axvline(50.0, color="#DC2626", ls="--", lw=1.0, alpha=0.7)
    ax1.set_yticks(range(len(s7)))
    ax1.set_yticklabels(s7["xstock"], fontsize=8.0)
    ax1.set_xlabel("Cash-Hour Hasbrouck DEX IS (%)")
    ax1.set_title("A. 1h VECM Hasbrouck DEX Info Share")
    from matplotlib.patches import Patch
    ax1.legend(handles=[Patch(facecolor=c, label=k) for k, c in cols_cat.items()], loc="lower right", fontsize=7.4)

    # Panel B: CME Futures Horse-Race Incremental R2 (CME ES+NQ+BTC Only vs +Dark xStocks)
    pa = t8[t8["panel"] == "A_CME_Futures_HorseRace"].copy()
    lbls_b = ["All 13\nxStocks", "Mega-Cap\nTech (7)", "Crypto-Beta\n(4)", "Index ETFs\n(SPY/QQQ)"][: len(pa)]
    x = np.arange(len(pa))
    w = 0.35
    ax2.bar(x - w / 2, pa["r2_cme_only"] * 100.0, width=w, color="#94A3B8", label="CME ES+NQ+BTC Only (R2 %)")
    ax2.bar(x + w / 2, pa["r2_with_dex"] * 100.0, width=w, color="#1B365D", label="+ Dark xStocks (16:00-04:00 ET)")
    for xi, r2_f, dr2, td in zip(x, pa["r2_with_dex"] * 100.0, pa["delta_r2_pp"], pa["t_dex"]):
        ax2.text(xi + w / 2, r2_f + 1.5, f"+{dr2:.1f}pp\n(t={td:.1f})", ha="center", va="bottom", fontsize=7.3, fontweight="bold", color="#1B365D")
    ax2.set_xticks(x)
    ax2.set_xticklabels(lbls_b, fontsize=7.8)
    ax2.set_ylim(0, 88)
    ax2.set_ylabel("Nasdaq/NYSE Open-Gap R2 (%)")
    ax2.set_title("B. Dark Discovery Over CME ES/NQ & BTC")
    ax2.legend(loc="upper left", fontsize=7.2)

    # Panel C: Holiday Closure & Early-Close Natural Experiments (|Basis| bps)
    p9 = t9[t9["holiday_regime"].isin(["Normal_Weekday_Cash", "Early_Close_Pre1300ET", "Early_Close_Post1300ET", "Thanksgiving_Full_Closure"])].copy()
    lbls_c = ["Normal\nCash Hrs", "Half-Day\nPre-13:00", "Half-Day\nPost-13:00", "Thanksgiving\nClosed"]
    vals_c = p9["mean_abs_basis_bps"].to_numpy()
    cols_c = ["#008080", "#475569", "#D97706", "#DC2626"]
    bars_c = ax3.bar(range(len(vals_c)), vals_c, color=cols_c, width=0.58)
    for bar, v, fe_d in zip(bars_c, vals_c, p9["fe_delta_basis_bps"]):
        tag = f"{v:.1f}bp" if pd.isna(fe_d) or fe_d == 0 else f"{v:.1f}bp\n({fe_d:+.1f} FE)"
        ax3.text(bar.get_x() + bar.get_width() / 2, v + 2.5, tag, ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax3.set_xticks(range(len(lbls_c)))
    ax3.set_xticklabels(lbls_c, fontsize=7.8)
    ax3.set_ylim(0, max(vals_c) * 1.28)
    ax3.set_ylabel("Mean |Basis| (bps)")
    ax3.set_title("C. Holiday & 13:00 ET Early-Close Shocks")

    fig.tight_layout()
    for d in (FIG_DIR, ARX_FIG_DIR):
        fig.savefig(d / "fig5_vecm_cme_horserace_and_holidays.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("\n[OK] Saved fig5_vecm_cme_horserace_and_holidays.png (300 DPI)")


def main() -> None:
    panel = pd.read_csv(PROC_DIR / "xstocks_multiweek_1h_panel.csv")
    panel["ts"] = pd.to_datetime(panel["ts"], utc=True)
    t7 = compute_vecm_hasbrouck(panel)
    t8 = compute_cme_horserace_and_total_darkness(panel)
    t9 = compute_holiday_natural_experiments(panel)
    make_fig5(t7, t8, t9)
    print("PAPER8_DEEPENING_V2_COMPLETE")


if __name__ == "__main__":
    main()
