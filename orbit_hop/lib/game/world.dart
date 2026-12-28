import 'dart:math' as math;

import 'warp.dart';

/// Pure game logic for Orbit Hop, kept free of Flutter so it can be unit tested.
///
/// All distances are in "world units". Orbit 0 (the innermost) has radius
/// [baseRadius]; each further orbit is [ringSpacing] further out. The painter
/// scales world units to screen pixels.
enum GamePhase {
  ready,
  playing,
  roundClear,

  /// Cutscene: the ship engages its warp drive.
  warpIntro,

  /// The warp challenge: swipe between lanes to dodge debris.
  warp,

  /// Dropping out of warp at the next star system.
  warpOutro,
  over,
}

/// The centrepiece the orbits circle. Each warp moves to the next system.
enum StarSystem { neutronStar, ringedPlanet }

enum ObjectKind { meteor, star, nova }

/// Things that happened during an [GameWorld.update] step, for sound/haptics.
enum GameEvent {
  hop,
  star,
  nova,
  roundClear,
  roundStart,
  warpStart,
  warpClear,
  crash,
}

class OrbitObject {
  OrbitObject({
    required this.kind,
    required this.angle,
    required this.ring,
    required this.seed,
  });

  final ObjectKind kind;

  /// Unwrapped angle in radians (keeps growing in the direction of travel).
  final double angle;

  /// Orbit index, 0 = innermost.
  final int ring;

  /// Random value in 0..1 used for per-object visual variety.
  final double seed;

  /// 0..1 fade-in progress, purely visual.
  double appear = 0;

  bool passed = false;
  bool gone = false;
}

class Spark {
  Spark(this.x, this.y, this.vx, this.vy, this.life, this.color, this.size);
  double x, y, vx, vy, life;
  final int color; // ARGB
  final double size;
}

/// An expanding ring. Destructive waves remove meteors they reach.
class Shockwave {
  Shockwave(
    this.x,
    this.y,
    this.maxRadius, {
    required this.speed,
    required this.color,
  });
  final double x, y, maxRadius, speed;
  final int color;
  double radius = 0;
  double get progress => radius / maxRadius;
}

class GameWorld {
  GameWorld({math.Random? random}) : _rng = random ?? math.Random();

  // ---- Tuning ----
  static const double baseRadius = 1.0;

  /// Most sparks alive at once (a nova blast can make hundreds).
  static const int maxSparks = 120;
  static const double ringSpacing = 0.42;
  static const int startRings = 2;
  static const int maxRings = 5;

  static const double roundDuration = 30; // seconds
  static const double roundClearDuration = 2.6; // intermission between rounds

  static const double playerSize = 0.09; // hit radius; the ship art is larger
  static const double meteorSize = 0.1;
  static const double starSize = 0.08;
  static const double novaSize = 0.1;
  static const double novaBlastRadius = 1.8;

  /// Seconds one hop to a neighbouring orbit takes.
  static const double hopDuration = 0.14;

  static const double startSpeed = 1.5; // rad/s
  static const double maxSpeed = 3.6; // rad/s

  static const double starChance = 0.22;
  static const double novaChance = 0.07;

  static const int starPoints = 3;
  static const int novaPoints = 5;
  static int roundBonus(int round) => 10 * round;

  /// A warp challenge follows every [warpEvery]-th round.
  static const int warpEvery = 3;
  static const double warpIntroDuration = 4.5;
  static const double warpOutroDuration = 2.8;
  static const List<String> systemNames = ['Neutron star PSR-7', 'Kepra-4'];

  static double ringRadius(int ring) => baseRadius + ring * ringSpacing;
  static int ringsForRound(int round) =>
      math.min(maxRings, startRings + round - 1);

  /// Smallest angular gap between consecutive meteor waves at any speed:
  /// enough time to finish one hop with room to spare on both sides.
  static double get minSafeGap =>
      maxSpeed * (hopDuration * 2) + 2 * (playerSize + meteorSize) / baseRadius;

  final math.Random _rng;

  // ---- State ----
  GamePhase phase = GamePhase.ready;
  int round = 1;
  double roundTime = 0;
  double clearTime = 0;
  double playerAngle = -math.pi / 2;
  int targetRing = 0;

  /// Continuous orbit position; animates towards [targetRing].
  double ringPos = 0;

  double speed = startSpeed;
  int score = 0;
  int starsCollected = 0;
  int novasCollected = 0;
  int meteorsBlasted = 0;
  double timeSinceOver = 0;

  /// Index of the current star system; see [starSystem].
  int system = 0;

  /// Set while a warp is under way (and kept for the game-over screen).
  WarpRun? warp;

  /// Seconds spent in the current warp intro or outro.
  double phaseTime = 0;

  /// Visual-only values.
  double shake = 0;
  double flash = 0;
  double newRingReveal = 1;
  double viewRadius = ringRadius(startRings - 1);
  int lastBonus = 0;

  final List<OrbitObject> objects = [];
  final List<Spark> sparks = [];
  final List<Shockwave> waves = [];
  final List<GameEvent> events = [];

  double _nextSpawnAngle = 0;
  Set<int> _lastFree = {0};

  StarSystem get starSystem =>
      StarSystem.values[system % StarSystem.values.length];
  String get systemName => systemNames[system % systemNames.length];

  bool get inWarp =>
      phase == GamePhase.warpIntro ||
      phase == GamePhase.warp ||
      (phase == GamePhase.over && warp != null);

  int get ringCount => ringsForRound(round);
  double get outerRadius => ringRadius(ringCount - 1);
  double get timeLeft => phase == GamePhase.warp && warp != null
      ? warp!.timeLeft
      : math.max(0, roundDuration - roundTime);

  double get playerRadius {
    final base = ringPos.floorToDouble();
    final f = ringPos - base;
    return baseRadius + (base + _ease(f)) * ringSpacing;
  }

  double get playerX => math.cos(playerAngle) * playerRadius;
  double get playerY => math.sin(playerAngle) * playerRadius;

  /// Direction the ship points, including a lean while hopping.
  double get playerHeading {
    final dir = (targetRing - ringPos).sign;
    final lean = dir == 0 ? 0.0 : dir * 0.5;
    return playerAngle + math.pi / 2 - lean;
  }

  // ---- Input ----

  /// Handles a tap. [direction] is +1 (outwards), -1 (inwards) or 0
  /// (toggle with two orbits; with more, outwards and back in at the edge).
  /// Returns true when the tap started a new run.
  bool tap({int direction = 0}) {
    switch (phase) {
      case GamePhase.ready:
        _start();
        return true;
      case GamePhase.playing:
      case GamePhase.roundClear:
      case GamePhase.warpOutro:
        _hop(direction);
        return false;
      case GamePhase.warpIntro:
        if (phaseTime > 1.0) _enterWarp(); // let players skip the cutscene
        return false;
      case GamePhase.warp:
        if (warp!.swipe(direction)) events.add(GameEvent.hop);
        return false;
      case GamePhase.over:
        if (timeSinceOver < 0.6) return false;
        reset();
        _start();
        return true;
    }
  }

  void _hop(int direction) {
    final n = ringCount;
    int to;
    if (direction == 0) {
      to = n == 2
          ? 1 - targetRing
          : (targetRing == n - 1 ? targetRing - 1 : targetRing + 1);
    } else {
      to = (targetRing + direction).clamp(0, n - 1);
    }
    if (to != targetRing) {
      targetRing = to;
      events.add(GameEvent.hop);
    }
  }

  void reset() {
    phase = GamePhase.ready;
    round = 1;
    roundTime = 0;
    clearTime = 0;
    playerAngle = -math.pi / 2;
    targetRing = 0;
    ringPos = 0;
    speed = startSpeed;
    score = 0;
    starsCollected = 0;
    novasCollected = 0;
    meteorsBlasted = 0;
    timeSinceOver = 0;
    system = 0;
    warp = null;
    phaseTime = 0;
    shake = 0;
    flash = 0;
    newRingReveal = 1;
    viewRadius = ringRadius(startRings - 1);
    lastBonus = 0;
    objects.clear();
    sparks.clear();
    waves.clear();
    events.clear();
  }

  void _start() {
    phase = GamePhase.playing;
    _beginRoundSpawning();
    events.add(GameEvent.roundStart);
  }

  void _beginRoundSpawning() {
    // Leave a clear stretch so the player can get oriented.
    _nextSpawnAngle = playerAngle + math.pi * 0.9;
    _lastFree = {targetRing};
  }

  // ---- Simulation ----

  /// Advances the simulation by [dt] seconds. Returns true if the player
  /// crashed during this step.
  bool update(double dt) {
    dt = math.min(dt, 1 / 30); // avoid tunnelling after a frame hitch
    _updateEffects(dt);

    switch (phase) {
      case GamePhase.ready:
        playerAngle += startSpeed * 0.5 * dt; // idle drift on the title screen
        _emitExhaust();
        return false;
      case GamePhase.over:
        timeSinceOver += dt;
        return false;
      case GamePhase.roundClear:
        clearTime += dt;
        _move(dt);
        if (clearTime >= roundClearDuration && round % warpEvery == 0) {
          phase = GamePhase.warpIntro;
          phaseTime = 0;
          warp = null;
          events.add(GameEvent.warpStart);
        } else if (clearTime >= roundClearDuration) {
          round++;
          roundTime = 0;
          phase = GamePhase.playing;
          if (ringsForRound(round) > ringsForRound(round - 1)) {
            newRingReveal = 0;
          }
          _beginRoundSpawning();
          events.add(GameEvent.roundStart);
        }
        return false;
      case GamePhase.warpIntro:
        phaseTime += dt;
        if (phaseTime >= warpIntroDuration) _enterWarp();
        return false;
      case GamePhase.warp:
        return _updateWarp(dt);
      case GamePhase.warpOutro:
        phaseTime += dt;
        _move(dt);
        if (phaseTime >= warpOutroDuration) {
          round++;
          roundTime = 0;
          if (ringsForRound(round) > ringsForRound(round - 1)) {
            newRingReveal = 0;
          }
          phase = GamePhase.playing;
          _beginRoundSpawning();
          events.add(GameEvent.roundStart);
        }
        return false;
      case GamePhase.playing:
        break;
    }

    roundTime += dt;
    speed = math.min(
      maxSpeed,
      startSpeed + 0.3 * (round - 1) + 0.025 * roundTime,
    );
    _move(dt);
    _spawnAhead();

    final crashed = _collide(dt);
    if (crashed) {
      phase = GamePhase.over;
      timeSinceOver = 0;
      shake = 1;
      _burst(playerX, playerY, 40, 0xFFFF8A5C, 1.6);
      _burst(playerX, playerY, 20, 0xFFFFFFFF, 1.0);
      events.add(GameEvent.crash);
      return true;
    }

    if (roundTime >= roundDuration) _clearRound();
    return false;
  }

  void _enterWarp() {
    phase = GamePhase.warp;
    phaseTime = 0;
    warp = WarpRun(_rng);
    objects.clear();
    waves.clear();
  }

  bool _updateWarp(double dt) {
    final w = warp!;
    final step = w.update(dt);
    score += step.dodged + step.starsCollected * WarpRun.starPoints;
    starsCollected += step.starsCollected;
    if (step.starsCollected > 0) events.add(GameEvent.star);
    if (step.crashed) {
      phase = GamePhase.over;
      timeSinceOver = 0;
      shake = 1;
      events.add(GameEvent.crash);
      return true;
    }
    if (w.done) {
      lastBonus = WarpRun.clearBonus;
      score += lastBonus;
      system++;
      phase = GamePhase.warpOutro;
      phaseTime = 0;
      warp = null;
      flash = 1;
      // Arrive on the innermost orbit of the new system.
      targetRing = 0;
      ringPos = 0;
      objects.clear();
      events.add(GameEvent.warpClear);
    }
    return false;
  }

  void _move(double dt) {
    playerAngle += speed * dt;
    final step = dt / hopDuration;
    if (ringPos < targetRing) {
      ringPos = math.min(targetRing.toDouble(), ringPos + step);
    } else if (ringPos > targetRing) {
      ringPos = math.max(targetRing.toDouble(), ringPos - step);
    }
    _emitExhaust();
  }

  bool _collide(double dt) {
    final px = playerX, py = playerY;
    var crashed = false;
    for (final o in objects) {
      if (o.gone) continue;
      o.appear = math.min(1, o.appear + dt * 3);
      final r = ringRadius(o.ring);
      final ox = math.cos(o.angle) * r, oy = math.sin(o.angle) * r;
      final dx = ox - px, dy = oy - py;
      final size = switch (o.kind) {
        ObjectKind.meteor => meteorSize,
        ObjectKind.star => starSize,
        ObjectKind.nova => novaSize,
      };
      final hit = (playerSize + size) * 0.85;
      if (dx * dx + dy * dy < hit * hit) {
        switch (o.kind) {
          case ObjectKind.meteor:
            crashed = true;
            _burst(ox, oy, 26, 0xFFFF6B4A, 1.2);
          case ObjectKind.star:
            o.gone = true;
            starsCollected++;
            score += starPoints;
            _burst(ox, oy, 14, 0xFFFFD45C, 1.0);
            events.add(GameEvent.star);
          case ObjectKind.nova:
            o.gone = true;
            novasCollected++;
            score += novaPoints;
            flash = 1;
            shake = math.max(shake, 0.35);
            waves.add(
              Shockwave(ox, oy, novaBlastRadius, speed: 5, color: 0xFFE8F4FF),
            );
            _burst(ox, oy, 30, 0xFFFFFFFF, 1.6);
            events.add(GameEvent.nova);
        }
      }
      if (!o.passed && playerAngle > o.angle + 0.25) {
        o.passed = true;
        if (o.kind == ObjectKind.meteor) score++;
      }
    }
    objects.removeWhere((o) => o.gone || playerAngle > o.angle + 0.6);
    return crashed;
  }

  void _clearRound() {
    lastBonus = roundBonus(round);
    score += lastBonus;
    phase = GamePhase.roundClear;
    clearTime = 0;
    flash = 0.6;
    waves.add(
      Shockwave(0, 0, ringRadius(maxRings) + 1, speed: 3.2, color: 0xFF9FD8FF),
    );
    events.add(GameEvent.roundClear);
  }

  /// Keeps waves of meteors placed ahead of the player.
  ///
  /// Each wave leaves some orbits free. Every free orbit of the previous wave
  /// is at most one hop from a free orbit of the next, and waves are spaced
  /// so one hop always fits, so every run can be survived.
  void _spawnAhead() {
    const lookAhead = math.pi * 1.25;
    final n = ringCount;
    while (_nextSpawnAngle < playerAngle + lookAhead) {
      final free = _chooseFree(n);
      for (var ring = 0; ring < n; ring++) {
        if (!free.contains(ring)) {
          objects.add(
            OrbitObject(
              kind: ObjectKind.meteor,
              angle: _nextSpawnAngle,
              ring: ring,
              seed: _rng.nextDouble(),
            ),
          );
        }
      }
      final roll = _rng.nextDouble();
      final bonusKind = roll < novaChance
          ? ObjectKind.nova
          : roll < novaChance + starChance
          ? ObjectKind.star
          : null;
      if (bonusKind != null) {
        final f = free.toList();
        objects.add(
          OrbitObject(
            kind: bonusKind,
            angle: _nextSpawnAngle,
            ring: f[_rng.nextInt(f.length)],
            seed: _rng.nextDouble(),
          ),
        );
      }
      _lastFree = free;

      final difficulty = math.min(1.0, (round - 1) / 4 + roundTime / 60);
      final minGapTime = 0.95 - 0.45 * difficulty; // seconds
      final gapTime = minGapTime + _rng.nextDouble() * 0.45;
      _nextSpawnAngle += math.max(gapTime * speed, minSafeGap);
    }
  }

  Set<int> _chooseFree(int n) {
    final free = <int>{};
    for (final p in _lastFree) {
      final options = [p - 1, p, p + 1].where((r) => r >= 0 && r < n).toList();
      free.add(options[_rng.nextInt(options.length)]);
    }
    final want = n <= 2 ? 1 : (_rng.nextDouble() < 0.35 ? 2 : 1);
    while (free.length < want) {
      free.add(_rng.nextInt(n));
    }
    if (free.length >= n) free.remove(free.last); // always place something
    return free;
  }

  /// A perfect-play helper for tests and the demo: the direction (-1, 0, +1)
  /// to move to reach the nearest free orbit of the next meteor wave.
  int autopilot() {
    if (phase == GamePhase.warp) return warp!.autopilot();
    double? waveAngle;
    for (final o in objects) {
      if (o.kind == ObjectKind.meteor &&
          !o.passed &&
          !o.gone &&
          o.angle > playerAngle - 0.2 &&
          (waveAngle == null || o.angle < waveAngle)) {
        waveAngle = o.angle;
      }
    }
    if (waveAngle == null) return 0;
    final blocked = {
      for (final o in objects)
        if (o.kind == ObjectKind.meteor && !o.gone && o.angle == waveAngle)
          o.ring,
    };
    var best = targetRing;
    var bestDist = 1 << 30;
    for (var r = 0; r < ringCount; r++) {
      if (blocked.contains(r)) continue;
      final d = (r - targetRing).abs();
      if (d < bestDist) {
        bestDist = d;
        best = r;
      }
    }
    return (best - targetRing).sign;
  }

  // ---- Effects ----

  void _updateEffects(double dt) {
    for (final s in sparks) {
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.vx *= 0.95;
      s.vy *= 0.95;
      s.life -= dt;
    }
    sparks.removeWhere((s) => s.life <= 0);

    for (final w in waves) {
      w.radius += w.speed * dt;
      for (final o in objects) {
        if (o.gone || o.kind != ObjectKind.meteor) continue;
        final r = ringRadius(o.ring);
        final dx = math.cos(o.angle) * r - w.x,
            dy = math.sin(o.angle) * r - w.y;
        if (dx * dx + dy * dy <= w.radius * w.radius) {
          o.gone = true;
          meteorsBlasted++;
          if (phase == GamePhase.playing) score++;
          _burst(
            math.cos(o.angle) * r,
            math.sin(o.angle) * r,
            14,
            0xFFFF8A5C,
            0.9,
          );
        }
      }
    }
    waves.removeWhere((w) => w.radius >= w.maxRadius);
    objects.removeWhere((o) => o.gone);

    shake = math.max(0, shake - dt * 2.5);
    flash = math.max(0, flash - dt * 2.2);
    newRingReveal = math.min(1, newRingReveal + dt * 1.2);
    final target = phase == GamePhase.roundClear || phase == GamePhase.warpOutro
        ? ringRadius(ringsForRound(round + 1) - 1)
        : outerRadius;
    viewRadius += (target - viewRadius) * math.min(1, dt * 2.5);
  }

  void _emitExhaust() {
    // Two blue engine plumes behind the ship.
    final h = playerHeading;
    final bx = playerX - math.cos(h) * 0.14, by = playerY - math.sin(h) * 0.14;
    for (var i = 0; i < 2; i++) {
      final side = i == 0 ? 1 : -1;
      final ox = -math.sin(h) * 0.03 * side, oy = math.cos(h) * 0.03 * side;
      final v = 0.25 + _rng.nextDouble() * 0.2;
      sparks.add(
        Spark(
          bx + ox,
          by + oy,
          -math.cos(h) * v + (_rng.nextDouble() - 0.5) * 0.1,
          -math.sin(h) * v + (_rng.nextDouble() - 0.5) * 0.1,
          0.25 + _rng.nextDouble() * 0.15,
          0xFF7FD8FF,
          0.022,
        ),
      );
    }
  }

  void _burst(double x, double y, int count, int color, double power) {
    // Keep the effect cheap on phones: drop the oldest sparks past a cap.
    final over = sparks.length + count - maxSparks;
    if (over > 0) sparks.removeRange(0, math.min(over, sparks.length));
    for (var i = 0; i < count; i++) {
      final a = _rng.nextDouble() * math.pi * 2;
      final v = (0.3 + _rng.nextDouble() * 1.2) * power;
      sparks.add(
        Spark(
          x,
          y,
          math.cos(a) * v,
          math.sin(a) * v,
          0.5 + _rng.nextDouble() * 0.6,
          color,
          0.02 + _rng.nextDouble() * 0.02,
        ),
      );
    }
  }

  static double _ease(double t) => t * t * (3 - 2 * t);
}
