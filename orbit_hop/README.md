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
- **Warp challenge (after round 3, then every 3 rounds):** a short cutscene
  from the warp video, then 25 seconds in the warp tunnel. **Swipe left or
  right** to switch between three lanes and dodge asteroids and debris
  (+1 each, gold stars +3, +50 for finishing). A swipe guide shows first,
  and a "Swipe!" reminder flashes if debris heads for an unmoved ship.
  Finishing the warp takes you to the next star system (neutron star, then
  the ringed planet Kepra-4).
- Every meteor wave and debris row leaves a free orbit or lane within one
  move of the last, so every run can be survived. The tests check this with an autopilot that
  flies four full rounds and the warp between rounds 3 and 4.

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

The tests include an "autopilot" that flies four full rounds and the warp,
which checks that every meteor wave and debris row can be dodged.

## Code layout

| File | What it does |
| --- | --- |
| `lib/game/world.dart` | Pure-Dart game rules: rounds, orbits, spawning, collisions, scoring, phases |
| `lib/game/warp.dart` | Pure-Dart warp challenge: lanes, debris rows, swipes, reminders |
| `lib/game/painter.dart` | Draws everything with `CustomPainter`, using the images in `assets/images/` |
| `assets/images/` | Starfighter sprites (side and rear views), neutron star, nebula backdrop and warp-tunnel still, all cut and prepared from the supplied concept art |
| `assets/video/warp_loop.mp4` | The supplied warp video, re-cut into a seamless 5-second loop |
| `lib/main.dart` | App shell, game loop (`Ticker`), taps and swipes, warp video, HUD, high score |

## Tuning

Difficulty knobs live at the top of `GameWorld` in `lib/game/world.dart`:
`roundDuration`, `maxRings`, `startSpeed`, `maxSpeed`, `hopDuration`,
`novaChance`, `novaBlastRadius`, `warpEvery` and the object sizes. Warp
tuning (`duration`, `guideTime`, travel times) is at the top of `WarpRun` in
`lib/game/warp.dart`. Meteor waves are built
in `_spawnAhead()`.

## Ideas for next steps

- Sound effects and music (`audioplayers` package)
- Power-ups (shield, slow-motion)
- Unlockable ship skins bought with collected stars
- Play Store / App Store listing, app icon and splash screen
