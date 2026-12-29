# Module 1: Face detection and eye/head tracking (Member A)

**In one sentence:** I turn each webcam picture into a few numbers: how open the eyes are and where the head points.

**Files:** `face_math.py` (formulas), `tracker.py` (webcam), `blink_events.py` (finds blinks), `calibration.py`, `gestures.py`

## How it works
1. OpenCV reads a picture from the webcam.
2. MediaPipe Face Landmarker finds points on the face. We use 6 per eye, the nose and both sides of the face.
3. We calculate the **Eye Aspect Ratio**: `EAR = (|p2-p6| + |p3-p5|) / (2 |p1-p4|)`. It is eye height divided by eye width, so it drops when the eye closes.
4. **Calibration** measures this patient's own open and closed EAR. The threshold is halfway between them.
5. When EAR goes below the threshold and comes back up, that is one blink event.
6. **Head movement** is how far the nose moves from the face centre (turn), or the angle of the face (tilt), compared with calibration. Held for 1 second, it means "go back".

## Worked example
Eye width 10, lid gaps 3 and 3: EAR = (3 + 3) / (2 x 10) = 0.30, open. If the gaps become 1 and 1: 2 / 20 = 0.10, closed.
With open 0.30 and closed 0.10, the threshold is 0.20.

## Likely questions
- **Why EAR and not the lid distance?** Dividing by width means sitting nearer or further changes it very little.
- **Why calibrate?** Eye shapes differ, and glasses and camera angle change EAR.
- **Why "Face Landmarker" when the plan said Face Mesh?** It is the successor. Current MediaPipe no longer includes the old module.
- **What if the patient is lying down?** Head position is compared with their own calibrated position, not with upright.
- **What if the patient sleeps?** Eyes closed for 3 seconds means Rest: scanning pauses.
- **Is video stored?** No. Each picture is replaced by the next; only numbers are used.
- **Limits?** Very low light, strong glare on glasses, or a face turned far away.

## Measured so far
On the public Talking Face video (167 s, one person blinking naturally), the timing rule made **0 false selections** from 55 blinks. Ordinary head movement caused 3 "go back" actions. These are from one video, so your own tests still matter.
