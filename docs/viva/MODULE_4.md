# Module 4: Nurse alert and monitoring (Member D)

**In one sentence:** I make sure a nurse is called, can respond, and that every request is recorded.

**Files:** `alerts.py`, `firmware/blinktalk_esp32`, `fake_esp32.py`, `request_log.py`, `dashboard.py`

## How it works
1. After confirmation three things start **at the same time**: a Telegram message, the ESP32 buzzer and LED, and the laptop alarm. If one fails, the others still work.
2. The laptop calls `http://<esp32>/alert?id=...`. The ESP32 beeps and flashes.
3. The nurse presses the button. The laptop asks `/status` every second and sees "acknowledged".
4. If nobody responds in 60 seconds, everything repeats.
5. Each request goes into an SQLite file. The Streamlit dashboard shows waiting alerts, response times and common needs.

## The circuit
Buzzer on GPIO 25, LED on GPIO 26 through 220 ohm, button on GPIO 27 to GND using the built-in pull-up resistor, so **pressed reads LOW**.

**LED current:** (3.3 V - 2.0 V) / 220 ohm = about 6 mA, which is safe for the pin.

## Likely questions
- **Why does the laptop ask the ESP32, and not the reverse?** Windows Firewall usually blocks incoming connections. See `docs/adr/0003`.
- **Why does each alert have an id?** So an old button press cannot answer a new alert.
- **What is debounce?** A button's contacts bounce for a few milliseconds; we wait 40 ms so one press counts once.
- **Why SQLite, not MySQL?** One laptop, one file, no server to manage.
- **What is the business value?** Response times and common needs help a hospital plan staff.
- **Security limits?** Anyone on the same Wi-Fi could reach the ESP32, so use a private network. A real product would need a password and encryption.
