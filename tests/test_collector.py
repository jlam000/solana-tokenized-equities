"""Verification tests for the 24/7 xStocks collector and econometric pipeline."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_archive_schema_and_live_capture():
    df = pd.read_csv(ROOT / "data" / "archive" / "xstocks_hourly.csv")
    assert len(df) >= 10
    for col in [
        "snapshot_hour_utc", "ny_session", "xstock", "equity", "fee_bps",
        "dex_price_usd", "dex_liq_usd", "vol_h1_usd", "tradfi_last_px",
        "basis_vs_last_bps", "basis_vs_reg_bps", "basis_net_of_fee_bps",
    ]:
        assert col in df.columns
    assert (df["dex_price_usd"] > 0).all()
    assert df["tradfi_last_px"].notna().sum() >= 8
    latest = df[df["snapshot_hour_utc"] == df["snapshot_hour_utc"].max()]
    assert latest["fee_bps"].notna().sum() >= 10
    assert (latest["fee_bps"].dropna() > 0).all()
    assert latest["basis_net_of_fee_bps"].notna().sum() >= 10


def test_econometric_outputs_and_deliverables():
    t1 = pd.read_csv(ROOT / "data" / "tables" / "table1_universe_fee_bounds.csv")
    t2 = pd.read_csv(ROOT / "data" / "tables" / "table2_session_regime_basis.csv")
    t3 = pd.read_csv(ROOT / "data" / "tables" / "table3_basis_determinants_ols.csv")
    assert len(t1) == 13
    assert len(t2) >= 4
    assert len(t3) == 5
    for f in [
        "fig1_basis_vs_fee_tiers.png",
        "fig2_regime_session_dynamics.png",
        "fig3_liquidity_and_arb_efficiency.png",
        "fig4_deepened_overnight_discovery_panel.png",
    ]:
        p = ROOT / "figures" / f
        assert p.exists() and p.stat().st_size > 30_000
    assert (ROOT / "paper" / "PAPER.md").exists()
    assert (ROOT / "paper" / "PAPER.pdf").exists()


def test_multiweek_panel_and_h3_discovery():
    t4 = pd.read_csv(ROOT / "data" / "tables" / "table4_multiweek_session_fe.csv")
    sess = t4[t4["section"] == "Session_Summary"]
    assert int(sess["n_obs"].sum()) >= 12000
    assert "WEEKEND" in set(sess["ny_session"])
    wkd_b = float(sess[sess["ny_session"] == "WEEKEND"]["mean_abs_basis_bps"].iloc[0])
    reg_b = float(sess[sess["ny_session"] == "REGULAR_CASH"]["mean_abs_basis_bps"].iloc[0])
    assert wkd_b > reg_b + 50.0

    t5 = pd.read_csv(ROOT / "data" / "tables" / "table5_h3_overnight_discovery.csv")
    dark = t5[t5["cohort"].str.contains("No Pre-Mkt")].iloc[0]
    assert int(dark["n_reopens"]) >= 300
    assert float(dark["corr_dark_vs_gap"]) > 0.60 and float(dark["p_dark_ret"]) < 1e-10
    assert float(dark["directional_hit_pct"]) > 70.0

    t6 = pd.read_csv(ROOT / "data" / "tables" / "table6_fee_boundary_arb_backtest.csv")
    assert len(t6) == 5
    assert float(t6.iloc[1]["cum_net_ret_pct"]) > 0.0

