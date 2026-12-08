#!/usr/bin/env python3
"""Android setup for the v0.3.13 Health news section.

- INTERNET permission, to download the weekly news file.
- A <queries> entry so "Read the paper" can open https links in a browser
  on Android 11 and later.

Run after tool/bootstrap_android.sh, which regenerates android/ each build.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest = ROOT/'android/app/src/main/AndroidManifest.xml'

text = manifest.read_text()
if 'android.permission.INTERNET' not in text:
    if text.count('    <application') != 1:
        raise SystemExit(f'{manifest}: expected one <application>')
    text = text.replace('    <application', '''    <uses-permission android:name="android.permission.INTERNET"/>
    <queries>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="https" />
        </intent>
    </queries>
    <application''')
    manifest.write_text(text)
print('Configured news (internet access)')
