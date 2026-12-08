#!/usr/bin/env python3
"""v0.3.13: set the app version (Play version code 43).

Run after the last v0.3.12 script, before the other v0.3.13 scripts.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
pubspec = ROOT/'pubspec.yaml'
text = pubspec.read_text()
new = re.sub(r'^version:\s*.*$', 'version: 0.3.13+43', text, flags=re.M)
if new == text and 'version: 0.3.13+43' not in text:
    raise SystemExit('pubspec.yaml: no version line')
pubspec.write_text(new)
print('Applied v0.3.13 version')
