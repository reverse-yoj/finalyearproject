"""Loads the phrase board from phrases.json (edit that file to change phrases)."""
import json
from dataclasses import dataclass, field
from pathlib import Path

LANGUAGES = {"en": "English", "ta": "Tamil", "hi": "Hindi"}


@dataclass(frozen=True)
class Tile:
    id: str
    kind: str                      # phrase, instant, speak, back
    text: dict = field(hash=False)
    sentence: dict = field(default_factory=dict, hash=False)
    urgent: bool = False           # needs confirmation, then alerts the nurse
    complete: bool = False         # says everything on its own, nothing to add


class PhraseBook:
    def __init__(self, path: Path = Path(__file__).with_name("phrases.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.columns = raw["columns"]
        self.tiles = [Tile(**t) for t in raw["tiles"]]
        self.combos = {frozenset(k.split("+")): v for k, v in raw["combos"].items()}
        self.prompts = raw["prompts"]

    @property
    def rows(self) -> list[list[Tile]]:
        return [self.tiles[i:i + self.columns] for i in range(0, len(self.tiles), self.columns)]

    def tile(self, tile_id: str) -> Tile:
        return next(t for t in self.tiles if t.id == tile_id)

    def offline_sentences(self, picks: list[Tile], lang: str) -> list[str]:
        """Ready-made sentences for these picks. All of them have saved audio."""
        left, out = list(picks), []
        while left:
            first = left.pop(0)
            partner = next((t for t in left if frozenset((first.id, t.id)) in self.combos), None)
            if partner:
                left.remove(partner)
                out.append(self.combos[frozenset((first.id, partner.id))][lang])
            else:
                out.append(first.sentence[lang])
        return out

    def fixed_lines(self, lang: str) -> list[str]:
        """Every line that must be speakable with no internet."""
        lines = [t.sentence[lang] for t in self.tiles if t.sentence]
        lines += [v[lang] for v in self.combos.values()]
        lines += [v[lang] for v in self.prompts.values()]
        return lines
