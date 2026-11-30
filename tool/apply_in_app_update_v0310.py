#!/usr/bin/env python3
"""v0.3.10: update from Google Play inside the app.

On launch (and when the app returns after 12+ hours) the app asks Google
Play whether a newer version exists. If so, Play asks the user once,
downloads it in the background, and the app offers a Restart button to
install it.

Only release builds installed from Google Play can do this, so debug and
preview builds skip the check.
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


# --- Dependency + version ---------------------------------------------------
pub = ROOT/'pubspec.yaml'
p = pub.read_text()
if 'in_app_update:' not in p:
    p = p.replace('  flutter_timezone: ^5.1.1',
                  '  flutter_timezone: ^5.1.1\n  in_app_update: ^5.0.0')
p = re.sub(r'^version:\s*.*$', 'version: 0.3.10+40', p, flags=re.M)
pub.write_text(p)

# --- Update service ---------------------------------------------------------
(ROOT/'lib/update_service.dart').write_text(r'''import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:in_app_update/in_app_update.dart';

/// Keeps a Play-installed copy up to date: asks Google Play for a newer
/// version, downloads it in the background and offers a restart to install.
class UpdateService {
  UpdateService._();
  static final UpdateService instance = UpdateService._();

  static const _recheckAfter = Duration(hours: 12);

  bool _busy = false;
  DateTime? _lastCheck;

  /// Play can only update a release build that was installed from Play.
  bool get _supported =>
      kReleaseMode && defaultTargetPlatform == TargetPlatform.android;

  Future<void> check(GlobalKey<ScaffoldMessengerState> messenger) async {
    if (!_supported || _busy) return;
    final now = DateTime.now();
    if (_lastCheck != null && now.difference(_lastCheck!) < _recheckAfter) return;
    _busy = true;
    _lastCheck = now;
    try {
      final info = await InAppUpdate.checkForUpdate();
      if (info.installStatus == InstallStatus.downloaded) {
        _offerRestart(messenger);
      } else if (info.updateAvailability ==
          UpdateAvailability.developerTriggeredUpdateInProgress) {
        await InAppUpdate.performImmediateUpdate();
      } else if (info.updateAvailability == UpdateAvailability.updateAvailable) {
        if (info.flexibleUpdateAllowed) {
          final result = await InAppUpdate.startFlexibleUpdate();
          if (result == AppUpdateResult.success) _offerRestart(messenger);
        } else if (info.immediateUpdateAllowed) {
          await InAppUpdate.performImmediateUpdate();
        }
      }
    } catch (error) {
      // Not installed from Play (e.g. a sideloaded APK), offline, or no Play.
      debugPrint('Update check skipped: $error');
    } finally {
      _busy = false;
    }
  }

  void _offerRestart(GlobalKey<ScaffoldMessengerState> messenger) {
    messenger.currentState?.showSnackBar(
      SnackBar(
        content: const Text('A new version of MuscleTrack is ready.'),
        duration: const Duration(days: 1),
        action: SnackBarAction(
          label: 'Restart',
          onPressed: () {
            InAppUpdate.completeFlexibleUpdate().catchError(
              (Object error) => debugPrint('Update install failed: $error'),
            );
          },
        ),
      ),
    );
  }
}
''')

# --- App wiring -------------------------------------------------------------
main = 'lib/main.dart'
patch(main, "import 'theme_controller.dart';\n",
      "import 'theme_controller.dart';\nimport 'update_service.dart';\n")
patch(main, '  final _navigatorKey = GlobalKey<NavigatorState>();\n',
      '  final _navigatorKey = GlobalKey<NavigatorState>();\n'
      '  final _messengerKey = GlobalKey<ScaffoldMessengerState>();\n'
      '  late final AppLifecycleListener _lifecycle;\n')
patch(main, '    ReminderService.instance.onOpenLog = _openLogWorkout;\n',
      '    ReminderService.instance.onOpenLog = _openLogWorkout;\n'
      '    _lifecycle = AppLifecycleListener(\n'
      '      onResume: () => UpdateService.instance.check(_messengerKey),\n'
      '    );\n')
patch(main, '      if (ReminderService.instance.takeLaunchedFromReminder()) _openLogWorkout();\n',
      '      if (ReminderService.instance.takeLaunchedFromReminder()) _openLogWorkout();\n'
      '      UpdateService.instance.check(_messengerKey);\n')
patch(main, '    ReminderService.instance.onOpenLog = null;\n',
      '    ReminderService.instance.onOpenLog = null;\n'
      '    _lifecycle.dispose();\n')
patch(main, '      navigatorKey: _navigatorKey,\n',
      '      navigatorKey: _navigatorKey,\n'
      '      scaffoldMessengerKey: _messengerKey,\n')

print('Applied v0.3.10 in-app updates')
