"""CoinGecko API client for the Long Tail hackathon MVP.

Two modes, no key required to run:
- Without COINGECKO_API_KEY: public API at https://api.coingecko.com/api/v3
  (demo limits, enough for the MVP snapshot pipeline).
- With COINGECKO_API_KEY (the complimentary Analyst key, once claimed):
  pro API at https://pro-api.coingecko.com/api/v3 with the
  x-cg-pro-api-key header (500k calls, 500 RPM, exclusive endpoints
  such as onchain megafilter, until 31 Dec 2026).

The key is NEVER committed: put it in a local .env file (see .env.example).
"""
import json
import os
import time
import urllib.request
import urllib.error

PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"


class CoinGeckoClient:
    def __init__(self, api_key=None, timeout=25):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY") or None
        self.base = PRO_BASE if self.api_key else PUBLIC_BASE
        self.timeout = timeout

    @property
    def mode(self):
        return "pro (Analyst key)" if self.api_key else "public (no key)"

    def get(self, path, params=None, retries=3):
        url = self.base + path
        if params:
            from urllib.parse import urlencode
            url += "?" + urlencode(params)
        headers = {"accept": "application/json",
                   "User-Agent": "long-tail-solana-survival/0.1"}
        if self.api_key:
            headers["x-cg-pro-api-key"] = self.api_key
        last_err = None
        for attempt in range(retries):
            req = urllib.request.Request(url, headers=headers)
            try:
                t0 = time.time()
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    body = r.read().decode("utf-8")
                    return {"status": r.status,
                            "latency_s": round(time.time() - t0, 3),
                            "data": json.loads(body)}
            except urllib.error.HTTPError as e:
                last_err = {"status": e.code,
                            "error": e.read().decode("utf-8", "ignore")[:300]}
                # Keyless demo endpoints intermittently answer 401 when
                # calls arrive in a burst (observed 2026-12-04: two 401s,
                # then the identical request succeeded seconds later).
                # Retry those like rate limits; a persistent 401 is
                # still reported as an error by the caller.
                if e.code in (401, 429) and attempt < retries - 1:
                    time.sleep(15 if e.code == 429 else 8)
                    continue
                return last_err
            except Exception as e:  # network error etc.
                last_err = {"status": 0, "error": str(e)[:300]}
                if attempt < retries - 1:
                    time.sleep(5)
        return last_err

    # -- endpoints used by the survival tracker --
    def ping(self):
        return self.get("/ping")

    def simple_price(self, ids=("solana", "bitcoin")):
        return self.get("/simple/price", {
            "ids": ",".join(ids), "vs_currencies": "usd",
            "include_24hr_change": "true"})

    def trending_pools(self, network="solana", page=1):
        return self.get(f"/onchain/networks/{network}/trending_pools",
                        {"include": "base_token", "page": page})

    def new_pools(self, network="solana", page=1):
        return self.get(f"/onchain/networks/{network}/new_pools",
                        {"include": "base_token", "page": page})

    def pool(self, network, address):
        return self.get(f"/onchain/networks/{network}/pools/{address}",
                        {"include": "base_token,quote_token,dex"})

    def megafilter(self, network="solana", **kw):
        """Exclusive Analyst endpoint (onchain megafilter). Returns the
        API error verbatim without a key / without Analyst access."""
        params = {"networks": network}
        params.update(kw)
        return self.get("/onchain/pools/megafilter", params)
