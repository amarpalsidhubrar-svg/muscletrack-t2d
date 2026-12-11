#!/usr/bin/env python3
"""v0.3.14: the app is now called Muscle UI (Play version code 44).

- Every place the app shows its name (Home, the welcome page, About, the
  update message, reminders, notes on charts and forms) now says "Muscle UI";
  About mentions that it was called MuscleTrack.
- Only text changes. The Play package (au.com.muscletrack.t2d), the database
  file and saved settings keep their old internal names, so the update installs
  over the old app and keeps everyone's data.
- The Android launcher label is set by tool/configure_app_name_android.py.

Run after tool/apply_avatar_v0313.py.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
NEW = 'Muscle UI'

pubspec = ROOT/'pubspec.yaml'
text = pubspec.read_text()
new = re.sub(r'^version:\s*.*$', 'version: 0.3.14+44', text, flags=re.M)
if new == text and 'version: 0.3.14+44' not in text:
    raise SystemExit('pubspec.yaml: no version line')
pubspec.write_text(new)

# "MuscleTrack" as a whole word only: class names such as MuscleTrackApp and
# lower-case identifiers (muscletrack_t2d, au.com.muscletrack.t2d) stay.
word = re.compile(r'(?<![A-Za-z0-9_])MuscleTrack(?![A-Za-z0-9_])')
changed = 0
for folder in ('lib', 'test'):
    for f in sorted((ROOT/folder).rglob('*.dart')):
        text = f.read_text()
        new, n = word.subn(NEW, text)
        if n:
            f.write_text(new)
            changed += n
if changed < 15:
    raise SystemExit(f'expected the app name in at least 15 places, found {changed}')


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


patch('lib/screens/about_screen.dart', "'Muscle UI is a general workout log",
      "'Muscle UI (called MuscleTrack before version 0.3.14) is a general workout log")

(ROOT/'test/app_name_test.dart').write_text(r"""import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('the app calls itself Muscle UI', () {
    final old = RegExp(r'(?<![A-Za-z0-9_])MuscleTrack(?![A-Za-z0-9_])');
    final left = <String>[];
    for (final f in Directory('lib').listSync(recursive: true).whereType<File>()) {
      if (!f.path.endsWith('.dart')) continue;
      final lines = f.readAsLinesSync();
      for (var i = 0; i < lines.length; i++) {
        // About keeps one mention of the old name.
        if (old.hasMatch(lines[i]) && !lines[i].contains('called MuscleTrack before')) {
          left.add('${f.path}:${i + 1}');
        }
      }
    }
    expect(left, isEmpty);
    expect(File('lib/main.dart').readAsStringSync(), contains("title: 'Muscle UI'"));
  });
}
""")
print(f'Applied v0.3.14 app name ({changed} places)')
