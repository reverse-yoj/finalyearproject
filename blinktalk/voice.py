"""Module 3: speaking. Saved audio first, then gTTS online, then offline backup."""
import hashlib
import io
import queue
import threading
from pathlib import Path

from . import config

GTTS_TIMEOUT_S = 5


def cache_path(text: str, lang: str) -> Path:
    name = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    return config.VOICE_DIR / f"{lang}_{name}.mp3"


def fetch_gtts(text: str, lang: str) -> bytes:
    from gtts import gTTS
    buffer = io.BytesIO()
    gTTS(text, lang=lang, tld="co.in", timeout=GTTS_TIMEOUT_S).write_to_fp(buffer)
    return buffer.getvalue()


def save_line(text: str, lang: str) -> bool:
    """Save one fixed line for offline use. Returns True if it was downloaded."""
    path = cache_path(text, lang)
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_bytes(fetch_gtts(text, lang))
    part.replace(path)
    return True


def make_tone(pattern: list[tuple[int, float]], volume: float = 0.6):
    """pattern: (frequency in Hz, seconds); 0 Hz is silence."""
    import numpy as np
    import pygame
    rate = 44100
    parts = [np.sin(2 * np.pi * hz * np.arange(int(rate * s)) / rate) for hz, s in pattern]
    mono = (np.concatenate(parts) * volume * 32767).astype(np.int16)
    return pygame.mixer.Sound(buffer=np.repeat(mono[:, None], 2, axis=1).tobytes())


class Voice:
    """Speaks in the background so the board never freezes."""

    def __init__(self):
        import pygame
        self._pygame = pygame
        pygame.mixer.init(frequency=44100, size=-16, channels=2)
        self._speech = pygame.mixer.Channel(0)
        self._effects = pygame.mixer.Channel(1)
        self._beep = make_tone([(880, 0.12)])
        self._alarm = make_tone([(1200, 0.25), (0, 0.1), (900, 0.25), (0, 0.1)] * 5, 0.9)
        pygame.mixer.set_reserved(2)
        self._jobs: queue.Queue = queue.Queue()
        self._cancel = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def beep(self):
        if not self._effects.get_busy():      # never cut off the alarm
            self._effects.play(self._beep)

    def alarm(self):
        self._effects.play(self._alarm)

    def say(self, text: str, lang: str, offline: list[str] | None = None, urgent: bool = False):
        """offline: ready-made lines to use if `text` cannot be fetched."""
        if urgent:
            while not self._jobs.empty():
                try:
                    self._jobs.get_nowait()
                except queue.Empty:
                    break
            self._cancel.set()
            self._speech.stop()
        self._jobs.put((text, lang, offline or []))

    def _run(self):
        while True:
            text, lang, offline = self._jobs.get()
            self._cancel.clear()
            try:
                if not self._speak(text, lang):
                    for line in offline:
                        if line != text and not self._cancel.is_set():
                            self._speak(line, lang)
            except Exception as error:
                print(f"Voice problem: {type(error).__name__}: {error}")

    def _speak(self, text: str, lang: str) -> bool:
        path = cache_path(text, lang)
        try:
            data = path.read_bytes() if path.exists() else fetch_gtts(text, lang)
            sound = self._pygame.mixer.Sound(file=io.BytesIO(data))
        except Exception:
            return self._speak_windows(text) if lang == "en" else False
        if self._cancel.is_set():
            return True
        self._speech.play(sound)
        while self._speech.get_busy() and not self._cancel.is_set():
            self._pygame.time.wait(30)
        return True

    @staticmethod
    def _speak_windows(text: str) -> bool:
        """pyttsx3 uses the voices installed in Windows (English only here)."""
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", 150)
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception as error:
            print(f"Offline voice failed: {error}")
            return False
