#!/usr/bin/env python3
"""v0.3.12: RPE for each set.

- Every set row in a logged exercise gets an RPE box next to Weight and
  Reps. Tapping it opens a bar the user slides up or down to rate the set
  from 1 to 10 (10 = no reps left, 9 = 1 rep left ... 1 = 9 reps left).
- An (i) next to the RPE column heading explains RPE (Rate of Perceived
  Exertion) and the scale.
- RPE is stored per set (database v5 adds exercise_sets.rpe). Editing a
  workout keeps it; copying a previous workout leaves it blank, since it
  describes how that day's sets felt.

Run after tool/apply_exercise_catalog_v0312.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


# --- Model ---------------------------------------------------------------------------
models = 'lib/models.dart'
patch(models, '''  final double weightKg;

  const ExerciseSetRecord({''', '''  final double weightKg;

  /// Rate of Perceived Exertion for the set, 1-10 (10 = no reps left);
  /// null when not rated.
  final int? rpe;

  const ExerciseSetRecord({''')
patch(models, '''    required this.weightKg,
  });

  Map<String, Object?> toMap(int parentWorkoutId) => {''', '''    required this.weightKg,
    this.rpe,
  });

  Map<String, Object?> toMap(int parentWorkoutId) => {''')
patch(models, "        'weight_kg': weightKg,\n      };\n",
      "        'weight_kg': weightKg,\n        'rpe': rpe,\n      };\n")
patch(models, "        weightKg: (map['weight_kg'] as num).toDouble(),\n      );\n",
      "        weightKg: (map['weight_kg'] as num).toDouble(),\n        rpe: (map['rpe'] as num?)?.toInt(),\n      );\n")

# --- Database v5 -----------------------------------------------------------------------
db = 'lib/app_database.dart'
patch(db, '      version: 4,\n', '      version: 5,\n')
patch(db, '''            weight_kg REAL NOT NULL,
            FOREIGN KEY(workout_id) REFERENCES workouts(id) ON DELETE CASCADE''', '''            weight_kg REAL NOT NULL,
            rpe INTEGER,
            FOREIGN KEY(workout_id) REFERENCES workouts(id) ON DELETE CASCADE''')
patch(db, '''          await db.execute('ALTER TABLE profile ADD COLUMN gender TEXT');
        }
''', '''          await db.execute('ALTER TABLE profile ADD COLUMN gender TEXT');
        }
        if (oldVersion < 5) {
          await db.execute('ALTER TABLE exercise_sets ADD COLUMN rpe INTEGER');
        }
''')

# --- RPE widgets -------------------------------------------------------------------------
(ROOT/'lib/widgets/set_rpe.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// "No reps left" for 10, "1 rep left" for 9 ... "9 reps left" for 1.
String rpeRepsLeft(int rpe) {
  final left = 10 - rpe;
  if (left == 0) return 'No reps left';
  return left == 1 ? '1 rep left' : '$left reps left';
}

/// Green for easy sets through yellow and orange to red at RPE 10.
Color rpeColor(int rpe) {
  const stops = <int, Color>{
    1: Color(0xFF2BB673),
    5: Color(0xFFE8C63A),
    8: Color(0xFFFF9F1C),
    10: Color(0xFFFF3B4E),
  };
  final keys = stops.keys.toList();
  for (var i = 0; i < keys.length - 1; i++) {
    final a = keys[i], b = keys[i + 1];
    if (rpe <= b) {
      return Color.lerp(stops[a], stops[b], (rpe - a) / (b - a))!;
    }
  }
  return stops[10]!;
}

/// Explains RPE and the 1-10 scale.
Future<void> showSetRpeInfo(BuildContext context) => showDialog<void>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Row(
          children: [
            Icon(Icons.info_outline),
            SizedBox(width: 8),
            Expanded(child: Text('What is RPE?')),
          ],
        ),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'RPE stands for Rate of Perceived Exertion. It is a scale from '
                '1 to 10 for how difficult a set was, based on how many more '
                'reps you could have done.',
              ),
              const SizedBox(height: 12),
              for (var rpe = 10; rpe >= 1; rpe--)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 2),
                  child: Row(
                    children: [
                      Container(
                        width: 10,
                        height: 10,
                        decoration: BoxDecoration(color: rpeColor(rpe), shape: BoxShape.circle),
                      ),
                      const SizedBox(width: 8),
                      SizedBox(
                        width: 64,
                        child: Text('RPE $rpe', style: const TextStyle(fontWeight: FontWeight.w800)),
                      ),
                      Expanded(child: Text(rpeRepsLeft(rpe))),
                    ],
                  ),
                ),
              const SizedBox(height: 12),
              const Text(
                'Tap the RPE box next to a set, then slide the bar up or down to rate it.',
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Got it'),
          ),
        ],
      ),
    );

/// The RPE box in a set row: the rating over a fill that rises with it.
class RpeCell extends StatelessWidget {
  final int? value;
  final VoidCallback onTap;
  final double height;

  const RpeCell({super.key, required this.value, required this.onTap, this.height = 48});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final rpe = value;
    final color = rpe == null ? scheme.outline : rpeColor(rpe);
    return Semantics(
      button: true,
      label: 'Set RPE',
      value: rpe == null ? 'Not rated' : '$rpe, ${rpeRepsLeft(rpe)}',
      excludeSemantics: true,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(12),
          child: Container(
            height: height,
            clipBehavior: Clip.antiAlias,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: rpe == null ? scheme.outline : color, width: rpe == null ? 1 : 1.6),
            ),
            child: Stack(
              fit: StackFit.expand,
              children: [
                if (rpe != null)
                  Align(
                    alignment: Alignment.bottomCenter,
                    child: FractionallySizedBox(
                      heightFactor: rpe / 10,
                      widthFactor: 1,
                      child: ColoredBox(color: color.withValues(alpha: .28)),
                    ),
                  ),
                Center(
                  child: rpe == null
                      ? Icon(Icons.unfold_more_rounded, size: 20, color: scheme.onSurfaceVariant)
                      : Text(
                          '$rpe',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                            color: Theme.of(context).brightness == Brightness.dark
                                ? Colors.white
                                : Color.lerp(color, Colors.black, .35),
                          ),
                        ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Opens the RPE bar for one set. [onChanged] is called as the bar moves
/// (null when cleared).
Future<void> showSetRpePicker(
  BuildContext context, {
  required String title,
  required int? value,
  required ValueChanged<int?> onChanged,
}) =>
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      enableDrag: false,
      showDragHandle: true,
      useSafeArea: true,
      builder: (_) => _RpeSheet(title: title, initial: value, onChanged: onChanged),
    );

class _RpeSheet extends StatefulWidget {
  final String title;
  final int? initial;
  final ValueChanged<int?> onChanged;

  const _RpeSheet({required this.title, required this.initial, required this.onChanged});

  @override
  State<_RpeSheet> createState() => _RpeSheetState();
}

class _RpeSheetState extends State<_RpeSheet> {
  late int? _value = widget.initial;

  void _set(int? value) {
    if (value == _value) return;
    HapticFeedback.selectionClick();
    setState(() => _value = value);
    widget.onChanged(value);
  }

  @override
  Widget build(BuildContext context) {
    final value = _value;
    final muted = TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant);
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 0, 20, 16),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  widget.title,
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w900),
                ),
              ),
              IconButton(
                tooltip: 'What does RPE mean?',
                onPressed: () => showSetRpeInfo(context),
                icon: const Icon(Icons.info_outline),
              ),
            ],
          ),
          Text('Slide the bar up or down: how many more reps could you have done?', style: muted),
          const SizedBox(height: 12),
          Row(
            children: [
              SizedBox(
                width: 64,
                child: Text(
                  value == null ? '–' : '$value',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 44,
                    height: 1.1,
                    fontWeight: FontWeight.w900,
                    color: value == null ? muted.color : rpeColor(value),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  value == null ? 'Not rated yet' : 'RPE $value · ${rpeRepsLeft(value)}',
                  style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          RpeScale(value: value, onChanged: _set),
          const SizedBox(height: 12),
          Row(
            children: [
              TextButton(
                onPressed: value == null
                    ? null
                    : () {
                        _set(null);
                        Navigator.pop(context);
                      },
                child: const Text('Clear'),
              ),
              const Spacer(),
              FilledButton(
                onPressed: () => Navigator.pop(context),
                child: const Text('Done'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// A vertical bar from RPE 1 (bottom) to 10 (top) with the reps left
/// beside each level. Touching or sliding anywhere on it sets the RPE.
class RpeScale extends StatelessWidget {
  static const rowHeight = 32.0;

  final int? value;
  final ValueChanged<int> onChanged;

  const RpeScale({super.key, required this.value, required this.onChanged});

  void _at(double dy) => onChanged((10 - (dy / rowHeight).floor()).clamp(1, 10));

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final current = value;
    final up = current == null ? 1 : (current < 10 ? current + 1 : null);
    final down = current != null && current > 1 ? current - 1 : null;
    return Semantics(
      slider: true,
      label: 'Set RPE',
      value: current == null ? 'Not rated' : '$current, ${rpeRepsLeft(current)}',
      increasedValue: up == null ? null : '$up, ${rpeRepsLeft(up)}',
      decreasedValue: down == null ? null : '$down, ${rpeRepsLeft(down)}',
      onIncrease: up == null ? null : () => onChanged(up),
      onDecrease: down == null ? null : () => onChanged(down),
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTapDown: (d) => _at(d.localPosition.dy),
        onVerticalDragStart: (d) => _at(d.localPosition.dy),
        onVerticalDragUpdate: (d) => _at(d.localPosition.dy),
        child: ExcludeSemantics(
          child: Column(
            children: [
              for (var rpe = 10; rpe >= 1; rpe--)
                SizedBox(
                  height: rowHeight,
                  child: Row(
                    children: [
                      Container(
                        width: 64,
                        margin: const EdgeInsets.symmetric(vertical: 1),
                        decoration: BoxDecoration(
                          color: current != null && rpe <= current
                              ? rpeColor(rpe)
                              : scheme.onSurface.withValues(alpha: .1),
                          borderRadius: BorderRadius.vertical(
                            top: Radius.circular(rpe == 10 ? 14 : 3),
                            bottom: Radius.circular(rpe == 1 ? 14 : 3),
                          ),
                        ),
                        alignment: Alignment.center,
                        child: rpe == current
                            ? const Icon(Icons.drag_handle_rounded, color: Colors.white, size: 20)
                            : null,
                      ),
                      const SizedBox(width: 14),
                      SizedBox(
                        width: 28,
                        child: Text(
                          '$rpe',
                          style: TextStyle(
                            fontWeight: rpe == current ? FontWeight.w900 : FontWeight.w600,
                            fontSize: rpe == current ? 17 : 14,
                          ),
                        ),
                      ),
                      Expanded(
                        child: Text(
                          rpeRepsLeft(rpe),
                          style: TextStyle(
                            fontWeight: rpe == current ? FontWeight.w900 : FontWeight.w400,
                            color: rpe == current ? null : scheme.onSurfaceVariant,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
''')

# --- Workout logging --------------------------------------------------------------------
screen = 'lib/screens/strength_workout_screen.dart'
patch(screen, "import '../widgets/exercise_picker.dart';\n",
      "import '../widgets/exercise_picker.dart';\nimport '../widgets/set_rpe.dart';\n")
patch(screen, '''  final TextEditingController weight;

  _DraftSet({int? repsValue, double? weightValue})''', '''  final TextEditingController weight;

  /// How hard the set felt, 1-10; null when not rated.
  int? rpe;

  _DraftSet({int? repsValue, double? weightValue, this.rpe})''')
patch(screen, '  List<_DraftExercise> _draftExercises(List<ExerciseSetRecord> sets) {\n',
      '''  /// Draft exercises from saved sets. A copied workout starts without RPE:
  /// it rates how those sets felt on the day.
  List<_DraftExercise> _draftExercises(List<ExerciseSetRecord> sets,
      {bool keepRpe = true}) {
''')
patch(screen, '''                _DraftSet(repsValue: s.reps, weightValue: s.weightKg))''',
      '''                _DraftSet(
                    repsValue: s.reps,
                    weightValue: s.weightKg,
                    rpe: keepRpe ? s.rpe : null))''')
patch(screen, '    _exercises = _draftExercises(source.sets);\n',
      '    _exercises = _draftExercises(source.sets, keepRpe: false);\n')
patch(screen, '          e.sets.any((s) => s.reps.text.isNotEmpty || s.weight.text.isNotEmpty));',
      '          e.sets.any((s) =>\n              s.reps.text.isNotEmpty || s.weight.text.isNotEmpty || s.rpe != null));')
patch(screen, '              weightKg: kg,\n', '              weightKg: kg,\n              rpe: exercise.sets[i].rpe,\n')

# Column heading: RPE with its (i).
patch(screen, '''                      'Reps',
                      textAlign: TextAlign.center,
                      style:
                          Theme.of(context).textTheme.labelSmall?.copyWith(
                                fontWeight: FontWeight.w700,
                              ),
                    ),
                  ),
                  const SizedBox(width: 42),
''', '''                      'Reps',
                      textAlign: TextAlign.center,
                      style:
                          Theme.of(context).textTheme.labelSmall?.copyWith(
                                fontWeight: FontWeight.w700,
                              ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  SizedBox(
                    width: _rpeWidth,
                    child: Text(
                      'RPE',
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                    ),
                  ),
                  // The (i) sits above the remove-set buttons, beside "RPE".
                  SizedBox(
                    width: 42,
                    height: 32,
                    child: IconButton(
                      tooltip: 'What does RPE mean?',
                      onPressed: () => showSetRpeInfo(context),
                      padding: EdgeInsets.zero,
                      iconSize: 19,
                      color: Theme.of(context).colorScheme.primary,
                      icon: const Icon(Icons.info_outline),
                    ),
                  ),
''')

# Each set row: the RPE box between Reps and the remove button.
patch(screen, '''                          decoration:
                              const InputDecoration(hintText: 'Reps'),
                        ),
                      ),
                      SizedBox(
                        width: 42,''', '''                          decoration:
                              const InputDecoration(hintText: 'Reps'),
                        ),
                      ),
                      const SizedBox(width: 8),
                      SizedBox(
                        width: _rpeWidth,
                        child: RpeCell(
                          value: set.rpe,
                          height: 56,
                          onTap: () => _rateSet(exercise, setIndex),
                        ),
                      ),
                      SizedBox(
                        width: 42,''')
patch(screen, '''  Future<void> _chooseExercise(_DraftExercise exercise) async {''', '''  static const _rpeWidth = 60.0;

  Future<void> _rateSet(_DraftExercise exercise, int setIndex) async {
    FocusScope.of(context).unfocus();
    final set = exercise.sets[setIndex];
    final name = exercise.name.text.trim();
    await showSetRpePicker(
      context,
      title: '${name.isEmpty ? 'Set' : name} · set ${setIndex + 1}',
      value: set.rpe,
      onChanged: (value) {
        if (mounted) setState(() => set.rpe = value);
      },
    );
  }

  Future<void> _chooseExercise(_DraftExercise exercise) async {''')

# --- Tests ------------------------------------------------------------------------------
(ROOT/'test/set_rpe_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/strength_workout_screen.dart';
import 'package:muscletrack_t2d/widgets/set_rpe.dart';

class _MemoryDb extends AppDatabase {
  final workouts = <WorkoutSession>[];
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
}

final _rated = WorkoutSession(
  id: 7,
  date: DateTime(2026, 12, 1),
  workoutType: 'Strength',
  durationMin: 40,
  sets: const [
    ExerciseSetRecord(exerciseName: 'Bench press', setNumber: 1, reps: 8, weightKg: 60, rpe: 9),
  ],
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

void main() {
  test('reps left for each RPE', () {
    expect(rpeRepsLeft(10), 'No reps left');
    expect(rpeRepsLeft(9), '1 rep left');
    expect(rpeRepsLeft(8), '2 reps left');
    expect(rpeRepsLeft(1), '9 reps left');
  });

  test('set RPE is saved and read back', () {
    const set = ExerciseSetRecord(exerciseName: 'Squat', setNumber: 1, reps: 5, weightKg: 100, rpe: 8);
    final map = set.toMap(3);
    expect(map['rpe'], 8);
    expect(ExerciseSetRecord.fromMap({...map, 'id': 1}).rpe, 8);
    expect(ExerciseSetRecord.fromMap({...map, 'rpe': null}).rpe, isNull);
  });

  testWidgets('the (i) explains RPE', (tester) async {
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store));
    await tester.tap(find.byTooltip('What does RPE mean?').first);
    await tester.pumpAndSettle();
    expect(find.text('What is RPE?'), findsOneWidget);
    expect(find.textContaining('Rate of Perceived Exertion'), findsOneWidget);
    expect(find.text('No reps left'), findsOneWidget);
    expect(find.text('9 reps left'), findsOneWidget);
    await tester.tap(find.text('Got it'));
    await tester.pumpAndSettle();
    expect(find.text('What is RPE?'), findsNothing);
  });

  testWidgets('sliding the bar rates a set and the rating is saved', (tester) async {
    final db = _MemoryDb();
    final store = AppStore(db);
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store));

    await tester.tap(find.widgetWithText(TextField, 'Exercise'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, 'Search exercises'), 'bench press');
    await tester.pump();
    await tester.tap(find.text('Bench press'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, 'Reps').first, '8');
    await tester.pump();

    expect(find.byType(RpeCell), findsNWidgets(3)); // one per set
    await tester.tap(find.byType(RpeCell).first);
    await tester.pumpAndSettle();
    expect(find.text('Not rated yet'), findsOneWidget);

    // Touch RPE 5, then slide up three levels to RPE 8.
    final bar = tester.getRect(find.byType(RpeScale));
    const row = RpeScale.rowHeight;
    final start = Offset(bar.left + 30, bar.top + row * (10 - 5) + row / 2);
    final gesture = await tester.startGesture(start);
    await tester.pump(const Duration(milliseconds: 150));
    expect(find.text('RPE 5 · 5 reps left'), findsOneWidget);
    for (var i = 1; i <= 6; i++) {
      await gesture.moveBy(const Offset(0, -row / 2));
      await tester.pump(const Duration(milliseconds: 16));
    }
    await gesture.up();
    await tester.pump();
    expect(find.text('RPE 8 · 2 reps left'), findsOneWidget);

    await tester.tap(find.text('Done'));
    await tester.pumpAndSettle();
    expect(find.descendant(of: find.byType(RpeCell).first, matching: find.text('8')), findsOneWidget);

    await tester.ensureVisible(find.text('Save Workout'));
    await tester.tap(find.text('Save Workout'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
    await tester.pumpAndSettle();
    expect(db.workouts.single.sets.single.rpe, 8);
    expect(tester.takeException(), isNull);
  });

  testWidgets('editing a workout keeps its set RPE', (tester) async {
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store, existing: _rated));
    expect(find.descendant(of: find.byType(RpeCell).first, matching: find.text('9')), findsOneWidget);
  });

  testWidgets('copying a workout starts without its set RPE', (tester) async {
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store, copyFrom: _rated));
    expect(find.descendant(of: find.byType(RpeCell).first, matching: find.text('9')), findsNothing);
    expect(find.text('60'), findsOneWidget); // the weight is still copied
  });

  testWidgets('Clear removes the rating', (tester) async {
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await _open(tester, StrengthWorkoutScreen(store: store, existing: _rated));
    await tester.tap(find.byType(RpeCell).first);
    await tester.pumpAndSettle();
    expect(find.text('RPE 9 · 1 rep left'), findsOneWidget);
    await tester.tap(find.text('Clear'));
    await tester.pumpAndSettle();
    expect(find.descendant(of: find.byType(RpeCell).first, matching: find.text('9')), findsNothing);
  });
}
""")

print('Applied v0.3.12 set RPE')
