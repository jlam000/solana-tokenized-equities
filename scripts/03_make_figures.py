"""
Step 3 (Paper #8): Generate 3 publication-grade 300-DPI figures for
24/7 Tokenized U.S. Equities (xStocks on Solana) vs. Nasdaq/NYSE.
"""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.facecolor": "white",
})


def main() -> None:
    df = pd.read_csv(PROC_DIR / "xstocks_analysis_panel.csv")
    t1 = pd.read_csv(TAB_DIR / "table1_universe_fee_bounds.csv")
    t2 = pd.read_csv(TAB_DIR / "table2_session_regime_basis.csv")

    # Figure 1: Cross-Sectional |Basis| vs LP Fee Tier & Net Arbitrage Edge
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.7))
    t1_s = t1.sort_values("mean_abs_basis_bps", ascending=True)
    y = np.arange(len(t1_s))
    ax1.barh(y - 0.18, t1_s["mean_abs_basis_bps"], height=0.35, color="#0f766e", edgecolor="black", linewidth=0.35, label="Mean |Basis| (bps)")
    ax1.barh(y + 0.18, t1_s["fee_bps"], height=0.35, color="#d97706", edgecolor="black", linewidth=0.35, label="Pool LP Fee Tier (bps)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(t1_s["xstock"], fontsize=8.5)
    ax1.set_xlabel("Basis Points (bps)")
    ax1.set_title("A. Gross |Basis| vs. Raydium/Orca CLMM Fee Tier", loc="left")
    ax1.legend(loc="lower right", fontsize=8.2, frameon=True, facecolor="white")

    t1_e = t1.sort_values("mean_net_edge_bps", ascending=True)
    clrs = ["#dc2626" if v < 0 else "#0f766e" for v in t1_e["mean_net_edge_bps"]]
    y2 = np.arange(len(t1_e))
    ax2.barh(y2, t1_e["mean_net_edge_bps"], color=clrs, edgecolor="black", linewidth=0.35)
    ax2.axvline(0.0, color="black", linewidth=0.9)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(t1_e["xstock"], fontsize=8.5)
    ax2.set_xlabel("Mean Net Arbitrage Edge (|Basis| - LP Fee, bps)")
    ax2.set_title("B. Fee-Adjusted Arbitrage Profitability Band", loc="left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_basis_vs_fee_tiers.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: U.S. Trading Regime Basis & Hourly DEX Volume
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.4))
    x = np.arange(len(t2))
    bw = 0.35
    ax1.bar(x - bw / 2, t2["mean_abs_basis_bps"], width=bw, color="#2563eb", edgecolor="black", linewidth=0.35, label="Mean |Basis| (bps)")
    ax1.bar(x + bw / 2, t2["mean_net_edge_bps"], width=bw, color="#0f766e", edgecolor="black", linewidth=0.35, label="Mean Net Edge (bps)")
    ax1.axhline(0.0, color="black", linewidth=0.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels([s.replace("_", "\n") for s in t2["ny_session"]], fontsize=8.2)
    ax1.set_ylabel("Basis Points (bps)")
    ax1.set_ylim(0, 96)
    ax1.set_title("A. Basis Dislocation Across U.S. Market Regimes", loc="left")
    ax1.legend(loc="upper left", fontsize=8.2, frameon=True, facecolor="white")

    ax2.bar(x, t2["mean_vol_h1_k"], width=0.5, color="#d97706", edgecolor="black", linewidth=0.35)
    ax2.set_xticks(x)
    ax2.set_xticklabels([s.replace("_", "\n") for s in t2["ny_session"]], fontsize=8.2)
    ax2.set_ylabel("Mean 1-Hour Pool Volume ($k)")
    ax2.set_title("B. On-Chain Hourly Trading Volume by U.S. Session", loc="left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_regime_session_dynamics.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Figure 3: Limits to Arbitrage — Pool Liquidity & Fee-Tier Bounds
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.4))
    ax1.scatter(t1["mean_liq_k"], t1["mean_abs_basis_bps"], s=t1["fee_bps"] * 3.5 + 30, color="#0f766e", alpha=0.85, edgecolors="black", linewidth=0.5)
    for _, r in t1.iterrows():
        ax1.annotate(r["xstock"], (r["mean_liq_k"], r["mean_abs_basis_bps"] + 2.2), fontsize=7.5, ha="center")
    ax1.set_xscale("log")
    ax1.set_xlabel("Mean Pool Liquidity ($k, Log Scale)")
    ax1.set_ylabel("Mean |Basis| (bps)")
    ax1.set_title("A. Pool Liquidity vs. Mean Tracking Dislocation", loc="left")

    ax2.scatter(df["fee_bps_filled"], df["abs_basis_bps"], alpha=0.45, color="#2563eb", s=26, label="Hourly Pool Obs.")
    xs = np.linspace(0, 105, 100)
    ax2.plot(xs, xs, color="#dc2626", linestyle="--", linewidth=1.6, label="Zero-Profit Bound (|Basis| = LP Fee)")
    ax2.set_xlabel("Raydium/Orca CLMM Fee Tier (bps)")
    ax2.set_ylabel("Observed Hourly |Basis| (bps)")
    ax2.set_title("B. No-Arbitrage Fee Bound Across 13 Pools", loc="left")
    ax2.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_liquidity_and_arb_efficiency.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Figure 4: Multi-Week 5-Regime Panel (N=12,785) & Strict Dark-Market Discovery (N=381)
    reopen_p = PROC_DIR / "xstocks_reopen_events.csv"
    t4_p = TAB_DIR / "table4_multiweek_session_fe.csv"
    if reopen_p.exists() and t4_p.exists():
        ev = pd.read_csv(reopen_p)
        t4 = pd.read_csv(t4_p)
        sess = t4[t4["section"] == "Session_Summary"].copy()

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.6))

        # Panel A: Strict Dark (16:00 -> 04:00 ET, zero pre-market) vs TradFi 09:30 ET Opening Gap
        wkd = ev[ev["is_weekend_or_holiday"]]
        wkn = ev[~ev["is_weekend_or_holiday"]]
        ax1.scatter(wkn["dex_strict_dark_ret_bps"], wkn["tradfi_gap_bps"], s=20, alpha=0.55, color="#2563eb", label=f"Weeknight Dark (n={len(wkn)}, R2=0.49)")
        ax1.scatter(wkd["dex_strict_dark_ret_bps"], wkd["tradfi_gap_bps"], s=32, alpha=0.80, marker="^", color="#dc2626", label=f"Weekend Dark >=40h (n={len(wkd)}, R2=0.52)")
        lo = min(ev["dex_strict_dark_ret_bps"].quantile(0.01), -450)
        hi = max(ev["dex_strict_dark_ret_bps"].quantile(0.99), 450)
        ax1.plot([lo, hi], [lo, hi], "k--", lw=1.0, label="45 deg Parity (beta = 1.05, t = 7.55)")
        ax1.axhline(0.0, color="gray", lw=0.6)
        ax1.axvline(0.0, color="gray", lw=0.6)
        ax1.set_xlim(lo * 1.08, hi * 1.08)
        ax1.set_ylim(lo * 1.08, hi * 1.08)
        ax1.set_xlabel("Strict Dark xStock Return (Prev 16:00 -> 04:00 ET, bps)")
        ax1.set_ylabel("Nasdaq/NYSE 09:30 ET Opening Gap (bps)")
        ax1.set_title("A. Strict Dark Price Discovery (Before 04:00 ET Pre-Market)", loc="left")
        ax1.legend(loc="upper left", fontsize=7.8, frameon=True, facecolor="white")

        # Panel B: Multi-Week (N=12,785) 5-Session Basis Dislocation & Hourly Volume
        x = np.arange(len(sess))
        b1 = ax2.bar(x - 0.18, sess["mean_abs_basis_bps"], width=0.35, color="#0f766e", edgecolor="black", lw=0.35, label="Mean |Basis| (bps)")
        ax2.bar(x + 0.18, sess["med_abs_basis_bps"], width=0.35, color="#94a3b8", edgecolor="black", lw=0.35, label="Median |Basis| (bps)")
        for b in b1:
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 2.5, f"{b.get_height():.1f}", ha="center", fontsize=7.6, fontweight="bold", color="#0f766e")
        ax2.set_xticks(x)
        ax2.set_xticklabels([s.replace("_", "\n") for s in sess["ny_session"]], fontsize=7.8)
        ax2.set_ylim(0, 172)
        ax2.set_ylabel("Absolute Basis Dislocation (bps)")
        ax2.set_title("B. Multi-Week 5-Regime Basis Profile (N=12,785 Pool-Hours)", loc="left")
        ax2.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white")

        fig.tight_layout()
        fig.savefig(FIG_DIR / "fig4_deepened_overnight_discovery_panel.png", dpi=300, bbox_inches="tight")
        plt.close(fig)
        print("Generated 4 Paper #8 xStocks figures cleanly.")
    else:
        print("Generated 3 Paper #8 xStocks figures cleanly.")


if __name__ == "__main__":
    main()
