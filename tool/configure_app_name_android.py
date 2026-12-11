#!/usr/bin/env python3
"""v0.3.14: show "Muscle UI" under the launcher icon and in Android settings.

Run after tool/bootstrap_android.sh (and the preview configuration). The
application ID stays au.com.muscletrack.t2d, so it updates the existing app.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
manifest = ROOT/'android/app/src/main/AndroidManifest.xml'
text = manifest.read_text()
app = re.search(r'<application\b[^>]*>', text)
if not app:
    raise SystemExit('AndroidManifest.xml: no <application> element')
tag, n = re.subn(r'android:label="[^"]*"', 'android:label="Muscle UI"', app.group(0))
if n != 1:
    raise SystemExit(f'AndroidManifest.xml: expected one application label, found {n}')
manifest.write_text(text[:app.start()] + tag + text[app.end():])
print('Android app label set to Muscle UI')
