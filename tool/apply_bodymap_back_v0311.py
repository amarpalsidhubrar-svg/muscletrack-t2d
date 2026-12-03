#!/usr/bin/env python3
"""v0.3.11: complete back view for the 3D body map.

The back view was a rough blob (mitten arms, no hands, no muscles). This
redraws it in the same holographic style as the front: a full figure with
head, neck, shoulders, arms and hands, legs and heels, and outlines for
the back muscles (traps, deltoids, shoulder blades, lats, lower back,
glutes, triceps, hamstrings, calves) along a glowing spine. Selected
muscles light up in their own shape on the back view instead of being
covered by the rectangular highlight the front image uses.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
f = ROOT/'lib/screens/body_map_picker_screen.dart'
text = f.read_text()


def patch(old, new):
    global text
    if text.count(old) != 1:
        raise SystemExit(f'body_map_picker_screen.dart: expected one match for {old!r}')
    text = text.replace(old, new)


# Hotspots on the back view stay tappable but draw no box: the painter
# highlights the muscle itself.
patch('''    double h,
  ) {
    final active = selected.contains(label);''', '''    double h, {
    bool box = true,
  }) {
    final active = box && selected.contains(label);''')
patch('''              painter: const _PosteriorTwinPainter(),
            ),
            hotspot('Shoulders', .27, .18, .46, .11),
            hotspot('Upper back', .32, .25, .38, .11),
            hotspot('Triceps', .17, .28, .66, .14),
            hotspot('Forearms', .12, .39, .76, .13),
            hotspot('Lats', .29, .31, .42, .17),
            hotspot('Lower back', .37, .43, .28, .11),
            hotspot('Glutes', .34, .50, .34, .12),
            hotspot('Hamstrings', .31, .58, .38, .15),
            hotspot('Calves', .30, .74, .40, .17),''', '''              painter: _PosteriorTwinPainter(selected),
            ),
            hotspot('Shoulders', .27, .18, .46, .11, box: false),
            hotspot('Upper back', .32, .25, .38, .11, box: false),
            hotspot('Triceps', .17, .28, .66, .14, box: false),
            hotspot('Forearms', .12, .39, .76, .13, box: false),
            hotspot('Lats', .29, .31, .42, .17, box: false),
            hotspot('Lower back', .37, .43, .28, .11, box: false),
            hotspot('Glutes', .34, .50, .34, .12, box: false),
            hotspot('Hamstrings', .31, .58, .38, .15, box: false),
            hotspot('Calves', .30, .74, .40, .17, box: false),''')
start = text.index('class _PosteriorTwinPainter extends CustomPainter {')
text = text[:start] + r'''class _PosteriorTwinPainter extends CustomPainter {
  final Set<String> selected;

  const _PosteriorTwinPainter(this.selected);

  static const cyan = Color(0xFF36D6FF);
  static const magenta = Color(0xFFFF3B9A);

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

  @override
  void paint(Canvas canvas, Size size) {
    final sx = size.width;
    final sy = size.height;
    Offset p(double x, double y) => Offset(sx * x, sy * y);
    double wx(double x) => sx * x;

    // --- Silhouette ----------------------------------------------------
    final head = Path()
      ..addOval(Rect.fromCenter(center: p(.5, .075), width: wx(.13), height: sy * .085));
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
    Path arm(double side) {
      Offset m(double x, double y) => p(.5 + side * (x - .5), y);
      // Shoulder to fingertips, the hand flaring slightly past the wrist.
      return _limb(
        [m(.705, .215), m(.74, .29), m(.772, .365), m(.8, .43), m(.822, .49), m(.83, .52), m(.834, .55)],
        [wx(.1), wx(.085), wx(.07), wx(.065), wx(.042), wx(.056), wx(.034)],
      );
    }

    Path leg(double side) {
      Offset m(double x, double y) => p(.5 + side * (x - .5), y);
      // Hip to heel.
      return _limb(
        [m(.565, .56), m(.57, .64), m(.575, .72), m(.58, .785), m(.572, .85), m(.565, .9), m(.567, .93), m(.568, .952)],
        [wx(.135), wx(.12), wx(.085), wx(.1), wx(.07), wx(.045), wx(.058), wx(.04)],
      );
    }

    var body = Path.combine(PathOperation.union, head, neck);
    for (final part in [torso, arm(1), arm(-1), leg(1), leg(-1)]) {
      body = Path.combine(PathOperation.union, body, part);
    }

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

    // --- Inside the body: grid and muscle outlines ---------------------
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

    final muscle = Paint()
      ..color = const Color(0xFF7CF2FF).withValues(alpha: .85)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.4
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final soft = Paint()
      ..color = cyan.withValues(alpha: .16)
      ..style = PaintingStyle.fill;
    for (final side in [1.0, -1.0]) {
      Offset m(double x, double y) => p(.5 + side * (x - .5), y);
      Path curve(List<Offset> pts) {
        final path = Path()..moveTo(pts.first.dx, pts.first.dy);
        for (var i = 1; i + 1 < pts.length; i += 2) {
          path.quadraticBezierTo(pts[i].dx, pts[i].dy, pts[i + 1].dx, pts[i + 1].dy);
        }
        return path;
      }

      // Trapezius: neck to shoulder, then down to the middle of the back.
      canvas.drawPath(curve([m(.535, .14), m(.6, .17), m(.69, .2)]), muscle);
      canvas.drawPath(curve([m(.66, .205), m(.58, .25), m(.5, .345)]), muscle);
      // Deltoid cap.
      canvas.drawPath(curve([m(.665, .19), m(.745, .2), m(.725, .285)]), muscle);
      // Shoulder blade.
      final blade = _smooth([m(.535, .215), m(.625, .215), m(.64, .25), m(.575, .3), m(.54, .275)]);
      canvas.drawPath(blade, soft);
      canvas.drawPath(blade, muscle);
      // Lats: armpit sweeping into the lower back.
      canvas.drawPath(curve([m(.665, .29), m(.63, .4), m(.545, .47)]), muscle);
      // Erector muscles beside the spine.
      canvas.drawPath(curve([m(.525, .34), m(.535, .42), m(.528, .5)]), muscle);
      // Lower back to glute.
      canvas.drawPath(curve([m(.528, .5), m(.58, .51), m(.642, .52)]), muscle);
      // Glute.
      final glute = _smooth([m(.505, .53), m(.6, .52), m(.655, .565), m(.62, .612), m(.51, .61)]);
      canvas.drawPath(glute, soft);
      canvas.drawPath(glute, muscle);
      // Triceps horseshoe on the upper arm.
      canvas.drawPath(curve([m(.71, .25), m(.775, .3), m(.765, .36)]), muscle);
      canvas.drawPath(curve([m(.74, .26), m(.745, .31), m(.765, .36)]), muscle);
      // Forearm.
      canvas.drawPath(curve([m(.77, .385), m(.8, .43), m(.812, .48)]), muscle);
      // Hamstrings split down the thigh, and the back of the knee.
      canvas.drawPath(curve([m(.57, .62), m(.565, .67), m(.575, .715)]), muscle);
      canvas.drawPath(curve([m(.545, .725), m(.575, .74), m(.605, .725)]), muscle);
      // Calf: two heads meeting at the Achilles tendon.
      final calf = _smooth([m(.575, .75), m(.618, .78), m(.6, .83), m(.575, .855), m(.548, .83), m(.535, .78)]);
      canvas.drawPath(calf, soft);
      canvas.drawPath(calf, muscle);
      canvas.drawLine(m(.575, .755), m(.575, .85), muscle);
      canvas.drawLine(m(.572, .86), m(.567, .905), muscle);
    }
    canvas.restore();

    // --- Selected muscles, lit up in their own shape ---------------------
    Path both(Path Function(double side) region) =>
        Path.combine(PathOperation.union, region(1), region(-1));
    Offset ms(double side, double x, double y) => p(.5 + side * (x - .5), y);
    final regions = <String, Path>{
      'Shoulders': both((s) => _smooth([ms(s, .665, .19), ms(s, .745, .2), ms(s, .74, .28), ms(s, .7, .27), ms(s, .675, .225)])),
      'Upper back': _smooth([p(.5, .13), p(.6, .165), p(.69, .2), p(.62, .245), p(.5, .345), p(.38, .245), p(.31, .2), p(.4, .165)]),
      'Triceps': both((s) => _limb([ms(s, .715, .24), ms(s, .745, .3), ms(s, .772, .36)], [wx(.085), wx(.08), wx(.065)])),
      'Forearms': both((s) => _limb([ms(s, .775, .38), ms(s, .8, .43), ms(s, .82, .485)], [wx(.068), wx(.062), wx(.045)])),
      'Lats': both((s) => _smooth([ms(s, .6, .29), ms(s, .665, .29), ms(s, .66, .35), ms(s, .63, .42), ms(s, .545, .47), ms(s, .53, .36)])),
      'Lower back': _smooth([p(.455, .455), p(.545, .455), p(.64, .52), p(.5, .535), p(.36, .52)]),
      'Glutes': both((s) => _smooth([ms(s, .505, .53), ms(s, .6, .52), ms(s, .655, .565), ms(s, .62, .612), ms(s, .51, .61)])),
      'Hamstrings': both((s) => _limb([ms(s, .565, .6), ms(s, .57, .66), ms(s, .575, .715)], [wx(.12), wx(.11), wx(.085)])),
      'Calves': both((s) => _smooth([ms(s, .575, .75), ms(s, .618, .78), ms(s, .6, .83), ms(s, .575, .855), ms(s, .548, .83), ms(s, .535, .78)])),
    };
    for (final entry in regions.entries) {
      if (!selected.contains(entry.key)) continue;
      canvas.drawPath(
        entry.value,
        Paint()
          ..color = const Color(0xAA45E8FF)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 10),
      );
      canvas.drawPath(entry.value, Paint()..color = const Color(0x9945E8FF));
      canvas.drawPath(
        entry.value,
        Paint()
          ..color = const Color(0xFF7CF2FF)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2,
      );
    }

    // --- Spine, outline and joints -------------------------------------
    canvas.drawPath(
      Path()
        ..moveTo(sx * .5, sy * .12)
        ..cubicTo(sx * .497, sy * .25, sx * .503, sy * .4, sx * .5, sy * .56),
      Paint()
        ..color = magenta.withValues(alpha: .9)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.6
        ..strokeCap = StrokeCap.round,
    );
    canvas.drawPath(
      body,
      Paint()
        ..color = cyan
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..strokeJoin = StrokeJoin.round,
    );
    final node = Paint()..color = cyan;
    for (final side in [1.0, -1.0]) {
      Offset m(double x, double y) => p(.5 + side * (x - .5), y);
      for (final q in [m(.7, .21), m(.772, .365), m(.822, .49), m(.575, .72), m(.565, .9)]) {
        canvas.drawCircle(q, 2.2, node);
      }
    }
  }

  @override
  bool shouldRepaint(covariant _PosteriorTwinPainter oldDelegate) =>
      !setEquals(oldDelegate.selected, selected);
}
'''
(ROOT/'test/body_map_back_test.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/screens/body_map_picker_screen.dart';

void main() {
  testWidgets('back view draws and selects muscles by tapping', (tester) async {
    tester.view.physicalSize = const Size(1080, 2340);
    tester.view.devicePixelRatio = 2.6;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(const MaterialApp(home: BodyMapPickerScreen()));
    await tester.pumpAndSettle();

    // Swipe twice: front -> side -> back.
    for (var i = 0; i < 2; i++) {
      await tester.drag(find.byType(AspectRatio), const Offset(-220, 0));
      await tester.pumpAndSettle();
    }
    expect(find.text('BACK'), findsOneWidget);

    // Tap the middle of the glutes.
    final body = tester.getRect(find.byType(AspectRatio));
    await tester.tapAt(Offset(body.left + body.width * .5, body.top + body.height * .56));
    await tester.pumpAndSettle();
    expect(find.text('Save 1 selected'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
''')

if "import 'package:flutter/foundation.dart';" not in text:
    text = "import 'package:flutter/foundation.dart';\n" + text
f.write_text(text)
print('Applied v0.3.11 complete back body map')
