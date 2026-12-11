#!/usr/bin/env bash
# Generates the Android and iOS runner projects (kept out of git) and fetches packages.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
flutter create --platforms=android,ios --org com.orbithop --project-name orbit_hop .
# flutter create adds a sample widget test; ours lives in test/.
rm -f test/widget_test.dart
# Show "Orbit Hop" under the app icon instead of the package name.
sed -i 's/android:label="orbit_hop"/android:label="Orbit Hop"/' android/app/src/main/AndroidManifest.xml
if [ -f ios/Runner/Info.plist ]; then
  sed -i 's#<string>Orbit_hop</string>#<string>Orbit Hop</string>#; s#<string>orbit_hop</string>#<string>Orbit Hop</string>#' ios/Runner/Info.plist
fi
flutter pub get
echo "Ready: run 'flutter run' with a phone or emulator connected."
