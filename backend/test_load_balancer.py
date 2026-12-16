"""
Verification script for MEDOC Nginx Load Balancer (`least_conn` across replicas).
Checks `/health` and sends parallel API requests to confirm traffic is distributed
across multiple upstream replica IPs via `X-Load-Balancer` & `X-Upstream-Server`.
"""

import concurrent.futures
import json
import sys
import urllib.error
import urllib.request
from collections import Counter

GATEWAY_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def fetch(path: str):
    url = f"{GATEWAY_URL}{path}"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", errors="ignore")


def probe_pool(path: str, count: int = 12):
    # Use concurrent requests because `least_conn` naturally balances active concurrency,
    # whereas strictly sequential ultra-fast requests can repeatedly reuse replica 1.
    upstreams = Counter()
    statuses = Counter()
    lb_header = None

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: fetch(path), range(count)))

    for status, headers, _ in results:
        statuses[status] += 1
        # urllib preserves header case or varies; match case-insensitively
        h_lower = {k.lower(): v for k, v in headers.items()}
        if not lb_header:
            lb_header = h_lower.get("x-load-balancer")
        up = h_lower.get("x-upstream-server", "unknown")
        upstreams[up] += 1

    print(f"\nPool {path} ({count} requests):")
    print(f"  X-Load-Balancer   : {lb_header}")
    print(f"  HTTP statuses     : {dict(statuses)}")
    print(f"  Upstream replicas : {dict(upstreams)}")
    return len(upstreams) >= 2 and lb_header == "MEDOC-Nginx-LeastConn"


def main():
    print("=" * 64)
    print(f"MEDOC Load Balancer Verification ({GATEWAY_URL})")
    print("=" * 64)

    status, headers, body = fetch("/health")
    print(f"/health HTTP {status}: {body}")
    if status != 200:
        sys.exit(1)

    ok_auth = probe_pool("/api/v1/auth/", 12)
    ok_docs = probe_pool("/api/v1/doctors/", 12)
    ok_pats = probe_pool("/api/v1/patients/", 12)

    print("\nSummary:")
    print(f"  user_service pool balanced    : {ok_auth}")
    print(f"  doctor_service pool balanced  : {ok_docs}")
    print(f"  patient_service pool balanced : {ok_pats}")

    if not (ok_auth and ok_docs and ok_pats):
        print("\n[WARN] One or more pools routed all requests to a single replica.")
        sys.exit(1)

    print("\n[OK] Load balancing across multiple replicas verified!")


if __name__ == "__main__":
    main()
