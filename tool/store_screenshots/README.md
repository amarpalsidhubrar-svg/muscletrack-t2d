# Play Store phone screenshots

`store/phone_screenshots/` holds the 8 phone screenshots for the Play
listing (1080 x 1920 PNG, 9:16, sample data for a fictional user "Alex").

To make them again after the app changes:

1. Run the patch chain on a copy of the repo (the workflow's `apply_*` steps,
   then `tool/write_app_version.py`).
2. The test renderer has no emoji font: download Noto Color Emoji (Google
   Fonts) and, in the copy only, give `MaterialApp`'s `theme` and `darkTheme`
   in `lib/main.dart` a text-theme `fontFamilyFallback: ['NotoColorEmoji']`.
3. Copy `store_shots_test.dart` into the copy's `test/` and run
   `SHOT_DIR=<out> EMOJI_FONT=<NotoColorEmoji.ttf> flutter test test/store_shots_test.dart --update-goldens`.
