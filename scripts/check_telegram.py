"""Diagnoses Telegram setup without printing any secret. Run: python -m scripts.check_telegram"""
import requests

from src import config

tok = config.TELEGRAM_BOT_TOKEN
print(f"Token present: {bool(tok)} | looks like a bot token: {':' in tok and tok.split(':')[0].isdigit()} | length: {len(tok)}")
me = requests.get(f"https://api.telegram.org/bot{tok}/getMe", timeout=30).json()
print("getMe:", f"OK -> bot @{me['result']['username']}" if me.get("ok") else f"FAILED ({me.get('description')})")
for label, chat in [("Channel", config.TELEGRAM_CHANNEL_ID), ("Admin chat", config.TELEGRAM_ADMIN_CHAT_ID)]:
    if not me.get("ok"):
        break
    r = requests.get(f"https://api.telegram.org/bot{tok}/getChat", params={"chat_id": chat}, timeout=30).json()
    print(f"{label}: " + ("OK" if r.get("ok") else f"FAILED ({r.get('description')})")
          + f" | value starts with: {chat[:1]!r}, length {len(chat)}")
