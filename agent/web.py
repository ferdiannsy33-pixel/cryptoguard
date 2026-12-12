"""Minimal web UI, stdlib only. Input ticker/address, get the memo."""
import html
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diligence import Diligence, fmt_usd
from memo import render_memo

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CryptoGuard, Solana Token Risk Memo</title>
<style>body{{font-family:system-ui,sans-serif;max-width:760px;margin:40px auto;
padding:0 16px;background:#0b0e14;color:#e6e6e6}}input{{width:70%;padding:12px;
border-radius:8px;border:1px solid #333;background:#141a24;color:#fff}}
button{{padding:12px 20px;border-radius:8px;border:0;background:#8dc647;
font-weight:700;cursor:pointer}}pre{{white-space:pre-wrap;background:#141a24;
padding:20px;border-radius:12px;line-height:1.55}}small{{color:#9aa4b2}}
.card{{background:#141a24;border:1px solid #263041;border-radius:16px;
padding:22px;margin:22px 0}}.verdict{{display:flex;flex-wrap:wrap;gap:14px;
align-items:center;justify-content:space-between}}.score{{font-size:44px;
font-weight:800;line-height:1}}.label{{font-size:20px;font-weight:800;
letter-spacing:.04em}}.badge{{display:inline-block;padding:7px 12px;
border-radius:999px;font-weight:800}}.red{{background:#5b1620;color:#ffb3ba;
border:1px solid #e5484d}}.ok{{background:#17351f;color:#a7e8b5;
border:1px solid #46a758}}.reasons{{margin:16px 0 4px;padding-left:22px;
line-height:1.55}}.barwrap{{margin-top:18px}}.bar{{display:flex;height:22px;
overflow:hidden;border-radius:999px;background:#263041}}.bar div{{height:100%}}
.top10{{background:#e5484d}}.next40{{background:#f5a524}}.rest{{background:#46a758}}
.legend{{display:flex;flex-wrap:wrap;gap:14px;margin-top:9px;color:#c8d0dc;
font-size:14px}}.dot{{display:inline-block;width:10px;height:10px;
border-radius:50%;margin-right:6px}}#copyBtn{{margin-top:18px;background:#263041;
color:#fff;border:1px solid #3a465c}}#copyStatus{{margin-left:10px;color:#a7e8b5}}
</style></head><body><h1>CryptoGuard</h1>
<p>Enter a ticker or Solana mint address. Every figure comes from the
CoinGecko API and Solana onchain verification. All prices in USD.</p>
<form method="get"><input name="q" placeholder="BONK or a mint address..."
value="{q}"><button>Check Token</button></form>
{body}
<small>Market data by <a href="https://www.coingecko.com">CoinGecko API</a>.
Not financial advice.</small>
<script>
const copyBtn=document.getElementById('copyBtn');
if(copyBtn){{copyBtn.addEventListener('click',async()=>{{
 const text=document.getElementById('summaryText').value;
 const status=document.getElementById('copyStatus');
 try{{await navigator.clipboard.writeText(text);status.textContent='Copied';}}
 catch(e){{const area=document.getElementById('summaryText');
 area.style.display='block';area.select();document.execCommand('copy');
 area.style.display='none';status.textContent='Copied';}}
}});}}
</script></body></html>"""

SEVERITY = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "SAFE": 3}


def _pct(value):
    return max(0.0, min(100.0, float(value)))


def verdict_card(report):
    token = report.get("token") or {}
    name = token.get("name") or "Unlisted token"
    symbol = token.get("symbol") or ""
    score = report.get("risk_score", 0)
    label = report.get("risk_label", "UNKNOWN")
    flags = sorted(report.get("flags") or [],
                   key=lambda item: SEVERITY.get(item[0], 9))
    red_flags = [item for item in flags if item[0] in ("CRITICAL", "HIGH")]
    reasons = flags[:3]
    if red_flags:
        badge = (f'<span class="badge red">RED FLAGS: {len(red_flags)}</span>')
    else:
        badge = '<span class="badge ok">NO RED FLAGS</span>'
    reasons_html = "".join(
        f"<li><strong>{html.escape(level)}:</strong> {html.escape(text)}</li>"
        for level, text in reasons
    ) or "<li>No flags from the available data.</li>"

    holders = report.get("holders") or {}
    top10 = holders.get("top_10_holder_percentage")
    top50 = holders.get("top_50_holder_percentage")
    holder_html = ""
    holder_summary = "Holder concentration unavailable."
    if top10 is not None:
        top10 = _pct(top10)
        # CoinGecko top_holders and token info distribution can use
        # different bases; only split 11 to 50 when it is consistent.
        consistent = top50 is not None and float(top50) > top10
        next40 = _pct(float(top50) - top10) if consistent else 0.0
        rest = max(0.0, 100.0 - top10 - next40)
        holder_summary = f"Top 10 holders control {top10:.2f}% of supply."
        if consistent:
            holder_summary += f" Top 50 holders control {_pct(top50):.2f}%."
        next_pct = "&lt;0.01%" if 0 < next40 < 0.005 else f"{next40:.2f}%"
        next_label = (f"Holders 11 to 50: {next_pct}" if consistent
                      else "Holders 11 to 50: included in everyone else")
        rest_label = ("Everyone else" if consistent
                      else "Everyone outside top 10")
        holder_html = f"""
        <div class="barwrap"><strong>Holder concentration</strong>
        <div class="bar" role="img" aria-label="{html.escape(holder_summary)}">
        <div class="top10" style="width:{top10:.2f}%"></div>
        <div class="next40" style="width:{next40:.2f}%"></div>
        <div class="rest" style="width:{rest:.2f}%"></div></div>
        <div class="legend">
        <span><span class="dot" style="background:#e5484d"></span>Top 10: {top10:.2f}%</span>
        <span><span class="dot" style="background:#f5a524"></span>{next_label}</span>
        <span><span class="dot" style="background:#46a758"></span>{rest_label}: {rest:.2f}%</span>
        </div></div>"""

    price = fmt_usd(token.get("price_usd")) or "unavailable"
    liquidity = fmt_usd(report.get("total_liquidity_usd")) or "unavailable"
    reason_lines = "\n".join(f"{level}: {text}" for level, text in reasons)
    summary = (
        f"CryptoGuard verdict: {name} ({symbol}) has {label} structural "
        f"risk, {score}/100. Price {price}. Top pool liquidity {liquidity}. "
        f"{holder_summary}\nTop reasons:\n{reason_lines}\n"
        "Market data by CoinGecko API. Not financial advice."
    )
    return f"""
    <section class="card" aria-label="Verdict">
      <div class="verdict">
        <div><div class="label">{html.escape(name)} ({html.escape(symbol)})</div>
        <div>Structural risk verdict: <strong>{html.escape(label)}</strong></div>
        <div>Price {html.escape(price)} · Top pool liquidity {html.escape(liquidity)}</div></div>
        <div><div class="score">{score}<small>/100</small></div>{badge}</div>
      </div>
      <h2>Top 3 reasons</h2><ol class="reasons">{reasons_html}</ol>
      {holder_html}
      <button id="copyBtn" type="button">Copy summary</button>
      <span id="copyStatus" aria-live="polite"></span>
      <textarea id="summaryText" style="display:none">{html.escape(summary)}</textarea>
    </section>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        qs = parse_qs(urlparse(self.path).query)
        q = (qs.get("q") or [""])[0].strip()
        body = ""
        if q:
            try:
                report = Diligence().run(q)
                memo = render_memo(report)
                body = verdict_card(report) + f"<pre>{html.escape(memo)}</pre>"
            except Exception as e:
                body = f"<pre>Error: {html.escape(str(e))}</pre>"
        page = PAGE.format(q=html.escape(q), body=body)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode())

    def log_message(self, *a):
        pass


def serve(port):
    print(f"Web UI at http://localhost:{port}")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
