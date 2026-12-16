#!/usr/bin/env python3
"""v0.3.14: a shorter Home page.

- Only one "Log today" card: the second "Today's log" card further down is
  gone (it repeated the Log workout / Rest day buttons).
- "Workout history" and "Most recent workout" are gone from Home. Training
  calendar and Body progress stay; past workouts are on the Workouts tab.

Run after tool/apply_settings_tab_v0314.py.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
HOME = 'lib/screens/home_screen.dart'


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


def remove_top_level(path, header):
    """Removes a top-level class or extension, from its header line to the
    next top-level declaration (or the end of the file)."""
    f = ROOT/path
    text = f.read_text()
    start = text.find(header)
    if start < 0 or text.count(header) != 1:
        raise SystemExit(f'{path}: {header!r} not found once')
    nxt = re.search(r'^(class|extension|enum|mixin|typedef) ', text[start + 1:], re.M)
    end = start + 1 + nxt.start() if nxt else len(text)
    f.write_text(text[:start] + text[end:].lstrip('\n') if nxt else text[:start].rstrip('\n') + '\n')


# The second "Today's log" card.
patch(HOME, '''        const SizedBox(height: 12),
        _TodayCard(
          workouts: todayWorkouts.length,
          minutes: todayWorkouts.fold<int>(0, (s, w) => s + w.durationMin),
          sets: todayWorkouts.fold<int>(0, (s, w) => s + w.sets.length),
          restDay: isRestDay,
          onLog: () => Navigator.push(
            context,
            MaterialPageRoute(builder: (_) => StrengthWorkoutScreen(store: store)),
          ),
          onRest: () async {
            await store.markRestDay(today);
          },
        ),
''', '')

# Workout history and the most recent workout.
patch(HOME, '''        const SizedBox(height: 10),
        _ActionCard(
          icon: Icons.history_rounded,
          title: 'Workout history',
          subtitle: 'View and edit your previous sessions',
          onTap: () => Navigator.push(
            context,
            MaterialPageRoute(builder: (_) => WorkoutHistoryScreen(store: store)),
          ),
        ),
        const SizedBox(height: 12),
        _RecentWorkout(
          workout: latest,
          onTap: latest == null
              ? () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => StrengthWorkoutScreen(store: store)),
                  )
              : () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => StrengthWorkoutScreen(store: store, existing: latest),
                    ),
                  ),
        ),
''', '')
patch(HOME, "    final latest = store.workouts.where((w) => w.workoutType.toLowerCase() != 'rest day').cast<WorkoutSession?>().firstOrNull;\n", '')
patch(HOME, "import 'workout_history_screen.dart';\n", '')

for header in ('class _TodayCard extends', 'class _Metric extends', 'class _RecentWorkout extends',
               'extension _FirstOrNull<T>'):
    remove_top_level(HOME, header)

(ROOT/'test/home_cleanup_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/home_screen.dart';

class _MemoryDb extends AppDatabase {
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'Sam Lee', age: 30, gender: 'Others');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [
        WorkoutSession(
          id: 1,
          date: DateTime.now().subtract(const Duration(days: 1)),
          workoutType: 'Strength',
          durationMin: 45,
          source: 'Manual entry',
          sets: const [],
        ),
      ];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
}

void main() {
  testWidgets('Home has one Log today card, calendar and body progress, no history', (tester) async {
    tester.view.physicalSize = const Size(1200, 9000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: HomeScreen(store: store))));
    await tester.pump();
    expect(find.text('Log today'), findsOneWidget);
    expect(find.text("Today's log"), findsNothing);
    expect(find.text('Training calendar'), findsOneWidget);
    expect(find.text('Body progress'), findsOneWidget);
    expect(find.text('Workout history'), findsNothing);
    expect(find.text('Most recent workout'), findsNothing);
    expect(find.text('No workout logged yet'), findsNothing);
    expect(tester.takeException(), isNull);
  });
}
""")
print('Applied v0.3.14 Home clean-up')
