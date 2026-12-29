"""Module 4: finds your Telegram chat id and sends a test alert.
First put TELEGRAM_BOT_TOKEN in .env, then: python -m tools.telegram_setup"""
import requests

from blinktalk import config


def main():
    token = config.env("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Put TELEGRAM_BOT_TOKEN in the .env file first (see docs/guides/SETUP.md).")
        return
    api = f"https://api.telegram.org/bot{token}"
    try:
        input("Send any message to your bot (or in the nurse group) in Telegram, then press Enter...")
        reply = requests.get(f"{api}/getUpdates", timeout=10).json()
        if not reply.get("ok"):
            print("Telegram did not accept the token. Copy it again from BotFather.")
            return
        chats = {}
        for update in reply["result"]:
            message = update.get("message") or update.get("my_chat_member")
            if message:
                chat = message["chat"]
                chats[chat["id"]] = chat.get("title") or chat.get("first_name", "")
        if not chats:
            print("No message found yet. In a group, send /start@YourBotName, then run this again.")
            return
        for chat_id, name in chats.items():
            print(f"{name}:   TELEGRAM_CHAT_ID={chat_id}")
        print("Copy the right line into .env.")
        chosen = config.env("TELEGRAM_CHAT_ID")
        if chosen:
            sent = requests.post(f"{api}/sendMessage", timeout=10,
                                 json={"chat_id": chosen, "text": "BlinkTalk test: alerts are working."})
            print("Test message sent." if sent.ok else "Test message failed. Check TELEGRAM_CHAT_ID.")
    except requests.RequestException:
        print("Could not reach Telegram. Check the internet connection.")


if __name__ == "__main__":
    main()
