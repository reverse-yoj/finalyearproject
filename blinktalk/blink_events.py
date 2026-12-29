"""Module 1 -> Module 2: turns a stream of face samples into blink events."""
from dataclasses import dataclass, asdict

FEATURES = ["duration", "min_openness", "mean_openness",
            "closing_speed", "opening_speed", "head_movement"]


@dataclass(frozen=True)
class FaceSample:
    """One camera frame, reduced to numbers. No picture is kept."""
    t: float                 # seconds
    ear: float = 0.0
    turn: float = 0.0
    roll: float = 0.0
    face_found: bool = True


@dataclass(frozen=True)
class Calibration:
    """What 'open', 'closed' and 'facing forward' look like for one patient."""
    open_ear: float = 0.30
    closed_ear: float = 0.10
    turn: float = 0.0
    roll: float = 0.0

    @property
    def threshold(self) -> float:
        return (self.open_ear + self.closed_ear) / 2

    def openness(self, ear: float) -> float:
        """0 = this patient's closed eye, 1 = their open eye."""
        return (ear - self.closed_ear) / max(self.open_ear - self.closed_ear, 1e-6)


@dataclass(frozen=True)
class BlinkEvent:
    start: float
    end: float
    duration: float
    min_openness: float
    mean_openness: float
    closing_speed: float     # openness lost per second
    opening_speed: float     # openness regained per second
    head_movement: float     # change in nose offset during the blink

    def features(self) -> list[float]:
        values = asdict(self)
        return [values[name] for name in FEATURES]


class BlinkDetector:
    """Feed it samples in time order; it returns a BlinkEvent when eyes reopen."""

    LOOKBACK_S = 0.4         # open-eye history used to measure closing speed
    MAX_GAP_S = 0.3          # a longer camera pause makes the blink untrustworthy

    def __init__(self, calibration: Calibration):
        self.calibration = calibration
        self._last_t = None
        self.reset()

    def reset(self):
        self._history: list[FaceSample] = []
        self._closed: list[FaceSample] = []

    @property
    def is_closed(self) -> bool:
        return bool(self._closed)

    def closed_for(self, now: float) -> float:
        return now - self._closed[0].t if self._closed else 0.0

    def update(self, sample: FaceSample) -> BlinkEvent | None:
        gap = sample.t - self._last_t if self._last_t is not None else 0.0
        self._last_t = sample.t
        if not sample.face_found:
            self.reset()
            return None
        if gap > self.MAX_GAP_S:
            # The laptop stuttered. Without this, a natural blink during the
            # pause would look long enough to be deliberate.
            self.reset()
        if sample.ear < self.calibration.threshold:
            self._closed.append(sample)
            return None
        event = self._finish(sample) if self._closed else None
        if event:
            self._history = []
        self._closed = []
        self._history = [s for s in self._history if sample.t - s.t <= self.LOOKBACK_S]
        self._history.append(sample)
        return event

    def _finish(self, reopened: FaceSample) -> BlinkEvent:
        openness = self.calibration.openness
        closed = self._closed
        levels = [openness(s.ear) for s in closed]
        lowest = min(levels)
        first_low = closed[levels.index(lowest)]
        last_low = closed[len(levels) - 1 - levels[::-1].index(lowest)]
        before = self._history[-1] if self._history else closed[0]

        def speed(a: FaceSample, b: FaceSample) -> float:
            gap = b.t - a.t
            return abs(openness(b.ear) - openness(a.ear)) / gap if gap > 0 else 0.0

        turns = [s.turn for s in closed]
        return BlinkEvent(
            start=closed[0].t, end=reopened.t,
            duration=reopened.t - closed[0].t,
            min_openness=lowest, mean_openness=sum(levels) / len(levels),
            closing_speed=speed(before, first_low),
            opening_speed=speed(last_low, reopened),
            head_movement=max(turns) - min(turns))
