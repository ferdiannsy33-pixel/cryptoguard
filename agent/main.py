#!/usr/bin/env python3
"""CLI: python3 main.py BONK | python3 main.py <solana-mint-address>
       python3 main.py --serve 8000   (web UI)"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from diligence import Diligence
from memo import render_memo


def load_env():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def main():
    load_env()
    ap = argparse.ArgumentParser(description="CryptoGuard, Solana token risk memo agent")
    ap.add_argument("query", nargs="?", help="ticker, name, or Solana mint address")
    ap.add_argument("--json", action="store_true", help="print raw report JSON")
    ap.add_argument("--serve", type=int, metavar="PORT", help="run web UI")
    args = ap.parse_args()

    if args.serve:
        from web import serve
        serve(args.serve)
        return
    if not args.query:
        ap.error("query required (ticker or mint address)")

    try:
        report = Diligence().run(args.query)
    except Exception as e:
        print(f"Failed: {e}")
        print("Try another ticker, or a valid Solana mint address.")
        sys.exit(1)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print(render_memo(report))


if __name__ == "__main__":
    main()
