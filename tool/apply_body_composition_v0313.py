#!/usr/bin/env python3
"""v0.3.13: body composition in Health biometrics.

For users with a body composition scale or scanner: one "Body composition"
reading holds any of
  body fat (%), muscle mass (kg), bone mass (kg), body water (%),
  visceral fat rating (1-59) and waist circumference (cm).
Its trends page charts one measure at a time (chips pick which), so every
chart has a single unit.

Database v7 adds columns v4-v6 to the biometrics table.

Run after tool/apply_version_v0313.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


bio = 'lib/biometrics.dart'
patch(bio, "  lipids('lipids');\n", "  lipids('lipids'),\n  bodyComposition('body_composition');\n")
patch(bio, '''///   cholesterol: v1 LDL, v2 HDL, v3 non-HDL (mmol/L), any may be empty
''', '''///   cholesterol: v1 LDL, v2 HDL, v3 non-HDL (mmol/L), any may be empty
///   body composition: v1 body fat %, v2 muscle kg, v3 bone kg,
///     v4 body water %, v5 visceral fat rating, v6 waist cm, any may be empty
''')
patch(bio, '''  final double? v3;

  const BiometricReading({''', '''  final double? v3;
  final double? v4;
  final double? v5;
  final double? v6;

  const BiometricReading({''')
patch(bio, '''    this.v3,
  });''', '''    this.v3,
    this.v4,
    this.v5,
    this.v6,
  });''')
patch(bio, '  List<double?> get values => [v1, v2, v3];', '  List<double?> get values => [v1, v2, v3, v4, v5, v6];')
patch(bio, "        'v3': v3,\n      };", "        'v3': v3,\n        'v4': v4,\n        'v5': v5,\n        'v6': v6,\n      };")
patch(bio, "      v3: (map['v3'] as num?)?.toDouble(),\n    );", """      v3: (map['v3'] as num?)?.toDouble(),
      v4: (map['v4'] as num?)?.toDouble(),
      v5: (map['v5'] as num?)?.toDouble(),
      v6: (map['v6'] as num?)?.toDouble(),
    );""")
patch(bio, '        v3: v3,\n      );', '        v3: v3,\n        v4: v4,\n        v5: v5,\n        v6: v6,\n      );')
patch(bio, '''  final int decimals;

  const BiometricField(this.label, this.unit, this.min, this.max, this.decimals);

  String format(double v) => v.toStringAsFixed(decimals);

  String withUnit(double v) => unit == '%' ? '${format(v)}%' : '${format(v)} $unit';''', '''  final int decimals;

  /// Shorter name for summaries, e.g. "Muscle" for "Muscle mass".
  final String? short;

  const BiometricField(this.label, this.unit, this.min, this.max, this.decimals, {this.short});

  String format(double v) => v.toStringAsFixed(decimals);

  String withUnit(double v) =>
      unit.isEmpty ? format(v) : (unit == '%' ? '${format(v)}%' : '${format(v)} $unit');''')
patch(bio, '''  final StatsPeriod defaultPeriod;

  const BiometricKind({''', '''  final StatsPeriod defaultPeriod;

  /// The values have different units, so the trends page charts one at a time.
  final bool chartEachField;

  const BiometricKind({''')
patch(bio, '''    this.defaultPeriod = StatsPeriod.month1,
  });''', '''    this.defaultPeriod = StatsPeriod.month1,
    this.chartEachField = false,
  });''')
patch(bio, '''  static const all = [weight, bloodPressure, fastingGlucose, hba1c, lipids];''', '''  static const bodyComposition = BiometricKind(
    type: BiometricType.bodyComposition,
    title: 'Body composition',
    subtitle: 'Body fat, muscle, bone, water, visceral fat and waist',
    unit: '',
    fields: [
      BiometricField('Body fat', '%', 2, 75, 1),
      BiometricField('Muscle mass', 'kg', 5, 150, 1, short: 'Muscle'),
      BiometricField('Bone mass', 'kg', 0.5, 10, 1, short: 'Bone'),
      BiometricField('Body water', '%', 20, 80, 1, short: 'Water'),
      BiometricField('Visceral fat rating', '', 1, 59, 0, short: 'Visceral fat'),
      BiometricField('Waist circumference', 'cm', 40, 250, 1, short: 'Waist'),
    ],
    needsAll: false,
    defaultPeriod: StatsPeriod.month6,
    chartEachField: true,
  );

  static const all = [weight, bloodPressure, fastingGlucose, hba1c, lipids, bodyComposition];''')
patch(bio, '''        return '${parts.join(' · ')} mmol/L';
''', '''        return '${parts.join(' · ')} mmol/L';
      case BiometricType.bodyComposition:
        return [
          for (var i = 0; i < fields.length; i++)
            if (r.values[i] != null)
              '${fields[i].short ?? fields[i].label} ${fields[i].withUnit(r.values[i]!)}',
        ].join(' · ');
''')

# --- Database v7 -----------------------------------------------------------------------------
db = 'lib/app_database.dart'
patch(db, '      v3 REAL\n    )\n', '      v3 REAL,\n      v4 REAL,\n      v5 REAL,\n      v6 REAL\n    )\n')
patch(db, '      version: 6,\n', '      version: 7,\n')
patch(db, '''        if (oldVersion < 6) {
          await db.execute(_biometricsTable);
        }
''', '''        if (oldVersion < 6) {
          await db.execute(_biometricsTable);
        }
        if (oldVersion < 7) {
          // A v6 biometrics table has only v1-v3.
          final columns = {
            for (final c in await db.rawQuery('PRAGMA table_info(biometrics)')) c['name'] as String,
          };
          for (final c in ['v4', 'v5', 'v6']) {
            if (!columns.contains(c)) {
              await db.execute('ALTER TABLE biometrics ADD COLUMN $c REAL');
            }
          }
        }
''')

# --- Form ------------------------------------------------------------------------------------
entry = 'lib/screens/biometric_entry_screen.dart'
patch(entry, '''      v3: values.length > 2 ? values[2] : null,
    ));''', '''      v3: values.length > 2 ? values[2] : null,
      v4: values.length > 3 ? values[3] : null,
      v5: values.length > 4 ? values[4] : null,
      v6: values.length > 5 ? values[5] : null,
    ));''')
patch(entry, '''            if (widget.type == BiometricType.lipids)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Text(
                  'Copy the values from your pathology report. Leave any you don\\'t have blank.',
                  style: muted,
                ),
              ),''', '''            if (widget.type == BiometricType.lipids || widget.type == BiometricType.bodyComposition)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Text(
                  widget.type == BiometricType.lipids
                      ? 'Copy the values from your pathology report. Leave any you don\\'t have blank.'
                      : 'Copy the values from your body composition scale or scan. '
                          'Leave any it doesn\\'t measure blank.',
                  style: muted,
                ),
              ),''')

# --- Trends page: one measure per chart ---------------------------------------------------------
detail = 'lib/screens/biometric_detail_screen.dart'
patch(detail, '''  late StatsPeriod _period = _kind.defaultPeriod;
''', '''  late StatsPeriod _period = _kind.defaultPeriod;

  /// The measure charted when [BiometricKind.chartEachField].
  int _field = 0;
''')
patch(detail, '''        final series = <ChartSeries>[
          for (var i = 0; i < _kind.fields.length; i++)
            if (inPeriod.any((r) => r.values[i] != null))
              ChartSeries(_kind.fields[i].label, seriesColor(context, i), [
                for (final r in inPeriod)
                  if (r.values[i] != null) (r.measuredAt, r.values[i]!),
              ]),
        ];
''', '''        final withData = [
          for (var i = 0; i < _kind.fields.length; i++)
            if (inPeriod.any((r) => r.values[i] != null)) i,
        ];
        final shown = _kind.chartEachField && withData.isNotEmpty
            ? [withData.contains(_field) ? _field : withData.first]
            : withData;
        final series = <ChartSeries>[
          for (final i in shown)
            ChartSeries(_kind.fields[i].label, seriesColor(context, _kind.chartEachField ? 0 : i), [
              for (final r in inPeriod)
                if (r.values[i] != null) (r.measuredAt, r.values[i]!),
            ]),
        ];
        final chartField = _kind.chartEachField && shown.isNotEmpty ? _kind.fields[shown.first] : null;
        final chartUnit = chartField?.unit ?? _kind.unit;
        final chartTitle = chartField == null
            ? '${_kind.title} (${_kind.unit})'
            : (chartField.unit.isEmpty ? chartField.label : '${chartField.label} (${chartField.unit})');
''')
patch(detail, '''                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('${_kind.title} (${_kind.unit})',
                                style: const TextStyle(fontWeight: FontWeight.w800)),''', '''                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            if (_kind.chartEachField && withData.length > 1) ...[
                              Wrap(
                                spacing: 6,
                                runSpacing: 6,
                                children: [
                                  for (final i in withData)
                                    ChoiceChip(
                                      label: Text(_kind.fields[i].short ?? _kind.fields[i].label),
                                      selected: shown.first == i,
                                      onSelected: (_) => setState(() => _field = i),
                                    ),
                                ],
                              ),
                              const SizedBox(height: 12),
                            ],
                            Text(chartTitle, style: const TextStyle(fontWeight: FontWeight.w800)),''')
patch(detail, '''                              unit: _kind.unit,
''', '''                              unit: chartUnit,
''')
patch(detail, '''                  fontSize: widget.type == BiometricType.lipids ? 20 : 26,''',
      '''                  fontSize: widget.type == BiometricType.lipids ||
                          widget.type == BiometricType.bodyComposition
                      ? 20
                      : 26,''')

chart = 'lib/widgets/strength_chart.dart'
patch(chart, """    unit == '%' ? '${formatKg(v)}%' : '${formatKg(v)} $unit';""",
      """    unit.isEmpty ? formatKg(v) : (unit == '%' ? '${formatKg(v)}%' : '${formatKg(v)} $unit');""")

card = 'lib/widgets/biometrics_card.dart'
patch(card, '      BiometricType.lipids => Icons.biotech_outlined,\n',
      '      BiometricType.lipids => Icons.biotech_outlined,\n      BiometricType.bodyComposition => Icons.pie_chart_outline_rounded,\n')

# --- Tests ---------------------------------------------------------------------------------------
# Readings now hold six values and there are six measurements.
bt = 'test/biometrics_test.dart'
patch(bt, "    expect(back.values, [128, 82, null]);", "    expect(back.values.take(3), [128, 82, null]);")
patch(bt, "    expect(find.text('No readings yet'), findsNWidgets(5));", "    expect(find.text('No readings yet'), findsNWidgets(6));")
patch(bt, "    expect(find.text('No readings yet'), findsNWidgets(4));", "    expect(find.text('No readings yet'), findsNWidgets(5));")
patch(bt, "    expect(db.readings.single.values, [120, 80, null]);", "    expect(db.readings.single.values.take(3), [120, 80, null]);")
patch(bt, "    expect(db.readings.single.values, [null, 1.3, null]);", "    expect(db.readings.single.values.take(3), [null, 1.3, null]);")

(ROOT/'test/body_composition_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/biometrics.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/biometric_detail_screen.dart';
import 'package:muscletrack_t2d/widgets/biometrics_card.dart';

class _MemoryDb extends AppDatabase {
  final readings = <BiometricReading>[];
  var _next = 1;
  _MemoryDb([List<BiometricReading> initial = const []]) {
    for (final r in initial) {
      readings.add(r.withId(_next++));
    }
  }
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'AS');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
  @override
  Future<List<BiometricReading>> loadBiometrics() async =>
      [...readings]..sort((a, b) => a.measuredAt.compareTo(b.measuredAt));
  @override
  Future<int> saveBiometric(BiometricReading reading) async {
    readings.add(reading.withId(_next));
    return _next++;
  }
}

Future<void> _pump(WidgetTester tester, Widget Function(AppStore) page, _MemoryDb db) async {
  tester.view.physicalSize = const Size(1200, 3200);
  tester.view.devicePixelRatio = 2.0;
  addTearDown(tester.view.reset);
  final store = AppStore(db);
  await tester.runAsync(store.load);
  await tester.pumpWidget(MaterialApp(home: Scaffold(body: page(store))));
  await tester.pump();
}

void main() {
  test('body composition keeps six values and summarises the ones entered', () {
    final r = BiometricReading(
      type: BiometricType.bodyComposition,
      measuredAt: DateTime(2026, 12, 8),
      v1: 24.1, v2: 58.2, v4: 55.0, v5: 9, v6: 92.5,
    );
    final back = BiometricReading.tryFromMap({...r.toMap(), 'id': 1})!;
    expect(back.values, [24.1, 58.2, null, 55.0, 9, 92.5]);
    expect(BiometricKind.bodyComposition.summary(back),
        'Body fat 24.1% · Muscle 58.2 kg · Water 55.0% · Visceral fat 9 · Waist 92.5 cm');
    expect(BiometricKind.all.last, BiometricKind.bodyComposition);
  });

  testWidgets('a scan is entered in one form', (tester) async {
    final db = _MemoryDb();
    await _pump(tester, (store) => ListView(children: [HealthBiometricsCard(store: store)]), db);
    expect(find.text('Body composition'), findsOneWidget);
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Body fat, muscle, bone, water, visceral fat and waist').last);
    await tester.pumpAndSettle();
    expect(find.textContaining('body composition scale'), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField, 'Body fat'), '24.1');
    await tester.enterText(find.widgetWithText(TextFormField, 'Visceral fat rating'), '9');
    await tester.enterText(find.widgetWithText(TextFormField, 'Waist circumference'), '300');
    await tester.tap(find.text('Save reading'));
    await tester.pump();
    expect(find.text('Enter 40.0 to 250.0 cm'), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField, 'Waist circumference'), '92.5');
    await tester.tap(find.text('Save reading'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pumpAndSettle();
    expect(db.readings.single.values, [24.1, null, null, null, 9, 92.5]);
    expect(find.textContaining('Body fat 24.1% · Visceral fat 9 · Waist 92.5 cm'), findsOneWidget);
  });

  testWidgets('the trends page charts one measure at a time', (tester) async {
    final now = DateTime.now();
    final db = _MemoryDb([
      BiometricReading(type: BiometricType.bodyComposition, measuredAt: now.subtract(const Duration(days: 40)), v1: 26.0, v2: 56.0, v6: 96),
      BiometricReading(type: BiometricType.bodyComposition, measuredAt: now.subtract(const Duration(days: 1)), v1: 24.0, v2: 57.5, v6: 93),
    ]);
    await _pump(tester, (store) => BiometricDetailScreen(store: store, type: BiometricType.bodyComposition), db);
    expect(find.text('Body fat (%)'), findsOneWidget);
    expect(find.text('26.0 to 24.0% (−2.0)'), findsOneWidget);
    for (final chip in ['Body fat', 'Muscle', 'Waist']) {
      expect(find.widgetWithText(ChoiceChip, chip), findsOneWidget);
    }
    await tester.tap(find.widgetWithText(ChoiceChip, 'Muscle'));
    await tester.pump();
    expect(find.text('Muscle mass (kg)'), findsOneWidget);
    expect(find.text('56.0 to 57.5 kg (+1.5)'), findsOneWidget);
    await tester.tap(find.widgetWithText(ChoiceChip, 'Waist'));
    await tester.pump();
    expect(find.text('Waist circumference (cm)'), findsOneWidget);
  });
}
""")

print('Applied v0.3.13 body composition')
