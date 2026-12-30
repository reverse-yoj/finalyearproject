# What the team must do

The software, ESP32 code and guides are written. These jobs need people. Tick them off as you go.

## Now, before 11 January 2027
- [ ] Every member: follow the [setup guide](guides/SETUP.md) on their laptop
- [x] Run `1_blink_counter.bat` and check that it counts your blinks (first milestone, done 30 Dec 2026)
- [ ] Every member: read their [viva notes](viva/) and find each step in the code
- [ ] **A fluent Tamil speaker and a fluent Hindi speaker: check every line in `blinktalk/phrases.json`.** The translations are drafts. Run `setup.bat` again after changes
- [ ] Order the ESP32 parts ([shopping list](guides/ESP32_BUILD.md#1-shopping-list))
- [ ] Run the ESP32 in Wokwi and save a screenshot

## Before the 1st Review, 28 January 2027
- [x] Create the Telegram bot (working 30 Dec 2026)
- [ ] Create the Gemini key for AI sentences (`8_gemini_setup.bat`)
- [ ] Record your 4 members ([recording guide](guides/VOLUNTEER_RECORDING.md)) and run `6_train_model.bat`
- [ ] Put the [diagrams](DIAGRAMS.md) in your slides, plus the budget with real prices
- [ ] Add [blinktalk.app](https://blinktalk.app/) to the literature survey: an existing free tool with the same name. Be ready to explain how yours differs
- [ ] Practise the live demo twice in the review room's lighting

## Before the 2nd Review, 23 February 2027
- [ ] Build and test the ESP32 unit
- [ ] Record more volunteers, up to about 10, and train again
- [ ] Fill in tables A and B in the [testing guide](guides/TESTING.md)
- [ ] Take photos of the assembly for the report

## Before the 3rd Review, 2 April 2027
- [ ] Final volunteer test; export the dashboard CSV
- [ ] Write the report using your own measured results
- [ ] List real expenses from your bills
- [ ] Record a backup demo video in case the hall has poor light or Wi-Fi

## On demo day
1. Turn on the phone hotspot, then connect the laptop and ESP32.
2. Check the ESP32 address (type `s` in the Serial Monitor) against `.env`.
3. Close other apps, plug in the charger, and calibrate again in that room's light.
4. If the ESP32 fails, set `ESP32_URL=http://127.0.0.1:8032` and use `3_fake_esp32.bat`. Say that it is the simulator.
