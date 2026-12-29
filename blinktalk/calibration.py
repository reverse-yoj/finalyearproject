"""Per-patient calibration: a few seconds with eyes open, then eyes closed."""
import json
import re
from dataclasses import asdict
from statistics import median

from . import config
from .blink_events import Calibration, FaceSample

MIN_SAMPLES = 15
MIN_GAP = 0.05               # open and closed EAR must differ at least this much


class CalibrationError(ValueError):
    pass


def calibrate(open_samples: list[FaceSample], closed_samples: list[FaceSample]) -> Calibration:
    opened = [s for s in open_samples if s.face_found]
    closed = [s for s in closed_samples if s.face_found]
    if len(opened) < MIN_SAMPLES or len(closed) < MIN_SAMPLES:
        raise CalibrationError("The face was not visible for long enough.")
    # Medians ignore the odd natural blink or late reaction.
    result = Calibration(
        open_ear=median(s.ear for s in opened),
        closed_ear=median(s.ear for s in closed),
        turn=median(s.turn for s in opened),
        roll=median(s.roll for s in opened))
    if result.open_ear - result.closed_ear < MIN_GAP:
        raise CalibrationError("Open and closed eyes looked too similar. "
                               "Improve the light, move closer, or reduce glare on glasses.")
    return result


def valid_code(code: str) -> str:
    """Patient/volunteer codes only, such as P01 or V07. Never names."""
    code = code.strip().upper()
    if not re.fullmatch(r"[A-Z]\d{1,3}", code):
        raise ValueError("Use a code such as P01, not a name.")
    return code


def _path(code: str):
    return config.PATIENT_DIR / f"{valid_code(code)}.json"


def save(code: str, calibration: Calibration):
    path = _path(code)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(calibration), indent=2), encoding="utf-8")


def load(code: str) -> Calibration | None:
    path = _path(code)
    if not path.exists():
        return None
    return Calibration(**json.loads(path.read_text(encoding="utf-8")))
