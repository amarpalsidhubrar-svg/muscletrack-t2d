#!/usr/bin/env python3
"""v0.3.14: the "More" tab is now "Settings".

- The last tab of the bottom bar is called Settings, with a gear icon.
- Its page is headed Settings (Appearance, daily reminder, then "About
  Muscle UI" with the version and app information).

Run after tool/apply_app_name_v0314.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


patch('lib/screens/app_shell.dart', '''          NavigationDestination(
            icon: Icon(Icons.more_horiz_rounded),
            selectedIcon: Icon(Icons.more_horiz_rounded),
            label: 'More',
          ),''', '''          NavigationDestination(
            icon: Icon(Icons.settings_outlined),
            selectedIcon: Icon(Icons.settings_rounded),
            label: 'Settings',
          ),''')

about = 'lib/screens/about_screen.dart'
patch(about, '''        Text(
          'About Muscle UI',
          style: Theme.of(context)''', '''        Text(
          'Settings',
          style: Theme.of(context)''')
patch(about, '''        const _ReminderCard(),
        const SizedBox(height: 12),
''', '''        const _ReminderCard(),
        const SizedBox(height: 20),
        Padding(
          padding: const EdgeInsets.only(left: 4, bottom: 8),
          child: Text(
            'About Muscle UI',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w900),
          ),
        ),
''')

# Tests that open the tab by name.
patch('test/daily_reminder_test.dart', "testWidgets('More tab shows reminder settings'",
      "testWidgets('Settings tab shows reminder settings'")
patch('test/daily_reminder_test.dart', "await tester.tap(find.text('More').last);",
      "await tester.tap(find.text('Settings').last);")
patch('test/night_mode_test.dart', "for (final tab in ['Calendar', 'Workouts', 'More', 'Home'])",
      "for (final tab in ['Calendar', 'Workouts', 'Settings', 'Home'])")
patch('test/app_version_test.dart', "testWidgets('More shows the exact version'",
      "testWidgets('Settings shows the exact version'")
patch('test/app_version_test.dart', "    expect(find.text('Version 0.3'), findsNothing);\n",
      "    expect(find.text('Version 0.3'), findsNothing);\n"
      "    expect(find.text('Settings'), findsOneWidget);\n"
      "    expect(find.text('About Muscle UI'), findsOneWidget);\n")

(ROOT/'test/settings_tab_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/screens/app_shell.dart';
import 'package:muscletrack_t2d/models.dart';

class _MemoryDb extends AppDatabase {
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'Sam Lee', age: 30, gender: 'Others');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
}

void main() {
  testWidgets('the last tab is Settings, not More', (tester) async {
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: AppShell(store: store)));
    await tester.pump();
    final bar = find.byType(NavigationBar);
    expect(find.descendant(of: bar, matching: find.text('Settings')), findsOneWidget);
    expect(find.descendant(of: bar, matching: find.text('More')), findsNothing);
    expect(find.descendant(of: bar, matching: find.byIcon(Icons.settings_outlined)), findsOneWidget);
  });
}
""")
print('Applied v0.3.14 Settings tab')
