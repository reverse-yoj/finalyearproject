import threading
import time

import pytest
import requests

from blinktalk import config
from blinktalk.alerts import AlertManager, esp32_get
from blinktalk.fake_esp32 import make_server
from blinktalk.request_log import RequestLog


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def esp(monkeypatch):
    server = make_server(port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("ESP32_URL", f"http://127.0.0.1:{server.server_port}")
    yield server.unit
    server.shutdown()
    server.server_close()


@pytest.fixture
def setup(tmp_path):
    made = []

    def make(telegram=lambda text: "delivered", **extra):
        log, clock, sounds, messages = RequestLog(tmp_path / "t.db"), Clock(), [], []

        def tell(text):
            messages.append(text)
            return telegram(text)
        # poll_s is huge: tests call check() themselves
        manager = AlertManager(log, lambda: sounds.append(1), telegram=tell, clock=clock, poll_s=999, **extra)
        made.append(manager)
        manager.sounds, manager.messages, manager.test_clock = sounds, messages, clock
        return manager
    yield make
    for m in made:
        m.close()


def wait(condition):
    end = time.time() + 5
    while not condition():
        assert time.time() < end, "timed out"
        time.sleep(0.01)


def raise_one(m, text="Call nurse"):
    rid = m.log.add("P01", "en", ["call_nurse"], text, "fixed", urgent=True)
    m.raise_alert(rid, "P01", text)
    return rid


def test_button_press_acknowledges(esp, setup):
    m = setup()
    raise_one(m)
    wait(lambda: m.log.all()[0]["esp32"] and m.log.all()[0]["telegram"])
    assert esp.state == "alerting" and len(m.sounds) == 1
    requests.get(config.env("ESP32_URL") + "/button", timeout=2)
    m.check()
    row = m.log.all()[0]
    assert row["acknowledged_by"] == "ESP32 button" and not m.active
    assert (row["telegram"], row["esp32"]) == ("delivered", "delivered")


def test_old_button_press_does_not_answer_new_alert(esp, setup):
    m = setup()
    raise_one(m)
    wait(lambda: m._active["esp32"] == "delivered")
    esp.handle("/button", {})
    esp.id -= 1
    m.check()
    assert m.active


def test_esp32_down_still_sends_telegram_and_alarm(monkeypatch, setup):
    monkeypatch.setenv("ESP32_URL", "http://127.0.0.1:9")
    m = setup()
    raise_one(m)
    wait(lambda: m.log.all()[0]["esp32"])
    wait(lambda: m.log.all()[0]["telegram"])
    row = m.log.all()[0]
    assert row["esp32"] == "failed" and row["telegram"] == "delivered" and m.sounds


def test_telegram_down_still_rings_esp32(esp, setup):
    m = setup(telegram=lambda text: "failed")
    raise_one(m)
    wait(lambda: esp.state == "alerting")
    wait(lambda: m.log.all()[0]["telegram"] == "failed")


def test_repeats_every_minute_until_acknowledged(esp, setup):
    m = setup()
    raise_one(m)
    wait(lambda: m._active["esp32"] == "delivered")
    m.test_clock.now = 59
    m.check()
    assert len(m.sounds) == 1
    m.test_clock.now = 61
    m.check()
    wait(lambda: any("reminder 1" in t for t in m.messages))
    assert len(m.sounds) == 2 and m.log.all()[0]["repeats"] == 1
    m.acknowledge("Laptop")
    m.test_clock.now = 200
    m.check()
    assert len(m.sounds) == 2 and m.log.all()[0]["acknowledged_by"] == "Laptop"


def test_alarm_is_more_frequent_when_nothing_was_delivered(monkeypatch, setup):
    monkeypatch.setenv("ESP32_URL", "")
    m = setup(telegram=lambda text: "failed")
    raise_one(m)
    wait(lambda: (m._active["telegram"], m._active["esp32"]) == ("failed", "not set up"))
    m.test_clock.now = 11
    m.check()
    assert len(m.sounds) == 2


def test_broken_alarm_does_not_stop_messages(esp, setup):
    m = setup()
    m.alarm = lambda: 1 / 0
    raise_one(m)
    wait(lambda: m.messages and esp.state == "alerting")


def test_second_alert_acknowledges_both(esp, setup):
    m = setup()
    raise_one(m)
    raise_one(m, "Can't breathe")
    m.acknowledge("Laptop")
    assert all(r["acknowledged_at"] for r in m.log.all())


def test_fake_esp32_rejects_unknown_and_bad(esp):
    assert esp32_get("/nope") is None
    assert esp32_get("/alert", id="abc") is None
    assert esp32_get("/status")["state"] == "idle"
