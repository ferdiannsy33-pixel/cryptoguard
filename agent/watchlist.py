#!/usr/bin/env python3
"""Autonomous watchlist agent for CryptoGuard.

Stores a local token list, rechecks each token on an interval with live
CoinGecko data (plus Solana mint checks), and prints an English,
shareable alert summary when something material changes:

  * top pool liquidity drops sharply (default 20% or more)
  * top 10 holder concentration rises (default 2 percentage points)
  * mint or freeze authority changes
  * honeypot status or GT Score changes materially
  * overall risk score jumps (default 10 points)

Usage:
  python3 watchlist.py add BONK JUP MEW
  python3 watchlist.py list
  python3 watchlist.py remove MEW
  python3 watchlist.py check            # one pass, saves a snapshot
  python3 watchlist.py watch 3600       # repeat every hour until Ctrl C
  python3 watchlist.py watch 3600 --iterations 24

State lives in watchlist.json next to this file (override with
--state PATH or CRYPTOGUARD_WATCHLIST). Prices are USD only.
The CoinGecko key is never read or stored here: with
COINGECKO_SURROGATE=1 the platform attaches the vault credential,
otherwise COINGECKO_API_KEY from the environment is used by the client.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from diligence import Diligence, fmt_usd

DEFAULT_STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "watchlist.json")

THRESHOLDS = {
    "liquidity_drop_pct": 20.0,     # alert if liquidity falls this much
    "holder_rise_pp": 2.0,          # alert if top10 share rises this many pp
    "gt_score_drop": 10.0,          # alert if GT Score falls this much
    "risk_jump": 10,                # alert if risk score rises this much
}


def load_state(path):
    if os.path.exists(path):
        with open(path) as f:
            state = json.load(f)
    else:
        state = {}
    state.setdefault("tokens", [])
    state.setdefault("snapshots", {})
    return state


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, path)


def _num(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def snapshot(report):
    """Pull the watchable fields out of a diligence report."""
    tok = report.get("token") or {}
    holders = report.get("holders") or {}
    mint = report.get("mint") or {}
    info = report.get("token_info") or {}
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "name": tok.get("name"),
        "symbol": tok.get("symbol") or report.get("query", "").upper(),
        "address": report.get("address"),
        "price_usd": tok.get("price_usd"),
        "market_cap_usd": tok.get("market_cap_usd"),
        "total_liquidity_usd": report.get("total_liquidity_usd"),
        "top_10_holder_percentage": _num(holders.get("top_10_holder_percentage")),
        "holder_count": holders.get("holder_count"),
        "mint_authority": mint.get("mint_authority"),
        "freeze_authority": mint.get("freeze_authority"),
        "is_honeypot": info.get("is_honeypot"),
        "gt_score": _num(info.get("gt_score")),
        "risk_score": report.get("risk_score"),
        "risk_label": report.get("risk_label"),
        "sources": report.get("sources", []),
    }


def compare(old, new, thresholds=THRESHOLDS):
    """Return a list of alert strings for material changes old -> new."""
    alerts = []
    if not old:
        return alerts
    liq_old, liq_new = _num(old.get("total_liquidity_usd")), _num(new.get("total_liquidity_usd"))
    if liq_old and liq_new is not None and liq_old > 0:
        drop = (liq_old - liq_new) / liq_old * 100
        if drop >= thresholds["liquidity_drop_pct"]:
            alerts.append(
                f"Liquidity dropped {drop:.1f}%: {fmt_usd(liq_old)} -> "
                f"{fmt_usd(liq_new)} (top pools, CoinGecko onchain).")
    h_old = _num(old.get("top_10_holder_percentage"))
    h_new = _num(new.get("top_10_holder_percentage"))
    if h_old is not None and h_new is not None:
        rise = h_new - h_old
        if rise >= thresholds["holder_rise_pp"]:
            alerts.append(
                f"Holder concentration rose {rise:.2f} pp: top 10 holders "
                f"now control {h_new:.2f}% of supply (was {h_old:.2f}%).")
    for field, label in (("mint_authority", "Mint authority"),
                         ("freeze_authority", "Freeze authority")):
        if old.get(field) != new.get(field):
            alerts.append(
                f"{label} changed: {old.get(field) or 'revoked'} -> "
                f"{new.get(field) or 'revoked'} (Solana mainnet).")
    if old.get("is_honeypot") != new.get("is_honeypot"):
        alerts.append(
            f"Honeypot status changed: {old.get('is_honeypot')} -> "
            f"{new.get('is_honeypot')} (CoinGecko token security).")
    gt_old, gt_new = _num(old.get("gt_score")), _num(new.get("gt_score"))
    if gt_old is not None and gt_new is not None:
        if float(gt_old) - float(gt_new) >= thresholds["gt_score_drop"]:
            alerts.append(
                f"GT Score fell {float(gt_old) - float(gt_new):.1f} points: "
                f"{float(gt_old):.1f} -> {float(gt_new):.1f}.")
    r_old, r_new = old.get("risk_score"), new.get("risk_score")
    if r_old is not None and r_new is not None:
        if r_new - r_old >= thresholds["risk_jump"]:
            alerts.append(
                f"Risk score jumped {r_old} -> {r_new} "
                f"({new.get('risk_label')}).")
    return alerts


def render_summary(results):
    """English shareable summary for WhatsApp, Telegram, or X."""
    lines = ["CryptoGuard watchlist check",
             datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), ""]
    for query, snap, alerts, error in results:
        if error:
            lines.append(f"{query}: check failed ({error})")
            continue
        price = fmt_usd(snap["price_usd"]) if snap["price_usd"] is not None else "n/a"
        liq = (fmt_usd(snap["total_liquidity_usd"])
               if snap["total_liquidity_usd"] is not None else "n/a")
        top10 = snap["top_10_holder_percentage"]
        top10_s = f"{top10:.2f}%" if top10 is not None else "n/a"
        lines.append(
            f"{snap['symbol']} ({snap['name'] or query}): price {price}, "
            f"top pool liquidity {liq}, top 10 holders {top10_s}, "
            f"risk {snap['risk_score']}/100 {snap['risk_label']}.")
        if alerts:
            for a in alerts:
                lines.append(f"  ALERT: {a}")
        else:
            lines.append("  No material change since the last check.")
    lines += ["", "Data: CoinGecko API and Solana mainnet. "
              "Research only, not financial advice."]
    return "\n".join(lines)


def run_check(state, diligence=None):
    diligence = diligence or Diligence()
    results = []
    for query in state["tokens"]:
        try:
            snap = snapshot(diligence.run(query))
            alerts = compare(state["snapshots"].get(query), snap)
            state["snapshots"][query] = snap
            results.append((query, snap, alerts, None))
        except Exception as e:  # keep watching the rest of the list
            results.append((query, None, [], str(e)))
    return results


def main():
    ap = argparse.ArgumentParser(description="CryptoGuard watchlist agent")
    ap.add_argument("--state", default=os.environ.get(
        "CRYPTOGUARD_WATCHLIST", DEFAULT_STATE), help="state file path")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_add = sub.add_parser("add", help="add tickers or mint addresses")
    p_add.add_argument("tokens", nargs="+")
    p_rm = sub.add_parser("remove", help="remove tokens")
    p_rm.add_argument("tokens", nargs="+")
    sub.add_parser("list", help="show watched tokens")
    sub.add_parser("check", help="run one check pass now")
    p_watch = sub.add_parser("watch", help="check repeatedly on an interval")
    p_watch.add_argument("interval", type=int, help="seconds between checks")
    p_watch.add_argument("--iterations", type=int, default=0,
                         help="stop after N checks (0 means run until Ctrl C)")
    args = ap.parse_args()

    state = load_state(args.state)
    if args.cmd == "add":
        for t in args.tokens:
            if t not in state["tokens"]:
                state["tokens"].append(t)
        save_state(args.state, state)
        print("Watching:", ", ".join(state["tokens"]) or "(empty)")
    elif args.cmd == "remove":
        state["tokens"] = [t for t in state["tokens"] if t not in args.tokens]
        for t in args.tokens:
            state["snapshots"].pop(t, None)
        save_state(args.state, state)
        print("Watching:", ", ".join(state["tokens"]) or "(empty)")
    elif args.cmd == "list":
        print("\n".join(state["tokens"]) or "(empty watchlist)")
    elif args.cmd in ("check", "watch"):
        if not state["tokens"]:
            print("Watchlist is empty. Add a token first: "
                  "python3 watchlist.py add BONK")
            sys.exit(1)
        rounds = 1 if args.cmd == "check" else (args.iterations or None)
        done = 0
        while rounds is None or done < rounds:
            results = run_check(state)
            save_state(args.state, state)
            print(render_summary(results), flush=True)
            done += 1
            if rounds is None or done < rounds:
                time.sleep(args.interval)


if __name__ == "__main__":
    main()
