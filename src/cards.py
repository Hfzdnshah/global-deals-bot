"""Draws a 1080x1080 branded card for deals that have no product photo.

Honest by design: it shows the product name and caption, never a fake product picture.
"""
import re

from PIL import Image, ImageDraw, ImageFont

from . import config
from .models import Deal

FONTS = config.ROOT / "assets" / "fonts"
SIZE = 1080
PAD = 80
COBALT, WHITE, SOFT = "#1d3fd6", "#ffffff", "#dbe2ff"
TAG, INK, SALE = "#ffd23f", "#15192b", "#e0322b"


def _font(weight: int, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"Bricolage-{weight}.ttf"), size)


def _plain(text: str) -> str:
    """Drop emoji and other symbols the font can't draw."""
    return re.sub(r"[^\w\s.,:;!?%()&/+'\"-]", "", text, flags=re.UNICODE).strip()


def _wrap(draw, text, font, width, max_lines):
    words, lines, line = text.split(), [], ""
    for w in words:
        test = f"{line} {w}".strip()
        if draw.textlength(test, font=font) <= width:
            line = test
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and draw.textlength(lines[-1] + "…", font=font) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip() + "…"
    return lines


def _tag(draw, x, y, text, font):
    """Yellow price tag with a punched hole: the same motif as the website."""
    tw = draw.textlength(text, font=font)
    h = font.size + 44
    w = tw + 110
    draw.polygon([(x + 34, y), (x + w, y), (x + w, y + h), (x + 34, y + h), (x, y + h / 2)], fill=TAG)
    r = 9
    draw.ellipse([x + 30 - r, y + h / 2 - r, x + 30 + r, y + h / 2 + r], fill=COBALT)
    draw.text((x + 70, y + h / 2), text, font=font, fill=INK, anchor="lm")
    return h


def render(d: Deal, path) -> None:
    img = Image.new("RGB", (SIZE, SIZE), COBALT)
    draw = ImageDraw.Draw(img)
    width = SIZE - 2 * PAD

    draw.text((PAD, PAD), config.SITE_TITLE, font=_font(600, 40), fill=SOFT)

    if d.discount:
        cx, cy, r = SIZE - PAD - 70, PAD + 50, 92
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SALE)
        draw.text((cx, cy), f"-{d.discount}%", font=_font(800, 52), fill=WHITE, anchor="mm")

    # Title: largest size that fits in 4 lines
    title = _plain(d.title) or "Pilihan hari ni"
    for size in (104, 92, 80, 70, 62):
        font = _font(800, size)
        lines = _wrap(draw, title, font, width, 4)
        if not lines[-1].endswith("…"):
            break
    y = 250
    for line in lines:
        draw.text((PAD, y), line, font=font, fill=WHITE)
        y += int(size * 1.08)

    caption = _plain(d.caption)
    if caption:
        y += 28
        cfont = _font(600, 44)
        for line in _wrap(draw, caption, cfont, width, 3):
            draw.text((PAD, y), line, font=cfont, fill=SOFT)
            y += 58

    sym = "RM" if d.currency == "MYR" else f"{d.currency} "
    label = f"{sym}{d.price:.2f}" if d.price else f"Tengok di {d.source or 'kedai'}"
    tfont = _font(800, 52)
    _tag(draw, PAD, SIZE - PAD - tfont.size - 44, label, tfont)

    channel = config.TELEGRAM_CHANNEL_ID.lstrip("@")
    if channel and not channel.startswith("-"):
        draw.text((SIZE - PAD, SIZE - PAD - 48), f"t.me/{channel}", font=_font(600, 34),
                  fill=SOFT, anchor="rm")

    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)


def make_cards(deals: list[Deal]) -> int:
    """Renders a card for each deal without a photo. Returns how many were made."""
    made = 0
    for d in deals:
        if d.image:
            continue
        rel = f"img/{d.id}.png"
        render(d, config.DOCS_DIR / rel)
        d.card = rel
        made += 1
    return made
