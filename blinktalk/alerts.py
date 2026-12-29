"""Module 4: calling the nurse. Telegram, the ESP32 and the laptop alarm are
independent, so one failing never stops the others. Repeats until someone
presses the ESP32 button or 'Acknowledge' on the laptop."""
import threading
import time

import requests

from . import config
from .request_log import RequestLog

NO_REMOTE_REPEAT_S = 10      # alarm more often when nothing else got through


def send_telegram(text: str) -> str:
    token, chat = config.env("TELEGRAM_BOT_TOKEN"), config.env("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return "not set up"
    try:
        reply = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                              json={"chat_id": chat, "text": text}, timeout=8)
        return "delivered" if reply.ok and reply.json().get("ok") else f"failed ({reply.status_code})"
    except (requests.RequestException, ValueError):
        return "failed"      # never print the error: it contains the token


def esp32_get(path: str, **params):
    """One call to the ESP32 (or the fake one). Returns its JSON or None."""
    base = config.env("ESP32_URL").rstrip("/")
    if not base:
        return None
    try:
        reply = requests.get(base + path, params=params, timeout=2)
        reply.raise_for_status()
        return reply.json()
    except (requests.RequestException, ValueError):
        return None


class AlertManager:
    """on_change(status: dict) is called from background threads."""

    def __init__(self, log: RequestLog, alarm, on_change=lambda status: None,
                 telegram=send_telegram, esp32=esp32_get, poll_s: float = 1.0,
                 clock=time.monotonic):
        self.log, self.alarm, self.on_change = log, alarm, on_change
        self.telegram, self.esp32, self.clock = telegram, esp32, clock
        self._lock = threading.RLock()
        self._active: dict | None = None
        self._last_id = 0
        self._poll_s = poll_s
        self._stop = threading.Event()
        threading.Thread(target=self._watch, daemon=True).start()

    @property
    def active(self) -> bool:
        return self._active is not None

    def raise_alert(self, request_id: int, patient: str, text: str):
        with self._lock:
            earlier = self._active["requests"] if self._active else []
            # Time-based ids: an old button press can never match a new alert.
            self._last_id = max(int(time.time()), self._last_id + 1)
            self._active = {"id": self._last_id, "requests": earlier + [request_id],
                            "patient": patient, "text": text, "sent": self.clock(),
                            "alarm": self.clock(), "repeats": 0,
                            "telegram": "sending", "esp32": "sending"}
            alert = self._active
        self._deliver(alert)

    def add_details(self, patient: str, text: str):
        """Follow-up message, for example where the pain is."""
        threading.Thread(target=self.telegram, daemon=True,
                         args=(f"Patient {patient} adds: {text}",)).start()

    def acknowledge(self, by: str):
        with self._lock:
            alert, self._active = self._active, None
        if not alert:
            return
        for request_id in alert["requests"]:
            self.log.acknowledge(request_id, by)
        self.on_change({**alert, "state": "acknowledged", "by": by})
        # Quiet the buzzer, and tell the other nurses it is handled.
        threading.Thread(target=self.esp32, args=("/clear",), daemon=True).start()
        threading.Thread(target=self.telegram, daemon=True,
                         args=(f"Patient {alert['patient']}: acknowledged ({by}).",)).start()

    def close(self):
        self._stop.set()

    def _deliver(self, alert: dict):
        self._sound_alarm()
        self.on_change({**alert, "state": "alerting"})
        again = f" (reminder {alert['repeats']})" if alert["repeats"] else ""
        message = f"🔴 URGENT{again}: Patient {alert['patient']}: {alert['text']}"
        for channel, call in (("telegram", lambda: self.telegram(message)),
                              ("esp32", lambda: self._ring(alert["id"]))):
            threading.Thread(target=self._run_channel, args=(alert, channel, call), daemon=True).start()

    def _sound_alarm(self):
        try:
            self.alarm()
        except Exception as error:
            print(f"Laptop alarm failed: {error}")

    def _ring(self, alert_id: int) -> str:
        if not config.env("ESP32_URL"):
            return "not set up"
        return "delivered" if self.esp32("/alert", id=alert_id) else "failed"

    def _run_channel(self, alert: dict, channel: str, call):
        result = call()
        with self._lock:
            alert[channel] = result
            current = self._active is alert
        self.log.set_delivery(alert["requests"][-1], channel, result)
        if current:
            self.on_change({**alert, "state": "alerting"})
        elif channel == "esp32" and self._active is None:
            self.esp32("/clear")      # acknowledged while this was still on its way

    def _watch(self):
        while not self._stop.wait(self._poll_s):
            try:
                self.check()
            except Exception as error:
                print(f"Alert check problem: {type(error).__name__}: {error}")

    def check(self):
        """One round: was it acknowledged? Is it time to repeat?"""
        with self._lock:
            alert = self._active
        if not alert:
            return
        if alert["esp32"] == "delivered":
            status = self.esp32("/status") or {}
            if status.get("state") == "acknowledged" and status.get("id") == alert["id"]:
                if self._active is alert:
                    self.acknowledge("ESP32 button")
                return
        now = self.clock()
        if now - alert["sent"] >= config.ALERT_REPEAT_S:
            with self._lock:
                if self._active is not alert:
                    return
                alert["sent"] = alert["alarm"] = now
                alert["repeats"] += 1
            self.log.count_repeat(alert["requests"][-1])
            self._deliver(alert)
        elif ("delivered" not in (alert["telegram"], alert["esp32"])
              and now - alert["alarm"] >= NO_REMOTE_REPEAT_S):
            alert["alarm"] = now
            self._sound_alarm()
