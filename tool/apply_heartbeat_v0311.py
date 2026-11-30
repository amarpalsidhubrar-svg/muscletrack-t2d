#!/usr/bin/env python3
"""v0.3.11: beating heart in the Home greeting card.

Replaces the stick-figure avatar with an animated heart that keeps the
same three moods:
- happy (workout logged / streak alive): strong lively beat, pulse rings
- recovery (rest day): slow calm beat with breathing waves
- worried (missed day): faint weak beat and a floating "?"

The widget keeps its TreadmillAvatar name and API, so Home is unchanged.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

(ROOT/'lib/widgets/treadmill_avatar.dart').write_text(r'''import 'dart:math' as math;
import 'package:flutter/material.dart';

import '../streaks.dart';

/// Animated beating heart for the Home greeting card. Kept under the
/// historical class name so the Home screen needs no API change.
class TreadmillAvatar extends StatefulWidget {
  final double width;
  final double height;
  final TrainingAvatarMood mood;

  const TreadmillAvatar({
    super.key,
    this.width = 168,
    this.height = 180,
    this.mood = TrainingAvatarMood.happy,
  });

  @override
  State<TreadmillAvatar> createState() => _TreadmillAvatarState();
}

class _TreadmillAvatarState extends State<TreadmillAvatar>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2400),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(
      child: SizedBox(
        width: widget.width,
        height: widget.height,
        child: AnimatedBuilder(
          animation: _controller,
          builder: (_, __) => CustomPaint(
            painter: _HeartbeatPainter(
              _controller.value,
              widget.mood,
              Theme.of(context).brightness == Brightness.dark,
            ),
          ),
        ),
      ),
    );
  }
}

class _HeartbeatPainter extends CustomPainter {
  final double t;
  final TrainingAvatarMood mood;
  final bool night;

  _HeartbeatPainter(this.t, this.mood, this.night);

  static const _amber = Color(0xFFE59A2F);

  /// Beats per 2.4 s loop: 3 = 75 bpm, 2 = 50 bpm.
  int get _beats => mood == TrainingAvatarMood.happy ? 3 : 2;

  /// How much the heart swells on each beat.
  double get _strength => switch (mood) {
    TrainingAvatarMood.happy => .16,
    TrainingAvatarMood.recovery => .08,
    TrainingAvatarMood.worried => .045,
  };

  Color get _heart => switch (mood) {
    TrainingAvatarMood.happy =>
      night ? const Color(0xFFFF5C6C) : const Color(0xFFE5484D),
    TrainingAvatarMood.recovery =>
      night ? const Color(0xFFF08A9A) : const Color(0xFFE0707F),
    TrainingAvatarMood.worried =>
      night ? const Color(0xFF9C8A93) : const Color(0xFFB59AA3),
  };

  Color get _haloTint => switch (mood) {
    TrainingAvatarMood.happy =>
      night ? const Color(0xFF4D9BF0) : const Color(0xFF0B8C5E),
    TrainingAvatarMood.recovery => const Color(0xFF397ACB),
    TrainingAvatarMood.worried => _amber,
  };

  /// "Lub-dub": a strong beat followed by a softer one, 0..1.
  static double _lubDub(double p) {
    double bump(double at, double width) =>
        math.exp(-math.pow((p - at) / width, 2).toDouble());
    return math.min(1.0, bump(.10, .055) + .6 * bump(.30, .06));
  }

  /// Heart shape of width [w] centred on [c].
  static Path _heartPath(Offset c, double w) {
    final o = c - Offset(w / 2, w * .47);
    Offset q(double x, double y) => o + Offset(x * w, y * w);
    final a = q(.5, .25), b1 = q(.5, .15), b2 = q(.4, 0), b3 = q(.25, 0);
    final c1 = q(.05, 0), c2 = q(0, .2), c3 = q(0, .32);
    final d1 = q(0, .55), d2 = q(.25, .75), d3 = q(.5, .95);
    final e1 = q(.75, .75), e2 = q(1, .55), e3 = q(1, .32);
    final f1 = q(1, .2), f2 = q(.95, 0), f3 = q(.75, 0);
    final g1 = q(.6, 0), g2 = q(.5, .15);
    return Path()
      ..moveTo(a.dx, a.dy)
      ..cubicTo(b1.dx, b1.dy, b2.dx, b2.dy, b3.dx, b3.dy)
      ..cubicTo(c1.dx, c1.dy, c2.dx, c2.dy, c3.dx, c3.dy)
      ..cubicTo(d1.dx, d1.dy, d2.dx, d2.dy, d3.dx, d3.dy)
      ..cubicTo(e1.dx, e1.dy, e2.dx, e2.dy, e3.dx, e3.dy)
      ..cubicTo(f1.dx, f1.dy, f2.dx, f2.dy, f3.dx, f3.dy)
      ..cubicTo(g1.dx, g1.dy, g2.dx, g2.dy, a.dx, a.dy)
      ..close();
  }

  @override
  void paint(Canvas canvas, Size size) {
    final s = math.min(size.width, size.height);
    final c = Offset(size.width * .52, size.height * .54);
    final beatPhase = (t * _beats) % 1.0;
    final pulse = _lubDub(beatPhase);

    // Halo, as before.
    canvas.drawCircle(c, s * .39, Paint()..color = _haloTint.withValues(alpha: .10));
    canvas.drawCircle(
      c,
      s * .31,
      Paint()
        ..color = (night ? const Color(0xFF1C2638) : Colors.white)
            .withValues(alpha: .82),
    );

    switch (mood) {
      case TrainingAvatarMood.happy:
        _pulseRings(canvas, c, s, beatPhase);
        _sparkles(canvas, c, s, pulse);
      case TrainingAvatarMood.recovery:
        _breathingWaves(canvas, c, s);
      case TrainingAvatarMood.worried:
        _question(canvas, c, s);
    }

    _ecgLine(canvas, c, s);

    // The heart itself.
    final width = s * .34 * (1 + _strength * pulse);
    final heartCentre = c - Offset(0, s * .05);
    final heart = _heartPath(heartCentre, width);
    canvas.drawShadow(heart, _heart.withValues(alpha: .6), 4 + 4 * pulse, false);
    canvas.drawPath(
      heart,
      Paint()
        ..shader = RadialGradient(
          center: const Alignment(-.3, -.4),
          radius: .9,
          colors: [Color.lerp(_heart, Colors.white, .25)!, _heart],
        ).createShader(Rect.fromCircle(center: heartCentre, radius: width / 2)),
    );
    // Glossy highlight.
    canvas.drawOval(
      Rect.fromCenter(
        center: heartCentre + Offset(-width * .22, -width * .2),
        width: width * .2,
        height: width * .12,
      ),
      Paint()..color = Colors.white.withValues(alpha: .45),
    );
  }

  /// Rings that ripple out from the heart on each beat.
  void _pulseRings(Canvas canvas, Offset c, double s, double beatPhase) {
    for (final offset in [0.0, .5]) {
      final q = (beatPhase + offset) % 1.0;
      canvas.drawCircle(
        c - Offset(0, s * .05),
        s * (.17 + .14 * q),
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2
          ..color = _heart.withValues(alpha: (1 - q) * .35),
      );
    }
  }

  void _sparkles(Canvas canvas, Offset c, double s, double pulse) {
    for (final item in <(double, double, Color)>[
      (-.24, -.19, const Color(0xFFF2B700)),
      (.24, -.16, const Color(0xFF31B77B)),
      (-.22, .02, const Color(0xFF62A6F3)),
      (.23, .04, const Color(0xFFF06C6C)),
    ]) {
      canvas.drawCircle(
        c + Offset(s * item.$1, s * item.$2),
        s * (.013 + .005 * pulse),
        Paint()..color = item.$3,
      );
    }
  }

  void _breathingWaves(Canvas canvas, Offset c, double s) {
    final breath = (math.sin(t * math.pi * 2) + 1) / 2;
    for (var i = 0; i < 3; i++) {
      canvas.drawArc(
        Rect.fromCircle(center: c, radius: s * (.22 + i * .035 + breath * .01)),
        math.pi * 1.05,
        math.pi * .9,
        false,
        Paint()
          ..color = _haloTint.withValues(alpha: .20 - i * .05)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2,
      );
    }
  }

  void _question(Canvas canvas, Offset c, double s) {
    final q = TextPainter(
      text: const TextSpan(
        text: '?',
        style: TextStyle(
          color: _amber,
          fontFamily: 'Roboto',
          fontSize: 30,
          fontWeight: FontWeight.w900,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    q.paint(canvas, c + Offset(s * .17, -s * .27 + math.sin(t * math.pi * 2) * 2));
  }

  /// Heart-monitor trace under the heart with a dot travelling along it.
  void _ecgLine(Canvas canvas, Offset c, double s) {
    final spike = switch (mood) {
      TrainingAvatarMood.happy => 1.0,
      TrainingAvatarMood.recovery => .6,
      TrainingAvatarMood.worried => .25,
    };
    final y = c.dy + s * .22;
    final left = c.dx - s * .2;
    final w = s * .4;
    final points = <Offset>[
      Offset(left, y),
      Offset(left + w * .32, y),
      Offset(left + w * .38, y - s * .03 * spike),
      Offset(left + w * .44, y + s * .05 * spike),
      Offset(left + w * .5, y - s * .055 * spike),
      Offset(left + w * .56, y + s * .02 * spike),
      Offset(left + w * .62, y),
      Offset(left + w, y),
    ];
    final line = Path()..addPolygon(points, false);
    canvas.drawPath(
      line,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.6
        ..strokeJoin = StrokeJoin.round
        ..color = _heart.withValues(alpha: .45),
    );
    final metric = line.computeMetrics().first;
    final dot = metric.getTangentForOffset(metric.length * t)?.position;
    if (dot != null) {
      canvas.drawCircle(dot, s * .012, Paint()..color = _heart);
    }
  }

  @override
  bool shouldRepaint(covariant _HeartbeatPainter oldDelegate) =>
      oldDelegate.t != t || oldDelegate.mood != mood || oldDelegate.night != night;
}
''')

(ROOT/'test/heartbeat_avatar_test.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/streaks.dart';
import 'package:muscletrack_t2d/widgets/treadmill_avatar.dart';

void main() {
  for (final dark in [false, true]) {
    for (final mood in TrainingAvatarMood.values) {
      testWidgets('heart animates: ${mood.name}, ${dark ? 'night' : 'day'}',
          (tester) async {
        await tester.pumpWidget(MaterialApp(
          theme: ThemeData(brightness: dark ? Brightness.dark : Brightness.light),
          home: Scaffold(body: Center(child: TreadmillAvatar(mood: mood))),
        ));
        for (var frame = 0; frame < 30; frame++) {
          await tester.pump(const Duration(milliseconds: 100));
        }
        expect(tester.takeException(), isNull);
      });
    }
  }
}
''')

pub = ROOT/'pubspec.yaml'
p = pub.read_text()
p = re.sub(r'^version:\s*.*$', 'version: 0.3.11+41', p, flags=re.M)
pub.write_text(p)

print('Applied v0.3.11 beating heart')
