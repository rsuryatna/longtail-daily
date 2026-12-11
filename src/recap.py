"""Recap computation for Longtail Daily.

Pure functions: raw CoinGecko responses in, one recap dict out. Every
number in the recap is either copied from the API response or computed
from it here, so the dashboard and the shareable text never disagree.
"""

NARRATIVE_CATEGORIES = [
    "real-world-assets-rwa",
    "decentralized-finance-defi",
    "meme-token",
    "artificial-intelligence",
    "depin",
    "gaming",
    "ai-agents",
    "solana-meme-coins",
    "liquid-staking",
]

# A category whose 24h market-cap change is beyond this is almost
# certainly a composition change (a large token added or removed),
# not a price move. Flag it instead of reporting it as momentum.
OUTLIER_CATEGORY_CHANGE_PCT = 25.0

# Movers must clear these floors so dust tokens do not headline the recap.
MOVER_MIN_MARKET_CAP = 5_000_000
MOVER_MIN_VOLUME_24H = 250_000

# The solana-ecosystem category includes stablecoins, wrapped assets and
# tokenized funds whose market caps say nothing about Solana risk appetite
# (USDT + USDC alone are ~$240B of the raw category total). Exclude them
# from ecosystem aggregates, breadth and movers; count what was excluded.
EXCLUDED_IDS = {
    "tether", "usd-coin", "usds", "dai", "ethena-usde", "global-dollar",
    "paypal-usd", "ondo-us-dollar-yield", "usd1-wlfi", "first-digital-usd",
    "wrapped-bitcoin", "coinbase-wrapped-btc", "wrapped-ether",
    "hashnote-usyc", "blackrock-usd-institutional-digital-liquidity-fund",
    "pax-gold", "tether-gold",
}


def _is_pegged(coin):
    price = coin.get("current_price")
    change = coin.get("price_change_percentage_24h")
    return (
        price is not None and 0.98 <= price <= 1.02
        and change is not None and abs(change) < 0.5
    )


def _pct(value):
    return None if value is None else round(value, 2)


def build_recap(global_data, majors, ecosystem, categories, trending, trending_pools, new_pools, generated_at):
    sol = next((c for c in majors if c["id"] == "solana"), {})
    btc = next((c for c in majors if c["id"] == "bitcoin"), {})

    eco_all = [c for c in ecosystem if c.get("market_cap")]
    eco = [c for c in eco_all if c["id"] not in EXCLUDED_IDS and not _is_pegged(c)]
    eco_mcap = sum(c["market_cap"] for c in eco)
    eco_volume = sum(c.get("total_volume") or 0 for c in eco)
    movers_pool = [
        c for c in eco
        if c["market_cap"] >= MOVER_MIN_MARKET_CAP
        and (c.get("total_volume") or 0) >= MOVER_MIN_VOLUME_24H
        and c.get("price_change_percentage_24h") is not None
    ]
    green = [c for c in movers_pool if c["price_change_percentage_24h"] > 0]
    breadth = round(100 * len(green) / len(movers_pool), 1) if movers_pool else None
    by_change = sorted(movers_pool, key=lambda c: c["price_change_percentage_24h"], reverse=True)

    def mover(c):
        return {
            "id": c["id"],
            "symbol": c["symbol"].upper(),
            "name": c["name"],
            "price_usd": c["current_price"],
            "change_24h_pct": _pct(c["price_change_percentage_24h"]),
            "market_cap_usd": c["market_cap"],
            "volume_24h_usd": c.get("total_volume"),
            "image": c.get("image"),
        }

    cat_by_id = {c["id"]: c for c in categories}
    narratives = []
    for cid in NARRATIVE_CATEGORIES:
        c = cat_by_id.get(cid)
        if not c or not c.get("market_cap"):
            continue
        change = c.get("market_cap_change_24h")
        narratives.append({
            "id": cid,
            "name": c["name"],
            "market_cap_usd": c["market_cap"],
            "change_24h_pct": _pct(change),
            "volume_24h_usd": c.get("volume_24h"),
            "outlier": change is not None and abs(change) > OUTLIER_CATEGORY_CHANGE_PCT,
        })
    tracked_mcap = sum(n["market_cap_usd"] for n in narratives)
    for n in narratives:
        n["share_pct"] = round(100 * n["market_cap_usd"] / tracked_mcap, 2) if tracked_mcap else None
    narratives.sort(key=lambda n: n["market_cap_usd"], reverse=True)
    rotation = [n for n in narratives if not n["outlier"] and n["change_24h_pct"] is not None]
    strongest = max(rotation, key=lambda n: n["change_24h_pct"], default=None)
    weakest = min(rotation, key=lambda n: n["change_24h_pct"], default=None)

    trending_coins = []
    for entry in trending.get("coins", [])[:10]:
        item = entry["item"]
        trending_coins.append({
            "id": item["id"],
            "symbol": item["symbol"].upper(),
            "name": item["name"],
            "market_cap_rank": item.get("market_cap_rank"),
        })

    pools = []
    for pool in trending_pools.get("data", [])[:10]:
        a = pool["attributes"]
        pools.append({
            "name": a.get("name"),
            "reserve_usd": _num(a.get("reserve_in_usd")),
            "volume_24h_usd": _num((a.get("volume_usd") or {}).get("h24")),
            "change_24h_pct": _pct(_num((a.get("price_change_percentage") or {}).get("h24"))),
            "address": a.get("address"),
        })
    pools.sort(key=lambda p: p["volume_24h_usd"] or 0, reverse=True)

    fear_greed = global_data.get("fear_and_greed_index") or {}
    return {
        "generated_at": generated_at,
        "headline": {
            "sol_price_usd": sol.get("current_price"),
            "sol_change_24h_pct": _pct(sol.get("price_change_percentage_24h")),
            "sol_change_7d_pct": _pct(sol.get("price_change_percentage_7d_in_currency")),
            "btc_price_usd": btc.get("current_price"),
            "btc_change_24h_pct": _pct(btc.get("price_change_percentage_24h")),
            "total_market_cap_usd": global_data["total_market_cap"]["usd"],
            "total_market_cap_change_24h_pct": _pct(global_data["market_cap_change_percentage_24h_usd"]),
            "btc_dominance_pct": _pct(global_data["market_cap_percentage"]["btc"]),
            "fear_and_greed": fear_greed.get("value"),
            "fear_and_greed_label": fear_greed.get("sentiment"),
        },
        "solana_ecosystem": {
            "coins_tracked": len(eco),
            "coins_excluded_stable_wrapped": len(eco_all) - len(eco),
            "market_cap_usd": eco_mcap,
            "volume_24h_usd": eco_volume,
            "breadth_green_pct": breadth,
            "breadth_sample": len(movers_pool),
            "top_gainers": [mover(c) for c in by_change[:5]],
            "top_losers": [mover(c) for c in by_change[-5:]][::-1],
        },
        "narratives": narratives,
        "rotation": {
            "strongest": strongest["name"] if strongest else None,
            "strongest_change_24h_pct": strongest["change_24h_pct"] if strongest else None,
            "weakest": weakest["name"] if weakest else None,
            "weakest_change_24h_pct": weakest["change_24h_pct"] if weakest else None,
        },
        "trending_coins": trending_coins,
        "solana_onchain": {
            "trending_pools": pools,
            "new_pools_24h_sample": len(new_pools.get("data", [])),
        },
    }


def _num(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
