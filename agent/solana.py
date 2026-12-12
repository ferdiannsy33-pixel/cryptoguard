"""Solana mainnet verification via public JSON-RPC.

Reads the mint account directly from Solana: mint authority, freeze
authority, decimals, total supply. This is the ground truth behind the
security flags in the memo, independent of any indexer.
"""
import os
import time
import requests

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"


class SolanaError(Exception):
    pass


class Solana:
    def __init__(self, rpc_url=None):
        self.rpc_url = rpc_url or os.environ.get("SOLANA_RPC_URL", DEFAULT_RPC)
        self.session = requests.Session()

    def _call(self, method, params):
        data = None
        for attempt in range(4):
            try:
                r = self.session.post(
                    self.rpc_url,
                    json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                    timeout=25)
                if r.status_code == 429 and attempt < 3:
                    time.sleep(3 * (attempt + 1))
                    continue
                r.raise_for_status()
                data = r.json()
                break
            except requests.RequestException as e:
                if attempt == 3:
                    raise SolanaError(f"Solana RPC {method} failed: {e}")
                time.sleep(2 * (attempt + 1))
        if "error" in data:
            raise SolanaError(f"Solana RPC {method} error: {data['error']}")
        return data.get("result")

    def mint_info(self, address):
        """Parsed mint account: authorities, decimals, supply."""
        result = self._call("getAccountInfo",
                            [address, {"encoding": "jsonParsed"}])
        value = (result or {}).get("value")
        if not value:
            return None
        parsed = value.get("data", {}).get("parsed", {})
        if parsed.get("type") != "mint":
            return {"not_a_mint": True, "owner_program": value.get("owner"),
                    "parsed_type": parsed.get("type"),
                    "endpoint": "Solana RPC getAccountInfo (jsonParsed)"}
        info = parsed.get("info", {})
        return {
            "owner_program": value.get("owner"),
            "mint_authority": info.get("mintAuthority"),
            "freeze_authority": info.get("freezeAuthority"),
            "decimals": info.get("decimals"),
            "supply_raw": info.get("supply"),
            "is_initialized": info.get("isInitialized"),
            "endpoint": "Solana RPC getAccountInfo (jsonParsed)",
        }

    def token_supply(self, address):
        result = self._call("getTokenSupply", [address])
        value = (result or {}).get("value", {})
        return {
            "ui_amount": value.get("uiAmount"),
            "decimals": value.get("decimals"),
            "endpoint": "Solana RPC getTokenSupply",
        }


    def largest_accounts(self, address):
        result = self._call("getTokenLargestAccounts", [address])
        rows = (result or {}).get("value", [])
        return [{"address": r.get("address"), "ui_amount": r.get("uiAmount")}
                for r in rows]
