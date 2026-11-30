"""Telegram Bot API helpers (free, no limits that matter for us)."""
import html
import json
import time

import requests

from . import config
from .models import Deal

API = "https://api.telegram.org/bot{token}/{method}"


def _call(method: str, files=None, **payload) -> dict:
    url = API.format(token=config.TELEGRAM_BOT_TOKEN, method=method)
    if files:  # multipart upload: nested fields must be JSON strings
        data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in payload.items()}
        r = requests.post(url, data=data, files=files, timeout=60)
    else:
        r = requests.post(url, json=payload, timeout=30)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {data.get('description')}")
    return data["result"]


def format_deal(d: Deal) -> str:
    e = html.escape
    sym = "RM" if d.currency == "MYR" else d.currency + " "
    price = f"<b>{sym}{d.price:.2f}</b>" if d.price else ""
    if d.original_price > d.price > 0:
        price += f"  <s>{d.original_price:.2f}</s>  (-{d.discount}%)"
    extras = []
    if d.rating and d.source == "Shopee":
        extras.append(f"⭐ {d.rating / 20:.1f}/5")
    elif d.rating:
        extras.append(f"⭐ {d.rating}% rating positif")
    if d.sales:
        extras.append(f"🛒 {d.sales:,} terjual")
    lines = [f"<b>{e(d.title)}</b>", e(d.caption), price, " · ".join(extras)]
    return "\n".join(l for l in lines if l)


def post_deal(d: Deal) -> None:
    button = {"inline_keyboard": [[{"text": "🛍 Tengok deal", "url": d.url}]]}
    text = format_deal(d)
    if config.DRY_RUN:
        print(f"[DRY RUN] would post:\n{text}\n-> {d.url}\n")
        return
    if d.card and not d.image:
        with (config.DOCS_DIR / d.card).open("rb") as f:
            _call("sendPhoto", files={"photo": f}, chat_id=config.TELEGRAM_CHANNEL_ID,
                  caption=text, parse_mode="HTML", reply_markup=button)
        return
    if d.image:
        try:
            _call("sendPhoto", chat_id=config.TELEGRAM_CHANNEL_ID, photo=d.image,
                  caption=text, parse_mode="HTML", reply_markup=button)
            return
        except RuntimeError:
            pass  # bad image URL -> fall back to text
    # No image of our own: let Telegram build a big link preview (photo + product name) from Shopee
    _call("sendMessage", chat_id=config.TELEGRAM_CHANNEL_ID, text=text, parse_mode="HTML",
          reply_markup=button,
          link_preview_options={"url": d.url, "prefer_large_media": True, "show_above_text": True})


def post_deals(deals: list[Deal]) -> int:
    posted = 0
    for d in deals:
        post_deal(d)
        posted += 1
        time.sleep(3)  # stay well under Telegram's per-channel rate limit
    return posted


def send_report(text: str) -> None:
    if config.DRY_RUN or not (config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_ADMIN_CHAT_ID):
        print(f"[REPORT]\n{text}")
        return
    _call("sendMessage", chat_id=config.TELEGRAM_ADMIN_CHAT_ID, text=text,
          parse_mode="HTML", disable_web_page_preview=True)
