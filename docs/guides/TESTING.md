# Testing for the 2nd and 3rd Reviews

Fill these in with your own results. Test with volunteers, never with a real patient who needs help.

## First live webcam check (30 Dec 2026, one team member)

| Action | Done | Counted |
|---|---|---|
| Natural blinks | 10 | 10 |
| Deliberate blinks | 5 | 5 |
| Head turns | 1 | 1 |

EAR was 0.35 with eyes open and 0.05 closed; the threshold was 0.22. This is a small first check, not an accuracy result.

## A. Conditions
For each row the person makes **20 deliberate blinks** when asked, then sits normally for **2 minutes**.

| Condition | Person | Caught out of 20 | False selections in 2 min | Notes |
|---|---|---|---|---|
| Good light | | | | |
| Dim room | | | | |
| Light behind the person | | | | |
| Glasses | | | | |
| Lying down (calibrate lying down) | | | | |
| 50 cm away | | | | |
| 1 m away | | | | |

## B. Whole system

| Test | Expected | Pass? |
|---|---|---|
| Pick "I'm in pain", confirm, "Chest", "Speak" | Alert first, then a sentence about chest pain | |
| "Call nurse" with no second blink | Cancels after 5 s, no alert | |
| Close eyes for 5 s | "Resting", nothing selected | |
| Hold head turned for 1 s | Goes back one step | |
| Patient leaves the camera view | Scanning waits | |
| Internet off, choose "Water" in Tamil | Still speaks | |
| Internet off, "Call nurse" | ESP32 and laptop alarm still work | |
| ESP32 unplugged, "Call nurse" | Telegram and laptop alarm still work | |
| Nobody acknowledges for 60 s | Alert repeats | |

## C. Numbers for the results chapter

| Measure | Where it comes from |
|---|---|
| Accuracy, precision, recall, F1 | `results/model_comparison.csv` |
| Time to make a request | Dashboard, "Typical time to make a request" |
| Nurse response time | Dashboard, "Typical nurse response" |
| False selections per minute | Table A |
| Ease of use, 1 to 5 | Ask each volunteer |

Use "Download as CSV" on the dashboard for your charts. Delete `data/blinktalk.db` before the real test session so practice requests are not mixed in.
