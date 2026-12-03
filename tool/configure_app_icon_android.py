#!/usr/bin/env python3
"""Install the MuscleTrack app icon into the generated Android project.

Run after tool/bootstrap_android.sh. Copies the PNGs rendered by
tool/icon/render_icons_test.dart and adds the adaptive icon (Android 8+):
a blue gradient background with the heart character as the foreground.
"""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT/'android/app/src/main/res'
OVERLAY = ROOT/'tool/icon/res'

if not RES.is_dir():
    raise SystemExit('Run tool/bootstrap_android.sh first: android/ is missing')

for png in OVERLAY.rglob('*.png'):
    target = RES/png.relative_to(OVERLAY)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(png, target)

(RES/'drawable').mkdir(exist_ok=True)
(RES/'drawable/ic_launcher_background.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <gradient
        android:angle="315"
        android:startColor="#FF2E9BFF"
        android:endColor="#FF0A45D1"
        android:type="linear" />
</shape>
''')

(RES/'mipmap-anydpi-v26').mkdir(exist_ok=True)
(RES/'mipmap-anydpi-v26/ic_launcher.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
''')

print('Installed MuscleTrack heart app icon')
