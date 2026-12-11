# Orbit Hop

A one-touch arcade game for Android and iOS, built with Flutter.

Your R-27 starfighter races around a neutron star. **Tap to hop** between
orbits, dodge the meteors (+1 each) and grab gold stars (+3).

- **Rounds:** survive **30 seconds** to clear a round (+10 × round bonus).
  Each new round adds another meteor orbit, up to five, and starts faster.
- **Controls:** with two orbits any tap hops. From round 2, tap the
  **left half** to hop inward and the **right half** to hop outward
  (arrow keys work too).
- **White nova star:** rare. Collecting it (+5) sets off a shockwave that
  destroys every meteor nearby (+1 each).
- Every meteor wave leaves an orbit free within one hop of the last, so
  every run can be survived. The tests check this with an autopilot that
  flies four full rounds.

Your best score and furthest round are saved on the device.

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

The tests include an "autopilot" that flies four full rounds, up to all five
orbits, which checks that every meteor wave the game generates can be dodged.

## Code layout

| File | What it does |
| --- | --- |
| `lib/game/world.dart` | Pure-Dart game rules: movement, spawning, collisions, scoring |
| `lib/game/painter.dart` | Draws everything with `CustomPainter`, using the images in `assets/images/` |
| `assets/images/` | Starfighter sprite, neutron star and nebula backdrop (cut and prepared from the supplied concept art) |
| `lib/main.dart` | App shell, game loop (`Ticker`), input, menus, high score |

## Tuning

Difficulty knobs live at the top of `GameWorld` in `lib/game/world.dart`:
`roundDuration`, `maxRings`, `startSpeed`, `maxSpeed`, `hopDuration`,
`novaChance`, `novaBlastRadius` and the object sizes. Meteor waves are built
in `_spawnAhead()`.

## Ideas for next steps

- Sound effects and music (`audioplayers` package)
- Power-ups (shield, slow-motion)
- Unlockable ship skins bought with collected stars
- Play Store / App Store listing, app icon and splash screen
