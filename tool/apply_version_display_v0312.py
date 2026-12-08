#!/usr/bin/env python3
"""v0.3.12: More shows the exact app version, e.g. "Version 0.3.12 (build 42)",
instead of "Version 0.3".

The number comes from lib/app_version.dart, which tool/write_app_version.py
writes from pubspec.yaml (here, and again just before Analyze in the
workflows, once the version is final).

Run after tool/apply_biometrics_v0312.py.
"""
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


spec = importlib.util.spec_from_file_location('write_app_version', ROOT/'tool/write_app_version.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.write()

about = 'lib/screens/about_screen.dart'
patch(about, "import '../app_store.dart';\n", "import '../app_store.dart';\nimport '../app_version.dart';\n")
patch(about, "                  'Version 0.3',\n", "                  'Version $appVersion (build $appBuild)',\n")
patch(about, 'Those records are not uploaded by Version 0.3.', 'Those records are not uploaded by this version.')

(ROOT/'test/app_version_test.dart').write_text(r"""import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/app_version.dart';
import 'package:muscletrack_t2d/screens/about_screen.dart';

void main() {
  test('the version shown matches pubspec.yaml', () {
    final line = File('pubspec.yaml').readAsLinesSync().firstWhere((l) => l.startsWith('version:'));
    expect(line.trim(), 'version: $appVersion+$appBuild');
    expect(appVersion.split('.'), hasLength(3)); // e.g. 0.3.12, not 0.3
  });

  testWidgets('More shows the exact version', (tester) async {
    tester.view.physicalSize = const Size(1200, 4000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: AboutScreen(store: AppStore(AppDatabase())))));
    await tester.pump();
    expect(find.text('Version $appVersion (build $appBuild)'), findsOneWidget);
    expect(find.text('Version 0.3'), findsNothing);
  });
}
""")
print('Applied v0.3.12 version display')
