import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'world.dart';

class GamePainter extends CustomPainter {
  GamePainter({
    required this.world,
    required double Function() clock,
    required this.backgroundStars,
    required Listenable repaint,
  })  : _clock = clock,
        super(repaint: repaint);

  final GameWorld world;
  final double Function() _clock;
  double get time => _clock();
  final List<Offset> backgroundStars;

  static const _bgTop = Color(0xFF0B1030);
  static const _bgBottom = Color(0xFF1B0E33);
  static const _ring = Color(0x33FFFFFF);
  static const _player = Color(0xFF6CF2FF);
  static const _meteor = Color(0xFFFF6B4A);
  static const _gold = Color(0xFFFFD45C);

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [_bgTop, _bgBottom],
        ).createShader(rect),
    );

    _paintBackgroundStars(canvas, size);

    // World units -> pixels: outer ring fills ~40% of the shorter side.
    final scale =
        math.min(size.width, size.height) * 0.4 / GameWorld.outerRadius;
    final center = Offset(size.width / 2, size.height / 2);

    canvas.save();
    if (world.shake > 0) {
      final s = world.shake * world.shake * 10;
      canvas.translate(
        math.sin(time * 90) * s,
        math.cos(time * 77) * s,
      );
    }
    canvas.translate(center.dx, center.dy);

    _paintPlanet(canvas, scale);
    _paintRings(canvas, scale);
    _paintObjects(canvas, scale);
    if (world.phase != GamePhase.over) _paintPlayer(canvas, scale);
    _paintSparks(canvas, scale);

    canvas.restore();
  }

  void _paintBackgroundStars(Canvas canvas, Size size) {
    final paint = Paint();
    for (var i = 0; i < backgroundStars.length; i++) {
      final p = backgroundStars[i];
      final twinkle = 0.35 + 0.35 * math.sin(time * 1.7 + i * 2.39);
      paint.color = Colors.white.withValues(alpha: twinkle);
      canvas.drawCircle(
        Offset(p.dx * size.width, p.dy * size.height),
        i % 7 == 0 ? 1.6 : 1.0,
        paint,
      );
    }
  }

  void _paintPlanet(Canvas canvas, double scale) {
    final r = GameWorld.innerRadius * scale * 0.55;
    canvas.drawCircle(
      Offset.zero,
      r * 1.35,
      Paint()
        ..color = const Color(0x307A5CFF)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 18),
    );
    canvas.drawCircle(
      Offset.zero,
      r,
      Paint()
        ..shader = const RadialGradient(
          center: Alignment(-0.35, -0.4),
          colors: [Color(0xFF9C8CFF), Color(0xFF3B2A8C)],
        ).createShader(Rect.fromCircle(center: Offset.zero, radius: r)),
    );
  }

  void _paintRings(Canvas canvas, double scale) {
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..color = _ring;
    canvas.drawCircle(Offset.zero, GameWorld.innerRadius * scale, paint);
    canvas.drawCircle(Offset.zero, GameWorld.outerRadius * scale, paint);
  }

  void _paintObjects(Canvas canvas, double scale) {
    for (final o in world.objects) {
      final r = GameWorld.ringRadius(o.ring) * scale;
      final pos = Offset(math.cos(o.angle) * r, math.sin(o.angle) * r);
      final a = o.appear;
      if (o.kind == ObjectKind.meteor) {
        final size = GameWorld.meteorSize * scale * (0.4 + 0.6 * a);
        canvas.drawCircle(
          pos,
          size * 1.6,
          Paint()
            ..color = _meteor.withValues(alpha: 0.25 * a)
            ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8),
        );
        canvas.save();
        canvas.translate(pos.dx, pos.dy);
        canvas.rotate(time * 2 + o.angle * 3);
        canvas.drawPath(
          _rockPath(size),
          Paint()..color = _meteor.withValues(alpha: a),
        );
        canvas.restore();
      } else {
        final size = GameWorld.starSize * scale * (0.4 + 0.6 * a);
        final pulse = 1 + 0.12 * math.sin(time * 6 + o.angle);
        canvas.drawCircle(
          pos,
          size * 1.8,
          Paint()
            ..color = _gold.withValues(alpha: 0.3 * a)
            ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 10),
        );
        canvas.save();
        canvas.translate(pos.dx, pos.dy);
        canvas.rotate(time * 1.5);
        canvas.drawPath(
          _starPath(size * pulse),
          Paint()..color = _gold.withValues(alpha: a),
        );
        canvas.restore();
      }
    }
  }

  void _paintPlayer(Canvas canvas, double scale) {
    final trail = world.trail;
    for (var i = trail.length - 1; i >= 1; i--) {
      final t = trail[i];
      final f = 1 - i / trail.length;
      final pos = Offset(
        math.cos(t.angle) * t.ring * scale,
        math.sin(t.angle) * t.ring * scale,
      );
      canvas.drawCircle(
        pos,
        GameWorld.playerSize * scale * (0.3 + 0.6 * f),
        Paint()..color = _player.withValues(alpha: 0.35 * f),
      );
    }

    final pos = Offset(world.playerX * scale, world.playerY * scale);
    final size = GameWorld.playerSize * scale;
    canvas.drawCircle(
      pos,
      size * 2,
      Paint()
        ..color = _player.withValues(alpha: 0.35)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 12),
    );
    canvas.drawCircle(pos, size, Paint()..color = _player);
    canvas.drawCircle(
      pos,
      size * 0.45,
      Paint()..color = Colors.white,
    );
  }

  void _paintSparks(Canvas canvas, double scale) {
    final paint = Paint();
    for (final s in world.sparks) {
      final a = s.life.clamp(0.0, 1.0);
      paint.color = (s.isGold ? _gold : _meteor).withValues(alpha: a);
      canvas.drawCircle(
        Offset(s.x * scale, s.y * scale),
        scale * 0.025 * (0.5 + a),
        paint,
      );
    }
  }

  static Path _rockPath(double r) {
    const bumps = [1.0, 0.8, 0.95, 0.75, 1.0, 0.85, 0.9];
    final path = Path();
    for (var i = 0; i < bumps.length; i++) {
      final a = i / bumps.length * math.pi * 2;
      final p = Offset(math.cos(a) * r * bumps[i], math.sin(a) * r * bumps[i]);
      i == 0 ? path.moveTo(p.dx, p.dy) : path.lineTo(p.dx, p.dy);
    }
    return path..close();
  }

  static Path _starPath(double r) {
    final path = Path();
    for (var i = 0; i < 10; i++) {
      final a = -math.pi / 2 + i * math.pi / 5;
      final rr = i.isEven ? r : r * 0.45;
      final p = Offset(math.cos(a) * rr, math.sin(a) * rr);
      i == 0 ? path.moveTo(p.dx, p.dy) : path.lineTo(p.dx, p.dy);
    }
    return path..close();
  }

  @override
  bool shouldRepaint(covariant GamePainter oldDelegate) => true;
}
