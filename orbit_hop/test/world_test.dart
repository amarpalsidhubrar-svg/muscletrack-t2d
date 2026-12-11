import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:orbit_hop/game/warp.dart';
import 'package:orbit_hop/game/world.dart';

/// Steps the world with the built-in perfect-play autopilot.
bool runAutopilot(GameWorld w, double seconds, {bool Function()? stopWhen}) {
  for (var i = 0; i < (seconds * 60).round(); i++) {
    final d = w.autopilot();
    if (d != 0) w.tap(direction: d);
    if (w.update(1 / 60)) return true;
    if (stopWhen != null && stopWhen()) return false;
  }
  return false;
}

void main() {
  test('first tap starts round 1 with two orbits; taps toggle', () {
    final w = GameWorld(random: math.Random(1));
    expect(w.phase, GamePhase.ready);
    expect(w.tap(), isTrue);
    expect(w.phase, GamePhase.playing);
    expect(w.round, 1);
    expect(w.ringCount, 2);
    w.tap();
    expect(w.targetRing, 1);
    for (var i = 0; i < 20; i++) {
      w.update(1 / 60);
    }
    expect(w.playerRadius, closeTo(GameWorld.ringRadius(1), 1e-9));
    w.tap();
    expect(w.targetRing, 0);
  });

  test('orbits grow by one per round up to the maximum', () {
    expect(GameWorld.ringsForRound(1), 2);
    expect(GameWorld.ringsForRound(2), 3);
    expect(GameWorld.ringsForRound(3), 4);
    expect(GameWorld.ringsForRound(4), 5);
    expect(GameWorld.ringsForRound(9), GameWorld.maxRings);
  });

  test('surviving 30 seconds clears the round and adds an orbit', () {
    final w = GameWorld(random: math.Random(7))..tap();
    final crashed = runAutopilot(
      w,
      31,
      stopWhen: () => w.phase == GamePhase.roundClear,
    );
    expect(crashed, isFalse);
    expect(w.phase, GamePhase.roundClear);
    expect(w.roundTime, closeTo(GameWorld.roundDuration, 0.05));
    expect(w.events, contains(GameEvent.roundClear));
    // Intermission, then round 2 with three orbits.
    for (var i = 0; i < (GameWorld.roundClearDuration * 60).ceil() + 1; i++) {
      w.update(1 / 60);
    }
    expect(w.phase, GamePhase.playing);
    expect(w.round, 2);
    expect(w.ringCount, 3);
    expect(w.timeLeft, closeTo(GameWorld.roundDuration, 0.05));
  });

  test('with three or more orbits, left/right taps move in and out', () {
    final w = GameWorld(random: math.Random(2))..tap();
    w.round = 3; // four orbits
    w.tap(direction: 1);
    w.tap(direction: 1);
    expect(w.targetRing, 2);
    w.tap(direction: -1);
    expect(w.targetRing, 1);
    w.tap(direction: -1);
    w.tap(direction: -1);
    expect(w.targetRing, 0); // clamps at the innermost orbit
  });

  test('every wave leaves an orbit free within one hop of the last', () {
    for (var seed = 0; seed < 30; seed++) {
      for (final round in [1, 2, 3, 4, 6]) {
        final w = GameWorld(random: math.Random(seed))..tap();
        w.round = round;
        w.objects.clear();
        w.roundTime = 29; // hardest point of the round
        w.update(1 / 60);
        final waves = <double, Set<int>>{};
        for (final o in w.objects.where((o) => o.kind == ObjectKind.meteor)) {
          waves.putIfAbsent(o.angle, () => {}).add(o.ring);
        }
        final angles = waves.keys.toList()..sort();
        Set<int>? prevFree;
        for (var i = 0; i < angles.length; i++) {
          if (i > 0) {
            expect(
              angles[i] - angles[i - 1],
              greaterThanOrEqualTo(GameWorld.minSafeGap - 1e-9),
            );
          }
          final free = {
            for (var r = 0; r < w.ringCount; r++)
              if (!waves[angles[i]]!.contains(r)) r,
          };
          expect(free, isNotEmpty);
          if (prevFree != null) {
            for (final p in prevFree) {
              expect(
                free.any((f) => (f - p).abs() <= 1),
                isTrue,
                reason: 'seed $seed round $round wave $i',
              );
            }
          }
          prevFree = free;
        }
      }
    }
  });

  test('autopilot survives four rounds and the warp in between', () {
    for (final seed in [3, 42, 99]) {
      final w = GameWorld(random: math.Random(seed))..tap();
      final crashed = runAutopilot(
        w,
        4 * 33.0 + 40,
        stopWhen: () => w.round >= 5,
      );
      expect(
        crashed,
        isFalse,
        reason: 'seed $seed crashed in round ${w.round}',
      );
      expect(w.round, 5);
      expect(w.ringCount, GameWorld.maxRings);
      expect(w.score, greaterThan(100));
      expect(w.system, 1); // arrived at the second star system
      expect(w.starSystem, StarSystem.ringedPlanet);
    }
  });

  test('collecting a white nova star destroys nearby meteors', () {
    final w = GameWorld(random: math.Random(0))..tap();
    final a = w.playerAngle;
    w.objects
      ..add(
        OrbitObject(kind: ObjectKind.nova, angle: a + 0.05, ring: 0, seed: 0),
      )
      ..add(
        OrbitObject(kind: ObjectKind.meteor, angle: a + 0.6, ring: 0, seed: 0),
      )
      ..add(
        OrbitObject(kind: ObjectKind.meteor, angle: a + 0.9, ring: 1, seed: 0),
      )
      ..add(
        OrbitObject(
          kind: ObjectKind.meteor,
          angle: a + math.pi,
          ring: 1,
          seed: 0,
        ),
      );
    w.update(1 / 60);
    expect(w.novasCollected, 1);
    expect(w.events, contains(GameEvent.nova));
    for (var i = 0; i < 30; i++) {
      w.update(1 / 60);
    }
    // The two meteors near the pickup are gone; the far one survives.
    final left = w.objects
        .where((o) => o.kind == ObjectKind.meteor && o.angle <= a + 1)
        .toList();
    expect(left, isEmpty);
    expect(w.objects.any((o) => o.angle == a + math.pi), isTrue);
    expect(w.meteorsBlasted, greaterThanOrEqualTo(2));
    expect(w.score, greaterThanOrEqualTo(GameWorld.novaPoints + 2));
  });

  test('collecting a gold star adds three points', () {
    final w = GameWorld(random: math.Random(0))..tap();
    w.objects.add(
      OrbitObject(
        kind: ObjectKind.star,
        angle: w.playerAngle + 0.05,
        ring: 0,
        seed: 0,
      ),
    );
    w.update(1 / 60);
    expect(w.starsCollected, 1);
    expect(w.score, GameWorld.starPoints);
  });

  test('flying into a meteor ends the run, restart needs a short delay', () {
    final w = GameWorld(random: math.Random(3))..tap();
    var crashed = false;
    for (var i = 0; i < 60 * 30 && !crashed; i++) {
      crashed = w.update(1 / 60); // never hop
    }
    expect(crashed, isTrue);
    expect(w.phase, GamePhase.over);
    expect(w.tap(), isFalse); // too soon
    for (var i = 0; i < 60; i++) {
      w.update(1 / 60);
    }
    expect(w.tap(), isTrue);
    expect(w.score, 0);
    expect(w.round, 1);
    expect(w.phase, GamePhase.playing);
  });

  group('warp challenge', () {
    GameWorld atEndOfRound3(int seed) {
      final w = GameWorld(random: math.Random(seed))..tap();
      w.round = 3;
      w.roundTime = GameWorld.roundDuration - 0.01;
      w.objects.clear();
      w.update(1 / 60); // clears round 3
      expect(w.phase, GamePhase.roundClear);
      for (var i = 0; i < (GameWorld.roundClearDuration * 60).ceil() + 1; i++) {
        w.update(1 / 60);
      }
      return w;
    }

    test('follows round 3 with a cutscene, then the warp', () {
      final w = atEndOfRound3(5);
      expect(w.phase, GamePhase.warpIntro);
      expect(w.inWarp, isTrue);
      for (var i = 0; i < (GameWorld.warpIntroDuration * 60).ceil() + 1; i++) {
        w.update(1 / 60);
      }
      expect(w.phase, GamePhase.warp);
      expect(w.warp!.lane, 1); // starts in the centre lane
      expect(w.warp!.showGuide, isTrue);
    });

    test('the cutscene can be skipped with a tap after a second', () {
      final w = atEndOfRound3(5);
      w.tap();
      expect(w.phase, GamePhase.warpIntro); // too early
      for (var i = 0; i < 70; i++) {
        w.update(1 / 60);
      }
      w.tap();
      expect(w.phase, GamePhase.warp);
    });

    test('rounds that are not multiples of three go straight on', () {
      final w = GameWorld(random: math.Random(1))..tap();
      w.round = 2;
      w.roundTime = GameWorld.roundDuration - 0.01;
      w.objects.clear();
      w.update(1 / 60);
      for (var i = 0; i < (GameWorld.roundClearDuration * 60).ceil() + 1; i++) {
        w.update(1 / 60);
      }
      expect(w.phase, GamePhase.playing);
      expect(w.round, 3);
    });

    test('swipes move between three lanes and clamp at the edges', () {
      final r = WarpRun(math.Random(0));
      expect(r.swipe(-1), isTrue);
      expect(r.lane, 0);
      expect(r.swipe(-1), isFalse);
      r.swipe(1);
      r.swipe(1);
      expect(r.lane, 2);
      expect(r.hasSwiped, isTrue);
    });

    test('no debris arrives during the swipe guide', () {
      final r = WarpRun(math.Random(4));
      var firstArrival = double.infinity;
      for (var i = 0; i < 60 * 6; i++) {
        r.update(1 / 60);
        if (r.objects.any((o) => o.isObstacle && o.z <= 0.01)) {
          firstArrival = math.min(firstArrival, r.time);
        }
      }
      expect(firstArrival, greaterThan(WarpRun.guideTime + 0.5));
    });

    test('every row leaves a lane free within one swipe of the last', () {
      for (var seed = 0; seed < 40; seed++) {
        final r = WarpRun(math.Random(seed));
        final seen = <WarpObject>{};
        final rows = <Set<int>>[]; // blocked lanes per row, in spawn order
        for (var i = 0; i < 60 * WarpRun.duration; i++) {
          r.update(1 / 60);
          final fresh = r.objects
              .where((o) => o.isObstacle && !seen.contains(o))
              .toList();
          if (fresh.isEmpty) continue;
          seen.addAll(fresh);
          rows.add({for (final o in fresh) o.lane});
        }
        expect(rows.length, greaterThan(15));
        Set<int>? prevFree;
        for (final blocked in rows) {
          final free = {
            for (var l = 0; l < WarpRun.lanes; l++)
              if (!blocked.contains(l)) l,
          };
          expect(free, isNotEmpty, reason: 'seed $seed: wall across all lanes');
          if (prevFree != null) {
            for (final p in prevFree) {
              expect(
                free.any((f) => (f - p).abs() <= 1),
                isTrue,
                reason: 'seed $seed: free lane out of reach',
              );
            }
          }
          prevFree = free;
        }
      }
    });

    test('autopilot flies the whole warp without a crash', () {
      for (var seed = 0; seed < 25; seed++) {
        final r = WarpRun(math.Random(seed));
        var crashed = false;
        while (!r.done && !crashed) {
          final d = r.autopilot();
          if (d != 0) r.swipe(d);
          crashed = r.update(1 / 60).crashed;
        }
        expect(crashed, isFalse, reason: 'seed $seed at ${r.time}');
        expect(r.dodged, greaterThan(20));
      }
    });

    test('sitting still in one lane eventually hits debris', () {
      final w = atEndOfRound3(8);
      for (var i = 0; i < (GameWorld.warpIntroDuration * 60).ceil() + 1; i++) {
        w.update(1 / 60);
      }
      var crashed = false;
      for (var i = 0; i < 60 * WarpRun.duration && !crashed; i++) {
        crashed = w.update(1 / 60);
      }
      expect(crashed, isTrue);
      expect(w.phase, GamePhase.over);
      expect(w.inWarp, isTrue); // game-over screen shows the tunnel
    });

    test('a swipe reminder appears when debris heads for an unmoved ship', () {
      final r = WarpRun(math.Random(0));
      r.time = WarpRun.guideTime + 1;
      r.objects.add(
        WarpObject(kind: WarpKind.asteroid, lane: 1, seed: 0, z: 0.4),
      );
      expect(r.showReminder, isTrue);
      r.swipe(1);
      expect(r.showReminder, isFalse); // no longer in that lane
    });

    test('finishing the warp gives a bonus and a new star system', () {
      final w = atEndOfRound3(11);
      for (var i = 0; i < (GameWorld.warpIntroDuration * 60).ceil() + 1; i++) {
        w.update(1 / 60);
      }
      final before = w.score;
      final crashed = runAutopilot(
        w,
        WarpRun.duration + 1,
        stopWhen: () => w.phase == GamePhase.warpOutro,
      );
      expect(crashed, isFalse);
      expect(w.phase, GamePhase.warpOutro);
      expect(w.events, contains(GameEvent.warpClear));
      expect(w.score - before, greaterThanOrEqualTo(WarpRun.clearBonus));
      expect(w.starSystem, StarSystem.ringedPlanet);
      for (var i = 0; i < (GameWorld.warpOutroDuration * 60).ceil() + 1; i++) {
        w.update(1 / 60);
      }
      expect(w.phase, GamePhase.playing);
      expect(w.round, 4);
      expect(w.ringCount, 5);
    });
  });
}
