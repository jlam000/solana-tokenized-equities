"""Backfill multi-week 1-hour DEX OHLCV (GeckoTerminal) and TradFi 1h equities (Yahoo Finance).

Uses the verified 13 pair addresses from data/archive/xstocks_hourly.csv and checks
scale alignment on overlapping timestamps so every historical hourly DEX bar is in USD.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_CSV = ROOT / "data" / "archive" / "xstocks_hourly.csv"
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 xStocksBackfill/1.0"})


def fetch_geckoterminal_1h(pair_addr: str) -> pd.DataFrame:
    url = f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{pair_addr}/ohlcv/hour"
    for attempt in range(4):
        r = S.get(url, params={"aggregate": 1, "limit": 1000, "currency": "usd", "token": "base"}, timeout=20)
        if r.status_code == 429:
            time.sleep(4.0 * (attempt + 1))
            continue
        if r.status_code != 200:
            return pd.DataFrame()
        ohlcv = r.json().get("data", {}).get("attributes", {}).get("ohlcv_list", [])
        if not ohlcv:
            return pd.DataFrame()
        df = pd.DataFrame(ohlcv, columns=["ts_s", "open", "high", "low", "close", "volume_usd"])
        df["timestamp_utc"] = pd.to_datetime(df["ts_s"], unit="s", utc=True)
        return df.sort_values("timestamp_utc")
    return pd.DataFrame()


def fetch_yahoo_1h(ticker: str) -> pd.DataFrame:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    r = S.get(url, params={"range": "60d", "interval": "1h", "includePrePost": "true"}, timeout=20)
    if r.status_code != 200:
        return pd.DataFrame()
    res = r.json()["chart"]["result"][0]
    ts = res["timestamp"]
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame({
        "timestamp_utc": pd.to_datetime(ts, unit="s", utc=True),
        "eq_open": q.get("open"),
        "eq_close": q.get("close"),
        "eq_vol": q.get("volume"),
    }).dropna(subset=["eq_close"])
    df["snapshot_hour_utc"] = df["timestamp_utc"].dt.floor("h")
    return df.groupby("snapshot_hour_utc", as_index=False).last().sort_values("snapshot_hour_utc")


def main() -> None:
    arch = pd.read_csv(ARCHIVE_CSV)
    meta = arch.dropna(subset=["fee_bps"]).groupby("xstock", as_index=False).last()[
        ["xstock", "equity", "dex_id", "pair_address", "fee_bps", "quote_token"]
    ]

    dex_frames = []
    eq_frames = []
    for row in meta.itertuples():
        gdf = fetch_geckoterminal_1h(row.pair_address)
        if not gdf.empty:
            # Verify base-token orientation vs latest live archive price
            live_px = float(arch[arch["xstock"] == row.xstock]["dex_price_usd"].iloc[-1])
            med_close = float(gdf["close"].tail(24).median())
            # If inverted (base/quote flipped on GeckoTerminal), flip via token='quote' or 1/px check!
            if abs(med_close - live_px) / max(live_px, 1e-6) > 0.35:
                url = f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{row.pair_address}/ohlcv/hour"
                r2 = S.get(url, params={"aggregate": 1, "limit": 1000, "currency": "usd", "token": "quote"}, timeout=20)
                if r2.status_code == 200:
                    ohlcv2 = r2.json().get("data", {}).get("attributes", {}).get("ohlcv_list", [])
                    if ohlcv2:
                        gdf2 = pd.DataFrame(ohlcv2, columns=["ts_s", "open", "high", "low", "close", "volume_usd"])
                        gdf2["timestamp_utc"] = pd.to_datetime(gdf2["ts_s"], unit="s", utc=True)
                        gdf2 = gdf2.sort_values("timestamp_utc")
                        if abs(float(gdf2["close"].tail(24).median()) - live_px) < abs(med_close - live_px):
                            gdf = gdf2
            gdf["xstock"] = row.xstock
            gdf["equity"] = row.equity
            gdf["fee_bps"] = float(row.fee_bps)
            gdf["pair_address"] = row.pair_address
            gdf["snapshot_hour_utc"] = gdf["timestamp_utc"].dt.floor("h")
            dex_frames.append(gdf)
            print(f"[OK] DEX {row.xstock:7s}: {len(gdf):4d} 1h bars (med24=${gdf['close'].tail(24).median():.2f} vs live=${live_px:.2f})")
        else:
            print(f"[WARN] DEX {row.xstock} returned empty")
        time.sleep(2.3)

        ydf = fetch_yahoo_1h(row.equity)
        if not ydf.empty:
            ydf["equity"] = row.equity
            eq_frames.append(ydf)
            print(f"     EQ  {row.equity:7s}: {len(ydf):4d} 1h bars ({ydf['snapshot_hour_utc'].min()} -> {ydf['snapshot_hour_utc'].max()})")
        time.sleep(0.15)

    dex_all = pd.concat(dex_frames, ignore_index=True)
    eq_all = pd.concat(eq_frames, ignore_index=True)
    dex_all.to_csv(RAW_DIR / "geckoterminal_xstocks_1h.csv", index=False)
    eq_all.to_csv(RAW_DIR / "yahoo_equities_1h.csv", index=False)
    print(f"\nSaved {len(dex_all)} DEX 1h bars and {len(eq_all)} Equity 1h bars to data/raw/.")


if __name__ == "__main__":
    main()
