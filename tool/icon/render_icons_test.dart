// Renders the MuscleTrack app icon (a red heart with a measuring tape
// wrapped around it, on blue) into the Android resource overlay in
// tool/icon/res and the Play Store listing icon.
//
// Regenerate after changing the drawing:
//   flutter test tool/icon/render_icons_test.dart
// then commit the PNGs. tool/configure_app_icon_android.py copies the
// overlay into the generated Android project at build time.
import 'dart:io';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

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

/// Vivid blue gradient with a soft glow in the top-left corner.
void drawBackground(Canvas canvas, double s) {
  canvas.drawRect(
    Rect.fromLTWH(0, 0, s, s),
    Paint()
      ..shader = ui.Gradient.linear(Offset.zero, Offset(s, s),
          [const Color(0xFF2E9BFF), const Color(0xFF0A45D1)]),
  );
  canvas.drawCircle(
    Offset(s * .25, s * .2),
    s * .7,
    Paint()
      ..shader = ui.Gradient.radial(Offset(s * .25, s * .2), s * .7, [
        Colors.white.withValues(alpha: .18),
        Colors.white.withValues(alpha: 0),
      ]),
  );
}

/// The heart and tape in a square of side [s], shrunk by [scale] around the
/// centre (adaptive icons need it inside the launcher's safe zone).
void drawEmblem(Canvas canvas, double s, {double scale = 1}) {
  canvas.save();
  canvas.translate(s / 2, s / 2);
  canvas.scale(scale);
  canvas.translate(-s / 2, -s / 2);

  // Centre the artwork: the loose end of the tape sits on the right.
  final c = Offset(s * .485, s * .5);
  final w = s * .6;
  final heart = heartPath(c, w);

  // Soft drop shadow.
  canvas.drawPath(
    heart.shift(Offset(0, s * .02)),
    Paint()
      ..color = const Color(0xFF041A5C).withValues(alpha: .35)
      ..maskFilter = MaskFilter.blur(BlurStyle.normal, s * .025),
  );

  final rx = w * .5, ry = w * .14, band = s * .075;
  final ring = Rect.fromCenter(center: Offset.zero, width: rx * 2, height: ry * 2);
  void inTapeFrame(void Function() draw) {
    canvas.save();
    canvas.translate(c.dx, c.dy + s * .03);
    canvas.rotate(-.24);
    draw();
    canvas.restore();
  }

  Paint tape(Color color) => Paint()
    ..color = color
    ..style = PaintingStyle.stroke
    ..strokeWidth = band;

  // Back of the tape, behind the heart.
  inTapeFrame(() => canvas.drawArc(ring, math.pi, math.pi, false, tape(const Color(0xFFC98E00))));

  // Heart with a glossy highlight.
  canvas.drawPath(
    heart,
    Paint()
      ..shader = ui.Gradient.linear(c - Offset(0, s * .25), c + Offset(0, s * .25),
          [const Color(0xFFFF5A6A), const Color(0xFFD9162B)]),
  );
  canvas.save();
  canvas.translate(c.dx - s * .15, c.dy - s * .16);
  canvas.rotate(-.6);
  canvas.drawOval(Rect.fromCenter(center: Offset.zero, width: s * .1, height: s * .05),
      Paint()..color = Colors.white.withValues(alpha: .35));
  canvas.restore();

  inTapeFrame(() {
    // Front of the tape.
    canvas.drawArc(ring, 0, math.pi, false, tape(const Color(0xFFFFC928)));
    // Loose end hanging from the right, with a metal tip.
    canvas.drawPath(
      Path()
        ..moveTo(rx, 0)
        ..cubicTo(rx + s * .06, s * .02, rx + s * .02, s * .14, rx + s * .07, s * .2),
      tape(const Color(0xFFFFC928)),
    );
    canvas.save();
    canvas.translate(rx + s * .07, s * .2);
    canvas.rotate(.75);
    canvas.drawRRect(
      RRect.fromRectAndRadius(
          Rect.fromCenter(center: Offset.zero, width: band * 1.1, height: s * .035),
          Radius.circular(s * .006)),
      Paint()..color = const Color(0xFFB8C2CE),
    );
    canvas.restore();
    // Tick marks along the front.
    final tick = Paint()
      ..color = const Color(0xFF6B4A00)
      ..strokeWidth = s * .008
      ..strokeCap = StrokeCap.round;
    for (var i = 1; i < 16; i++) {
      final a = math.pi * i / 16;
      final p = Offset(rx * math.cos(a), ry * math.sin(a));
      final normal = Offset(math.cos(a) / rx, math.sin(a) / ry);
      final n = normal / normal.distance;
      final top = p - n * (band / 2 - s * .006);
      canvas.drawLine(top, top + n * (i.isEven ? s * .034 : s * .02), tick);
    }
  });
  canvas.restore();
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
      drawEmblem(canvas, s);
    }

    // Android 7 and older: one rounded-square bitmap per density.
    const legacy = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192};
    for (final entry in legacy.entries) {
      await _png('$dir/res/mipmap-${entry.key}/ic_launcher.png', entry.value, full,
          clip: rounded);
    }

    // Android 8+: adaptive icon layers (108dp at xxxhdpi), artwork kept
    // inside the 66dp safe zone.
    await _png('$dir/res/drawable-xxxhdpi/ic_launcher_background.png', 432,
        drawBackground);
    await _png('$dir/res/drawable-xxxhdpi/ic_launcher_foreground.png', 432,
        (canvas, s) => drawEmblem(canvas, s, scale: .66));

    // Play Console store listing icon: 512 x 512, full square.
    await _png('$dir/play_store_icon_512.png', 512, full);
  });
}
