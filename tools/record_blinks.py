"""Module 2: guided recording for volunteers. About 5 minutes. No video is saved.
Run:  python -m tools.record_blinks"""
import csv
import random
import time
from datetime import datetime

from blinktalk import config
from blinktalk.blink_events import FEATURES, BlinkDetector
from blinktalk.calibration import CalibrationError, calibrate, valid_code
from blinktalk.tracker import CameraTracker
from blinktalk.voice import Voice

NATURAL_S = 120
DELIBERATE_COUNT = 40
RESPONSE_S = 3.0             # a deliberate blink must start this soon after a beep
MIN_DELIBERATE_S = 0.4       # shorter than this after a beep = a natural blink
COLUMNS = ["person", "source", "label", *FEATURES]


def collect(tracker, seconds, on_sample=lambda s: None):
    end, out = time.monotonic() + seconds, []
    while time.monotonic() < end:
        if tracker.error:
            raise SystemExit(f"Camera problem: {tracker.error}")
        for s in tracker.drain():
            out.append(s)
            on_sample(s)
        time.sleep(0.01)
    return out


def tell(voice, text, wait=4.0):
    print("\n" + text)
    voice.say(text, "en")
    time.sleep(wait)


def deliberate_after(events, beep_t):
    """The volunteer's answer to one beep: the longest closure that began in time."""
    answers = [e for e in events
               if beep_t <= e.start <= beep_t + RESPONSE_S
               and MIN_DELIBERATE_S <= e.duration < config.REST_S]
    return max(answers, key=lambda e: e.duration, default=None)


def main():
    print("BlinkTalk recording. Only blink measurements are saved, never video.")
    if input("Does the volunteer agree to take part? They can stop any time. (yes/no) ").strip().lower() not in ("yes", "y"):
        return
    while True:
        try:
            person = valid_code(input("Volunteer code (V01, V02, ...): "))
            break
        except ValueError:
            print("Use a code such as V01, not a name.")
    glasses = input("Wearing glasses? (yes/no) ").strip().lower().startswith("y")

    voice, tracker, rows = Voice(), CameraTracker(), []
    try:
        while True:
            tell(voice, "Look at the camera with your eyes open.")
            tracker.drain()
            opened = collect(tracker, 4)
            tell(voice, "Now close your eyes until you hear the beep.", 3.5)
            tracker.drain()
            closed = collect(tracker, 3)
            voice.beep()
            try:
                calibration = calibrate(opened, closed)
                break
            except CalibrationError as error:
                print(error)
                if input("Press Enter to try again, or type q to quit: ").strip().lower() == "q":
                    return
        detector = BlinkDetector(calibration)

        def save(event, label):
            rows.append([person, "volunteer", label, *(round(v, 5) for v in event.features())])

        tell(voice, "Part one. Blink normally and read something on the screen for two minutes.", 6)
        tracker.drain()
        natural = []
        collect(tracker, NATURAL_S, lambda s: (e := detector.update(s)) and natural.append(e))
        for event in natural:
            if event.duration < config.REST_S:
                save(event, "natural")
        print(f"  {len(natural)} natural blinks")

        tell(voice, "Part two. At each beep, close your eyes for about one second, then open.", 6)
        done = 0
        for number in range(1, DELIBERATE_COUNT + 1):
            detector.reset()
            tracker.drain()
            events = []
            beep_t = time.monotonic()
            voice.beep()
            collect(tracker, RESPONSE_S + 1.0 + random.uniform(0, 0.8),
                    lambda s: (e := detector.update(s)) and events.append(e))
            event = deliberate_after(events, beep_t)
            if event:
                done += 1
                save(event, "deliberate")
            print(f"  {number}/{DELIBERATE_COUNT}  " + (f"{event.duration:.2f} s" if event else "missed"))
            if number == DELIBERATE_COUNT // 2:
                tell(voice, "Half way. Rest your eyes for ten seconds.", 12)
        tell(voice, "Finished. Thank you.", 2)
    except KeyboardInterrupt:
        print("\nStopped. Nothing was saved.")
        return
    finally:
        tracker.close()

    config.RECORDING_DIR.mkdir(parents=True, exist_ok=True)
    kind = "glasses" if glasses else "noglasses"
    path = config.RECORDING_DIR / f"{person}_{kind}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f"\nSaved {done} deliberate and {len(rows) - done} natural blinks to:\n{path}")
    if done < 25:
        print("Fewer than 25 deliberate blinks were caught. Please record this person again.")


if __name__ == "__main__":
    main()
