import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import 'world.dart';

/// Decoded image assets. Any may be null while loading; the painter falls
/// back to vector drawing so the game never shows a blank frame.
class GameArt {
  ui.Image? background;
  ui.Image? neutronStar;
  ui.Image? ship;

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
    final centre = Offset(size.width / 2, size.height * 0.54);
    final scale =
        math.min(size.width, size.height) * 0.44 / (world.viewRadius + 0.2);

    _paintBackground(canvas, size, centre);
    _paintSky(canvas, size, centre);

    canvas.save();
    if (world.shake > 0) {
      final s = world.shake * world.shake * 14;
      canvas.translate(math.sin(time * 90) * s, math.cos(time * 77) * s);
    }
    canvas.translate(centre.dx, centre.dy);

    _paintNeutronStar(canvas, scale);
    _paintRings(canvas, scale);
    _paintWaves(canvas, scale);
    _paintObjects(canvas, scale);
    _paintSparks(canvas, scale);
    if (world.phase != GamePhase.over) _paintShip(canvas, scale);

    canvas.restore();

    if (world.flash > 0) {
      canvas.drawRect(
        Offset.zero & size,
        Paint()..color = Colors.white.withValues(alpha: world.flash * 0.35),
      );
    }
  }

  // ---------------------------------------------------------------- backdrop

  void _paintBackground(Canvas canvas, Size size, Offset centre) {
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
      // Cover the screen with the nebula, its star anchored on the orbit centre.
      final c = GameArt.backgroundStarCentre;
      final w = bg.width.toDouble(), h = bg.height.toDouble();
      var s = [
        centre.dx / c.dx,
        (size.width - centre.dx) / (w - c.dx),
        centre.dy / c.dy,
        (size.height - centre.dy) / (h - c.dy),
      ].reduce(math.max);
      s *= 1.06 + 0.03 * math.sin(time * 0.07); // slow breathing zoom
      final dst = Rect.fromLTWH(
        centre.dx - c.dx * s,
        centre.dy - c.dy * s,
        w * s,
        h * s,
      );
      canvas.drawImageRect(
        bg,
        Rect.fromLTWH(0, 0, w, h),
        dst,
        Paint()..filterQuality = FilterQuality.high,
      );
    }

    // Darken the backdrop behind the orbits so meteors and stars stand out.
    final playR = math.min(size.width, size.height) * 0.62;
    canvas.drawCircle(
      centre,
      playR,
      Paint()
        ..shader = RadialGradient(
          colors: const [
            Color(0x99050714),
            Color(0x66050714),
            Color(0x00050714),
          ],
          stops: const [0.0, 0.6, 1.0],
        ).createShader(Rect.fromCircle(center: centre, radius: playR)),
    );

    // Vignette so the play area reads clearly.
    canvas.drawRect(
      rect,
      Paint()
        ..shader = RadialGradient(
          center: Alignment(0, (centre.dy / size.height) * 2 - 1),
          radius: 0.95,
          colors: const [
            Color(0x00000000),
            Color(0x22000000),
            Color(0xCC03040C),
          ],
          stops: const [0.0, 0.55, 1.0],
        ).createShader(rect),
    );
  }

  void _paintSky(Canvas canvas, Size size, Offset centre) {
    final maxR =
        math.sqrt(size.width * size.width + size.height * size.height) / 2;
    final paint = Paint();
    for (final s in _sky) {
      // Three depth layers turn slowly with the system for parallax.
      final a = s.angle + time * (0.006 + s.layer * 0.006);
      final p =
          centre + Offset(math.cos(a), math.sin(a)) * (s.dist * maxR * 1.1);
      if (p.dx < -4 ||
          p.dy < -4 ||
          p.dx > size.width + 4 ||
          p.dy > size.height + 4) {
        continue;
      }
      final tw = 0.45 + 0.45 * math.sin(time * (1.2 + s.layer) + s.phase);
      paint.color = Colors.white.withValues(alpha: tw * (0.4 + s.layer * 0.25));
      canvas.drawCircle(p, s.size * (0.7 + s.layer * 0.3), paint);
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

  void _paintRings(Canvas canvas, double scale) {
    for (var i = 0; i < world.ringCount; i++) {
      final isNew = i == world.ringCount - 1 && world.newRingReveal < 1;
      final reveal = isNew
          ? Curves.easeOutBack.transform(world.newRingReveal)
          : 1.0;
      final r =
          GameWorld.ringRadius(i) * scale * (isNew ? 0.85 + 0.15 * reveal : 1);
      final current = i == world.targetRing && world.phase != GamePhase.over;
      final alpha = (current ? 0.7 : 0.34) * reveal.clamp(0.0, 1.0);
      canvas.drawCircle(
        Offset.zero,
        r,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 6
          ..color = (current ? _cyan : const Color(0xFF9FB4FF)).withValues(
            alpha: alpha * 0.35,
          )
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4),
      );
      canvas.drawCircle(
        Offset.zero,
        r,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.8
          ..color = (current ? _cyan : Colors.white).withValues(alpha: alpha),
      );
    }
  }

  // ---------------------------------------------------------------- objects

  void _paintObjects(Canvas canvas, double scale) {
    for (final o in world.objects) {
      final r = GameWorld.ringRadius(o.ring) * scale;
      final pos = Offset(math.cos(o.angle) * r, math.sin(o.angle) * r);
      final a = Curves.easeOut.transform(o.appear);
      switch (o.kind) {
        case ObjectKind.meteor:
          _paintMeteor(
            canvas,
            pos,
            GameWorld.meteorSize * 1.45 * scale * (0.5 + 0.5 * a),
            a,
            o,
          );
        case ObjectKind.star:
          _paintGoldStar(
            canvas,
            pos,
            GameWorld.starSize * 1.45 * scale * (0.4 + 0.6 * a),
            a,
            o,
          );
        case ObjectKind.nova:
          _paintNova(
            canvas,
            pos,
            GameWorld.novaSize * 1.3 * scale * (0.4 + 0.6 * a),
            a,
            o,
          );
      }
    }
  }

  void _paintMeteor(
    Canvas canvas,
    Offset pos,
    double size,
    double a,
    OrbitObject o,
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

    // Light comes from the neutron star at the origin.
    final toStar = -pos / math.max(1, pos.distance);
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

  void _paintShip(Canvas canvas, double scale) {
    final pos = Offset(world.playerX * scale, world.playerY * scale);
    final heading = world.playerHeading;
    const length = 0.52; // world units, nose to tail

    // Engine glow behind the ship.
    final back =
        pos -
        Offset(math.cos(heading), math.sin(heading)) * (length * 0.5 * scale);
    final flicker = 0.85 + 0.15 * math.sin(time * 40);
    canvas.drawCircle(
      back,
      0.13 * scale * flicker,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader = RadialGradient(
          colors: [
            const Color(0xFFBFF0FF).withValues(alpha: 0.9),
            const Color(0xFF3AA8FF).withValues(alpha: 0.35),
            const Color(0x00000000),
          ],
          stops: const [0.0, 0.35, 1.0],
        ).createShader(Rect.fromCircle(center: back, radius: 0.13 * scale)),
    );

    canvas.drawCircle(
      pos,
      length * 0.55 * scale,
      Paint()
        ..shader =
            RadialGradient(
              colors: const [Color(0x8803040C), Color(0x0003040C)],
            ).createShader(
              Rect.fromCircle(center: pos, radius: length * 0.55 * scale),
            ),
    );
    canvas.drawCircle(
      pos,
      length * 0.42 * scale,
      Paint()
        ..blendMode = BlendMode.plus
        ..shader =
            RadialGradient(
              colors: [_cyan.withValues(alpha: 0.22), const Color(0x00000000)],
            ).createShader(
              Rect.fromCircle(center: pos, radius: length * 0.42 * scale),
            ),
    );

    canvas.save();
    canvas.translate(pos.dx, pos.dy);
    canvas.rotate(heading);
    final img = art.ship;
    if (img != null) {
      final w = length * scale;
      final h = w * img.height / img.width;
      canvas.drawImageRect(
        img,
        Rect.fromLTWH(0, 0, img.width.toDouble(), img.height.toDouble()),
        Rect.fromCenter(center: Offset.zero, width: w, height: h),
        Paint()..filterQuality = FilterQuality.high,
      );
    } else {
      final s = length * scale / 2;
      canvas.drawPath(
        Path()
          ..moveTo(s, 0)
          ..lineTo(-s * 0.8, -s * 0.5)
          ..lineTo(-s * 0.5, 0)
          ..lineTo(-s * 0.8, s * 0.5)
          ..close(),
        Paint()..color = const Color(0xFFE6E8EE),
      );
    }
    canvas.restore();
  }

  // ---------------------------------------------------------------- effects

  void _paintSparks(Canvas canvas, double scale) {
    final paint = Paint()..blendMode = BlendMode.plus;
    for (final s in world.sparks) {
      final a = s.life.clamp(0.0, 1.0);
      paint.color = Color(s.color).withValues(alpha: a);
      canvas.drawCircle(
        Offset(s.x * scale, s.y * scale),
        scale * s.size * (0.4 + a),
        paint,
      );
    }
  }

  void _paintWaves(Canvas canvas, double scale) {
    for (final w in world.waves) {
      final c = Offset(w.x * scale, w.y * scale);
      final r = w.radius * scale;
      final fade = (1 - w.progress).clamp(0.0, 1.0);
      canvas.drawCircle(
        c,
        r,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 14 * fade + 2
          ..blendMode = BlendMode.plus
          ..color = Color(w.color).withValues(alpha: 0.25 * fade)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8),
      );
      canvas.drawCircle(
        c,
        r,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.5
          ..color = Color(w.color).withValues(alpha: 0.85 * fade),
      );
    }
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
