#!/usr/bin/env bash
# Generates the Android and iOS runner projects (kept out of git) and fetches packages.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
flutter create --platforms=android,ios --org com.orbithop --project-name orbit_hop .
# flutter create adds a sample widget test; ours lives in test/.
rm -f test/widget_test.dart
flutter pub get
echo "Ready: run 'flutter run' with a phone or emulator connected."
