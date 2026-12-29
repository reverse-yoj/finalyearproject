"""Module 2: was that blink deliberate, or just a natural blink?"""
from pathlib import Path

from . import config
from .blink_events import FEATURES, BlinkEvent


class RuleIntent:
    """Starting rule: eyes closed for long enough. Needs no training."""
    name = "rule"

    def __init__(self, min_s: float = config.DELIBERATE_MIN_S):
        self.min_s = min_s

    def is_deliberate(self, event: BlinkEvent) -> bool:
        return event.duration >= self.min_s


class ModelIntent:
    """Uses the classifier trained by tools/train_model.py."""

    def __init__(self, model, name: str):
        self.model, self.name = model, name

    def is_deliberate(self, event: BlinkEvent) -> bool:
        return bool(self.model.predict([event.features()])[0])


def load_intent(path: Path = config.BLINK_MODEL):
    """The trained model if there is a usable one, otherwise the rule."""
    if not path.exists():
        return RuleIntent()
    try:
        import joblib
        saved = joblib.load(path)
        if saved["features"] != FEATURES:
            raise ValueError("model was trained on different features")
        return ModelIntent(saved["model"], saved["name"])
    except Exception as error:
        print(f"Could not use {path.name} ({error}). Using the timing rule instead.")
        return RuleIntent()
