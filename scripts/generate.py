#!/usr/bin/env python3
"""Generate today's Longtail Daily recap.

Fetches CoinGecko data, computes the recap, and writes:
  docs/data/latest.json          (what the dashboard reads)
  archive/recap-YYYY-MM-DD.json  (dated archive copy)
  docs/data/archive-index.json   (list of archived dates)

Usage:
  COINGECKO_API_KEY=<key> python3 scripts/generate.py
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from coingecko import CoinGeckoClient  # noqa: E402
from recap import build_recap  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def fetch_recap(client):
    global_data = client.global_market()
    majors = client.markets(ids="solana,bitcoin,ethereum", price_change_percentage="24h,7d")
    ecosystem = []
    for page in range(1, 5):
        batch = client.markets(
            category="solana-ecosystem",
            order="market_cap_desc",
            per_page=250,
            page=page,
            price_change_percentage="24h,7d",
        )
        ecosystem.extend(batch)
        if len(batch) < 250:
            break
    categories = client.categories()
    trending = client.trending()
    trending_pools = client.solana_trending_pools()
    try:
        new_pools = client.solana_new_pools()
    except Exception:
        new_pools = {"data": []}
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return build_recap(
        global_data, majors, ecosystem, categories, trending,
        trending_pools, new_pools, generated_at,
    )


def write_recap(recap):
    date = recap["generated_at"][:10]
    data_dir = os.path.join(ROOT, "docs", "data")
    archive_dir = os.path.join(ROOT, "archive")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(archive_dir, exist_ok=True)
    payload = json.dumps(recap, indent=2)
    with open(os.path.join(data_dir, "latest.json"), "w") as f:
        f.write(payload)
    with open(os.path.join(archive_dir, f"recap-{date}.json"), "w") as f:
        f.write(payload)
    dates = sorted(
        name[len("recap-"):-len(".json")]
        for name in os.listdir(archive_dir)
        if name.startswith("recap-") and name.endswith(".json")
    )
    with open(os.path.join(data_dir, "archive-index.json"), "w") as f:
        json.dump({"dates": dates}, f, indent=2)
    return date


def main():
    if not os.environ.get("COINGECKO_API_KEY"):
        print("Set COINGECKO_API_KEY (Analyst plan or above) and re-run.", file=sys.stderr)
        return 2
    recap = fetch_recap(CoinGeckoClient())
    date = write_recap(recap)
    print(f"wrote recap for {date}: docs/data/latest.json, archive/recap-{date}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
