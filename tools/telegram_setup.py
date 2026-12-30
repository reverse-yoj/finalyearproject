"""Module 4: guided Telegram setup. Saves the token and chat in .env and sends a
test message.   Run: 7_telegram_setup.bat"""
import re

import requests

from blinktalk import config

ENV_FILE = config.ROOT / ".env"


def save_setting(name: str, value: str, path=None):
    """Change one line of .env and leave the rest alone."""
    path = path or ENV_FILE
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    lines = [line for line in lines if not line.startswith(f"{name}=")] + [f"{name}={value}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def call(token: str, method: str, **data):
    """Returns Telegram's result, or None if it refused."""
    reply = requests.post(f"https://api.telegram.org/bot{token}/{method}", json=data, timeout=10).json()
    return reply["result"] if reply.get("ok") else None


def get_token() -> tuple[str, str]:
    token = config.env("TELEGRAM_BOT_TOKEN")
    while True:
        if not re.fullmatch(r"\d+:[\w-]{30,}", token):
            token = input("\nPaste the token from BotFather (right-click pastes), then press Enter:\n").strip()
            if not re.fullmatch(r"\d+:[\w-]{30,}", token):
                print("That does not look like a token. It is like 1234567890:AAH... Copy all of it.")
                continue
        bot = call(token, "getMe")
        if bot:
            save_setting("TELEGRAM_BOT_TOKEN", token)
            return token, bot["username"]
        print("Telegram did not accept that token. Copy it again from BotFather.")
        token = ""


def find_chats(token: str) -> dict[int, str]:
    chats = {}
    for update in call(token, "getUpdates") or []:
        message = update.get("message") or update.get("my_chat_member")
        if message:
            chat = message["chat"]
            chats[chat["id"]] = chat.get("title") or chat.get("first_name", "")
    return chats


def choose(chats: dict[int, str]) -> int:
    options = list(chats.items())
    if len(options) == 1:
        return options[0][0]
    for number, (chat_id, name) in enumerate(options, 1):
        print(f"  {number}. {name} ({'group' if chat_id < 0 else 'private chat'})")
    while True:
        answer = input("Which one should get the alerts? Type its number: ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1][0]


def main():
    try:
        token, username = get_token()
        print(f"\nToken works. Your bot is @{username}")
        print(f"\nNow, in Telegram, do ONE of these:\n"
              f"  Just you:      open https://t.me/{username} and press START\n"
              f"  Nurse group:   add @{username} to the group, then send  /start@{username}  there")
        while True:
            input("\nWhen you have done that, press Enter here...")
            chats = find_chats(token)
            if chats:
                break
            print("No message has arrived yet. Send it again, wait a few seconds, and try again.")
        chat_id = choose(chats)
        if call(token, "sendMessage", chat_id=chat_id, text="BlinkTalk test: nurse alerts are working.") is None:
            print("Telegram refused the test message. Run this again.")
            return
        save_setting("TELEGRAM_CHAT_ID", str(chat_id))
        print(f"\nDone. A test message was sent to: {chats[chat_id]}\nRestart BlinkTalk to use it.")
    except requests.RequestException:      # not printed: the error contains the token
        print("Could not reach Telegram. Check the internet connection and run this again.")


if __name__ == "__main__":
    main()
