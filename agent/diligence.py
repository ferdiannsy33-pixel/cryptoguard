"""Due-diligence pipeline: resolve input, gather CoinGecko + Solana data,
score risk from sourced figures only. Missing data stays missing."""
import re

from coingecko import CoinGecko, CoinGeckoError
from solana import Solana, SolanaError

SOLANA_ADDR = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def fmt_usd(v):
    if v is None:
        return None
    if abs(v) >= 1e9:
        return f"${v/1e9:,.2f}B"
    if abs(v) >= 1e6:
        return f"${v/1e6:,.2f}M"
    if abs(v) >= 1e3:
        return f"${v:,.0f}"
    if abs(v) >= 100:
        return f"${v:,.2f}"
    if abs(v) >= 1:
        return f"${v:,.4f}"
    return f"${v:.8f}".rstrip("0").rstrip(".")


def fmt_pct(v):
    return None if v is None else f"{v:+.2f}%"


class Diligence:
    def __init__(self, cg=None, sol=None):
        self.cg = cg or CoinGecko()
        self.sol = sol or Solana()

    def resolve(self, query):
        """Ticker/name or Solana mint address -> (coin_id, solana_address, notes)."""
        query = query.strip()
        notes = []
        if SOLANA_ADDR.match(query):
            try:
                coin, label = self.cg.coin_by_contract("solana", query)
                notes.append(f"Address recognized by CoinGecko as {coin.get('id')} [{label}]")
                return coin.get("id"), query, notes
            except CoinGeckoError as e:
                notes.append(f"Address is not listed on CoinGecko ({e}); "
                             "analysis continues with Solana onchain data only.")
                return None, query, notes
        coins, label = self.cg.search(query)
        if not coins:
            raise ValueError(f"'{query}' was not found on CoinGecko [{label}]")
        q = query.lower()
        exact = [c for c in coins if c.get("symbol", "").lower() == q
                 or c.get("id") == q]
        pick = (exact or coins)[0]
        notes.append(f"Top search result: {pick['name']} ({pick['symbol']}) "
                     f"rank {pick.get('market_cap_rank')} [{label}]")
        return pick["id"], None, notes

    def run(self, query):
        coin_id, address, notes = self.resolve(query)
        report = {"query": query, "coin_id": coin_id, "address": address,
                  "notes": notes, "sources": [], "flags": [], "missing": []}

        coin = None
        if coin_id:
            coin, label = self.cg.coin(coin_id)
            report["sources"].append(label)
            platforms = coin.get("platforms") or {}
            if not address:
                address = platforms.get("solana")
                report["address"] = address
            md = coin.get("market_data") or {}
            report["token"] = {
                "name": coin.get("name"), "symbol": (coin.get("symbol") or "").upper(),
                "rank": coin.get("market_cap_rank"),
                "categories": coin.get("categories") or [],
                "price_usd": (md.get("current_price") or {}).get("usd"),
                "market_cap_usd": (md.get("market_cap") or {}).get("usd"),
                "fdv_usd": (md.get("fully_diluted_valuation") or {}).get("usd"),
                "volume_24h_usd": (md.get("total_volume") or {}).get("usd"),
                "change_24h": md.get("price_change_percentage_24h"),
                "change_7d": md.get("price_change_percentage_7d"),
                "change_30d": md.get("price_change_percentage_30d"),
                "ath_change_pct": (md.get("ath_change_percentage") or {}).get("usd"),
                "circulating": md.get("circulating_supply"),
                "total_supply": md.get("total_supply"),
                "max_supply": md.get("max_supply"),
            }
            report["comparables"] = self._comparables(coin, report)

        if address:
            self._solana_checks(address, report)
            self._onchain_checks(address, report)
        else:
            report["missing"].append(
                "This token has no Solana address on CoinGecko, "
                "so onchain checks were skipped.")

        self._score(report)
        return report

    def _comparables(self, coin, report):
        cats = [c for c in (coin.get("categories") or [])
                if "Ecosystem" not in c and "Index" not in c]
        if not cats:
            return []
        try:
            all_cats, _ = self.cg.categories_list()
            name_to_id = {c["name"]: c["category_id"] for c in all_cats}
            cat_id = name_to_id.get(cats[0])
            if not cat_id:
                return []
            rows, label = self.cg.category_coins(cat_id, per_page=8)
            report["sources"].append(label)
            report["comparable_category"] = cats[0]
            return [{"name": r["name"], "symbol": r["symbol"].upper(),
                     "market_cap_usd": r.get("market_cap"),
                     "change_24h": r.get("price_change_percentage_24h")}
                    for r in rows if r["id"] != coin.get("id")][:5]
        except CoinGeckoError as e:
            report["missing"].append(f"Comparable tokens unavailable ({e}).")
            return []

    def _solana_checks(self, address, report):
        try:
            mint = self.sol.mint_info(address)
            if not mint:
                report["flags"].append(("CRITICAL",
                    "Mint address not found on Solana mainnet."))
                return
            if mint.get("not_a_mint"):
                report["flags"].append(("CRITICAL",
                    "This address is not a Solana token mint "
                    f"(account type: {mint.get('parsed_type') or 'unknown'}). "
                    "Do not transact with this address as a token."))
                report["mint"] = mint
                report["sources"].append(mint["endpoint"])
                return
            report["mint"] = mint
            report["sources"].append(mint["endpoint"])
            if mint["mint_authority"]:
                report["flags"].append(("HIGH",
                    "Mint authority is still active, supply can be increased at any time "
                    f"by {mint['mint_authority'][:8]}..."))
            else:
                report["flags"].append(("SAFE",
                    "Mint authority is revoked, supply cannot be increased."))
            if mint["freeze_authority"]:
                report["flags"].append(("MEDIUM",
                    "Freeze authority is still active, token accounts can be frozen "
                    f"by {mint['freeze_authority'][:8]}..."))
            else:
                report["flags"].append(("SAFE",
                    "Freeze authority is revoked."))
            supply = self.sol.token_supply(address)
            report["supply"] = supply
            report["sources"].append(supply["endpoint"])
        except SolanaError as e:
            report["missing"].append(f"Solana RPC check failed: {e}")

    def _onchain_checks(self, address, report):
        if not self.cg.has_key:
            self._largest_fallback(address, report)
            report["missing"].append(
                "CoinGecko onchain pool liquidity, holder concentration, and "
                "token security data need an Analyst API key and are unavailable "
                "in keyless mode.")
            return
        try:
            pools, label = self.cg.onchain_pools("solana", address)
            report["sources"].append(label)
            parsed = []
            pools_sorted = sorted(pools, key=lambda p: _f(p.get("attributes", {}).get("reserve_in_usd")) or 0, reverse=True)
            for p in pools_sorted[:5]:
                a = p.get("attributes", {})
                parsed.append({
                    "name": a.get("name"),
                    "dex": (p.get("relationships", {}).get("dex", {})
                            .get("data", {}) or {}).get("id"),
                    "reserve_usd": _f(a.get("reserve_in_usd")),
                    "volume_24h_usd": _f((a.get("volume_usd") or {}).get("h24")),
                    "price_change_24h": _f((a.get("price_change_percentage") or {}).get("h24")),
                })
            report["pools"] = parsed
            total_liq = sum(p["reserve_usd"] or 0 for p in parsed)
            report["total_liquidity_usd"] = total_liq
            if total_liq == 0:
                report["flags"].append(("HIGH",
                    "No DEX pool liquidity detected."))
            elif total_liq < 50_000:
                report["flags"].append(("HIGH",
                    f"Top pool liquidity is thin, total {fmt_usd(total_liq)}."))
        except CoinGeckoError as e:
            report["missing"].append(f"Pool data unavailable ({e}).")
        try:
            holders, label = self.cg.onchain_top_holders("solana", address)
            report["sources"].append(label)
            rows = holders.get("holders") or []
            pcts = [float(r["percentage"]) for r in rows
                    if r.get("percentage") is not None]
            if pcts:
                report["holders"] = {
                    "top_10_holder_percentage": round(sum(pcts[:10]), 2),
                    "top_50_holder_percentage": round(sum(pcts[:50]), 2)}
                if sum(pcts[:10]) > 50:
                    report["flags"].append(("HIGH",
                        f"Top 10 holders control {sum(pcts[:10]):.1f}% of supply."))
        except CoinGeckoError as e:
            report["missing"].append(f"Holder data unavailable ({e}).")
        try:
            info, label = self.cg.onchain_token_info("solana", address)
            report["sources"].append(label)
            report["token_info"] = {
                k: info.get(k) for k in ("gt_score", "is_honeypot")
                if k in info}
            h = info.get("holders") or {}
            if h.get("count") is not None:
                report.setdefault("holders", {})["holder_count"] = h["count"]
            dist = h.get("distribution_percentage") or {}
            if dist.get("top_10") is not None:
                report.setdefault("holders", {})["top_10_holder_percentage"] = dist["top_10"]
            if info.get("is_honeypot") == "unknown":
                report["flags"].append(("MEDIUM",
                    "CoinGecko cannot confirm the honeypot status."))
            elif info.get("is_honeypot"):
                report["flags"].append(("CRITICAL",
                    "CoinGecko flags this token as a honeypot."))
            gt = info.get("gt_score")
            if gt is not None and float(gt) < 50:
                report["flags"].append(("MEDIUM",
                    f"CoinGecko trust score (GT Score) is low: {float(gt):.1f}."))
        except CoinGeckoError as e:
            report["missing"].append(f"Onchain security info unavailable ({e}).")

    def _largest_fallback(self, address, report):
        try:
            rows = self.sol.largest_accounts(address)
            supply = (report.get("supply") or {}).get("ui_amount")
            if rows and supply:
                top10 = sum(r["ui_amount"] or 0 for r in rows[:10]) / supply * 100
                report["holders"] = {"top_10_holder_percentage": round(top10, 2),
                                     "source_note": "Solana getTokenLargestAccounts"}
                report["sources"].append("Solana RPC getTokenLargestAccounts")
                if top10 > 50:
                    report["flags"].append(("HIGH",
                        f"Top 10 token accounts control {top10:.1f}% of supply "
                        "(direct Solana data; may include DEX pools)."))
        except Exception:
            pass

    def _score(self, report):
        """Transparent rule score 0-100 risk, from sourced flags only."""
        score, reasons = 20, ["base 20"]
        weights = {"CRITICAL": 45, "HIGH": 25, "MEDIUM": 12, "SAFE": -8}
        for level, _text in report["flags"]:
            score += weights.get(level, 0)
            reasons.append(f"{level} {weights.get(level, 0):+d}")
        tok = report.get("token") or {}
        mc, vol = tok.get("market_cap_usd"), tok.get("volume_24h_usd")
        if mc and vol:
            ratio = vol / mc
            if ratio < 0.01:
                score += 10; reasons.append("volume/mcap <1% +10")
            elif ratio > 0.2:
                score += 8; reasons.append("volume/mcap >20% (speculative) +8")
        if tok.get("rank") and tok["rank"] > 500:
            score += 10; reasons.append("rank >500 +10")
        if not report.get("token"):
            score += 35; reasons.append("token not listed on CoinGecko +35")
        if tok.get("ath_change_pct") is not None and tok["ath_change_pct"] < -90:
            score += 8; reasons.append("down >90% from ATH +8")
        if tok.get("fdv_usd") and tok.get("market_cap_usd") and \
                tok["fdv_usd"] > 2 * tok["market_cap_usd"]:
            score += 8; reasons.append("FDV >2x market cap (dilution) +8")
        if report["missing"]:
            score += 5; reasons.append("incomplete data +5")
        report["risk_score"] = max(0, min(100, score))
        report["risk_reasons"] = reasons
        s = report["risk_score"]
        report["risk_label"] = ("LOW" if s < 30 else "MEDIUM" if s < 55
                                else "HIGH" if s < 75 else "VERY HIGH")


def _f(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None
