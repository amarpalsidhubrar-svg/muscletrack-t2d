import 'dart:math' as math;
import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:orbit_hop/game/chase_view.dart';

void main() {
  const size = Size(400, 860);
  final view = ChaseView(size, cameraRadius: 1.42);

  test('the ship spot on the track lands on the anchor', () {
    final p = view.project(1.42, 0, 0)!;
    expect(p.pos.dx, closeTo(size.width * ChaseView.shipAnchor.dx, 0.01));
    expect(p.pos.dy, closeTo(size.height * ChaseView.shipAnchor.dy, 0.01));
  });

  test('things further ahead are higher up and smaller', () {
    double? lastY, lastScale;
    for (var a = 0.0; a <= 2.5; a += 0.5) {
      final p = view.project(1.42, a, 0)!;
      if (lastY != null) {
        expect(p.pos.dy, lessThan(lastY));
        expect(p.scale, lessThan(lastScale!));
      }
      lastY = p.pos.dy;
      lastScale = p.scale;
    }
  });

  test('the track bends right: the star side is on the right', () {
    final inner = view.project(1.0, 0, 0)!;
    final outer = view.project(2.68, 0, 0)!;
    expect(inner.pos.dx, greaterThan(outer.pos.dx));
    // Further along the lane the track drifts right.
    final far = view.project(1.42, 2.0, 0)!;
    expect(far.pos.dx, greaterThan(view.project(1.42, 0.3, 0)!.pos.dx));
  });

  test('points behind the camera are not drawn', () {
    expect(view.project(1.42, -1.5, 0), isNull);
  });

  test('world coordinates match the ship-relative ones', () {
    const shipAngle = 7.3;
    const ahead = 0.8, r = 1.84;
    final w = view.projectWorld(
      math.cos(shipAngle + ahead) * r,
      math.sin(shipAngle + ahead) * r,
      0.1,
      shipAngle,
    )!;
    final l = view.project(r, ahead, 0.1)!;
    expect((w.pos - l.pos).distance, lessThan(1e-6));
  });
}
