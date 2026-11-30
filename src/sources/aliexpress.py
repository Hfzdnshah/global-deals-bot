"""AliExpress Affiliate (Portals) Open API client — free for approved affiliates.

Docs: https://openservice.aliexpress.com  (API: aliexpress.affiliate.hotproduct.query)
"""
import hashlib
import hmac
import random
import time

import requests

from .. import config
from ..models import Deal

ENDPOINT = "https://api-sg.aliexpress.com/sync"


def sign(params: dict, secret: str) -> str:
    """IOP signature: HMAC-SHA256 over sorted key+value pairs, uppercase hex."""
    base = "".join(f"{k}{params[k]}" for k in sorted(params))
    return hmac.new(secret.encode(), base.encode(), hashlib.sha256).hexdigest().upper()


def _call(method: str, **biz) -> dict:
    params = {
        "app_key": config.ALI_APP_KEY,
        "method": method,
        "timestamp": str(int(time.time() * 1000)),
        "sign_method": "sha256",
        "format": "json",
        "v": "2.0",
        **{k: str(v) for k, v in biz.items() if v not in (None, "")},
    }
    params["sign"] = sign(params, config.ALI_APP_SECRET)
    r = requests.post(ENDPOINT, data=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    if "error_response" in data:
        err = data["error_response"]
        raise RuntimeError(f"AliExpress API error: {err.get('code')} {err.get('msg')}")
    return data


def _pct(value) -> int:
    try:
        return int(float(str(value).replace("%", "")))
    except (TypeError, ValueError):
        return 0


def _num(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def parse_products(data: dict) -> list[Deal]:
    resp = next(iter(data.values()), {})  # aliexpress_affiliate_hotproduct_query_response
    result = (resp.get("resp_result") or {}).get("result") or {}
    products = (result.get("products") or {}).get("product") or []
    deals = []
    for p in products:
        link = p.get("promotion_link")
        if not link:
            continue
        deals.append(Deal(
            id=f"ali-{p.get('product_id')}",
            title=p.get("product_title", "").strip(),
            url=link,
            image=p.get("product_main_image_url", ""),
            price=_num(p.get("target_sale_price") or p.get("sale_price")),
            original_price=_num(p.get("target_original_price") or p.get("original_price")),
            currency=p.get("target_sale_price_currency") or config.ALI_CURRENCY,
            discount=_pct(p.get("discount")),
            rating=_pct(p.get("evaluate_rate")),
            sales=int(_num(p.get("lastest_volume"))),
            source="AliExpress",
        ))
    return deals


def is_configured() -> bool:
    return bool(config.ALI_APP_KEY and config.ALI_APP_SECRET and config.ALI_TRACKING_ID)


def fetch(limit: int = 50) -> list[Deal]:
    if not is_configured():
        return []
    keywords = [k.strip() for k in config.ALI_KEYWORDS.split(",") if k.strip()]
    random.shuffle(keywords)  # rotate niches so the channel stays varied
    deals: list[Deal] = []
    for kw in keywords[:3]:
        data = _call(
            "aliexpress.affiliate.hotproduct.query",
            keywords=kw,
            tracking_id=config.ALI_TRACKING_ID,
            target_currency=config.ALI_CURRENCY,
            target_language="EN",
            sort="LAST_VOLUME_DESC",
            page_size=min(limit, 50),
            page_no=1,
        )
        for d in parse_products(data):
            d.tags = [kw]
            deals.append(d)
    return deals
