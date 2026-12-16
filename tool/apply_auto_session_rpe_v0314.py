#!/usr/bin/env python3
"""v0.3.14: the session RPE is worked out automatically.

- The Post-workout section no longer asks you to pick a session RPE from a
  list of 1-10. It shows the session RPE worked out from your sets: the
  average RPE of the sets you rated, rounded to a whole number, with how many
  sets it is based on. Sets without an RPE are left out.
- It updates as you rate sets, and is saved with the workout.
- No rated sets: no session RPE. A workout saved before v0.3.14 with a
  session RPE picked by hand keeps it until its sets are rated.

Run after tool/apply_home_cleanup_v0314.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCREEN = 'lib/screens/strength_workout_screen.dart'


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


(ROOT/'lib/session_rpe.dart').write_text(r'''import 'models.dart';

/// The overall RPE of a workout, worked out from the RPE of its sets.
class SessionRpe {
  /// Average RPE of the rated sets (1-10).
  final double average;

  /// How many sets have an RPE, out of [totalSets].
  final int ratedSets;
  final int totalSets;

  const SessionRpe(this.average, this.ratedSets, this.totalSets);

  /// The session RPE that is shown and saved: the average, rounded.
  int get value => average.round().clamp(1, 10);

  /// Null when no set has an RPE.
  static SessionRpe? fromSets(Iterable<ExerciseSetRecord> sets) {
    var sum = 0, rated = 0, total = 0;
    for (final s in sets) {
      total++;
      final rpe = s.rpe;
      if (rpe != null) {
        sum += rpe;
        rated++;
      }
    }
    if (rated == 0) return null;
    return SessionRpe(sum / rated, rated, total);
  }
}
''')

patch(SCREEN, "import '../widgets/set_rpe.dart';\n",
      "import '../session_rpe.dart';\nimport '../widgets/set_rpe.dart';\n")

# State: no hand-picked value any more; keep what an older workout saved.
patch(SCREEN, '  int? _sessionRpe;\n', '')
patch(SCREEN, '    _sessionRpe = existing?.sessionRpe;\n', '')
patch(SCREEN, '      sessionRpe: _sessionRpe,\n',
      '      sessionRpe: SessionRpe.fromSets(sets)?.value ?? widget.existing?.sessionRpe,\n')

# The explanation behind the (i).
patch(SCREEN, """        content: const Text(
          'Rate of Perceived Exertion (RPE) is a measure of the overall '
          'intensity of an entire workout. Recording it can help you track '
          'workout effort and fatigue over time.',
        ),""", """        content: const Text(
          'Session RPE (Rate of Perceived Exertion) is how hard the whole '
          'workout was, from 1 (very light) to 10 (max effort).\\n\\n'
          'It is worked out for you: the average RPE of the sets you rated, '
          'rounded to a whole number. Sets without an RPE are left out, so '
          'rate more sets for a truer figure.',
        ),""")

patch(SCREEN, """            titleTrailing: IconButton(
              tooltip: 'What is RPE?',
              onPressed: _showRpeInfo,
              icon: const Icon(Icons.info_outline),
            ),
            subtitle:
                'Session RPE — how hard was the entire workout overall?',""", """            titleTrailing: IconButton(
              tooltip: 'How is session RPE worked out?',
              onPressed: _showRpeInfo,
              icon: const Icon(Icons.info_outline),
            ),
            subtitle: 'Session RPE — worked out from the RPE of your sets',""")

# Replace the 1-10 list with the worked-out value.
f = ROOT/SCREEN
text = f.read_text()
start_marker = """                ...List.generate(10, (i) {
                  final value = i + 1;
                  final selected = _sessionRpe == value;"""
end_marker = """                const SizedBox(height: 10),
                TextField(
                  controller: _notes,"""
start = text.find(start_marker)
end = text.find(end_marker, start)
if start < 0 or end < 0 or text.count(start_marker) != 1:
    raise SystemExit(f'{SCREEN}: session RPE list not found')
text = text[:start] + """                _SessionRpeSummary(
                  auto: SessionRpe.fromSets(sets),
                  saved: widget.existing?.sessionRpe,
                  label: _rpeLabel,
                ),
""" + text[end:]
text = text.rstrip('\n') + r"""

/// The session RPE worked out from the sets (read only).
class _SessionRpeSummary extends StatelessWidget {
  final SessionRpe? auto;

  /// A session RPE picked by hand before v0.3.14, shown while no set is rated.
  final int? saved;
  final String Function(int) label;

  const _SessionRpeSummary({required this.auto, required this.saved, required this.label});

  @override
  Widget build(BuildContext context) {
    final auto = this.auto;
    final value = auto?.value ?? saved;
    final scheme = Theme.of(context).colorScheme;
    final badge = value == null ? scheme.surfaceContainerHighest : rpeColor(value);
    final onBadge = value == null
        ? scheme.onSurfaceVariant
        : ThemeData.estimateBrightnessForColor(badge) == Brightness.dark
            ? Colors.white
            : Colors.black87;
    final String detail;
    if (auto != null) {
      final sets = auto.ratedSets == 1 ? '1 rated set' : '${auto.ratedSets} rated sets';
      final unrated = auto.totalSets - auto.ratedSets;
      detail = 'Average of $sets (${auto.average.toStringAsFixed(1)})'
          '${unrated > 0 ? '. $unrated set${unrated == 1 ? '' : 's'} not rated.' : ''}';
    } else if (value != null) {
      detail = 'Picked before session RPE was automatic. Rate your sets to work it out.';
    } else {
      detail = 'Rate your sets with the RPE box beside each set and the session RPE '
          'is worked out here.';
    }
    return Semantics(
      container: true,
      label: value == null ? 'No session RPE yet' : 'Session RPE $value, ${label(value)}',
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: context.tone(0xFFE6F5EF),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(
          children: [
            Container(
              width: 52,
              height: 52,
              decoration: BoxDecoration(color: badge, shape: BoxShape.circle),
              alignment: Alignment.center,
              child: Text(
                value?.toString() ?? '–',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: onBadge),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: ExcludeSemantics(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      value == null ? 'No session RPE yet' : 'Session RPE $value · ${label(value)}',
                      style: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 3),
                    Text(detail, style: TextStyle(fontSize: 12, color: scheme.onSurfaceVariant)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
"""
f.write_text(text)

(ROOT/'test/session_rpe_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/strength_workout_screen.dart';
import 'package:muscletrack_t2d/session_rpe.dart';

class _MemoryDb extends AppDatabase {
  final workouts = <WorkoutSession>[];
  _MemoryDb([List<WorkoutSession> start = const []]) {
    workouts.addAll(start);
  }
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'AS');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => List.of(workouts);
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
  @override
  Future<int> addWorkout(WorkoutSession session) async {
    workouts.add(session);
    return workouts.length;
  }

  @override
  Future<void> updateWorkout(WorkoutSession session) async {
    workouts
      ..removeWhere((w) => w.id == session.id)
      ..add(session);
  }
}

ExerciseSetRecord _set(int n, int? rpe) =>
    ExerciseSetRecord(exerciseName: 'Bench press', setNumber: n, reps: 8, weightKg: 60, rpe: rpe);

WorkoutSession _workout(List<ExerciseSetRecord> sets, {int? sessionRpe}) => WorkoutSession(
      id: 3,
      date: DateTime(2026, 12, 1),
      workoutType: 'Strength',
      durationMin: 40,
      sessionRpe: sessionRpe,
      sets: sets,
    );

Future<void> _open(WidgetTester tester, Widget screen) async {
  tester.view.physicalSize = const Size(1080, 12000);
  tester.view.devicePixelRatio = 2.6;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(const MaterialApp(home: Scaffold(body: Text('Home'))));
  tester.state<NavigatorState>(find.byType(Navigator))
      .push(MaterialPageRoute<void>(builder: (_) => screen));
  await tester.pumpAndSettle();
}

Future<void> _saveChanges(WidgetTester tester) async {
  await tester.ensureVisible(find.text('Save Changes'));
  await tester.tap(find.text('Save Changes'));
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
  await tester.pumpAndSettle();
}

void main() {
  test('session RPE is the rounded average of the rated sets', () {
    expect(SessionRpe.fromSets(const []), isNull);
    expect(SessionRpe.fromSets([_set(1, null), _set(2, null)]), isNull);
    final rpe = SessionRpe.fromSets([_set(1, 7), _set(2, 8), _set(3, 9), _set(4, null)])!;
    expect(rpe.average, 8);
    expect(rpe.value, 8);
    expect(rpe.ratedSets, 3);
    expect(rpe.totalSets, 4);
    expect(SessionRpe.fromSets([_set(1, 7), _set(2, 8)])!.value, 8); // 7.5 rounds up
    expect(SessionRpe.fromSets([_set(1, 6), _set(2, 6), _set(3, 7)])!.value, 6); // 6.3
    expect(SessionRpe.fromSets([_set(1, 10)])!.value, 10);
  });

  testWidgets('no 1-10 list to pick from; it asks you to rate sets', (tester) async {
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store));
    expect(find.text('Post-workout'), findsOneWidget);
    expect(find.byType(Radio<int>), findsNothing);
    expect(find.text('Max effort activity'), findsNothing);
    expect(find.text('No session RPE yet'), findsOneWidget);
    expect(find.textContaining('Rate your sets with the RPE box'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('worked out from rated sets and saved with the workout', (tester) async {
    final db = _MemoryDb([_workout([_set(1, 7), _set(2, 8), _set(3, 9), _set(4, null)])]);
    final store = AppStore(db);
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store, existing: store.workouts.single));
    expect(find.text('Session RPE 8 · Vigorous activity'), findsOneWidget);
    expect(find.text('Average of 3 rated sets (8.0). 1 set not rated.'), findsOneWidget);
    await _saveChanges(tester);
    expect(db.workouts.single.sessionRpe, 8);
  });

  testWidgets('an older hand-picked session RPE is kept until sets are rated', (tester) async {
    final db = _MemoryDb([_workout([_set(1, null)], sessionRpe: 6)]);
    final store = AppStore(db);
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store, existing: store.workouts.single));
    expect(find.text('Session RPE 6 · Moderate activity'), findsOneWidget);
    expect(find.textContaining('Picked before session RPE was automatic'), findsOneWidget);
    await _saveChanges(tester);
    expect(db.workouts.single.sessionRpe, 6);
  });

  testWidgets('the (i) explains how it is worked out', (tester) async {
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store));
    await tester.tap(find.byTooltip('How is session RPE worked out?'));
    await tester.pumpAndSettle();
    expect(find.textContaining('the average RPE of the sets you rated'), findsOneWidget);
    await tester.tap(find.text('Got it'));
    await tester.pumpAndSettle();
  });
}
""")
print('Applied v0.3.14 automatic session RPE')
