"""Builds the static deals website in docs/ (served free by GitHub Pages).

Look: a shop shelf. Each deal carries a yellow price tag; the discount is a red sticker.
"""
import html
import json
from datetime import date

from . import config
from .models import Deal

BULAN = ["Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos",
         "September", "Oktober", "November", "Disember"]

FONT = ("https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;"
        "12..96,600;12..96,800&display=swap")

CSS = """
:root{--paper:#eef1f6;--card:#fff;--ink:#15192b;--soft:#5a6175;--line:#d9deea;
--cobalt:#1d3fd6;--cobalt-ink:#fff;--tag:#ffd23f;--tag-ink:#15192b;--sale:#e0322b}
@media (prefers-color-scheme:dark){:root{--paper:#0f1220;--card:#181c2e;--ink:#eef0f7;--soft:#a3aac0;
--line:#2a3048;--cobalt:#2a4cf0}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);
font:400 16px/1.5 "Bricolage Grotesque",system-ui,sans-serif}
a{color:inherit}
a:focus-visible{outline:3px solid var(--tag);outline-offset:3px}
.wrap{max-width:1120px;margin:0 auto;padding:0 16px}

/* top bar */
.bar{background:var(--cobalt);color:var(--cobalt-ink)}
.bar .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:60px}
.logo{font-weight:800;font-size:1.15rem;text-decoration:none;letter-spacing:-.01em}
.join{background:var(--tag);color:var(--tag-ink);font-weight:600;text-decoration:none;
padding:8px 14px;border-radius:999px;white-space:nowrap}

/* hero */
.hero{background:var(--cobalt);color:var(--cobalt-ink);padding:28px 0 56px}
.hero h1{margin:0;font-weight:800;font-size:clamp(2.4rem,7vw,4.6rem);line-height:.95;letter-spacing:-.035em}
.hero p{margin:14px 0 0;max-width:52ch;font-size:1.05rem;opacity:.88}

/* shelf */
.shelf{margin-top:-32px;display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:18px}
.deal{background:var(--card);border-radius:14px;display:flex;flex-direction:column;
box-shadow:0 1px 0 var(--line),0 10px 24px -18px rgba(21,25,43,.5);overflow:hidden}
.pic{position:relative;aspect-ratio:1;background:#fff}
.pic img{width:100%;height:100%;object-fit:contain;display:block}
.sticker{position:absolute;top:10px;left:10px;background:var(--sale);color:#fff;font-weight:800;
font-size:.95rem;padding:6px 9px;border-radius:50%;min-width:52px;min-height:52px;
display:grid;place-items:center;transform:rotate(-10deg)}
.noimg .info{padding-top:20px}
.info{padding:14px 16px 16px;display:flex;flex-direction:column;gap:8px;flex:1}
.info h2{margin:0;font-size:1.02rem;font-weight:600;line-height:1.3}
.cap{margin:0;color:var(--soft);font-size:.92rem}
.meta{margin:0;color:var(--soft);font-size:.82rem}

/* the price tag: the one loud element */
.tag{align-self:flex-start;position:relative;background:var(--tag);color:var(--tag-ink);
padding:6px 14px 6px 26px;font-weight:800;font-size:1.25rem;letter-spacing:-.01em;
clip-path:polygon(12px 0,100% 0,100% 100%,12px 100%,0 50%)}
.tag::before{content:"";position:absolute;left:10px;top:50%;width:7px;height:7px;margin-top:-3.5px;
border-radius:50%;background:var(--card)}
.tag s{font-weight:400;font-size:.85rem;opacity:.7;margin-left:6px}
.go{margin-top:auto;display:block;text-align:center;text-decoration:none;font-weight:600;
background:var(--ink);color:var(--paper);padding:11px;border-radius:10px}
.go:hover{background:var(--cobalt);color:#fff}

/* empty shelf */
.empty{grid-column:1/-1;background:var(--card);border-radius:14px;padding:40px 24px;text-align:center;
box-shadow:0 1px 0 var(--line)}
.empty .tag{align-self:auto;display:inline-block;transform:rotate(-4deg);font-size:1.5rem}
.empty h2{margin:20px 0 6px;font-size:1.5rem;letter-spacing:-.02em}
.empty p{margin:0 auto 20px;max-width:44ch;color:var(--soft)}
.empty .join{display:inline-block;background:var(--cobalt);color:#fff;padding:11px 20px}

/* archive + footer */
.days{margin:40px 0 0}
.days h3{font-size:1rem;margin:0 0 10px}
.days ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.days a{display:block;text-decoration:none;border:1px solid var(--line);background:var(--card);
padding:5px 11px;border-radius:999px;font-size:.88rem}
.days a[aria-current]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
footer.wrap{margin:32px auto 40px;color:var(--soft);font-size:.82rem}
@media (max-width:520px){.shelf{grid-template-columns:1fr 1fr;gap:10px}.info{padding:10px}
.tag{font-size:1.05rem;padding:5px 10px 5px 22px}.info h2{font-size:.92rem}.cap{display:none}
.sticker{min-width:44px;min-height:44px;font-size:.8rem}}
"""


def _money(d: Deal, value: float) -> str:
    symbol = {"USD": "$", "MYR": "RM", "EUR": "€", "GBP": "£"}.get(d.currency.upper())
    return f"{symbol}{value:.2f}" if symbol else f"{value:.2f} {d.currency}"


def _card(d: Deal) -> str:
    e = html.escape
    sticker = f"<span class='sticker'>-{d.discount}%</span>" if d.discount else ""
    src = d.image or d.card
    img = f"<img src='{e(src)}' alt='' loading='lazy'>" if src else ""
    pic = f"<div class='pic'>{img}{'' if d.card and not d.image else sticker}</div>" if src else ""
    price = ""
    if d.price:
        price = _money(d, d.price)
        if d.original_price > d.price:
            price += f"<s>{_money(d, d.original_price)}</s>"
        price = f"<div class='tag'>{price}</div>"
    meta = []
    if d.sales:
        meta.append(f"{d.sales:,} terjual")
    if d.source:
        meta.append(f"di {e(d.source)}")
    meta_html = f"<p class='meta'>{', '.join(meta)}</p>" if meta else ""
    return (f"<article class='deal{'' if src else ' noimg'}'>{pic}<div class='info'>"
            f"<h2>{e(d.title)}</h2><p class='cap'>{e(d.caption)}</p>{price}{meta_html}"
            f"<a class='go' href='{e(d.url)}' rel='nofollow sponsored noopener' target='_blank'>"
            f"Tengok deal</a></div></article>")


def _telegram_url() -> str:
    ch = config.TELEGRAM_CHANNEL_ID.lstrip("@")
    return f"https://t.me/{ch}" if ch and not ch.startswith("-") else ""


def _page(day: str, deals: list[Deal], days: list[str], is_home: bool) -> str:
    e = html.escape
    tg = _telegram_url()
    dt = date.fromisoformat(day)
    nice = f"{dt.day} {BULAN[dt.month - 1]} {dt.year}"
    join = f"<a class='join' href='{e(tg)}'>Join Telegram</a>" if tg else ""
    title = config.SITE_TITLE if is_home else f"Deals {nice} | {config.SITE_TITLE}"
    if deals:
        shelf = "\n".join(_card(d) for d in deals)
        lede = (f"{len(deals)} pilihan untuk {nice}. Barang berguna dari Shopee, "
                "dipilih setiap pagi.")
    else:
        cta = (f"<a class='join' href='{e(tg)}'>Dapatkan dulu di Telegram</a>" if tg else "")
        shelf = ("<div class='empty'><span class='tag'>Tengah isi rak</span>"
                 "<h2>Deals baru naik pukul 8 pagi</h2>"
                 "<p>Setiap pagi kami kongsi barang berguna dan deals Shopee di sini dan di Telegram.</p>"
                 f"{cta}</div>")
        lede = "Barang berguna dan deals Shopee, dipilih setiap pagi dan dikongsi di sini dan di Telegram."
    chips = "".join(
        f"<li><a href='{d}.html'{' aria-current=\"page\"' if d == day else ''}>"
        f"{date.fromisoformat(d).day} {BULAN[date.fromisoformat(d).month - 1][:3]}</a></li>" for d in days[:30])
    return f"""<!doctype html><html lang="ms"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(lede)}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONT}"><style>{CSS}</style></head><body>
<div class="bar"><div class="wrap"><a class="logo" href="./">{e(config.SITE_TITLE)}</a>{join}</div></div>
<header class="hero"><div class="wrap"><h1>Rak hari ini</h1><p>{e(lede)}</p></div></header>
<main class="wrap"><div class="shelf">{shelf}</div>
<nav class="days" aria-label="Hari sebelum"><h3>Rak sebelum ni</h3><ul>{chips}</ul></nav></main>
<footer class="wrap">Harga dan stok cepat berubah, jadi semak harga akhir di Shopee.</footer>
</body></html>"""


def build(today: list[Deal]) -> str:
    """Writes docs/index.html, docs/YYYY-MM-DD.html, sitemap, robots. Returns today's page URL."""
    config.DOCS_DIR.mkdir(exist_ok=True)
    day = date.today().isoformat()
    archive_file = config.DATA_DIR / "archive.json"
    archive = json.loads(archive_file.read_text()) if archive_file.exists() else {}
    # A second run on the same day adds to that day's shelf instead of replacing it
    existing = archive.get(day, [])
    ids = {x["id"] for x in existing}
    archive[day] = existing + [d.to_dict() for d in today if d.id not in ids]
    archive = dict(sorted(archive.items(), reverse=True)[:60])  # keep 60 days
    archive_file.write_text(json.dumps(archive, indent=1))

    days = list(archive)
    for d in days:
        deals = [Deal(**x) for x in archive[d]]
        (config.DOCS_DIR / f"{d}.html").write_text(_page(d, deals, days, False), encoding="utf-8")
    for f in config.DOCS_DIR.glob("20*.html"):  # drop pages older than the archive window
        if f.stem not in archive:
            f.unlink()
    used = {x.get("card") for v in archive.values() for x in v}
    for f in (config.DOCS_DIR / "img").glob("*.png"):  # drop cards no page uses any more
        if f"img/{f.name}" not in used:
            f.unlink()

    (config.DOCS_DIR / "index.html").write_text(
        _page(day, [Deal(**x) for x in archive[day]], days, True), encoding="utf-8")
    base = config.SITE_URL.rstrip("/") + "/"
    urls = [base] + [f"{base}{d}.html" for d in days]
    (config.DOCS_DIR / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    (config.DOCS_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")
    (config.DOCS_DIR / ".nojekyll").write_text("")
    return f"{base}{day}.html"
