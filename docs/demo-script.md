# Demo video script (max 3 minutes)

0:00-0:20 Hook. "In Web3 communities, the most common question is simple:
is this token safe? The usual answer is a feeling. This agent answers
with data." Show the terminal.

0:20-0:50 Run `python3 agent/main.py BONK`. Walk the memo: USD price,
24h, 7d and 30d change, market cap, volume. Point at the source
endpoints at the bottom: every number traceable to CoinGecko.

0:50-1:30 Safety. Highlight Solana onchain verification: mint authority
revoked, freeze authority revoked, read directly from Solana mainnet,
not from an indexer. Then run a token by mint address to show address
input works.

1:30-2:10 Risk score and onchain data. Show DEX pool liquidity and
holder concentration from CoinGecko onchain endpoints, then the open
score rules printed in the memo. Run MEW and show the top holder flag.
Show the unavailable data section in keyless mode: the agent says so
plainly and never invents numbers.

2:10-2:40 Web UI. `python3 agent/main.py --serve 8000`, type JUP, the
English memo renders with USD prices. CoinGecko attribution visible.

2:40-3:00 Close. "A research agent for communities: no trading, no
touching funds, every figure sourced." Repo link on screen.

Recording notes: real terminal, real output, no mock data. Zoom the font
up. Record with the Analyst key active so pool and holder sections show
live. Never show the key on screen.
