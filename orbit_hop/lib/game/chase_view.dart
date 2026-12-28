import 'dart:math' as math;
import 'dart:ui';

/// A projected point: where it lands on screen, how many pixels one world
/// unit covers there, and how far it is from the camera.
class ChasePoint {
  const ChasePoint(this.pos, this.scale, this.depth);
  final Offset pos;
  final double scale;
  final double depth;
}

/// The chase camera for the orbit scene: it rides behind and above the ship,
/// which circles the star on a banked track like a stock-car oval.
///
/// Points are given in the ship's frame: a radius from the star, an angle
/// ahead of the ship (radians, positive = ahead) and a lift above the track
/// surface. The track turns right, so the star is always to the right.
class ChaseView {
  ChaseView(this.size, {required this.cameraRadius, this.zoom = 1}) {
    final sy = math.sin(yaw), cyw = math.cos(yaw);
    final sp = math.sin(pitch), cp = math.cos(pitch);
    _fw = (sy * cp, cyw * cp, -sp);
    _rt = (cyw, -sy, 0.0);
    _up = (sy * sp, cyw * sp, cp);
    _cam = (-(cameraRadius + widen), -back, surfaceHeight(cameraRadius) + up);
    _focal = focal * zoom * size.width;
    // Shift the picture so the ship's spot on the track lands at [shipAnchor].
    _origin = Offset.zero;
    final ref = project(cameraRadius, 0, 0)!;
    _origin = Offset(
      size.width * shipAnchor.dx - ref.pos.dx,
      size.height * shipAnchor.dy - ref.pos.dy,
    );
  }

  final Size size;

  /// Radius the camera follows (it eases between the ship and the middle).
  final double cameraRadius;

  /// Lens zoom: below 1 pulls back to fit a wider track.
  final double zoom;

  // ---- Tuning ----

  /// Drawn radius added to every orbit so the bend looks like a sweeping
  /// oval turn rather than a hairpin. Angles shrink to match, so distances
  /// along each lane (and so the game's timing) stay the same.
  static const widen = 1.7;

  /// Height the track gains per unit of radius: outer lanes sit higher.
  static const bank = 0.45;

  /// The innermost orbit's radius, where the track surface is at height 0.
  static const baseRadius = 1.0;

  /// Camera distance behind and above the ship.
  static const back = 1.15;
  static const up = 1.05;

  /// Camera turn to the right (into the bend) and tilt down, in radians.
  static const yaw = 0.32;
  static const pitch = 0.5;

  /// Focal length as a fraction of the screen width.
  static const focal = 0.92;

  /// Where the ship's spot on the track appears, as a fraction of the screen.
  static const shipAnchor = Offset(0.44, 0.66);

  /// Points closer to the camera than this are not drawn.
  static const near = 0.18;

  late final (double, double, double) _fw, _rt, _up, _cam;
  late final double _focal;
  late Offset _origin;

  static double surfaceHeight(double r) => bank * (r - baseRadius);

  /// Projects a point on (or [lift] above) the track. Null when it is behind
  /// the camera.
  ChasePoint? project(double radius, double ahead, double lift) {
    final rv = radius + widen;
    final av = ahead * radius / rv;
    final x = -rv * math.cos(av);
    final y = rv * math.sin(av);
    final z = surfaceHeight(radius) + lift;
    final dx = x - _cam.$1, dy = y - _cam.$2, dz = z - _cam.$3;
    final depth = dx * _fw.$1 + dy * _fw.$2 + dz * _fw.$3;
    if (depth < near) return null;
    final sx = dx * _rt.$1 + dy * _rt.$2 + dz * _rt.$3;
    final sy = dx * _up.$1 + dy * _up.$2 + dz * _up.$3;
    final k = _focal / depth;
    return ChasePoint(
      Offset(size.width / 2 + sx * k, -sy * k) + _origin,
      k,
      depth,
    );
  }

  /// Projects a point given in world coordinates (star at the origin) for a
  /// ship at [shipAngle].
  ChasePoint? projectWorld(
    double wx,
    double wy,
    double lift,
    double shipAngle,
  ) {
    final r = math.sqrt(wx * wx + wy * wy);
    var a = math.atan2(wy, wx) - shipAngle;
    a = (a + math.pi) % (2 * math.pi) - math.pi;
    return project(r, a, lift);
  }
}
