import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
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

  test('autopilot survives four full rounds as orbits are added', () {
    for (final seed in [3, 42, 99]) {
      final w = GameWorld(random: math.Random(seed))..tap();
      final crashed = runAutopilot(w, 4 * 33.0, stopWhen: () => w.round >= 5);
      expect(
        crashed,
        isFalse,
        reason: 'seed $seed crashed in round ${w.round}',
      );
      expect(w.round, 5);
      expect(w.ringCount, GameWorld.maxRings);
      expect(w.score, greaterThan(100));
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
}
