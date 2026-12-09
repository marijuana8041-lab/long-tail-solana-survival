"""Longitudinal tracker (MVP v0.2): re-check pools first seen in earlier
snapshots and record whether they are still alive today.

This is what turns one-off snapshots into a survival curve: the Dec 4
cohort of 20 brand-new pools is re-queried on each later run, so we can
say "X of 20 pools launched on Dec 4 were still alive after N days"
instead of only reporting each day's cross-section.

Uses the same "alive" definition as snapshot.py (reserve > $1,000,
24h volume > 0, 24h trades > 0).

Honest limitation (found 2026-12-10): the per-pool detail endpoint
(`/onchain/networks/solana/pools/{address}`) answers 401 "Requests
without API key are not allowed for this endpoint" on the public API,
so direct re-checks need the Analyst key. When that happens this script
records the block and falls back to an overlap signal: whether a cohort
pool re-appears in any later snapshot's trending/new lists (presence
proves it is still trading; absence proves nothing, so it is reported
as "not seen again", never as dead).
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from coingecko import CoinGeckoClient  # noqa: E402
from snapshot import pool_row  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def load_snapshots():
    snaps = {}
    for f in sorted(os.listdir(DATA)):
        if f.startswith("snapshot-") and f.endswith(".json"):
            with open(os.path.join(DATA, f), encoding="utf-8") as fh:
                s = json.load(fh)
            snaps[s["date"]] = s
    return snaps


def cohorts(snaps):
    """First-seen date for every new-pool address, by snapshot date."""
    seen = {}
    for date in sorted(snaps):
        for p in snaps[date].get("new_pools") or []:
            addr = p.get("address")
            if addr and addr not in seen:
                seen[addr] = {"first_seen": date,
                              "name": p.get("name"),
                              "pool_created_at": p.get("pool_created_at"),
                              "first_alive": p.get("alive")}
    return seen


def later_presence(snaps, first_seen):
    """{address: {date: alive}} for pools seen in snapshots after first_seen."""
    presence = {}
    for date in sorted(snaps):
        if date <= first_seen:
            continue
        for key in ("trending_pools", "new_pools"):
            for p in snaps[date].get(key) or []:
                addr = p.get("address")
                if addr:
                    presence.setdefault(addr, {})[date] = p.get("alive")
    return presence


def main():
    client = CoinGeckoClient(timeout=15)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    snaps = load_snapshots()
    seen = cohorts(snaps)
    print(f"mode: {client.mode} | tracked new-pool addresses: {len(seen)}")
    if not seen:
        print("nothing to track yet")
        return 0

    # One multi-address request, no retry loop: if the endpoint is
    # key-gated it fails fast with 401 and we record that honestly.
    addrs = sorted(seen)
    r = client.pool("solana", ",".join(addrs)) if hasattr(client, "pool") else {}
    direct = {}
    blocked = False
    if r.get("status") == 200:
        for p in (r["data"].get("data") or []):
            row = pool_row(p)
            direct[row["address"]] = row
        print(f"direct recheck: {len(direct)}/{len(addrs)} pools returned")
    else:
        blocked = True
        print(f"direct recheck BLOCKED: HTTP {r.get('status')} — "
              "pool detail endpoint needs the Analyst key; "
              "falling back to overlap signal")

    presence = later_presence(snaps, min(seen[a]["first_seen"] for a in seen))
    out = {"date": today,
           "generated_at_utc": datetime.now(timezone.utc).isoformat(),
           "client_mode": client.mode,
           "direct_recheck_blocked": blocked,
           "direct_recheck_note": ("Pool detail endpoint returns 401 without "
                                   "an API key; direct alive re-checks need "
                                   "the Analyst key." if blocked else ""),
           "cohorts": {}}
    by_first_seen = {}
    for addr, info in seen.items():
        by_first_seen.setdefault(info["first_seen"], []).append(addr)

    for first_seen in sorted(by_first_seen):
        addrs = by_first_seen[first_seen]
        rows = []
        for addr in addrs:
            info = seen[addr]
            cur = direct.get(addr)
            rows.append({
                "address": addr,
                "name": info["name"],
                "pool_created_at": info["pool_created_at"],
                "first_seen": first_seen,
                "first_alive": info["first_alive"],
                "alive_now": (cur["alive"] if cur else None),
                "reserve_usd_now": (cur["reserve_usd"] if cur else None),
                "volume_h24_usd_now": (cur["volume_h24_usd"] if cur else None),
                "tx_h24_now": (cur["tx_h24"] if cur else None),
                "seen_again_after_first_seen": presence.get(addr, {}),
            })
        known = [x for x in rows if x["alive_now"] is not None]
        alive = sum(1 for x in known if x["alive_now"])
        seen_again = sum(1 for x in rows if x["seen_again_after_first_seen"])
        days = (datetime.strptime(today, "%Y-%m-%d").date()
                - datetime.strptime(first_seen, "%Y-%m-%d").date()).days
        out["cohorts"][first_seen] = {
            "cohort_size": len(rows),
            "checked": len(known),
            "alive_now": alive,
            "survival_rate_pct": (round(100.0 * alive / len(known), 1)
                                  if known else None),
            "seen_again_in_later_snapshots": seen_again,
            "days_elapsed": days,
            "pools": rows,
        }
        print(f"cohort {first_seen}: direct {alive}/{len(known)} alive, "
              f"overlap {seen_again}/{len(rows)} seen again, after {days}d")
    path = os.path.join(DATA, f"track-{today}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
