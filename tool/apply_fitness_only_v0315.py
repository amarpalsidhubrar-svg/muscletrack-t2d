#!/usr/bin/env python3
"""v0.3.15 (Play version code 45): fitness-only, so a personal Play account
can publish it.

Google Play rejected v0.3.14: apps that declare medical features (Diseases
and Conditions Management, Medication and Treatment Management) can only be
published by organisation accounts. This version shows fitness features only:

- Home's "Health biometrics" card is now "Body measurements" with weight and
  body composition. Blood pressure, fasting blood sugar, HbA1c and
  cholesterol are no longer shown or offered in "Add a reading".
- The Medication log card is gone from Home, and weight and body-composition
  charts no longer mark medication changes.
- Nothing is deleted: older readings and medication entries stay in the
  database, hidden, so the features can come back under an organisation
  account. "Delete all app data" still removes everything.

Run after tool/apply_auto_session_rpe_v0314.py.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


pubspec = ROOT/'pubspec.yaml'
text = pubspec.read_text()
new = re.sub(r'^version:\s*.*$', 'version: 0.3.15+45', text, flags=re.M)
if new == text and 'version: 0.3.15+45' not in text:
    raise SystemExit('pubspec.yaml: no version line')
pubspec.write_text(new)

# The measurements shown in the app.
patch('lib/biometrics.dart',
      '  static const all = [weight, bloodPressure, fastingGlucose, hba1c, lipids, bodyComposition];\n',
      '  static const all = [weight, bloodPressure, fastingGlucose, hba1c, lipids, bodyComposition];\n\n'
      '  /// The measurements the app shows: fitness only. The others stay in the\n'
      '  /// database, hidden (Google Play lets only organisation accounts publish\n'
      '  /// apps with medical features).\n'
      '  static const shown = [weight, bodyComposition];\n')

card = 'lib/widgets/biometrics_card.dart'
# Both loops (the "Add a reading" sheet and the card's rows).
patch(card, 'for (final kind in BiometricKind.all)\n', 'for (final kind in BiometricKind.shown)\n', count=2)
patch(card, '/// Home: the latest of each health measurement, opening its trends.',
      '/// Home: the latest weight and body composition, opening their trends.')
patch(card, """                    const Icon(Icons.monitor_heart_outlined),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text(
                        'Health biometrics',""", """                    const Icon(Icons.monitor_weight_outlined),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text(
                        'Body measurements',""")

# No medication log on Home.
home = 'lib/screens/home_screen.dart'
patch(home, """        const SizedBox(height: 12),
        MedicationLogCard(store: store),
""", '')
patch(home, "import '../widgets/medication_card.dart';\n", '')

# No medication markers on the charts.
patch('lib/screens/biometric_detail_screen.dart', """        final meds = [
          for (final c in medicationChanges(widget.store.medications))
            if (!c.entry.takenOn.isBefore(DateTime(start.year, start.month, start.day))) c,
        ];""", """        // The medication log is hidden in this version, so no markers.
        const meds = <MedicationChange>[];""")

patch('lib/screens/about_screen.dart',
      "'Workout records, health measurements, your medication log and your local profile (name, age and gender) are stored on this Android device.",
      "'Workout records, body measurements and your local profile (name, age and gender) are stored on this Android device.")

# Tests that expected the medical features on Home.
bt = 'test/biometrics_test.dart'
patch(bt, """    expect(find.text('Health biometrics'), findsOneWidget);
    for (final title in ['Weight', 'Blood pressure', 'Fasting blood sugar', 'HbA1c', 'Cholesterol']) {
      expect(find.text(title), findsOneWidget);
    }
    expect(find.text('No readings yet'), findsNWidgets(6));""", """    expect(find.text('Body measurements'), findsOneWidget);
    for (final title in ['Weight', 'Body composition']) {
      expect(find.text(title), findsOneWidget);
    }
    for (final title in ['Blood pressure', 'Fasting blood sugar', 'HbA1c', 'Cholesterol']) {
      expect(find.text(title), findsNothing);
    }
    expect(find.text('No readings yet'), findsNWidgets(2));""")
patch(bt, """    expect(find.textContaining('82.4 kg · '), findsOneWidget);
    expect(find.text('No readings yet'), findsNWidgets(5));""", """    expect(find.textContaining('82.4 kg · '), findsOneWidget);
    expect(find.text('No readings yet'), findsNWidgets(1));""")
patch(bt, """    await tester.dragUntilVisible(find.text('LDL, HDL and non-HDL in mmol/L'),
        find.byType(SingleChildScrollView), const Offset(0, -100));
    await tester.tap(find.text('LDL, HDL and non-HDL in mmol/L'));""", """    expect(find.text('LDL, HDL and non-HDL in mmol/L'), findsNothing); // hidden
    const last = 'Body fat, muscle, bone, water, visceral fat and waist';
    await tester.dragUntilVisible(find.text(last), find.byType(SingleChildScrollView), const Offset(0, -100));
    await tester.tap(find.text(last));""")

# The hidden forms are still tested, opened directly instead of from Home.
patch(bt, "import 'package:muscletrack_t2d/screens/biometric_detail_screen.dart';\n",
      "import 'package:muscletrack_t2d/screens/biometric_detail_screen.dart';\n"
      "import 'package:muscletrack_t2d/screens/biometric_entry_screen.dart';\n")
patch(bt, "Future<void> _settle(WidgetTester tester) async {", """/// Opens a reading form from a page under it (Save goes back to that page).
Future<void> _openEntry(WidgetTester tester, _MemoryDb db, BiometricType type) async {
  await _pump(tester, db, (store) => Builder(
        builder: (context) => TextButton(
          onPressed: () => Navigator.push(
              context, MaterialPageRoute<void>(builder: (_) => BiometricEntryScreen(store: store, type: type))),
          child: const Text('Open form'),
        ),
      ));
  await tester.tap(find.text('Open form'));
  await tester.pumpAndSettle();
}

Future<void> _settle(WidgetTester tester) async {""")
for label, enum in (("Systolic / diastolic in mmHg", 'bloodPressure'), ("In % and mmol/mol", 'hba1c'),
                    ("LDL, HDL and non-HDL in mmol/L", 'lipids')):
    patch(bt, f"""    await _pump(tester, db, (store) => ListView(children: [HealthBiometricsCard(store: store)]));
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('{label}'));
    await tester.pumpAndSettle();
""", f"""    await _openEntry(tester, db, BiometricType.{enum});
""")
patch(bt, "    expect(find.textContaining('120/80 mmHg'), findsOneWidget);\n", '')
patch(bt, "    expect(find.textContaining('7.0% (53 mmol/mol)'), findsOneWidget);\n", '')

mt = 'test/medications_test.dart'
patch(mt, """    final chart = tester.widget<StrengthChart>(find.byType(StrengthChart));
    expect(chart.markers.map((m) => m.label), ['Started Metformin 500 mg', 'Changed Metformin to 1000 mg']);
    expect(find.text('Medications'), findsOneWidget);
    expect(find.textContaining('Started Metformin 500 mg'), findsOneWidget);
    expect(find.textContaining('Changed Metformin to 1000 mg'), findsOneWidget);
    expect(find.textContaining('Old one'), findsNothing); // before the period""", """    // v0.3.15 hides the medication log: the entries are kept, not shown.
    final chart = tester.widget<StrengthChart>(find.byType(StrengthChart));
    expect(chart.markers, isEmpty);
    expect(find.text('Medications'), findsNothing);
    expect(find.textContaining('Metformin'), findsNothing);
    expect(db.meds, hasLength(4));""")
patch(mt, "  testWidgets('weight trends mark medication changes', (tester) async {",
      "  testWidgets('weight trends no longer show medications', (tester) async {")

(ROOT/'test/fitness_only_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/biometrics.dart';
import 'package:muscletrack_t2d/medications.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/home_screen.dart';

class _MemoryDb extends AppDatabase {
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'Sam Lee', age: 30, gender: 'Others');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
  @override
  Future<List<BiometricReading>> loadBiometrics() async => [
        BiometricReading(id: 1, type: BiometricType.weight, measuredAt: DateTime(2026, 12, 1), v1: 82),
        BiometricReading(id: 2, type: BiometricType.bloodPressure, measuredAt: DateTime(2026, 12, 1), v1: 120, v2: 80),
      ];
  @override
  Future<List<MedicationEntry>> loadMedications() async =>
      [MedicationEntry(name: 'Something', dose: '1 mg', takenOn: DateTime(2026, 12, 1))];
}

void main() {
  test('only weight and body composition are shown', () {
    expect(BiometricKind.shown, [BiometricKind.weight, BiometricKind.bodyComposition]);
    expect(BiometricKind.all, hasLength(6)); // the others are kept, hidden
  });

  testWidgets('Home shows body measurements, no medical features', (tester) async {
    tester.view.physicalSize = const Size(1200, 9000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: HomeScreen(store: store))));
    await tester.pump();
    expect(find.text('Body measurements'), findsOneWidget);
    expect(find.text('Weight'), findsOneWidget);
    expect(find.text('Body composition'), findsOneWidget);
    for (final hidden in ['Health biometrics', 'Blood pressure', 'Fasting blood sugar', 'HbA1c', 'Cholesterol', 'Medication log']) {
      expect(find.text(hidden), findsNothing, reason: hidden);
    }
    // Saved data is kept, just not shown.
    expect(store.medications, hasLength(1));
    expect(store.biometrics.where((r) => r.type == BiometricType.bloodPressure), hasLength(1));
    expect(tester.takeException(), isNull);
  });
}
""")
print('Applied v0.3.15 fitness-only')
