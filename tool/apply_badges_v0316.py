#!/usr/bin/env python3
"""v0.3.16 (Play version code 46): badges.

19 badges, worked out from what the user logs (so earlier workouts count):
First rep, Early bird (a workout started before 8 am), Late night owl (after
10 pm), Weekend warrior, Terminator (workouts 5 days in a row), Unstoppable
(10 days), Iron habit (30 logged days in a row), Creature of habit (3 a week
for 4 weeks), Comeback (after two weeks off), Getting going / Half century /
Centurion (10 / 50 / 100 workouts), Heavy lifter (10,000 kg in a workout),
100-tonne club (100,000 kg in total), Personal best (a new estimated 1RM),
Long haul (90 minutes), Never skip leg day (legs 4 weeks in a row),
All-rounder (all 13 muscle groups in a week) and 10K steps.

- Rewards (the streak card on Home) shows every badge: earned ones in colour
  with the date, the rest grey with progress; tap one for how to earn it.
- The streak card shows badges earned (e.g. 5/19).
- Saving a workout, rest day or smartwatch activity that earns a badge shows
  "New badge!" once.
- Workouts get a Start time, and changing the date keeps it, so the time of
  day is right for Early bird and Late night owl. Dates picked in older
  versions were saved at midnight; those earn no time-of-day badge.

Run after tool/apply_fitness_only_v0315.py.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

(ROOT/'lib/badges.dart').write_text(r'''import 'dart:io' show Platform;

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'body_progress.dart';
import 'calculations.dart';
import 'exercise_catalog.dart';
import 'models.dart';
import 'streaks.dart';

/// A badge: its name, how to earn it and how it looks. [target] is how far
/// the user has to get (1 for one-off badges), counted in [unit].
class BadgeInfo {
  final String id;
  final String name;
  final String description;
  final IconData icon;
  final Color color;
  final num target;
  final String unit;

  const BadgeInfo(this.id, this.name, this.description, this.icon, this.color,
      {this.target = 1, this.unit = ''});
}

/// Whether a badge is earned (and when), or how close the user is.
class BadgeStatus {
  final BadgeInfo badge;
  final DateTime? earnedOn;

  /// The best so far, in the badge's unit.
  final num progress;

  const BadgeStatus(this.badge, this.earnedOn, this.progress);

  bool get earned => earnedOn != null;

  double get fraction => earned ? 1 : (progress / badge.target).clamp(0, 1).toDouble();

  /// "3 / 5 days", or "" for one-off badges.
  String get progressText {
    if (badge.target <= 1) return '';
    String n(num v) => v >= 10000 ? '${(v / 1000).toStringAsFixed(0)}k' : v.round().toString();
    final shown = earned ? badge.target : progress;
    return '${n(shown)} / ${n(badge.target)}${badge.unit.isEmpty ? '' : ' ${badge.unit}'}';
  }
}

const _dawn = Color(0xFFF2A600);
const _night = Color(0xFF6A4CE2);
const _fire = Color(0xFFEC4647);
const _green = Color(0xFF008A17);
const _blue = Color(0xFF257DE0);
const _orange = Color(0xFFF47230);
const _teal = Color(0xFF00A888);
const _pink = Color(0xFFE24D8B);

/// Every badge, in the order they are shown.
const allBadges = <BadgeInfo>[
  BadgeInfo('first_workout', 'First rep', 'Log your first workout.', Icons.flag_rounded, _green),
  BadgeInfo('early_bird', 'Early bird', 'Start a workout before 8 am.', Icons.wb_twilight_rounded, _dawn),
  BadgeInfo('night_owl', 'Late night owl', 'Start a workout after 10 pm.', Icons.nightlight_round, _night),
  BadgeInfo('weekend_warrior', 'Weekend warrior', 'Work out on the Saturday and the Sunday of one weekend.',
      Icons.weekend_rounded, _orange),
  BadgeInfo('terminator', 'Terminator', 'Work out 5 days in a row.', Icons.bolt_rounded, _fire,
      target: 5, unit: 'days'),
  BadgeInfo('unstoppable', 'Unstoppable', 'Work out 10 days in a row.', Icons.local_fire_department_rounded, _fire,
      target: 10, unit: 'days'),
  BadgeInfo('iron_habit', 'Iron habit', 'Log a workout or a rest day 30 days in a row.', Icons.all_inclusive_rounded,
      _blue, target: 30, unit: 'days'),
  BadgeInfo('creature_of_habit', 'Creature of habit', 'Work out 3 times a week, 4 weeks in a row.',
      Icons.event_repeat_rounded, _teal, target: 4, unit: 'weeks'),
  BadgeInfo('comeback', 'Comeback', 'Work out again after two weeks or more off.', Icons.replay_rounded, _pink),
  BadgeInfo('workouts_10', 'Getting going', 'Log 10 workouts.', Icons.looks_one_rounded, _green,
      target: 10, unit: 'workouts'),
  BadgeInfo('workouts_50', 'Half century', 'Log 50 workouts.', Icons.military_tech_rounded, _green,
      target: 50, unit: 'workouts'),
  BadgeInfo('workouts_100', 'Centurion', 'Log 100 workouts.', Icons.workspace_premium_rounded, _dawn,
      target: 100, unit: 'workouts'),
  BadgeInfo('heavy_session', 'Heavy lifter', 'Lift 10,000 kg in one workout (weight × reps).',
      Icons.fitness_center_rounded, _blue, target: 10000, unit: 'kg'),
  BadgeInfo('tonne_club', '100-tonne club', 'Lift 100,000 kg in total (weight × reps).', Icons.scale_rounded,
      _night, target: 100000, unit: 'kg'),
  BadgeInfo('personal_best', 'Personal best', 'Beat your best estimated 1RM on an exercise.',
      Icons.trending_up_rounded, _orange),
  BadgeInfo('long_haul', 'Long haul', 'Finish a workout of 90 minutes or more.', Icons.timer_rounded, _teal,
      target: 90, unit: 'min'),
  BadgeInfo('leg_day', 'Never skip leg day', 'Train your legs every week for 4 weeks in a row.',
      Icons.directions_run_rounded, _pink, target: 4, unit: 'weeks'),
  BadgeInfo('all_rounder', 'All-rounder', 'Train all 13 muscle groups in one week.', Icons.accessibility_new_rounded,
      _teal, target: 13, unit: 'groups'),
  BadgeInfo('steps_10k', '10K steps', 'Log 10,000 steps in a day.', Icons.directions_walk_rounded, _blue,
      target: 10000, unit: 'steps'),
];

const _legs = {'Quads', 'Hamstrings', 'Glutes', 'Calves'};

bool _isRest(WorkoutSession w) => w.workoutType.toLowerCase() == 'rest day';

/// A workout date picked without a time is saved at midnight: its time of
/// day is unknown, so it earns no time-of-day badge.
bool _timeKnown(DateTime d) =>
    !(d.hour == 0 && d.minute == 0 && d.second == 0 && d.millisecond == 0 && d.microsecond == 0);

/// Whole days from [a] to [b] (calendar days, safe across clock changes).
int _days(DateTime a, DateTime b) => (dayOnly(b).difference(dayOnly(a)).inHours / 24).round();

DateTime _weekStart(DateTime d) => DateTime(d.year, d.month, d.day - (d.weekday - 1));

/// Works out every badge from the user's logs.
List<BadgeStatus> evaluateBadges(List<WorkoutSession> sessions, List<DailyActivity> activity) {
  final all = [...sessions]..sort((a, b) => a.date.compareTo(b.date));
  final workouts = all.where((w) => !_isRest(w)).toList();
  final found = <String, (DateTime?, num)>{};

  // First workout, counts, and time of day.
  found['first_workout'] = (workouts.isEmpty ? null : workouts.first.date, workouts.length.clamp(0, 1));
  for (final (id, n) in const [('workouts_10', 10), ('workouts_50', 50), ('workouts_100', 100)]) {
    found[id] = (workouts.length >= n ? workouts[n - 1].date : null, workouts.length);
  }
  DateTime? early, night;
  for (final w in workouts) {
    if (!_timeKnown(w.date)) continue;
    final h = w.date.hour;
    if (early == null && h >= 4 && h < 8) early = w.date;
    if (night == null && (h >= 22 || h < 4)) night = w.date;
  }
  found['early_bird'] = (early, early == null ? 0 : 1);
  found['night_owl'] = (night, night == null ? 0 : 1);

  // Days with a workout, in order.
  final firstOnDay = <DateTime, DateTime>{};
  for (final w in workouts) {
    firstOnDay.putIfAbsent(dayOnly(w.date), () => w.date);
  }
  final days = firstOnDay.keys.toList()..sort();

  DateTime? weekend;
  for (final d in days) {
    if (d.weekday == DateTime.sunday && firstOnDay.containsKey(DateTime(d.year, d.month, d.day - 1))) {
      weekend = firstOnDay[d];
      break;
    }
  }
  found['weekend_warrior'] = (weekend, weekend == null ? 0 : 1);

  // Workout days in a row.
  for (final (id, n) in const [('terminator', 5), ('unstoppable', 10)]) {
    var run = 0, best = 0;
    DateTime? earned;
    for (var i = 0; i < days.length; i++) {
      run = i > 0 && _days(days[i - 1], days[i]) == 1 ? run + 1 : 1;
      if (run > best) best = run;
      if (earned == null && run >= n) earned = firstOnDay[days[i]];
    }
    found[id] = (earned, best);
  }

  DateTime? comeback;
  for (var i = 1; i < days.length; i++) {
    if (_days(days[i - 1], days[i]) >= 15) {
      comeback = firstOnDay[days[i]];
      break;
    }
  }
  found['comeback'] = (comeback, comeback == null ? 0 : 1);

  // Logged days in a row, workouts or rest days (the Home streak).
  final logged = dailyLogMap(all).keys.toList()..sort();
  var run = 0, best = 0;
  DateTime? iron;
  for (var i = 0; i < logged.length; i++) {
    run = i > 0 && _days(logged[i - 1], logged[i]) == 1 ? run + 1 : 1;
    if (run > best) best = run;
    if (iron == null && run >= 30) iron = logged[i];
  }
  found['iron_habit'] = (iron, best);

  // Weeks (Monday to Sunday).
  final weekWorkouts = <DateTime, List<WorkoutSession>>{};
  for (final w in workouts) {
    weekWorkouts.putIfAbsent(_weekStart(w.date), () => []).add(w);
  }
  final weeks = weekWorkouts.keys.toList()..sort();
  (DateTime?, int) weeksInRow(bool Function(List<WorkoutSession>) ok, int n, DateTime Function(List<WorkoutSession>) when) {
    var run = 0, best = 0;
    DateTime? prev;
    DateTime? earned;
    for (final wk in weeks) {
      final list = weekWorkouts[wk]!;
      if (!ok(list)) {
        run = 0;
        prev = null;
        continue;
      }
      run = prev != null && _days(prev, wk) == 7 ? run + 1 : 1;
      prev = wk;
      if (run > best) best = run;
      if (earned == null && run >= n) earned = when(list);
    }
    return (earned, best);
  }

  found['creature_of_habit'] = weeksInRow((l) => l.length >= 3, 4, (l) => l[2].date);
  bool legs(WorkoutSession w) => ExerciseCatalog.trainedParts(w).any(_legs.contains);
  found['leg_day'] = weeksInRow((l) => l.any(legs), 4, (l) => l.firstWhere(legs).date);

  DateTime? allRound;
  var mostParts = 0;
  for (final wk in weeks) {
    final parts = <String>{};
    for (final w in weekWorkouts[wk]!) {
      parts.addAll(ExerciseCatalog.trainedParts(w).where(BodyProgress.parts.contains));
      if (allRound == null && parts.length >= BodyProgress.parts.length) allRound = w.date;
    }
    if (parts.length > mostParts) mostParts = parts.length;
  }
  found['all_rounder'] = (allRound, mostParts);

  // Lifting.
  DateTime? heavy, tonne, pb, long;
  double bestSession = 0, total = 0;
  var longest = 0;
  final bestE1rm = <String, double>{};
  for (final w in workouts) {
    final volume = trainingVolume(w.sets);
    if (volume > bestSession) bestSession = volume;
    if (heavy == null && volume >= 10000) heavy = w.date;
    total += volume;
    if (tonne == null && total >= 100000) tonne = w.date;
    if (w.durationMin > longest) longest = w.durationMin;
    if (long == null && w.durationMin >= 90) long = w.date;
    final sessionBest = <String, double>{};
    for (final s in w.sets) {
      final e = epleyE1rm(s.weightKg, s.reps);
      if (e > (sessionBest[s.exerciseName] ?? 0)) sessionBest[s.exerciseName] = e;
    }
    for (final e in sessionBest.entries) {
      final before = bestE1rm[e.key];
      if (pb == null && before != null && e.value > before + 0.01) pb = w.date;
      if (before == null || e.value > before) bestE1rm[e.key] = e.value;
    }
  }
  found['heavy_session'] = (heavy, bestSession);
  found['tonne_club'] = (tonne, total);
  found['personal_best'] = (pb, pb == null ? 0 : 1);
  found['long_haul'] = (long, longest);

  // Steps.
  final byDay = [...activity]..sort((a, b) => a.date.compareTo(b.date));
  DateTime? steps;
  var mostSteps = 0;
  for (final a in byDay) {
    if (a.steps > mostSteps) mostSteps = a.steps;
    if (steps == null && a.steps >= 10000) steps = a.date;
  }
  found['steps_10k'] = (steps, mostSteps);

  return [
    for (final b in allBadges) BadgeStatus(b, found[b.id]?.$1, found[b.id]?.$2 ?? 0),
  ];
}

/// Remembers which badges the user has already been shown, so each new one
/// is celebrated once.
class BadgeTracker {
  BadgeTracker._();
  static final BadgeTracker instance = BadgeTracker._();

  static const _key = 'muscletrack_badges_seen';

  /// Celebrations are off in widget tests unless a test turns them on, so a
  /// dialog does not cover the screens other tests check.
  bool celebrate = !Platform.environment.containsKey('FLUTTER_TEST');

  Set<String>? _seen;

  Future<Set<String>> _load() async {
    if (_seen != null) return _seen!;
    try {
      final prefs = await SharedPreferences.getInstance();
      _seen = (prefs.getStringList(_key) ?? const []).toSet();
    } catch (_) {
      _seen = {};
    }
    return _seen!;
  }

  /// The badges earned since the last call (and remembers them).
  Future<List<BadgeStatus>> takeNew(List<BadgeStatus> badges) async {
    final seen = await _load();
    final fresh = [for (final b in badges) if (b.earned && !seen.contains(b.badge.id)) b];
    if (fresh.isEmpty) return fresh;
    seen.addAll(fresh.map((b) => b.badge.id));
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setStringList(_key, seen.toList()..sort());
    } catch (_) {}
    return fresh;
  }

  /// Forgets what was shown (when all app data is deleted).
  Future<void> clear() async {
    _seen = {};
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_key);
    } catch (_) {}
  }
}
''')

(ROOT/'lib/widgets/badges_view.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_store.dart';
import '../badges.dart';
import '../calculations.dart';
import '../screens/rewards_screen.dart';

/// A badge's round medal: in colour when earned, grey with a lock when not.
class BadgeMedal extends StatelessWidget {
  final BadgeStatus status;
  final double size;
  const BadgeMedal({super.key, required this.status, this.size = 60});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final color = status.badge.color;
    return SizedBox.square(
      dimension: size,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Container(
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: status.earned
                  ? LinearGradient(
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                      colors: [Color.lerp(color, Colors.white, .25)!, color],
                    )
                  : null,
              color: status.earned ? null : scheme.surfaceContainerHighest,
              border: Border.all(
                color: status.earned ? Color.lerp(color, Colors.black, .2)! : scheme.outlineVariant,
                width: 2,
              ),
            ),
            alignment: Alignment.center,
            child: Icon(
              status.badge.icon,
              size: size * .5,
              color: status.earned ? Colors.white : scheme.onSurfaceVariant.withValues(alpha: .55),
            ),
          ),
          if (!status.earned)
            Positioned(
              right: -2,
              bottom: -2,
              child: Container(
                padding: const EdgeInsets.all(3),
                decoration: BoxDecoration(color: scheme.surface, shape: BoxShape.circle),
                child: Icon(Icons.lock_rounded, size: size * .22, color: scheme.onSurfaceVariant),
              ),
            ),
        ],
      ),
    );
  }
}

/// All badges in a grid; tap one for how to earn it.
class BadgeGrid extends StatelessWidget {
  final List<BadgeStatus> badges;
  const BadgeGrid({super.key, required this.badges});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    // Each tile: medal, up to two lines of name, then a date or progress bar.
    final scale = MediaQuery.textScalerOf(context).scale(1);
    return GridView(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 3,
        mainAxisSpacing: 4,
        crossAxisSpacing: 8,
        mainAxisExtent: 84 + 50 * scale,
      ),
      children: [
        for (final b in badges)
          Semantics(
            button: true,
            label: '${b.badge.name}, ${b.earned ? 'earned' : 'not earned yet'}',
            child: InkWell(
              borderRadius: BorderRadius.circular(14),
              onTap: () => showBadgeDetails(context, b),
              child: ExcludeSemantics(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(4, 8, 4, 4),
                  child: Column(
                    children: [
                      BadgeMedal(status: b, size: 56),
                      const SizedBox(height: 6),
                      Text(
                        b.badge.name,
                        textAlign: TextAlign.center,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w800,
                          color: b.earned ? null : scheme.onSurfaceVariant,
                        ),
                      ),
                      const SizedBox(height: 2),
                      if (b.earned)
                        Text(shortDate(b.earnedOn!),
                            style: TextStyle(fontSize: 10.5, color: scheme.onSurfaceVariant))
                      else if (b.badge.target > 1)
                        Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(4),
                            child: LinearProgressIndicator(
                              value: b.fraction,
                              minHeight: 4,
                              color: b.badge.color,
                              backgroundColor: scheme.surfaceContainerHighest,
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }
}

/// How to earn a badge, and how far along the user is.
Future<void> showBadgeDetails(BuildContext context, BadgeStatus b) => showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (context) {
        final scheme = Theme.of(context).colorScheme;
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                BadgeMedal(status: b, size: 88),
                const SizedBox(height: 12),
                Text(b.badge.name, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w900)),
                const SizedBox(height: 6),
                Text(b.badge.description, textAlign: TextAlign.center),
                const SizedBox(height: 12),
                Text(
                  b.earned
                      ? 'Earned ${shortDate(b.earnedOn!)}'
                      : b.badge.target > 1
                          ? 'So far: ${b.progressText}'
                          : 'Not earned yet',
                  style: TextStyle(fontWeight: FontWeight.w800, color: b.earned ? b.badge.color : scheme.onSurfaceVariant),
                ),
              ],
            ),
          ),
        );
      },
    );

/// After a workout, rest day or activity is saved: celebrates any badge
/// earned for the first time.
Future<void> celebrateNewBadges(BuildContext context, AppStore store) async {
  final tracker = BadgeTracker.instance;
  if (!tracker.celebrate) return;
  final fresh = await tracker.takeNew(store.badges);
  if (fresh.isEmpty || !context.mounted) return;
  await showDialog<void>(
    context: context,
    builder: (dialogContext) => AlertDialog(
      title: Text(fresh.length == 1 ? 'New badge!' : '${fresh.length} new badges!', textAlign: TextAlign.center),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (final b in fresh)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 6),
                child: Row(
                  children: [
                    BadgeMedal(status: b, size: 52),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(b.badge.name, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
                          Text(b.badge.description),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () {
            Navigator.pop(dialogContext);
            Navigator.push(context, MaterialPageRoute<void>(builder: (_) => RewardsScreen(store: store)));
          },
          child: const Text('See all badges'),
        ),
        FilledButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Nice!')),
      ],
    ),
  );
}
''')

(ROOT/'test/badges_test.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/badges.dart';
import 'package:muscletrack_t2d/body_progress.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/home_screen.dart';
import 'package:muscletrack_t2d/screens/rewards_screen.dart';
import 'package:muscletrack_t2d/screens/strength_workout_screen.dart';
import 'package:muscletrack_t2d/widgets/badges_view.dart';
import 'package:shared_preferences/shared_preferences.dart';

WorkoutSession _w(DateTime date,
        {List<ExerciseSetRecord> sets = const [], int minutes = 45, List<String> parts = const []}) =>
    WorkoutSession(date: date, workoutType: 'Strength', durationMin: minutes, sets: sets, bodyParts: parts);

WorkoutSession _rest(DateTime d) =>
    WorkoutSession(date: DateTime(d.year, d.month, d.day), workoutType: 'Rest Day', durationMin: 0, source: 'Rest Day');

List<ExerciseSetRecord> _bench(double kg, {int sets = 1, int reps = 10}) => [
      for (var i = 1; i <= sets; i++)
        ExerciseSetRecord(exerciseName: 'Bench press', setNumber: i, reps: reps, weightKg: kg),
    ];

BadgeStatus _get(List<BadgeStatus> all, String id) => all.firstWhere((b) => b.badge.id == id);

// 1 December 2026 is a Tuesday.
DateTime _d(int day, [int hour = 18, int minute = 0]) => DateTime(2026, 12, day, hour, minute);

class _MemoryDb extends AppDatabase {
  final List<WorkoutSession> w;
  _MemoryDb([this.w = const []]);
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'Sam Lee', age: 30, gender: 'Others');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => w;
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await BadgeTracker.instance.clear();
  });

  test('19 badges with unique ids', () {
    expect(allBadges, hasLength(19));
    expect(allBadges.map((b) => b.id).toSet(), hasLength(19));
    final none = evaluateBadges(const [], const []);
    expect(none.where((b) => b.earned), isEmpty);
  });

  test('early bird before 8 am, late night owl after 10 pm; a date with no time earns neither', () {
    var b = evaluateBadges([_w(_d(1, 6, 30))], const []);
    expect(_get(b, 'early_bird').earnedOn, _d(1, 6, 30));
    expect(_get(b, 'night_owl').earned, isFalse);
    expect(_get(b, 'first_workout').earned, isTrue);

    b = evaluateBadges([_w(_d(2, 22, 15)), _w(_d(3, 8, 0))], const []);
    expect(_get(b, 'night_owl').earnedOn, _d(2, 22, 15));
    expect(_get(b, 'early_bird').earned, isFalse); // 8:00 is not before 8 am

    b = evaluateBadges([_w(DateTime(2026, 12, 4))], const []); // picked date, midnight
    expect(_get(b, 'night_owl').earned, isFalse);
    expect(_get(b, 'early_bird').earned, isFalse);
  });

  test('Terminator needs workouts 5 days in a row; rest days do not count', () {
    var b = evaluateBadges([for (var d = 1; d <= 4; d++) _w(_d(d)), _rest(_d(5)), _w(_d(6))], const []);
    final t = _get(b, 'terminator');
    expect(t.earned, isFalse);
    expect(t.progressText, '4 / 5 days');

    b = evaluateBadges([for (var d = 1; d <= 5; d++) _w(_d(d))], const []);
    expect(_get(b, 'terminator').earnedOn, _d(5));
    expect(_get(b, 'unstoppable').progressText, '5 / 10 days');
    expect(_get(b, 'unstoppable').fraction, .5);
  });

  test('weekend warrior, comeback and iron habit', () {
    var b = evaluateBadges([_w(_d(5)), _w(_d(6))], const []); // Sat 5, Sun 6 Dec
    expect(_get(b, 'weekend_warrior').earnedOn, _d(6));
    b = evaluateBadges([_w(_d(6)), _w(_d(7))], const []); // Sun, Mon: different weekends
    expect(_get(b, 'weekend_warrior').earned, isFalse);

    b = evaluateBadges([_w(_d(1)), _w(_d(10))], const []);
    expect(_get(b, 'comeback').earned, isFalse);
    b = evaluateBadges([_w(_d(1)), _w(_d(16))], const []); // 14 days off
    expect(_get(b, 'comeback').earnedOn, _d(16));

    final month = [
      for (var i = 0; i < 30; i++)
        i.isEven ? _w(DateTime(2026, 11, 1 + i, 18)) : _rest(DateTime(2026, 11, 1 + i)),
    ];
    b = evaluateBadges(month, const []);
    expect(_get(b, 'iron_habit').earnedOn, DateTime(2026, 11, 30));
    expect(_get(b, 'terminator').earned, isFalse);
  });

  test('workout counts, volume, personal best and long haul', () {
    final w = [
      for (var i = 0; i < 10; i++) _w(DateTime(2026, 10, 1 + i * 3, 18), sets: _bench(100 + i * 2.5, sets: 10)),
    ];
    final b = evaluateBadges([...w, _w(_d(20), minutes: 95)], const []);
    expect(_get(b, 'workouts_10').earnedOn, w[9].date);
    expect(_get(b, 'workouts_50').progressText, '11 / 50 workouts');
    expect(_get(b, 'heavy_session').earnedOn, w[0].date); // 10 x 10 x 100 kg
    expect(_get(b, 'tonne_club').earned, isTrue);
    expect(_get(b, 'personal_best').earnedOn, w[1].date);
    expect(_get(b, 'long_haul').earnedOn, _d(20));

    final light = evaluateBadges([_w(_d(1), sets: _bench(50, sets: 3))], const []);
    expect(_get(light, 'heavy_session').progressText, '1500 / 10k kg');
    expect(_get(light, 'personal_best').earned, isFalse); // nothing to beat yet
  });

  test('weekly badges: creature of habit, leg day and all-rounder', () {
    List<WorkoutSession> weeks(int n, {List<String> parts = const []}) => [
          for (var wk = 0; wk < n; wk++)
            for (var day = 0; day < 3; day++) _w(DateTime(2026, 11, 2 + wk * 7 + day * 2, 18), parts: parts),
        ];
    var b = evaluateBadges(weeks(4, parts: ['Quads']), const []);
    expect(_get(b, 'creature_of_habit').earned, isTrue);
    expect(_get(b, 'leg_day').earned, isTrue);
    b = evaluateBadges(weeks(3, parts: ['Chest']), const []);
    expect(_get(b, 'creature_of_habit').progressText, '3 / 4 weeks');
    expect(_get(b, 'leg_day').earned, isFalse);

    b = evaluateBadges([_w(_d(1), parts: BodyProgress.parts.take(7).toList()), _w(_d(2), parts: BodyProgress.parts.skip(7).toList())], const []);
    expect(_get(b, 'all_rounder').earnedOn, _d(2));
    b = evaluateBadges([_w(_d(1), parts: ['Chest', 'Triceps'])], const []);
    expect(_get(b, 'all_rounder').progressText, '2 / 13 groups');
  });

  test('10K steps from daily activity', () {
    final b = evaluateBadges(const [], [
      DailyActivity(date: DateTime(2026, 12, 1), steps: 8200, activeMinutes: 40, activeCalories: 300),
      DailyActivity(date: DateTime(2026, 12, 2), steps: 10450, activeMinutes: 60, activeCalories: 420),
    ]);
    expect(_get(b, 'steps_10k').earnedOn, DateTime(2026, 12, 2));
  });

  test('each new badge is celebrated once', () async {
    final first = evaluateBadges([_w(_d(1, 6))], const []);
    final shown = await BadgeTracker.instance.takeNew(first);
    expect(shown.map((b) => b.badge.id), containsAll(['first_workout', 'early_bird']));
    expect(await BadgeTracker.instance.takeNew(first), isEmpty);
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getStringList('muscletrack_badges_seen'), contains('early_bird'));
  });

  testWidgets('Rewards shows earned and locked badges; tap for details', (tester) async {
    tester.view.physicalSize = const Size(1200, 6000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb([for (var d = 1; d <= 3; d++) _w(_d(d, 6, 45))]));
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: RewardsScreen(store: store)));
    await tester.pump();
    expect(find.text('Rewards'), findsOneWidget);
    expect(find.text('Badges'), findsOneWidget);
    expect(find.text('2 of 19 earned'), findsOneWidget); // First rep, Early bird
    expect(find.byType(BadgeMedal), findsNWidgets(19));
    expect(find.text('Streak levels'), findsOneWidget);

    await tester.tap(find.text('Terminator'));
    await tester.pumpAndSettle();
    expect(find.text('Work out 5 days in a row.'), findsOneWidget);
    expect(find.text('So far: 3 / 5 days'), findsOneWidget);
    Navigator.pop(tester.element(find.text('Work out 5 days in a row.')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Early bird'));
    await tester.pumpAndSettle();
    expect(find.text('Earned 1 Dec 2026'), findsOneWidget);
  });

  testWidgets('a new badge is celebrated, once, with a way to see them all', (tester) async {
    BadgeTracker.instance.celebrate = true;
    addTearDown(() => BadgeTracker.instance.celebrate = false);
    tester.view.physicalSize = const Size(1200, 4000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb([_w(_d(1, 23))]));
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Builder(
          builder: (context) => TextButton(
            onPressed: () => celebrateNewBadges(context, store),
            child: const Text('Saved'),
          ),
        ),
      ),
    ));
    await tester.tap(find.text('Saved'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pumpAndSettle();
    expect(find.text('2 new badges!'), findsOneWidget);
    expect(find.text('Late night owl'), findsOneWidget);
    await tester.tap(find.text('See all badges'));
    await tester.pumpAndSettle();
    expect(find.byType(RewardsScreen), findsOneWidget);

    Navigator.pop(tester.element(find.byType(RewardsScreen)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Saved'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pumpAndSettle();
    expect(find.byType(AlertDialog), findsNothing); // already celebrated
  });

  testWidgets('Home streak card counts badges', (tester) async {
    tester.view.physicalSize = const Size(1200, 9000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb([_w(_d(1, 7))]));
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: HomeScreen(store: store))));
    await tester.pump();
    expect(find.text('Badges'), findsOneWidget);
    expect(find.text('2/19'), findsOneWidget);
    expect(find.text('Days to level'), findsNothing);
  });

  testWidgets('a workout has a start time that the date picker keeps', (tester) async {
    tester.view.physicalSize = const Size(1080, 12000);
    tester.view.devicePixelRatio = 2.6;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb([_w(_d(1, 6, 30))]));
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: StrengthWorkoutScreen(store: store, existing: store.workouts.first)));
    await tester.pump();
    expect(find.text('Start time'), findsOneWidget);
    expect(find.text('6:30 AM'), findsOneWidget);
  });
}
''')

def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


pubspec = ROOT/'pubspec.yaml'
text = pubspec.read_text()
new = re.sub(r'^version:\s*.*$', 'version: 0.3.16+46', text, flags=re.M)
if new == text and 'version: 0.3.16+46' not in text:
    raise SystemExit('pubspec.yaml: no version line')
pubspec.write_text(new)

# The store works badges out from the logs; deleting all data forgets them.
store = 'lib/app_store.dart'
patch(store, "import 'avatar.dart';\n", "import 'avatar.dart';\nimport 'badges.dart';\n")
patch(store, "  StreakSummary get streakSummary => calculateStreak(workouts);\n",
      "  StreakSummary get streakSummary => calculateStreak(workouts);\n\n"
      "  /// Every badge, earned or not, from the workouts and activity logged.\n"
      "  List<BadgeStatus> get badges => evaluateBadges(workouts, dailyActivities);\n")
patch(store, """    await AvatarController.instance.clear();
    await load();""", """    await AvatarController.instance.clear();
    await BadgeTracker.instance.clear();
    await load();""")

# Rewards: badges between the level card and the streak levels.
rewards = 'lib/screens/rewards_screen.dart'
patch(rewards, "import '../app_store.dart';\n", "import '../app_store.dart';\nimport '../widgets/badges_view.dart';\n")
patch(rewards, "      appBar: AppBar(title: const Text('Streak rewards')),",
      "      appBar: AppBar(title: const Text('Rewards')),")
patch(rewards, """    final current = store.streakSummary;
""", """    final current = store.streakSummary;
    final badges = store.badges;
    final earned = badges.where((b) => b.earned).length;
""")
patch(rewards, """          const SizedBox(height: 16),
          ...levels.map((level) {""", """          const SizedBox(height: 20),
          Row(
            children: [
              const Expanded(
                child: Text('Badges', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900)),
              ),
              Text('$earned of ${badges.length} earned',
                  style: TextStyle(color: context.tone(0xFF5F7068), fontWeight: FontWeight.w700)),
            ],
          ),
          const SizedBox(height: 4),
          Text('Tap a badge to see how to earn it.', style: TextStyle(color: context.tone(0xFF5F7068))),
          const SizedBox(height: 8),
          BadgeGrid(badges: badges),
          const SizedBox(height: 20),
          const Text('Streak levels', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900)),
          const SizedBox(height: 8),
          ...levels.map((level) {""")

# Home: the streak card shows badges earned (the days-to-level figure is
# already written above it); a rest day can earn a badge.
home = 'lib/screens/home_screen.dart'
patch(home, "import '../streaks.dart';\n", "import '../streaks.dart';\nimport '../badges.dart';\nimport '../widgets/badges_view.dart';\n")
patch(home, """        _StreakCard(
          summary: streak,
""", """        _StreakCard(
          summary: streak,
          badgesEarned: store.badges.where((b) => b.earned).length,
""")
patch(home, """  final StreakSummary summary;
  final VoidCallback onTap;
  const _StreakCard({required this.summary, required this.onTap});""", """  final StreakSummary summary;
  final int badgesEarned;
  final VoidCallback onTap;
  const _StreakCard({required this.summary, required this.badgesEarned, required this.onTap});""")
patch(home, """                    child: _MiniMetric(
                      icon: Icons.flag_rounded,
                      value: summary.daysToNextLevel == 0
                          ? '✓'
                          : '${summary.daysToNextLevel}',
                      label: 'Days to level',
                    ),""", """                    child: _MiniMetric(
                      icon: Icons.military_tech_rounded,
                      value: '$badgesEarned/${allBadges.length}',
                      label: 'Badges',
                    ),""")
patch(home, """          onRest: () async {
            await store.markRestDay(today);
          },""", """          onRest: () async {
            await store.markRestDay(today);
            if (context.mounted) await celebrateNewBadges(context, store);
          },""")

# Workouts: a start time (for Early bird and Late night owl), kept when the
# date changes; new badges are shown after saving.
workout = 'lib/screens/strength_workout_screen.dart'
patch(workout, "import '../session_rpe.dart';\n", "import '../session_rpe.dart';\nimport '../widgets/badges_view.dart';\n")
patch(workout, """                    if (picked != null) setState(() => _date = picked);
                  },
                ),
""", """                    if (picked != null) {
                      setState(() => _date = DateTime(
                          picked.year, picked.month, picked.day, _date.hour, _date.minute));
                    }
                  },
                ),
                const SizedBox(height: 10),
                ListTile(
                  contentPadding:
                      const EdgeInsets.symmetric(horizontal: 12, vertical: 2),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: BorderSide(color: Theme.of(context).dividerColor),
                  ),
                  title: const Text('Start time'),
                  subtitle: Text(TimeOfDay.fromDateTime(_date).format(context)),
                  trailing: const Icon(Icons.schedule_rounded),
                  onTap: () async {
                    final picked = await showTimePicker(
                      context: context,
                      initialTime: TimeOfDay.fromDateTime(_date),
                    );
                    if (picked != null) {
                      setState(() => _date = DateTime(
                          _date.year, _date.month, _date.day, picked.hour, picked.minute));
                    }
                  },
                ),
""")
patch(workout, """    if (_editing) {
      await widget.store.updateWorkout(session);
    } else {
      await widget.store.addWorkout(session);
    }
    if (mounted) Navigator.pop(context);""", """    if (_editing) {
      await widget.store.updateWorkout(session);
    } else {
      await widget.store.addWorkout(session);
    }
    if (!mounted) return;
    // Back to the page below, then celebrate any new badge there.
    final navigator = Navigator.of(context);
    navigator.pop();
    celebrateNewBadges(navigator.context, widget.store);""")

activity = 'lib/screens/daily_activity_screen.dart'
patch(activity, "import '../models.dart';\n", "import '../models.dart';\nimport '../widgets/badges_view.dart';\n")
patch(activity, """        activeCalories: calories,
      ),
    );
    if (mounted) Navigator.pop(context);""", """        activeCalories: calories,
      ),
    );
    if (!mounted) return;
    final navigator = Navigator.of(context);
    navigator.pop();
    celebrateNewBadges(navigator.context, widget.store);""")

print('Applied v0.3.16 badges')
