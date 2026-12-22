"""
Hourly automated collector (Paper #8 foundation): 24/7 Tokenized U.S. Equities
on Solana (xStocks on Raydium/Orca via DexScreener) vs. Nasdaq / NYSE
Cash & Extended-Hours Benchmark Quotes (via Yahoo Finance).

Appends timestamped hourly rows to:
  - data/archive/xstocks_hourly.csv
  - data/archive/collector_health.csv
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "archive"
CONFIG_PATH = ROOT / "scripts" / "xstocks_universe.json"

NY_TZ = ZoneInfo("America/New_York")

UNIVERSE = [
    {"xstock": "SPYx",   "equity": "SPY",   "pair_address": "4pCZCVEiYyT4efNdXUdL2tJF8VGMgiMXrZWq6FiNXhRw", "dex": "raydium", "quote": "USDC"},
    {"xstock": "QQQx",   "equity": "QQQ",   "pair_address": "GMjGLWzvK75LPetrgAmdeXnvxc4fUuQPwJxeQqTDU1aG", "dex": "raydium", "quote": "USDC"},
    {"xstock": "TSLAx",  "equity": "TSLA",  "pair_address": "8aDaBQkTrS6HVMjyc6EZebgdiaXhLYGriDWKWWp1NpFF", "dex": "raydium", "quote": "USDC"},
    {"xstock": "NVDAx",  "equity": "NVDA",  "pair_address": "49iMatQtoyabsYAQc8GafVq6aeBFVDxSRH44oiatyyw6", "dex": "raydium", "quote": "USDC"},
    {"xstock": "AAPLx",  "equity": "AAPL",  "pair_address": "CKwJZwm7oj3nu4653N1EpDrqXbXAYXoPFiPeEnLouF8y", "dex": "raydium", "quote": "USDC"},
    {"xstock": "METAX",  "equity": "META",  "pair_address": "DpzGDvRfwDk4xfydfjRoSeE9fm1mQnTd3zQaSKhw1oE6", "dex": "raydium", "quote": "USDC"},
    {"xstock": "MSFTx",  "equity": "MSFT",  "pair_address": "D6bRhQUcR9B7bPbbqgxpE17MjyUjBtr8hHQCcJoHrrv1", "dex": "raydium", "quote": "USDC"},
    {"xstock": "AMZNx",  "equity": "AMZN",  "pair_address": "6m5aXAve4uh6Kt4ytKyCLWNMjd8PYP5vujwNCtycrUiD", "dex": "raydium", "quote": "USDC"},
    {"xstock": "GOOGLx", "equity": "GOOGL", "pair_address": "GxgCVoHKS4yWz2DqYML2vgXDLVHCwGSy76MMjbKejnZk", "dex": "orca",    "quote": "USDC"},
    {"xstock": "COINx",  "equity": "COIN",  "pair_address": "A4D97SV1dfCffDo58FEJtZoYycqVTaGVZiDdLiZffDNK", "dex": "orca",    "quote": "SOL"},
    {"xstock": "MSTRx",  "equity": "MSTR",  "pair_address": "2ngTuP7xA581dqX9uJkGRqxmKuehY3k4SDfPebeoRG2J", "dex": "raydium", "quote": "SOL"},
    {"xstock": "CRCLx",  "equity": "CRCL",  "pair_address": "GYqHjuDzTiw7i52Xv1qohDE6eJr6eSZpsrBVikGZyaFV", "dex": "raydium", "quote": "USDC"},
    {"xstock": "HOODx",  "equity": "HOOD",  "pair_address": "DXWbip5LducMAbDSSpLYz9Xik3253EPeAYQufQtx7LXs", "dex": "raydium", "quote": "USDC"},
]

SESS = requests.Session()
SESS.headers.update({"User-Agent": "SolanaTokenizedEquitiesResearch/1.0", "Accept": "application/json"})


def classify_ny_session(now_utc: datetime) -> str:
    ny = now_utc.astimezone(NY_TZ)
    wd = ny.weekday()
    if wd >= 5:
        return "WEEKEND"
    hm = ny.hour * 60 + ny.minute
    if 4 * 60 <= hm < 9 * 60 + 30:
        return "PRE_MARKET"
    if 9 * 60 + 30 <= hm < 16 * 60:
        return "REGULAR_CASH"
    if 16 * 60 <= hm < 20 * 60:
        return "AFTER_HOURS"
    return "OVERNIGHT_CLOSED"


def fetch_yahoo_equity(sym: str) -> dict:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2d&interval=5m&includePrePost=true"
    r = SESS.get(url, timeout=15)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    meta = res["meta"]
    ts_list = res.get("timestamp") or []
    closes = res["indicators"]["quote"][0].get("close") or []
    last_px = None
    last_ts = None
    for t, c in zip(reversed(ts_list), reversed(closes)):
        if c is not None:
            last_px = float(c)
            last_ts = int(t)
            break
    reg_px = meta.get("regularMarketPrice")
    prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")
    return {
        "tradfi_last_px": last_px if last_px is not None else (float(reg_px) if reg_px is not None else None),
        "tradfi_reg_close_px": float(reg_px) if reg_px is not None else None,
        "tradfi_prev_close_px": float(prev_close) if prev_close is not None else None,
        "tradfi_last_ts_utc": datetime.fromtimestamp(last_ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if last_ts else None,
    }


def fetch_pool_fees_bps(ds_pairs: dict) -> dict[str, float]:
    """Fetch live CLMM LP fee tiers (bps) for Raydium v3 and Orca v2 pools."""
    fee_map: dict[str, float] = {}
    ray_addrs = [p["pairAddress"] for p in ds_pairs.values() if p.get("dexId") == "raydium" and p.get("pairAddress")]
    orca_addrs = [p["pairAddress"] for p in ds_pairs.values() if p.get("dexId") == "orca" and p.get("pairAddress")]

    if ray_addrs:
        try:
            r = SESS.get(f"https://api-v3.raydium.io/pools/info/ids?ids={','.join(ray_addrs)}", timeout=15)
            if r.status_code == 200:
                for p in (r.json().get("data") or []):
                    if p and p.get("id") and p.get("feeRate") is not None:
                        fee_map[p["id"].lower()] = round(float(p["feeRate"]) * 10000.0, 2)
        except Exception:
            pass

    for pa in orca_addrs:
        try:
            r = SESS.get(f"https://api.orca.so/v2/solana/pools/{pa}", timeout=12)
            if r.status_code == 200:
                d = r.json().get("data") or {}
                if d.get("feeRate") is not None:
                    fee_map[pa.lower()] = round(float(d["feeRate"]) / 100.0, 2)
        except Exception:
            pass

    return fee_map


def collect_once() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc)
    snap_ts = now_utc.strftime("%Y-%m-%d %H:00:00+00:00")
    exact_ts = now_utc.strftime("%Y-%m-%d %H:%M:%S+00:00")
    session_lbl = classify_ny_session(now_utc)

    # Deduplicate pair addresses cleanly (note SPYx casing duplicate normalized)
    unique_pairs = {}
    for item in UNIVERSE:
        unique_pairs[item["pair_address"].lower()] = item
    items = list(unique_pairs.values())

    addrs = ",".join(i["pair_address"] for i in items)
    ds_resp = SESS.get(f"https://api.dexscreener.com/latest/dex/pairs/solana/{addrs}", timeout=20)
    ds_resp.raise_for_status()
    ds_pairs = {p["pairAddress"].lower(): p for p in (ds_resp.json().get("pairs") or [])}
    fee_map = fetch_pool_fees_bps(ds_pairs)

    # Fetch TradFi reference per unique underlying ticker
    equities = sorted({i["equity"] for i in items})
    tradfi_map = {}
    for eq in equities:
        try:
            tradfi_map[eq] = fetch_yahoo_equity(eq)
        except Exception:
            tradfi_map[eq] = {"tradfi_last_px": None, "tradfi_reg_close_px": None, "tradfi_prev_close_px": None, "tradfi_last_ts_utc": None}

    rows = []
    for item in items:
        pa = item["pair_address"].lower()
        p = ds_pairs.get(pa)
        if not p:
            continue
        dex_px = float(p.get("priceUsd")) if p.get("priceUsd") else None
        tf = tradfi_map.get(item["equity"], {})
        ref_px = tf.get("tradfi_last_px")
        reg_px = tf.get("tradfi_reg_close_px")
        basis_vs_last_bps = ((dex_px / ref_px) - 1.0) * 10000.0 if (dex_px and ref_px) else None
        basis_vs_reg_bps = ((dex_px / reg_px) - 1.0) * 10000.0 if (dex_px and reg_px) else None
        fee_bps = fee_map.get(pa)
        basis_net_of_fee_bps = (abs(basis_vs_last_bps) - fee_bps) if (basis_vs_last_bps is not None and fee_bps is not None) else None

        rows.append({
            "snapshot_hour_utc": snap_ts,
            "captured_utc": exact_ts,
            "ny_session": session_lbl,
            "xstock": item["xstock"],
            "equity": item["equity"],
            "dex_id": p.get("dexId"),
            "quote_token": p.get("quoteToken", {}).get("symbol"),
            "pair_address": p.get("pairAddress"),
            "fee_bps": fee_bps,
            "dex_price_usd": dex_px,
            "dex_liq_usd": float((p.get("liquidity") or {}).get("usd") or 0.0),
            "vol_h1_usd": float((p.get("volume") or {}).get("h1") or 0.0),
            "vol_h24_usd": float((p.get("volume") or {}).get("h24") or 0.0),
            "buys_h1": int(((p.get("txns") or {}).get("h1") or {}).get("buys") or 0),
            "sells_h1": int(((p.get("txns") or {}).get("h1") or {}).get("sells") or 0),
            "chg_h1_pct": (p.get("priceChange") or {}).get("h1"),
            "tradfi_last_px": ref_px,
            "tradfi_reg_close_px": reg_px,
            "tradfi_last_ts_utc": tf.get("tradfi_last_ts_utc"),
            "basis_vs_last_bps": basis_vs_last_bps,
            "basis_vs_reg_bps": basis_vs_reg_bps,
            "basis_net_of_fee_bps": basis_net_of_fee_bps,
        })

    out_csv = DATA_DIR / "xstocks_hourly.csv"
    new_df = pd.DataFrame(rows)
    if out_csv.exists():
        old_df = pd.read_csv(out_csv)
        comb = pd.concat([old_df, new_df], ignore_index=True)
        comb = comb.drop_duplicates(subset=["snapshot_hour_utc", "pair_address"], keep="last").sort_values(["snapshot_hour_utc", "xstock"])
    else:
        comb = new_df.sort_values(["snapshot_hour_utc", "xstock"])
    comb.to_csv(out_csv, index=False)

    health_csv = DATA_DIR / "collector_health.csv"
    h_row = pd.DataFrame([{
        "captured_utc": exact_ts,
        "snapshot_hour_utc": snap_ts,
        "ny_session": session_lbl,
        "pools_captured": len(new_df),
        "equities_with_ref": int(new_df["tradfi_last_px"].notna().sum()) if len(new_df) else 0,
    }])
    if health_csv.exists():
        h_all = pd.concat([pd.read_csv(health_csv), h_row], ignore_index=True)
    else:
        h_all = h_row
    h_all.to_csv(health_csv, index=False)

    print(f"Captured {len(new_df)} xStocks pools ({session_lbl}) at {exact_ts}; archive total={len(comb)} rows.")
    return len(new_df)


if __name__ == "__main__":
    n = collect_once()
    if n < 8:
        raise SystemExit(f"Too few xStocks captured: {n}")
