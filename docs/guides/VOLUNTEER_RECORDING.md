# Recording volunteers

About 7 minutes per person. Aim for **10 people**, including your 4 team members and 3 or more who wear glasses.

**Why it matters:** the model learns what a deliberate blink looks like from these recordings. We found no public data to replace them.

## Tell the volunteer
> "We measure how your eyelids and head move. No photo or video is saved, only numbers under a code like V01. You can stop at any time, and we can delete your file if you ask."

Ask your guide whether the college needs a signed consent form. Do not record anyone who has photosensitivity, an eye problem or discomfort with closing their eyes repeatedly.

## Before you start
- Light on the face, not behind it. Camera at eye level, 50-70 cm away.
- Speakers on. Close Zoom and Teams.
- Give each person one code: V01, V02, V03... Keep the list of who is who on paper, not on GitHub.

## Record
1. Double-click `5_record_volunteer.bat`.
2. Answer the questions: agree, code, glasses.
3. **Calibration:** eyes open, then closed until the beep.
4. **Part one, 2 minutes:** they look towards the screen and blink normally. Do not tell them to hold back blinks.
5. **Part two, 40 beeps:** after each beep they close their eyes for about one second and open again. There is a rest half way.
6. It prints how many it caught. Below 25, record that person again and delete the weak file.

Let people blink in their own style. Some will do 0.7 seconds and some 1.5; that variety makes the model better.

## Send the files
- Files appear in `data/recordings`, for example `V03_glasses_20270110_153000.csv`.
- If you used several laptops, copy all the files into `data/recordings` on the main laptop (USB drive or private chat).
- **Do not upload them to GitHub.** Git already ignores that folder.

## Train
Double-click `6_train_model.bat` (it needs at least 3 people). It writes to `results`:
- `model_comparison.csv`: accuracy, precision, recall and F1 for your report
- `confusion_matrices.png`: ready for your slides

The app uses the best model from its next start. If the simple timing rule wins, the app keeps the rule, and that is an honest result to report.
