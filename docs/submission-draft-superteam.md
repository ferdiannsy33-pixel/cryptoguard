# Superteam Earn submission draft, Long Tail

Prepared 12 Dec 2026. Status: not published, video not uploaded, not submitted.

## Project title

CryptoGuard, Solana Token Risk Memo Powered by CoinGecko Data

## One line summary

A due diligence agent that turns a ticker or Solana mint address into a sourced English risk memo, with every figure from the CoinGecko API and Solana mainnet, all prices in USD.

## Copy ready description

Web3 community members constantly ask whether a token is safe, and usually get opinions. This agent answers with data. Input a ticker or mint address and it resolves the token through CoinGecko search and contract lookup, pulls USD price, multi window change, market cap, FDV, volume and same category comparables, reads DEX pool liquidity and holder concentration from CoinGecko onchain endpoints, and verifies mint and freeze authority directly on Solana mainnet. The memo prints a transparent rule based risk score with every reason, lists the source endpoint behind the figures, and says plainly when data is unavailable instead of inventing it. It never trades and never touches funds. Built during the hackathon in December 2026 for the AI Agents track. CoinGecko data is attributed in the memo, the web UI, and the README.

## Real result evidence if the form asks

Example BONK and JUP memos were generated live on 12 Dec 2026 with Analyst onchain data. BONK top five pool liquidity was about 500,150 USD, holder count 1,015,312, top 10 holder share 40.40 percent, risk score 24 of 100. JUP top five pool liquidity was about 2.23 million USD, holder count 824,539, top 10 holder share 64.71 percent, risk score 57 of 100. Honeypot status for both was unknown from CoinGecko and the memo states it as is. Figures move with the market, so regenerate before quoting.

## Links still empty

1. Public GitHub repo link: NOT YET, repo is still local and unpublished.
2. Demo video link, max 3 minutes: NOT YET, video not uploaded. A local render exists at docs/demo-long-tail.mp4 but it still shows the old Indonesian memo, so re-render or re-record in English before upload.
3. Live app or public demo link: NOT YET. The listing allows the repo link instead when there is no public UI, so fill this with the repo link after publishing.
4. Fer Superteam Earn profile link: fill from Fer account at submit time, never stored in the repo.

## Execution order

1. Re-render or record the demo video using docs/demo-narration.md, check duration under 3 minutes and make sure no key is visible.
2. Publish the public GitHub repo after Fer agrees, with the same repo name as the clone address in the README, then test a clean clone and run it exactly from the README like a judge.
3. Upload the video to YouTube, Loom, or X with access for anyone who has the link.
4. Fill the repo and video links into the submission form, Fer reviews the final version.
5. Submit on the Long Tail listing before 16 Dec 2026 at 06:59 WIB.

## Local repo security check

Checked 12 Dec 2026 before publishing. No API key, password, token, or private key found in repo files. No .env file in the repo and it is listed in .gitignore. The .env.example key field is empty. Long strings found are only public mint addresses and the Solana token program address, all public data. The CoinGecko key stays in the secure vault and is never written to a file, env, log, or chat.

Note before publishing: local changes must all be committed so the public repo holds the final English version with onchain data.
