# Module 2: Intentional blink recognition (Member B)

**In one sentence:** I decide whether a blink was deliberate or natural, so natural blinks never choose anything.

**Files:** `intent.py`, `tools/record_blinks.py`, `tools/extract_natural_blinks.py`, `tools/train_model.py`

## How it works
1. Each blink becomes 6 numbers: duration, lowest eye opening, average eye opening, closing speed, opening speed, head movement. Eye opening is scaled by calibration: 1 = open, 0 = closed.
2. We train Logistic Regression, Random Forest and SVM, and compare them with the simple rule "closed for 0.7 s or more".
3. The app uses the best model. If there is no model, or the rule wins, it uses the rule.

## Data
- **Natural:** Eyeblink8 and Talking Face public videos, plus 2 minutes from each volunteer.
  - Our tracker measured 440 of the 469 blinks marked in those videos (94%).
  - Half of them last under 0.17 s, but 7 of the 440 last 0.7 s or more. That is why a timing rule alone can make mistakes.
- **Deliberate:** our volunteers, about 40 each.

## Terms to know
- **Precision:** of the blinks we called deliberate, how many really were. Low precision = tiles chosen by accident.
- **Recall:** of the real deliberate blinks, how many we caught. Low recall = the patient must repeat.
- **F1:** one score combining both.
- **Confusion matrix:** a table of correct and wrong answers for each class.
- **Leave-one-person-out:** train on everyone except one person, test on that person, and repeat for everyone. It shows how the model does on a new patient.

## Likely questions
- **Why not test on random blinks?** Blinks from one person look alike, so the score would look better than it really is.
- **Isn't duration alone enough?** It is the strongest clue, which is why we show the rule next to the models. Say honestly what your results table shows.
- **Why reject the GitHub "voluntary blink" dataset?** Its labels only split at 40 ms, so nearly every natural blink counted as voluntary. See `docs/adr/0002`.
- **Why score only on volunteers?** The public videos have no deliberate blinks. Counting them would inflate the scores.
- **Limits?** Healthy volunteers, not patients, and a small group.
