"""English memo generator. Every figure comes from the report
dict, which only holds API responses. No figure, no sentence."""
from datetime import datetime, timezone

from diligence import fmt_pct, fmt_usd


def render_memo(r):
    tok = r.get("token") or {}
    name = tok.get("name") or "Unlisted token"
    sym = tok.get("symbol") or ""
    now = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")
    lines = [f"# CryptoGuard Due Diligence Memo: {name} ({sym})" if sym
             else "# CryptoGuard Solana Token Due Diligence Memo",
             f"Generated {now} by CryptoGuard, a Solana token risk agent. "
             "Every figure comes from the CoinGecko API and Solana mainnet, "
             "with source endpoints listed at the bottom.",
             ""]
    for n in r.get("notes", []):
        lines.append(n)
    if r.get("address"):
        lines.append(f"Solana mint address: `{r['address']}`")
        lines.append(f"Verify it yourself: https://solscan.io/token/{r['address']}")
    if r.get("coin_id"):
        lines.append(f"CoinGecko: https://www.coingecko.com/en/coins/{r['coin_id']}")
    if tok.get("rank"):
        lines.append(f"CoinGecko market cap rank: #{tok['rank']}")
    if tok.get("categories"):
        lines.append("Categories: " + ", ".join(tok["categories"][:5]))
    lines.append("")

    lines.append("## Price and market")
    if tok.get("price_usd") is not None:
        lines.append(f"Price {fmt_usd(tok['price_usd'])}.")
    for label, key in (("24h", "change_24h"), ("7d", "change_7d"),
                       ("30d", "change_30d")):
        if tok.get(key) is not None:
            lines.append(f"{label} change: {fmt_pct(tok[key])}.")
    if tok.get("market_cap_usd"):
        lines.append(f"Market cap {fmt_usd(tok['market_cap_usd'])}"
                     + (f", FDV {fmt_usd(tok['fdv_usd'])}" if tok.get("fdv_usd") else "")
                     + ".")
    if tok.get("volume_24h_usd"):
        lines.append(f"24h volume {fmt_usd(tok['volume_24h_usd'])}.")
        if tok.get("market_cap_usd"):
            ratio = tok["volume_24h_usd"] / tok["market_cap_usd"] * 100
            lines.append(f"Volume to market cap ratio {ratio:.2f}%.")
    if tok.get("ath_change_pct") is not None:
        lines.append(f"Distance from ATH: {fmt_pct(tok['ath_change_pct'])}.")
    lines.append("")

    if r.get("pools"):
        lines.append("## DEX pool liquidity (Solana)")
        for p in r["pools"]:
            lines.append(f"Pool {p['name']} on {p['dex']}: reserve "
                         f"{fmt_usd(p['reserve_usd'])}, 24h volume "
                         f"{fmt_usd(p['volume_24h_usd'])}.")
        lines.append(f"Total top pool liquidity "
                     f"{fmt_usd(r.get('total_liquidity_usd'))}.")
        lines.append("")

    holders = r.get("holders") or {}
    if holders:
        lines.append("## Holder concentration")
        if holders.get("holder_count") is not None:
            lines.append(f"Holder count: {int(holders['holder_count']):,}.")
        if holders.get("top_10_holder_percentage") is not None:
            lines.append("Top 10 holder share: "
                         f"{float(holders['top_10_holder_percentage']):.2f}%.")
        lines.append("")

    if r.get("mint"):
        m = r["mint"]
        lines.append("## Solana onchain verification")
        lines.append(f"Token program: {m['owner_program']}. "
                     f"Decimals: {m['decimals']}.")
        if r.get("supply", {}).get("ui_amount") is not None:
            lines.append(f"Total onchain supply: "
                         f"{r['supply']['ui_amount']:,.0f} tokens.")
        lines.append("")

    lines.append("## Security flags")
    for level, text in r["flags"]:
        lines.append(f"[{level}] {text}")
    if not r["flags"]:
        lines.append("No flags from the available data.")
    lines.append("")

    if r.get("comparables"):
        lines.append(f"## Comparable tokens in {r.get('comparable_category','')}")
        for c in r["comparables"]:
            lines.append(f"{c['name']} ({c['symbol']}): market cap "
                         f"{fmt_usd(c['market_cap_usd'])}, 24h "
                         f"{fmt_pct(c['change_24h'])}.")
        lines.append("")

    if r["missing"]:
        lines.append("## Unavailable data")
        for m in r["missing"]:
            lines.append(m)
        lines.append("")

    lines.append("## Risk conclusion")
    lines.append(f"Structural risk score {r['risk_score']}/100 ({r['risk_label']}). "
                 "This score rates token structure (authority, liquidity, concentration, dilution), not price prospects. Computed from open rules: "
                 + ", ".join(r["risk_reasons"]) + ".")
    lines.append("This memo is research material, not financial advice. "
                 "Always verify the mint address before any transaction.")
    lines.append("")
    lines.append("## Data sources")
    for s in r["sources"]:
        lines.append(f"CoinGecko/Solana: {s}" if s.startswith("GET")
                     else s)
    lines.append("Market data by CoinGecko API (https://www.coingecko.com). "
                 "Mint verification by Solana mainnet RPC.")
    return "\n".join(lines)
