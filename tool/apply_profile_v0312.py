#!/usr/bin/env python3
"""v0.3.12: a personal profile.

- The welcome page asks for name, age and gender (Male / Female / Others).
- Tapping your initials at the top right of Home opens "Your account",
  where the same details can be edited.
- Age and gender are stored on the device with the name (database v4;
  existing profiles keep their name and can add the rest later).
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


# --- Model --------------------------------------------------------------------
patch('lib/models.dart', '''class UserProfile {
  final String name;

  const UserProfile({required this.name});

  Map<String, Object?> toMap() => {
        'id': 1,
        'name': name,
      };

  factory UserProfile.fromMap(Map<String, Object?> map) => UserProfile(
        name: (map['name'] as String?) ?? '',
      );
}''', '''class UserProfile {
  static const genders = ['Male', 'Female', 'Others'];

  final String name;
  final int? age;
  final String? gender;

  const UserProfile({required this.name, this.age, this.gender});

  /// Up to two letters for the account badge, e.g. "Sam Lee" -> "SL".
  String get initials {
    final parts = name.trim().split(RegExp(r'\\s+'));
    if (parts.isEmpty || parts.first.isEmpty) return 'MT';
    if (parts.length == 1) {
      final word = parts.first;
      return word.substring(0, word.length < 2 ? word.length : 2).toUpperCase();
    }
    return '${parts.first[0]}${parts.last[0]}'.toUpperCase();
  }

  Map<String, Object?> toMap() => {
        'id': 1,
        'name': name,
        'age': age,
        'gender': gender,
      };

  factory UserProfile.fromMap(Map<String, Object?> map) => UserProfile(
        name: (map['name'] as String?) ?? '',
        age: (map['age'] as num?)?.toInt(),
        gender: map['gender'] as String?,
      );
}''')

# --- Database v4: age and gender ---------------------------------------------
db = 'lib/app_database.dart'
patch(db, '      version: 3,\n', '      version: 4,\n')
patch(db, '''          CREATE TABLE profile(
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
          )''', '''          CREATE TABLE profile(
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT
          )''')
patch(db, """          ''');
        }
      },
    );""", """          ''');
        }
        if (oldVersion < 4) {
          await db.execute('ALTER TABLE profile ADD COLUMN age INTEGER');
          await db.execute('ALTER TABLE profile ADD COLUMN gender TEXT');
        }
      },
    );""")

# --- Shared profile form ---------------------------------------------------------
(ROOT/'lib/widgets/profile_form.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../models.dart';

/// Name, age and gender: used on the welcome page and the account screen.
class ProfileForm extends StatefulWidget {
  final UserProfile? initial;
  final String submitLabel;
  final IconData submitIcon;
  final Future<void> Function(UserProfile profile) onSubmit;

  const ProfileForm({
    super.key,
    this.initial,
    required this.submitLabel,
    required this.submitIcon,
    required this.onSubmit,
  });

  @override
  State<ProfileForm> createState() => _ProfileFormState();
}

class _ProfileFormState extends State<ProfileForm> {
  final _formKey = GlobalKey<FormState>();
  late final _name = TextEditingController(text: widget.initial?.name ?? '');
  late final _age = TextEditingController(text: widget.initial?.age?.toString() ?? '');
  late String? _gender = widget.initial?.gender;
  bool _saving = false;

  @override
  void dispose() {
    _name.dispose();
    _age.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _saving = true);
    await widget.onSubmit(UserProfile(
      name: _name.text.trim(),
      age: int.parse(_age.text),
      gender: _gender,
    ));
    if (mounted) setState(() => _saving = false);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextFormField(
            controller: _name,
            textCapitalization: TextCapitalization.words,
            decoration: const InputDecoration(
              labelText: 'Name or nickname',
              prefixIcon: Icon(Icons.person_outline_rounded),
            ),
            validator: (v) =>
                v == null || v.trim().isEmpty ? 'Enter a name or nickname' : null,
          ),
          const SizedBox(height: 14),
          TextFormField(
            controller: _age,
            keyboardType: TextInputType.number,
            inputFormatters: [
              FilteringTextInputFormatter.digitsOnly,
              LengthLimitingTextInputFormatter(3),
            ],
            decoration: const InputDecoration(
              labelText: 'Age',
              suffixText: 'years',
              prefixIcon: Icon(Icons.cake_outlined),
            ),
            validator: (v) {
              final age = int.tryParse(v ?? '');
              if (age == null) return 'Enter your age';
              if (age < 18) return 'MuscleTrack is for adults aged 18 and over';
              if (age > 100) return 'Enter an age between 18 and 100';
              return null;
            },
          ),
          const SizedBox(height: 16),
          FormField<String>(
            initialValue: _gender,
            validator: (v) => v == null ? 'Choose one' : null,
            builder: (field) => Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Gender', style: theme.textTheme.labelLarge),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: SegmentedButton<String>(
                    segments: [
                      for (final g in UserProfile.genders)
                        ButtonSegment(value: g, label: Text(g)),
                    ],
                    selected: {if (_gender != null) _gender!},
                    emptySelectionAllowed: true,
                    showSelectedIcon: false,
                    onSelectionChanged: (choice) {
                      setState(() => _gender = choice.isEmpty ? null : choice.first);
                      field.didChange(_gender);
                    },
                  ),
                ),
                if (field.hasError)
                  Padding(
                    padding: const EdgeInsets.only(top: 6, left: 12),
                    child: Text(
                      field.errorText!,
                      style: TextStyle(color: theme.colorScheme.error, fontSize: 12),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 22),
          FilledButton.icon(
            onPressed: _saving ? null : _submit,
            icon: _saving
                ? const SizedBox.square(
                    dimension: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : Icon(widget.submitIcon),
            label: Padding(
              padding: const EdgeInsets.symmetric(vertical: 14),
              child: Text(widget.submitLabel),
            ),
          ),
        ],
      ),
    );
  }
}
''')

# --- Welcome page ------------------------------------------------------------------
onboarding = 'lib/screens/onboarding_screen.dart'
patch(onboarding, '''import '../app_store.dart';
import '../models.dart';
''', '''import '../app_store.dart';
import '../widgets/profile_form.dart';
''')
patch(onboarding, '''class _OnboardingScreenState extends State<OnboardingScreen> {
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  bool _saving = false;

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _saving = true);

    // Legacy profile fields are retained for database compatibility only.
    // Version 0.3 does not ask the user for health or body-composition data.
    await widget.store.saveProfile(
      UserProfile(name: _name.text.trim()),
    );

    if (mounted) setState(() => _saving = false);
  }
''', '''class _OnboardingScreenState extends State<OnboardingScreen> {
''')
text = (ROOT/onboarding).read_text()
start = text.index('            Card(\n              child: Padding(\n                padding: const EdgeInsets.all(18),\n                child: Form(')
end = text.index("            const SizedBox(height: 14),\n            Text(\n              'No account or cloud sync is required.',")
text = text[:start] + '''            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Tell us about you',
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w900,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'This personalises MuscleTrack. It stays on this device.',
                      style: TextStyle(
                        fontSize: 12,
                        color: context.tone(0xFF687871),
                      ),
                    ),
                    const SizedBox(height: 16),
                    ProfileForm(
                      submitLabel: 'Start training log',
                      submitIcon: Icons.arrow_forward_rounded,
                      onSubmit: widget.store.saveProfile,
                    ),
                  ],
                ),
              ),
            ),
''' + text[end:]
(ROOT/onboarding).write_text(text)

# --- Account screen ----------------------------------------------------------------
(ROOT/'lib/screens/account_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_colors.dart';
import '../app_store.dart';
import '../widgets/profile_form.dart';

/// Edit your name, age and gender. Opened from your initials on Home.
class AccountScreen extends StatelessWidget {
  final AppStore store;
  const AccountScreen({super.key, required this.store});

  @override
  Widget build(BuildContext context) {
    final profile = store.profile!;
    final details = [
      if (profile.age != null) '${profile.age} years',
      if (profile.gender != null) profile.gender!,
    ].join(' • ');

    return Scaffold(
      appBar: AppBar(title: const Text('Your account')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
        children: [
          Center(
            child: CircleAvatar(
              radius: 38,
              backgroundColor: context.tone(0xFF087B55),
              child: Text(
                profile.initials,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 26,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ),
          ),
          const SizedBox(height: 10),
          Text(
            profile.name,
            textAlign: TextAlign.center,
            style: Theme.of(context)
                .textTheme
                .headlineSmall
                ?.copyWith(fontWeight: FontWeight.w900),
          ),
          if (details.isNotEmpty)
            Text(
              details,
              textAlign: TextAlign.center,
              style: TextStyle(color: context.tone(0xFF687871)),
            ),
          const SizedBox(height: 18),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: ProfileForm(
                initial: profile,
                submitLabel: 'Save changes',
                submitIcon: Icons.check_rounded,
                onSubmit: (updated) async {
                  final messenger = ScaffoldMessenger.of(context);
                  final navigator = Navigator.of(context);
                  await store.saveProfile(updated);
                  messenger.showSnackBar(
                    const SnackBar(content: Text('Profile updated')),
                  );
                  navigator.pop();
                },
              ),
            ),
          ),
          const SizedBox(height: 12),
          Text(
            'Your profile stays on this device.',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}
''')

# --- Home: initials open the account ---------------------------------------------------
home = 'lib/screens/home_screen.dart'
patch(home, "import 'dart:math' as math;\n", '')
patch(home, "import 'activity_progress_screen.dart';\n",
      "import 'account_screen.dart';\nimport 'activity_progress_screen.dart';\n")
patch(home, '''  String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\\s+'));
    if (parts.isEmpty || parts.first.isEmpty) return 'MT';
    if (parts.length == 1) {
      return parts.first.substring(0, math.min(2, parts.first.length)).toUpperCase();
    }
    return '${parts.first[0]}${parts.last[0]}'.toUpperCase();
  }

''', '')
patch(home, '        _Header(initials: _initials(profile.name)),\n', '''        _Header(
          initials: profile.initials,
          onAccount: () => Navigator.push(
            context,
            MaterialPageRoute(builder: (_) => AccountScreen(store: store)),
          ),
        ),
''')
patch(home, '''class _Header extends StatelessWidget {
  final String initials;
  const _Header({required this.initials});''', '''class _Header extends StatelessWidget {
  final String initials;
  final VoidCallback onAccount;
  const _Header({required this.initials, required this.onAccount});''')
patch(home, '''      CircleAvatar(
        radius: 20,
        backgroundColor: context.tone(0xFF087B55),
        child: Text(
          initials,
          style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800),
        ),
      ),
    ],
  );
}''', '''      Tooltip(
        message: 'Your account',
        child: InkResponse(
          onTap: onAccount,
          radius: 26,
          child: CircleAvatar(
            radius: 20,
            backgroundColor: context.tone(0xFF087B55),
            child: Text(
              initials,
              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800),
            ),
          ),
        ),
      ),
    ],
  );
}''')

# --- In-app privacy text ---------------------------------------------------------------
patch('lib/screens/about_screen.dart',
      'Workout records and your local profile are stored on this Android device.',
      'Workout records and your local profile (name, age and gender) are stored on this Android device.')

# --- Version ----------------------------------------------------------------------
pub = ROOT/'pubspec.yaml'
p = pub.read_text()
p = re.sub(r'^version:\s*.*$', 'version: 0.3.12+42', p, flags=re.M)
pub.write_text(p)

# --- Tests ------------------------------------------------------------------------
(ROOT/'test/profile_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/main.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/account_screen.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _MemoryDb extends AppDatabase {
  UserProfile? profile;
  _MemoryDb([this.profile]);
  @override
  Future<UserProfile?> loadProfile() async => profile;
  @override
  Future<void> saveProfile(UserProfile value) async => profile = value;
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
}

Future<AppStore> _pumpApp(WidgetTester tester, _MemoryDb db) async {
  SharedPreferences.setMockInitialValues({});
  // Wide enough for the test font, which draws every letter as a square.
  tester.view.physicalSize = const Size(1200, 2400);
  tester.view.devicePixelRatio = 2.0;
  addTearDown(tester.view.reset);
  final store = AppStore(db);
  await store.load();
  await tester.pumpWidget(MuscleTrackApp(store: store));
  await tester.pump(const Duration(milliseconds: 200));
  return store;
}

Future<void> _wait(WidgetTester tester, [int ms = 500]) async {
  for (var i = 0; i < ms ~/ 50; i++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
}

void main() {
  test('profile keeps age and gender and reads older profiles', () {
    const profile = UserProfile(name: 'Sam Lee', age: 29, gender: 'Female');
    final copy = UserProfile.fromMap(profile.toMap());
    expect(copy.name, 'Sam Lee');
    expect(copy.age, 29);
    expect(copy.gender, 'Female');
    expect(copy.initials, 'SL');

    final legacy = UserProfile.fromMap({'id': 1, 'name': 'Amar'});
    expect(legacy.age, isNull);
    expect(legacy.gender, isNull);
    expect(legacy.initials, 'AM');
  });

  testWidgets('welcome page asks for name, age and gender', (tester) async {
    final db = _MemoryDb();
    final store = await _pumpApp(tester, db);

    await tester.ensureVisible(find.text('Start training log'));
    await tester.tap(find.text('Start training log'));
    await _wait(tester);
    expect(find.text('Enter a name or nickname'), findsOneWidget);
    expect(find.text('Enter your age'), findsOneWidget);
    expect(find.text('Choose one'), findsOneWidget);

    await tester.enterText(find.widgetWithText(TextFormField, 'Name or nickname'), 'Sam Lee');
    await tester.enterText(find.widgetWithText(TextFormField, 'Age'), '17');
    await tester.ensureVisible(find.text('Others'));
    await tester.tap(find.text('Others'));
    await tester.ensureVisible(find.text('Start training log'));
    await tester.tap(find.text('Start training log'));
    await _wait(tester);
    expect(find.text('MuscleTrack is for adults aged 18 and over'), findsOneWidget);
    expect(db.profile, isNull);

    await tester.enterText(find.widgetWithText(TextFormField, 'Age'), '29');
    await tester.ensureVisible(find.text('Start training log'));
    await tester.tap(find.text('Start training log'));
    await _wait(tester);
    expect(db.profile?.name, 'Sam Lee');
    expect(db.profile?.age, 29);
    expect(db.profile?.gender, 'Others');
    expect(store.profile?.initials, 'SL');
    expect(find.text('SL'), findsOneWidget); // Home shows the account badge
  });

  testWidgets('tapping the initials on Home opens the account to edit',
      (tester) async {
    final db = _MemoryDb(const UserProfile(name: 'Amar Sidhu', age: 30, gender: 'Male'));
    await _pumpApp(tester, db);

    await tester.tap(find.text('AS'));
    await _wait(tester, 1200);
    expect(find.byType(AccountScreen), findsOneWidget);
    expect(find.text('30 years • Male'), findsOneWidget);

    await tester.enterText(find.widgetWithText(TextFormField, 'Age'), '31');
    await tester.ensureVisible(find.text('Save changes'));
    await tester.tap(find.text('Save changes'));
    // Android page transitions take up to about 0.8 s.
    await _wait(tester, 1200);
    expect(db.profile?.age, 31);
    expect(db.profile?.gender, 'Male');
    expect(find.byType(AccountScreen), findsNothing);
    expect(find.text('Profile updated'), findsOneWidget);
  });
}
""")

print('Applied v0.3.12 personal profile')
