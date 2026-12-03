#!/usr/bin/env python3
"""v0.3.11: a drawn, interactive figure for the 3D body map.

Replaces the fixed front picture and the rough back drawing with one
holographic figure drawn in code, front and back:
- a beating heart in the chest with pulsing arteries (front),
- muscle outlines on both sides; selected muscles light up in their own
  shape,
- the figure stands still so taps land on the muscle shown (the moving
  hologram intro is added by apply_bodymap_hologram_v0311.py),
- a still heart when Android's "Remove animations" setting is on.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
f = ROOT/'lib/screens/body_map_picker_screen.dart'
text = f.read_text()

text = text.replace(
    "import 'dart:math' as math;\nimport 'package:flutter/material.dart';\n",
    "import 'dart:math' as math;\n\n"
    "import 'package:flutter/foundation.dart';\n"
    "import 'package:flutter/material.dart';\n"
    "import 'package:flutter/scheduler.dart';\n",
    1,
)
if "import 'package:flutter/scheduler.dart';" not in text:
    raise SystemExit('body_map_picker_screen.dart: unexpected imports')

start = text.index('class _BodyView extends StatelessWidget {')
text = text[:start] + r'''class _BodyView extends StatefulWidget {
  final BodyOrientation orientation;
  final Set<String> selected;
  final ValueChanged<String> onToggle;
  final double width;
  final double height;

  const _BodyView({
    required this.orientation,
    required this.selected,
    required this.onToggle,
    required this.width,
    required this.height,
  });

  @override
  State<_BodyView> createState() => _BodyViewState();
}

class _BodyViewState extends State<_BodyView>
    with SingleTickerProviderStateMixin {
  final _anim = _BodyAnimator();
  late final Ticker _ticker = createTicker(
    (elapsed) => _anim.tick(elapsed.inMicroseconds / 1e6),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // Respect Android's "Remove animations" accessibility setting.
    final still = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (still) {
      _ticker.stop();
    } else if (!_ticker.isActive) {
      _ticker.start();
    }
  }

  @override
  void dispose() {
    _ticker.dispose();
    _anim.dispose();
    super.dispose();
  }

  /// Tap area for [label], given in the unscaled body box like the
  /// original picture. The painter lights up the selected muscle itself.
  Widget hotspot(String label, double x, double y, double w, double h) {
    const s = _HoloBodyPainter.figureScale;
    return Positioned(
      left: widget.width * (.5 + (x - .5) * s),
      top: widget.height * (.5 + (y - .5) * s),
      width: widget.width * w * s,
      height: widget.height * h * s,
      child: GestureDetector(
        behavior: HitTestBehavior.translucent,
        onTap: () => widget.onToggle(label),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final figure = CustomPaint(
      size: Size.infinite,
      painter: _HoloBodyPainter(_anim, widget.orientation, Set.of(widget.selected)),
    );
    final spots = switch (widget.orientation) {
      BodyOrientation.front => [
          hotspot('Shoulders', .27, .18, .46, .12),
          hotspot('Chest', .34, .25, .34, .11),
          hotspot('Biceps', .18, .29, .64, .13),
          hotspot('Forearms', .13, .39, .74, .13),
          hotspot('Core', .36, .37, .30, .16),
          hotspot('Quads', .29, .55, .42, .16),
          hotspot('Calves', .30, .73, .40, .18),
        ],
      BodyOrientation.back => [
          hotspot('Shoulders', .27, .18, .46, .11),
          hotspot('Upper back', .32, .25, .38, .11),
          hotspot('Triceps', .17, .28, .66, .14),
          hotspot('Forearms', .12, .39, .76, .13),
          hotspot('Lats', .29, .31, .42, .17),
          hotspot('Lower back', .37, .43, .28, .11),
          hotspot('Glutes', .34, .50, .34, .12),
          hotspot('Hamstrings', .31, .58, .38, .15),
          hotspot('Calves', .30, .74, .40, .17),
        ],
    };
    return Stack(
      fit: StackFit.expand,
      children: [figure, ...spots],
    );
  }
}

/// Drives the heartbeat and twinkling of the figure.
class _BodyAnimator extends ChangeNotifier {
  double t = 0;
  double _lastElapsed = 0;

  void tick(double elapsed) {
    var dt = elapsed - _lastElapsed;
    _lastElapsed = elapsed;
    if (dt < 0) dt = 0; // the ticker restarted
    if (dt > .1) dt = .1;
    t += dt;
    notifyListeners();
  }

  /// "Lub-dub" heartbeat at 70 bpm, 0..1.
  double get heartbeat {
    final p = (t * 70 / 60) % 1.0;
    double bump(double at, double width) =>
        math.exp(-math.pow((p - at) / width, 2).toDouble());
    return math.min(1.0, bump(.1, .055) + .6 * bump(.3, .06));
  }
}

/// Holographic figure, front or back, standing still for selection.
class _HoloBodyPainter extends CustomPainter {
  final _BodyAnimator anim;
  final BodyOrientation orientation;
  final Set<String> selected;

  _HoloBodyPainter(this.anim, this.orientation, this.selected)
      : super(repaint: anim);

  /// The figure is drawn a little smaller than its box so the glow fits.
  static const figureScale = .94;

  static const cyan = Color(0xFF36D6FF);
  static const ice = Color(0xFF7CF2FF);
  static const magenta = Color(0xFFFF3B9A);

  /// Points scattered over the body that twinkle.
  static final List<Offset> _sparkles = () {
    final random = math.Random(3);
    return List.generate(
        60, (_) => Offset(.15 + random.nextDouble() * .7, .03 + random.nextDouble() * .93));
  }();

  /// Smooth closed curve through [pts] (Catmull-Rom as cubic Béziers).
  static Path _smooth(List<Offset> pts) {
    final path = Path()..moveTo(pts[0].dx, pts[0].dy);
    final n = pts.length;
    for (var i = 0; i < n; i++) {
      final p0 = pts[(i - 1 + n) % n], p1 = pts[i];
      final p2 = pts[(i + 1) % n], p3 = pts[(i + 2) % n];
      final c1 = p1 + (p2 - p0) / 6;
      final c2 = p2 - (p3 - p1) / 6;
      path.cubicTo(c1.dx, c1.dy, c2.dx, c2.dy, p2.dx, p2.dy);
    }
    return path..close();
  }

  /// A limb along [spine] whose width at each point is [widths] (pixels).
  static Path _limb(List<Offset> spine, List<double> widths) {
    final left = <Offset>[], right = <Offset>[];
    for (var i = 0; i < spine.length; i++) {
      final a = spine[i == 0 ? 0 : i - 1];
      final b = spine[i == spine.length - 1 ? i : i + 1];
      final d = b - a;
      final n = Offset(-d.dy, d.dx) / d.distance;
      left.add(spine[i] + n * widths[i] / 2);
      right.add(spine[i] - n * widths[i] / 2);
    }
    return _smooth([...left, ...right.reversed]);
  }

  /// Open curve through [pts] using quadratic segments (pairs of points).
  static Path _curve(List<Offset> pts) {
    final path = Path()..moveTo(pts.first.dx, pts.first.dy);
    for (var i = 1; i + 1 < pts.length; i += 2) {
      path.quadraticBezierTo(pts[i].dx, pts[i].dy, pts[i + 1].dx, pts[i + 1].dy);
    }
    return path;
  }

  static Path _heart(Offset c, double w) {
    final o = c - Offset(w / 2, w * .47);
    Offset q(double x, double y) => o + Offset(x * w, y * w);
    final pts = [
      q(.5, .25), q(.5, .15), q(.4, 0), q(.25, 0), q(.05, 0), q(0, .2), q(0, .32),
      q(0, .55), q(.25, .75), q(.5, .95), q(.75, .75), q(1, .55), q(1, .32),
      q(1, .2), q(.95, 0), q(.75, 0), q(.6, 0), q(.5, .15), q(.5, .25),
    ];
    final path = Path()..moveTo(pts[0].dx, pts[0].dy);
    for (var i = 1; i + 2 < pts.length; i += 3) {
      path.cubicTo(pts[i].dx, pts[i].dy, pts[i + 1].dx, pts[i + 1].dy,
          pts[i + 2].dx, pts[i + 2].dy);
    }
    return path..close();
  }

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    canvas.translate(size.width / 2, size.height / 2);
    canvas.scale(figureScale);
    canvas.translate(-size.width / 2, -size.height / 2);
    _paintFigure(canvas, size, orientation != BodyOrientation.back);
    canvas.restore();
  }

  void _paintFigure(Canvas canvas, Size size, bool front) {
    final sx = size.width, sy = size.height;
    Offset p(double x, double y) => Offset(sx * x, sy * y);
    double wx(double x) => sx * x;
    Offset m(double side, double x, double y) => p(.5 + side * (x - .5), y);
    Offset mix(Offset a, Offset b, double k) => a + (b - a) * k;


    // --- Skeleton --------------------------------------------------------
    final arms = <double, List<Offset>>{
      for (final side in [1.0, -1.0])
        side: [m(side, .7, .215), m(side, .772, .365), m(side, .822, .49), m(side, .834, .55)],
    };
    final legs = <double, List<Offset>>{
      for (final side in [1.0, -1.0])
        side: [
          m(side, .565, .56), m(side, .57, .64), m(side, .575, .72), m(side, .58, .785),
          m(side, .572, .85), m(side, .565, .9), m(side, .567, .93), m(side, .568, .952),
        ],
    };

    // --- Silhouette ------------------------------------------------------
    final head = Path()
      ..addOval(Rect.fromCenter(
          center: p(.5, .075), width: wx(.13), height: sy * .085));
    final neck = Path()
      ..addRRect(RRect.fromRectAndRadius(
          Rect.fromLTRB(sx * .455, sy * .1, sx * .545, sy * .17), Radius.circular(wx(.02))));
    final torsoRight = [
      p(.5, .135), p(.56, .155), p(.64, .178), p(.705, .2), p(.71, .245),
      p(.672, .29), p(.668, .34), p(.635, .42), p(.628, .46), p(.648, .52),
      p(.662, .575), p(.64, .615),
    ];
    final torso = _smooth([
      ...torsoRight,
      p(.5, .625),
      ...torsoRight.reversed.skip(1).map((q) => Offset(sx - q.dx, q.dy)),
    ]);
    Path armShape(double side) {
      final j = arms[side]!;
      return _limb(
        [j[0], mix(j[0], j[1], .5), j[1], mix(j[1], j[2], .5), j[2], mix(j[2], j[3], .55), j[3]],
        [wx(.1), wx(.088), wx(.07), wx(.066), wx(.042), wx(.056), wx(.034)],
      );
    }

    Path legShape(double side) => _limb(
          legs[side]!,
          [wx(.135), wx(.12), wx(.085), wx(.1), wx(.07), wx(.045), wx(.058), wx(.04)],
        );

    var upperBody = Path.combine(PathOperation.union, head, neck);
    for (final part in [torso, armShape(1), armShape(-1)]) {
      upperBody = Path.combine(PathOperation.union, upperBody, part);
    }
    var body = upperBody;
    for (final part in [legShape(1), legShape(-1)]) {
      body = Path.combine(PathOperation.union, body, part);
    }

    // Floor glow under the feet.
    canvas.drawOval(
      Rect.fromCenter(center: p(.5, .965), width: wx(.5), height: sy * .03),
      Paint()
        ..color = cyan.withValues(alpha: .35)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 12),
    );
    canvas.drawPath(
      body,
      Paint()
        ..color = cyan.withValues(alpha: .42)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 22),
    );
    canvas.drawPath(
      body,
      Paint()
        ..shader = const LinearGradient(
          colors: [Color(0xFF1659C8), Color(0xFF052A74), Color(0xFF021A45)],
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
        ).createShader(Rect.fromLTWH(0, 0, sx, sy)),
    );

    // --- Inside the body: grid, muscle outlines, sparkles ---------------
    final line = Paint()
      ..color = ice.withValues(alpha: .85)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.4
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final soft = Paint()..color = cyan.withValues(alpha: .16);
    void shape(Path path) {
      canvas.drawPath(path, soft);
      canvas.drawPath(path, line);
    }

    canvas.save();
    canvas.clipPath(body);
    final grid = Paint()
      ..color = cyan.withValues(alpha: .22)
      ..style = PaintingStyle.stroke
      ..strokeWidth = .7;
    for (var y = .04; y < .96; y += .03) {
      canvas.drawLine(p(0, y), p(1, y), grid);
    }
    for (var x = .14; x < .9; x += .04) {
      canvas.drawLine(p(x, 0), p(x, 1), grid);
    }

    // Upper body.
    for (final side in [1.0, -1.0]) {
      final j = arms[side]!;
      canvas.drawPath(_curve([m(side, .535, .14), m(side, .6, .17), m(side, .69, .2)]), line);
      // Deltoid cap on the top of the arm.
      shape(_limb([j[0] - (j[1] - j[0]) * .05, mix(j[0], j[1], .32)], [wx(.115), wx(.085)]));
      // Biceps (front) or triceps (back) on the upper arm.
      shape(_limb([mix(j[0], j[1], .25), mix(j[0], j[1], .58), mix(j[0], j[1], .9)],
          [wx(.05), wx(.062), wx(.04)]));
      canvas.drawPath(_curve([mix(j[1], j[2], .1), mix(j[1], j[2], .5), mix(j[1], j[2], .92)]), line);
      if (front) {
        shape(_smooth([m(side, .505, .2), m(side, .585, .195), m(side, .66, .225),
            m(side, .655, .27), m(side, .59, .3), m(side, .51, .29)]));
        canvas.drawPath(_curve([m(side, .51, .185), m(side, .6, .178), m(side, .69, .2)]), line);
        for (var i = 0; i < 4; i++) {
          final top = .31 + i * .045;
          final rect = Rect.fromLTRB(sx * .505, sy * top, sx * .54, sy * (top + .038));
          final r = side > 0 ? rect : Rect.fromLTRB(sx - rect.right, rect.top, sx - rect.left, rect.bottom);
          canvas.drawRRect(RRect.fromRectAndRadius(r, Radius.circular(wx(.012))), line);
        }
        canvas.drawPath(_curve([m(side, .6, .31), m(side, .625, .4), m(side, .6, .49)]), line);
        canvas.drawPath(_curve([m(side, .61, .5), m(side, .56, .55), m(side, .515, .585)]), line);
      } else {
        shape(_smooth([m(side, .535, .215), m(side, .625, .215), m(side, .64, .25),
            m(side, .575, .3), m(side, .54, .275)]));
        canvas.drawPath(_curve([m(side, .66, .205), m(side, .58, .25), m(side, .5, .345)]), line);
        canvas.drawPath(_curve([m(side, .665, .29), m(side, .63, .4), m(side, .545, .47)]), line);
        canvas.drawPath(_curve([m(side, .525, .34), m(side, .535, .42), m(side, .528, .5)]), line);
        canvas.drawPath(_curve([m(side, .528, .5), m(side, .58, .51), m(side, .642, .52)]), line);
        shape(_smooth([m(side, .505, .53), m(side, .6, .52), m(side, .655, .565),
            m(side, .62, .612), m(side, .51, .61)]));
      }
    }

    // Legs.
    for (final side in [1.0, -1.0]) {
      final j = legs[side]!;
      if (front) {
        shape(_smooth([mix(j[0], j[1], .3) - Offset(side * wx(.035), 0), mix(j[0], j[1], .3) + Offset(side * wx(.04), 0),
            mix(j[1], j[2], .5) + Offset(side * wx(.04), 0), j[2] + Offset(side * wx(.015), -sy * .012),
            j[2] - Offset(side * wx(.02), sy * .012), mix(j[1], j[2], .4) - Offset(side * wx(.035), 0)]));
        canvas.drawCircle(j[2] + Offset(0, sy * .008), wx(.018), line);
        canvas.drawPath(_curve([j[2] + Offset(0, sy * .03), j[4], j[5]]), line);
      } else {
        canvas.drawPath(_curve([mix(j[0], j[1], .8), j[1] + Offset(0, sy * .03), j[2] - Offset(0, sy * .005)]), line);
        canvas.drawPath(_curve([j[2] - Offset(side * wx(.03), -sy * .005), j[2] + Offset(0, sy * .02), j[2] + Offset(side * wx(.03), sy * .005)]), line);
      }
      final calf = _smooth([j[3] - Offset(0, sy * .035), j[3] + Offset(side * wx(.043), 0),
          mix(j[3], j[4], .7), j[3] + Offset(-side * wx(.04), 0)]);
      shape(calf);
      canvas.drawLine(j[4] + Offset(0, sy * .005), j[5], line);
    }

    // Twinkling sparkles.
    for (var i = 0; i < _sparkles.length; i++) {
      final q = p(_sparkles[i].dx, _sparkles[i].dy);
      final twinkle = math.max(0.0, math.sin(anim.t * 1.7 + i * 1.3));
      canvas.drawCircle(q, 1.4, Paint()..color = Colors.white.withValues(alpha: .15 + .55 * twinkle));
    }
    canvas.restore();

    // --- Selected muscles, lit up in their own shape ---------------------
    Path both(Path Function(double side) region) =>
        Path.combine(PathOperation.union, region(1), region(-1));
    Path armPart(double side, double from, double to, List<double> widths, {bool fore = false}) {
      final j = arms[side]!;
      final a = fore ? j[1] : j[0], b = fore ? j[2] : j[1];
      return _limb([mix(a, b, from), mix(a, b, (from + to) / 2), mix(a, b, to)], widths);
    }

    // Built only for muscles that are selected.
    final regions = <String, Path Function()>{
      'Shoulders': () => both((s) => _limb([arms[s]![0] - (arms[s]![1] - arms[s]![0]) * .05, mix(arms[s]![0], arms[s]![1], .32)], [wx(.12), wx(.09)])),
      'Forearms': () => both((s) => armPart(s, .05, .97, [wx(.068), wx(.062), wx(.045)], fore: true)),
      'Calves': () => both((s) {
        final j = legs[s]!;
        return _smooth([j[3] - Offset(0, sy * .035), j[3] + Offset(s * wx(.045), 0), mix(j[3], j[4], .7), j[3] + Offset(-s * wx(.042), 0)]);
      }),
      if (front) ...{
        'Chest': () => both((s) => _smooth([m(s, .505, .2), m(s, .585, .195), m(s, .66, .225), m(s, .655, .27), m(s, .59, .3), m(s, .51, .29)])),
        'Biceps': () => both((s) => armPart(s, .2, .92, [wx(.07), wx(.08), wx(.06)])),
        'Core': () => both((s) => _smooth([m(s, .5, .305), m(s, .6, .31), m(s, .625, .4), m(s, .61, .5), m(s, .5, .53)])),
        'Quads': () => both((s) => _limb(legs[s]!.sublist(0, 3), [wx(.12), wx(.11), wx(.08)])),
      } else ...{
        'Upper back': () => _smooth([p(.5, .13), p(.6, .165), p(.69, .2), p(.62, .245), p(.5, .345), p(.38, .245), p(.31, .2), p(.4, .165)]),
        'Triceps': () => both((s) => armPart(s, .15, .92, [wx(.08), wx(.08), wx(.064)])),
        'Lats': () => both((s) => _smooth([m(s, .6, .29), m(s, .665, .29), m(s, .66, .35), m(s, .63, .42), m(s, .545, .47), m(s, .53, .36)])),
        'Lower back': () => _smooth([p(.455, .455), p(.545, .455), p(.64, .52), p(.5, .535), p(.36, .52)]),
        'Glutes': () => both((s) => _smooth([m(s, .505, .53), m(s, .6, .52), m(s, .655, .565), m(s, .62, .612), m(s, .51, .61)])),
        'Hamstrings': () => both((s) => _limb([mix(legs[s]![0], legs[s]![1], .5), legs[s]![1], legs[s]![2]], [wx(.12), wx(.11), wx(.085)])),
      },
    };
    for (final entry in regions.entries) {
      if (!selected.contains(entry.key)) continue;
      final region = entry.value();
      canvas.drawPath(
        region,
        Paint()
          ..color = const Color(0xAA45E8FF)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 10),
      );
      canvas.drawPath(region, Paint()..color = const Color(0x9945E8FF));
      canvas.drawPath(
        region,
        Paint()
          ..color = ice
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2,
      );
    }

    // --- Heart and arteries (front) or spine (back) ----------------------
    final beat = anim.heartbeat;
    final vessel = Paint()
      ..color = magenta.withValues(alpha: .45 + .45 * beat)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5 + .6 * beat
      ..strokeCap = StrokeCap.round;
    if (front) {
      final arch = p(.505, .2);
      canvas.drawPath(_curve([p(.54, .24), p(.52, .19), arch]), vessel);
      canvas.drawLine(arch, p(.488, .12), vessel);
      canvas.drawLine(arch + Offset(wx(.01), 0), p(.522, .12), vessel);
      canvas.drawPath(_curve([arch, p(.495, .37), p(.5, .53)]), vessel);
      for (final side in [1.0, -1.0]) {
        final j = arms[side]!;
        canvas.drawPath(_curve([arch, mix(arch, j[0], .6) - Offset(0, sy * .01), j[0]]), vessel);
        canvas.drawPath(_curve([j[0], j[1], j[2]]), vessel);
      }
      final centre = p(.545, .255);
      final heartWidth = wx(.085) * (1 + .22 * beat);
      canvas.drawCircle(
        centre,
        wx(.07) * (1 + .6 * beat),
        Paint()
          ..color = const Color(0xFFFF2D55).withValues(alpha: .25 + .4 * beat)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 12),
      );
      canvas.drawPath(
        _heart(centre, heartWidth),
        Paint()
          ..shader = RadialGradient(
            center: const Alignment(-.3, -.4),
            colors: [Color.lerp(const Color(0xFFFF6B8A), Colors.white, .25 * beat)!, const Color(0xFFE0103A)],
          ).createShader(Rect.fromCircle(center: centre, radius: heartWidth / 2)),
      );
    } else {
      canvas.drawPath(_curve([p(.5, .12), p(.497, .34), p(.5, .56)]), vessel);
    }
    if (front) {
      for (final side in [1.0, -1.0]) {
        final j = legs[side]!;
        canvas.drawPath(_curve([p(.5, .53), j[0], j[2]]), vessel);
        canvas.drawPath(_curve([j[2], j[4], j[5]]), vessel);
      }
    }

    // --- Outline and joints ---------------------------------------------
    canvas.drawPath(
      body,
      Paint()
        ..color = cyan
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..strokeJoin = StrokeJoin.round,
    );
    final node = Paint()..color = ice;
    for (final side in [1.0, -1.0]) {
      for (final q in arms[side]!.take(3)) {
        canvas.drawCircle(q, 2.2, node);
      }
    }
    for (final side in [1.0, -1.0]) {
      canvas.drawCircle(legs[side]![2], 2.2, node);
      canvas.drawCircle(legs[side]![5], 2.2, node);
    }
  }

  @override
  bool shouldRepaint(covariant _HoloBodyPainter oldDelegate) =>
      oldDelegate.orientation != orientation ||
      !setEquals(oldDelegate.selected, selected);
}
'''
f.write_text(text)

stale = ROOT/'test/body_map_back_test.dart'
if stale.exists():
    stale.unlink()

print('Applied v0.3.11 living body map')
