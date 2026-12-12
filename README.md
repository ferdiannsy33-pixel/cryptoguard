# CryptoGuard, Solana Token Risk Memo Powered by CoinGecko Data

A Solana token due diligence agent. Give it a ticker or a Solana mint
address; it writes a short English risk memo where every figure comes
from the CoinGecko API or Solana mainnet, with the source endpoint
listed at the bottom. All prices are shown in USD. No invented numbers:
if data is unavailable, the memo says so.

Built for the Long Tail hackathon (AI Agents track, CoinGecko x Superteam)
during the hackathon window, December 2026. It serves a real community
problem: members constantly ask "is this token safe?" and deserve an
answer grounded in data instead of opinion.

## What it checks

- Price in USD, 24h / 7d / 30d change, market cap, FDV, volume,
  volume-to-market-cap ratio, distance from ATH (CoinGecko)
- DEX pool liquidity on Solana: reserves, 24h volume per pool (CoinGecko
  onchain, Analyst key)
- Holder concentration: holder count and top 10 share (CoinGecko
  onchain, Analyst key)
- Mint and freeze authority, decimals, total supply, read directly from
  Solana mainnet (JSON-RPC `getAccountInfo`, `getTokenSupply`)
- Same-category comparable tokens by market cap (CoinGecko categories)
- A transparent rule-based risk score (0-100). Every point added or
  removed is printed in the memo with its reason.

The agent never trades and never touches funds. Research only.

## Screenshots

Real output, generated live on 12 Dec 2026 with Analyst onchain data:

![BONK memo with onchain pools and holders](docs/memo-onchain.png)
![Web UI with JUP memo](docs/web-ui.png)

Full sample memos: [BONK](examples/memo-bonk.md),
[JUP](examples/memo-jup.md), [MEW](examples/memo-mew.md),
[by mint address](examples/memo-by-address.md).

## Setup

Requires Python 3.10+.

```bash
git clone https://github.com/Ferdiannsy33-pixel/long-tail-coingecko.git
cd long-tail-coingecko
pip install -r requirements.txt
cp .env.example .env   # optional: add your CoinGecko API key
python3 agent/main.py BONK
python3 agent/main.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
python3 agent/main.py JUP --json
python3 agent/main.py --serve 8000   # web UI at http://localhost:8000
```

Without an API key it runs on CoinGecko public endpoints: search, coin
data, categories and comparables work; onchain pools, holders and token
security are reported as unavailable in the memo. With an Analyst key in
`.env` (`COINGECKO_API_KEY`), the onchain endpoints unlock automatically.

## How CoinGecko API is used

CoinGecko is the data core. Endpoints used:

- `GET /search` to resolve a ticker or name to a coin id
- `GET /coins/{id}` for price in USD, market cap, FDV, volume,
  multi-window change, ATH distance, categories, and the Solana mint
  address from `platforms.solana`
- `GET /coins/solana/contract/{address}` to resolve a mint address back
  to a coin
- `GET /coins/categories/list` and `GET /coins/markets?category=...` for
  same-category comparables
- Onchain (Analyst): `GET /onchain/networks/solana/tokens/{address}/pools`
  for DEX liquidity, `.../top_holders` for holder concentration,
  `.../info` for token security metadata

The client handles 429 rate limits with backoff, switches between the
public and pro-api hosts based on key presence, and tags every response
with its endpoint so the memo can attribute each figure. Market data is
attributed to CoinGecko in the memo, the web UI, and this README,
following the CoinGecko attribution guide.

## How Solana is used

Solana is the ground truth for safety. For every token with a Solana mint,
the agent reads the mint account directly from Solana mainnet via
JSON-RPC (`getAccountInfo` with jsonParsed, plus `getTokenSupply`) and
checks whether mint authority and freeze authority are revoked, the
decimals, and the onchain total supply. A token whose mint authority is
still live can be inflated at any time; the memo flags that as high risk
regardless of what any indexer says. Pool and holder data are scoped to
the Solana network (`solana`) in CoinGecko's onchain API. Users can point
`SOLANA_RPC_URL` at their own RPC.

## Risk score

Open rules, printed in every memo: base 20; critical flag +45, high +25,
medium +12, safe finding -8; volume/market-cap under 1% +10, over 20% +8;
rank beyond 500 +10; incomplete data +5. Clamped to 0-100.

## Watchlist agent

CryptoGuard also runs on its own. Add tokens once, then let the agent
recheck them on an interval and print a shareable English summary with
alerts when something material changes: top pool liquidity dropping 20%
or more, top 10 holder concentration rising 2 percentage points or more,
mint or freeze authority changing, honeypot status changing, GT Score
falling 10 points or more, or the risk score jumping 10 points or more.

```bash
cd agent
python3 watchlist.py add BONK JUP MEW
python3 watchlist.py check          # one pass, saves a snapshot
python3 watchlist.py watch 3600     # repeat every hour until Ctrl C
python3 watchlist.py list
python3 watchlist.py remove MEW
```

State is stored locally in `agent/watchlist.json` (gitignored). Prices
are USD only. Example live output:

```text
CryptoGuard watchlist check
BONK (Bonk): price $0.00000186, top pool liquidity $547,099, top 10 holders 40.40%, risk 24/100 LOW.
JUP (Jupiter): price $0.19093, top pool liquidity $2.33M, top 10 holders 64.71%, risk 57/100 HIGH.
MEW (cat in a dogs world): price $0.00024698, top pool liquidity $11.75M, top 10 holders 77.38%, risk 71/100 HIGH.
Data: CoinGecko API and Solana mainnet. Research only, not financial advice.
```

## Layout

- `agent/coingecko.py` CoinGecko REST client (keyless + Analyst)
- `agent/solana.py` Solana mainnet mint verification
- `agent/diligence.py` pipeline, flags, risk score
- `agent/memo.py` English memo generator
- `agent/main.py` CLI, `agent/web.py` web UI (stdlib only)
- `agent/watchlist.py` autonomous watchlist agent with change alerts
- `examples/` real memos generated live
- `docs/` screenshots, demo script and narration, screenshot plan,
  submission draft and checklist

Data by [CoinGecko API](https://www.coingecko.com). Not financial advice.
