"""Shopee Affiliate Open API (Malaysia) — free for approved Shopee affiliates.

Get access: affiliate.shopee.com.my -> Open API -> request App ID + Secret.
Docs (after login): https://affiliate.shopee.com.my/open_api
Note: Shopee is per-country — Shopee MY links earn from buyers in Malaysia only.
"""
import hashlib
import json
import random
import time

import requests

from .. import config
from ..models import Deal

QUERY = """{ productOfferV2(keyword: %s, sortType: 2, page: 1, limit: %d) {
  nodes { itemId productName priceMin priceMax priceDiscountRate ratingStar sales
          imageUrl offerLink commissionRate shopName } } }"""


def _call(query: str) -> dict:
    payload = json.dumps({"query": query}, separators=(",", ":"))
    ts = str(int(time.time()))
    sig = hashlib.sha256(f"{config.SHOPEE_APP_ID}{ts}{payload}{config.SHOPEE_SECRET}".encode()).hexdigest()
    r = requests.post(
        config.SHOPEE_ENDPOINT,
        data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": f"SHA256 Credential={config.SHOPEE_APP_ID}, Timestamp={ts}, Signature={sig}"},
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    if data.get("errors"):
        raise RuntimeError(f"Shopee API error: {data['errors'][0].get('message')}")
    return data


def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def parse(data: dict) -> list[Deal]:
    nodes = (((data.get("data") or {}).get("productOfferV2") or {}).get("nodes")) or []
    deals = []
    for n in nodes:
        if not n.get("offerLink"):
            continue
        price = _num(n.get("priceMin"))
        disc = int(_num(n.get("priceDiscountRate")))
        orig = round(price / (1 - disc / 100), 2) if 0 < disc < 100 else 0.0
        deals.append(Deal(
            id=f"shopee-{n.get('itemId')}",
            title=(n.get("productName") or "").strip(),
            url=n["offerLink"],
            image=n.get("imageUrl", ""),
            price=price,
            original_price=orig,
            currency="MYR",
            discount=disc,
            rating=round(_num(n.get("ratingStar")) * 20),  # 4.8 stars -> 96
            sales=int(_num(n.get("sales"))),
            source="Shopee",
        ))
    return deals


def is_configured() -> bool:
    return bool(config.SHOPEE_APP_ID and config.SHOPEE_SECRET)


def fetch(limit: int = 30) -> list[Deal]:
    if not is_configured():
        return []
    keywords = [k.strip() for k in config.SHOPEE_KEYWORDS.split(",") if k.strip()]
    random.shuffle(keywords)
    deals = []
    for kw in keywords[:3]:
        for d in parse(_call(QUERY % (json.dumps(kw), limit))):
            d.tags = [kw]
            deals.append(d)
    return deals
