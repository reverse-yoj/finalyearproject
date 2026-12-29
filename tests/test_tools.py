"""Training, recording rules, the dashboard and the real window (no camera, no sound)."""
import random
import tkinter as tk

import pandas as pd
import pytest

from blinktalk import config
from blinktalk.blink_events import FEATURES, BlinkEvent
from blinktalk.gestures import Gesture
from blinktalk.request_log import RequestLog


def fake_blinks(people=4):
    """Made-up numbers to test the code only. Never use these as results."""
    rng, rows = random.Random(0), []
    for p in range(people):
        for label, low, high in (("natural", 0.1, 0.4), ("deliberate", 0.7, 1.4)):
            for _ in range(15):
                rows.append([f"V{p:02}", "volunteer", label, rng.uniform(low, high), 0.0, 0.2, 5.0, 5.0, 0.01])
    return pd.DataFrame(rows, columns=["person", "source", "label", *FEATURES])


def test_training_saves_a_model_the_app_can_use(tmp_path, monkeypatch):
    from blinktalk.intent import load_intent
    from tools import train_model
    fake_blinks().to_csv(tmp_path / "V.csv", index=False)
    data = train_model.load_data(tmp_path, tmp_path / "none.csv")
    monkeypatch.setattr(train_model, "load_data", lambda: data)
    monkeypatch.setattr(train_model, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(config, "BLINK_MODEL", tmp_path / "m.joblib")
    train_model.main()
    intent = load_intent(tmp_path / "m.joblib")
    assert intent.name != "rule"
    blink = lambda s: BlinkEvent(0, s, s, 0.0, 0.2, 5.0, 5.0, 0.01)
    assert intent.is_deliberate(blink(1.0)) and not intent.is_deliberate(blink(0.2))
    assert (tmp_path / "results" / "confusion_matrices.png").exists()


def test_training_refuses_too_few_people(tmp_path, monkeypatch):
    from tools import train_model
    data = fake_blinks(2).assign(y=0)
    monkeypatch.setattr(train_model, "load_data", lambda: data)
    with pytest.raises(SystemExit):
        train_model.main()


def test_broken_model_file_falls_back_to_rule(tmp_path):
    from blinktalk.intent import load_intent
    (tmp_path / "m.joblib").write_bytes(b"junk")
    assert load_intent(tmp_path / "m.joblib").name == "rule"


def test_recorder_ignores_natural_blink_after_beep():
    from tools.record_blinks import deliberate_after
    blink = lambda start, s: BlinkEvent(start, start + s, s, 0, 0, 0, 0, 0)
    assert deliberate_after([blink(10.2, 0.2)], 10) is None
    assert deliberate_after([blink(10.2, 0.2), blink(11, 1.0)], 10).duration == 1.0
    assert deliberate_after([blink(13.5, 1.0)], 10) is None


@pytest.mark.parametrize("filled", [False, True])
def test_dashboard_opens(tmp_path, monkeypatch, filled):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "d.db")
    log = RequestLog(tmp_path / "d.db")
    monkeypatch.setattr(RequestLog.__init__, "__defaults__", (tmp_path / "d.db",))
    if filled:
        log.add("P01", "ta", ["water", "food"], "x", "template", 12.0)
        log.acknowledge(log.add("P01", "ta", ["pain"], "x", "fixed", urgent=True), "ESP32 button")
        log.add("P02", "en", ["call_nurse"], "x", "fixed", urgent=True)
    page = AppTest.from_file(str(config.ROOT / "blinktalk" / "dashboard.py"), default_timeout=60).run()
    assert not page.exception
    if filled:
        assert [m.value for m in page.metric][:2] == ["3", "2"]
        assert "P02" in page.error[0].value


class SilentVoice:
    def __init__(self):
        self.said = []

    def say(self, text, lang, offline=None, urgent=False):
        self.said.append(text)

    def beep(self):
        pass

    alarm = beep


def open_window():
    """Under pytest on Windows, Tk sometimes fails to read its own files.
    Started normally it does not, so only the tests need to try again."""
    for _ in range(4):
        try:
            return tk.Tk()
        except tk.TclError as error:
            problem = error
    raise problem


def test_window_from_blink_to_speech_and_alert(tmp_path, monkeypatch):
    from blinktalk.alerts import AlertManager
    from blinktalk.app import App
    monkeypatch.setenv("AI_PROVIDER", "off")
    root = open_window()
    voice, log = SilentVoice(), RequestLog(tmp_path / "a.db")
    alerts = AlertManager(log, voice.alarm, telegram=lambda t: "delivered", esp32=lambda *a, **k: None)
    app = App(root, voice=voice, log=log, alerts=alerts)
    alerts.on_change = lambda s: app.inbox.put(("alert", s))

    def choose(tile_id):
        index = [t.id for t in app.book.tiles].index(tile_id)
        app.board._to_rows()
        app.board.row = index // 4
        app.on_gesture(Gesture.SELECT)
        app.board.col = index % 4
        app.on_gesture(Gesture.SELECT)
        app._draw()

    def pump(done):
        for _ in range(300):
            root.update()
            if done():
                return
            root.after(10)
        pytest.fail("window did not respond")

    for lang in ("English", "Tamil", "Hindi"):
        app.language_box.set(lang)
        app.begin(camera=False)
        choose("water")
        choose("speak")
        sentence = app.book.tile("water").sentence[app.lang]
        pump(lambda: app.sentence_label.cget("text") == sentence and sentence in voice.said)
        choose("call_nurse")
        assert not alerts.active
        app.on_gesture(Gesture.SELECT)
        assert alerts.active
        pump(lambda: "ALERT" in app.alert_label.cget("text"))
        app.ack_button.invoke()
        pump(lambda: "acknowledged" in app.alert_label.cget("text"))
        assert log.all()[0]["acknowledged_by"] == "Laptop button"
        app.stop()
    app.close()
