#!/usr/bin/env python3
"""v0.3.12: strength stats per muscle group in Body progress.

- Body progress's "List" tab becomes "Stats": a table of the 13 muscle
  groups with the sessions that trained each one and its strength change,
  over a chosen period: 1 week, 1 month, 6 months, or 1, 2, 3, 4, 5 or 10
  years.
- Strength change compares each listed exercise's estimated one-rep max
  (e1RM, Epley: weight x (1 + reps / 30), as shown on the workout screen)
  in its first and latest workouts of the period. Bodyweight exercises
  (0 kg) compare their best reps instead. A muscle group's change is the
  average over the exercises whose main muscles include it.
- Tapping a muscle group lists the exercises behind its number.

Run after tool/apply_set_rpe_v0312.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


# --- Calculation -------------------------------------------------------------------------
(ROOT/'lib/strength_progress.dart').write_text(r'''import 'body_progress.dart';
import 'calculations.dart';
import 'exercise_catalog.dart';
import 'models.dart';

/// How far back the strength stats look.
enum StatsPeriod {
  week1('1 week'),
  month1('1 month'),
  month6('6 months'),
  year1('1 year'),
  year2('2 years'),
  year3('3 years'),
  year4('4 years'),
  year5('5 years'),
  year10('10 years');

  final String label;
  const StatsPeriod(this.label);

  /// First day of the period ending [today].
  DateTime start(DateTime today) {
    final d = DateTime(today.year, today.month, today.day);
    return switch (this) {
      StatsPeriod.week1 => d.subtract(const Duration(days: 6)),
      StatsPeriod.month1 => DateTime(d.year, d.month - 1, d.day + 1),
      StatsPeriod.month6 => DateTime(d.year, d.month - 6, d.day + 1),
      StatsPeriod.year1 => DateTime(d.year - 1, d.month, d.day + 1),
      StatsPeriod.year2 => DateTime(d.year - 2, d.month, d.day + 1),
      StatsPeriod.year3 => DateTime(d.year - 3, d.month, d.day + 1),
      StatsPeriod.year4 => DateTime(d.year - 4, d.month, d.day + 1),
      StatsPeriod.year5 => DateTime(d.year - 5, d.month, d.day + 1),
      StatsPeriod.year10 => DateTime(d.year - 10, d.month, d.day + 1),
    };
  }
}

/// One exercise's best performance in its first and latest workouts of
/// the period: e1RM in kg, or reps for a bodyweight exercise.
class ExerciseChange {
  final String exercise;
  final DateTime fromDate;
  final DateTime toDate;
  final double from;
  final double to;
  final bool reps;

  const ExerciseChange({
    required this.exercise,
    required this.fromDate,
    required this.toDate,
    required this.from,
    required this.to,
    required this.reps,
  });

  double get percent => (to - from) / from * 100;
}

class _Best {
  final DateTime date;
  final double value;
  final bool reps;
  const _Best(this.date, this.value, this.reps);
}

/// Sessions and strength change per muscle group over a [StatsPeriod].
class StrengthProgress {
  final StatsPeriod period;
  final DateTime start;
  final int workouts;
  final Map<String, int> sessions;
  final Map<String, List<ExerciseChange>> changes;

  const StrengthProgress._(this.period, this.start, this.workouts, this.sessions, this.changes);

  factory StrengthProgress.of(List<WorkoutSession> all, StatsPeriod period, {DateTime? now}) {
    final clock = now ?? DateTime.now();
    final today = DateTime(clock.year, clock.month, clock.day);
    final start = period.start(today);

    final sessions = <String, int>{};
    final history = <String, List<_Best>>{};
    var workouts = 0;
    final inPeriod = all.where((w) {
      if (w.workoutType.toLowerCase() == 'rest day') return false;
      final day = DateTime(w.date.year, w.date.month, w.date.day);
      return !day.isBefore(start) && !day.isAfter(today);
    }).toList()
      ..sort((a, b) => a.date.compareTo(b.date));

    for (final workout in inPeriod) {
      final parts = ExerciseCatalog.trainedParts(workout);
      if (parts.isNotEmpty || workout.sets.isNotEmpty) workouts++;
      for (final part in parts) {
        sessions[part] = (sessions[part] ?? 0) + 1;
      }
      // Best set of each listed exercise in this workout.
      final best = <String, _Best>{};
      for (final set in workout.sets) {
        final type = ExerciseCatalog.find(set.exerciseName);
        if (type == null || set.reps <= 0) continue;
        final e1rm = epleyE1rm(set.weightKg, set.reps);
        final candidate = e1rm > 0
            ? _Best(workout.date, e1rm, false)
            : _Best(workout.date, set.reps.toDouble(), true);
        final current = best[type.name];
        // A weighted set beats a bodyweight one; otherwise the higher value.
        if (current == null ||
            (current.reps && !candidate.reps) ||
            (current.reps == candidate.reps && candidate.value > current.value)) {
          best[type.name] = candidate;
        }
      }
      best.forEach((name, value) => history.putIfAbsent(name, () => []).add(value));
    }

    final changes = <String, List<ExerciseChange>>{};
    history.forEach((name, entries) {
      if (entries.length < 2) return;
      final first = entries.first, last = entries.last;
      if (first.reps != last.reps || first.value <= 0) return;
      final change = ExerciseChange(
        exercise: name,
        fromDate: first.date,
        toDate: last.date,
        from: first.value,
        to: last.value,
        reps: first.reps,
      );
      for (final muscle in ExerciseCatalog.find(name)!.primary) {
        changes.putIfAbsent(muscle, () => []).add(change);
      }
    });
    return StrengthProgress._(period, start, workouts, sessions, changes);
  }

  static const parts = BodyProgress.parts;

  int sessionsFor(String muscle) => sessions[muscle] ?? 0;

  List<ExerciseChange> changesFor(String muscle) => changes[muscle] ?? const [];

  /// Average % change of the muscle group's exercises, or null when no
  /// exercise for it was logged in two workouts of the period.
  double? percent(String muscle) {
    final list = changesFor(muscle);
    if (list.isEmpty) return null;
    return list.fold<double>(0, (sum, c) => sum + c.percent) / list.length;
  }
}

/// "+12%", "−3%" or "0%".
String formatChange(double percent) {
  final rounded = percent.round();
  if (rounded == 0) return '0%';
  return rounded > 0 ? '+$rounded%' : '−${-rounded}%';
}
''')

# --- Stats table replaces the all-time list -----------------------------------------------
progress = 'lib/screens/body_progress_screen.dart'
# The catalog import was only used by the list this replaces.
patch(progress, "import '../exercise_catalog.dart';\n",
      "import '../calculations.dart';\nimport '../strength_progress.dart';\n")
patch(progress, '''                      icon: Icon(Icons.format_list_bulleted_rounded),
                      label: Text('List'),''', '''                      icon: Icon(Icons.insights_rounded),
                      label: Text('Stats'),''')
patch(progress, '                  : _FrequencyList(store: widget.store),\n',
      '                  : _StrengthStats(store: widget.store),\n')
text = (ROOT/progress).read_text()
cut = text.index('/// All-time count of sessions per body part (the original list).')
(ROOT/progress).write_text(text[:cut] + r'''const _gain = Color(0xFF1E9E5A);
const _loss = Color(0xFFE5484D);

Color _changeColor(BuildContext context, double percent) {
  final rounded = percent.round();
  if (rounded > 0) return _gain;
  if (rounded < 0) return _loss;
  return Theme.of(context).colorScheme.onSurfaceVariant;
}

IconData _changeIcon(double percent) {
  final rounded = percent.round();
  if (rounded > 0) return Icons.trending_up_rounded;
  if (rounded < 0) return Icons.trending_down_rounded;
  return Icons.trending_flat_rounded;
}

/// Sessions and strength change per muscle group over a chosen period.
class _StrengthStats extends StatefulWidget {
  final AppStore store;
  const _StrengthStats({required this.store});

  @override
  State<_StrengthStats> createState() => _StrengthStatsState();
}

class _StrengthStatsState extends State<_StrengthStats> {
  StatsPeriod _period = StatsPeriod.month1;

  void _showInfo() => showDialog<void>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Row(
            children: [
              Icon(Icons.info_outline),
              SizedBox(width: 8),
              Expanded(child: Text('Strength change')),
            ],
          ),
          content: const Text(
            'For each exercise from the list, MuscleTrack takes your best set in '
            'your first and your latest workout of the period and compares its '
            'estimated one-rep max (e1RM: weight × (1 + reps ÷ 30)). Bodyweight '
            'exercises compare reps.\n\n'
            'A muscle group shows the average change of the exercises that '
            'mainly work it. "—" means no exercise for it was logged in two '
            'workouts of the period yet.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Got it'),
            ),
          ],
        ),
      );

  void _showDetails(String muscle, StrengthProgress stats) {
    final changes = [...stats.changesFor(muscle)]
      ..sort((a, b) => b.percent.compareTo(a.percent));
    final percent = stats.percent(muscle);
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (sheetContext) => ConstrainedBox(
        constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(sheetContext).height * .7),
        child: ListView(
          shrinkWrap: true,
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
          children: [
            Text(
              percent == null ? muscle : '$muscle · ${formatChange(percent)}',
              style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w900),
            ),
            const SizedBox(height: 4),
            Text(
              '${stats.sessionsFor(muscle)} session${stats.sessionsFor(muscle) == 1 ? '' : 's'} in the last ${_period.label.startsWith('1 ') ? _period.label.substring(2) : _period.label}',
              style: TextStyle(color: Theme.of(sheetContext).colorScheme.onSurfaceVariant),
            ),
            const SizedBox(height: 8),
            if (changes.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 12),
                child: Text(
                  'Log an exercise for this muscle group from the list in at least '
                  'two workouts of the period to see its strength change.',
                ),
              ),
            for (final c in changes)
              ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(c.exercise, style: const TextStyle(fontWeight: FontWeight.w800)),
                subtitle: Text(
                  '${c.reps ? '${c.from.round()} to ${c.to.round()} reps' : '${c.from.toStringAsFixed(0)} to ${c.to.toStringAsFixed(0)} kg e1RM'}\n'
                  '${shortDate(c.fromDate)} – ${shortDate(c.toDate)}',
                ),
                trailing: Text(
                  formatChange(c.percent),
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w900,
                    color: _changeColor(sheetContext, c.percent),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final stats = StrengthProgress.of(widget.store.workouts, _period);
    final scheme = Theme.of(context).colorScheme;
    final muted = TextStyle(color: context.tone(0xFF667871));
    final heading = Theme.of(context).textTheme.labelMedium?.copyWith(
          fontWeight: FontWeight.w800,
          color: scheme.onSurfaceVariant,
        );

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'Strength and sessions',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.w900),
              ),
            ),
            IconButton(
              tooltip: 'How is strength change worked out?',
              onPressed: _showInfo,
              icon: const Icon(Icons.info_outline),
            ),
          ],
        ),
        SizedBox(
          height: 44,
          child: ListView(
            scrollDirection: Axis.horizontal,
            children: [
              for (final period in StatsPeriod.values)
                Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ChoiceChip(
                    label: Text(period.label),
                    selected: _period == period,
                    onSelected: (_) => setState(() => _period = period),
                  ),
                ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        Text(
          'Since ${shortDate(stats.start)} · ${stats.workouts} workout${stats.workouts == 1 ? '' : 's'}',
          style: muted,
        ),
        const SizedBox(height: 10),
        Card(
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 6),
            child: Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
                  child: Row(
                    children: [
                      Expanded(child: Text('Muscle group', style: heading)),
                      SizedBox(width: 72, child: Text('Sessions', textAlign: TextAlign.center, style: heading)),
                      SizedBox(width: 92, child: Text('Strength', textAlign: TextAlign.end, style: heading)),
                    ],
                  ),
                ),
                const Divider(height: 1),
                for (final muscle in StrengthProgress.parts)
                  InkWell(
                    onTap: () => _showDetails(muscle, stats),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
                      child: Row(
                        children: [
                          Expanded(
                            child: Text(muscle, style: const TextStyle(fontWeight: FontWeight.w800)),
                          ),
                          SizedBox(
                            width: 72,
                            child: Text(
                              '${stats.sessionsFor(muscle)}',
                              textAlign: TextAlign.center,
                              style: TextStyle(
                                fontWeight: FontWeight.w700,
                                color: stats.sessionsFor(muscle) == 0 ? scheme.onSurfaceVariant : null,
                              ),
                            ),
                          ),
                          SizedBox(width: 92, child: _ChangeCell(stats.percent(muscle))),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 10),
        Text(
          'Strength compares each exercise\'s estimated one-rep max in your first and '
          'latest workouts of the period. Tap a muscle group to see its exercises.',
          style: muted.copyWith(fontSize: 12),
        ),
      ],
    );
  }
}

class _ChangeCell extends StatelessWidget {
  final double? percent;
  const _ChangeCell(this.percent);

  @override
  Widget build(BuildContext context) {
    final value = percent;
    if (value == null) {
      return Text(
        '—',
        textAlign: TextAlign.end,
        style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant),
      );
    }
    final color = _changeColor(context, value);
    return Row(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        Icon(_changeIcon(value), size: 18, color: color),
        const SizedBox(width: 4),
        Text(formatChange(value), style: TextStyle(fontWeight: FontWeight.w900, color: color)),
      ],
    );
  }
}
''')

# --- Tests ------------------------------------------------------------------------------
patch('test/body_progress_test.dart', """    await tester.tap(find.text('List'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Training frequency'), findsOneWidget);""", """    await tester.tap(find.text('Stats'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Strength and sessions'), findsOneWidget);""")

(ROOT/'test/strength_progress_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/body_progress_screen.dart';
import 'package:muscletrack_t2d/strength_progress.dart';

WorkoutSession _w(DateTime date, List<ExerciseSetRecord> sets) =>
    WorkoutSession(date: date, workoutType: 'Strength', durationMin: 45, sets: sets);

ExerciseSetRecord _s(String name, double kg, int reps) =>
    ExerciseSetRecord(exerciseName: name, setNumber: 1, reps: reps, weightKg: kg);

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

void main() {
  final today = DateTime(2026, 12, 8, 18);

  test('periods start on the right day', () {
    expect(StatsPeriod.week1.start(today), DateTime(2026, 12, 2));
    expect(StatsPeriod.month1.start(today), DateTime(2026, 11, 9));
    expect(StatsPeriod.month6.start(today), DateTime(2026, 6, 9));
    expect(StatsPeriod.year1.start(today), DateTime(2025, 12, 9));
    expect(StatsPeriod.year10.start(today), DateTime(2016, 12, 9));
    expect(StatsPeriod.values.map((p) => p.label), [
      '1 week', '1 month', '6 months', '1 year', '2 years', '3 years', '4 years', '5 years', '10 years',
    ]);
  });

  test('compares first and latest workouts of each exercise', () {
    final workouts = [
      _w(DateTime(2026, 10, 1), [_s('Bench press', 100, 1)]), // before the month
      _w(DateTime(2026, 11, 12), [_s('Bench press', 60, 10), _s('Bench press', 50, 12), _s('Leg press', 100, 10)]),
      _w(DateTime(2026, 11, 26), [_s('Pectoral fly', 40, 10), _s('Bulgarian split squat', 0, 10)]),
      _w(DateTime(2026, 12, 7), [_s('bench Press', 66, 10), _s('Bulgarian squats', 0, 12), _s('My move', 50, 5)]),
    ];
    final p = StrengthProgress.of(workouts, StatsPeriod.month1, now: today);
    expect(p.workouts, 3);
    // Bench press 60 x 10 -> 66 x 10: +10%. Pectoral fly is logged once: no change.
    expect(p.changesFor('Chest').single.exercise, 'Bench press');
    expect(p.percent('Chest'), closeTo(10, 1e-9));
    expect(p.sessionsFor('Chest'), 3);
    // Bodyweight split squats compare reps: 10 -> 12 = +20%.
    expect(p.changesFor('Quads').single.reps, isTrue);
    expect(p.percent('Quads'), closeTo(20, 1e-9));
    // Leg press appears once, so Quads only has the split squat.
    expect(p.percent('Hamstrings'), isNull);
    // Secondary muscles don't count.
    expect(p.percent('Triceps'), isNull);

    // Over a year, the 100 kg single in October is the starting point.
    final year = StrengthProgress.of(workouts, StatsPeriod.year1, now: today);
    expect(year.percent('Chest'), closeTo((66 * (1 + 10 / 30) - 100) / 100 * 100, 1e-9));
  });

  test('a muscle group averages its exercises', () {
    final workouts = [
      _w(DateTime(2026, 12, 3), [_s('Bench press', 60, 10), _s('Pectoral fly', 40, 10)]),
      _w(DateTime(2026, 12, 8), [_s('Bench press', 66, 10), _s('Pectoral fly', 36, 10)]),
    ];
    final p = StrengthProgress.of(workouts, StatsPeriod.week1, now: today);
    expect(p.percent('Chest'), closeTo(0, 1e-9)); // (+10% + -10%) / 2
    expect(formatChange(12.4), '+12%');
    expect(formatChange(-3.6), '−4%');
    expect(formatChange(0.3), '0%');
  });

  testWidgets('Stats shows sessions and strength per muscle group', (tester) async {
    tester.view.physicalSize = const Size(1200, 4000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final now = DateTime.now();
    final store = AppStore(_MemoryDb([
      _w(now.subtract(const Duration(days: 10)), [_s('Bench press', 60, 10)]),
      _w(now, [_s('Bench press', 66, 10)]),
    ]));
    await store.load();
    await tester.pumpWidget(MaterialApp(home: BodyProgressScreen(store: store)));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.tap(find.text('Stats'));
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('Strength and sessions'), findsOneWidget);
    expect(find.text('Muscle group'), findsOneWidget);
    expect(find.text('+10%'), findsOneWidget); // Chest over 1 month
    for (final label in ['1 week', '1 month', '6 months']) {
      expect(find.text(label), findsOneWidget);
    }

    // One week only holds the latest workout: nothing to compare.
    await tester.tap(find.text('1 week'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('+10%'), findsNothing);

    // The longer periods are further along the row of chips.
    await tester.scrollUntilVisible(find.text('10 years'), 150,
        scrollable: find.byWidgetPredicate((w) => w is Scrollable && w.axisDirection == AxisDirection.right));
    await tester.tap(find.text('10 years'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('+10%'), findsOneWidget);

    await tester.tap(find.text('Chest'));
    await tester.pumpAndSettle();
    expect(find.text('Chest · +10%'), findsOneWidget);
    expect(find.text('Bench press'), findsOneWidget);
    expect(find.textContaining('80 to 88 kg e1RM'), findsOneWidget);
    expect(find.text('2 sessions in the last 10 years'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
""")

print('Applied v0.3.12 strength stats')
