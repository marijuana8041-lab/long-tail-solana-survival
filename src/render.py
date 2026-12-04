"""Render a static HTML dashboard from the latest snapshot JSON.
No build step, no backend: docs/index.html can be served by GitHub Pages.
"""
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def latest_snapshot():
    d = os.path.join(ROOT, "data")
    snaps = sorted(f for f in os.listdir(d)
                   if f.startswith("snapshot-") and f.endswith(".json"))
    if not snaps:
        raise SystemExit("no snapshot found in data/ — run src/snapshot.py first")
    with open(os.path.join(d, snaps[-1]), encoding="utf-8") as f:
        return json.load(f)


def fmt_usd(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    if x >= 1_000_000:
        return f"${x/1_000_000:.2f}M"
    if x >= 1_000:
        return f"${x/1_000:.1f}K"
    return f"${x:.2f}"


def row_html(p):
    badge = ("<span class='alive'>ALIVE</span>" if p["alive"]
             else "<span class='dead'>INACTIVE</span>")
    return ("<tr><td>{name}</td><td>{created}</td><td>{price}</td>"
            "<td>{chg}</td><td>{fdv}</td><td>{vol}</td><td>{tx}</td>"
            "<td>{badge}</td></tr>").format(
        name=(p.get("name") or "—"),
        created=(p.get("pool_created_at") or "—")[:10],
        price=fmt_usd(p.get("price_usd")),
        chg=f"{p.get('price_change_h24_pct', 0):+.1f}%",
        fdv=fmt_usd(p.get("fdv_usd")),
        vol=fmt_usd(p.get("volume_h24_usd")),
        tx=p.get("tx_h24", 0),
        badge=badge)


def main():
    s = latest_snapshot()
    prices = s.get("prices") or {}
    sol = prices.get("solana", {})
    btc = prices.get("bitcoin", {})

    def section(title, pools):
        if not pools:
            return f"<h2>{title}</h2><p>No data in this snapshot.</p>"
        alive = sum(1 for p in pools if p["alive"])
        rows = "\n".join(row_html(p) for p in pools)
        return (f"<h2>{title} — {len(pools)} pools, {alive} alive</h2>"
                "<table><tr><th>Pool</th><th>Created</th><th>Price</th>"
                "<th>24h</th><th>FDV</th><th>Vol 24h</th><th>Tx 24h</th>"
                "<th>Status</th></tr>" + rows + "</table>")

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Solana Launchpad Survival Tracker — {s['date']}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:960px;margin:2em auto;padding:0 1em;color:#222}}
table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{border:1px solid #ddd;padding:6px 8px;text-align:left}}
th{{background:#f4f4f4}}.alive{{color:#0a7d2c;font-weight:700}}.dead{{color:#b00}}
.muted{{color:#666;font-size:13px}}</style></head><body>
<h1>Solana Launchpad Survival Tracker</h1>
<p class="muted">Snapshot {s['date']} · generated {s['generated_at_utc']} ·
Client mode: {s['client_mode']} · Data by CoinGecko API ·
Alive = reserve &gt; ${s['thresholds']['reserve_min_usd']:,.0f} and 24h volume &gt; 0 and 24h trades &gt; 0.
Survival-by-launchpad rates need daily snapshots over 7/30 days; this MVP
records the first snapshot and the pipeline that will produce them.</p>
<p><strong>SOL:</strong> ${sol.get('usd','—')} ({sol.get('usd_24h_change','—')}% 24h) &nbsp;·&nbsp;
<strong>BTC:</strong> ${btc.get('usd','—')} ({btc.get('usd_24h_change','—')}% 24h)</p>
{section("Trending pools on Solana", s.get("trending_pools") or [])}
{section("New pools on Solana", s.get("new_pools") or [])}
<p class="muted">Errors in this snapshot: {len(s.get('errors') or [])} ·
Megafilter probe (Analyst-only endpoint): HTTP {s.get('megafilter_probe', {}).get('status')} ·
Source: <a href="https://github.com/marijuana8041-lab/long-tail-solana-survival">GitHub repo</a></p>
</body></html>"""
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    path = os.path.join(ROOT, "docs", "index.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", path)


if __name__ == "__main__":
    main()
