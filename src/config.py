"""All settings come from environment variables (GitHub Secrets in production, .env locally)."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"  # served by GitHub Pages
POSTED_FILE = DATA_DIR / "posted.json"
MANUAL_CSV = DATA_DIR / "deals.csv"


def _load_dotenv() -> None:
    """Tiny .env loader for local runs (no extra dependency)."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def env(name: str, default: str = "") -> str:
    # GitHub Actions passes unset secrets/variables as "" -> treat empty as "use default"
    return os.environ.get(name, "").strip() or default


# --- Telegram ---
def _clean_token(raw: str) -> str:
    """Accepts a token pasted with extra text/spaces (e.g. the whole BotFather line)."""
    m = re.search(r"\d{6,}:[A-Za-z0-9_-]{30,}", raw)
    return m.group(0) if m else raw


TELEGRAM_BOT_TOKEN = _clean_token(env("TELEGRAM_BOT_TOKEN"))
TELEGRAM_CHANNEL_ID = "".join(env("TELEGRAM_CHANNEL_ID").split())
for _prefix in ("https://t.me/", "http://t.me/", "t.me/"):
    TELEGRAM_CHANNEL_ID = TELEGRAM_CHANNEL_ID.removeprefix(_prefix)
if TELEGRAM_CHANNEL_ID and TELEGRAM_CHANNEL_ID[0] not in "@-":
    TELEGRAM_CHANNEL_ID = "@" + TELEGRAM_CHANNEL_ID  # "mychannel" -> "@mychannel"      # e.g. @mydealschannel
TELEGRAM_ADMIN_CHAT_ID = "".join(env("TELEGRAM_ADMIN_CHAT_ID").split())  # your personal chat id (daily report)

# --- AI (free tiers) ---
GEMINI_API_KEY = env("GEMINI_API_KEY")
# Comma-separated, tried in order (model IDs change often; a retired/rate-limited one is skipped)
GEMINI_MODELS = [m.strip() for m in env("GEMINI_MODEL", "gemini-flash-lite-latest,gemini-flash-latest,gemini-2.5-flash").split(",") if m.strip()]
GROQ_API_KEY = env("GROQ_API_KEY")
# GitHub Models: free LLM API using the workflow's own GITHUB_TOKEN (no signup, no key)
GITHUB_TOKEN = env("GITHUB_TOKEN")
GITHUB_MODEL = env("GITHUB_MODEL", "openai/gpt-4o-mini")
GROQ_MODEL = env("GROQ_MODEL", "llama-3.3-70b-versatile")

# --- AliExpress Affiliate (Portals) API ---
ALI_APP_KEY = env("ALI_APP_KEY")
ALI_APP_SECRET = env("ALI_APP_SECRET")
ALI_TRACKING_ID = env("ALI_TRACKING_ID")
ALI_KEYWORDS = env("ALI_KEYWORDS", "gadgets,phone accessories,smart home,kitchen gadgets")
ALI_CURRENCY = env("ALI_CURRENCY", "MYR")

# --- Shopee Affiliate Open API (Malaysia buyers only) ---
SHOPEE_APP_ID = env("SHOPEE_APP_ID")
SHOPEE_SECRET = env("SHOPEE_SECRET")
SHOPEE_ENDPOINT = env("SHOPEE_ENDPOINT", "https://open-api.affiliate.shopee.com.my/graphql")
SHOPEE_KEYWORDS = env("SHOPEE_KEYWORDS", "gadget,aksesori telefon,peralatan dapur,smart home")

# --- Behaviour ---
DEALS_PER_DAY = int(env("DEALS_PER_DAY", "3"))  # raise to 8 once the Shopee API is connected
MIN_DISCOUNT = int(env("MIN_DISCOUNT", "20"))  # percent
SITE_URL = env("SITE_URL", "https://hfzdnshah.github.io/global-deals-bot/")
SITE_TITLE = env("SITE_TITLE", "Deals Hari Ini")
DRY_RUN = env("DRY_RUN", "0") == "1"  # 1 = print instead of posting to Telegram
