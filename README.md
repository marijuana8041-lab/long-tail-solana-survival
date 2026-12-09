# Solana Launchpad Survival Tracker

**Track:** Analytics, Data & Media — Long Tail: a CoinGecko API Hackathon on Solana
(Superteam Earn, 1–15 Dec 2026; $25,000 USDC + API plans; results 22 Dec 2026)

**One-line idea:** most new Solana tokens die within days. This tracker follows every
new Solana pool from launch and shows, by launchpad and by age cohort, how many
still have real liquidity after 7 and 30 days — the survival curve of the long tail.

Built from scratch during the hackathon (started 4 Dec 2026). It reuses the
*approach* of our earlier token-launch-radar work (tracking new launches and
watching which ones keep trading) but is a new codebase, new data source
(CoinGecko API onchain endpoints) and a new question (survival, not ranking).

## Status (2026-12-10, MVP v0.2)

- [x] CoinGecko API reachable from our environment (public API 200, ~0.7–0.9s;
      `pro-api` answers 401 "API Key Missing" without a key, i.e. reachable)
- [x] Real data pull verified: SOL price + Solana trending pools + new pools
- [x] Snapshot pipeline (`src/snapshot.py`) + static dashboard (`docs/index.html`)
- [x] Daily snapshots accumulating: 2026-12-04, 2026-12-07, 2026-12-09 (UTC dates)
      — SOL $68.84 → $60.78 → $62.24; BTC $52,591 → $46,223 → $50,458
- [x] Survival by age cohort (`src/analysis.py`): brand-new pools (<1d) are
      78.3% alive on 12-04 (18/23) and 80.0% on 12-09 (16/20) — about one
      in five new pools is already inactive within a day. Older buckets are
      100% in these snapshots because trending pools are survivors by
      construction; the 3–7d bucket is empty so far.
- [x] Longitudinal tracking (`src/track.py`): re-checks each new-pool cohort
      on later runs. **Direct re-check is blocked without the Analyst key:**
      the per-pool detail endpoint answers 401 on the public API, so the
      tracker records the block honestly and falls back to an overlap signal
      (whether a pool re-appears in a later snapshot). The Dec 4 cohort
      (20 pools) has 0 re-appearances in later snapshots — absence proves
      nothing, since trending lists only the top 20 by attention.
- [x] Public-API flakiness documented: onchain endpoints intermittently
      answer 401 without a key — `new_pools` failed 12-07, `trending_pools`
      failed 12-09, pool detail fails consistently. Failed sections are
      reported as errors, never filled in. The Analyst key would fix all of
      this, which is why claiming it matters.
- [ ] Analyst key: **BLOCKED — see below**
- [ ] 3-minute demo video + Superteam Earn submission (before 15 Dec 23:59 UTC)

## ⚠️ Analyst API key — BLOCKED, needs the user

The complimentary Analyst key is claimed through the official form
<https://tally.so/r/4arjxO> (open until 12 Dec 23:59 UTC). The form **requires**
a link to a Superteam Earn talent profile, and the user does not have one yet:
the 30 Nov agent registration only created an agent username
(`muse-calmodd-agent-moccasin-40`), and
`https://superteam.fun/earn/talent/muse-calmodd-agent-moccasin-40` returns 404.
Creating the profile needs the user to sign in to Superteam Earn and complete
a talent profile — a human step that cannot be done by an agent.

**What the user needs to do (before 12 Dec 23:59 UTC, ~2 days left):**
1. Sign in at <https://superteam.fun> and complete a Superteam Earn talent profile.
2. Fill in <https://tally.so/r/4arjxO> with email `marijuana8041@gmail.com`,
   GitHub <https://github.com/marijuana8041-lab>, country China, track
   "Analytics, Data & Media", and the new profile link.
3. The key arrives by email; drop it into a local `.env` as `COINGECKO_API_KEY`
   (see `.env.example`). The app then switches to the pro API automatically.

## Submission checklist (verified 2026-12-10 from the official listing)

Track: **Analytics, Data & Media** — Long Tail, Superteam Earn.
Submit through the track listing on <https://superteam.fun/earn/hackathon/long-tail>
before **15 Dec 2026 23:59 UTC (= 16 Dec 07:59 CST)**. Results 22 Dec.
Prizes: $31,250 USDC + API plans + 8 Seeker phones across 5 tracks, 25 winners.

- [x] Public GitHub repo: <https://github.com/marijuana8041-lab/long-tail-solana-survival>
- [x] Live demo: `docs/index.html` (GitHub Pages-ready static dashboard)
- [x] README with setup steps, `.env.example` (no real keys), "How CoinGecko API is used"
- [x] CoinGecko API data is core to the product; attribution on every screen
- [x] Uses Solana: all tracked data is Solana onchain (pools, reserves, trades)
- [x] Built during the hackathon (started 4 Dec 2026, inside the 1–15 Dec window)
- [ ] Demo video ≤ 3 minutes (YouTube, Loom or X), viewable by link — **to record**
- [ ] Post about the project on X tagging @coingecko_api and @superteam — **user step**
- [ ] Final submit click on Superteam Earn — **user step** (Earn listings are
      human-only; the submission must be made from the user's own account,
      the same account that owns the talent profile)

**The MVP does not wait for the key:** without it the app runs on the public
CoinGecko API (demo limits). The key only raises limits and unlocks exclusive
endpoints such as onchain megafilter (probed in every snapshot and reported).

## How CoinGecko API is used

Data by CoinGecko API. Every number on the dashboard comes from these endpoints:

| Endpoint | Use |
|---|---|
| `GET /simple/price` | SOL/BTC reference prices |
| `GET /onchain/networks/solana/trending_pools` | pools getting attention now |
| `GET /onchain/networks/solana/new_pools` | fresh launches entering the cohort |
| `GET /onchain/networks/solana/pools/{address}` | per-pool detail (planned) |
| `GET /onchain/pools/megafilter` | Analyst-only: cohort filtering by pool age (probed; degrades gracefully without the key) |

"Alive" in v0.1 = reserve > $1,000 **and** 24h volume > 0 **and** 24h trades > 0.
Thresholds are explicit in `src/snapshot.py` and in each snapshot JSON.

## How Solana is used

All tracked assets are Solana onchain data: pool addresses, creation times,
reserves, volumes and trades on Solana DEXes (network id `solana`). No wallet
connection and no transaction signing is needed to read this data; the product
is read-only analytics.

## Architecture

```
src/coingecko.py   CoinGecko client (public API without key, pro API with key)
src/snapshot.py    Daily snapshot: prices + trending/new pools -> data/snapshot-YYYY-MM-DD.json
src/track.py       Longitudinal re-check of earlier new-pool cohorts -> data/track-YYYY-MM-DD.json
src/analysis.py    Survival by age bucket + price history -> data/analysis.json
src/render.py      Static dashboard generator -> docs/index.html (GitHub Pages-ready)
data/              One JSON snapshot per day (the longitudinal dataset)
docs/index.html    Generated dashboard (no build step, no backend)
```

## Setup

```bash
# No dependencies beyond Python 3.10+ standard library.
python3 src/snapshot.py   # pull live data -> data/snapshot-<today>.json
python3 src/render.py     # rebuild docs/index.html
# Optional: cp .env.example .env and set COINGECKO_API_KEY for pro API access.
```

## Attribution

Market and onchain data: CoinGecko API. Screens that show the data carry
"Data by CoinGecko API" attribution per the CoinGecko brand guide.
