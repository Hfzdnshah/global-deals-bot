"""Fallback source: deals you paste into data/deals.csv (works before any affiliate API approval).

Columns: title,url,price,original_price,currency,image
Use your own affiliate links (AliExpress, Amazon, Temu, etc.) in the url column.
"""
import csv
import hashlib

from .. import config
from ..models import Deal


def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _store(url: str) -> str:
    for key, name in [("shopee", "Shopee"), ("shope.ee", "Shopee"), ("aliexpress", "AliExpress"),
                      ("lazada", "Lazada"), ("amzn", "Amazon"), ("amazon", "Amazon"), ("temu", "Temu")]:
        if key in url:
            return name
    return ""


def fetch() -> list[Deal]:
    if not config.MANUAL_CSV.exists():
        return []
    deals = []
    with config.MANUAL_CSV.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            url = (row.get("url") or "").strip()
            title = (row.get("title") or "").strip()
            if not url or not title or url.startswith("#"):
                continue
            price, orig = _num(row.get("price")), _num(row.get("original_price"))
            discount = round((1 - price / orig) * 100) if orig > price > 0 else 0
            deals.append(Deal(
                id="csv-" + hashlib.sha1(url.encode()).hexdigest()[:12],
                title=title,
                url=url,
                image=(row.get("image") or "").strip(),
                price=price,
                original_price=orig,
                currency=(row.get("currency") or "USD").strip(),
                discount=discount,
                source=_store(url),
            ))
    return deals
