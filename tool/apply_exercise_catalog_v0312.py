#!/usr/bin/env python3
"""v0.3.12: exercise list for workout logging.

- Each exercise in a workout is chosen from a built-in list (searchable,
  filtered by Chest, Back, Shoulders, Arms, Legs or Core), with a custom
  name still possible. The card shows the muscles the exercise works.
- Every listed exercise maps to the muscle groups it mainly trains, so the
  workout's body parts are filled in from the exercises; the 3D body map
  adds anything else.
- Body progress counts the muscles of the exercises in each workout, which
  also covers workouts logged before this version whose exercise names
  match the list (e.g. "Bench press", "Squat").

Run after tool/apply_body_progress_v0312.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


# (name, group, primary muscles, secondary muscles, aliases)
EXERCISES = [
    # Chest
    ('Bench press', 'Chest', ['Chest'], ['Triceps', 'Shoulders'], ['Barbell bench press', 'Flat bench press', 'Bench']),
    ('Incline bench press', 'Chest', ['Chest', 'Shoulders'], ['Triceps'], ['Incline press', 'Incline barbell press']),
    ('Decline bench press', 'Chest', ['Chest'], ['Triceps'], ['Decline press']),
    ('Dumbbell bench press', 'Chest', ['Chest'], ['Triceps', 'Shoulders'], ['DB bench press', 'Dumbbell press']),
    ('Incline dumbbell press', 'Chest', ['Chest', 'Shoulders'], ['Triceps'], ['Incline DB press']),
    ('Chest press machine', 'Chest', ['Chest'], ['Triceps', 'Shoulders'], ['Chest press', 'Machine chest press']),
    ('Pectoral fly', 'Chest', ['Chest'], [], ['Pec fly', 'Pec deck', 'Machine fly', 'Pectoral fly machine', 'Chest fly']),
    ('Dumbbell fly', 'Chest', ['Chest'], ['Shoulders'], ['DB fly', 'Dumbbell flye']),
    ('Cable crossover', 'Chest', ['Chest'], ['Shoulders'], ['Cable fly', 'Cable crossovers']),
    ('Push-up', 'Chest', ['Chest'], ['Triceps', 'Shoulders', 'Core'], ['Pushup', 'Press-up', 'Press up']),
    ('Chest dip', 'Chest', ['Chest', 'Triceps'], ['Shoulders'], ['Dip', 'Dips', 'Parallel bar dip']),
    # Back
    ('Pull-up', 'Back', ['Lats'], ['Biceps', 'Upper back'], ['Pullup', 'Pull up']),
    ('Chin-up', 'Back', ['Lats', 'Biceps'], ['Upper back'], ['Chinup', 'Chin up']),
    ('Lat pulldown', 'Back', ['Lats'], ['Biceps', 'Upper back'], ['Lat pull down', 'Pulldown', 'Lat pull-down']),
    ('Straight-arm pulldown', 'Back', ['Lats'], [], ['Straight arm pulldown', 'Lat pushdown']),
    ('Barbell row', 'Back', ['Upper back', 'Lats'], ['Biceps', 'Lower back'], ['Bent-over row', 'Bent over row', 'Barbell bent-over row']),
    ('Dumbbell row', 'Back', ['Lats', 'Upper back'], ['Biceps'], ['One-arm dumbbell row', 'Single-arm row', 'DB row']),
    ('Seated cable row', 'Back', ['Upper back', 'Lats'], ['Biceps'], ['Cable row', 'Seated row']),
    ('T-bar row', 'Back', ['Upper back', 'Lats'], ['Biceps', 'Lower back'], ['T bar row']),
    ('Deadlift', 'Back', ['Hamstrings', 'Glutes', 'Lower back'], ['Upper back', 'Forearms', 'Quads'], ['Conventional deadlift', 'Barbell deadlift']),
    ('Back extension', 'Back', ['Lower back'], ['Glutes', 'Hamstrings'], ['Hyperextension', 'Back hyperextension']),
    ('Shrug', 'Back', ['Upper back'], ['Forearms'], ['Barbell shrug', 'Dumbbell shrug']),
    # Shoulders
    ('Overhead press', 'Shoulders', ['Shoulders'], ['Triceps', 'Upper back'], ['Military press', 'OHP', 'Barbell overhead press', 'Shoulder press']),
    ('Dumbbell shoulder press', 'Shoulders', ['Shoulders'], ['Triceps'], ['DB shoulder press', 'Seated dumbbell press']),
    ('Arnold press', 'Shoulders', ['Shoulders'], ['Triceps'], []),
    ('Lateral raise', 'Shoulders', ['Shoulders'], [], ['Side raise', 'Side lateral raise', 'Dumbbell lateral raise']),
    ('Front raise', 'Shoulders', ['Shoulders'], [], ['Dumbbell front raise']),
    ('Rear delt fly', 'Shoulders', ['Shoulders', 'Upper back'], [], ['Reverse fly', 'Rear delt raise', 'Reverse pec deck']),
    ('Face pull', 'Shoulders', ['Shoulders', 'Upper back'], [], ['Cable face pull']),
    ('Upright row', 'Shoulders', ['Shoulders', 'Upper back'], ['Biceps'], []),
    # Arms
    ('Barbell curl', 'Arms', ['Biceps'], ['Forearms'], ['Biceps curl', 'Bicep curl', 'EZ-bar curl', 'EZ bar curl']),
    ('Dumbbell curl', 'Arms', ['Biceps'], ['Forearms'], ['DB curl', 'Alternating dumbbell curl']),
    ('Hammer curl', 'Arms', ['Biceps', 'Forearms'], [], []),
    ('Preacher curl', 'Arms', ['Biceps'], [], []),
    ('Cable curl', 'Arms', ['Biceps'], [], []),
    ('Triceps pushdown', 'Arms', ['Triceps'], [], ['Tricep pushdown', 'Cable pushdown', 'Rope pushdown']),
    ('Skull crusher', 'Arms', ['Triceps'], [], ['Lying triceps extension']),
    ('Overhead triceps extension', 'Arms', ['Triceps'], [], ['Overhead tricep extension', 'Triceps extension']),
    ('Close-grip bench press', 'Arms', ['Triceps', 'Chest'], ['Shoulders'], ['Close grip bench press']),
    ('Bench dip', 'Arms', ['Triceps'], ['Chest', 'Shoulders'], ['Triceps dip', 'Tricep dip']),
    ('Wrist curl', 'Arms', ['Forearms'], [], ['Reverse wrist curl']),
    ("Farmer's carry", 'Arms', ['Forearms', 'Upper back'], ['Core'], ["Farmer's walk", 'Farmers carry', 'Farmers walk']),
    # Legs
    ('Back squat', 'Legs', ['Quads', 'Glutes'], ['Hamstrings', 'Lower back', 'Core'], ['Squat', 'Barbell squat']),
    ('Front squat', 'Legs', ['Quads'], ['Glutes', 'Core'], []),
    ('Goblet squat', 'Legs', ['Quads', 'Glutes'], ['Core'], []),
    ('Bulgarian split squat', 'Legs', ['Quads', 'Glutes'], ['Hamstrings'], ['Bulgarian squat', 'Split squat', 'Rear-foot elevated split squat']),
    ('Lunge', 'Legs', ['Quads', 'Glutes'], ['Hamstrings'], ['Walking lunge', 'Reverse lunge', 'Dumbbell lunge']),
    ('Leg press', 'Legs', ['Quads', 'Glutes'], ['Hamstrings'], []),
    ('Hack squat', 'Legs', ['Quads'], ['Glutes'], []),
    ('Step-up', 'Legs', ['Quads', 'Glutes'], [], ['Step up', 'Box step-up']),
    ('Leg extension', 'Legs', ['Quads'], [], []),
    ('Romanian deadlift', 'Legs', ['Hamstrings', 'Glutes'], ['Lower back'], ['RDL', 'Stiff-leg deadlift', 'Stiff leg deadlift']),
    ('Leg curl', 'Legs', ['Hamstrings'], ['Calves'], ['Lying leg curl', 'Seated leg curl', 'Hamstring curl']),
    ('Good morning', 'Legs', ['Hamstrings', 'Lower back'], ['Glutes'], []),
    ('Hip thrust', 'Legs', ['Glutes'], ['Hamstrings'], ['Barbell hip thrust']),
    ('Glute bridge', 'Legs', ['Glutes'], ['Hamstrings'], []),
    ('Hip abduction', 'Legs', ['Glutes'], [], ['Abductor machine']),
    ('Standing calf raise', 'Legs', ['Calves'], [], ['Calf raise']),
    ('Seated calf raise', 'Legs', ['Calves'], [], []),
    # Core
    ('Plank', 'Core', ['Core'], ['Shoulders'], ['Front plank']),
    ('Side plank', 'Core', ['Core'], [], []),
    ('Crunch', 'Core', ['Core'], [], ['Sit-up', 'Situp', 'Sit up', 'Ab crunch']),
    ('Cable crunch', 'Core', ['Core'], [], []),
    ('Hanging leg raise', 'Core', ['Core'], ['Forearms'], ['Leg raise', 'Hanging knee raise']),
    ('Russian twist', 'Core', ['Core'], [], []),
    ('Ab wheel rollout', 'Core', ['Core'], ['Lats', 'Shoulders'], ['Ab rollout', 'Ab wheel']),
    ('Mountain climber', 'Core', ['Core'], ['Shoulders'], []),
]

PARTS = ['Chest', 'Shoulders', 'Biceps', 'Triceps', 'Forearms', 'Core', 'Upper back', 'Lats',
         'Lower back', 'Glutes', 'Quads', 'Hamstrings', 'Calves']
for name, group, primary, secondary, aliases in EXERCISES:
    assert group in ['Chest', 'Back', 'Shoulders', 'Arms', 'Legs', 'Core'], name
    assert primary and set(primary + secondary) <= set(PARTS), name


def dart_str(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def dart_list(items):
    return '[' + ', '.join(dart_str(i) for i in items) + ']'


entries = []
for name, group, primary, secondary, aliases in EXERCISES:
    extra = ''
    if secondary:
        extra += f', secondary: {dart_list(secondary)}'
    if aliases:
        extra += f', aliases: {dart_list(aliases)}'
    entries.append(f'    ExerciseType({dart_str(name)}, {dart_str(group)}, {dart_list(primary)}{extra}),')

# --- Catalog -------------------------------------------------------------------------
(ROOT/'lib/exercise_catalog.dart').write_text(r'''import 'models.dart';

/// A listed exercise and the muscle groups it trains. [primary] muscles
/// count toward Body progress; [secondary] ones are shown for information.
class ExerciseType {
  final String name;
  final String group;
  final List<String> primary;
  final List<String> secondary;
  final List<String> aliases;

  const ExerciseType(
    this.name,
    this.group,
    this.primary, {
    this.secondary = const [],
    this.aliases = const [],
  });

  /// e.g. "Chest · also Triceps, Shoulders".
  String get muscles => secondary.isEmpty
      ? primary.join(', ')
      : '${primary.join(', ')} · also ${secondary.join(', ')}';
}

class ExerciseCatalog {
  static const groups = ['Chest', 'Back', 'Shoulders', 'Arms', 'Legs', 'Core'];

  static const all = <ExerciseType>[
''' + '\n'.join(entries) + r'''
  ];

  static String _key(String text) =>
      text.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), ' ').trim();

  static final Map<String, ExerciseType> _index = {
    for (final type in all)
      for (final name in [type.name, ...type.aliases]) _key(name): type,
  };

  /// The listed exercise called [name] (case, punctuation and a plural
  /// "s" are ignored), or null for a custom exercise.
  static ExerciseType? find(String name) {
    final key = _key(name);
    if (key.isEmpty) return null;
    return _index[key] ??
        (key.endsWith('es') ? _index[key.substring(0, key.length - 2)] : null) ??
        (key.endsWith('s') ? _index[key.substring(0, key.length - 1)] : null);
  }

  /// Primary muscle groups of the named exercises.
  static Set<String> musclesFor(Iterable<String> names) => {
        for (final name in names) ...?find(name)?.primary,
      };

  /// Body parts a workout trained: those marked on the 3D body map plus
  /// the primary muscles of its listed exercises.
  static Set<String> trainedParts(WorkoutSession workout) => {
        ...workout.bodyParts,
        ...musclesFor(workout.sets.map((s) => s.exerciseName)),
      };

  /// Listed exercises matching every word of [query] (in the name, another
  /// name or a muscle group), optionally only those in [group].
  static List<ExerciseType> search(String query, {String? group}) {
    final words = _key(query).split(' ').where((w) => w.isNotEmpty).toList();
    return [
      for (final type in all)
        if ((group == null || type.group == group) &&
            words.every((w) =>
                _key([type.name, ...type.aliases, ...type.primary].join(' ')).contains(w)))
          type,
    ];
  }
}
''')

# --- Picker --------------------------------------------------------------------------
(ROOT/'lib/widgets/exercise_picker.dart').write_text(r'''import 'package:flutter/material.dart';

import '../exercise_catalog.dart';

/// Shows the exercise list and returns the chosen (or custom) name.
Future<String?> showExercisePicker(BuildContext context, {String current = ''}) =>
    showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      useSafeArea: true,
      builder: (_) => _ExercisePicker(current: current),
    );

class _ExercisePicker extends StatefulWidget {
  final String current;
  const _ExercisePicker({required this.current});

  @override
  State<_ExercisePicker> createState() => _ExercisePickerState();
}

class _ExercisePickerState extends State<_ExercisePicker> {
  final _search = TextEditingController();
  String? _group;

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final query = _search.text.trim();
    final matches = ExerciseCatalog.search(query, group: _group);
    final current = ExerciseCatalog.find(widget.current);
    final scheme = Theme.of(context).colorScheme;

    return FractionallySizedBox(
      heightFactor: .9,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Padding(
            padding: EdgeInsets.symmetric(horizontal: 20),
            child: Text(
              'Choose an exercise',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w900),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: TextField(
              controller: _search,
              textInputAction: TextInputAction.search,
              onChanged: (_) => setState(() {}),
              decoration: InputDecoration(
                labelText: 'Search exercises',
                hintText: 'e.g. bench press, squat, chest',
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: query.isEmpty
                    ? null
                    : IconButton(
                        tooltip: 'Clear',
                        onPressed: () => setState(_search.clear),
                        icon: const Icon(Icons.close_rounded),
                      ),
              ),
            ),
          ),
          SizedBox(
            height: 44,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              children: [
                for (final group in <String?>[null, ...ExerciseCatalog.groups])
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: ChoiceChip(
                      label: Text(group ?? 'All'),
                      selected: _group == group,
                      onSelected: (_) => setState(() => _group = group),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 4),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.only(bottom: 24),
              children: [
                for (final group in ExerciseCatalog.groups)
                  if (matches.any((e) => e.group == group)) ...[
                    Padding(
                      padding: const EdgeInsets.fromLTRB(20, 14, 20, 4),
                      child: Text(
                        group.toUpperCase(),
                        style: TextStyle(
                          color: scheme.primary,
                          fontSize: 12,
                          fontWeight: FontWeight.w900,
                          letterSpacing: 1,
                        ),
                      ),
                    ),
                    for (final type in matches.where((e) => e.group == group))
                      ListTile(
                        title: Text(type.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                        subtitle: Text(type.muscles),
                        trailing: identical(type, current)
                            ? Icon(Icons.check_rounded, color: scheme.primary)
                            : null,
                        onTap: () => Navigator.pop(context, type.name),
                      ),
                  ],
                // Below the matches, so a search such as "chest" lists exercises first.
                if (query.isNotEmpty && ExerciseCatalog.find(query) == null)
                  ListTile(
                    leading: const Icon(Icons.add_circle_outline_rounded),
                    title: Text('Use "$query"'),
                    subtitle: const Text(
                      'Custom exercise. Mark the muscles it works with the 3D body map.',
                    ),
                    onTap: () => Navigator.pop(context, query),
                  ),
                if (matches.isEmpty && query.isEmpty)
                  const Padding(
                    padding: EdgeInsets.all(24),
                    child: Text('No exercises in this group.'),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
''')

# --- Workout logging ------------------------------------------------------------------
screen = 'lib/screens/strength_workout_screen.dart'
patch(screen, "import 'body_map_picker_screen.dart';\n",
      "import '../exercise_catalog.dart';\nimport '../widgets/exercise_picker.dart';\nimport 'body_map_picker_screen.dart';\n")

# The exercise name comes from the list.
patch(screen, '''                    child: TextField(
                      controller: exercise.name,
                      onChanged: (_) => setState(() {}),
                      decoration: const InputDecoration(
                        labelText: 'Exercise',
                        hintText: 'e.g. Bench Press',
                      ),
                    ),''', '''                    child: TextField(
                      controller: exercise.name,
                      readOnly: true,
                      onTap: () => _chooseExercise(exercise),
                      decoration: const InputDecoration(
                        labelText: 'Exercise',
                        hintText: 'Choose from the list',
                        suffixIcon: Icon(Icons.arrow_drop_down_rounded),
                      ),
                    ),''')
patch(screen, '''              const SizedBox(height: 12),
              Row(
                children: [
                  const SizedBox(width: 34),''', '''              if (ExerciseCatalog.find(exercise.name.text) case final type?)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: _MuscleLine(type),
                ),
              const SizedBox(height: 12),
              Row(
                children: [
                  const SizedBox(width: 34),''')
patch(screen, '''  Widget _exerciseCard(int index) {''', '''  Future<void> _chooseExercise(_DraftExercise exercise) async {
    final name = await showExercisePicker(context, current: exercise.name.text);
    if (name == null || !mounted) return;
    setState(() => exercise.name.text = name);
  }

  /// Primary muscles of the exercises chosen so far.
  Set<String> get _exerciseMuscles =>
      ExerciseCatalog.musclesFor(_exercises.map((e) => e.name.text));

  /// Body parts marked on the 3D body map rather than implied by the
  /// workout's listed exercises.
  static Set<String> _markedParts(WorkoutSession? workout) => workout == null
      ? <String>{}
      : workout.bodyParts.toSet().difference(
          ExerciseCatalog.musclesFor(workout.sets.map((s) => s.exerciseName)));

  Widget _exerciseCard(int index) {''')
patch(screen, '    _selectedBodyParts = {...?existing?.bodyParts};\n',
      '    _selectedBodyParts = _markedParts(existing);\n')
patch(screen, '    _selectedBodyParts = {...source.bodyParts};\n',
      '    _selectedBodyParts = _markedParts(source);\n')
patch(screen, '      bodyParts: _selectedBodyParts.toList()..sort(),\n', '''      bodyParts: {
        ..._selectedBodyParts,
        ...ExerciseCatalog.musclesFor(sets.map((s) => s.exerciseName)),
      }.toList()
        ..sort(),
''')

# The 3D body map shows the exercises' muscles too; what it adds is kept.
patch(screen, '''                      builder: (_) => BodyMapPickerScreen(
                        initial: _selectedBodyParts,
                      ),
                    ),
                  );
                  if (selected != null && mounted) {
                    setState(() => _selectedBodyParts = selected);
                  }''', '''                      builder: (_) => BodyMapPickerScreen(
                        initial: {..._selectedBodyParts, ..._exerciseMuscles},
                      ),
                    ),
                  );
                  if (selected != null && mounted) {
                    setState(() => _selectedBodyParts =
                        selected.difference(_exerciseMuscles));
                  }''')

# "Body parts worked" lists the exercises' muscles and the marked ones.
patch(screen, '          if (_selectedBodyParts.isNotEmpty) ...[\n',
      '          if (_selectedBodyParts.isNotEmpty || _exerciseMuscles.isNotEmpty) ...[\n')
patch(screen, '''                  const Text(
                    'Body parts worked',
                    style: TextStyle(fontWeight: FontWeight.w900),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: _selectedBodyParts
                        .map(
                          (part) => Chip(
                            visualDensity: VisualDensity.compact,
                            label: Text(part),
                            onDeleted: () => setState(
                              () => _selectedBodyParts.remove(part),
                            ),
                          ),
                        )
                        .toList(),
                  ),''', '''                  const Text(
                    'Body parts worked',
                    style: TextStyle(fontWeight: FontWeight.w900),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'From your exercises and the 3D body map. These count toward Body progress.',
                    style: TextStyle(fontSize: 12, color: context.tone(0xFF687871)),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: [
                      for (final part in _exerciseMuscles)
                        Chip(
                          visualDensity: VisualDensity.compact,
                          avatar: const Icon(Icons.fitness_center_rounded, size: 16),
                          label: Text(part),
                        ),
                      for (final part in _selectedBodyParts.difference(_exerciseMuscles))
                        Chip(
                          visualDensity: VisualDensity.compact,
                          avatar: const Icon(Icons.view_in_ar_rounded, size: 16),
                          label: Text(part),
                          onDeleted: () => setState(
                            () => _selectedBodyParts.remove(part),
                          ),
                        ),
                    ],
                  ),''')

text = (ROOT/screen).read_text()
(ROOT/screen).write_text(text.rstrip('\n') + r'''

/// The muscles a listed exercise works, under its name.
class _MuscleLine extends StatelessWidget {
  final ExerciseType type;
  const _MuscleLine(this.type);

  @override
  Widget build(BuildContext context) {
    final muted = context.tone(0xFF687871);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(Icons.accessibility_new_rounded, size: 16, color: Theme.of(context).colorScheme.primary),
        const SizedBox(width: 6),
        Expanded(
          child: Text.rich(
            TextSpan(
              children: [
                TextSpan(
                  text: type.primary.join(', '),
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
                if (type.secondary.isNotEmpty)
                  TextSpan(text: ' · also ${type.secondary.join(', ')}'),
              ],
            ),
            style: TextStyle(fontSize: 12, color: muted),
          ),
        ),
      ],
    );
  }
}
''')

# --- Body progress counts the exercises' muscles ------------------------------------------
patch('lib/body_progress.dart', "import 'models.dart';\n",
      "import 'exercise_catalog.dart';\nimport 'models.dart';\n")
patch('lib/body_progress.dart', '      final trained = workout.bodyParts.toSet();\n',
      '      final trained = ExerciseCatalog.trainedParts(workout);\n')
progress = 'lib/screens/body_progress_screen.dart'
patch(progress, "import '../body_progress.dart';\n",
      "import '../body_progress.dart';\nimport '../exercise_catalog.dart';\n")
patch(progress, '      for (final part in workout.bodyParts.toSet()) {\n',
      '      for (final part in ExerciseCatalog.trainedParts(workout)) {\n')
patch(progress, "'Select the muscles you trained with the 3D body map when you log a workout.'",
      "'Choose your exercises from the list, or mark muscles on the 3D body map, when you log a workout.'")
patch(progress, "'Use the 3D body map when logging a workout to build your body-part training history.'",
      "'Choose exercises from the list or use the 3D body map when logging a workout to build your body-part training history.'")
patch(progress, "'Number of workout sessions in which each body part was selected.'",
      "'Number of workout sessions that trained each body part.'")

# --- Tests ------------------------------------------------------------------------------
patch('test/copy_workout_test.dart',
      "    await tester.enterText(find.widgetWithText(TextField, 'Exercise').first, 'Squat');\n    await tester.pump();\n",
      """    await tester.tap(find.widgetWithText(TextField, 'Exercise').first);
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, 'Search exercises'), 'squat');
    await tester.pump();
    await tester.tap(find.text('Back squat'));
    await tester.pumpAndSettle();
    expect(find.text('Back squat'), findsOneWidget);
""")

(ROOT/'test/exercise_catalog_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/body_progress.dart';
import 'package:muscletrack_t2d/exercise_catalog.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/strength_workout_screen.dart';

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

ExerciseSetRecord _set(String name) =>
    ExerciseSetRecord(exerciseName: name, setNumber: 1, reps: 10, weightKg: 20);

void main() {
  test('finds exercises by name, other names and plurals', () {
    expect(ExerciseCatalog.find('Bench Press')?.name, 'Bench press');
    expect(ExerciseCatalog.find('pec deck')?.name, 'Pectoral fly');
    expect(ExerciseCatalog.find('Bulgarian squats')?.name, 'Bulgarian split squat');
    expect(ExerciseCatalog.find('Squat')?.primary, ['Quads', 'Glutes']);
    expect(ExerciseCatalog.find('pull ups')?.name, 'Pull-up');
    expect(ExerciseCatalog.find('My own move'), isNull);
    expect(ExerciseCatalog.find(''), isNull);
  });

  test('every exercise uses the body map muscle groups, with no name clashes', () {
    for (final type in ExerciseCatalog.all) {
      expect(ExerciseCatalog.groups, contains(type.group));
      expect(type.primary, isNotEmpty);
      for (final part in [...type.primary, ...type.secondary]) {
        expect(BodyProgress.parts, contains(part), reason: type.name);
      }
      expect(ExerciseCatalog.find(type.name), same(type));
    }
    expect(ExerciseCatalog.all.map((t) => t.name.toLowerCase()).toSet().length,
        ExerciseCatalog.all.length);
    // Each name or other name points to exactly one exercise.
    final owners = <String, Set<String>>{};
    for (final type in ExerciseCatalog.all) {
      for (final n in [type.name, ...type.aliases]) {
        final key = n.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), ' ').trim();
        owners.putIfAbsent(key, () => {}).add(type.name);
      }
    }
    expect(owners.entries.where((e) => e.value.length > 1), isEmpty);
    for (final type in ExerciseCatalog.all) {
      for (final n in type.aliases) {
        expect(ExerciseCatalog.find(n), same(type), reason: n);
      }
    }
  });

  test('search matches names and muscle groups', () {
    expect(ExerciseCatalog.search('bulgarian').map((e) => e.name), ['Bulgarian split squat']);
    expect(ExerciseCatalog.search('', group: 'Chest').every((e) => e.group == 'Chest'), isTrue);
    expect(ExerciseCatalog.search('calves').map((e) => e.name),
        containsAll(['Standing calf raise', 'Seated calf raise']));
  });

  test('body progress counts the muscles of listed exercises', () {
    final now = DateTime(2026, 12, 4, 12);
    final workouts = [
      WorkoutSession(date: now, workoutType: 'Strength', durationMin: 40,
          sets: [_set('Bench press'), _set('Pectoral fly')]),
      WorkoutSession(date: now, workoutType: 'Strength', durationMin: 40,
          bodyParts: const ['Core'], sets: [_set('Bulgarian squats'), _set('My own move')]),
    ];
    expect(ExerciseCatalog.trainedParts(workouts[1]), {'Core', 'Quads', 'Glutes'});
    final p = BodyProgress.of(workouts, ProgressPeriod.week, now: now);
    expect(p.workouts, 2);
    expect(p.count('Chest'), 1); // once per workout, not per exercise
    expect(p.count('Quads'), 1);
    expect(p.count('Core'), 1);
    expect(p.count('Triceps'), 0); // secondary muscles do not count
  });

  testWidgets('choosing an exercise from the list fills the body parts worked',
      (tester) async {
    tester.view.physicalSize = const Size(1080, 12000);
    tester.view.devicePixelRatio = 2.6;
    addTearDown(tester.view.reset);
    final db = _MemoryDb();
    final store = AppStore(db);
    await tester.runAsync(store.load);
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: Text('Home'))));
    tester.state<NavigatorState>(find.byType(Navigator))
        .push(MaterialPageRoute<void>(builder: (_) => StrengthWorkoutScreen(store: store)));
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(TextField, 'Exercise'));
    await tester.pumpAndSettle();
    expect(find.text('Choose an exercise'), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextField, 'Search exercises'), 'bulgarian');
    await tester.pump();
    await tester.tap(find.text('Bulgarian split squat'));
    await tester.pumpAndSettle();

    expect(find.text('Choose an exercise'), findsNothing);
    expect(find.text('Bulgarian split squat'), findsOneWidget);
    expect(find.text('Quads, Glutes · also Hamstrings'), findsOneWidget);
    expect(find.text('Body parts worked'), findsOneWidget);
    expect(find.widgetWithText(Chip, 'Quads'), findsOneWidget);
    expect(find.widgetWithText(Chip, 'Glutes'), findsOneWidget);

    await tester.enterText(find.widgetWithText(TextField, 'Reps').first, '10');
    await tester.pump();
    await tester.ensureVisible(find.text('Save Workout'));
    await tester.tap(find.text('Save Workout'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
    await tester.pumpAndSettle();
    expect(db.workouts.single.sets.first.exerciseName, 'Bulgarian split squat');
    expect(db.workouts.single.bodyParts, ['Glutes', 'Quads']);
    expect(find.text('Home'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('a custom exercise can still be named', (tester) async {
    tester.view.physicalSize = const Size(1080, 12000);
    tester.view.devicePixelRatio = 2.6;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: StrengthWorkoutScreen(store: store)));
    await tester.pump();

    await tester.tap(find.widgetWithText(TextField, 'Exercise'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, 'Search exercises'), 'Sled push');
    await tester.pump();
    await tester.tap(find.text('Use "Sled push"'));
    await tester.pumpAndSettle();
    expect(find.text('Sled push'), findsOneWidget);
    expect(find.text('Body parts worked'), findsNothing);
  });
}
""")

print('Applied v0.3.12 exercise list')
