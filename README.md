# Global Deals Bot (RM0 automated affiliate system)

Every day at **8:00 AM Malaysia time**, GitHub Actions:

1. Fetches hot discounted products from the **AliExpress Affiliate API**, plus any links you add to `data/deals.csv`
2. Removes duplicates and picks the best 8 (by discount, rating and sales)
3. Writes captions with **Gemini (free)**, falling back to **Groq (free)** and then a plain template
4. Posts them to your **Telegram channel** with a "View deal" button
5. Rebuilds the **deals website** on GitHub Pages
6. Sends **you** a Telegram report: ✅ SUCCESS / ⚠️ warnings / ❌ FAILED, plus links

Cost: RM0. Public repo means unlimited Actions minutes and free Pages hosting. Your keys stay private in GitHub Secrets.

---

## Setup (about 30 minutes, one time)

### 1. Telegram bot + channel (5 min)
1. In Telegram, open **@BotFather** → `/newbot` → pick a name and username → copy the **token**. This is `TELEGRAM_BOT_TOKEN`.
2. Create a **public channel** (e.g. `@globaldeals_daily`). Under Channel settings → Administrators → add your bot and allow it to **Post messages**. `TELEGRAM_CHANNEL_ID` is the channel name with the `@`, e.g. `@globaldeals_daily`.
3. Open your bot and press **Start** (or send "hi"). Then run:
   ```
   python scripts/get_chat_id.py YOUR_BOT_TOKEN
   ```
   The number it prints is `TELEGRAM_ADMIN_CHAT_ID`. Your daily report goes there.

### 2. Gemini API key (2 min)
Go to https://aistudio.google.com/apikey → **Create API key**. That's `GEMINI_API_KEY`. No card needed.

### 3. Groq API key, backup AI (2 min)
Go to https://console.groq.com/keys → **Create API Key**. That's `GROQ_API_KEY`. No card needed.

### 4. AliExpress Affiliate API (approval takes 1–7 days)
1. Sign up at https://portals.aliexpress.com (free) → **Ad center / Tracking ID** → create one. That's `ALI_TRACKING_ID`.
2. Go to https://openservice.aliexpress.com → register as a developer → **Create App** → category **Affiliates (Affiliate API)**.
3. Once approved, the app page shows the **App Key** (`ALI_APP_KEY`) and **App Secret** (`ALI_APP_SECRET`).

While you wait for approval, put affiliate links in `data/deals.csv` (one per line: `title,url,price,original_price,currency,image`). Any network works, e.g. AliExpress links from the Portals "Link generator", Amazon Associates or Temu. The bot posts those first.

### 5. Add the keys to GitHub
Repo → **Settings → Secrets and variables → Actions → New repository secret**. Add each one:
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_ID`, `TELEGRAM_ADMIN_CHAT_ID`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `ALI_APP_KEY`, `ALI_APP_SECRET`, `ALI_TRACKING_ID`.
Anything you don't have yet (like the AliExpress keys) can be skipped for now.

Optional **Variables** tab: `ALI_KEYWORDS` (default `gadgets,phone accessories,smart home,kitchen gadgets`), `DEALS_PER_DAY` (8), `MIN_DISCOUNT` (20).

### 6. Turn on the website
Repo → **Settings → Pages** → Source: *Deploy from a branch* → Branch `main`, folder `/docs` → Save.
The site goes live at https://hfzdnshah.github.io/global-deals-bot/

### 7. Test it now
Repo → **Actions → Daily deals → Run workflow**. Within about a minute you'll get the report on Telegram. After that it runs every day at 8:00 AM MYT.

---

## Daily life
- **Your phone:** read the report. ✅ means nothing to do. ❌ includes the error and a link to the log.
- **Growth (first weeks):** share the channel and site link in deal communities. That's what turns posts into commission.
- **Local test:** copy `.env.example` to `.env`, fill it in, then run `python -m src.main` (`DRY_RUN=1` prints instead of posting).
- **Run from Windows instead:** Task Scheduler → Daily 8:00 AM → start `scripts\run_windows.bat`.

Note: GitHub can start scheduled runs a few minutes late at busy times. That's normal.
