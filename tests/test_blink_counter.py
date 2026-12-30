"""Runs the real blink counter screen with a pretend camera."""
import numpy as np

from blinktalk import blink_counter
from .helpers import CLOSED, OPEN, frames


def run(monkeypatch, segments):
    """One frame per screen refresh, like a real webcam. Returns the text shown."""
    samples, shown = frames(segments), []

    class Camera:
        error, fps = None, 30.0
        preview = np.zeros((240, 320, 3), np.uint8)

        def drain(self):
            return [samples.pop(0)] if samples else []

        def close(self):
            pass

    monkeypatch.setattr(blink_counter, "CameraTracker", Camera)
    monkeypatch.setattr(blink_counter.cv2, "putText", lambda _view, text, *a: shown.append(text))
    monkeypatch.setattr(blink_counter.cv2, "imshow", lambda *a: None)
    monkeypatch.setattr(blink_counter.cv2, "destroyAllWindows", lambda: None)
    monkeypatch.setattr(blink_counter.cv2, "waitKey", lambda _ms: -1 if samples else ord("q"))
    blink_counter.main()
    return shown


def test_counts_blinks_after_warm_up(monkeypatch):
    shown = run(monkeypatch, [(4, OPEN), (0.2, CLOSED), (1, OPEN), (1, CLOSED), (1, OPEN),
                              (2, {"turn": 0.3}), (0.5, OPEN), (0.5, {"face_found": False})])
    assert "Natural blinks: 1" in shown
    assert "Deliberate blinks: 1" in shown
    assert "Head movements: 1" in shown
    assert shown[-1] == "Face not visible"


def test_no_face_keeps_waiting(monkeypatch):
    shown = run(monkeypatch, [(1, {"face_found": False})])
    assert set(shown) == {"Look at the camera with eyes open..."}
