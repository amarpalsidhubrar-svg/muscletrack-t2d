import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:orbit_hop/game/world.dart';

void main() {
  test('first tap starts the game, later taps switch rings', () {
    final w = GameWorld(random: math.Random(1));
    expect(w.phase, GamePhase.ready);
    expect(w.tap(), isTrue);
    expect(w.phase, GamePhase.playing);
    w.tap();
    expect(w.targetRing, 1);
    for (var i = 0; i < 20; i++) {
      w.update(1 / 60);
    }
    expect(w.playerRadius, closeTo(GameWorld.outerRadius, 1e-9));
  });

  test('consecutive meteors are always far enough apart to dodge', () {
    for (var seed = 0; seed < 20; seed++) {
      final w = GameWorld(random: math.Random(seed))..tap();
      w.score = 500; // force top difficulty and speed
      w.update(1 / 60);
      final meteors = w.objects
          .where((o) => o.kind == ObjectKind.meteor)
          .map((o) => o.angle)
          .toList()
        ..sort();
      for (var i = 1; i < meteors.length; i++) {
        expect(meteors[i] - meteors[i - 1],
            greaterThanOrEqualTo(GameWorld.minSafeGap - 1e-9));
      }
    }
  });

  test('a perfect autopilot survives at top speed and scores', () {
    final w = GameWorld(random: math.Random(42))..tap();
    var crashed = false;
    for (var i = 0; i < 60 * 90 && !crashed; i++) {
      // Hop to the ring opposite the next unpassed meteor.
      final next = w.objects
          .where((o) => o.kind == ObjectKind.meteor && !o.passed)
          .fold<OrbitObject?>(null, (a, o) => a == null || o.angle < a.angle ? o : a);
      if (next != null && next.ring == w.targetRing) w.tap();
      crashed = w.update(1 / 60);
    }
    expect(crashed, isFalse);
    expect(w.score, greaterThan(50));
    expect(w.speed, GameWorld.maxSpeed);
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
    expect(w.phase, GamePhase.playing);
  });

  test('collecting a star adds three points', () {
    final w = GameWorld(random: math.Random(0))..tap();
    w.objects.add(OrbitObject(
        kind: ObjectKind.star, angle: w.playerAngle + 0.05, ring: 0));
    w.update(1 / 60);
    expect(w.starsCollected, 1);
    expect(w.score, 3);
  });
}
