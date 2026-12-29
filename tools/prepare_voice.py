"""Module 3: download the audio for every fixed line, so it works offline.
Run once with internet, and again after editing phrases.json:
  python -m tools.prepare_voice"""
import sys
import time

from blinktalk.phrases import LANGUAGES, PhraseBook
from blinktalk.voice import cache_path, save_line


def main() -> int:
    book, failed, new = PhraseBook(), 0, 0
    for lang, name in LANGUAGES.items():
        for line in dict.fromkeys(book.fixed_lines(lang)):
            try:
                if save_line(line, lang):
                    new += 1
                    time.sleep(0.2)      # be gentle with the free service
            except Exception as error:
                failed += 1
                print(f"  could not get {name}: {line} ({type(error).__name__})")
        ready = sum(cache_path(line, lang).exists() for line in set(book.fixed_lines(lang)))
        print(f"{name}: {ready} lines ready")
    print(f"{new} downloaded, {failed} failed." + (" Check the internet and run again." if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
