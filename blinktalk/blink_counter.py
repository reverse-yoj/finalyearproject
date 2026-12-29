"""First milestone and 1st Review demo: counts blinks live.
Run:  python -m blinktalk.blink_counter        (press Q to quit)"""
import time
from statistics import median

import cv2

from .blink_events import Calibration
from .gestures import Gesture, GestureDetector
from .intent import load_intent
from .tracker import CameraTracker

LOOK_S = 3


def main():
    tracker, detector = CameraTracker(), None
    warmup, started = [], None
    counts = {"natural": 0, "deliberate": 0, "head": 0}
    seen = None
    try:
        while tracker.error is None:
            for s in tracker.drain():
                if detector is None:
                    if s.face_found:
                        started = started or s.t
                        warmup.append(s)
                        if s.t - started >= LOOK_S:
                            open_ear = median(w.ear for w in warmup)
                            detector = GestureDetector(Calibration(
                                open_ear=open_ear, closed_ear=open_ear * 0.4,
                                turn=median(w.turn for w in warmup),
                                roll=median(w.roll for w in warmup)), load_intent())
                    continue
                gesture = detector.update(s)
                if gesture is Gesture.BACK:
                    counts["head"] += 1
                if detector.last_event is not seen:
                    seen = detector.last_event
                    counts["deliberate" if gesture is Gesture.SELECT else "natural"] += 1
                last = s
            if tracker.preview is None:
                time.sleep(0.02)
                continue
            view = cv2.resize(cv2.cvtColor(tracker.preview, cv2.COLOR_RGB2BGR), (960, 720))
            if detector is None:
                lines = ["Look at the camera with eyes open..."]
            else:
                lines = [f"Natural blinks: {counts['natural']}",
                         f"Deliberate blinks: {counts['deliberate']}",
                         f"Head movements: {counts['head']}",
                         f"EAR {last.ear:.2f}   closed below {detector.calibration.threshold:.2f}   {tracker.fps:.0f} fps"
                         if last.face_found else "Face not visible"]
            for i, line in enumerate(lines):
                for colour, thick in (((0, 0, 0), 6), ((255, 255, 255), 2)):
                    cv2.putText(view, line, (20, 45 + 42 * i), cv2.FONT_HERSHEY_SIMPLEX, 1.0, colour, thick)
            cv2.imshow("BlinkTalk blink counter (Q to quit)", view)
            if cv2.waitKey(15) & 0xFF in (ord("q"), ord("Q"), 27):
                break
        if tracker.error:
            print("Camera problem:", tracker.error)
    finally:
        tracker.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
