# ESP32 bedside unit: build guide

The unit beeps and flashes when a patient calls. A nurse presses its button to acknowledge. You need no electronics experience.

## 1. Shopping list
Prices are rough guesses; check before buying.

| Part | Qty | About (Rs) | Ask for |
|---|---|---|---|
| ESP32 DevKit (30 or 38 pin) | 1 | 400-600 | "ESP32 DevKit V1, WROOM-32" |
| **Active** buzzer, 2 legs, 3.3-5 V | 1 | 20-40 | Active, **not passive**. Avoid 3-pin "low level trigger" modules |
| Red LED, 5 mm | 2 | 5 | One spare |
| 220 ohm resistor | 2 | 5 | Red-red-brown stripes |
| Push button, 4 legs | 1 | 10 | "Tactile switch 12 mm" is easier to press |
| Breadboard, 830 points | 1 | 80-150 | |
| Jumper wires, male-male and male-female | 1 set | 100-150 | |
| Micro-USB or USB-C cable | 1 | 100-200 | Must be a **data** cable, not charge-only |

## 2. Practise in the simulator first (free)
1. Go to [wokwi.com](https://wokwi.com) and create a new **ESP32** Arduino project.
2. Replace the code in `sketch.ino` with everything in `firmware/blinktalk_esp32/blinktalk_esp32.ino`.
3. Open the `diagram.json` tab and replace it with `firmware/blinktalk_esp32/diagram.json`.
4. Press Play. Click the Serial Monitor, type `a` and press Enter: the LED flashes and the buzzer beeps.
5. Click the green button: it stops and prints "Nurse acknowledged".

Save a screenshot for the 1st Review. Your laptop app cannot reach the online simulator; use `3_fake_esp32.bat` for that.

## 3. Wiring
**Unplug the USB cable before changing any wire.**

| From | To |
|---|---|
| ESP32 **GPIO 25** (D25) | Buzzer **+** (longer leg) |
| Buzzer **-** | GND |
| ESP32 **GPIO 26** (D26) | One end of the 220 ohm resistor |
| Other end of the resistor | LED **longer** leg |
| LED **shorter** leg | GND |
| ESP32 **GPIO 27** (D27) | One leg of the button |
| Button leg **diagonally opposite** | GND |

```
GPIO25 ----------- (+) BUZZER (-) ------+
GPIO26 --[220 ohm]-- (long) LED (short) +--- GND
GPIO27 ----------- BUTTON --------------+
```

- Connect one ESP32 **GND** pin to the breadboard's long blue "-" line, then connect every GND to that line.
- On a full breadboard the two halves of the long lines may not be joined in the middle.
- The button needs no resistor: the ESP32 has one built in.

**Is the buzzer weak, or does the ESP32 restart when it beeps?** The buzzer needs more current than the pin should give (aim for under 20 mA). Add an NPN transistor (2N2222 or BC547): GPIO 25 → 1k resistor → base; emitter → GND; buzzer **-** → collector; buzzer **+** → VIN/5V. The code stays the same. Leg order differs between transistors, so check its datasheet.

## 4. Upload the code
1. Install the **Arduino IDE** from [arduino.cc](https://www.arduino.cc/en/software).
2. In **Boards Manager**, search `esp32` and install **"esp32 by Espressif Systems"**. This is a large download.
3. In `firmware/blinktalk_esp32`, copy `secrets.h.example`, rename the copy to `secrets.h`, and type your Wi-Fi name and password in it.
4. Open `blinktalk_esp32.ino`. Plug in the ESP32.
5. Choose **Tools > Board > ESP32 Dev Module**, and the new COM port under **Tools > Port**.
6. Press **Upload** (the arrow). If it stays on "Connecting...", hold the **BOOT** button on the ESP32 until it continues.
7. It should beep once. Open **Serial Monitor** at **115200** baud.

**No COM port?** Try another cable first. Otherwise install the driver for the chip near the USB socket: CP210x (Silicon Labs) or CH340 (WCH).

## 5. Connect it to BlinkTalk
1. The laptop and ESP32 must be on the **same Wi-Fi**, and it must be **2.4 GHz**. College Wi-Fi often blocks this, so a phone hotspot is the safest choice (on an iPhone turn on "Maximise Compatibility").
2. The Serial Monitor prints a line such as `ESP32_URL=http://192.168.1.50`. Copy it into `.env`, replacing the old `ESP32_URL` line.
3. Open that address with `/status` at the end in a browser. You should see `{"state":"idle","id":0}`.
4. Restart BlinkTalk and call the nurse. The unit beeps; press the button; BlinkTalk shows "Nurse acknowledged".

The address can change when the Wi-Fi restarts. Check it before every demo by typing `s` in the Serial Monitor.

## 6. Test each part
| Test | Do this | Expect |
|---|---|---|
| Power | Plug in | One short beep and flash |
| LED and buzzer | Type `a` in Serial Monitor | Both pulse |
| Button | Press during an alert | Stops, prints "Nurse acknowledged" |
| Full chain | Call nurse in BlinkTalk | Acknowledged on the laptop within about 2 s |
| Wi-Fi loss | Turn the hotspot off, call nurse | ESP32 shows "failed"; the laptop alarm still sounds |

- **LED never lights:** turn it around.
- **Button does nothing:** rotate it by 90 degrees, or use diagonal legs.
- **Buzzer only clicks:** it is a passive buzzer; you need an active one.

For a bedside demo, power the unit from a phone charger and put it in a small box with a hole for the button.
