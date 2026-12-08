import 'dart:math' as math;

/// Pure game logic for Orbit Hop, kept free of Flutter so it can be unit tested.
///
/// All distances are in "world units": the inner ring has radius
/// [innerRadius] and the painter scales world units to screen pixels.
enum GamePhase { ready, playing, over }

enum ObjectKind { meteor, star }

class OrbitObject {
  OrbitObject({required this.kind, required this.angle, required this.ring});

  final ObjectKind kind;

  /// Unwrapped angle in radians (keeps growing in the direction of travel).
  final double angle;

  /// 0 = inner ring, 1 = outer ring.
  final int ring;

  /// 0..1 fade-in progress, purely visual.
  double appear = 0;

  bool passed = false;
  bool collected = false;
}

class Spark {
  Spark(this.x, this.y, this.vx, this.vy, this.life, this.isGold);
  double x, y, vx, vy, life;
  final bool isGold;
}

class GameWorld {
  GameWorld({math.Random? random}) : _rng = random ?? math.Random();

  static const double innerRadius = 1.0;
  static const double outerRadius = 1.5;
  static const double playerSize = 0.09;
  static const double meteorSize = 0.1;
  static const double starSize = 0.08;

  /// Seconds the hop between rings takes.
  static const double hopDuration = 0.14;

  static const double startSpeed = 1.5; // rad/s
  static const double maxSpeed = 3.6; // rad/s

  final math.Random _rng;

  GamePhase phase = GamePhase.ready;
  double playerAngle = -math.pi / 2;
  int targetRing = 0;

  /// 0 = on inner ring, 1 = on outer ring; animates between during a hop.
  double ringBlend = 0;

  double speed = startSpeed;
  int score = 0;
  int starsCollected = 0;
  double elapsed = 0;
  double timeSinceOver = 0;
  double shake = 0;

  final List<OrbitObject> objects = [];
  final List<Spark> sparks = [];
  final List<({double angle, double ring})> trail = [];

  double _nextSpawnAngle = 0;
  int _lastRing = 0;

  double get playerRadius =>
      innerRadius + (outerRadius - innerRadius) * _ease(ringBlend);

  double get playerX => math.cos(playerAngle) * playerRadius;
  double get playerY => math.sin(playerAngle) * playerRadius;

  static double ringRadius(int ring) => ring == 0 ? innerRadius : outerRadius;

  /// Called on every tap. Returns true when the tap started a new run.
  bool tap() {
    switch (phase) {
      case GamePhase.ready:
        _start();
        return true;
      case GamePhase.playing:
        targetRing = 1 - targetRing;
        return false;
      case GamePhase.over:
        if (timeSinceOver < 0.6) return false;
        reset();
        _start();
        return true;
    }
  }

  void reset() {
    phase = GamePhase.ready;
    playerAngle = -math.pi / 2;
    targetRing = 0;
    ringBlend = 0;
    speed = startSpeed;
    score = 0;
    starsCollected = 0;
    elapsed = 0;
    timeSinceOver = 0;
    shake = 0;
    objects.clear();
    sparks.clear();
    trail.clear();
  }

  void _start() {
    phase = GamePhase.playing;
    // Leave a clear first stretch so the player can get oriented.
    _nextSpawnAngle = playerAngle + math.pi * 0.9;
    _lastRing = 0;
  }

  /// Advances the simulation by [dt] seconds. Returns true if the player
  /// crashed during this step.
  bool update(double dt) {
    dt = math.min(dt, 1 / 30); // avoid tunnelling after a frame hitch
    _updateSparks(dt);
    shake = math.max(0, shake - dt * 2.5);

    if (phase == GamePhase.ready) {
      playerAngle += startSpeed * 0.5 * dt; // idle drift on the title screen
      _recordTrail();
      return false;
    }
    if (phase == GamePhase.over) {
      timeSinceOver += dt;
      return false;
    }

    elapsed += dt;
    speed = math.min(maxSpeed, startSpeed + score * 0.035);
    playerAngle += speed * dt;

    final step = dt / hopDuration;
    if (targetRing == 1) {
      ringBlend = math.min(1, ringBlend + step);
    } else {
      ringBlend = math.max(0, ringBlend - step);
    }
    _recordTrail();

    _spawnAhead();

    var crashed = false;
    final px = playerX, py = playerY;
    for (final o in objects) {
      o.appear = math.min(1, o.appear + dt * 3);
      final r = ringRadius(o.ring);
      final ox = math.cos(o.angle) * r, oy = math.sin(o.angle) * r;
      final dx = ox - px, dy = oy - py;
      final size = o.kind == ObjectKind.meteor ? meteorSize : starSize;
      final hit = (playerSize + size) * 0.85;
      if (!o.collected && dx * dx + dy * dy < hit * hit) {
        if (o.kind == ObjectKind.meteor) {
          crashed = true;
          _burst(ox, oy, 26, gold: false);
        } else {
          o.collected = true;
          starsCollected++;
          score += 3;
          _burst(ox, oy, 12, gold: true);
        }
      }
      if (!o.passed && playerAngle > o.angle + 0.25) {
        o.passed = true;
        if (o.kind == ObjectKind.meteor) score++;
      }
    }
    objects.removeWhere((o) => o.collected || playerAngle > o.angle + 0.6);

    if (crashed) {
      phase = GamePhase.over;
      timeSinceOver = 0;
      shake = 1;
      _burst(px, py, 30, gold: false);
    }
    return crashed;
  }

  /// Keeps meteors (and the occasional star) placed ahead of the player.
  ///
  /// Spacing is expressed in seconds of travel so that, even at top speed,
  /// there is always enough time to hop to the free ring.
  void _spawnAhead() {
    const lookAhead = math.pi * 1.25;
    while (_nextSpawnAngle < playerAngle + lookAhead) {
      final ring = _rng.nextDouble() < 0.55 ? 1 - _lastRing : _lastRing;
      objects.add(
        OrbitObject(kind: ObjectKind.meteor, angle: _nextSpawnAngle, ring: ring),
      );
      if (_rng.nextDouble() < 0.22) {
        objects.add(
          OrbitObject(
            kind: ObjectKind.star,
            angle: _nextSpawnAngle,
            ring: 1 - ring,
          ),
        );
      }
      _lastRing = ring;

      final difficulty = math.min(1.0, score / 60);
      final minGapTime = 0.85 - 0.4 * difficulty; // seconds
      final gapTime = minGapTime + _rng.nextDouble() * 0.45;
      _nextSpawnAngle += math.max(gapTime * speed, minSafeGap);
    }
  }

  /// Smallest angular gap between consecutive meteors at any speed.
  static double get minSafeGap =>
      maxSpeed * (hopDuration * 2) + 2 * (playerSize + meteorSize) / innerRadius;

  void _recordTrail() {
    trail.insert(0, (angle: playerAngle, ring: playerRadius));
    if (trail.length > 18) trail.removeLast();
  }

  void _burst(double x, double y, int count, {required bool gold}) {
    for (var i = 0; i < count; i++) {
      final a = _rng.nextDouble() * math.pi * 2;
      final v = 0.4 + _rng.nextDouble() * 1.2;
      sparks.add(
        Spark(x, y, math.cos(a) * v, math.sin(a) * v,
            0.5 + _rng.nextDouble() * 0.5, gold),
      );
    }
  }

  void _updateSparks(double dt) {
    for (final s in sparks) {
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.vx *= 0.96;
      s.vy *= 0.96;
      s.life -= dt;
    }
    sparks.removeWhere((s) => s.life <= 0);
  }

  static double _ease(double t) => t * t * (3 - 2 * t);
}
