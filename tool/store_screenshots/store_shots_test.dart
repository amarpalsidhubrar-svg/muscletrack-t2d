// Play Store phone screenshots (1080 x 1920) with sample data.
// Run: SHOT_DIR=... flutter test test/store_shots_test.dart --update-goldens
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/appearance.dart';
import 'package:muscletrack_t2d/avatar.dart';
import 'package:muscletrack_t2d/avatar_portraits.dart';
import 'package:muscletrack_t2d/biometrics.dart';
import 'package:muscletrack_t2d/main.dart';
import 'package:muscletrack_t2d/medications.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/avatar_editor_screen.dart';
import 'package:muscletrack_t2d/screens/biometric_detail_screen.dart';
import 'package:muscletrack_t2d/screens/body_progress_screen.dart';
import 'package:muscletrack_t2d/screens/calendar_screen.dart';
import 'package:muscletrack_t2d/screens/muscle_strength_screen.dart';
import 'package:muscletrack_t2d/screens/strength_workout_screen.dart';
import 'package:muscletrack_t2d/strength_progress.dart';
import 'package:muscletrack_t2d/theme_controller.dart';
import 'package:shared_preferences/shared_preferences.dart';

final _now = DateTime.now();
DateTime _day(int ago, [int hour = 18]) => DateTime(_now.year, _now.month, _now.day - ago, hour);

class _Db extends AppDatabase {
  final List<WorkoutSession> w;
  final List<BiometricReading> b;
  final List<MedicationEntry> m;
  final List<DailyActivity> a;
  _Db(this.w, this.b, this.m, this.a);
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'Alex', age: 34, gender: 'Male');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => w;
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => a;
  @override
  Future<List<BiometricReading>> loadBiometrics() async => b;
  @override
  Future<List<MedicationEntry>> loadMedications() async => m;
}

/// Push / pull / legs, three times a week for 16 weeks, slowly getting stronger.
List<WorkoutSession> _workouts() {
  const plans = {
    'push': [('Bench press', 60.0, 8), ('Incline dumbbell press', 22.0, 10), ('Pectoral fly', 40.0, 12), ('Overhead press', 35.0, 8), ('Triceps pushdown', 25.0, 12)],
    'pull': [('Lat pulldown', 55.0, 10), ('Barbell row', 50.0, 8), ('Face pull', 20.0, 15), ('Barbell curl', 25.0, 10)],
    'legs': [('Back squat', 80.0, 6), ('Bulgarian split squat', 16.0, 10), ('Romanian deadlift', 70.0, 8), ('Standing calf raise', 60.0, 12)],
  };
  final out = <WorkoutSession>[];
  var id = 1;
  final rnd = math.Random(4);
  for (var ago = 112; ago >= 1; ago--) {
    final dow = _day(ago).weekday; // Mon=1
    final plan = switch (dow) { 1 => 'push', 3 => 'pull', 5 => 'legs', 6 => 'push', _ => null };
    if (plan == null || (ago > 21 && rnd.nextDouble() < .15)) {
      if (ago <= 14) {
        out.add(WorkoutSession(id: id++, date: DateTime(_day(ago).year, _day(ago).month, _day(ago).day), workoutType: 'Rest Day', durationMin: 0, source: 'Rest Day', notes: 'Recovery day'));
      }
      continue;
    }
    final gain = 1 + (112 - ago) / 112 * .18;
    final sets = <ExerciseSetRecord>[];
    for (final (name, base, reps) in plans[plan]!) {
      for (var s = 1; s <= 3; s++) {
        final kg = (base * gain / 2.5).round() * 2.5;
        sets.add(ExerciseSetRecord(exerciseName: name, setNumber: s, reps: reps - (s == 3 ? 1 : 0), weightKg: kg, rpe: 6 + s + (rnd.nextDouble() < .3 ? 1 : 0)));
      }
    }
    out.add(WorkoutSession(id: id++, date: _day(ago), workoutType: 'Strength', durationMin: 50 + rnd.nextInt(20), met: 5.0, source: 'Manual entry', sets: sets));
  }
  out.sort((a, b) => b.date.compareTo(a.date));
  return out;
}

List<BiometricReading> _biometrics() {
  final out = <BiometricReading>[];
  final rnd = math.Random(2);
  for (var ago = 180; ago >= 0; ago -= 3) {
    final t = (180 - ago) / 180;
    out.add(BiometricReading(type: BiometricType.weight, measuredAt: _day(ago, 7), v1: double.parse((92 - 6.2 * t + rnd.nextDouble() * .8 - .4).toStringAsFixed(1))));
  }
  for (var ago = 175; ago >= 0; ago -= 7) {
    final t = (180 - ago) / 180;
    out.add(BiometricReading(type: BiometricType.bloodPressure, measuredAt: _day(ago, 8), v1: (134 - 12 * t + rnd.nextInt(5)).roundToDouble(), v2: (86 - 7 * t + rnd.nextInt(4)).roundToDouble(), v3: (72 - 6 * t).roundToDouble()));
    out.add(BiometricReading(type: BiometricType.bodyComposition, measuredAt: _day(ago, 7), v1: double.parse((26 - 4.5 * t).toStringAsFixed(1)), v2: double.parse((63 + 1.6 * t).toStringAsFixed(1)), v3: 3.2, v4: double.parse((53 + 2 * t).toStringAsFixed(1)), v5: (11 - 2 * t).roundToDouble(), v6: double.parse((101 - 6 * t).toStringAsFixed(1))));
  }
  for (var ago = 170; ago >= 0; ago -= 14) {
    final t = (180 - ago) / 180;
    out.add(BiometricReading(type: BiometricType.fastingGlucose, measuredAt: _day(ago, 7), v1: double.parse((5.8 - .5 * t).toStringAsFixed(1))));
  }
  out.add(BiometricReading(type: BiometricType.hba1c, measuredAt: _day(150, 9), v1: 5.9));
  out.add(BiometricReading(type: BiometricType.hba1c, measuredAt: _day(60, 9), v1: 5.6));
  out.add(BiometricReading(type: BiometricType.lipids, measuredAt: _day(150, 9), v1: 3.4, v2: 1.1, v3: 4.0));
  out.add(BiometricReading(type: BiometricType.lipids, measuredAt: _day(60, 9), v1: 2.9, v2: 1.3, v3: 3.5));
  return out;
}

List<MedicationEntry> _medications() => [
      MedicationEntry(name: 'Creatine', dose: '5 g', takenOn: _day(120, 8)),
      MedicationEntry(name: 'Vitamin D', dose: '1000 IU', takenOn: _day(90, 8)),
      MedicationEntry(name: 'Vitamin D', dose: '2000 IU', takenOn: _day(30, 8)),
    ];

List<DailyActivity> _activity() => [
      for (var ago = 0; ago < 30; ago++)
        DailyActivity(
          date: DateTime(_day(ago).year, _day(ago).month, _day(ago).day),
          steps: ago == 0 ? 8432 : 6500 + (ago * 937) % 5200,
          activeMinutes: ago == 0 ? 54 : 30 + (ago * 13) % 45,
          activeCalories: ago == 0 ? 412 : 250 + (ago * 41) % 300,
        ),
    ];

Future<void> _font(String family, List<String> paths) async {
  final loader = FontLoader(family);
  for (final p in paths) {
    loader.addFont(Future.value(ByteData.view(File(p).readAsBytesSync().buffer)));
  }
  await loader.load();
}

Future<void> _frames(WidgetTester tester, [int n = 10]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
}

void main() {
  final dir = Platform.environment['SHOT_DIR']!;
  final fonts = '${Platform.environment['FLUTTER_ROOT']}/bin/cache/artifacts/material_fonts';
  setUpAll(() async {
    await _font('Roboto', ['$fonts/Roboto-Regular.ttf', '$fonts/Roboto-Medium.ttf', '$fonts/Roboto-Bold.ttf', '$fonts/Roboto-Black.ttf']);
    await _font('MaterialIcons', ['$fonts/MaterialIcons-Regular.otf']);
    await _font('NotoColorEmoji', [Platform.environment['EMOJI_FONT']!]);
  });

  Future<AppStore> setUp(WidgetTester tester, {bool dark = false}) async {
    SharedPreferences.setMockInitialValues({'muscletrack_dark_mode': dark});
    await ThemeController.instance.load();
    if (dark != ThemeController.instance.isDark) await ThemeController.instance.toggle();
    await AppearanceController.instance.reset();
    tester.view.physicalSize = const Size(1080, 1920);
    tester.view.devicePixelRatio = 2.625;
    addTearDown(tester.view.reset);
    final avatar = AvatarSpec({'style': 1, 'portrait': 3});
    await tester.runAsync(() async {
      await AvatarController.instance.save(avatar);
      await PortraitRenderer.render(avatar.portraitLook);
    });
    final store = AppStore(_Db(_workouts(), _biometrics(), _medications(), _activity()));
    await tester.runAsync(store.load);
    return store;
  }

  Future<void> shot(WidgetTester tester, String name) async {
    await _frames(tester, 6);
    await expectLater(find.byType(MaterialApp).first, matchesGoldenFile('$dir/$name.png'));
  }

  Future<void> push(WidgetTester tester, Widget screen) async {
    tester.state<NavigatorState>(find.byType(Navigator).first).push(MaterialPageRoute<void>(builder: (_) => screen));
    await _frames(tester, 14);
  }

  Future<void> precache(WidgetTester tester, List<String> assets) async {
    final ctx = tester.element(find.byType(Scaffold).last);
    await tester.runAsync(() async {
      for (final a in assets) {
        await precacheImage(AssetImage(a), ctx);
      }
    });
    await _frames(tester, 4);
  }

  testWidgets('store screenshots', (tester) async {
    debugDisableShadows = false; // real shadows, not test outlines
    addTearDown(() => debugDisableShadows = true);
    final store = await setUp(tester);
    await tester.pumpWidget(MuscleTrackApp(store: store));
    await _frames(tester, 16);
    await shot(tester, '1_home');

    // 2: a workout with sets and RPE
    await push(tester, StrengthWorkoutScreen(store: store, existing: store.workouts.firstWhere((w) => w.sets.any((s) => s.exerciseName == 'Bench press'))));
    final bench = find.text('Bench press');
    await tester.scrollUntilVisible(bench, 300,
        scrollable: find.descendant(of: find.byType(StrengthWorkoutScreen), matching: find.byType(Scrollable)).first);
    Scrollable.ensureVisible(tester.element(bench.first), alignment: .04);
    await _frames(tester, 6);
    await shot(tester, '2_workout');
    Navigator.of(tester.element(find.byType(StrengthWorkoutScreen))).pop();
    await _frames(tester, 14);

    // 3: body progress heat map
    await push(tester, BodyProgressScreen(store: store));
    await precache(tester, ['assets/bodymap/front.webp', 'assets/bodymap/back.webp']);
    await shot(tester, '3_body_progress');
    Navigator.of(tester.element(find.byType(BodyProgressScreen))).pop();
    await _frames(tester, 14);

    // 4: strength chart for chest
    await push(tester, MuscleStrengthScreen(store: store, muscle: 'Chest', period: StatsPeriod.month6));
    await shot(tester, '4_strength_chart');
    Navigator.of(tester.element(find.byType(MuscleStrengthScreen))).pop();
    await _frames(tester, 14);

    // 5: weight trend with supplement markers
    await push(tester, BiometricDetailScreen(store: store, type: BiometricType.weight));
    await tester.tap(find.text('6 months').first);
    await _frames(tester, 8);
    await shot(tester, '5_weight');
    Navigator.of(tester.element(find.byType(BiometricDetailScreen))).pop();
    await _frames(tester, 14);

    // 6: training calendar
    await push(tester, CalendarScreen(store: store));
    await shot(tester, '6_calendar');
    Navigator.of(tester.element(find.byType(CalendarScreen))).pop();
    await _frames(tester, 14);

    // 7: 3D portrait avatars
    await push(tester, const AvatarEditorScreen());
    await precache(tester, [for (final p in portraits) p.imageAsset]);
    await tester.runAsync(() async {
      final ctx = tester.element(find.byType(AvatarEditorScreen));
      for (final p in portraits) {
        await precacheImage(ResizeImage(AssetImage(p.imageAsset), width: 192), ctx);
      }
    });
    await _frames(tester, 4);
    await shot(tester, '7_avatar');
    Navigator.of(tester.element(find.byType(AvatarEditorScreen))).pop();
    await _frames(tester, 14);
  });

  testWidgets('night mode screenshot', (tester) async {
    debugDisableShadows = false;
    addTearDown(() => debugDisableShadows = true);
    final store = await setUp(tester, dark: true);
    await tester.pumpWidget(MuscleTrackApp(store: store));
    await _frames(tester, 16);
    final home = find.byType(Scrollable).first;
    await tester.scrollUntilVisible(find.text('Health biometrics'), 300, scrollable: home);
    Scrollable.ensureVisible(tester.element(find.text('Health biometrics')), alignment: .05);
    await shot(tester, '8_night_health');
  });
}
