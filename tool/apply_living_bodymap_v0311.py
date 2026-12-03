#!/usr/bin/env python3
"""v0.3.11: a living, drawn figure for the 3D body map.

Replaces the fixed front picture and the rough back drawing with one
holographic figure drawn in code, front and back:
- a beating heart in the chest with pulsing arteries (front),
- gentle breathing all the time,
- every 7-12 s a move: a wave, a front double-biceps pose, or Arnold's
  twisting back pose (turning round for it from the front),
- muscle outlines on both sides; selected muscles light up in their own
  shape,
- touching the map settles the figure straight away and keeps it still
  for a few seconds, so taps land where expected,
- no motion when Android's "Remove animations" setting is on.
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
    (elapsed) => _anim.tick(elapsed.inMicroseconds / 1e6, widget.orientation),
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
  void didUpdateWidget(covariant _BodyView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.orientation != widget.orientation) _anim.interrupt();
  }

  @override
  void dispose() {
    _ticker.dispose();
    _anim.dispose();
    super.dispose();
  }

  /// Tap area for [label], given in the unscaled body box like the
  /// original picture. [box] draws the rectangular highlight, which the
  /// drawn views replace by lighting up the muscle itself.
  Widget hotspot(String label, double x, double y, double w, double h,
      {bool box = false}) {
    const s = _HoloBodyPainter.figureScale;
    final active = box && widget.selected.contains(label);
    return Positioned(
      left: widget.width * (.5 + (x - .5) * s),
      top: widget.height * (.5 + (y - .5) * s),
      width: widget.width * w * s,
      height: widget.height * h * s,
      child: GestureDetector(
        behavior: HitTestBehavior.translucent,
        onTap: () => widget.onToggle(label),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 150),
          decoration: BoxDecoration(
            color: active ? const Color(0x8845E8FF) : Colors.transparent,
            borderRadius: BorderRadius.circular(18),
            border: active
                ? Border.all(color: const Color(0xFF7CF2FF), width: 2)
                : null,
            boxShadow: active
                ? const [
                    BoxShadow(
                      color: Color(0xAA45E8FF),
                      blurRadius: 20,
                      spreadRadius: 2,
                    ),
                  ]
                : null,
          ),
        ),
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
      BodyOrientation.side => [
          hotspot('Shoulders', .34, .18, .34, .12, box: true),
          hotspot('Triceps', .54, .29, .18, .14, box: true),
          hotspot('Forearms', .58, .39, .19, .13, box: true),
          hotspot('Core', .39, .37, .25, .15, box: true),
          hotspot('Glutes', .42, .51, .24, .12, box: true),
          hotspot('Quads', .39, .56, .20, .16, box: true),
          hotspot('Hamstrings', .50, .56, .18, .16, box: true),
          hotspot('Calves', .43, .74, .19, .17, box: true),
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
    return Listener(
      // Any touch settles the figure so taps land on the muscle shown.
      onPointerDown: (_) => _anim.interrupt(),
      child: Stack(
        fit: StackFit.expand,
        children: [
          if (widget.orientation == BodyOrientation.side)
            Transform.scale(scaleX: .72, child: figure)
          else
            figure,
          ...spots,
        ],
      ),
    );
  }
}

/// Moves the figure performs now and then while the body map is idle.
enum _Move { wave, doubleBiceps, twistingBack }

/// Arm angles are radians from pointing straight down, positive away from
/// the body. Each arm blends from its resting angle by its weight.
class _Pose {
  final double rightWeight, rightUpper, rightFore;
  final double leftWeight, leftUpper, leftFore;
  final double flex, twist, flip;

  const _Pose({
    this.rightWeight = 0,
    this.rightUpper = 0,
    this.rightFore = 0,
    this.leftWeight = 0,
    this.leftUpper = 0,
    this.leftFore = 0,
    this.flex = 0,
    this.twist = 0,
    this.flip = 0,
  });

  static const still = _Pose();

  double weight(double side) => side > 0 ? rightWeight : leftWeight;
  double upper(double side) => side > 0 ? rightUpper : leftUpper;
  double fore(double side) => side > 0 ? rightFore : leftFore;
}

/// Drives the living figure: breathing, heartbeat and the occasional move.
class _BodyAnimator extends ChangeNotifier {
  double t = 0;
  double _lastElapsed = 0;
  double _heartPhase = 0;
  _Move? move;
  double _moveStart = 0;
  double _moveEnd = 0;
  double _nextMoveAt = 5;
  int _cycle = 0;
  bool _turnsAround = false;
  final _random = math.Random(11);

  static const _durations = {
    _Move.wave: 3.6,
    _Move.doubleBiceps: 3.4,
    _Move.twistingBack: 4.8,
  };

  void tick(double elapsed, BodyOrientation view) {
    var dt = elapsed - _lastElapsed;
    _lastElapsed = elapsed;
    if (dt < 0) dt = 0; // the ticker restarted
    if (dt > .1) dt = .1;
    t += dt;
    _heartPhase += dt * (68 + 34 * activity) / 60;
    if (move != null && t >= _moveEnd) {
      move = null;
      _nextMoveAt = t + 7 + _random.nextDouble() * 5;
    }
    if (move == null && t >= _nextMoveAt) {
      final moves = view == BodyOrientation.back
          ? const [_Move.twistingBack, _Move.wave]
          : const [_Move.wave, _Move.doubleBiceps, _Move.twistingBack];
      final next = moves[_cycle % moves.length];
      _cycle++;
      move = next;
      _turnsAround = next == _Move.twistingBack && view != BodyOrientation.back;
      _moveStart = t;
      _moveEnd = t + _durations[next]!;
    }
    notifyListeners();
  }

  /// Someone touched the body map: settle quickly and stay still a while.
  void interrupt() {
    if (move != null) _moveEnd = math.min(_moveEnd, t + .3);
    _nextMoveAt = math.max(_nextMoveAt, t + 8);
  }

  static double _ease(double x) {
    final c = x.clamp(0.0, 1.0);
    return c * c * (3 - 2 * c);
  }

  /// 0..1 strength of the current move, easing in and out.
  double get activity {
    if (move == null) return 0;
    return _ease(math.min((t - _moveStart) / .45, (_moveEnd - t) / .45));
  }

  double get breath => math.sin(t * 2 * math.pi / 4.2);

  /// "Lub-dub" heartbeat, 0..1.
  double get heartbeat {
    final p = _heartPhase % 1.0;
    double bump(double at, double width) =>
        math.exp(-math.pow((p - at) / width, 2).toDouble());
    return math.min(1.0, bump(.1, .055) + .6 * bump(.3, .06));
  }

  _Pose get pose {
    final current = move;
    final a = activity;
    if (current == null) return _Pose.still;
    final local = t - _moveStart;
    switch (current) {
      case _Move.wave:
        return _Pose(
          rightWeight: a,
          rightUpper: 1.25,
          rightFore: 2.75 + .32 * math.sin(local * 2 * math.pi * 1.7),
        );
      case _Move.doubleBiceps:
        return _Pose(
          rightWeight: a,
          rightUpper: 1.45,
          rightFore: 3.4,
          leftWeight: a,
          leftUpper: 1.45,
          leftFore: 3.4,
          flex: a * (.85 + .15 * math.sin(local * 2 * math.pi * 1.2)),
        );
      case _Move.twistingBack:
        final flip = _turnsAround
            ? _ease(local / .7) * _ease((_moveEnd - t) / .7)
            : 0.0;
        return _Pose(
          rightWeight: a,
          rightUpper: 1.45,
          rightFore: 3.4,
          leftWeight: a,
          leftUpper: 1.45,
          leftFore: 3.4,
          flex: a,
          twist: a,
          flip: flip,
        );
    }
  }
}

/// Holographic figure, front or back, posed by [_BodyAnimator].
class _HoloBodyPainter extends CustomPainter {
  final _BodyAnimator anim;
  final BodyOrientation orientation;
  final Set<String> selected;

  _HoloBodyPainter(this.anim, this.orientation, this.selected)
      : super(repaint: anim);

  /// The figure is drawn smaller than its box to leave room for poses.
  static const figureScale = .84;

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

  /// 2D transform: scale and rotate about [pivot], then move by [shift].
  static Float64List _affine(
      Offset pivot, Offset shift, double angle, double scaleX, double scaleY) {
    final cos = math.cos(angle), sin = math.sin(angle);
    final a = cos * scaleX, b = sin * scaleX, c = -sin * scaleY, d = cos * scaleY;
    final tx = pivot.dx + shift.dx - (a * pivot.dx + c * pivot.dy);
    final ty = pivot.dy + shift.dy - (b * pivot.dx + d * pivot.dy);
    return Float64List.fromList(
        [a, b, 0, 0, c, d, 0, 0, 0, 0, 1, 0, tx, ty, 0, 1]);
  }

  @override
  void paint(Canvas canvas, Size size) {
    final pose = anim.pose;
    // Turning round: squash horizontally and swap sides halfway.
    final squash = math.max(.03, math.cos(math.pi * pose.flip).abs());
    final front = (orientation != BodyOrientation.back) != (pose.flip > .5);
    canvas.save();
    canvas.translate(size.width / 2, size.height / 2);
    canvas.scale(figureScale * squash, figureScale);
    canvas.translate(-size.width / 2, -size.height / 2);
    _paintFigure(canvas, size, pose, front);
    canvas.restore();
  }

  void _paintFigure(Canvas canvas, Size size, _Pose pose, bool front) {
    final sx = size.width, sy = size.height;
    Offset p(double x, double y) => Offset(sx * x, sy * y);
    double wx(double x) => sx * x;
    Offset m(double side, double x, double y) => p(.5 + side * (x - .5), y);
    Offset mix(Offset a, Offset b, double k) => a + (b - a) * k;

    final upper = _affine(
      p(.5, .52),
      Offset(sx * .02 * pose.twist, 0),
      -.07 * pose.twist,
      1 + .006 * anim.breath,
      1 + .012 * anim.breath,
    );
    Path up(Path path) => path.transform(upper);

    // --- Skeleton --------------------------------------------------------
    final arms = <double, List<Offset>>{};
    for (final side in [1.0, -1.0]) {
      final s0 = m(side, .7, .215), e0 = m(side, .772, .365);
      final w0 = m(side, .822, .49), h0 = m(side, .834, .55);
      double angleOf(Offset v) => math.atan2(side * v.dx, v.dy);
      Offset dir(double angle) => Offset(side * math.sin(angle), math.cos(angle));
      final k = pose.weight(side);
      final u0 = angleOf(e0 - s0), f0 = angleOf(w0 - e0), g0 = angleOf(h0 - w0);
      final u = u0 + (pose.upper(side) - u0) * k;
      final f = f0 + (pose.fore(side) - f0) * k;
      final g = g0 + (pose.fore(side) + .1 - g0) * k;
      final e = s0 + dir(u) * (e0 - s0).distance;
      final w = e + dir(f) * (w0 - e0).distance;
      final h = w + dir(g) * (h0 - w0).distance;
      arms[side] = [s0, e, w, h];
    }
    final legs = <double, List<Offset>>{};
    for (final side in [1.0, -1.0]) {
      // In the twisting pose one leg bends in, heel up on the toes.
      final bent = side < 0 ? pose.twist : 0.0;
      legs[side] = [
        m(side, .565, .56),
        m(side, .57, .64),
        m(side, .575 - .03 * bent, .72),
        m(side, .58 - .035 * bent, .785),
        m(side, .572 - .03 * bent, .85),
        m(side, .565 - .02 * bent, .9 - .02 * bent),
        m(side, .567 - .02 * bent, .93 - .03 * bent),
        m(side, .568 - .02 * bent, .952 - .025 * bent),
      ];
    }

    // --- Silhouette ------------------------------------------------------
    final head = Path()
      ..addOval(Rect.fromCenter(
          center: p(.5 + .012 * pose.twist, .075), width: wx(.13), height: sy * .085));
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
        [wx(.1), wx(.088 + .018 * pose.flex), wx(.07), wx(.066), wx(.042), wx(.056), wx(.034)],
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
    var body = up(upperBody);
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

    // Upper body, moving with the twist and breathing.
    canvas.save();
    canvas.transform(upper);
    for (final side in [1.0, -1.0]) {
      final j = arms[side]!;
      canvas.drawPath(_curve([m(side, .535, .14), m(side, .6, .17), m(side, .69, .2)]), line);
      // Deltoid cap on the top of the arm.
      shape(_limb([j[0] - (j[1] - j[0]) * .05, mix(j[0], j[1], .32)], [wx(.115), wx(.085)]));
      // Biceps (front) or triceps (back) on the upper arm.
      shape(_limb([mix(j[0], j[1], .25), mix(j[0], j[1], .58), mix(j[0], j[1], .9)],
          [wx(.05), wx(.062 + .02 * pose.flex), wx(.04)]));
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
    canvas.restore();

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
      'Shoulders': () => up(both((s) => _limb([arms[s]![0] - (arms[s]![1] - arms[s]![0]) * .05, mix(arms[s]![0], arms[s]![1], .32)], [wx(.12), wx(.09)]))),
      'Forearms': () => up(both((s) => armPart(s, .05, .97, [wx(.068), wx(.062), wx(.045)], fore: true))),
      'Calves': () => both((s) {
        final j = legs[s]!;
        return _smooth([j[3] - Offset(0, sy * .035), j[3] + Offset(s * wx(.045), 0), mix(j[3], j[4], .7), j[3] + Offset(-s * wx(.042), 0)]);
      }),
      if (front) ...{
        'Chest': () => up(both((s) => _smooth([m(s, .505, .2), m(s, .585, .195), m(s, .66, .225), m(s, .655, .27), m(s, .59, .3), m(s, .51, .29)]))),
        'Biceps': () => up(both((s) => armPart(s, .2, .92, [wx(.07), wx(.08 + .02 * pose.flex), wx(.06)]))),
        'Core': () => up(both((s) => _smooth([m(s, .5, .305), m(s, .6, .31), m(s, .625, .4), m(s, .61, .5), m(s, .5, .53)]))),
        'Quads': () => both((s) => _limb(legs[s]!.sublist(0, 3), [wx(.12), wx(.11), wx(.08)])),
      } else ...{
        'Upper back': () => up(_smooth([p(.5, .13), p(.6, .165), p(.69, .2), p(.62, .245), p(.5, .345), p(.38, .245), p(.31, .2), p(.4, .165)])),
        'Triceps': () => up(both((s) => armPart(s, .15, .92, [wx(.08), wx(.08 + .02 * pose.flex), wx(.064)]))),
        'Lats': () => up(both((s) => _smooth([m(s, .6, .29), m(s, .665, .29), m(s, .66, .35), m(s, .63, .42), m(s, .545, .47), m(s, .53, .36)]))),
        'Lower back': () => up(_smooth([p(.455, .455), p(.545, .455), p(.64, .52), p(.5, .535), p(.36, .52)])),
        'Glutes': () => up(both((s) => _smooth([m(s, .505, .53), m(s, .6, .52), m(s, .655, .565), m(s, .62, .612), m(s, .51, .61)]))),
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
    canvas.save();
    canvas.transform(upper);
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
    canvas.restore();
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
    canvas.save();
    canvas.transform(upper);
    for (final side in [1.0, -1.0]) {
      for (final q in arms[side]!.take(3)) {
        canvas.drawCircle(q, 2.2, node);
      }
    }
    canvas.restore();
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

(ROOT/'test/body_map_test.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/screens/body_map_picker_screen.dart';

Future<void> _open(WidgetTester tester, {bool still = false}) async {
  tester.view.physicalSize = const Size(1080, 2340);
  tester.view.devicePixelRatio = 2.6;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(MaterialApp(
    home: MediaQuery(
      data: MediaQueryData(disableAnimations: still, size: const Size(415, 900)),
      child: const BodyMapPickerScreen(),
    ),
  ));
  await tester.pump(const Duration(milliseconds: 100));
}

Future<void> _turn(WidgetTester tester) async {
  await tester.drag(find.byType(AspectRatio), const Offset(-220, 0));
  await tester.pump(const Duration(milliseconds: 500));
}

void main() {
  testWidgets('figure keeps moving through every pose without errors',
      (tester) async {
    await _open(tester);
    // Front: wave, double biceps and the twisting back pose (~45 s).
    for (var i = 0; i < 450; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    await _turn(tester);
    await _turn(tester);
    expect(find.text('BACK'), findsOneWidget);
    for (var i = 0; i < 300; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(tester.takeException(), isNull);
  });

  testWidgets('tapping muscles selects them on the front and back',
      (tester) async {
    await _open(tester);
    final box = tester.getRect(find.byType(AspectRatio));
    Offset at(double x, double y) =>
        Offset(box.left + box.width * (.5 + (x - .5) * .84), box.top + box.height * (.5 + (y - .5) * .84));

    await tester.tapAt(at(.5, .27)); // chest
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Save 1 selected'), findsOneWidget);

    await _turn(tester);
    await _turn(tester);
    await tester.tapAt(at(.5, .56)); // glutes
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Save 2 selected'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('stays still when animations are turned off', (tester) async {
    await _open(tester, still: true);
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });
}
''')

stale = ROOT/'test/body_map_back_test.dart'
if stale.exists():
    stale.unlink()

print('Applied v0.3.11 living body map')
