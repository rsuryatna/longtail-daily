"""CoinGecko API client for Longtail Daily.

Reads the API key from the COINGECKO_API_KEY environment variable and sends
it in the x-cg-pro-api-key header against the Pro API host (Analyst plan
and above). A custom transport can be injected for tests or alternative
credential stores; it receives (url, headers) and returns parsed JSON.
"""
import json
import os
import urllib.parse
import urllib.request

BASE_URL = "https://pro-api.coingecko.com/api/v3"


def _default_transport(url, headers):
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


class CoinGeckoClient:
    def __init__(self, api_key=None, transport=None):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.transport = transport or _default_transport

    def get(self, path, params=None):
        url = BASE_URL + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"accept": "application/json"}
        if self.api_key:
            headers["x-cg-pro-api-key"] = self.api_key
        return self.transport(url, headers)

    # --- endpoints used by the recap generator ---
    def global_market(self):
        return self.get("/global")["data"]

    def markets(self, **params):
        params.setdefault("vs_currency", "usd")
        return self.get("/coins/markets", params)

    def categories(self):
        return self.get("/coins/categories")

    def trending(self):
        return self.get("/search/trending")

    def solana_trending_pools(self):
        return self.get("/onchain/networks/solana/trending_pools")

    def solana_new_pools(self):
        return self.get("/onchain/networks/solana/new_pools")
