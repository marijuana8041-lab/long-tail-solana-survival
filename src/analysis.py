"""Cross-sectional analysis (MVP v0.2): survival by pool age bucket and
price history across all snapshots.

Age buckets are computed from each pool's onchain creation time vs the
snapshot date, so even a single snapshot yields a survival curve by age:
pools created <1d ago vs 1-3d vs 3-7d vs 7-30d vs >30d. Longitudinal
survival (same pools re-checked days later) lives in data/track-*.json
and is summarised here too. Output: data/analysis.json.
"""
import json
import os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

BUCKETS = [("<1d", 0, 1), ("1-3d", 1, 3), ("3-7d", 3, 7),
           ("7-30d", 7, 30), (">30d", 30, None)]


def _parse(ts):
    if not ts:
        return None
    try:
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc)
    except ValueError:
        return None


def bucket_age(days):
    for name, lo, hi in BUCKETS:
        if days >= lo and (hi is None or days < hi):
            return name
    return ">30d"


def main():
    snaps = {}
    for f in sorted(os.listdir(DATA)):
        if f.startswith("snapshot-") and f.endswith(".json"):
            with open(os.path.join(DATA, f), encoding="utf-8") as fh:
                s = json.load(fh)
            snaps[s["date"]] = s

    prices = []
    age_table = {}   # date -> bucket -> {n, alive}
    coverage = {}
    for date in sorted(snaps):
        s = snaps[date]
        if s.get("prices"):
            prices.append({"date": date,
                           "sol_usd": s["prices"].get("solana", {}).get("usd"),
                           "sol_24h_change_pct": s["prices"].get(
                               "solana", {}).get("usd_24h_change"),
                           "btc_usd": s["prices"].get("bitcoin", {}).get("usd"),
                           "btc_24h_change_pct": s["prices"].get(
                               "bitcoin", {}).get("usd_24h_change")})
        # Reference time is when the snapshot was actually generated, not
        # midnight of the snapshot date: new pools are created during the
        # day, so midnight would give them a negative age and drop them.
        gen = s.get("generated_at_utc")
        snap_date = (datetime.fromisoformat(gen) if gen else
                     datetime.strptime(date, "%Y-%m-%d").replace(
                         tzinfo=timezone.utc))
        pools = (s.get("trending_pools") or []) + (s.get("new_pools") or [])
        coverage[date] = {
            "trending_n": len(s.get("trending_pools") or []),
            "new_n": len(s.get("new_pools") or []),
            "errors": [e.get("endpoint") for e in (s.get("errors") or [])],
        }
        table = {name: {"n": 0, "alive": 0} for name, _, _ in BUCKETS}
        for p in pools:
            created = _parse(p.get("pool_created_at"))
            if created is None:
                continue
            days = (snap_date - created).total_seconds() / 86400.0
            if days < 0:
                continue
            b = bucket_age(days)
            table[b]["n"] += 1
            table[b]["alive"] += 1 if p.get("alive") else 0
        age_table[date] = {
            name: {"n": v["n"], "alive": v["alive"],
                   "survival_pct": (round(100.0 * v["alive"] / v["n"], 1)
                                    if v["n"] else None)}
            for name, v in table.items()}

    longitudinal = {}
    for f in sorted(os.listdir(DATA)):
        if f.startswith("track-") and f.endswith(".json"):
            with open(os.path.join(DATA, f), encoding="utf-8") as fh:
                t = json.load(fh)
            for first_seen, c in (t.get("cohorts") or {}).items():
                longitudinal[first_seen] = {
                    "as_of": t["date"],
                    "cohort_size": c["cohort_size"],
                    "checked": c["checked"],
                    "alive_now": c["alive_now"],
                    "survival_rate_pct": c["survival_rate_pct"],
                    "days_elapsed": c["days_elapsed"],
                }

    out = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
           "snapshots": sorted(snaps),
           "prices": prices,
           "age_cohort_survival": age_table,
           "longitudinal_cohorts": longitudinal,
           "coverage": coverage}
    path = os.path.join(DATA, "analysis.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("wrote", path)
    for date, table in age_table.items():
        print(date, {k: f"{v['alive']}/{v['n']}" for k, v in table.items()})
    for k, v in longitudinal.items():
        print(f"longitudinal cohort {k}: {v['alive_now']}/{v['checked']} "
              f"alive after {v['days_elapsed']}d ({v['survival_rate_pct']}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
