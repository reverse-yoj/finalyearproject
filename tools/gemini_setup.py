"""Module 3: guided Gemini setup. Saves the key in .env and tries real sentences.
Run: 8_gemini_setup.bat"""
import os
import re
import time

import requests

from blinktalk import config
from blinktalk.phrases import LANGUAGES, PhraseBook
from blinktalk.sentences import TIMEOUT_S, ask_gemini, build_prompt, check
from tools.telegram_setup import save_setting

MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def list_models(key: str) -> list[str] | None:
    """Names of the text models this key can use, or None if the key is refused."""
    reply = requests.get(MODELS_URL, headers={"x-goog-api-key": key}, params={"pageSize": 1000}, timeout=15)
    if reply.status_code in (400, 401, 403):
        return None
    reply.raise_for_status()
    return [m["name"].removeprefix("models/") for m in reply.json().get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])]


def pick_model(available: list[str], wanted: str) -> str | None:
    """Keep the wanted model if it exists, else the newest plain Flash-Lite or Flash."""
    if wanted in available:
        return wanted
    plain = []
    for name in available:
        match = re.fullmatch(r"gemini-(\d+(?:\.\d+)?)-flash(-lite)?", name)
        if match:
            plain.append((match[2] is not None, float(match[1]), name))
    return max(plain)[2] if plain else None


def get_key() -> tuple[str, list[str]]:
    key = config.env("GEMINI_API_KEY")
    while True:
        if not key:
            key = input("\nPaste your Gemini API key (right-click pastes), then press Enter:\n").strip()
            if not re.fullmatch(r"[\w.\-]{20,}", key):
                print("That does not look like a key. Copy all of it, with no spaces.")
                key = ""
                continue
        models = list_models(key)
        if models is not None:
            return key, models
        print("Google did not accept that key. Copy it again from https://aistudio.google.com/apikey")
        key = ""


def try_sentences() -> int:
    """Ask for one sentence per language. Returns how many worked."""
    book, worked = PhraseBook(), 0
    picks = [book.tile("water"), book.tile("medicine")]
    print("\nTrying: Water + Medicine")
    for lang, name in LANGUAGES.items():
        started = time.monotonic()
        try:
            text = check(ask_gemini(build_prompt(book.offline_sentences(picks, lang), lang)), lang)
            worked += 1
            print(f"  {name}: {text}   ({time.monotonic() - started:.1f} s)")
        except requests.Timeout:
            print(f"  {name}: took longer than {TIMEOUT_S} s, so the app would use its offline sentence")
        except requests.HTTPError as error:
            code = error.response.status_code
            print(f"  {name}: Google answered with error {code}"
                  + (" (free limit reached; wait a minute and run this again)" if code == 429 else ""))
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as error:
            print(f"  {name}: no usable sentence ({type(error).__name__})")
    return worked


def main():
    try:
        key, models = get_key()
        model = pick_model(models, config.env("GEMINI_MODEL", "gemini-3.5-flash-lite"))
        if model is None:
            print("The key works, but no suitable Flash model was found for it.")
            return
        for name, value in (("GEMINI_API_KEY", key), ("GEMINI_MODEL", model), ("AI_PROVIDER", "gemini")):
            save_setting(name, value)
            os.environ[name] = value
        print(f"\nKey accepted and saved. Model: {model}")
        worked = try_sentences()
        print("\nDone. Restart BlinkTalk to use AI sentences." if worked == len(LANGUAGES) else
              "\nThe key is saved, but not every sentence worked. BlinkTalk still speaks, using offline sentences.")
    except requests.RequestException:
        print("Could not reach Google. Check the internet connection and run this again.")


if __name__ == "__main__":
    main()
