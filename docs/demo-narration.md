# Demo video narration, max 3 minutes

Record with the Analyst API key active so pool and holder sections show live. Use a real terminal and real output. Enlarge the terminal font before recording. Never show a .env file or the key.

## Seconds 0 to 20, hook

On screen: empty terminal, then the project title CryptoGuard.

Narration: In Web3 communities the most common question is whether a token is safe or not. The usual answer is just a feeling. This agent answers with CoinGecko data and direct verification on Solana.

## Seconds 20 to 55, memo from a ticker

On screen: run python3 agent/main.py BONK and scroll the memo slowly.

Narration: Just enter a ticker. The memo shows the USD price, price change, market cap, volume, and same category comparable tokens. Every figure comes from the CoinGecko API and its source endpoint is printed at the bottom of the memo.

## Seconds 55 to 95, Solana safety

On screen: highlight the onchain verification section, then run one token by its Solana mint address.

Narration: Safety does not trust an indexer alone. The agent reads the mint account directly from Solana mainnet to check mint authority, freeze authority, decimals, and total supply. If mint authority is still active, the memo raises a high risk flag.

## Seconds 95 to 135, pools and holders

On screen: highlight the DEX pool liquidity and holder concentration sections from the Analyst data.

Narration: CoinGecko onchain data shows Solana pool liquidity and how much the top holders control. Those two things usually decide whether a long tail token is worth touching or should be avoided.

Note for keyless recording: show the unavailable data section and say the agent is honest when data cannot be fetched, it never invents numbers. The final version should be recorded with the key active.

## Seconds 135 to 160, risk score

On screen: highlight the risk score and its reasons in the memo.

Narration: The risk score uses open rules. Every point that raises or lowers the score is printed with its reason, so anyone can check it instead of trusting a mystery number.

## Seconds 160 to 180, close and web UI

On screen: run python3 agent/main.py --serve 8000, open the web UI, enter JUP, show the memo and CoinGecko attribution, then show the public repo address.

Narration: A research agent for communities. No trading, no touching funds, every figure sourced, all prices in USD. The code and setup steps are in this repo.

## Pre upload checks

Duration no more than 3 minutes. Anyone with the link can open the video. No API key visible on screen. Output shown is live, not a mockup. CoinGecko attribution visible at least once.
