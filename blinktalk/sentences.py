"""Module 3: picks -> one polite sentence. AI first, offline templates as backup.
Only the chosen phrases are sent to the AI: no video, name or patient code."""
import re
from dataclasses import dataclass

import requests

from . import config
from .phrases import LANGUAGES, PhraseBook, Tile

TIMEOUT_S = 6
SCRIPT = {"en": r"[A-Za-z]", "ta": r"[\u0B80-\u0BFF]", "hi": r"[\u0900-\u097F]"}


@dataclass(frozen=True)
class Sentence:
    text: str
    source: str              # gemini, ollama or template
    offline: list[str]       # ready-made version, always speakable


def build_prompt(lines: list[str], lang: str) -> str:
    """lines: the ready-made sentences for the picks, already in the right language.
    Whole sentences keep the meaning clearer than tile names such as "Chest"."""
    said = "\n".join(f"- {line}" for line in lines)
    return (
        f"A patient who cannot speak wants to tell a nurse these things in {LANGUAGES[lang]}:\n"
        f"{said}\n"
        f"Join them into ONE short, polite, natural sentence in simple everyday spoken {LANGUAGES[lang]}, "
        "in the first person and in the same order. Keep every item and its exact meaning. "
        "Do not add any symptom, cause, link, amount, time or advice. "
        f"Reply with only the sentence, in {LANGUAGES[lang]} script.")


def check(text: str, lang: str) -> str:
    """Reject empty, rambling or wrong-language replies."""
    text = text.strip().strip('"“”').strip()
    if not text or len(text) > 200 or "\n" in text:
        raise ValueError("unusable AI reply")
    letters = re.findall(r"[^\W\d_]", text)
    in_script = re.findall(SCRIPT[lang], text)
    if not letters or len(in_script) < 0.6 * len(letters):
        raise ValueError("AI reply is in the wrong language")
    return text


def ask_gemini(prompt: str) -> str:
    key = config.env("GEMINI_API_KEY")
    if not key:
        raise ValueError("no Gemini key")
    model = config.env("GEMINI_MODEL", "gemini-3.5-flash-lite")
    reply = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key},
        json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=TIMEOUT_S)
    reply.raise_for_status()
    parts = reply.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def ask_ollama(prompt: str) -> str:
    reply = requests.post(
        "http://127.0.0.1:11434/api/chat",
        json={"model": config.env("OLLAMA_MODEL", "gemma3:1b"), "stream": False,
              "messages": [{"role": "user", "content": prompt}]}, timeout=30)
    reply.raise_for_status()
    return reply.json()["message"]["content"]


PROVIDERS = {"gemini": ask_gemini, "ollama": ask_ollama}


def make_sentence(book: PhraseBook, picks: list[Tile], lang: str) -> Sentence:
    offline = book.offline_sentences(picks, lang)
    provider = config.env("AI_PROVIDER", "off").lower()
    ask = PROVIDERS.get(provider)
    # A single pick already has a good sentence, so it never waits for AI.
    if ask and len(picks) > 1:
        try:
            return Sentence(check(ask(build_prompt(offline, lang)), lang), provider, offline)
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as error:
            print(f"AI sentence not available ({type(error).__name__}); using the offline one.")
    return Sentence(" ".join(offline), "template", offline)
