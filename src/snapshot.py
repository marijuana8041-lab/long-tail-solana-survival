"""Snapshot pipeline (MVP v0.1): pull live Solana data from CoinGecko API
and write one dated snapshot JSON.

What counts as "alive" in v0.1 (transparent, tunable):
  - reserve_in_usd > 1,000  (still has real liquidity)
  - h24 transactions > 0    (still trading)
  - h24 volume_usd > 0
Survival rates by launchpad / by age cohort need snapshots accumulated
over days; v0.1 builds the pipeline and the schema, and records the
first snapshot. Nothing is fabricated: every number comes from the
live API response, and raw responses are kept under data/raw/.
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from coingecko import CoinGeckoClient  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESERVE_MIN_USD = 1000.0


def _f(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def classify(pool_attr):
    reserve = _f(pool_attr.get("reserve_in_usd"))
    vol = pool_attr.get("volume_usd") or {}
    tx = pool_attr.get("transactions") or {}
    h24 = tx.get("h24") or {}
    tx24 = (h24.get("buys") or 0) + (h24.get("sells") or 0)
    alive = reserve > RESERVE_MIN_USD and _f(vol.get("h24")) > 0 and tx24 > 0
    return {
        "alive": alive,
        "reserve_usd": reserve,
        "volume_h24_usd": _f(vol.get("h24")),
        "tx_h24": tx24,
    }


def pool_row(p):
    a = p.get("attributes", {})
    base = (p.get("relationships", {}).get("base_token", {})
            .get("data", {}))
    row = {
        "pool_id": p.get("id"),
        "address": a.get("address"),
        "name": a.get("name"),
        "base_token_id": base.get("id"),
        "pool_created_at": a.get("pool_created_at"),
        "fdv_usd": _f(a.get("fdv_usd")),
        "market_cap_usd": _f(a.get("market_cap_usd")),
        "price_usd": _f(a.get("base_token_price_usd")),
        "price_change_h24_pct": _f((a.get("price_change_percentage") or {}).get("h24")),
    }
    row.update(classify(a))
    return row


def main():
    client = CoinGeckoClient()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print(f"mode: {client.mode} | base: {client.base}")

    out = {"date": today,
           "generated_at_utc": datetime.now(timezone.utc).isoformat(),
           "client_mode": client.mode,
           "source": "CoinGecko API (api.coingecko.com / pro-api.coingecko.com)",
           "thresholds": {"reserve_min_usd": RESERVE_MIN_USD},
           "prices": None, "trending_pools": [], "new_pools": [],
           "errors": []}

    r = client.simple_price()
    if r.get("status") == 200:
        out["prices"] = r["data"]
        print("prices:", r["data"], f"({r['latency_s']}s)")
    else:
        out["errors"].append({"endpoint": "simple/price", "detail": r})
        print("prices FAILED:", r)

    for key, fn in (("trending_pools", client.trending_pools),
                    ("new_pools", client.new_pools)):
        r = fn()
        if r.get("status") == 200:
            pools = r["data"].get("data", [])
            out[key] = [pool_row(p) for p in pools]
            alive = sum(1 for x in out[key] if x["alive"])
            print(f"{key}: {len(pools)} pools, {alive} alive "
                  f"({r['latency_s']}s)")
        else:
            out["errors"].append({"endpoint": key, "detail": r})
            print(f"{key} FAILED:", r)

    # Megafilter is Analyst-only: probe once, record the outcome honestly.
    r = client.megafilter()
    out["megafilter_probe"] = {"status": r.get("status"),
                               "note": "Analyst-exclusive endpoint; "
                               "expected to fail without the Analyst key."}
    print("megafilter probe:", r.get("status"))

    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    path = os.path.join(ROOT, "data", f"snapshot-{today}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("wrote", path)
    print("errors:", len(out["errors"]))
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
