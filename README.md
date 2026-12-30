# BlinkTalk

An AI-assisted eye-blink and head-gesture communication system for speech- and motor-impaired patients. The patient looks at an ordinary webcam, and a deliberate blink of about one second selects phrases. BlinkTalk speaks the sentence in English, Tamil or Hindi and calls the nurse when it is urgent.

> Final-year student prototype. It is **not** a certified medical device and must not be a patient's only way to call for help.

## Start here
1. Double-click `setup.bat` once, with internet. Full steps: [Setup guide](docs/guides/SETUP.md)
2. Open this folder in **File Explorer** (not VS Code, which only shows the text) and double-click one of these:

| File | What it does |
|---|---|
| `1_blink_counter.bat` | Live blink counter (1st Review demo) |
| `2_blinktalk.bat` | The main app |
| `3_fake_esp32.bat` | Pretend ESP32, for testing without hardware |
| `4_dashboard.bat` | Nurse dashboard |
| `5_record_volunteer.bat` | Record a volunteer's blinks |
| `6_train_model.bat` | Train and compare the blink models |
| `7_telegram_setup.bat` | Connect Telegram nurse alerts |
| `8_gemini_setup.bat` | Connect Gemini for AI sentences (optional) |

**What is left for the team: [docs/WHAT_YOU_MUST_DO.md](docs/WHAT_YOU_MUST_DO.md)**

## How it works
```mermaid
flowchart LR
  W[Webcam] --> F[Face Landmarker] --> G[Blinks and head movement]
  G --> I{Deliberate?} -->|yes| B[Phrase board]
  B --> S[Sentence: AI or template] --> V[Voice]
  B -->|urgent| N[Telegram + ESP32 + laptop alarm]
  S --> L[(Request log)]
  N --> L --> D[Nurse dashboard]
```

## Guides
- [Setup](docs/guides/SETUP.md), [ESP32 build](docs/guides/ESP32_BUILD.md), [Volunteer recording](docs/guides/VOLUNTEER_RECORDING.md), [Testing](docs/guides/TESTING.md)
- Viva notes: [Module 1](docs/viva/MODULE_1.md), [Module 2](docs/viva/MODULE_2.md), [Module 3](docs/viva/MODULE_3.md), [Module 4](docs/viva/MODULE_4.md)
- [Diagrams for the reviews](docs/DIAGRAMS.md)

## Privacy
- Video is processed on the laptop and never saved.
- Patients and volunteers are known only by codes such as P01 and V01.
- The internet is used for three things: chosen phrases go to Gemini (if set up), spoken text goes to Google's voice service (unless already saved), and alerts go to Telegram.

## Data credits
`data/public/natural_blinks.csv` holds measurements we made from the Eyeblink8 and Talking Face videos listed at [blinkingmatters.com](https://www.blinkingmatters.com/research) (A. Fogelton and W. Benesova, "Eye blink detection based on motion vectors analysis," *Computer Vision and Image Understanding*, vol. 148, 2016). The videos are not included here.

## Run the tests
```
"%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m pytest -q
```
