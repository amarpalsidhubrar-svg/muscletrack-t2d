# Orbit Hop

A one-touch arcade game for Android and iOS, built with Flutter.

Your comet races around a planet on two orbit rings. **Tap anywhere** to hop
between the inner and outer orbit. Dodge the meteors (+1 each), grab gold
stars (+3), and survive as the orbit speeds up. Your best score is saved on
the device.

## Run it

```bash
cd orbit_hop
./tool/bootstrap.sh     # generates android/ and ios/ runners, gets packages
flutter run             # with a phone or emulator connected
```

Build an installable Android APK:

```bash
flutter build apk --release   # build/app/outputs/flutter-apk/app-release.apk
```

## Test

```bash
flutter analyze
flutter test
```

The tests include an "autopilot" that plays 90 seconds at top speed, which
checks that every meteor pattern the game generates can be dodged.

## Code layout

| File | What it does |
| --- | --- |
| `lib/game/world.dart` | Pure-Dart game rules: movement, spawning, collisions, scoring |
| `lib/game/painter.dart` | Draws everything with `CustomPainter` (no image assets) |
| `lib/main.dart` | App shell, game loop (`Ticker`), input, menus, high score |

## Tuning

Difficulty knobs live at the top of `GameWorld` in `lib/game/world.dart`:
`startSpeed`, `maxSpeed`, `hopDuration`, and the object sizes. Meteor spacing
is in `_spawnAhead()`.

## Ideas for next steps

- Sound effects and music (`audioplayers` package)
- A third ring or moving meteors in later stages
- Power-ups (shield, slow-motion)
- Unlockable comet colours bought with collected stars
- Play Store / App Store listing, app icon and splash screen
