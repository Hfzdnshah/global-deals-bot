"""Probes the Involve Asia publisher API from GitHub Actions and prints what it returns.

Never prints the secret or the token. Run: python -m scripts.check_involve
"""
import json
import os

import requests

BASE = "https://api.involve.asia/api"
KEY = os.environ.get("INVOLVE_API_KEY", "").strip() or "general"
SECRET = os.environ.get("INVOLVE_API_SECRET", "").strip()


def show(label, r):
    try:
        body = r.json()
    except ValueError:
        print(f"{label}: HTTP {r.status_code}, not JSON: {r.text[:200]!r}")
        return {}
    data = body.get("data")
    shape = list(data.keys()) if isinstance(data, dict) else type(data).__name__
    print(f"{label}: HTTP {r.status_code} status={body.get('status')} message={body.get('message')!r} data keys={shape}")
    return body


if not SECRET:
    raise SystemExit("INVOLVE_API_SECRET is empty: add it in GitHub Secrets first")

auth = show("authenticate", requests.post(f"{BASE}/authenticate", data={"key": KEY, "secret": SECRET}, timeout=30))
token = ((auth.get("data") or {}).get("token")) if isinstance(auth.get("data"), dict) else None
if not token:
    raise SystemExit("No token returned: check the key name and secret")
H = {"Authorization": f"Bearer {token}"}

offers = show("offers/all (Shopee)", requests.post(f"{BASE}/offers/all", headers=H,
              data={"page": 1, "limit": 50, "filters[offer_name]": "Shopee"}, timeout=30))
rows = ((offers.get("data") or {}).get("data")) or []
for o in rows[:20]:
    print("  offer:", json.dumps({k: o.get(k) for k in ("offer_id", "offer_name", "offer_country", "offer_status", "deeplink_available", "preview_url") if k in o}, ensure_ascii=False))
if rows:
    print("  offer fields:", sorted(rows[0].keys()))

for path in ("shopee/products", "datafeed/all", "datafeeds/all", "products/all"):
    show(f"probe {path}", requests.post(f"{BASE}/{path}", headers=H, data={"page": 1, "limit": 5}, timeout=30))
