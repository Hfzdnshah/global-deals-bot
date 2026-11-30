"""Finds your personal Telegram chat ID.

1. Open your bot in Telegram and send it any message (e.g. "hi").
2. Run:  python scripts/get_chat_id.py <YOUR_BOT_TOKEN>
"""
import sys

import requests

if len(sys.argv) != 2:
    sys.exit(__doc__)
data = requests.get(f"https://api.telegram.org/bot{sys.argv[1]}/getUpdates", timeout=30).json()
if not data.get("ok"):
    sys.exit(f"Error: {data.get('description')}")
chats = {u["message"]["chat"]["id"]: u["message"]["chat"].get("first_name", "")
         for u in data["result"] if "message" in u}
if not chats:
    sys.exit("No messages found. Send your bot a message first, then run this again.")
for cid, name in chats.items():
    print(f"TELEGRAM_ADMIN_CHAT_ID = {cid}   ({name})")
