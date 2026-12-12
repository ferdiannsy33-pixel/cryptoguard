"""CoinGecko REST client.

Works keyless on public endpoints for testing. With COINGECKO_API_KEY set
(Analyst plan from the hackathon), onchain endpoints unlock: pools,
liquidity, top holders, token security.
Every response is tagged with the endpoint it came from so the memo can
attribute each figure.
"""
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import requests

PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"


class CoinGeckoError(Exception):
    pass


class CoinGecko:
    def __init__(self, api_key=None, plan=None):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY", "").strip()
        # Optional vault surrogate mode: the key stays in the credential
        # vault and is attached by the platform, never read by this code.
        self.surrogate = os.environ.get("COINGECKO_SURROGATE", "").strip() == "1"
        self.plan = (plan or os.environ.get("COINGECKO_PLAN", "analyst")).lower()
        self.base = PRO_BASE if (self.api_key or self.surrogate) else PUBLIC_BASE
        self.session = requests.Session()
        self.session.headers["accept"] = "application/json"
        if self.api_key:
            header = "x-cg-pro-api-key" if self.plan != "demo" else "x-cg-demo-api-key"
            self.session.headers[header] = self.api_key
            if self.plan == "demo":
                self.base = PUBLIC_BASE

    @property
    def has_key(self):
        return bool(self.api_key or self.surrogate)

    def _get_surrogate(self, path, params):
        import sys
        sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
        from dynamic_credentials import add_surrogate_to_request, read_json_response

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args):
                raise RuntimeError("redirect refused")

        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"accept": "application/json"})
        add_surrogate_to_request(
            req, "custom.coingecko",
            allowed_hosts=["pro-api.coingecko.com", "api.coingecko.com"])
        try:
            with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as r:
                return read_json_response(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:200]
            raise CoinGeckoError(f"GET {path} failed HTTP {e.code}: {body}")

    def get(self, path, params=None, retries=3):
        """GET with rate-limit backoff. Returns (json, endpoint_label)."""
        url = self.base + path
        label = "GET " + path
        if self.surrogate and not self.api_key:
            return self._get_surrogate(path, params), label
        for attempt in range(retries):
            try:
                r = self.session.get(url, params=params, timeout=25)
            except requests.RequestException as e:
                if attempt == retries - 1:
                    raise CoinGeckoError(f"network error on {label}: {e}")
                time.sleep(2 * (attempt + 1))
                continue
            if r.status_code == 429:
                wait = int(r.headers.get("Retry-After", 10))
                if attempt == retries - 1:
                    raise CoinGeckoError(f"rate limited on {label}")
                time.sleep(min(wait, 30))
                continue
            if r.status_code in (401, 403):
                raise CoinGeckoError(
                    f"{label} needs an API key (HTTP {r.status_code})")
            if r.status_code == 404:
                raise CoinGeckoError(f"{label} not found (HTTP 404)")
            if r.status_code >= 400:
                raise CoinGeckoError(f"{label} failed HTTP {r.status_code}: {r.text[:200]}")
            return r.json(), label
        raise CoinGeckoError(f"{label} failed after retries")

    # ---- public endpoints (keyless OK) ----
    def search(self, query):
        data, label = self.get("/search", {"query": query})
        return data.get("coins", []), label

    def coin(self, coin_id):
        data, label = self.get(
            f"/coins/{coin_id}",
            {"localization": "false", "tickers": "false",
             "market_data": "true", "community_data": "false",
             "developer_data": "false", "sparkline": "false"})
        return data, label

    def coin_by_contract(self, platform, address):
        data, label = self.get(f"/coins/{platform}/contract/{address}")
        return data, label

    def category_coins(self, category_id, per_page=10):
        data, label = self.get(
            "/coins/markets",
            {"vs_currency": "usd", "category": category_id,
             "order": "market_cap_desc", "per_page": per_page, "page": 1,
             "price_change_percentage": "24h"})
        return data, label

    def categories_list(self):
        data, label = self.get("/coins/categories/list")
        return data, label

    # ---- onchain endpoints (Analyst key) ----
    def onchain_token(self, network, address):
        data, label = self.get(f"/onchain/networks/{network}/tokens/{address}")
        return data.get("data", {}).get("attributes", {}), label

    def onchain_pools(self, network, address):
        data, label = self.get(
            f"/onchain/networks/{network}/tokens/{address}/pools",
            {"page": 1})
        return data.get("data", []), label

    def onchain_top_holders(self, network, address):
        data, label = self.get(
            f"/onchain/networks/{network}/tokens/{address}/top_holders")
        return data.get("data", {}).get("attributes", {}), label

    def onchain_token_info(self, network, address):
        data, label = self.get(
            f"/onchain/networks/{network}/tokens/{address}/info")
        return data.get("data", {}).get("attributes", {}), label
