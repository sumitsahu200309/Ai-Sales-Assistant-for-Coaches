
# telegram_bot.py
import os
import requests
from dotenv import load_dotenv

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN","" ) 
CHAT_ID = os.getenv("CHAT_ID", None)  

def send_telegram(message: str):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        print("Telegram not configured. Skipping notification.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": int(CHAT_ID),
        "text": message
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        print(" Telegram notification sent!")
    except Exception as e:
        print(" Failed to send Telegram message:", e)
