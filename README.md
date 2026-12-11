# Longtail Daily

A daily Solana market recap and narrative rotation tracker, powered by the
[CoinGecko API](https://www.coingecko.com/en/api). Built for the
**Long Tail** hackathon (Superteam Earn × CoinGecko), Analytics, Data & Media track.

**Live demo:** https://rsuryatna.github.io/longtail-daily/

## What it does

Every generation run produces one dated recap from live CoinGecko data:

- **Headline** — SOL price (24h/7d), global market cap and BTC dominance,
  Fear & Greed.
- **Solana ecosystem** — aggregate market cap and 24h volume across the
  `solana-ecosystem` category, plus **breadth**: the share of liquid
  ecosystem coins trading green. Stablecoins, wrapped assets and tokenized
  funds are excluded (USDT + USDC alone are ~$240B of the raw category
  total and say nothing about Solana risk appetite); the recap reports how
  many coins were excluded.
- **Narrative rotation** — 24h market-cap change for nine tracked
  narratives (RWA, DeFi, Meme, AI, DePIN, Gaming, AI Agents, Solana Meme,
  Liquid Staking), with the strongest/weakest call. A category that moves
  beyond ±25% in 24h is flagged as a likely **composition change** (a large
  token added or removed) and excluded from the rotation call, instead of
  being reported as momentum.
- **Solana movers** — top gainers/losers among liquid ecosystem coins
  (market cap ≥ $5M, 24h volume ≥ $250k, so dust tokens never headline).
- **Onchain pulse** — trending Solana pools (liquidity, volume, 24h change)
  from CoinGecko's onchain endpoints, plus trending searches.
- **Shareable recap** — a copy-ready text recap generated from the same
  numbers the dashboard shows, plus a dated archive of past recaps.

## How CoinGecko API is used

CoinGecko API data is the core of the product; every number on the page
comes from these endpoints (Analyst plan, `x-cg-pro-api-key` header against
`pro-api.coingecko.com`):

| Endpoint | Used for |
|---|---|
| `GET /global` | Total market cap, BTC dominance, Fear & Greed |
| `GET /coins/markets?ids=solana,bitcoin,ethereum` | SOL/BTC headline prices, 24h/7d change |
| `GET /coins/markets?category=solana-ecosystem` (paginated) | Ecosystem aggregate, breadth, movers |
| `GET /coins/categories` | Narrative rotation table |
| `GET /search/trending` | Trending searches |
| `GET /onchain/networks/solana/trending_pools` | Onchain pulse (Solana network data) |
| `GET /onchain/networks/solana/new_pools` | New-pool activity sample |

Solana usage: the product is built on Solana ecosystem market data plus
Solana onchain pool data from the `/onchain/networks/solana/*` endpoints.

Data attribution: "Data by CoinGecko API" is shown in the dashboard footer
and in every generated recap.

## Setup

Requires Python 3.10+ (standard library only) and a CoinGecko API key on
the Analyst plan or above.

```bash
cp .env.example .env        # then put your key in .env
export $(grep -v '^#' .env | xargs)
python3 scripts/generate.py
```

This writes `docs/data/latest.json`, a dated copy in `archive/`, and
`docs/data/archive-index.json`. Serve the dashboard with any static server:

```bash
python3 -m http.server --directory docs 8000
# open http://localhost:8000
```

The published site is the `docs/` folder on GitHub Pages; regenerate and
commit `docs/data/latest.json` to refresh it.

## Layout

```
src/coingecko.py     CoinGecko API client (env key, injectable transport)
src/recap.py         Recap computation (pure functions over API responses)
scripts/generate.py  Fetch -> compute -> write JSON + archive
docs/                Static dashboard (GitHub Pages root)
archive/             Dated recap JSON files
```

## License

MIT. Market data by CoinGecko API. Not financial advice.
