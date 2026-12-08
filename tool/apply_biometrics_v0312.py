#!/usr/bin/env python3
"""v0.3.12: health biometrics.

A "Health biometrics" card on Home records measurements the user enters,
in Australian metric units:
  - weight (kg)
  - blood pressure (systolic / diastolic, mmHg)
  - fasting blood sugar (mmol/L)
  - HbA1c (%, shown with mmol/mol; either can be entered)
  - cholesterol: LDL, HDL and non-HDL (mmol/L)
Each opens a trends page with the latest reading, the change over a chosen
period (1 week to 10 years), a chart and the list of readings, which can be
edited or deleted.

MuscleTrack only records and charts the values. It does not interpret them
(no target ranges, flags or advice), and says so on each trends page.

Readings are stored on the device (database v6 adds a biometrics table) and
are removed by "Delete all app data".

Run after tool/apply_strength_chart_v0312.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


# --- Model and units ---------------------------------------------------------------------
(ROOT/'lib/biometrics.dart').write_text(r'''import 'strength_progress.dart';

enum BiometricType {
  weight('weight'),
  bloodPressure('blood_pressure'),
  fastingGlucose('fasting_glucose'),
  hba1c('hba1c'),
  lipids('lipids');

  final String key;
  const BiometricType(this.key);

  static BiometricType? fromKey(String key) {
    for (final type in values) {
      if (type.key == key) return type;
    }
    return null;
  }
}

/// One measurement. The values depend on the type:
///   weight: v1 kg
///   blood pressure: v1 systolic, v2 diastolic (mmHg)
///   fasting blood sugar: v1 mmol/L
///   HbA1c: v1 %
///   cholesterol: v1 LDL, v2 HDL, v3 non-HDL (mmol/L), any may be empty
class BiometricReading {
  final int? id;
  final BiometricType type;
  final DateTime measuredAt;
  final double? v1;
  final double? v2;
  final double? v3;

  const BiometricReading({
    this.id,
    required this.type,
    required this.measuredAt,
    this.v1,
    this.v2,
    this.v3,
  });

  List<double?> get values => [v1, v2, v3];

  Map<String, Object?> toMap() => {
        if (id != null) 'id': id,
        'type': type.key,
        'measured_at': measuredAt.toIso8601String(),
        'v1': v1,
        'v2': v2,
        'v3': v3,
      };

  /// Null for a row of a type this version doesn't know.
  static BiometricReading? tryFromMap(Map<String, Object?> map) {
    final type = BiometricType.fromKey(map['type'] as String? ?? '');
    final at = DateTime.tryParse(map['measured_at'] as String? ?? '');
    if (type == null || at == null) return null;
    return BiometricReading(
      id: map['id'] as int?,
      type: type,
      measuredAt: at,
      v1: (map['v1'] as num?)?.toDouble(),
      v2: (map['v2'] as num?)?.toDouble(),
      v3: (map['v3'] as num?)?.toDouble(),
    );
  }

  BiometricReading withId(int newId) => BiometricReading(
        id: newId,
        type: type,
        measuredAt: measuredAt,
        v1: v1,
        v2: v2,
        v3: v3,
      );
}

/// One value on a form, with the range accepted (to catch typing slips;
/// not a judgement about the value).
class BiometricField {
  final String label;
  final String unit;
  final double min;
  final double max;
  final int decimals;

  const BiometricField(this.label, this.unit, this.min, this.max, this.decimals);

  String format(double v) => v.toStringAsFixed(decimals);

  String withUnit(double v) => unit == '%' ? '${format(v)}%' : '${format(v)} $unit';
}

/// HbA1c entered in mmol/mol (IFCC).
const hba1cMmolMolField = BiometricField('HbA1c', 'mmol/mol', 9, 195, 0);

/// IFCC mmol/mol from NGSP % (NGSP = 0.09148 × IFCC + 2.152).
double hba1cToMmolMol(double percent) => (percent - 2.152) / 0.09148;

double hba1cToPercent(double mmolMol) => mmolMol * 0.09148 + 2.152;

class BiometricKind {
  final BiometricType type;
  final String title;
  final String subtitle;
  final String unit;
  final List<BiometricField> fields;

  /// Every value is needed (blood pressure); otherwise at least one.
  final bool needsAll;
  final StatsPeriod defaultPeriod;

  const BiometricKind({
    required this.type,
    required this.title,
    required this.subtitle,
    required this.unit,
    required this.fields,
    this.needsAll = true,
    this.defaultPeriod = StatsPeriod.month1,
  });

  static const weight = BiometricKind(
    type: BiometricType.weight,
    title: 'Weight',
    subtitle: 'Body weight in kg',
    unit: 'kg',
    fields: [BiometricField('Weight', 'kg', 20, 400, 1)],
  );
  static const bloodPressure = BiometricKind(
    type: BiometricType.bloodPressure,
    title: 'Blood pressure',
    subtitle: 'Systolic / diastolic in mmHg',
    unit: 'mmHg',
    fields: [
      BiometricField('Systolic', 'mmHg', 50, 300, 0),
      BiometricField('Diastolic', 'mmHg', 30, 200, 0),
    ],
  );
  static const fastingGlucose = BiometricKind(
    type: BiometricType.fastingGlucose,
    title: 'Fasting blood sugar',
    subtitle: 'Blood glucose in mmol/L',
    unit: 'mmol/L',
    fields: [BiometricField('Fasting blood sugar', 'mmol/L', 1, 40, 1)],
  );
  static const hba1c = BiometricKind(
    type: BiometricType.hba1c,
    title: 'HbA1c',
    subtitle: 'In % and mmol/mol',
    unit: '%',
    fields: [BiometricField('HbA1c', '%', 3, 20, 1)],
    defaultPeriod: StatsPeriod.year5,
  );
  static const lipids = BiometricKind(
    type: BiometricType.lipids,
    title: 'Cholesterol',
    subtitle: 'LDL, HDL and non-HDL in mmol/L',
    unit: 'mmol/L',
    fields: [
      BiometricField('LDL', 'mmol/L', 0.1, 20, 1),
      BiometricField('HDL', 'mmol/L', 0.1, 10, 1),
      BiometricField('Non-HDL', 'mmol/L', 0.1, 25, 1),
    ],
    needsAll: false,
    defaultPeriod: StatsPeriod.year5,
  );

  static const all = [weight, bloodPressure, fastingGlucose, hba1c, lipids];

  static BiometricKind of(BiometricType type) => all.firstWhere((k) => k.type == type);

  /// e.g. "82.4 kg", "128/82 mmHg", "6.5% (48 mmol/mol)",
  /// "LDL 2.6 · HDL 1.3 mmol/L".
  String summary(BiometricReading r) {
    switch (type) {
      case BiometricType.bloodPressure:
        return '${fields[0].format(r.v1 ?? 0)}/${fields[1].format(r.v2 ?? 0)} mmHg';
      case BiometricType.hba1c:
        final p = r.v1 ?? 0;
        return '${fields[0].format(p)}% (${hba1cToMmolMol(p).round()} mmol/mol)';
      case BiometricType.lipids:
        final parts = [
          for (var i = 0; i < fields.length; i++)
            if (r.values[i] != null) '${fields[i].label} ${fields[i].format(r.values[i]!)}',
        ];
        return '${parts.join(' · ')} mmol/L';
      case BiometricType.weight:
      case BiometricType.fastingGlucose:
        return fields[0].withUnit(r.v1 ?? 0);
    }
  }
}

/// An error for the text typed into [field], or null when it is fine.
String? checkBiometricValue(BiometricField field, String text, {required bool required}) {
  final t = text.trim();
  if (t.isEmpty) return required ? 'Enter a value' : null;
  final v = double.tryParse(t);
  if (v == null) return 'Enter a number';
  if (v < field.min || v > field.max) {
    return 'Enter ${field.format(field.min)} to ${field.format(field.max)} ${field.unit}';
  }
  return null;
}
''')

# --- Database v6 ---------------------------------------------------------------------------
db = 'lib/app_database.dart'
patch(db, "import 'models.dart';\n", "import 'biometrics.dart';\nimport 'models.dart';\n")
patch(db, '      version: 5,\n', '      version: 6,\n')
patch(db, """            source TEXT NOT NULL DEFAULT 'Smartwatch'
          )
        ''');
        await db.execute('''
          CREATE TABLE exercise_sets(""", """            source TEXT NOT NULL DEFAULT 'Smartwatch'
          )
        ''');
        await db.execute(_biometricsTable);
        await db.execute('''
          CREATE TABLE exercise_sets(""")
patch(db, """          await db.execute('ALTER TABLE exercise_sets ADD COLUMN rpe INTEGER');
        }
""", """          await db.execute('ALTER TABLE exercise_sets ADD COLUMN rpe INTEGER');
        }
        if (oldVersion < 6) {
          await db.execute(_biometricsTable);
        }
""")
patch(db, '''class AppDatabase {
  Database? _database;
''', """class AppDatabase {
  Database? _database;

  static const _biometricsTable = '''
    CREATE TABLE IF NOT EXISTS biometrics(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      type TEXT NOT NULL,
      measured_at TEXT NOT NULL,
      v1 REAL,
      v2 REAL,
      v3 REAL
    )
  ''';
""")
patch(db, '''  Future<void> clearAll() async {
    final db = await database;
    await db.transaction((txn) async {
      await txn.delete('daily_activity');''', '''  /// All health measurements, oldest first.
  Future<List<BiometricReading>> loadBiometrics() async {
    final db = await database;
    final rows = await db.query('biometrics', orderBy: 'measured_at ASC, id ASC');
    return [
      for (final row in rows)
        if (BiometricReading.tryFromMap(row) case final reading?) reading,
    ];
  }

  /// Adds a reading, or updates it when it has an id. Returns the id.
  Future<int> saveBiometric(BiometricReading reading) async {
    final db = await database;
    final id = reading.id;
    if (id == null) return db.insert('biometrics', reading.toMap());
    await db.update('biometrics', reading.toMap(), where: 'id = ?', whereArgs: [id]);
    return id;
  }

  Future<void> deleteBiometric(int id) async {
    final db = await database;
    await db.delete('biometrics', where: 'id = ?', whereArgs: [id]);
  }

  Future<void> clearAll() async {
    final db = await database;
    await db.transaction((txn) async {
      await txn.delete('biometrics');
      await txn.delete('daily_activity');''')

# --- Store -------------------------------------------------------------------------------------
store = 'lib/app_store.dart'
patch(store, "import 'app_database.dart';\n", "import 'app_database.dart';\nimport 'biometrics.dart';\n")
patch(store, '  List<DailyActivity> dailyActivities = [];\n',
      '  List<DailyActivity> dailyActivities = [];\n\n  /// Health measurements, oldest first.\n  List<BiometricReading> biometrics = [];\n')
patch(store, '    dailyActivities = await db.loadDailyActivities();\n',
      '    dailyActivities = await db.loadDailyActivities();\n    biometrics = await _loadBiometrics();\n', count=2)
patch(store, '  Future<void> reset() async {\n', '''  Future<List<BiometricReading>> _loadBiometrics() async {
    try {
      return await db.loadBiometrics();
    } catch (e) {
      debugPrint('Health biometrics unavailable: $e');
      return [];
    }
  }

  /// Readings of one type, oldest first.
  List<BiometricReading> biometricsOf(BiometricType type) =>
      [for (final b in biometrics) if (b.type == type) b];

  BiometricReading? latestBiometric(BiometricType type) {
    final list = biometricsOf(type);
    return list.isEmpty ? null : list.last;
  }

  Future<void> saveBiometric(BiometricReading value) async {
    await db.saveBiometric(value);
    biometrics = await _loadBiometrics();
    notifyListeners();
  }

  Future<void> deleteBiometric(int id) async {
    await db.deleteBiometric(id);
    biometrics = await _loadBiometrics();
    notifyListeners();
  }

  Future<void> reset() async {
''')

# --- Chart: any unit ------------------------------------------------------------------------------
chart = 'lib/widgets/strength_chart.dart'
patch(chart, '''/// "62.5" or "70" (to the nearest 0.1 kg).''', '''/// "82.4 kg", "6.5%".
String formatWithUnit(double v, String unit) =>
    unit == '%' ? '${formatKg(v)}%' : '${formatKg(v)} $unit';

/// "62.5" or "70" (to the nearest 0.1 kg).''')
patch(chart, '''  final double height;

  const StrengthChart({
    super.key,
    required this.series,
    required this.start,
    required this.end,
    this.height = 240,
  });''', '''  final double height;

  /// Unit of the values, for the touch read-out.
  final String unit;

  const StrengthChart({
    super.key,
    required this.series,
    required this.start,
    required this.end,
    this.height = 240,
    this.unit = 'kg',
  });''')
patch(chart, "                '${s.name}: ${formatKg(s.points.first.$2)} to ${formatKg(s.points.last.$2)} kg',",
      "                '${s.name}: ${formatKg(s.points.first.$2)} to ${formatWithUnit(s.points.last.$2, widget.unit)}',")
patch(chart, '                        child: _Tooltip(date: selected, rows: rows, color: cardColor),',
      '                        child: _Tooltip(date: selected, rows: rows, color: cardColor, unit: widget.unit),')
patch(chart, '''  final Color color;

  const _Tooltip({required this.date, required this.rows, required this.color});''', '''  final Color color;
  final String unit;

  const _Tooltip({required this.date, required this.rows, required this.color, required this.unit});''')
patch(chart, "                    '${formatKg(value)} kg',", "                    formatWithUnit(value, unit),")

# --- Entry form ------------------------------------------------------------------------------------
(ROOT/'lib/screens/biometric_entry_screen.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../app_store.dart';
import '../biometrics.dart';
import '../calculations.dart';

/// Adds or edits one health measurement.
class BiometricEntryScreen extends StatefulWidget {
  final AppStore store;
  final BiometricType type;
  final BiometricReading? existing;

  const BiometricEntryScreen({super.key, required this.store, required this.type, this.existing});

  @override
  State<BiometricEntryScreen> createState() => _BiometricEntryScreenState();
}

class _BiometricEntryScreenState extends State<BiometricEntryScreen> {
  final _form = GlobalKey<FormState>();
  late final BiometricKind _kind = BiometricKind.of(widget.type);
  late DateTime _when = widget.existing?.measuredAt ?? DateTime.now();
  late final List<TextEditingController> _fields = [
    for (var i = 0; i < _kind.fields.length; i++)
      TextEditingController(
        text: widget.existing?.values[i] == null ? '' : _kind.fields[i].format(widget.existing!.values[i]!),
      ),
  ];

  /// HbA1c typed in mmol/mol rather than %.
  bool _mmolMol = false;
  String? _error;
  bool _saving = false;

  @override
  void dispose() {
    for (final c in _fields) {
      c.dispose();
    }
    super.dispose();
  }

  BiometricField _field(int i) =>
      widget.type == BiometricType.hba1c && _mmolMol ? hba1cMmolMolField : _kind.fields[i];

  void _switchHba1cUnit(bool mmolMol) {
    final v = double.tryParse(_fields[0].text.trim());
    setState(() {
      if (v != null) {
        _fields[0].text = mmolMol
            ? hba1cToMmolMol(v).round().toString()
            : hba1cToPercent(v).toStringAsFixed(1);
      }
      _mmolMol = mmolMol;
    });
  }

  Future<void> _pickWhen() async {
    final date = await showDatePicker(
      context: context,
      initialDate: _when,
      firstDate: DateTime(1990),
      lastDate: DateTime.now(),
    );
    if (date == null || !mounted) return;
    final time = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(_when));
    if (!mounted) return;
    setState(() => _when = DateTime(
          date.year, date.month, date.day, time?.hour ?? _when.hour, time?.minute ?? _when.minute));
  }

  Future<void> _save() async {
    setState(() => _error = null);
    if (!_form.currentState!.validate()) return;
    final values = [for (final c in _fields) double.tryParse(c.text.trim())];
    if (values.every((v) => v == null)) {
      setState(() => _error = 'Enter at least one value.');
      return;
    }
    if (widget.type == BiometricType.hba1c && _mmolMol && values[0] != null) {
      values[0] = double.parse(hba1cToPercent(values[0]!).toStringAsFixed(2));
    }
    setState(() => _saving = true);
    await widget.store.saveBiometric(BiometricReading(
      id: widget.existing?.id,
      type: widget.type,
      measuredAt: _when,
      v1: values.isNotEmpty ? values[0] : null,
      v2: values.length > 1 ? values[1] : null,
      v3: values.length > 2 ? values[2] : null,
    ));
    if (mounted) Navigator.pop(context);
  }

  Future<void> _delete() async {
    final id = widget.existing?.id;
    if (id == null) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Delete this reading?'),
        content: Text(_kind.summary(widget.existing!)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Delete')),
        ],
      ),
    );
    if (ok != true) return;
    await widget.store.deleteBiometric(id);
    if (mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final muted = TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant);
    final time = MaterialLocalizations.of(context).formatTimeOfDay(TimeOfDay.fromDateTime(_when));
    return Scaffold(
      appBar: AppBar(title: Text(widget.existing == null ? 'New reading' : 'Edit reading')),
      body: Form(
        key: _form,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
          children: [
            Text(_kind.title, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900)),
            Text(_kind.subtitle, style: muted),
            const SizedBox(height: 12),
            Card(
              child: ListTile(
                leading: const Icon(Icons.event_rounded),
                title: const Text('Date and time'),
                subtitle: Text('${shortDate(_when)}, $time'),
                trailing: const Icon(Icons.edit_calendar_rounded),
                onTap: _pickWhen,
              ),
            ),
            const SizedBox(height: 12),
            if (widget.type == BiometricType.hba1c) ...[
              SegmentedButton<bool>(
                segments: const [
                  ButtonSegment(value: false, label: Text('%')),
                  ButtonSegment(value: true, label: Text('mmol/mol')),
                ],
                selected: {_mmolMol},
                onSelectionChanged: (s) => _switchHba1cUnit(s.first),
              ),
              const SizedBox(height: 12),
            ],
            if (widget.type == BiometricType.lipids)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Text(
                  'Copy the values from your pathology report. Leave any you don\'t have blank.',
                  style: muted,
                ),
              ),
            for (var i = 0; i < _fields.length; i++)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: TextFormField(
                  controller: _fields[i],
                  keyboardType: TextInputType.numberWithOptions(decimal: _field(i).decimals > 0),
                  inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9.]'))],
                  onChanged: (_) => setState(() {}),
                  decoration: InputDecoration(
                    labelText: _field(i).label,
                    suffixText: _field(i).unit,
                    helperText: _helper(i),
                  ),
                  validator: (text) {
                    final error = checkBiometricValue(_field(i), text ?? '', required: _kind.needsAll);
                    if (error != null) return error;
                    if (widget.type == BiometricType.bloodPressure && i == 1) {
                      final sys = double.tryParse(_fields[0].text.trim());
                      final dia = double.tryParse((text ?? '').trim());
                      if (sys != null && dia != null && dia >= sys) {
                        return 'Diastolic must be lower than systolic';
                      }
                    }
                    return null;
                  },
                ),
              ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
              ),
            FilledButton.icon(
              onPressed: _saving ? null : _save,
              icon: const Icon(Icons.check_rounded),
              label: const Text('Save reading'),
            ),
            if (widget.existing != null) ...[
              const SizedBox(height: 8),
              TextButton.icon(
                onPressed: _delete,
                icon: const Icon(Icons.delete_outline_rounded),
                label: const Text('Delete this reading'),
              ),
            ],
          ],
        ),
      ),
    );
  }

  /// HbA1c shows the other unit as you type.
  String? _helper(int i) {
    if (widget.type != BiometricType.hba1c) return null;
    final v = double.tryParse(_fields[i].text.trim());
    if (v == null || checkBiometricValue(_field(i), _fields[i].text, required: true) != null) return null;
    return _mmolMol
        ? '= ${hba1cToPercent(v).toStringAsFixed(1)}%'
        : '= ${hba1cToMmolMol(v).round()} mmol/mol';
  }
}
''')

# --- Trends page --------------------------------------------------------------------------------------
(ROOT/'lib/screens/biometric_detail_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_store.dart';
import '../biometrics.dart';
import '../calculations.dart';
import '../strength_progress.dart';
import '../widgets/strength_chart.dart';
import 'biometric_entry_screen.dart';

/// One measurement's latest reading, trend chart and readings.
class BiometricDetailScreen extends StatefulWidget {
  final AppStore store;
  final BiometricType type;

  const BiometricDetailScreen({super.key, required this.store, required this.type});

  @override
  State<BiometricDetailScreen> createState() => _BiometricDetailScreenState();
}

class _BiometricDetailScreenState extends State<BiometricDetailScreen> {
  late final BiometricKind _kind = BiometricKind.of(widget.type);
  late StatsPeriod _period = _kind.defaultPeriod;

  String get _since => _period.label.startsWith('1 ') ? _period.label.substring(2) : _period.label;

  void _open([BiometricReading? existing]) => Navigator.push(
        context,
        MaterialPageRoute<void>(
          builder: (_) => BiometricEntryScreen(store: widget.store, type: widget.type, existing: existing),
        ),
      );

  String _when(BuildContext context, DateTime d) =>
      '${shortDate(d)}, ${MaterialLocalizations.of(context).formatTimeOfDay(TimeOfDay.fromDateTime(d))}';

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.store,
      builder: (context, _) {
        final scheme = Theme.of(context).colorScheme;
        final muted = TextStyle(color: scheme.onSurfaceVariant);
        final all = widget.store.biometricsOf(widget.type);
        final now = DateTime.now();
        final start = _period.start(now);
        final inPeriod = all.where((r) => !r.measuredAt.isBefore(start)).toList();
        final latest = all.isEmpty ? null : all.last;
        final series = <ChartSeries>[
          for (var i = 0; i < _kind.fields.length; i++)
            if (inPeriod.any((r) => r.values[i] != null))
              ChartSeries(_kind.fields[i].label, seriesColor(context, i), [
                for (final r in inPeriod)
                  if (r.values[i] != null) (r.measuredAt, r.values[i]!),
              ]),
        ];

        return Scaffold(
          appBar: AppBar(title: Text(_kind.title)),
          floatingActionButton: FloatingActionButton.extended(
            onPressed: _open,
            icon: const Icon(Icons.add_rounded),
            label: const Text('Add reading'),
          ),
          body: ListView(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 96),
            children: [
              Text('Latest', style: muted),
              Text(
                latest == null ? 'No readings yet' : _kind.summary(latest),
                style: TextStyle(
                  fontSize: widget.type == BiometricType.lipids ? 20 : 26,
                  fontWeight: FontWeight.w900,
                ),
              ),
              if (latest != null) Text(_when(context, latest.measuredAt), style: muted),
              const SizedBox(height: 12),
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
              Card(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(12, 14, 14, 12),
                  child: series.isEmpty
                      ? Padding(
                          padding: const EdgeInsets.symmetric(vertical: 28, horizontal: 8),
                          child: Text(
                            'No readings in the last $_since.',
                            textAlign: TextAlign.center,
                            style: muted,
                          ),
                        )
                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('${_kind.title} (${_kind.unit})',
                                style: const TextStyle(fontWeight: FontWeight.w800)),
                            const SizedBox(height: 2),
                            Text('Touch the chart to see a reading.', style: muted.copyWith(fontSize: 12)),
                            const SizedBox(height: 10),
                            StrengthChart(
                              key: ValueKey(_period),
                              series: series,
                              start: start,
                              end: now,
                              unit: _kind.unit,
                            ),
                            const SizedBox(height: 10),
                            for (var i = 0; i < series.length; i++)
                              _ChangeRow(
                                series: series[i],
                                field: _kind.fields.firstWhere((f) => f.label == series[i].name),
                                showSwatch: series.length > 1,
                              ),
                          ],
                        ),
                ),
              ),
              const SizedBox(height: 16),
              Text(
                'Readings in the last $_since',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900),
              ),
              if (inPeriod.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  child: Text(
                    all.isEmpty ? 'Tap Add reading to record your first one.' : 'Choose a longer period to see older readings.',
                    style: muted,
                  ),
                ),
              for (final r in inPeriod.reversed)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(_kind.summary(r), style: const TextStyle(fontWeight: FontWeight.w800)),
                  subtitle: Text(_when(context, r.measuredAt)),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => _open(r),
                ),
              const SizedBox(height: 16),
              Text(
                'MuscleTrack keeps a record of the values you enter. It does not interpret them '
                'or give medical advice: talk to your doctor about your results.',
                style: muted.copyWith(fontSize: 12),
              ),
            ],
          ),
        );
      },
    );
  }
}

/// First to latest value of one line in the period.
class _ChangeRow extends StatelessWidget {
  final ChartSeries series;
  final BiometricField field;
  final bool showSwatch;

  const _ChangeRow({required this.series, required this.field, required this.showSwatch});

  @override
  Widget build(BuildContext context) {
    final first = series.points.first.$2, last = series.points.last.$2;
    final diff = last - first;
    final sign = diff > 0 ? '+' : (diff < 0 ? '−' : '');
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          if (showSwatch) ...[
            Container(
              width: 18,
              height: 4,
              decoration: BoxDecoration(color: series.color, borderRadius: BorderRadius.circular(2)),
            ),
            const SizedBox(width: 8),
          ],
          Expanded(child: Text(series.name, style: const TextStyle(fontWeight: FontWeight.w700))),
          Text(
            series.points.length == 1
                ? field.withUnit(last)
                : '${field.format(first)} to ${field.withUnit(last)} ($sign${field.format(diff.abs())})',
            style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant),
          ),
        ],
      ),
    );
  }
}
''')

# --- Home card ----------------------------------------------------------------------------------------
(ROOT/'lib/widgets/biometrics_card.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_store.dart';
import '../biometrics.dart';
import '../calculations.dart';
import '../screens/biometric_detail_screen.dart';
import '../screens/biometric_entry_screen.dart';

IconData biometricIcon(BiometricType type) => switch (type) {
      BiometricType.weight => Icons.monitor_weight_outlined,
      BiometricType.bloodPressure => Icons.favorite_border_rounded,
      BiometricType.fastingGlucose => Icons.water_drop_outlined,
      BiometricType.hba1c => Icons.science_outlined,
      BiometricType.lipids => Icons.biotech_outlined,
    };

/// Home: the latest of each health measurement, opening its trends.
class HealthBiometricsCard extends StatelessWidget {
  final AppStore store;
  const HealthBiometricsCard({super.key, required this.store});

  Future<void> _add(BuildContext context) async {
    // Scroll-controlled and scrollable, so every choice fits on small
    // screens and with large text (it overflowed at a fixed height).
    final type = await showModalBottomSheet<BiometricType>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (sheetContext) => SafeArea(
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Padding(
                padding: EdgeInsets.fromLTRB(20, 0, 20, 8),
                child: Text('Add a reading', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900)),
              ),
              for (final kind in BiometricKind.all)
                ListTile(
                  leading: Icon(biometricIcon(kind.type)),
                  title: Text(kind.title),
                  subtitle: Text(kind.subtitle),
                  onTap: () => Navigator.pop(sheetContext, kind.type),
                ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
    );
    if (type == null || !context.mounted) return;
    await Navigator.push(
      context,
      MaterialPageRoute<void>(builder: (_) => BiometricEntryScreen(store: store, type: type)),
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: store,
      builder: (context, _) {
        final scheme = Theme.of(context).colorScheme;
        final muted = TextStyle(color: scheme.onSurfaceVariant, fontSize: 13);
        return Card(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(15, 12, 8, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.monitor_heart_outlined),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text(
                        'Health biometrics',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900),
                      ),
                    ),
                    TextButton.icon(
                      onPressed: () => _add(context),
                      icon: const Icon(Icons.add_rounded),
                      label: const Text('Add'),
                    ),
                  ],
                ),
                for (final kind in BiometricKind.all)
                  InkWell(
                    borderRadius: BorderRadius.circular(12),
                    onTap: () => Navigator.push(
                      context,
                      MaterialPageRoute<void>(
                        builder: (_) => BiometricDetailScreen(store: store, type: kind.type),
                      ),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 9),
                      child: Row(
                        children: [
                          Icon(biometricIcon(kind.type), color: scheme.primary),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(kind.title, style: const TextStyle(fontWeight: FontWeight.w800)),
                                Builder(builder: (context) {
                                  final latest = store.latestBiometric(kind.type);
                                  return Text(
                                    latest == null
                                        ? 'No readings yet'
                                        : '${kind.summary(latest)} · ${shortDate(latest.measuredAt)}',
                                    style: muted,
                                  );
                                }),
                              ],
                            ),
                          ),
                          Icon(Icons.chevron_right_rounded, color: scheme.onSurfaceVariant),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),
        );
      },
    );
  }
}
''')

# --- Home and privacy text ---------------------------------------------------------------------------
home = 'lib/screens/home_screen.dart'
patch(home, "import '../widgets/treadmill_avatar.dart';\n",
      "import '../widgets/biometrics_card.dart';\nimport '../widgets/treadmill_avatar.dart';\n")
patch(home, '''        const SizedBox(height: 12),
        _StreakCard(
''', '''        const SizedBox(height: 12),
        HealthBiometricsCard(store: store),
        const SizedBox(height: 12),
        _StreakCard(
''')
patch('lib/screens/about_screen.dart',
      "'Workout records and your local profile (name, age and gender) are stored on this Android device.",
      "'Workout records, health measurements and your local profile (name, age and gender) are stored on this Android device.")

# --- Tests ----------------------------------------------------------------------------------------------
(ROOT/'test/biometrics_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/biometrics.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/biometric_detail_screen.dart';
import 'package:muscletrack_t2d/widgets/biometrics_card.dart';
import 'package:muscletrack_t2d/widgets/strength_chart.dart';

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
    final id = reading.id;
    if (id == null) {
      readings.add(reading.withId(_next));
      return _next++;
    }
    readings[readings.indexWhere((r) => r.id == id)] = reading;
    return id;
  }
  @override
  Future<void> deleteBiometric(int id) async => readings.removeWhere((r) => r.id == id);
}

Future<AppStore> _pump(WidgetTester tester, _MemoryDb db, Widget Function(AppStore) page) async {
  tester.view.physicalSize = const Size(1200, 3000);
  tester.view.devicePixelRatio = 2.0;
  addTearDown(tester.view.reset);
  final store = AppStore(db);
  await tester.runAsync(store.load);
  await tester.pumpWidget(MaterialApp(home: Scaffold(body: page(store))));
  await tester.pump();
  return store;
}

Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
  await tester.pumpAndSettle();
}

void main() {
  test('HbA1c converts between % and mmol/mol', () {
    expect(hba1cToMmolMol(6.5).round(), 48);
    expect(hba1cToMmolMol(7.0).round(), 53);
    expect(hba1cToPercent(53).toStringAsFixed(1), '7.0');
  });

  test('readings are stored and read back; unknown types are skipped', () {
    final r = BiometricReading(type: BiometricType.bloodPressure, measuredAt: DateTime(2026, 12, 8, 7, 30), v1: 128, v2: 82);
    final back = BiometricReading.tryFromMap({...r.toMap(), 'id': 4})!;
    expect(back.id, 4);
    expect(back.type, BiometricType.bloodPressure);
    expect(back.measuredAt, DateTime(2026, 12, 8, 7, 30));
    expect(back.values, [128, 82, null]);
    expect(BiometricReading.tryFromMap({...r.toMap(), 'type': 'ketones'}), isNull);
  });

  test('summaries use Australian metric units', () {
    final at = DateTime(2026, 12, 8);
    expect(BiometricKind.weight.summary(BiometricReading(type: BiometricType.weight, measuredAt: at, v1: 82.4)), '82.4 kg');
    expect(BiometricKind.bloodPressure.summary(BiometricReading(type: BiometricType.bloodPressure, measuredAt: at, v1: 128, v2: 82)), '128/82 mmHg');
    expect(BiometricKind.fastingGlucose.summary(BiometricReading(type: BiometricType.fastingGlucose, measuredAt: at, v1: 5.6)), '5.6 mmol/L');
    expect(BiometricKind.hba1c.summary(BiometricReading(type: BiometricType.hba1c, measuredAt: at, v1: 6.5)), '6.5% (48 mmol/mol)');
    expect(BiometricKind.lipids.summary(BiometricReading(type: BiometricType.lipids, measuredAt: at, v1: 2.6, v3: 3.1)), 'LDL 2.6 · Non-HDL 3.1 mmol/L');
  });

  test('values outside the accepted range are caught', () {
    const weight = BiometricField('Weight', 'kg', 20, 400, 1);
    expect(checkBiometricValue(weight, '', required: true), 'Enter a value');
    expect(checkBiometricValue(weight, '', required: false), isNull);
    expect(checkBiometricValue(weight, '1.2.3', required: true), 'Enter a number');
    expect(checkBiometricValue(weight, '500', required: true), 'Enter 20.0 to 400.0 kg');
    expect(checkBiometricValue(weight, '82.4', required: true), isNull);
  });

  testWidgets('Home card: add a weight and see it as the latest', (tester) async {
    final db = _MemoryDb();
    await _pump(tester, db, (store) => ListView(children: [HealthBiometricsCard(store: store)]));
    expect(find.text('Health biometrics'), findsOneWidget);
    for (final title in ['Weight', 'Blood pressure', 'Fasting blood sugar', 'HbA1c', 'Cholesterol']) {
      expect(find.text(title), findsOneWidget);
    }
    expect(find.text('No readings yet'), findsNWidgets(5));

    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Body weight in kg'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField, 'Weight'), '82.4');
    await tester.tap(find.text('Save reading'));
    await _settle(tester);

    expect(db.readings.single.v1, 82.4);
    expect(find.textContaining('82.4 kg · '), findsOneWidget);
    expect(find.text('No readings yet'), findsNWidgets(4));
  });

  testWidgets('the Add a reading sheet fits a small phone with large text', (tester) async {
    tester.view.physicalSize = const Size(720, 1280);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(textScaler: const TextScaler.linear(1.3)),
        child: child!,
      ),
      home: Scaffold(body: ListView(children: [HealthBiometricsCard(store: store)])),
    ));
    await tester.pump();
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    // The last choice can be scrolled to and picked.
    await tester.dragUntilVisible(find.text('LDL, HDL and non-HDL in mmol/L'),
        find.byType(SingleChildScrollView), const Offset(0, -100));
    await tester.tap(find.text('LDL, HDL and non-HDL in mmol/L'));
    await tester.pumpAndSettle();
    expect(find.text('New reading'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('blood pressure needs diastolic below systolic', (tester) async {
    final db = _MemoryDb();
    await _pump(tester, db, (store) => ListView(children: [HealthBiometricsCard(store: store)]));
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Systolic / diastolic in mmHg'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField, 'Systolic'), '120');
    await tester.enterText(find.widgetWithText(TextFormField, 'Diastolic'), '130');
    await tester.tap(find.text('Save reading'));
    await tester.pump();
    expect(find.text('Diastolic must be lower than systolic'), findsOneWidget);
    expect(db.readings, isEmpty);

    await tester.enterText(find.widgetWithText(TextFormField, 'Diastolic'), '80');
    await tester.tap(find.text('Save reading'));
    await _settle(tester);
    expect(db.readings.single.values, [120, 80, null]);
    expect(find.textContaining('120/80 mmHg'), findsOneWidget);
  });

  testWidgets('HbA1c can be entered in mmol/mol and is kept in %', (tester) async {
    final db = _MemoryDb();
    await _pump(tester, db, (store) => ListView(children: [HealthBiometricsCard(store: store)]));
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('In % and mmol/mol'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('mmol/mol').first);
    await tester.pump();
    await tester.enterText(find.widgetWithText(TextFormField, 'HbA1c'), '53');
    await tester.pump();
    expect(find.text('= 7.0%'), findsOneWidget);
    await tester.tap(find.text('Save reading'));
    await _settle(tester);
    expect(db.readings.single.v1, closeTo(7.0, .01));
    expect(find.textContaining('7.0% (53 mmol/mol)'), findsOneWidget);
  });

  testWidgets('cholesterol needs at least one value', (tester) async {
    final db = _MemoryDb();
    await _pump(tester, db, (store) => ListView(children: [HealthBiometricsCard(store: store)]));
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('LDL, HDL and non-HDL in mmol/L'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save reading'));
    await tester.pump();
    expect(find.text('Enter at least one value.'), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField, 'HDL'), '1.3');
    await tester.tap(find.text('Save reading'));
    await _settle(tester);
    expect(db.readings.single.values, [null, 1.3, null]);
  });

  testWidgets('trends page charts readings over the chosen period', (tester) async {
    final now = DateTime.now();
    final db = _MemoryDb([
      BiometricReading(type: BiometricType.bloodPressure, measuredAt: now.subtract(const Duration(days: 20)), v1: 135, v2: 88),
      BiometricReading(type: BiometricType.bloodPressure, measuredAt: now.subtract(const Duration(days: 10)), v1: 130, v2: 85),
      BiometricReading(type: BiometricType.bloodPressure, measuredAt: now.subtract(const Duration(hours: 2)), v1: 126, v2: 81),
    ]);
    await _pump(tester, db, (store) => BiometricDetailScreen(store: store, type: BiometricType.bloodPressure));

    expect(find.text('126/81 mmHg'), findsNWidgets(2)); // latest, and in the list
    expect(find.byType(StrengthChart), findsOneWidget);
    expect(find.text('Blood pressure (mmHg)'), findsOneWidget);
    expect(find.text('135 to 126 mmHg (−9)'), findsOneWidget); // systolic
    expect(find.text('88 to 81 mmHg (−7)'), findsOneWidget); // diastolic
    expect(find.text('Readings in the last month'), findsOneWidget);
    expect(find.textContaining('does not interpret them'), findsOneWidget);

    await tester.tap(find.text('1 week'));
    await tester.pump();
    expect(find.text('126/81 mmHg'), findsNWidgets(2));
    expect(find.text('130/85 mmHg'), findsNothing);

    // Edit a reading from the list.
    await tester.tap(find.text('126/81 mmHg').last);
    await tester.pumpAndSettle();
    expect(find.text('Edit reading'), findsOneWidget);
    await tester.tap(find.text('Delete this reading'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Delete'));
    await _settle(tester);
    expect(db.readings, hasLength(2));
    expect(find.text('130/85 mmHg'), findsOneWidget); // now the latest
  });
}
""")

print('Applied v0.3.12 health biometrics')
