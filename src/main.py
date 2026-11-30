"""Daily pipeline: fetch -> filter -> AI captions -> Telegram channel -> website -> report.

Run:  python -m src.main
"""
import html
import json
import sys
import time
import traceback
from datetime import datetime, timezone

from . import ai, cards, config, site, telegram
from .models import Deal
from .sources import aliexpress, manual_csv, shopee


def load_posted() -> dict:
    if config.POSTED_FILE.exists():
        return json.loads(config.POSTED_FILE.read_text())
    return {}


def save_posted(posted: dict) -> None:
    # Forget items after 30 days so evergreen best-sellers can come back later
    cutoff = time.time() - 30 * 86400
    posted = {k: v for k, v in posted.items() if v >= cutoff}
    config.POSTED_FILE.write_text(json.dumps(posted, indent=1, sort_keys=True))


def select(deals: list[Deal], posted: dict, n: int) -> list[Deal]:
    seen, fresh = set(), []
    for d in deals:
        if d.id in posted or d.id in seen:
            continue
        seen.add(d.id)
        fresh.append(d)
    # Manual deals always go first; API deals must meet the discount threshold
    manual = [d for d in fresh if d.id.startswith("csv-")]
    api = [d for d in fresh if not d.id.startswith("csv-") and d.discount >= config.MIN_DISCOUNT]
    api.sort(key=lambda d: (d.discount * 0.6 + d.rating * 0.2 + min(d.sales, 5000) / 50 * 0.2), reverse=True)
    return (manual + api)[:n]


def run() -> dict:
    stats = {"steps": []}
    deals: list[Deal] = []

    # 1. FETCH (each source is independent; one failing doesn't kill the run)
    for name, fn in [("AliExpress", aliexpress.fetch), ("Shopee", shopee.fetch), ("Manual CSV", manual_csv.fetch)]:
        try:
            got = fn()
            deals += got
            stats["steps"].append(f"{name}: {len(got)} found")
        except Exception as e:
            stats["steps"].append(f"{name}: ERROR {e}")
            stats.setdefault("warnings", []).append(f"{name}: {e}")

    # 2. FILTER
    posted = load_posted()
    chosen = select(deals, posted, config.DEALS_PER_DAY)
    stats["chosen"] = len(chosen)
    picked = {d.id for d in chosen}
    stats["stock"] = len({d.id for d in deals if d.id.startswith("csv-")
                          and d.id not in posted and d.id not in picked})
    stats["has_api"] = any(not d.id.startswith("csv-") for d in deals)

    # 3. AI CAPTIONS
    stats["ai"] = ai.write_captions(chosen)

    # 3b. Draw a branded card for deals without a product photo
    if chosen:
        stats["steps"].append(f"Cards drawn: {cards.make_cards(chosen)}")

    # 4a. PUBLISH to Telegram channel
    stats["posted"] = telegram.post_deals(chosen) if chosen else 0
    now = time.time()
    for d in chosen:
        posted[d.id] = now
    if not config.DRY_RUN:
        save_posted(posted)

    # 4b. WEBSITE
    stats["page"] = site.build(chosen)
    return stats


def report(stats: dict | None, error: str | None, seconds: float) -> str:
    t = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    e = html.escape
    if error:
        return (f"❌ <b>Deals bot FAILED</b> — {t}\n\n<pre>{e(error[-1500:])}</pre>\n"
                f"Check the GitHub Actions log for details.")
    warn = stats.get("warnings")
    icon = "⚠️" if warn or stats["posted"] == 0 else "✅"
    status = "SUCCESS with warnings" if warn else ("SUCCESS (no new deals)" if stats["posted"] == 0 else "SUCCESS")
    channel = config.TELEGRAM_CHANNEL_ID
    lines = [
        f"{icon} <b>Deals bot {status}</b> — {t}",
        "",
        f"📦 Deals posted: <b>{stats['posted']}</b>",
        f"🤖 Captions by: {e(stats['ai'])}",
        *[f"• {e(s)}" for s in stats["steps"]],
        "",
        f"🌐 Today's page: {stats['page']}",
        f"📣 Channel: https://t.me/{channel.lstrip('@')}" if channel.startswith("@") else "",
        f"⏱ {seconds:.0f}s",
    ]
    stock = stats.get("stock", 0)
    if not stats.get("has_api") and stock < config.DEALS_PER_DAY * 2:
        days = stock // max(config.DEALS_PER_DAY, 1)
        lines.append(f"\n🔔 <b>Link tinggal: {stock}</b> (cukup {days} hari). "
                     "Hantar link Shopee baru (Product Offer → Custom Link).")
    if stats["posted"] == 0:
        lines.append("\nTip: tambah link affiliate dalam data/deals.csv.")
    return "\n".join(l for l in lines if l is not None)


def main() -> int:
    start = time.time()
    stats, error = None, None
    try:
        stats = run()
    except Exception:
        error = traceback.format_exc()
        print(error, file=sys.stderr)
    try:
        telegram.send_report(report(stats, error, time.time() - start))
    except Exception as e:
        print(f"Could not send report: {e}", file=sys.stderr)
        return 1
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main())
