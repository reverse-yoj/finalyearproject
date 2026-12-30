# Setup guide

Do this once on each laptop. You need Windows 10/11, a webcam and internet.

## 1. Install
1. Install **Python 3.12** from [python.org](https://www.python.org/downloads/). Tick **"Add python.exe to PATH"** on the first screen.
2. On the GitHub page choose **Code > Download ZIP** and unzip it (or use `git clone`).
3. Double-click `setup.bat` and wait for "Setup finished". It downloads several hundred MB.

## 2. Check that it works
1. Double-click `1_blink_counter.bat`. Look at the camera for 3 seconds, then blink. The count should go up.
2. Double-click `2_blinktalk.bat` and choose **Practice with keyboard**. SPACE = blink, B = head movement, R = rest.
3. Choose **Start** to use your eyes. Follow the voice: eyes open, then closed until the beep.

## 3. Gemini key (optional, free tier)
Without it, BlinkTalk uses ready-made sentences.
1. Go to [aistudio.google.com](https://aistudio.google.com), sign in, choose **Get API key** and create a key.
2. Open the file `.env` with Notepad and paste it after `GEMINI_API_KEY=`.
3. Restart BlinkTalk. After you pick two tiles and Speak, the dashboard's "source" column shows `gemini`.

On the free tier Google may use what you send to improve its products. Use it with volunteers, not real patients. If the model name stops working, choose a current one from Google's site and change `GEMINI_MODEL`.

**Local AI instead:** install [Ollama](https://ollama.com), run `ollama pull gemma3:1b` (about 0.8 GB), and set `AI_PROVIDER=ollama`. On an 8 GB laptop close other apps first. Its Tamil and Hindi have not been checked.

## 4. Telegram alerts (free)
1. In Telegram, open **@BotFather**, send `/newbot`, and follow the steps. Copy the token.
2. Paste it in `.env` after `TELEGRAM_BOT_TOKEN=`.
3. Make a group for the nurses and add your bot. Send `/start@YourBotName` in the group.
4. In the project folder, click the address bar, type `cmd`, press Enter, and run:
   ```
   "%USERPROFILE%\blinktalk-venv\Scripts\python.exe" -m tools.telegram_setup
   ```
5. Copy the `TELEGRAM_CHAT_ID=...` line into `.env`. Run the command again to get a test message.

## 5. Try a full alert without hardware
1. Start `3_fake_esp32.bat`. Its web page opens by itself. Keep the black window open.
2. Start `2_blinktalk.bat`, choose **Call nurse**, and blink again to confirm.
3. The red light on the page turns on. Press the nurse button there; BlinkTalk shows "Nurse acknowledged".

## If something goes wrong
| Problem | Try this |
|---|---|
| "Webcam not found" | Close Zoom, Teams and Camera. For a USB webcam set `CAMERA_INDEX=1` in `.env` |
| Blinks are missed | More light on the face, camera at eye level, then **Calibrate again** |
| Natural blinks select | **Calibrate again**; check for glare on glasses |
| Fake ESP32 page says "connection refused" | Its black window was closed. Start `3_fake_esp32.bat` again |
| ESP32 shows "not set up" | Check `ESP32_URL` in `.env`, then restart BlinkTalk |
| No Tamil or Hindi sound | Connect to the internet and run `setup.bat` again |
| Changed a phrase | Edit `blinktalk/phrases.json`, then run `setup.bat` again to get its audio |

**Never upload `.env` to GitHub.** It holds your keys. If a key leaks, delete it and create a new one.
