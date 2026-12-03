// Renders the MuscleTrack app icon (a heart giving a thumbs up) into the
// Android resource overlay in tool/icon/res and the Play Store icon.
//
// Regenerate after changing the drawing:
//   flutter test tool/icon/render_icons_test.dart
// then commit the PNGs. tool/configure_app_icon_android.py copies the
// overlay into the generated Android project at build time.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

const backgroundTop = Color(0xFF2E9BFF);
const backgroundBottom = Color(0xFF0A45D1);
const _ink = Color(0xFF2B1A1E);

/// Heart of width [w] centred on [c] (same shape as the in-app heart).
Path heartPath(Offset c, double w) {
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

Paint _stroke(Color c, double w) => Paint()
  ..color = c
  ..style = PaintingStyle.stroke
  ..strokeWidth = w
  ..strokeCap = StrokeCap.round
  ..strokeJoin = StrokeJoin.round;

void drawBackground(Canvas canvas, double s) {
  canvas.drawRect(
    Rect.fromLTWH(0, 0, s, s),
    Paint()
      ..shader = ui.Gradient.linear(
          Offset.zero, Offset(s, s), [backgroundTop, backgroundBottom]),
  );
}

/// The heart character in a square of side [s], shrunk by [scale] around
/// the centre (adaptive icons need it inside the launcher's safe zone).
void drawMascot(Canvas canvas, double s, {double scale = 1}) {
  canvas.save();
  canvas.translate(s / 2, s / 2);
  canvas.scale(scale);
  canvas.translate(-s / 2, -s / 2);
  // Centre the figure: its outline sits slightly left of and below centre.
  canvas.translate(s * .015, -s * .045);
  final c = Offset(s * .47, s * .47);
  final w = s * .5;
  final limb = _stroke(_ink, s * .03);

  // Ground shadow.
  canvas.drawOval(
      Rect.fromCenter(center: c + Offset(0, s * .36), width: s * .34, height: s * .05),
      Paint()..color = Colors.black.withValues(alpha: .2));

  // Legs and sneakers.
  for (final side in [-1.0, 1.0]) {
    canvas.drawLine(c + Offset(side * s * .045, s * .19),
        c + Offset(side * s * .075, s * .31), limb);
    final shoe = RRect.fromRectAndRadius(
        Rect.fromCenter(
            center: c + Offset(side * s * .095, s * .33),
            width: s * .11,
            height: s * .055),
        Radius.circular(s * .03));
    canvas.drawRRect(shoe, Paint()..color = const Color(0xFF1F6BFF));
    canvas.drawRRect(shoe, _stroke(_ink, s * .01));
    canvas.drawLine(
        Offset(shoe.left + s * .012, shoe.bottom - s * .012),
        Offset(shoe.right - s * .012, shoe.bottom - s * .012),
        _stroke(Colors.white, s * .01));
  }

  // Left arm, relaxed with a fist.
  canvas.drawPath(
      Path()
        ..moveTo(c.dx - s * .2, c.dy + s * .05)
        ..quadraticBezierTo(
            c.dx - s * .29, c.dy + s * .07, c.dx - s * .3, c.dy + s * .15),
      limb);
  _glove(canvas, c + Offset(-s * .3, s * .17), s, thumbUp: false);

  // Heart body with a cartoon outline and shine.
  final heart = heartPath(c, w);
  canvas.drawPath(
    heart,
    Paint()
      ..shader = ui.Gradient.radial(c - Offset(s * .08, s * .1), s * .33,
          [const Color(0xFFFF5C69), const Color(0xFFE81E2E)]),
  );
  canvas.drawPath(heart, _stroke(const Color(0xFFA0121C), s * .014));
  canvas.drawOval(
      Rect.fromCenter(
          center: c + Offset(-s * .13, -s * .14), width: s * .08, height: s * .045),
      Paint()..color = Colors.white.withValues(alpha: .6));

  // Right arm up to a thumbs up.
  canvas.drawPath(
      Path()
        ..moveTo(c.dx + s * .2, c.dy + s * .03)
        ..quadraticBezierTo(
            c.dx + s * .3, c.dy + s * .02, c.dx + s * .31, c.dy - s * .07),
      limb);
  _glove(canvas, c + Offset(s * .31, -s * .1), s, thumbUp: true);

  // Face: eyes, rosy cheeks and an open smile.
  for (final side in [-1.0, 1.0]) {
    final eye = c + Offset(side * s * .075, -s * .03);
    canvas.drawOval(
        Rect.fromCenter(center: eye, width: s * .055, height: s * .075),
        Paint()..color = _ink);
    canvas.drawCircle(eye + Offset(s * .01, -s * .015), s * .012,
        Paint()..color = Colors.white);
    canvas.drawOval(
        Rect.fromCenter(
            center: c + Offset(side * s * .14, s * .045),
            width: s * .06,
            height: s * .032),
        Paint()..color = const Color(0xFFFFA3AD).withValues(alpha: .9));
  }
  final mouthTop = c.dy + s * .04;
  final mouth = Path()
    ..moveTo(c.dx - s * .065, mouthTop)
    ..quadraticBezierTo(c.dx, mouthTop + s * .11, c.dx + s * .065, mouthTop)
    ..close();
  canvas.drawPath(mouth, Paint()..color = const Color(0xFF5A1A22));
  canvas.save();
  canvas.clipPath(mouth);
  canvas.drawOval(
      Rect.fromCenter(
          center: Offset(c.dx, mouthTop + s * .06), width: s * .07, height: s * .045),
      Paint()..color = const Color(0xFFFF7D8A));
  canvas.restore();
  canvas.restore();
}

/// White cartoon glove: a fist, with the thumb raised when [thumbUp].
void _glove(Canvas canvas, Offset p, double s, {required bool thumbUp}) {
  final fill = Paint()..color = Colors.white;
  final line = _stroke(_ink, s * .01);
  if (thumbUp) {
    final thumb = RRect.fromRectAndRadius(
        Rect.fromCenter(
            center: p + Offset(-s * .012, -s * .058), width: s * .04, height: s * .075),
        Radius.circular(s * .02));
    canvas.drawRRect(thumb, fill);
    canvas.drawRRect(thumb, line);
  }
  final fist = RRect.fromRectAndRadius(
      Rect.fromCenter(center: p, width: s * .09, height: s * .078),
      Radius.circular(s * .03));
  canvas.drawRRect(fist, fill);
  canvas.drawRRect(fist, line);
  if (thumbUp) {
    for (var i = 1; i < 3; i++) {
      final y = p.dy - s * .039 + i * s * .026;
      canvas.drawLine(Offset(p.dx + s * .005, y), Offset(p.dx + s * .042, y),
          _stroke(_ink, s * .007));
    }
  }
}

Future<void> _png(String path, int size, void Function(Canvas, double) draw,
    {Path Function(double s)? clip}) async {
  final s = size.toDouble();
  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder);
  if (clip != null) canvas.clipPath(clip(s));
  draw(canvas, s);
  final image = await recorder.endRecording().toImage(size, size);
  final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
  File(path)
    ..parent.createSync(recursive: true)
    ..writeAsBytesSync(bytes!.buffer.asUint8List());
}

void main() {
  test('render app icons', () async {
    const dir = 'tool/icon';
    Path rounded(double s) => Path()
      ..addRRect(RRect.fromRectAndRadius(
          Rect.fromLTWH(0, 0, s, s), Radius.circular(s * .23)));
    void full(Canvas canvas, double s) {
      drawBackground(canvas, s);
      drawMascot(canvas, s);
    }

    // Android 7 and older: one rounded-square bitmap per density.
    const legacy = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192};
    for (final entry in legacy.entries) {
      await _png('$dir/res/mipmap-${entry.key}/ic_launcher.png', entry.value, full,
          clip: rounded);
    }

    // Android 8+: adaptive icon foreground (108dp at xxxhdpi), figure kept
    // inside the 66dp safe zone. The background is a gradient drawable.
    await _png('$dir/res/drawable-xxxhdpi/ic_launcher_foreground.png', 432,
        (canvas, s) => drawMascot(canvas, s, scale: .66));

    // Play Console store listing icon: 512 x 512, full square.
    await _png('$dir/play_store_icon_512.png', 512, full);
  });
}
