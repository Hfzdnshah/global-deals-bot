"""Caption writer: Gemini free tier -> Groq free tier -> plain template. Never blocks the run.

One API call per day for the whole batch (well within free-tier limits).
"""
import json
import re

import requests

from . import config
from .models import Deal

PROMPT = """You write short, honest captions for a Malaysian shopping deals channel on Telegram.
Write in casual Bahasa Melayu as Malaysians actually type it (light English mixing is fine).
For each product below, write ONE caption (max 140 characters, 1 emoji max) that says
who it helps or what problem it solves. No hashtags, no prices.
Never invent product features, specs or health promises (e.g. "anti-bocor", "kalis air",
"kaki tak sakit") unless those words appear in the product title. Talk about the need instead.
Also give a short clean product name in Bahasa Melayu (max 60 characters), using only
facts from the title.
Return ONLY JSON: [{{"id": "...", "name": "...", "caption": "..."}}, ...]

Products:
{items}
"""


def _extract_json(text: str) -> list:
    match = re.search(r"\[.*\]", text, re.S)
    return json.loads(match.group(0)) if match else []


def _gemini(prompt: str) -> str:
    last_error = None
    for model in config.GEMINI_MODELS:
        try:
            return _gemini_model(model, prompt)
        except requests.HTTPError as e:  # 404 retired model / 429 quota -> next model
            last_error = e
    raise RuntimeError(f"all Gemini models failed, last: {last_error}")


def _gemini_model(model: str, prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    r = requests.post(
        url,
        headers={"x-goog-api-key": config.GEMINI_API_KEY},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json"}},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _groq(prompt: str) -> str:
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"},
        json={"model": config.GROQ_MODEL, "temperature": 0.8,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _github_models(prompt: str) -> str:
    r = requests.post(
        "https://models.github.ai/inference/chat/completions",
        headers={"Authorization": f"Bearer {config.GITHUB_TOKEN}"},
        json={"model": config.GITHUB_MODEL, "temperature": 0.8,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def write_captions(deals: list[Deal]) -> str:
    """Fills deal.caption in place. Returns which engine was used (for the report)."""
    if not deals:
        return "none"
    items = "\n".join(f'- id={d.id} | {d.title[:200]}' for d in deals)
    prompt = PROMPT.format(items=items)

    engines = []
    if config.GEMINI_API_KEY:
        engines.append(("Gemini", _gemini))
    if config.GITHUB_TOKEN:
        engines.append(("GitHub Models", _github_models))
    if config.GROQ_API_KEY:
        engines.append(("Groq", _groq))

    errors = []
    for name, fn in engines:
        try:
            results = {r["id"]: r for r in _extract_json(fn(prompt))}
            if not results:
                raise ValueError("empty AI response")
            for d in deals:
                r = results.get(d.id, {})
                d.caption = (r.get("caption") or "").strip()[:200]
                if r.get("name"):
                    d.title = r["name"].strip()[:80]
            _fallback(deals)
            return name
        except Exception as e:  # try next engine
            errors.append(f"{name}: {e}")

    _fallback(deals)
    return "template" + (f" (AI failed: {'; '.join(errors)})" if errors else "")


def _fallback(deals: list[Deal]) -> None:
    for d in deals:
        if not d.caption:
            d.caption = (f"🔥 Diskaun {d.discount}% hari ni" if d.discount else "🔥 Pilihan hari ni")
        d.title = d.title[:80]
