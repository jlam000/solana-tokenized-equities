"""Fetch 60-day 1-hour CME E-mini S&P 500 (ES=F), Nasdaq-100 (NQ=F), BTC-USD, and SOL-USD
for Paper #8's incremental dark-market price discovery horse-race & Fri 17:00->Sun 18:00 ET
total-TradFi-blackout natural experiment.
"""
from __future__ import annotations

import time
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 xStocksCMEHorseRace/1.0"})


def fetch_yahoo_1h(ticker: str, label: str) -> pd.DataFrame:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    r = S.get(url, params={"range": "60d", "interval": "1h", "includePrePost": "true"}, timeout=25)
    if r.status_code != 200:
        print(f"[WARN] {ticker} HTTP {r.status_code}")
        return pd.DataFrame()
    res = r.json()["chart"]["result"][0]
    ts = res["timestamp"]
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame(
        {
            "timestamp_utc": pd.to_datetime(ts, unit="s", utc=True),
            "open": q.get("open"),
            "close": q.get("close"),
            "volume": q.get("volume"),
        }
    ).dropna(subset=["close"])
    df["snapshot_hour_utc"] = df["timestamp_utc"].dt.floor("h")
    df = df.groupby("snapshot_hour_utc", as_index=False).last().sort_values("snapshot_hour_utc")
    df["instrument"] = label
    print(f"[OK] {label:8s} ({ticker:8s}): {len(df):4d} 1h bars ({df['snapshot_hour_utc'].min()} -> {df['snapshot_hour_utc'].max()})")
    return df


def main() -> None:
    frames = []
    for ticker, lbl in [("ES=F", "ES_FUT"), ("NQ=F", "NQ_FUT"), ("BTC-USD", "BTC"), ("SOL-USD", "SOL")]:
        d = fetch_yahoo_1h(ticker, lbl)
        if not d.empty:
            frames.append(d)
        time.sleep(0.25)
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(RAW_DIR / "yahoo_futures_crypto_1h.csv", index=False)
    print(f"Saved {len(out)} rows to data/raw/yahoo_futures_crypto_1h.csv")


if __name__ == "__main__":
    main()
