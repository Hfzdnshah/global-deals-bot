"""Builds the static deals website in docs/ (served free by GitHub Pages)."""
import html
import json
from datetime import date

from . import config
from .models import Deal

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--text:#16181d;--muted:#5d6470;--accent:#e8541e;--line:#e3e6ea}
@media (prefers-color-scheme:dark){:root{--bg:#121417;--card:#1c1f24;--text:#eceef1;--muted:#9aa1ac;--line:#2c3038}}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--text)}
header{padding:28px 16px 8px;max-width:1100px;margin:auto}h1{margin:0 0 4px;font-size:1.7rem}
header p{margin:0;color:var(--muted)}main{max-width:1100px;margin:auto;padding:16px;display:grid;
grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}
.card img{width:100%;aspect-ratio:1;object-fit:cover;background:var(--line)}
.body{padding:12px;display:flex;flex-direction:column;gap:6px;flex:1}.body h2{font-size:1rem;margin:0}
.cap{color:var(--muted);font-size:.9rem;margin:0}.price{font-weight:700}.price s{color:var(--muted);font-weight:400;margin-left:6px}
.off{color:var(--accent)}.btn{margin-top:auto;display:block;text-align:center;background:var(--accent);color:#fff;
text-decoration:none;padding:10px;border-radius:8px;font-weight:600}
nav,footer{max-width:1100px;margin:auto;padding:8px 16px;color:var(--muted);font-size:.85rem}nav a,footer a{color:inherit}
"""


def _card(d: Deal) -> str:
    e = html.escape
    price = f"{e(d.currency)} {d.price:.2f}" if d.price else ""
    if d.original_price > d.price > 0:
        price += f"<s>{d.original_price:.2f}</s> <span class='off'>-{d.discount}%</span>"
    img = f"<img src='{e(d.image)}' alt='{e(d.title)}' loading='lazy'>" if d.image else ""
    return (f"<article class='card'>{img}<div class='body'><h2>{e(d.title)}</h2>"
            f"<p class='cap'>{e(d.caption)}</p><div class='price'>{price}</div>"
            f"<a class='btn' href='{e(d.url)}' rel='nofollow sponsored noopener' target='_blank'>View deal</a>"
            f"</div></article>")


def _page(title: str, deals: list[Deal], nav: str) -> str:
    e = html.escape
    cards = "\n".join(_card(d) for d in deals) or "<p>No deals today — check back tomorrow.</p>"
    channel = config.TELEGRAM_CHANNEL_ID.lstrip("@")
    tg = f" · <a href='https://t.me/{e(channel)}'>Get deals on Telegram</a>" if channel and not channel.startswith("-") else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="Hand-picked daily online deals and discounts, updated every morning.">
<style>{CSS}</style></head><body>
<header><h1>{e(title)}</h1><p>Updated {date.today():%d %b %Y}{tg}</p></header>
<main>{cards}</main>
<nav>{nav}</nav>
<footer>Disclosure: links are affiliate links. We may earn a commission at no extra cost to you. Prices change often.</footer>
</body></html>"""


def build(today: list[Deal]) -> str:
    """Writes docs/index.html, docs/YYYY-MM-DD.html, sitemap, robots. Returns today's page URL."""
    config.DOCS_DIR.mkdir(exist_ok=True)
    day = date.today().isoformat()
    archive_file = config.DATA_DIR / "archive.json"
    archive = json.loads(archive_file.read_text()) if archive_file.exists() else {}
    archive[day] = [d.to_dict() for d in today]
    archive = dict(sorted(archive.items(), reverse=True)[:60])  # keep 60 days
    archive_file.write_text(json.dumps(archive, indent=1))

    days = list(archive)
    nav = "Past days: " + " · ".join(f"<a href='{d}.html'>{d}</a>" for d in days[:30])
    for d in days:
        deals = [Deal(**x) for x in archive[d]]
        (config.DOCS_DIR / f"{d}.html").write_text(
            _page(f"{config.SITE_TITLE} — {d}", deals, nav), encoding="utf-8")
    # Remove pages older than the archive window
    for f in config.DOCS_DIR.glob("20*.html"):
        if f.stem not in archive:
            f.unlink()

    (config.DOCS_DIR / "index.html").write_text(
        _page(config.SITE_TITLE, [Deal(**x) for x in archive[day]], nav), encoding="utf-8")
    base = config.SITE_URL.rstrip("/") + "/"
    urls = [base] + [f"{base}{d}.html" for d in days]
    (config.DOCS_DIR / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    (config.DOCS_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")
    (config.DOCS_DIR / ".nojekyll").write_text("")
    return f"{base}{day}.html"
