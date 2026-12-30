"""Whole camera flows with a pretend camera and a fast pretend clock."""
import csv

import pytest

from blinktalk import calibration, config
from blinktalk.blink_events import FaceSample
from .test_tools import SilentVoice, open_window
from .helpers import FPS


class World:
    """A pretend volunteer. Time only moves when the program waits."""

    def __init__(self):
        self.now, self.sent, self.closed_spans = 100.0, 100.0, []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def close_eyes(self, delay, seconds):
        self.closed_spans.append((self.now + delay, self.now + delay + seconds))

    def drain(self):
        out = []
        while self.sent + 1 / FPS <= self.now:
            self.sent += 1 / FPS
            shut = any(a <= self.sent < b for a, b in self.closed_spans)
            out.append(FaceSample(t=self.sent, ear=0.10 if shut else 0.30))
        return out


def test_recorder_from_start_to_saved_file(tmp_path, monkeypatch):
    from tools import record_blinks
    world = World()

    class Voice(SilentVoice):
        beeps = 0

        def say(self, text, lang, **_):
            if "until you hear" in text:
                world.close_eyes(1, 6)
            if text.startswith("Part one"):
                for i in range(20):
                    world.close_eyes(8 + 5 * i, 0.2)

        def beep(self):
            Voice.beeps += 1
            if Voice.beeps > 1:              # the first beep ends calibration
                world.close_eyes(0.5, 1.0)

    class Camera:
        error, drain = None, staticmethod(world.drain)

        def close(self):
            pass

    answers = iter(["yes", "Ravi", "v01", "no"])
    monkeypatch.setattr("builtins.input", lambda _q: next(answers))
    monkeypatch.setattr(record_blinks, "time", world)
    monkeypatch.setattr(record_blinks, "Voice", Voice)
    monkeypatch.setattr(record_blinks, "CameraTracker", Camera)
    monkeypatch.setattr(config, "RECORDING_DIR", tmp_path)
    record_blinks.main()
    [path] = tmp_path.glob("V01_noglasses_*.csv")
    labels = [r["label"] for r in csv.DictReader(path.open(encoding="utf-8"))]
    assert labels.count("deliberate") == 40 and labels.count("natural") == 20


@pytest.mark.parametrize("succeeds", [True, False])
def test_app_calibration(tmp_path, monkeypatch, succeeds):
    from blinktalk import app as app_module, tracker
    from blinktalk.alerts import AlertManager
    from blinktalk.request_log import RequestLog
    monkeypatch.setattr(config, "PATIENT_DIR", tmp_path)
    warnings = []
    monkeypatch.setattr(app_module.messagebox, "showwarning", lambda *a: warnings.append(a))

    class Camera:
        error, preview, fps = None, None, 30.0

        def drain(self):
            return []

        def close(self):
            pass
    monkeypatch.setattr(tracker, "CameraTracker", Camera)
    root, voice, log = open_window(), SilentVoice(), RequestLog(tmp_path / "a.db")
    alerts = AlertManager(log, voice.alarm, telegram=lambda t: "x", esp32=lambda *a, **k: None)
    app = app_module.App(root, voice=voice, log=log, alerts=alerts)
    app.begin()
    t = 0.0
    while app.calibrating and not warnings and t < 60:
        shut = succeeds and app.calibrating["stage"] == "closed"
        app._on_sample(FaceSample(t=t, ear=0.1 if shut else 0.3))
        t += 1 / FPS
    if succeeds:
        assert calibration.load("P01").threshold == pytest.approx(0.2)
        assert app.board and app.detector
    else:
        assert warnings and app.calibrating["stage"] == "open"      # starts again
    app.close()
