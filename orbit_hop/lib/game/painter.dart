import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import 'chase_view.dart';
import 'warp.dart';
import 'world.dart';

/// Decoded image assets. Any may be null while loading; the painter falls
/// back to vector drawing so the game never shows a blank frame.
class GameArt {
  ui.Image? background;
  ui.Image? neutronStar;
  ui.Image? ship;

  /// Rear view of the ship, nose up, for the warp tunnel.
  ui.Image? shipRear;

  /// Still of the warp tunnel, shown until the video is playing.
  ui.Image? warpTunnel;

  /// True while the warp video is playing behind the canvas.
  bool warpVideoPlaying = false;

  /// Where the neutron star sits in the background image, in pixels.
  static const backgroundStarCentre = Offset(832, 460);

  /// The glowing core's radius as a fraction of the star sprite's half-size.
  static const coreFraction = 0.37;
}

class GamePainter extends CustomPainter {
  GamePainter({
    required this.world,
    required this.art,
    required double Function() clock,
    required Listenable repaint,
  }) : _clock = clock,
       super(repaint: repaint);

  final GameWorld world;
  final GameArt art;
  final double Function() _clock;
  double get time => _clock();

  static const _cyan = Color(0xFF6CF2FF);
  static const _gold = Color(0xFFFFD45C);
  static const _ember = Color(0xFFFF6B4A);

  /// World radius of the neutron star's glowing core.
  static const coreRadius = 0.36;

  static final List<_SkyStar> _sky = _makeSky();

  static List<_SkyStar> _makeSky() {
    final rng = math.Random(11);
    return List.generate(160, (i) {
      return _SkyStar(
        rng.nextDouble() * math.pi * 2,
        math.sqrt(rng.nextDouble()),
        0.4 + rng.nextDouble() * 1.4,
        rng.nextInt(3),
        rng.nextDouble() * math.pi * 2,
      );
    });
  }

  @override
  void paint(Canvas canvas, Size size) {
    if (world.phase == GamePhase.warpIntro) {
      _paintWarpIntro(canvas, size);
      return;
    }
    if (world.inWarp) {
      _paintWarp(canvas, size);
      return;
    }
    _paintOrbitScene(canvas, size);
  }

  void _paintOrbitScene(Canvas canvas, Size size) {
    final view = _chaseView(size);
    final body = Offset(size.width * 0.74, size.height * 0.27);

    _paintBackground(canvas, size, body);
    _paintSky(canvas, size, view);

    // The star (or planet) hangs at the top right: the track bends around it.
    final bodyScale = size.width * 0.36 * GameArt.coreFraction / coreRadius;
    canvas.save();
    canvas.translate(body.dx, body.dy);
    if (world.starSystem == StarSystem.ringedPlanet) {
      _paintPlanet(canvas, bodyScale * 0.62);
    } else {
      _paintNeutronStar(canvas, bodyScale);
    }
    canvas.restore();

    canvas.save();
    if (world.shake > 0) {
      final s = world.shake * world.shake * 14;
      canvas.translate(math.sin(time * 90) * s, math.cos(time * 77) * s);
    }

    _paintTrack(canvas, size, view);
    _paintWaves(canvas, view);

    // Far objects first; the ship goes in between so passing meteors
    // overlap it correctly.
    final ship = view.project(world.playerRadius, 0, 0.06);
    final items = <(double, void Function())>[];
    for (final o in world.objects) {
      final ahead = o.angle - world.playerAngle;
      if (ahead < -0.45 || ahead > _trackAhead) continue;
      final lift = switch (o.kind) {
        ObjectKind.meteor => GameWorld.meteorSize * 1.5,
        ObjectKind.star => GameWorld.starSize * 1.6,
        ObjectKind.nova => GameWorld.novaSize * 1.6,
      };
      final p = view.project(GameWorld.ringRadius(o.ring), ahead, lift);
      if (p == null) continue;
      items.add((p.depth, () => _paintObject(canvas, o, p, ahead, body)));
    }
    if (ship != null && world.phase != GamePhase.over) {
      items.add((ship.depth, () => _paintShip(canvas, view, ship)));
    }
    items.sort((a, b) => b.$1.compareTo(a.$1));
    for (final it in items) {
      it.$2();
    }
    _paintSparks(canvas, view);
    canvas.restore();

    if (world.flash > 0) {
      canvas.drawRect(
        Offset.zero & size,
        Paint()..color = Colors.white.withValues(alpha: world.flash * 0.35),
      );
    }
  }

  /// How far ahead (radians) the track and objects are drawn.
  static const _trackAhead = 3.0;

  ChaseView _chaseView(Size size) {
    // The camera eases toward the ship's lane, so hops slide the view a bit.
    final mid = (GameWorld.baseRadius + world.viewRadius) / 2;
    // Pull back a little as orbits are added so every lane stays in view.
    final lanes =
        (world.viewRadius - GameWorld.baseRadius) / GameWorld.ringSpacing + 1;
    return ChaseView(
      size,
      cameraRadius: mid + (world.playerRadius - mid) * 0.3,
      zoom: 1 - 0.07 * (lanes - 2),
    );
  }

  /// Fades things out toward the far end of the drawn track.
  static double _distanceFade(double ahead) =>
      ((_trackAhead - ahead) / 0.9).clamp(0.0, 1.0);

  // ---------------------------------------------------------------- backdrop

  void _paintBackground(Canvas canvas, Size size, Offset body) {
    final rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [Color(0xFF070A1E), Color(0xFF140A2A)],
        ).createShader(rect),
    );

    final bg = art.background;
    if (bg != null) {
      // Cover the screen with the nebula, its star behind the central body.
      final c = GameArt.backgroundStarCentre;
      final w = bg.width.toDouble(), h = bg.height.toDouble();
      var s = [
        body.dx / c.dx,
        (size.width - body.dx) / (w - c.dx),
        body.dy / c.dy,
        (size.height - body.dy) / (h - c.dy),
      ].reduce(math.max);
      s *= 1.04 + 0.03 * math.sin(time * 0.07); // slow breathing zoom
      canvas.drawImageRect(
        bg,
        Rect.fromLTWH(0, 0, w, h),
        Rect.fromLTWH(body.dx - c.dx * s, body.dy - c.dy * s, w * s, h * s),
        Paint()
          ..filterQuality = FilterQuality.high
          ..colorFilter = world.starSystem == StarSystem.ringedPlanet
              ? _planetTint
              : null,
      );
    }

    // Darken the lower screen, where the track is, so objects stand out.
    canvas.drawRect(
      rect,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [
            Color(0x00050714),
            Color(0x00050714),
            Color(0x99050714),
            Color(0xDD03040C),
          ],
          stops: [0.0, 0.32, 0.6, 1.0],
        ).createShader(rect),
    );
  }

  void _paintSky(Canvas canvas, Size size, ChaseView view) {
    // Distant stars wheel past as the ship turns: one full sweep per orbit.
    final span = 2 * math.pi * ChaseView.focal * size.width;
    final shift = world.playerAngle * ChaseView.focal * size.width;
    final paint = Paint();
    for (final s in _sky) {
      final x = (s.angle / (2 * math.pi) * span + shift) % span;
      if (x > size.width + 4) continue;
      final y = s.dist * size.height * 0.62;
      final tw = 0.45 + 0.45 * math.sin(time * (1.2 + s.layer) + s.phase);
      paint.color = Colors.white.withValues(alpha: tw * (0.4 + s.layer * 0.25));
      canvas.drawCircle(Offset(x, y), s.size * (0.7 + s.layer * 0.3), paint);
    }
  }

  // ---------------------------------------------------------------- centre

  void _paintNeutronStar(Canvas canvas, double scale) {
    final core = coreRadius * scale;
    final pulse = 1 + 0.04 * math.sin(time * 5.0);

    // Soft additive halo.
    canvas.drawCircle(
      Offset.zero,
      core * 2.6 * pulse,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader =
            RadialGradient(
              colors: [
                const Color(0xFF6FA8FF).withValues(alpha: 0.32),
                const Color(0xFF5B4BFF).withValues(alpha: 0.12),
                const Color(0x00000000),
              ],
              stops: const [0.0, 0.45, 1.0],
            ).createShader(
              Rect.fromCircle(center: Offset.zero, radius: core * 2.6),
            ),
    );

    final img = art.neutronStar;
    if (img != null) {
      final half = core / GameArt.coreFraction * pulse;
      canvas.save();
      canvas.rotate(time * 0.22); // the beams sweep like a pulsar
      canvas.drawImageRect(
        img,
        Rect.fromLTWH(0, 0, img.width.toDouble(), img.height.toDouble()),
        Rect.fromCircle(center: Offset.zero, radius: half),
        Paint()..filterQuality = FilterQuality.high,
      );
      canvas.restore();
    } else {
      canvas.drawCircle(
        Offset.zero,
        core,
        Paint()
          ..shader = const RadialGradient(
            colors: [Colors.white, Color(0xFF7FB8FF), Color(0xFF2A49C8)],
            stops: [0.0, 0.45, 1.0],
          ).createShader(Rect.fromCircle(center: Offset.zero, radius: core)),
      );
    }

    // Hot white centre flicker.
    canvas.drawCircle(
      Offset.zero,
      core * 0.55,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader =
            RadialGradient(
              colors: [
                Colors.white.withValues(
                  alpha: 0.35 + 0.15 * math.sin(time * 11),
                ),
                const Color(0x00000000),
              ],
            ).createShader(
              Rect.fromCircle(center: Offset.zero, radius: core * 0.55),
            ),
    );
  }

  // ---------------------------------------------------------------- track

  void _paintTrack(Canvas canvas, Size size, ChaseView view) {
    final n = world.ringCount;
    const half = GameWorld.ringSpacing / 2;
    const step = 0.06;
    const from = -0.4;
    final reveal = world.newRingReveal < 1
        ? Curves.easeOut.transform(world.newRingReveal)
        : 1.0;
    final samples = <double>[
      for (var a = from; a <= _trackAhead + 1e-6; a += step) a,
    ];

    double edgeRadius(int j) => GameWorld.ringRadius(0) - half + j * 2 * half;

    // Projected points along a circle; null where behind the camera.
    List<Offset?> line(double r, double lift) => [
      for (final a in samples) view.project(r, a, lift)?.pos,
    ];

    // Draws a polyline piece by piece so it fades with distance.
    void stroke(List<Offset?> pts, Paint paint, double alpha) {
      final base = paint.color;
      for (var k = 0; k + 1 < pts.length; k++) {
        final a = pts[k], b = pts[k + 1];
        if (a == null || b == null) continue;
        final f = _distanceFade(samples[k]);
        if (f <= 0) continue;
        paint.color = base.withValues(alpha: base.a * alpha * f);
        canvas.drawLine(a, b, paint);
      }
      paint.color = base;
    }

    // Fills the band between two lines, in fading slices.
    void band(List<Offset?> a, List<Offset?> b, Color color) {
      final paint = Paint();
      for (var k = 0; k + 1 < a.length; k++) {
        final a0 = a[k], a1 = a[k + 1], b0 = b[k], b1 = b[k + 1];
        if (a0 == null || a1 == null || b0 == null || b1 == null) continue;
        final f = _distanceFade(samples[k]);
        if (f <= 0) continue;
        paint.color = color.withValues(alpha: color.a * f);
        canvas.drawPath(Path()..addPolygon([a0, a1, b1, b0], true), paint);
      }
    }

    final edges = [for (var j = 0; j <= n; j++) line(edgeRadius(j), 0)];
    for (var i = 0; i < n; i++) {
      final isNew = i == n - 1 && reveal < 1;
      final current = i == world.targetRing && world.phase != GamePhase.over;
      final base = current
          ? const Color(0xFF15405C)
          : (i.isEven ? const Color(0xFF151B40) : const Color(0xFF1B234C));
      band(
        edges[i],
        edges[i + 1],
        base.withValues(alpha: (current ? 0.8 : 0.66) * (isNew ? reveal : 1)),
      );
    }

    // Inner rim glows from the star; the outer edge is a raised barrier.
    stroke(
      edges.first,
      Paint()
        ..strokeWidth = 7
        ..strokeCap = StrokeCap.round
        ..color = const Color(0xFF7FB8FF).withValues(alpha: 0.35)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5),
      1,
    );
    stroke(
      edges.first,
      Paint()
        ..strokeWidth = 2
        ..strokeCap = StrokeCap.round
        ..color = const Color(0xFFCFE6FF).withValues(alpha: 0.85),
      1,
    );
    final wallTop = line(edgeRadius(n), 0.1);
    band(
      edges.last,
      wallTop,
      const Color(0xFF8A5CFF).withValues(alpha: 0.32 * reveal),
    );
    stroke(
      wallTop,
      Paint()
        ..strokeWidth = 2
        ..strokeCap = StrokeCap.round
        ..color = const Color(0xFFD9A8FF).withValues(alpha: 0.9),
      reveal,
    );

    // Orbit lines down the middle of each lane; the ship's lane in cyan.
    for (var i = 0; i < n; i++) {
      final isNew = i == n - 1 && reveal < 1;
      final current = i == world.targetRing && world.phase != GamePhase.over;
      final pts = line(GameWorld.ringRadius(i), 0.005);
      final alpha = (current ? 0.9 : 0.42) * (isNew ? reveal : 1);
      final colour = current ? _cyan : const Color(0xFF9FB4FF);
      stroke(
        pts,
        Paint()
          ..strokeWidth = current ? 9 : 5
          ..strokeCap = StrokeCap.round
          ..color = colour.withValues(alpha: 0.35)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4),
        alpha,
      );
      stroke(
        pts,
        Paint()
          ..strokeWidth = current ? 2.4 : 1.4
          ..strokeCap = StrokeCap.round
          ..color = current ? _cyan : Colors.white,
        alpha,
      );
    }

    // Dashes on the lane dividers rush past to show speed.
    const dashGap = 0.22, dashLen = 0.09;
    final phase = world.playerAngle % dashGap;
    final dash = Paint()..strokeCap = StrokeCap.round;
    for (var j = 1; j < n; j++) {
      final r = edgeRadius(j);
      final isNew = j == n - 1 && reveal < 1;
      for (var a = -phase - dashGap; a < _trackAhead; a += dashGap) {
        final p0 = view.project(r, a, 0.004);
        final p1 = view.project(r, a + dashLen, 0.004);
        if (p0 == null || p1 == null) continue;
        dash
          ..strokeWidth = math.max(1, 0.02 * p0.scale)
          ..color = Colors.white.withValues(
            alpha: 0.6 * _distanceFade(a) * (isNew ? reveal : 1),
          );
        canvas.drawLine(p0.pos, p1.pos, dash);
      }
    }
  }

  // ---------------------------------------------------------------- objects

  void _paintObject(
    Canvas canvas,
    OrbitObject o,
    ChasePoint p,
    double ahead,
    Offset body,
  ) {
    final a = Curves.easeOut.transform(o.appear) * _distanceFade(ahead);
    if (a <= 0.01) return;
    // A soft shadow on the track under each object.
    final ground = p.pos + Offset(0, p.scale * 0.11);
    canvas.drawOval(
      Rect.fromCenter(
        center: ground,
        width: p.scale * 0.22,
        height: p.scale * 0.07,
      ),
      Paint()
        ..color = Colors.black.withValues(alpha: 0.35 * a)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, p.scale * 0.02 + 0.5),
    );
    switch (o.kind) {
      case ObjectKind.meteor:
        final d = body - p.pos;
        _paintMeteor(
          canvas,
          p.pos,
          GameWorld.meteorSize * 1.55 * p.scale,
          a,
          o,
          d / math.max(1, d.distance),
        );
      case ObjectKind.star:
        _paintGoldStar(canvas, p.pos, GameWorld.starSize * 1.6 * p.scale, a, o);
      case ObjectKind.nova:
        _paintNova(canvas, p.pos, GameWorld.novaSize * 1.2 * p.scale, a, o);
    }
  }

  void _paintMeteor(
    Canvas canvas,
    Offset pos,
    double size,
    double a,
    OrbitObject o,
    Offset toStar,
  ) {
    // Ember glow.
    canvas.drawCircle(
      pos,
      size * 1.9,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader = RadialGradient(
          colors: [
            _ember.withValues(alpha: 0.7 * a),
            const Color(0x00000000),
          ],
        ).createShader(Rect.fromCircle(center: pos, radius: size * 1.9)),
    );

    // Light comes from the central star.
    canvas.save();
    canvas.translate(pos.dx, pos.dy);
    final spin = time * (0.6 + o.seed) + o.seed * 10;
    final path = _rockPath(size, o.seed);
    canvas.save();
    canvas.rotate(spin);
    final lightLocal = _rotate(toStar, -spin);
    canvas.drawPath(
      path,
      Paint()
        ..color = Color.fromRGBO(255, 255, 255, a)
        ..shader = RadialGradient(
          center: Alignment(lightLocal.dx * 0.55, lightLocal.dy * 0.55),
          radius: 1.0,
          colors: [
            Color.lerp(const Color(0xFFFFE2C8), Colors.transparent, 1 - a)!,
            Color.lerp(const Color(0xFFA0705A), Colors.transparent, 1 - a)!,
            Color.lerp(const Color(0xFF3A2018), Colors.transparent, 1 - a)!,
          ],
          stops: const [0.0, 0.5, 1.0],
        ).createShader(Rect.fromCircle(center: Offset.zero, radius: size)),
    );
    // Craters.
    final crater = Paint()
      ..color = const Color(0xFF1E120E).withValues(alpha: 0.28 * a);
    final rim = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = size * 0.04
      ..color = const Color(0xFFFFE2C8).withValues(alpha: 0.18 * a);
    for (var i = 0; i < 3; i++) {
      final ca = o.seed * 20 + i * 2.1;
      final cr = size * (0.08 + 0.16 * ((o.seed * (i + 3) * 7.3) % 1));
      final cd = size * (0.25 + 0.3 * ((o.seed * (i + 1) * 3.7) % 1));
      final c = Offset(math.cos(ca), math.sin(ca)) * cd;
      canvas.drawCircle(c, cr, crater);
      canvas.drawCircle(c + Offset(cr * 0.15, cr * 0.15), cr, rim);
    }
    canvas.restore();
    // Hot rim on the side facing away from the star.
    canvas.drawPath(
      path.transform(Matrix4.rotationZ(spin).storage),
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = size * 0.16
        ..shader = LinearGradient(
          begin: Alignment(toStar.dx, toStar.dy),
          end: Alignment(-toStar.dx, -toStar.dy),
          colors: [
            Colors.transparent,
            const Color(0xFFFF8A3C).withValues(alpha: 0.9 * a),
          ],
        ).createShader(Rect.fromCircle(center: Offset.zero, radius: size)),
    );
    canvas.restore();
  }

  void _paintGoldStar(
    Canvas canvas,
    Offset pos,
    double size,
    double a,
    OrbitObject o,
  ) {
    final pulse = 1 + 0.12 * math.sin(time * 6 + o.seed * 6);
    canvas.drawCircle(
      pos,
      size * 2.4,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader = RadialGradient(
          colors: [
            _gold.withValues(alpha: 0.5 * a),
            const Color(0x00000000),
          ],
        ).createShader(Rect.fromCircle(center: pos, radius: size * 2.4)),
    );
    canvas.save();
    canvas.translate(pos.dx, pos.dy);
    canvas.rotate(time * 1.5);
    final p = _starPath(size * pulse, 5, 0.45);
    canvas.drawPath(
      p,
      Paint()
        ..shader = RadialGradient(
          colors: [
            Colors.white.withValues(alpha: a),
            _gold.withValues(alpha: a),
            const Color(0xFFE69A1C).withValues(alpha: a),
          ],
          stops: const [0.0, 0.45, 1.0],
        ).createShader(Rect.fromCircle(center: Offset.zero, radius: size)),
    );
    canvas.restore();
  }

  void _paintNova(
    Canvas canvas,
    Offset pos,
    double size,
    double a,
    OrbitObject o,
  ) {
    final pulse = 1 + 0.18 * math.sin(time * 8);
    final glow = Paint()
      ..blendMode = BlendMode.plus
      ..shader = RadialGradient(
        colors: [
          Colors.white.withValues(alpha: 0.85 * a),
          const Color(0xFF9FD8FF).withValues(alpha: 0.35 * a),
          const Color(0x00000000),
        ],
        stops: const [0.0, 0.35, 1.0],
      ).createShader(Rect.fromCircle(center: pos, radius: size * 3.2));
    canvas.drawCircle(pos, size * 3.2, glow);

    // Pulsing ring that says "special".
    final ringT = (time * 1.4 + o.seed) % 1;
    canvas.drawCircle(
      pos,
      size * (1.2 + ringT * 2.2),
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.6
        ..color = Colors.white.withValues(alpha: (1 - ringT) * 0.7 * a),
    );

    canvas.save();
    canvas.translate(pos.dx, pos.dy);
    canvas.rotate(time * 0.8);
    // Long rays.
    final ray = Paint()
      ..blendMode = BlendMode.plus
      ..color = Colors.white.withValues(alpha: 0.75 * a);
    for (var i = 0; i < 4; i++) {
      canvas.save();
      canvas.rotate(i * math.pi / 4 + (i.isOdd ? 0 : 0));
      final len = size * (i.isEven ? 2.8 : 1.7) * pulse;
      canvas.drawPath(
        Path()
          ..moveTo(-len, 0)
          ..lineTo(0, -size * 0.12)
          ..lineTo(len, 0)
          ..lineTo(0, size * 0.12)
          ..close(),
        ray,
      );
      canvas.restore();
    }
    canvas.drawPath(
      _starPath(size * pulse, 8, 0.5),
      Paint()..color = Colors.white.withValues(alpha: a),
    );
    canvas.restore();
  }

  // ---------------------------------------------------------------- ship

  void _paintShip(Canvas canvas, ChaseView view, ChasePoint p) {
    final r = world.playerRadius;
    // Point the nose along the track, lean into the bend and into each hop.
    final ahead = view.project(r, 0.12, 0.06);
    var roll = 0.0;
    if (ahead != null) {
      final d = ahead.pos - p.pos;
      roll = math.atan2(d.dy, d.dx) + math.pi / 2;
    }
    final hop = (world.targetRing - world.ringPos).clamp(-1.0, 1.0);
    roll += 0.1 - hop * 0.3; // outwards is to the left on screen

    final img = art.shipRear;
    final width = 0.36 * p.scale;
    final height = img == null ? width * 1.8 : width * img.height / img.width;
    final bob = math.sin(time * 3.1) * width * 0.015;
    final centre = p.pos + Offset(0, -height * 0.32 + bob);

    // Shadow on the track.
    canvas.drawOval(
      Rect.fromCenter(
        center: p.pos + Offset(0, p.scale * 0.04),
        width: width * 0.9,
        height: width * 0.22,
      ),
      Paint()
        ..color = Colors.black.withValues(alpha: 0.45)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, width * 0.05),
    );

    // Engine glow below the nozzles.
    final flicker = 0.85 + 0.15 * math.sin(time * 40);
    final glowAt = centre + Offset(0, height * 0.36);
    canvas.drawCircle(
      glowAt,
      width * 0.55 * flicker,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader = RadialGradient(
          colors: [
            const Color(0xFFBFF0FF).withValues(alpha: 0.85),
            const Color(0xFF3AA8FF).withValues(alpha: 0.3),
            const Color(0x00000000),
          ],
          stops: const [0.0, 0.35, 1.0],
        ).createShader(Rect.fromCircle(center: glowAt, radius: width * 0.55)),
    );

    canvas.save();
    canvas.translate(centre.dx, centre.dy);
    canvas.rotate(roll);
    if (img != null) {
      canvas.drawImageRect(
        img,
        Rect.fromLTWH(0, 0, img.width.toDouble(), img.height.toDouble()),
        Rect.fromCenter(center: Offset.zero, width: width, height: height),
        Paint()..filterQuality = FilterQuality.high,
      );
    } else {
      canvas.drawPath(
        Path()
          ..moveTo(0, -height / 2)
          ..lineTo(width / 2, height / 2)
          ..lineTo(0, height * 0.3)
          ..lineTo(-width / 2, height / 2)
          ..close(),
        Paint()..color = const Color(0xFFE6E8EE),
      );
    }
    canvas.restore();
  }

  // ---------------------------------------------------------------- effects

  void _paintSparks(Canvas canvas, ChaseView view) {
    final paint = Paint()..blendMode = BlendMode.plus;
    final maxSpark = view.size.width * 0.012;
    for (final s in world.sparks) {
      final p = view.projectWorld(s.x, s.y, 0.08, world.playerAngle);
      if (p == null || p.depth < 0.6) continue;
      final a = s.life.clamp(0.0, 1.0);
      paint.color = Color(s.color).withValues(alpha: a);
      // Cap the size so sparks flying at the camera don't become blobs.
      final r = math.min(p.scale * s.size * (0.4 + a), maxSpark);
      canvas.drawCircle(p.pos, r, paint);
    }
  }

  void _paintWaves(Canvas canvas, ChaseView view) {
    for (final w in world.waves) {
      final fade = (1 - w.progress).clamp(0.0, 1.0);
      final glow = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 16 * fade + 2
        ..blendMode = BlendMode.plus
        ..color = Color(w.color).withValues(alpha: 0.25 * fade)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8);
      final line = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 3
        ..color = Color(w.color).withValues(alpha: 0.85 * fade);
      // Split the ring where it passes behind the camera.
      var run = <Offset>[];
      void flush() {
        if (run.length > 1) {
          canvas.drawPoints(ui.PointMode.polygon, run, glow);
          canvas.drawPoints(ui.PointMode.polygon, run, line);
        }
        run = <Offset>[];
      }

      for (var i = 0; i <= 64; i++) {
        final t = i / 64 * 2 * math.pi;
        final p = view.projectWorld(
          w.x + math.cos(t) * w.radius,
          w.y + math.sin(t) * w.radius,
          0.03,
          world.playerAngle,
        );
        if (p == null) {
          flush();
        } else {
          run.add(p.pos);
        }
      }
      flush();
    }
  }

  // ================================================================ planet

  /// Recolours the blue nebula to warm amber and rose for the planet's system.
  static final ColorFilter _planetTint = ColorFilter.matrix(<double>[
    0.20, 0.25, 0.85, 0, 0, //
    0.10, 0.70, 0.35, 0, 0, //
    0.55, 0.20, 0.15, 0, 0, //
    0, 0, 0, 1, 0,
  ]);

  void _paintPlanet(Canvas canvas, double scale) {
    final r = 0.5 * scale;
    const tilt = -0.32;

    // Atmosphere glow.
    canvas.drawCircle(
      Offset.zero,
      r * 1.6,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader = RadialGradient(
          colors: [
            const Color(0xFF5FE0D0).withValues(alpha: 0.32),
            const Color(0x00000000),
          ],
          stops: const [0.6, 1.0],
        ).createShader(Rect.fromCircle(center: Offset.zero, radius: r * 1.6)),
    );

    _paintPlanetRing(canvas, r, tilt, back: true);

    // Body: soft bands from one long gradient, drifting slowly.
    canvas.save();
    canvas.clipPath(
      Path()..addOval(Rect.fromCircle(center: Offset.zero, radius: r)),
    );
    canvas.rotate(tilt);
    final drift = math.sin(time * 0.2) * 0.02;
    canvas.drawRect(
      Rect.fromCircle(center: Offset.zero, radius: r * 1.3),
      Paint()
        ..shader = LinearGradient(
          begin: Alignment(0, -1 + drift),
          end: Alignment(0, 1 + drift),
          colors: const [
            Color(0xFF2A8C8A),
            Color(0xFF7FC7B4),
            Color(0xFFE9C08A),
            Color(0xFFC98650),
            Color(0xFF2C7F86),
            Color(0xFF1C5866),
            Color(0xFFE2B276),
            Color(0xFFF4DDB0),
            Color(0xFFB8743F),
            Color(0xFF2B7A84),
            Color(0xFF6DB8AA),
            Color(0xFFDDA766),
            Color(0xFF225E6C),
          ],
        ).createShader(Rect.fromCircle(center: Offset.zero, radius: r * 1.3)),
    );
    // A drifting storm with a soft halo.
    final storm = Offset(math.sin(time * 0.15) * r * 0.45, r * 0.3);
    canvas.drawOval(
      Rect.fromCenter(center: storm, width: r * 0.42, height: r * 0.2),
      Paint()
        ..color = const Color(0xFFB8743F).withValues(alpha: 0.6)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, r * 0.03),
    );
    canvas.drawOval(
      Rect.fromCenter(center: storm, width: r * 0.26, height: r * 0.11),
      Paint()..color = const Color(0xFFF7E3BE).withValues(alpha: 0.85),
    );
    canvas.restore();

    // Day/night: lit from the upper left, deep shadow lower right.
    canvas.drawCircle(
      Offset.zero,
      r,
      Paint()
        ..shader = RadialGradient(
          center: const Alignment(-0.5, -0.55),
          radius: 1.2,
          colors: [
            Colors.white.withValues(alpha: 0.3),
            Colors.transparent,
            Colors.black.withValues(alpha: 0.55),
            Colors.black.withValues(alpha: 0.9),
          ],
          stops: const [0.0, 0.38, 0.75, 1.0],
        ).createShader(Rect.fromCircle(center: Offset.zero, radius: r)),
    );
    // Thin bright rim on the lit edge.
    canvas.drawArc(
      Rect.fromCircle(center: Offset.zero, radius: r),
      math.pi * 0.95,
      math.pi * 0.7,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = r * 0.03
        ..color = const Color(0xFFBFF7EE).withValues(alpha: 0.6),
    );

    _paintPlanetRing(canvas, r, tilt, back: false);
  }

  /// Fine ringlets; the back half is drawn before the planet, the front after.
  void _paintPlanetRing(
    Canvas canvas,
    double r,
    double tilt, {
    required bool back,
  }) {
    canvas.save();
    canvas.rotate(tilt);
    const n = 22;
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = r * 0.045;
    for (var i = 0; i < n; i++) {
      final f = i / (n - 1);
      final radius = r * (1.35 + f * 0.8);
      // Gaps and density variation like a real ring system.
      final density =
          (0.55 + 0.45 * math.sin(f * 19 + 1.3)) *
          (f > 0.58 && f < 0.66 ? 0.12 : 1); // a Cassini-style gap
      final c = Color.lerp(
        const Color(0xFFF1D9A8),
        const Color(0xFFB98E5A),
        (i % 3) / 2,
      )!;
      paint.color = c.withValues(alpha: (back ? 0.45 : 0.75) * density);
      canvas.drawArc(
        Rect.fromCenter(
          center: Offset.zero,
          width: radius * 2,
          height: radius * 0.52,
        ),
        back ? math.pi : 0,
        math.pi,
        false,
        paint,
      );
    }
    canvas.restore();
  }

  // ================================================================ warp

  /// Vanishing point of the tunnel, as a fraction of the screen.
  static const warpVanish = Offset(0.5, 0.30);
  static const warpShipY = 0.80;
  static const _perspective = 9.0;

  void _paintWarpIntro(Canvas canvas, Size size) {
    // The video plays letterboxed behind; add a soft frame and fade-in.
    final t = world.phaseTime;
    if (t < 0.6) {
      canvas.drawRect(
        Offset.zero & size,
        Paint()..color = Colors.white.withValues(alpha: (1 - t / 0.6) * 0.9),
      );
    }
    if (!art.warpVideoPlaying) {
      final img = art.warpTunnel;
      if (img != null) {
        final h = size.width * 9 / 16;
        final dst = Rect.fromCenter(
          center: Offset(size.width / 2, size.height * 0.45),
          width: size.width,
          height: h,
        );
        canvas.drawImageRect(
          img,
          _coverSrc(img, dst.size),
          dst,
          Paint()..filterQuality = FilterQuality.high,
        );
      }
    }
  }

  void _paintWarp(Canvas canvas, Size size) {
    final w = world.warp;
    final vp = Offset(size.width * warpVanish.dx, size.height * warpVanish.dy);
    final shipY = size.height * warpShipY;
    final laneW = size.width * 0.27;
    final progress = w?.progress ?? 0;
    final speed = 1 + progress * 0.8;

    if (!art.warpVideoPlaying) _paintWarpPoster(canvas, size, vp);

    // Darken top and bottom for the HUD and ship, keep the vortex bright.
    canvas.drawRect(
      Offset.zero & size,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [
            Color(0xAA03040C),
            Color(0x2203040C),
            Color(0x1103040C),
            Color(0x9903040C),
          ],
          stops: [0.0, 0.25, 0.6, 1.0],
        ).createShader(Offset.zero & size),
    );

    canvas.save();
    if (world.shake > 0) {
      final s = world.shake * world.shake * 16;
      canvas.translate(math.sin(time * 90) * s, math.cos(time * 77) * s);
    }

    _paintWarpStreaks(canvas, size, vp, speed);
    _paintLanes(canvas, size, vp, shipY, laneW, speed);

    if (w != null) {
      final objs = [...w.objects]..sort((a, b) => b.z.compareTo(a.z));
      for (final o in objs) {
        _paintWarpObject(canvas, o, vp, shipY, laneW);
      }
      if (world.phase != GamePhase.over) {
        _paintRearShip(canvas, w, vp, shipY, laneW);
      }
      final sp = Paint()..blendMode = BlendMode.plus;
      for (final s in w.sparks) {
        final a = s.life.clamp(0.0, 1.0);
        sp.color = Color(s.color).withValues(alpha: a);
        canvas.drawCircle(
          Offset(vp.dx + s.x * laneW, shipY + s.y * laneW),
          laneW * s.size * (0.4 + a),
          sp,
        );
      }
    }
    canvas.restore();

    if (world.flash > 0) {
      canvas.drawRect(
        Offset.zero & size,
        Paint()..color = Colors.white.withValues(alpha: world.flash * 0.35),
      );
    }
  }

  /// Fallback tunnel from the still photo, zooming in a loop so it moves.
  void _paintWarpPoster(Canvas canvas, Size size, Offset vp) {
    canvas.drawRect(
      Offset.zero & size,
      Paint()..color = const Color(0xFF05061A),
    );
    final img = art.warpTunnel;
    if (img == null) return;
    // The vortex sits at about (313, 346) in the cropped still.
    const focus = Offset(313, 346);
    for (var layer = 0; layer < 2; layer++) {
      final t = (time * 0.35 + layer * 0.5) % 1;
      final s = size.height / img.height * (1.15 + t * 0.9);
      final alpha = math.sin(t * math.pi);
      canvas.drawImageRect(
        img,
        Rect.fromLTWH(0, 0, img.width.toDouble(), img.height.toDouble()),
        Rect.fromLTWH(
          vp.dx - focus.dx * s,
          vp.dy - focus.dy * s,
          img.width * s,
          img.height * s,
        ),
        Paint()
          ..filterQuality = FilterQuality.medium
          ..color = Colors.white.withValues(alpha: alpha),
      );
    }
  }

  void _paintWarpStreaks(Canvas canvas, Size size, Offset vp, double speed) {
    final maxR = math.sqrt(size.width * size.width + size.height * size.height);
    final paint = Paint()
      ..blendMode = BlendMode.plus
      ..strokeCap = StrokeCap.round;
    const colors = [
      Color(0xFF9FD8FF),
      Color(0xFFB38CFF),
      Colors.white,
      Color(0xFF6CA8FF),
    ];
    for (var i = 0; i < 110; i++) {
      final a = (i * 2.399963) % (math.pi * 2);
      final phase = (i * 0.618034) % 1;
      final t = (phase + time * 0.55 * speed * (0.7 + (i % 5) * 0.12)) % 1;
      final d = maxR * math.pow(t, 2.4);
      final len = maxR * 0.04 * speed + d * 0.22;
      final dir = Offset(math.cos(a), math.sin(a));
      paint
        ..color = colors[i % colors.length].withValues(
          alpha: (t * 0.9).clamp(0, 0.75),
        )
        ..strokeWidth = 0.6 + t * 2.4;
      canvas.drawLine(vp + dir * d, vp + dir * (d + len), paint);
    }
  }

  void _paintLanes(
    Canvas canvas,
    Size size,
    Offset vp,
    double shipY,
    double laneW,
    double speed,
  ) {
    final paint = Paint()
      ..strokeWidth = 2
      ..blendMode = BlendMode.plus;
    for (final edge in [-1.5, -0.5, 0.5, 1.5]) {
      // Dashes rush towards the viewer.
      for (var k = 0; k < 9; k++) {
        final z0 = 1 - ((k / 9 + time * 0.9 * speed) % 1);
        final z1 = math.max(0.0, z0 - 0.045);
        final p0 = _project(z0), p1 = _project(z1);
        final a = Offset(
          vp.dx + edge * laneW * p0,
          vp.dy + (shipY - vp.dy) * p0,
        );
        final b = Offset(
          vp.dx + edge * laneW * p1,
          vp.dy + (shipY - vp.dy) * p1,
        );
        paint.color = const Color(
          0xFF8FD8FF,
        ).withValues(alpha: 0.12 + 0.4 * (1 - z0));
        canvas.drawLine(a, b, paint);
      }
    }
  }

  /// Perspective scale for a distance [z] ahead (1 at the ship). Past the
  /// ship (z < 0) objects keep growing as they fly by the camera.
  static double _project(double z) =>
      z >= 0 ? 1 / (1 + z * _perspective) : 1 - z * 6;

  void _paintWarpObject(
    Canvas canvas,
    WarpObject o,
    Offset vp,
    double shipY,
    double laneW,
  ) {
    final p = _project(o.z);
    final pos = Offset(
      vp.dx + (o.lane - 1) * laneW * p,
      vp.dy + (shipY - vp.dy) * p,
    );
    final fadeIn = ((1 - o.z) / 0.12).clamp(0.0, 1.0);
    final size = laneW * 0.36 * p;
    final spin = time * (1.2 + o.seed * 2) + o.seed * 9;

    canvas.save();
    canvas.translate(pos.dx, pos.dy);
    switch (o.kind) {
      case WarpKind.asteroid:
        canvas.drawCircle(
          Offset.zero,
          size * 1.6,
          Paint()
            ..blendMode = BlendMode.plus
            ..shader =
                RadialGradient(
                  colors: [
                    _ember.withValues(alpha: 0.45 * fadeIn),
                    const Color(0x00000000),
                  ],
                ).createShader(
                  Rect.fromCircle(center: Offset.zero, radius: size * 1.6),
                ),
        );
        // The rock tumbles, but its light (from the vortex ahead) stays put.
        final rot = Matrix4.rotationZ(spin).storage;
        final path = _rockPath(size, o.seed).transform(rot);
        canvas.drawPath(
          path,
          Paint()
            ..shader = RadialGradient(
              center: const Alignment(-0.15, -0.55),
              radius: 1.1,
              colors: [
                const Color(0xFFF3D2B4).withValues(alpha: fadeIn),
                const Color(0xFF9A6A52).withValues(alpha: fadeIn),
                const Color(0xFF3A2219).withValues(alpha: fadeIn),
              ],
              stops: const [0.0, 0.5, 1.0],
            ).createShader(Rect.fromCircle(center: Offset.zero, radius: size)),
        );
        final crater = Paint()
          ..color = const Color(0xFF24140F).withValues(alpha: 0.35 * fadeIn);
        for (var k = 0; k < 3; k++) {
          final ca = spin + o.seed * 20 + k * 2.1;
          final cd = size * (0.25 + 0.3 * ((o.seed * (k + 1) * 3.7) % 1));
          canvas.drawCircle(
            Offset(math.cos(ca), math.sin(ca)) * cd,
            size * (0.1 + 0.12 * ((o.seed * (k + 3) * 7.3) % 1)),
            crater,
          );
        }
        canvas.drawPath(
          path,
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = size * 0.07
            ..color = const Color(0xFFFF8A3C).withValues(alpha: 0.55 * fadeIn),
        );
      case WarpKind.debris:
        canvas.drawCircle(
          Offset.zero,
          size * 1.5,
          Paint()
            ..blendMode = BlendMode.plus
            ..shader =
                RadialGradient(
                  colors: [
                    const Color(0xFF9FD8FF).withValues(alpha: 0.35 * fadeIn),
                    const Color(0x00000000),
                  ],
                ).createShader(
                  Rect.fromCircle(center: Offset.zero, radius: size * 1.5),
                ),
        );
        canvas.rotate(spin * 0.8);
        final plate = Path()
          ..moveTo(-size * 1.1, -size * 0.35)
          ..lineTo(size * 0.6, -size * 0.6)
          ..lineTo(size * 1.15, size * 0.05)
          ..lineTo(size * 0.2, size * 0.55)
          ..lineTo(-size * 0.9, size * 0.4)
          ..close();
        canvas.drawPath(
          plate,
          Paint()
            ..shader = LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                const Color(0xFFE9ECF2).withValues(alpha: fadeIn),
                const Color(0xFF7D8494).withValues(alpha: fadeIn),
                const Color(0xFF2B2F3A).withValues(alpha: fadeIn),
              ],
            ).createShader(Rect.fromCircle(center: Offset.zero, radius: size)),
        );
        canvas.drawLine(
          Offset(-size * 0.7, -size * 0.1),
          Offset(size * 0.7, -size * 0.32),
          Paint()
            ..strokeWidth = size * 0.14
            ..color = const Color(0xFFE8892E).withValues(alpha: fadeIn),
        );
        canvas.drawPath(
          plate,
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = size * 0.05
            ..color = Colors.black.withValues(alpha: 0.6 * fadeIn),
        );
      case WarpKind.star:
        final r = size * 0.85 * (1 + 0.12 * math.sin(time * 6 + o.seed * 6));
        canvas.drawCircle(
          Offset.zero,
          r * 2.4,
          Paint()
            ..blendMode = BlendMode.plus
            ..shader =
                RadialGradient(
                  colors: [
                    _gold.withValues(alpha: 0.55 * fadeIn),
                    const Color(0x00000000),
                  ],
                ).createShader(
                  Rect.fromCircle(center: Offset.zero, radius: r * 2.4),
                ),
        );
        canvas.rotate(time * 1.5);
        canvas.drawPath(
          _starPath(r, 5, 0.45),
          Paint()
            ..shader = RadialGradient(
              colors: [
                Colors.white.withValues(alpha: fadeIn),
                _gold.withValues(alpha: fadeIn),
                const Color(0xFFE69A1C).withValues(alpha: fadeIn),
              ],
              stops: const [0.0, 0.45, 1.0],
            ).createShader(Rect.fromCircle(center: Offset.zero, radius: r)),
        );
    }
    canvas.restore();
  }

  void _paintRearShip(
    Canvas canvas,
    WarpRun w,
    Offset vp,
    double shipY,
    double laneW,
  ) {
    final x = vp.dx + (w.shipX - 1) * laneW;
    final img = art.shipRear;
    final width = laneW * 0.62;
    final height = img == null ? width * 1.8 : width * img.height / img.width;
    final bob = math.sin(time * 3.1) * laneW * 0.015;
    final centre = Offset(x, shipY + bob);

    // Engine glow below the nozzles.
    final flicker = 0.85 + 0.15 * math.sin(time * 40);
    final glowAt = centre + Offset(0, height * 0.38);
    canvas.drawCircle(
      glowAt,
      width * 0.6 * flicker,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader = RadialGradient(
          colors: [
            const Color(0xFFBFF0FF).withValues(alpha: 0.85),
            const Color(0xFF3AA8FF).withValues(alpha: 0.3),
            const Color(0x00000000),
          ],
          stops: const [0.0, 0.35, 1.0],
        ).createShader(Rect.fromCircle(center: glowAt, radius: width * 0.6)),
    );

    canvas.save();
    canvas.translate(centre.dx, centre.dy);
    canvas.rotate(w.bank * 0.32);
    if (img != null) {
      canvas.drawImageRect(
        img,
        Rect.fromLTWH(0, 0, img.width.toDouble(), img.height.toDouble()),
        Rect.fromCenter(center: Offset.zero, width: width, height: height),
        Paint()..filterQuality = FilterQuality.high,
      );
    } else {
      canvas.drawPath(
        Path()
          ..moveTo(0, -height / 2)
          ..lineTo(width / 2, height / 2)
          ..lineTo(0, height * 0.3)
          ..lineTo(-width / 2, height / 2)
          ..close(),
        Paint()..color = const Color(0xFFE6E8EE),
      );
    }
    canvas.restore();
  }

  static Rect _coverSrc(ui.Image img, Size dst) {
    final iw = img.width.toDouble(), ih = img.height.toDouble();
    final s = math.max(dst.width / iw, dst.height / ih);
    final w = dst.width / s, h = dst.height / s;
    return Rect.fromLTWH((iw - w) / 2, (ih - h) / 2, w, h);
  }

  // ---------------------------------------------------------------- shapes

  static Path _rockPath(double r, double seed) {
    final rng = math.Random((seed * 100000).toInt());
    const n = 11;
    final path = Path();
    for (var i = 0; i < n; i++) {
      final a = i / n * math.pi * 2;
      final k = 0.78 + rng.nextDouble() * 0.27;
      final p = Offset(math.cos(a) * r * k, math.sin(a) * r * k);
      i == 0 ? path.moveTo(p.dx, p.dy) : path.lineTo(p.dx, p.dy);
    }
    return path..close();
  }

  static Path _starPath(double r, int points, double inner) {
    final path = Path();
    for (var i = 0; i < points * 2; i++) {
      final a = -math.pi / 2 + i * math.pi / points;
      final rr = i.isEven ? r : r * inner;
      final p = Offset(math.cos(a) * rr, math.sin(a) * rr);
      i == 0 ? path.moveTo(p.dx, p.dy) : path.lineTo(p.dx, p.dy);
    }
    return path..close();
  }

  static Offset _rotate(Offset v, double a) => Offset(
    v.dx * math.cos(a) - v.dy * math.sin(a),
    v.dx * math.sin(a) + v.dy * math.cos(a),
  );

  @override
  bool shouldRepaint(covariant GamePainter oldDelegate) => true;
}

class _SkyStar {
  _SkyStar(this.angle, this.dist, this.size, this.layer, this.phase);
  final double angle, dist, size, phase;
  final int layer;
}
