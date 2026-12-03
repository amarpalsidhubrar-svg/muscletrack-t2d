#!/usr/bin/env python3
"""v0.3.11: copy a previous workout into a new entry.

- Log Workout (new entries only) gets a "Copy a previous workout" card.
  Picking a session fills in its exercises, sets, weights, reps, body
  parts, duration and MET. The date, check-in scores and notes stay with
  the new entry. Asks before replacing exercises already typed in.
- Workout history gets "Copy to new workout" in each workout's menu.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


screen = 'lib/screens/strength_workout_screen.dart'
patch(screen, '''  final WorkoutSession? existing;

  const StrengthWorkoutScreen({
    super.key,
    required this.store,
    this.existing,
  });''', '''  final WorkoutSession? existing;

  /// Pre-fills a new entry from this earlier workout.
  final WorkoutSession? copyFrom;

  const StrengthWorkoutScreen({
    super.key,
    required this.store,
    this.existing,
    this.copyFrom,
  });''')

patch(screen, '''    _selectedBodyParts = {...?existing?.bodyParts};
  }
''', '''    _selectedBodyParts = {...?existing?.bodyParts};
    final copyFrom = widget.copyFrom;
    if (existing == null && copyFrom != null) _applyCopy(copyFrom);
  }

  /// Fills this new entry from an earlier workout: exercises, sets, body
  /// parts, duration and MET. The date, check-in scores and notes belong to
  /// the new session, so they are left as they are.
  void _applyCopy(WorkoutSession source) {
    final old = _exercises;
    _exercises = _draftExercises(source.sets);
    // The old fields are still on screen until the next frame.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      for (final e in old) {
        e.dispose();
      }
    });
    _selectedBodyParts = {...source.bodyParts};
    _duration.text = source.durationMin.toString();
    if (source.met != null) _met.text = source.met.toString();
  }

  List<WorkoutSession> get _copyCandidates => widget.store.workouts
      .where((w) =>
          w.workoutType.toLowerCase() != 'rest day' &&
          (w.sets.isNotEmpty || w.bodyParts.isNotEmpty))
      .toList()
    ..sort((a, b) => b.date.compareTo(a.date));

  bool get _hasEnteredExercises =>
      _selectedBodyParts.isNotEmpty ||
      _exercises.any((e) =>
          e.name.text.trim().isNotEmpty ||
          e.sets.any((s) => s.reps.text.isNotEmpty || s.weight.text.isNotEmpty));

  String _copySummary(WorkoutSession w) {
    final names = <String>[];
    for (final s in w.sets) {
      if (!names.contains(s.exerciseName)) names.add(s.exerciseName);
    }
    final what = names.isNotEmpty ? names.join(', ') : w.bodyParts.join(', ');
    final sets = w.sets.isEmpty
        ? ''
        : ' • ${w.sets.length} set${w.sets.length == 1 ? '' : 's'}';
    return '$what$sets • ${w.durationMin} min';
  }

  Future<void> _pickWorkoutToCopy() async {
    final candidates = _copyCandidates;
    final picked = await showModalBottomSheet<WorkoutSession>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (sheetContext) => SafeArea(
        child: ConstrainedBox(
          constraints: BoxConstraints(
            maxHeight: MediaQuery.of(sheetContext).size.height * .7,
          ),
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.fromLTRB(8, 0, 8, 16),
            children: [
              const Padding(
                padding: EdgeInsets.fromLTRB(16, 0, 16, 8),
                child: Text(
                  'Copy a previous workout',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900),
                ),
              ),
              for (final w in candidates.take(30))
                ListTile(
                  leading: CircleAvatar(
                    child: Icon(
                      w.sets.isEmpty
                          ? Icons.accessibility_new_rounded
                          : Icons.fitness_center_rounded,
                      size: 18,
                    ),
                  ),
                  title: Text(shortDate(w.date)),
                  subtitle: Text(
                    _copySummary(w),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  onTap: () => Navigator.pop(sheetContext, w),
                ),
            ],
          ),
        ),
      ),
    );
    if (picked == null || !mounted) return;
    if (_hasEnteredExercises) {
      final replace = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Replace exercises?'),
          content: const Text(
            'This replaces the exercises and body parts you have entered with the copied workout.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(dialogContext, true),
              child: const Text('Replace'),
            ),
          ],
        ),
      );
      if (replace != true || !mounted) return;
    }
    setState(() => _applyCopy(picked));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          'Copied the workout from ${shortDate(picked.date)}. Adjust anything that changed.',
        ),
      ),
    );
  }

  Widget _copyCard() {
    final hasWorkouts = _copyCandidates.isNotEmpty;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: ListTile(
        enabled: hasWorkouts,
        leading: const Icon(Icons.content_copy_rounded),
        title: const Text(
          'Copy a previous workout',
          style: TextStyle(fontWeight: FontWeight.w800),
        ),
        subtitle: Text(
          hasWorkouts
              ? 'Start from the exercises, sets and weights of an earlier session.'
              : 'Your logged workouts will appear here to copy.',
        ),
        trailing: const Icon(Icons.chevron_right_rounded),
        onTap: _pickWorkoutToCopy,
      ),
    );
  }
''')

patch(screen, '''      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 32),
        children: [
          Card(''', '''      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 32),
        children: [
          if (!_editing) ...[
            _copyCard(),
            const SizedBox(height: 12),
          ],
          Card(''')

history = 'lib/screens/workout_history_screen.dart'
patch(history, '''                        if (value == 'edit') {
                          await _editWorkout(context, workout);
                        } else if''', '''                        if (value == 'edit') {
                          await _editWorkout(context, workout);
                        } else if (value == 'copy') {
                          await Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => StrengthWorkoutScreen(
                                store: widget.store,
                                copyFrom: workout,
                              ),
                            ),
                          );
                          if (mounted) setState(() {});
                        } else if''')
patch(history, '''                        PopupMenuItem(value: 'edit', child: Text('Edit workout')),
''', '''                        PopupMenuItem(value: 'edit', child: Text('Edit workout')),
                        PopupMenuItem(value: 'copy', child: Text('Copy to new workout')),
''')

(ROOT/'test/copy_workout_test.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/calculations.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/strength_workout_screen.dart';

class _MemoryDb extends AppDatabase {
  final List<WorkoutSession> workouts;
  _MemoryDb(this.workouts);
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'AS');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => List.of(workouts);
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
}

final _previous = WorkoutSession(
  id: 1,
  date: DateTime(2026, 11, 28),
  workoutType: 'Strength',
  durationMin: 52,
  met: 5.0,
  notes: 'Felt strong',
  fatigue: 4,
  bodyParts: const ['Chest'],
  sets: const [
    ExerciseSetRecord(exerciseName: 'Bench press', setNumber: 1, reps: 8, weightKg: 62.5),
    ExerciseSetRecord(exerciseName: 'Bench press', setNumber: 2, reps: 6, weightKg: 65),
  ],
);

Future<void> _open(WidgetTester tester, Widget screen) async {
  // Tall enough that the whole (lazily built) form is on screen.
  tester.view.physicalSize = const Size(1080, 12000);
  tester.view.devicePixelRatio = 2.6;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(MaterialApp(home: screen));
  await tester.pump();
}

Future<AppStore> _store() async {
  final store = AppStore(_MemoryDb([_previous]));
  await store.load();
  return store;
}

void main() {
  testWidgets('copies exercises, sets and weights from a previous workout',
      (tester) async {
    await _open(tester, StrengthWorkoutScreen(store: await tester.runAsync(_store) as AppStore));

    await tester.tap(find.text('Copy a previous workout'));
    await tester.pumpAndSettle();
    await tester.tap(find.text(shortDate(_previous.date)));
    await tester.pumpAndSettle();

    expect(find.text('Bench press'), findsOneWidget);
    expect(find.text('62.5'), findsOneWidget);
    expect(find.text('65'), findsOneWidget);
    expect(find.text('52'), findsOneWidget);
    // Notes stay with the new session.
    expect(find.text('Felt strong'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('asks before replacing exercises already entered', (tester) async {
    await _open(tester, StrengthWorkoutScreen(store: await tester.runAsync(_store) as AppStore));
    await tester.enterText(find.widgetWithText(TextField, 'Exercise').first, 'Squat');
    await tester.pump();

    await tester.tap(find.text('Copy a previous workout'));
    await tester.pumpAndSettle();
    await tester.tap(find.text(shortDate(_previous.date)));
    await tester.pumpAndSettle();
    expect(find.text('Replace exercises?'), findsOneWidget);

    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(find.text('Bench press'), findsNothing);
  });

  testWidgets('opens pre-filled from history and hides copy when editing',
      (tester) async {
    final store = await tester.runAsync(_store) as AppStore;
    await _open(tester, StrengthWorkoutScreen(store: store, copyFrom: _previous));
    expect(find.text('Log Workout'), findsOneWidget);
    expect(find.text('Bench press'), findsOneWidget);

    await _open(tester, StrengthWorkoutScreen(store: store, existing: _previous));
    expect(find.text('Copy a previous workout'), findsNothing);
  });
}
''')

print('Applied v0.3.11 copy previous workout')
