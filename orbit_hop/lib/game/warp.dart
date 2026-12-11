import 'dart:math' as math;

import 'world.dart' show Spark;

/// What flies at the ship in the warp tunnel.
enum WarpKind { asteroid, debris, star }

class WarpObject {
  WarpObject({
    required this.kind,
    required this.lane,
    required this.seed,
    this.z = 1,
  });

  final WarpKind kind;

  /// 0 = left, 1 = centre, 2 = right.
  final int lane;

  /// Random value in 0..1 for per-object visual variety.
  final double seed;

  /// Distance ahead: 1 = just emerged from the vortex, 0 = level with the ship.
  double z;

  /// Set once the object has reached the ship (hit, collected or dodged).
  bool resolved = false;
  bool collected = false;

  bool get isObstacle => kind != WarpKind.star;
}

/// Result of one [WarpRun.update] step.
class WarpStep {
  bool crashed = false;
  int dodged = 0;
  int starsCollected = 0;
}

/// The warp challenge: fly down a three-lane tunnel and swipe left or right
/// to dodge asteroids and debris.
///
/// Like the orbit waves, every row leaves a lane free within one swipe of the
/// previous row's free lanes, and rows are spaced so a swipe always fits.
class WarpRun {
  WarpRun(this._rng);

  static const int lanes = 3;
  static const double duration = 25; // seconds
  static const double guideTime = 3.0; // swipe guide before the first debris
  static const double laneSwitchTime = 0.12; // seconds per lane
  static const double hitHalfWidth = 0.55; // in lanes
  static const double startTravel = 1.6; // seconds from vortex to ship
  static const double endTravel = 0.95;
  static const double minRowGap = 0.5; // seconds between rows at the ship
  static const double starChance = 0.25;
  static const int starPoints = 3;
  static const int clearBonus = 50;

  final math.Random _rng;

  double time = 0;
  int lane = 1;

  /// Continuous lane position, animates towards [lane].
  double shipX = 1;
  bool hasSwiped = false;
  int dodged = 0;
  int starsCollected = 0;

  final List<WarpObject> objects = [];

  /// Explosion particles, in lane units around the ship (x) and lane widths
  /// above the ship (y, negative is up).
  final List<Spark> sparks = [];

  double _nextRowTime = guideTime - 0.5;
  Set<int> _lastFree = {1};

  double get progress => (time / duration).clamp(0.0, 1.0);
  double get timeLeft => math.max(0, duration - time);
  bool get done => time >= duration;
  double get travelTime => startTravel + (endTravel - startTravel) * progress;

  /// Lean of the ship while changing lanes, -1..1.
  double get bank => ((lane - shipX) / 1).clamp(-1.0, 1.0);

  /// Show the swipe guide: during the intro, and as a reminder while
  /// something is heading for the ship's lane early on or before the player
  /// has swiped at all.
  bool get showGuide => time < guideTime;
  bool get showReminder {
    if (showGuide) return false;
    if (hasSwiped && time > guideTime + 8) return false;
    return objects.any(
      (o) => o.isObstacle && !o.resolved && o.lane == lane && o.z < 0.55,
    );
  }

  /// Moves one lane left (-1) or right (+1). Returns true if the ship moved.
  bool swipe(int direction) {
    if (direction == 0) return false;
    final to = (lane + direction).clamp(0, lanes - 1);
    hasSwiped = true;
    if (to == lane) return false;
    lane = to;
    return true;
  }

  WarpStep update(double dt) {
    final step = WarpStep();
    time += dt;

    final s = dt / laneSwitchTime;
    if (shipX < lane) {
      shipX = math.min(lane.toDouble(), shipX + s);
    } else if (shipX > lane) {
      shipX = math.max(lane.toDouble(), shipX - s);
    }

    // Only spawn rows that reach the ship before the warp ends.
    while (time >= _nextRowTime && _nextRowTime + travelTime < duration - 0.3) {
      _spawnRow();
      final gap = 0.95 - 0.4 * progress + _rng.nextDouble() * 0.3;
      _nextRowTime += math.max(gap, minRowGap);
    }

    final speed = 1 / travelTime;
    for (final o in objects) {
      o.z -= dt * speed;
      if (!o.resolved && o.z <= 0) {
        o.resolved = true;
        final hit = (o.lane - shipX).abs() < hitHalfWidth;
        if (o.isObstacle) {
          if (hit) {
            step.crashed = true;
            _burst(o.lane - 1.0, 0, 40, 0xFFFF8A5C, 1.4);
            _burst(o.lane - 1.0, 0, 20, 0xFFFFFFFF, 1.0);
          } else {
            dodged++;
            step.dodged++;
          }
        } else if (hit) {
          o.collected = true;
          starsCollected++;
          step.starsCollected++;
          _burst(o.lane - 1.0, 0, 16, 0xFFFFD45C, 0.8);
        }
      }
    }
    objects.removeWhere((o) => o.z < -0.25 || o.collected);

    for (final p in sparks) {
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vx *= 0.94;
      p.vy *= 0.94;
      p.life -= dt;
    }
    sparks.removeWhere((p) => p.life <= 0);
    return step;
  }

  void _spawnRow() {
    final free = <int>{};
    for (final p in _lastFree) {
      final options = [
        p - 1,
        p,
        p + 1,
      ].where((l) => l >= 0 && l < lanes).toList();
      free.add(options[_rng.nextInt(options.length)]);
    }
    if (free.length < 2 && _rng.nextDouble() < 0.3) {
      free.add(_rng.nextInt(lanes));
    }
    if (free.length >= lanes) free.remove(free.last);

    for (var l = 0; l < lanes; l++) {
      if (free.contains(l)) continue;
      objects.add(
        WarpObject(
          kind: _rng.nextDouble() < 0.55 ? WarpKind.asteroid : WarpKind.debris,
          lane: l,
          seed: _rng.nextDouble(),
        ),
      );
    }
    if (_rng.nextDouble() < starChance) {
      final f = free.toList();
      objects.add(
        WarpObject(
          kind: WarpKind.star,
          lane: f[_rng.nextInt(f.length)],
          seed: _rng.nextDouble(),
        ),
      );
    }
    _lastFree = free;
  }

  /// Perfect-play helper: direction to the nearest free lane of the next row.
  int autopilot() {
    double? rowZ;
    for (final o in objects) {
      if (o.isObstacle && !o.resolved && (rowZ == null || o.z < rowZ)) {
        rowZ = o.z;
      }
    }
    if (rowZ == null) return 0;
    final blocked = {
      for (final o in objects)
        if (o.isObstacle && !o.resolved && o.z == rowZ) o.lane,
    };
    var best = lane;
    var bestDist = 99;
    for (var l = 0; l < lanes; l++) {
      if (blocked.contains(l)) continue;
      final d = (l - lane).abs();
      if (d < bestDist) {
        bestDist = d;
        best = l;
      }
    }
    return (best - lane).sign;
  }

  void _burst(double x, double y, int count, int color, double power) {
    for (var i = 0; i < count; i++) {
      final a = _rng.nextDouble() * math.pi * 2;
      final v = (0.4 + _rng.nextDouble() * 1.4) * power;
      sparks.add(
        Spark(
          x,
          y,
          math.cos(a) * v,
          math.sin(a) * v,
          0.5 + _rng.nextDouble() * 0.6,
          color,
          0.03 + _rng.nextDouble() * 0.04,
        ),
      );
    }
  }
}
