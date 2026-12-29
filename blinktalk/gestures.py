"""Joins eyes and head into the three things a patient can 'say' to the board."""
from enum import Enum

from . import config
from .blink_events import BlinkDetector, Calibration, FaceSample
from .face_math import angle_difference


class Gesture(Enum):
    SELECT = "select"        # deliberate blink
    BACK = "back"            # head turned or tilted, and held
    REST = "rest"            # eyes closed for a long time


class GestureDetector:
    def __init__(self, calibration: Calibration, intent):
        self.calibration = calibration
        self.intent = intent
        self.blinks = BlinkDetector(calibration)
        self.last_event = None           # most recent BlinkEvent, for the screen
        self._rest_sent = False
        self._moved_since = None
        self._back_sent = False

    @property
    def eyes_closed(self) -> bool:
        return self.blinks.is_closed

    def closed_for(self, now: float) -> float:
        return self.blinks.closed_for(now)

    def _head_moved(self, s: FaceSample) -> bool:
        return (abs(s.turn - self.calibration.turn) > config.HEAD_TURN_LIMIT
                or abs(angle_difference(s.roll, self.calibration.roll)) > config.HEAD_ROLL_LIMIT)

    def update(self, sample: FaceSample) -> Gesture | None:
        if not sample.face_found:
            self.blinks.reset()
            self._moved_since, self._rest_sent = None, False
            return None

        # EAR is unreliable while the head is turned, so blinks are ignored then.
        if self._head_moved(sample):
            self.blinks.reset()
            self._rest_sent = False
            if self._moved_since is None:
                self._moved_since, self._back_sent = sample.t, False
            if not self._back_sent and sample.t - self._moved_since >= config.HEAD_HOLD_S:
                self._back_sent = True
                return Gesture.BACK
            return None
        self._moved_since = None

        event = self.blinks.update(sample)
        if self.blinks.closed_for(sample.t) >= config.REST_S and not self._rest_sent:
            self._rest_sent = True
            return Gesture.REST
        if event is None:
            return None
        self.last_event = event
        rested, self._rest_sent = self._rest_sent, False
        if rested or event.duration >= config.REST_S:
            return None
        return Gesture.SELECT if self.intent.is_deliberate(event) else None
