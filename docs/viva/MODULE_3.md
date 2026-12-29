# Module 3: Communication board and voice (Member C)

**In one sentence:** I let the patient choose phrases with blinks and speak them as a full sentence.

**Files:** `board.py` (scanning), `phrases.json` (phrases), `sentences.py` (AI), `voice.py`, `app.py` (window)

## How it works
1. **Row-column scanning:** rows light up one by one, 1.5 s each. A deliberate blink picks the row; then its tiles light up and another blink picks the tile.
2. The highlight **waits while the eyes are closed**, so a slow blink does not pick the next tile.
3. After up to 3 picks, or "Speak", the picks become a sentence.
4. **Sentence:** Gemini writes it from the phrases. The reply is checked for length and language. If anything fails, a ready-made sentence is used.
5. **Voice:** saved audio first, then Google voice online. Without internet it speaks the ready-made lines.
6. Urgent tiles need a second blink within 5 seconds.

## Why scanning by rows is faster
With 16 tiles, one-by-one scanning can take 16 steps. Row-column takes at most 4 + 4 = 8 steps, which is 12 seconds instead of 24.

## Likely questions
- **What is AI here?** The blink classifier (Module 2) and the language model that writes sentences.
- **Could the AI change the meaning?** It is told to add nothing, but it still could. So Alerts use fixed text, and the chosen tiles stay in the log.
- **What is sent to Google?** Only the chosen phrases and the text to speak. No video, name or patient code.
- **What works with no internet?** Eye tracking, the board, saved phrases in three languages, the laptop alarm, the ESP32 on local Wi-Fi, and the log. Telegram and AI sentences do not.
- **Why Tkinter?** It comes with Python and is light enough for an 8 GB laptop.
