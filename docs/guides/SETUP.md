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
1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey), sign in with a Google account and choose **Create API key**. Copy the key. Do not turn on billing.
2. In File Explorer, double-click `8_gemini_setup.bat` and paste the key (right-click pastes).
3. It tries one sentence in each language. Tamil and Hindi letters may look broken in the black window; they are fine in BlinkTalk.
4. Restart BlinkTalk. AI is used when a sentence has two or more picks; the dashboard's "source" column then shows `gemini`.

On the free tier Google may use what you send to improve its products. Use it with volunteers, not real patients. If the model stops working, run `8_gemini_setup.bat` again; it finds a current one.

**Local AI instead:** install [Ollama](https://ollama.com), run `ollama pull gemma3:1b` (about 0.8 GB), and set `AI_PROVIDER=ollama`. On an 8 GB laptop close other apps first. Its Tamil and Hindi have not been checked.

## 4. Telegram alerts (free)
1. In Telegram, open **@BotFather**, send `/newbot`, and follow the steps. Copy the token.
2. In File Explorer, double-click `7_telegram_setup.bat` and paste the token (right-click pastes).
3. In Telegram, open your new bot and press **START**. For a nurse group, add the bot to the group and send `/start@YourBotName` there instead.
4. Go back to the black window and press Enter. You should get a test message.
5. Restart BlinkTalk.

To change who gets the alerts, run it again.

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
