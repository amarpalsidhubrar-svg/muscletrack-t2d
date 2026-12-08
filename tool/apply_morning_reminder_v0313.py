#!/usr/bin/env python3
"""v0.3.13: the daily reminder comes at 8:00 am.

- The default reminder time moves from 6:00 pm to 8:00 am, when most
  people wake up. Anyone who already chose a time keeps it.
- A morning reminder says "Good morning! Time to move" and invites the
  user to plan a workout or log their activity; an afternoon or evening
  time keeps the "log your workout" wording.
- As before, it is skipped on days the user has already logged, and only
  shows if notifications are allowed.

Run after tool/apply_appearance_v0313.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


svc = 'lib/reminder_service.dart'
patch(svc, '''  static const _title = 'Time to log your workout 💪';
  static const _body = "Keep your streak going. Log today's workout or rest day.";
''', '''  static const _eveningTitle = 'Time to log your workout 💪';
  static const _eveningBody = "Keep your streak going. Log today's workout or rest day.";
  static const _morningTitle = 'Good morning! Time to move 💪';
  static const _morningBody = "Plan today's workout, or log your training and activity in MuscleTrack.";

  /// Morning wording before noon, otherwise the "log your workout" wording.
  static String titleFor(TimeOfDay time) => time.hour < 12 ? _morningTitle : _eveningTitle;
  static String bodyFor(TimeOfDay time) => time.hour < 12 ? _morningBody : _eveningBody;

  String get _title => titleFor(_time);
  String get _body => bodyFor(_time);
''')
patch(svc, '  TimeOfDay _time = const TimeOfDay(hour: 18, minute: 0);\n',
      '  TimeOfDay _time = const TimeOfDay(hour: 8, minute: 0);\n')
patch(svc, '    final minutes = prefs.getInt(_minutesKey) ?? 18 * 60;\n',
      '    final minutes = prefs.getInt(_minutesKey) ?? 8 * 60;\n')

(ROOT/'test/morning_reminder_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/reminder_service.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  test('morning and evening wording', () {
    const eight = TimeOfDay(hour: 8, minute: 0);
    const six = TimeOfDay(hour: 18, minute: 0);
    expect(ReminderService.titleFor(eight), 'Good morning! Time to move 💪');
    expect(ReminderService.bodyFor(eight), contains('log your training and activity'));
    expect(ReminderService.titleFor(six), 'Time to log your workout 💪');
  });

  testWidgets('the reminder defaults to 8:00 am; a chosen time is kept', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await tester.runAsync(ReminderService.instance.load);
    expect(ReminderService.instance.time, const TimeOfDay(hour: 8, minute: 0));

    SharedPreferences.setMockInitialValues({'daily_reminder_minutes': 19 * 60 + 30});
    await tester.runAsync(ReminderService.instance.load);
    expect(ReminderService.instance.time, const TimeOfDay(hour: 19, minute: 30));
  });
}
""")

print('Applied v0.3.13 morning reminder')
