# The public "voluntary blink" dataset is not used

A public GitHub dataset (kroumpas/blink-detection-dataset-model) offers 1,871 blinks labelled voluntary or involuntary. We rejected it: its labels only split duration at 40 ms, so ordinary natural blinks of 100-400 ms count as voluntary. A model trained on it would select tiles on natural blinks.

Natural blinks come from Eyeblink8 and Talking Face plus our volunteers. Deliberate blinks come only from our volunteers, because we found no public webcam dataset of them.
