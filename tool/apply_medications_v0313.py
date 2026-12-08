#!/usr/bin/env python3
"""v0.3.13: medication log.

- A "Medication log" card at the bottom of Home records a medication's
  name, dose and date (free text, any medication). The full log lists
  every entry; each can be edited, deleted or logged again for today.
- Health biometrics trends pages mark where a medication was started or
  its dose changed (dashed lines, numbered) and list those changes under
  the chart, so users can compare them with weight, body composition and
  other readings. The app draws no conclusions from this.
- Database v7 adds a medications table (kept on the device, removed with
  all app data).

Run after tool/apply_body_composition_v0313.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


# --- Model ------------------------------------------------------------------------------------
(ROOT/'lib/medications.dart').write_text(r'''/// One medication entry: what was taken, the dose and the date.
class MedicationEntry {
  final int? id;
  final String name;
  final String dose;
  final DateTime takenOn;

  const MedicationEntry({this.id, required this.name, this.dose = '', required this.takenOn});

  /// "Metformin 500 mg" or "Metformin".
  String get label => dose.isEmpty ? name : '$name $dose';

  Map<String, Object?> toMap() => {
        if (id != null) 'id': id,
        'name': name,
        'dose': dose,
        'taken_on': DateTime(takenOn.year, takenOn.month, takenOn.day).toIso8601String(),
      };

  static MedicationEntry? tryFromMap(Map<String, Object?> map) {
    final name = (map['name'] as String? ?? '').trim();
    final on = DateTime.tryParse(map['taken_on'] as String? ?? '');
    if (name.isEmpty || on == null) return null;
    return MedicationEntry(
      id: map['id'] as int?,
      name: name,
      dose: (map['dose'] as String? ?? '').trim(),
      takenOn: on,
    );
  }

  MedicationEntry withId(int newId) => MedicationEntry(id: newId, name: name, dose: dose, takenOn: takenOn);
}

/// A medication started, or its dose changed, on [entry]'s date.
class MedicationChange {
  final MedicationEntry entry;

  /// The dose before, or null when the medication was started.
  final String? previousDose;

  const MedicationChange(this.entry, this.previousDose);

  String get description => previousDose == null
      ? 'Started ${entry.label}'
      : 'Changed ${entry.name} to ${entry.dose.isEmpty ? 'no dose noted' : entry.dose}';
}

/// Starts and dose changes in [entries] (oldest first), matching names
/// regardless of case.
List<MedicationChange> medicationChanges(List<MedicationEntry> entries) {
  final lastDose = <String, String>{};
  final changes = <MedicationChange>[];
  for (final e in entries) {
    final key = e.name.toLowerCase();
    final before = lastDose[key];
    if (before == null) {
      changes.add(MedicationChange(e, null));
    } else if (before.toLowerCase() != e.dose.toLowerCase()) {
      changes.add(MedicationChange(e, before));
    }
    lastDose[key] = e.dose;
  }
  return changes;
}
''')

# --- Database ----------------------------------------------------------------------------------
db = 'lib/app_database.dart'
patch(db, "import 'biometrics.dart';\n", "import 'biometrics.dart';\nimport 'medications.dart';\n")
patch(db, "      v6 REAL\n    )\n  ''';\n", """      v6 REAL
    )
  ''';

  static const _medicationsTable = '''
    CREATE TABLE IF NOT EXISTS medications(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      dose TEXT NOT NULL DEFAULT '',
      taken_on TEXT NOT NULL
    )
  ''';
""")
patch(db, "        await db.execute(_biometricsTable);\n        await db.execute('''\n          CREATE TABLE exercise_sets(",
      "        await db.execute(_biometricsTable);\n        await db.execute(_medicationsTable);\n        await db.execute('''\n          CREATE TABLE exercise_sets(")
patch(db, '        if (oldVersion < 7) {\n', '        if (oldVersion < 7) {\n          await db.execute(_medicationsTable);\n')
patch(db, '''  Future<void> clearAll() async {''', '''  /// All medication entries, oldest first.
  Future<List<MedicationEntry>> loadMedications() async {
    final db = await database;
    final rows = await db.query('medications', orderBy: 'taken_on ASC, id ASC');
    return [
      for (final row in rows)
        if (MedicationEntry.tryFromMap(row) case final entry?) entry,
    ];
  }

  Future<int> saveMedication(MedicationEntry entry) async {
    final db = await database;
    final id = entry.id;
    if (id == null) return db.insert('medications', entry.toMap());
    await db.update('medications', entry.toMap(), where: 'id = ?', whereArgs: [id]);
    return id;
  }

  Future<void> deleteMedication(int id) async {
    final db = await database;
    await db.delete('medications', where: 'id = ?', whereArgs: [id]);
  }

  Future<void> clearAll() async {''')
patch(db, "      await txn.delete('biometrics');\n", "      await txn.delete('biometrics');\n      await txn.delete('medications');\n")

# --- Store ---------------------------------------------------------------------------------------
store = 'lib/app_store.dart'
patch(store, "import 'biometrics.dart';\n", "import 'biometrics.dart';\nimport 'medications.dart';\n")
patch(store, '  List<BiometricReading> biometrics = [];\n',
      '  List<BiometricReading> biometrics = [];\n\n  /// Medication entries, oldest first.\n  List<MedicationEntry> medications = [];\n')
patch(store, '    dailyActivities = await db.loadDailyActivities();\n    biometrics = await _loadBiometrics();\n',
      '    dailyActivities = await db.loadDailyActivities();\n    biometrics = await _loadBiometrics();\n    medications = await _loadMedications();\n', count=2)
patch(store, '  Future<void> reset() async {\n', '''  Future<List<MedicationEntry>> _loadMedications() async {
    try {
      return await db.loadMedications();
    } catch (e) {
      debugPrint('Medication log unavailable: $e');
      return [];
    }
  }

  Future<void> saveMedication(MedicationEntry value) async {
    await db.saveMedication(value);
    medications = await _loadMedications();
    notifyListeners();
  }

  Future<void> deleteMedication(int id) async {
    await db.deleteMedication(id);
    medications = await _loadMedications();
    notifyListeners();
  }

  /// Medication names used before, most recent first.
  List<String> get medicationNames {
    final seen = <String>{};
    return [
      for (final m in medications.reversed)
        if (seen.add(m.name.toLowerCase())) m.name,
    ];
  }

  Future<void> reset() async {
''')

# --- Screens --------------------------------------------------------------------------------------
(ROOT/'lib/screens/medication_entry_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_store.dart';
import '../calculations.dart';
import '../medications.dart';

/// Adds or edits one medication entry.
class MedicationEntryScreen extends StatefulWidget {
  final AppStore store;
  final MedicationEntry? existing;

  const MedicationEntryScreen({super.key, required this.store, this.existing});

  @override
  State<MedicationEntryScreen> createState() => _MedicationEntryScreenState();
}

class _MedicationEntryScreenState extends State<MedicationEntryScreen> {
  final _form = GlobalKey<FormState>();
  late final _name = TextEditingController(text: widget.existing?.name ?? '');
  late final _dose = TextEditingController(text: widget.existing?.dose ?? '');
  late DateTime _on = widget.existing?.takenOn ?? DateTime.now();
  bool _saving = false;

  @override
  void dispose() {
    _name.dispose();
    _dose.dispose();
    super.dispose();
  }

  void _useName(String name) {
    final last = widget.store.medications.lastWhere(
      (m) => m.name.toLowerCase() == name.toLowerCase(),
    );
    setState(() {
      _name.text = last.name;
      if (_dose.text.trim().isEmpty) _dose.text = last.dose;
    });
  }

  Future<void> _pickDate() async {
    final date = await showDatePicker(
      context: context,
      initialDate: _on,
      firstDate: DateTime(1990),
      lastDate: DateTime.now(),
    );
    if (date != null && mounted) setState(() => _on = date);
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    setState(() => _saving = true);
    await widget.store.saveMedication(MedicationEntry(
      id: widget.existing?.id,
      name: _name.text.trim(),
      dose: _dose.text.trim(),
      takenOn: _on,
    ));
    if (mounted) Navigator.pop(context);
  }

  Future<void> _delete() async {
    final id = widget.existing?.id;
    if (id == null) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Delete this entry?'),
        content: Text('${widget.existing!.label}, ${shortDate(widget.existing!.takenOn)}'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Delete')),
        ],
      ),
    );
    if (ok != true) return;
    await widget.store.deleteMedication(id);
    if (mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final names = widget.existing == null ? widget.store.medicationNames.take(6).toList() : <String>[];
    return Scaffold(
      appBar: AppBar(title: Text(widget.existing == null ? 'Log a medication' : 'Edit medication')),
      body: Form(
        key: _form,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
          children: [
            if (names.isNotEmpty) ...[
              Text('Recent', style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant)),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  for (final n in names) ActionChip(label: Text(n), onPressed: () => _useName(n)),
                ],
              ),
              const SizedBox(height: 16),
            ],
            TextFormField(
              controller: _name,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(
                labelText: 'Medication name',
                prefixIcon: Icon(Icons.medication_outlined),
              ),
              validator: (v) => (v ?? '').trim().isEmpty ? 'Enter the medication name' : null,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _dose,
              decoration: const InputDecoration(
                labelText: 'Dose',
                hintText: 'e.g. 500 mg, 10 units, 1 tablet',
                prefixIcon: Icon(Icons.scale_outlined),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: ListTile(
                leading: const Icon(Icons.event_rounded),
                title: const Text('Date'),
                subtitle: Text(shortDate(_on)),
                trailing: const Icon(Icons.edit_calendar_rounded),
                onTap: _pickDate,
              ),
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: _saving ? null : _save,
              icon: const Icon(Icons.check_rounded),
              label: const Text('Save'),
            ),
            if (widget.existing != null) ...[
              const SizedBox(height: 8),
              TextButton.icon(
                onPressed: _delete,
                icon: const Icon(Icons.delete_outline_rounded),
                label: const Text('Delete this entry'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
''')

(ROOT/'lib/screens/medication_log_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_store.dart';
import '../calculations.dart';
import '../medications.dart';
import 'medication_entry_screen.dart';

/// Every medication entry, newest first.
class MedicationLogScreen extends StatelessWidget {
  final AppStore store;
  const MedicationLogScreen({super.key, required this.store});

  Future<void> _again(BuildContext context, MedicationEntry m) async {
    final today = DateTime.now();
    await store.saveMedication(MedicationEntry(name: m.name, dose: m.dose, takenOn: today));
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Logged ${m.label} for today')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: store,
      builder: (context, _) {
        final muted = TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant);
        final entries = store.medications.reversed.toList();
        return Scaffold(
          appBar: AppBar(title: const Text('Medication log')),
          floatingActionButton: FloatingActionButton.extended(
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute<void>(builder: (_) => MedicationEntryScreen(store: store)),
            ),
            icon: const Icon(Icons.add_rounded),
            label: const Text('Log medication'),
          ),
          body: ListView(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 96),
            children: [
              Text(
                'Changes are marked on your Health biometrics charts, so you can compare '
                'them with your weight, body composition and other readings.',
                style: muted,
              ),
              const SizedBox(height: 8),
              if (entries.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 24),
                  child: Text('No medications logged yet.', style: muted, textAlign: TextAlign.center),
                ),
              for (final m in entries)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.medication_outlined),
                  title: Text(m.name, style: const TextStyle(fontWeight: FontWeight.w800)),
                  subtitle: Text(m.dose.isEmpty ? shortDate(m.takenOn) : '${m.dose} · ${shortDate(m.takenOn)}'),
                  trailing: IconButton(
                    tooltip: 'Log again today',
                    onPressed: () => _again(context, m),
                    icon: const Icon(Icons.replay_rounded),
                  ),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute<void>(builder: (_) => MedicationEntryScreen(store: store, existing: m)),
                  ),
                ),
              const SizedBox(height: 16),
              Text(
                'This log is for your own records. MuscleTrack doesn\'t give advice about '
                'medications: talk to your doctor or pharmacist about what you take.',
                style: muted.copyWith(fontSize: 12),
              ),
            ],
          ),
        );
      },
    );
  }
}
''')

(ROOT/'lib/widgets/medication_card.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_store.dart';
import '../calculations.dart';
import '../screens/medication_entry_screen.dart';
import '../screens/medication_log_screen.dart';

/// Home: the latest medication entries.
class MedicationLogCard extends StatelessWidget {
  final AppStore store;
  const MedicationLogCard({super.key, required this.store});

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: store,
      builder: (context, _) {
        final scheme = Theme.of(context).colorScheme;
        final recent = store.medications.reversed.take(3).toList();
        return Card(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(15, 12, 8, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.medication_outlined),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text('Medication log', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900)),
                    ),
                    TextButton.icon(
                      onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute<void>(builder: (_) => MedicationEntryScreen(store: store)),
                      ),
                      icon: const Icon(Icons.add_rounded),
                      label: const Text('Log'),
                    ),
                  ],
                ),
                if (recent.isEmpty)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(0, 2, 8, 8),
                    child: Text(
                      'Record a medication, its dose and the date, and compare it with your weight '
                      'and other biometrics.',
                      style: TextStyle(color: scheme.onSurfaceVariant, fontSize: 13),
                    ),
                  ),
                for (final m in recent)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 5),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(m.label, style: const TextStyle(fontWeight: FontWeight.w700)),
                        ),
                        Padding(
                          padding: const EdgeInsets.only(right: 8),
                          child: Text(shortDate(m.takenOn), style: TextStyle(color: scheme.onSurfaceVariant, fontSize: 13)),
                        ),
                      ],
                    ),
                  ),
                if (recent.isNotEmpty)
                  Align(
                    alignment: Alignment.centerRight,
                    child: TextButton(
                      onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute<void>(builder: (_) => MedicationLogScreen(store: store)),
                      ),
                      child: const Text('View all'),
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

home = 'lib/screens/home_screen.dart'
patch(home, "import '../widgets/biometrics_card.dart';\n",
      "import '../widgets/biometrics_card.dart';\nimport '../widgets/medication_card.dart';\n")
patch(home, '''                      builder: (_) => StrengthWorkoutScreen(store: store, existing: latest),
                    ),
                  ),
        ),
      ],
''', '''                      builder: (_) => StrengthWorkoutScreen(store: store, existing: latest),
                    ),
                  ),
        ),
        const SizedBox(height: 12),
        MedicationLogCard(store: store),
      ],
''')

# --- Chart markers ---------------------------------------------------------------------------------
chart = 'lib/widgets/strength_chart.dart'
patch(chart, '''class ChartSeries {''', '''/// A dated event drawn as a numbered dashed line, e.g. a medication change.
class ChartMarker {
  final DateTime date;
  final String label;
  const ChartMarker(this.date, this.label);
}

class ChartSeries {''')
patch(chart, '''  /// Unit of the values, for the touch read-out.
  final String unit;
''', '''  /// Unit of the values, for the touch read-out.
  final String unit;

  /// Numbered from 1 in this order.
  final List<ChartMarker> markers;
''')
patch(chart, "    this.unit = 'kg',\n  });", "    this.unit = 'kg',\n    this.markers = const [],\n  });")
patch(chart, '''                        series: widget.series,
                        selected: selected,''', '''                        series: widget.series,
                        markers: widget.markers,
                        selected: selected,''')
patch(chart, '''  final List<ChartSeries> series;
  final DateTime? selected;
  final TextStyle labelStyle;''', '''  final List<ChartSeries> series;
  final List<ChartMarker> markers;
  final DateTime? selected;
  final TextStyle labelStyle;''')
patch(chart, '''    required this.series,
    required this.selected,
    required this.labelStyle,''', '''    required this.series,
    this.markers = const [],
    required this.selected,
    required this.labelStyle,''')
patch(chart, '''    final sel = selected;
    if (sel != null) {''', '''    // Markers: dashed lines with their number at the top.
    for (var i = 0; i < markers.length; i++) {
      final m = markers[i];
      if (m.date.isBefore(g.start) || _dayOf(m.date).isAfter(g.end)) continue;
      final x = g.x(m.date);
      final dash = Paint()
        ..color = crosshair
        ..strokeWidth = 1;
      for (var y = plot.top + 18; y < plot.bottom; y += 6) {
        canvas.drawLine(Offset(x, y), Offset(x, math.min(y + 3, plot.bottom)), dash);
      }
      canvas.drawCircle(Offset(x, plot.top + 8), 8, Paint()..color = ring);
      canvas.drawCircle(
        Offset(x, plot.top + 8),
        8,
        Paint()
          ..color = crosshair
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1,
      );
      _text(canvas, '${i + 1}', Offset(x, plot.top + 8), alignX: .5, alignY: .5);
    }

    final sel = selected;
    if (sel != null) {''')
patch(chart, '''  @override
  bool shouldRepaint(covariant _ChartPainter old) =>
      old.series != series ||''', '''  static DateTime _dayOf(DateTime d) => DateTime(d.year, d.month, d.day);

  @override
  bool shouldRepaint(covariant _ChartPainter old) =>
      old.series != series ||
      old.markers != markers ||''')

detail = 'lib/screens/biometric_detail_screen.dart'
patch(detail, "import '../calculations.dart';\n", "import '../calculations.dart';\nimport '../medications.dart';\n")
patch(detail, '''        final chartField = _kind.chartEachField''', '''        final meds = [
          for (final c in medicationChanges(widget.store.medications))
            if (!c.entry.takenOn.isBefore(DateTime(start.year, start.month, start.day))) c,
        ];
        final chartField = _kind.chartEachField''')
patch(detail, '''                              unit: chartUnit,
''', '''                              unit: chartUnit,
                              markers: [for (final c in meds) ChartMarker(c.entry.takenOn, c.description)],
''')
patch(detail, '''                                showSwatch: series.length > 1,
                              ),
                          ],''', '''                                showSwatch: series.length > 1,
                              ),
                            if (meds.isNotEmpty) ...[
                              const Divider(height: 20),
                              const Text('Medications', style: TextStyle(fontWeight: FontWeight.w800)),
                              const SizedBox(height: 4),
                              for (var i = 0; i < meds.length; i++)
                                Padding(
                                  padding: const EdgeInsets.symmetric(vertical: 3),
                                  child: Row(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Container(
                                        width: 20,
                                        height: 20,
                                        alignment: Alignment.center,
                                        decoration: BoxDecoration(
                                          shape: BoxShape.circle,
                                          border: Border.all(color: scheme.outline),
                                        ),
                                        child: Text('${i + 1}', style: const TextStyle(fontSize: 11)),
                                      ),
                                      const SizedBox(width: 8),
                                      Expanded(
                                        child: Text(
                                          '${shortDate(meds[i].entry.takenOn)} · ${meds[i].description}',
                                          style: muted,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                            ],
                          ],''')

# --- Privacy text in the app ---------------------------------------------------------------------------
patch('lib/screens/about_screen.dart',
      "'Workout records, health measurements and your local profile (name, age and gender) are stored on this Android device.",
      "'Workout records, health measurements, your medication log and your local profile (name, age and gender) are stored on this Android device.")

# --- Tests ------------------------------------------------------------------------------------------------
(ROOT/'test/medications_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/biometrics.dart';
import 'package:muscletrack_t2d/medications.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/biometric_detail_screen.dart';
import 'package:muscletrack_t2d/widgets/medication_card.dart';
import 'package:muscletrack_t2d/widgets/strength_chart.dart';

class _MemoryDb extends AppDatabase {
  final meds = <MedicationEntry>[];
  final List<BiometricReading> readings;
  var _next = 1;
  _MemoryDb({List<MedicationEntry> initial = const [], this.readings = const []}) {
    for (final m in initial) {
      meds.add(m.withId(_next++));
    }
  }
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'AS');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
  @override
  Future<List<BiometricReading>> loadBiometrics() async => readings;
  @override
  Future<List<MedicationEntry>> loadMedications() async =>
      [...meds]..sort((a, b) => a.takenOn.compareTo(b.takenOn));
  @override
  Future<int> saveMedication(MedicationEntry entry) async {
    final id = entry.id;
    if (id == null) {
      meds.add(entry.withId(_next));
      return _next++;
    }
    meds[meds.indexWhere((m) => m.id == id)] = entry;
    return id;
  }
  @override
  Future<void> deleteMedication(int id) async => meds.removeWhere((m) => m.id == id);
}

Future<void> _pump(WidgetTester tester, _MemoryDb db, Widget Function(AppStore) page) async {
  tester.view.physicalSize = const Size(1200, 3200);
  tester.view.devicePixelRatio = 2.0;
  addTearDown(tester.view.reset);
  final store = AppStore(db);
  await tester.runAsync(store.load);
  await tester.pumpWidget(MaterialApp(home: Scaffold(body: page(store))));
  await tester.pump();
}

Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
  await tester.pumpAndSettle();
}

void main() {
  test('entries are stored and read back', () {
    final m = MedicationEntry(name: 'Metformin', dose: '500 mg', takenOn: DateTime(2026, 12, 8, 21));
    final back = MedicationEntry.tryFromMap({...m.toMap(), 'id': 3})!;
    expect(back.id, 3);
    expect(back.label, 'Metformin 500 mg');
    expect(back.takenOn, DateTime(2026, 12, 8));
    expect(MedicationEntry.tryFromMap({'name': ' ', 'taken_on': '2026-12-08'}), isNull);
  });

  test('starts and dose changes are found, repeats are not', () {
    final d = (int day) => DateTime(2026, 11, day);
    final changes = medicationChanges([
      MedicationEntry(name: 'Metformin', dose: '500 mg', takenOn: d(1)),
      MedicationEntry(name: 'metformin', dose: '500 mg', takenOn: d(2)),
      MedicationEntry(name: 'Vitamin D', takenOn: d(3)),
      MedicationEntry(name: 'Metformin', dose: '1000 mg', takenOn: d(10)),
      MedicationEntry(name: 'Metformin', dose: '1000 MG', takenOn: d(11)),
    ]);
    expect(changes.map((c) => c.description), [
      'Started Metformin 500 mg',
      'Started Vitamin D',
      'Changed Metformin to 1000 mg',
    ]);
  });

  testWidgets('Home card: log a medication and log it again', (tester) async {
    final db = _MemoryDb();
    await _pump(tester, db, (store) => ListView(children: [MedicationLogCard(store: store)]));
    expect(find.text('Medication log'), findsOneWidget);
    expect(find.textContaining('Record a medication'), findsOneWidget);

    await tester.tap(find.text('Log'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save'));
    await tester.pump();
    expect(find.text('Enter the medication name'), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField, 'Medication name'), 'Metformin');
    await tester.enterText(find.widgetWithText(TextFormField, 'Dose'), '500 mg');
    await tester.tap(find.text('Save'));
    await _settle(tester);
    expect(db.meds.single.label, 'Metformin 500 mg');
    expect(find.text('Metformin 500 mg'), findsOneWidget);

    // The full log: log again today.
    await tester.tap(find.text('View all'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Log again today'));
    await _settle(tester);
    expect(db.meds, hasLength(2));
    expect(find.text('Logged Metformin 500 mg for today'), findsOneWidget);
    expect(find.textContaining("doesn't give advice about"), findsOneWidget);
  });

  testWidgets('a new entry offers recent medication names', (tester) async {
    final db = _MemoryDb(initial: [MedicationEntry(name: 'Metformin', dose: '500 mg', takenOn: DateTime(2026, 11, 1))]);
    await _pump(tester, db, (store) => ListView(children: [MedicationLogCard(store: store)]));
    await tester.tap(find.text('Log'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ActionChip, 'Metformin'));
    await tester.pump();
    expect(find.widgetWithText(TextFormField, 'Metformin'), findsOneWidget);
    expect(find.widgetWithText(TextFormField, '500 mg'), findsOneWidget);
  });

  testWidgets('weight trends mark medication changes', (tester) async {
    final now = DateTime.now();
    final day = (int ago) => now.subtract(Duration(days: ago));
    final db = _MemoryDb(
      initial: [
        MedicationEntry(name: 'Metformin', dose: '500 mg', takenOn: day(20)),
        MedicationEntry(name: 'Metformin', dose: '500 mg', takenOn: day(19)),
        MedicationEntry(name: 'Metformin', dose: '1000 mg', takenOn: day(5)),
        MedicationEntry(name: 'Old one', takenOn: day(400)),
      ],
      readings: [
        BiometricReading(id: 1, type: BiometricType.weight, measuredAt: day(25), v1: 90),
        BiometricReading(id: 2, type: BiometricType.weight, measuredAt: day(1), v1: 88),
      ],
    );
    await _pump(tester, db, (store) => BiometricDetailScreen(store: store, type: BiometricType.weight));
    final chart = tester.widget<StrengthChart>(find.byType(StrengthChart));
    expect(chart.markers.map((m) => m.label), ['Started Metformin 500 mg', 'Changed Metformin to 1000 mg']);
    expect(find.text('Medications'), findsOneWidget);
    expect(find.textContaining('Started Metformin 500 mg'), findsOneWidget);
    expect(find.textContaining('Changed Metformin to 1000 mg'), findsOneWidget);
    expect(find.textContaining('Old one'), findsNothing); // before the period
  });
}
""")

print('Applied v0.3.13 medication log')
