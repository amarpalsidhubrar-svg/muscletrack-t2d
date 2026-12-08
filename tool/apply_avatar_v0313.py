#!/usr/bin/env python3
"""v0.3.13: design your own avatar.

- Your account > "Design your avatar" opens an editor with a live preview:
  skin tone, face shape, hair style and colour, eyes, eyebrows, mouth,
  facial hair, glasses, headwear, outfit and its colour, and background.
  Options show as little previews of your avatar; Randomise picks a look.
- The avatar replaces the initials at the top of Home and on the account
  screen ("Use initials instead" goes back). It is drawn in code, so it
  stays sharp at any size, and is saved on the device (removed with all
  app data).

Run after tool/apply_morning_reminder_v0313.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


(ROOT/'lib/avatar.dart').write_text(r'''import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// One part of the avatar and its choices.
class AvatarPart {
  final String key;
  final String name;
  final List<String> options;

  /// Colour choices show as swatches instead of little avatars.
  final List<Color>? colours;

  const AvatarPart(this.key, this.name, this.options, {this.colours});
}

const skinTones = [
  Color(0xFFFFE0C7), Color(0xFFF4C7A1), Color(0xFFE2A97E),
  Color(0xFFC68A5E), Color(0xFF915C3A), Color(0xFF5E3B26),
];
const hairColours = [
  Color(0xFF1F1A17), Color(0xFF3D2B1F), Color(0xFF6E4A2E), Color(0xFFA8743F), Color(0xFFE0B868),
  Color(0xFFB9532C), Color(0xFF9E9E9E), Color(0xFFEDEAE6), Color(0xFF3D6FE0), Color(0xFFE0609E),
];
const outfitColours = [
  Color(0xFF079669), Color(0xFF1E6FD9), Color(0xFFD9483B), Color(0xFF26282B),
  Color(0xFFF2F2F2), Color(0xFF6A4CE2), Color(0xFFF08A24), Color(0xFF8A9199),
];
const avatarBackgrounds = [
  Color(0xFFDDF5EA), Color(0xFFDCEBFF), Color(0xFFFFE3D3), Color(0xFFEAE1FF),
  Color(0xFFF3E9D2), Color(0xFFFFDDE7), Color(0xFF2B3440), Color(0xFFFFF1B8),
];

const avatarParts = [
  AvatarPart('skin', 'Skin', ['Very light', 'Light', 'Medium', 'Tan', 'Brown', 'Dark'], colours: skinTones),
  AvatarPart('face', 'Face', ['Oval', 'Round', 'Square']),
  AvatarPart('hair', 'Hair', ['None', 'Buzz cut', 'Short', 'Side part', 'Curly', 'Long', 'Bun', 'Ponytail', 'Afro', 'Mohawk', 'Bob']),
  AvatarPart('hairColour', 'Hair colour',
      ['Black', 'Dark brown', 'Brown', 'Light brown', 'Blonde', 'Ginger', 'Grey', 'White', 'Blue', 'Pink'],
      colours: hairColours),
  AvatarPart('eyes', 'Eyes', ['Open', 'Happy', 'Wink', 'Calm']),
  AvatarPart('brows', 'Eyebrows', ['Natural', 'Thick', 'Raised']),
  AvatarPart('mouth', 'Mouth', ['Smile', 'Grin', 'Neutral', 'Laugh']),
  AvatarPart('facialHair', 'Facial hair', ['None', 'Stubble', 'Moustache', 'Beard', 'Goatee']),
  AvatarPart('glasses', 'Glasses', ['None', 'Round', 'Square', 'Sunglasses']),
  AvatarPart('headwear', 'Headwear', ['None', 'Cap', 'Headband', 'Beanie']),
  AvatarPart('outfit', 'Outfit', ['T-shirt', 'Tank top', 'Hoodie']),
  AvatarPart('outfitColour', 'Outfit colour',
      ['Green', 'Blue', 'Red', 'Black', 'White', 'Purple', 'Orange', 'Grey'],
      colours: outfitColours),
  AvatarPart('background', 'Background',
      ['Mint', 'Sky', 'Peach', 'Lavender', 'Sand', 'Rose', 'Night', 'Sunshine'],
      colours: avatarBackgrounds),
];

/// The choice for each part, by index into [AvatarPart.options].
class AvatarSpec {
  final Map<String, int> values;

  const AvatarSpec._(this.values);

  static const _defaults = {
    'skin': 1, 'face': 0, 'hair': 2, 'hairColour': 1, 'eyes': 0, 'brows': 0, 'mouth': 0,
    'facialHair': 0, 'glasses': 0, 'headwear': 0, 'outfit': 0, 'outfitColour': 0, 'background': 0,
  };

  factory AvatarSpec([Map<String, int> values = const {}]) {
    final v = <String, int>{};
    for (final part in avatarParts) {
      final n = values[part.key] ?? _defaults[part.key]!;
      v[part.key] = n.clamp(0, part.options.length - 1);
    }
    return AvatarSpec._(Map.unmodifiable(v));
  }

  int operator [](String key) => values[key]!;

  AvatarSpec withPart(String key, int value) => AvatarSpec({...values, key: value});

  factory AvatarSpec.random([math.Random? random]) {
    final r = random ?? math.Random();
    int pick(String key) => r.nextInt(avatarParts.firstWhere((p) => p.key == key).options.length);
    return AvatarSpec({
      for (final p in avatarParts) p.key: pick(p.key),
      // Plainer looks are more common.
      'facialHair': r.nextDouble() < .5 ? 0 : pick('facialHair'),
      'glasses': r.nextDouble() < .6 ? 0 : pick('glasses'),
      'headwear': r.nextDouble() < .7 ? 0 : pick('headwear'),
    });
  }

  String toJson() => jsonEncode(values);

  static AvatarSpec? fromJson(String? text) {
    if (text == null) return null;
    try {
      final map = jsonDecode(text);
      if (map is! Map) return null;
      return AvatarSpec({
        for (final e in map.entries)
          if (e.key is String && e.value is int) e.key as String: e.value as int,
      });
    } catch (_) {
      return null;
    }
  }

  @override
  bool operator ==(Object other) =>
      other is AvatarSpec && avatarParts.every((p) => other[p.key] == this[p.key]);

  @override
  int get hashCode => Object.hashAll([for (final p in avatarParts) this[p.key]]);
}

/// The user's avatar, saved on the device. Null shows initials.
class AvatarController extends ChangeNotifier {
  AvatarController._();
  static final AvatarController instance = AvatarController._();

  static const _key = 'muscletrack_avatar';

  AvatarSpec? spec;

  Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    spec = AvatarSpec.fromJson(prefs.getString(_key));
  }

  Future<void> save(AvatarSpec value) async {
    spec = value;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_key, value.toJson());
  }

  Future<void> clear() async {
    spec = null;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_key);
  }
}

/// Draws an avatar in a circle.
class AvatarImage extends StatelessWidget {
  final AvatarSpec spec;
  final double size;

  const AvatarImage({super.key, required this.spec, required this.size});

  @override
  Widget build(BuildContext context) => SizedBox.square(
        dimension: size,
        child: CustomPaint(painter: AvatarPainter(spec)),
      );
}

/// The avatar if one was designed, otherwise the initials.
class UserAvatarBadge extends StatelessWidget {
  final String initials;
  final double radius;
  final Color initialsBackground;

  const UserAvatarBadge({
    super.key,
    required this.initials,
    required this.radius,
    required this.initialsBackground,
  });

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: AvatarController.instance,
        builder: (context, _) {
          final spec = AvatarController.instance.spec;
          if (spec != null) return AvatarImage(spec: spec, size: radius * 2);
          return CircleAvatar(
            radius: radius,
            backgroundColor: initialsBackground,
            child: Text(
              initials,
              style: TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: radius * .7),
            ),
          );
        },
      );
}

/// A flat-style avatar drawn on a 100 x 100 grid.
class AvatarPainter extends CustomPainter {
  final AvatarSpec spec;
  AvatarPainter(this.spec);

  static Color _shade(Color c, double t) => Color.lerp(c, Colors.black, t)!;
  static Color _tint(Color c, double t) => Color.lerp(c, Colors.white, t)!;
  static Paint _fill(Color c) => Paint()..color = c;
  static Paint _stroke(Color c, double w) => Paint()
    ..color = c
    ..style = PaintingStyle.stroke
    ..strokeWidth = w
    ..strokeCap = StrokeCap.round
    ..strokeJoin = StrokeJoin.round;

  Path _face() {
    switch (spec['face']) {
      case 1:
        return Path()..addOval(const Rect.fromLTRB(31.5, 27.5, 68.5, 65));
      case 2:
        return Path()..addRRect(RRect.fromLTRBR(33, 27, 67, 65, const Radius.circular(12)));
      default:
        return Path()..addOval(const Rect.fromLTRB(33, 26, 67, 66));
    }
  }

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    canvas.scale(size.width / 100, size.height / 100);
    canvas.clipPath(Path()..addOval(const Rect.fromLTWH(0, 0, 100, 100)));
    canvas.drawRect(const Rect.fromLTWH(0, 0, 100, 100), _fill(avatarBackgrounds[spec['background']]));
    // Frame head and shoulders a little closer.
    canvas.translate(50, 54);
    canvas.scale(1.16);
    canvas.translate(-50, -54);

    final skin = skinTones[spec['skin']];
    final skinDark = _shade(skin, .14);
    final hair = hairColours[spec['hairColour']];
    final outfit = outfitColours[spec['outfitColour']];
    final outfitDark = _shade(outfit, .2);
    final ink = const Color(0xFF2A2320);
    final face = _face();

    // Body and neck.
    final body = Path()
      ..moveTo(10, 104)
      ..cubicTo(10, 86, 22, 76, 38, 74)
      ..lineTo(62, 74)
      ..cubicTo(78, 76, 90, 86, 90, 104)
      ..close();
    switch (spec['outfit']) {
      case 1: // tank top: shoulders show
        canvas.drawPath(body, _fill(skin));
        canvas.drawRect(const Rect.fromLTRB(44, 58, 56, 78), _fill(skinDark));
        canvas.drawPath(
          Path()
            ..moveTo(28, 104)
            ..lineTo(31, 84)
            ..quadraticBezierTo(34, 76, 39, 75)
            ..lineTo(43, 75)
            ..quadraticBezierTo(50, 88, 57, 75)
            ..lineTo(61, 75)
            ..quadraticBezierTo(66, 76, 69, 84)
            ..lineTo(72, 104)
            ..close(),
          _fill(outfit),
        );
      case 2: // hoodie
        canvas.drawPath(body, _fill(outfit));
        canvas.drawOval(const Rect.fromLTRB(33, 63, 67, 85), _fill(outfitDark));
        canvas.drawRect(const Rect.fromLTRB(44, 58, 56, 74), _fill(skinDark));
        canvas.drawOval(const Rect.fromLTRB(42, 68, 58, 78), _fill(skinDark));
        final cord = _stroke(_tint(outfit, .7), 1.4);
        canvas.drawLine(const Offset(46, 80), const Offset(45, 92), cord);
        canvas.drawLine(const Offset(54, 80), const Offset(55, 92), cord);
      default: // t-shirt
        canvas.drawPath(body, _fill(outfit));
        canvas.drawRect(const Rect.fromLTRB(44, 58, 56, 76), _fill(skinDark));
        canvas.drawArc(const Rect.fromLTRB(42, 68, 58, 80), 0, math.pi, false, _stroke(outfitDark, 2));
    }

    _backHair(canvas, hair);

    // Ears (hidden by long hair, a bob or an afro) and head.
    if (!const {5, 8, 10}.contains(spec['hair'])) {
      final earX = spec['face'] == 1 ? 31.5 : 33.0;
      canvas.drawCircle(Offset(earX, 48), 4.4, _fill(skinDark));
      canvas.drawCircle(Offset(100 - earX, 48), 4.4, _fill(skinDark));
    }
    canvas.drawPath(face, _fill(skin));
    canvas.drawCircle(const Offset(39.5, 55), 3.4, _fill(const Color(0x33FF6B6B)));
    canvas.drawCircle(const Offset(60.5, 55), 3.4, _fill(const Color(0x33FF6B6B)));

    _facialHair(canvas, face, hair);

    // Nose.
    canvas.drawPath(
      Path()
        ..moveTo(50, 47.5)
        ..quadraticBezierTo(47.6, 52.8, 50.6, 53.4),
      _stroke(_shade(skin, .3), 1.2),
    );

    _mouth(canvas);
    _eyes(canvas, ink);
    _brows(canvas, hair);
    _frontHair(canvas, face, hair);
    _glasses(canvas);
    _headwear(canvas, outfit, outfitDark);

    canvas.restore();
  }

  void _backHair(Canvas canvas, Color hair) {
    final p = _fill(hair);
    switch (spec['hair']) {
      case 5: // long
        canvas.drawPath(
          Path()
            ..moveTo(30, 40)
            ..cubicTo(26, 22, 40, 17, 50, 17)
            ..cubicTo(60, 17, 74, 22, 70, 40)
            ..lineTo(73, 76)
            ..quadraticBezierTo(64, 84, 59, 72)
            ..lineTo(41, 72)
            ..quadraticBezierTo(36, 84, 27, 76)
            ..close(),
          p,
        );
      case 6: // bun
        canvas.drawCircle(const Offset(50, 17), 8, p);
      case 7: // ponytail
        canvas.drawPath(
          Path()
            ..moveTo(62, 28)
            ..quadraticBezierTo(82, 30, 79, 62)
            ..quadraticBezierTo(74, 48, 64, 40)
            ..close(),
          p,
        );
      case 8: // afro: a big round shape with a soft, bumpy edge
        canvas.drawOval(const Rect.fromLTRB(22, 12, 78, 64), p);
        for (var i = 0; i < 16; i++) {
          final a = 2 * math.pi * i / 16;
          canvas.drawCircle(Offset(50 + 27 * math.cos(a), 38 + 25 * math.sin(a)), 5.5, p);
        }
      case 10: // bob
        canvas.drawRRect(RRect.fromLTRBR(28.5, 26, 71.5, 64, const Radius.circular(14)), p);
    }
  }

  void _frontHair(Canvas canvas, Path face, Color hair) {
    final p = _fill(hair);
    final style = spec['hair'];
    if (style == 0) return;
    // Hair that sits on the head follows its outline.
    if (style == 1 || style == 8 || style == 9) {
      canvas.save();
      canvas.clipPath(face);
      final cap = Path()
        ..moveTo(28, style == 8 ? 37 : 40)
        ..quadraticBezierTo(50, style == 8 ? 28 : 31, 72, style == 8 ? 37 : 40)
        ..lineTo(72, 0)
        ..lineTo(28, 0)
        ..close();
      canvas.drawPath(cap, style == 9 ? _fill(hair.withValues(alpha: .35)) : p);
      canvas.restore();
      if (style == 9) {
        canvas.drawPath(
          Path()
            ..moveTo(45.5, 36)
            ..lineTo(44.5, 13)
            ..quadraticBezierTo(50, 6, 55.5, 13)
            ..lineTo(54.5, 36)
            ..close(),
          p,
        );
      }
      return;
    }
    final top = Path()
      ..moveTo(31, 46)
      ..cubicTo(28, 25, 40, 18.5, 50, 18.5)
      ..cubicTo(61, 18.5, 72, 25, 69, 46);
    switch (style) {
      case 3: // side part
      case 5: // long
        top
          ..lineTo(66.5, 40)
          ..quadraticBezierTo(62, 30, 46, 31)
          ..quadraticBezierTo(38, 33, 33.5, 43)
          ..close();
        canvas.drawPath(top, p);
        canvas.drawLine(const Offset(44, 20), const Offset(42, 27), _stroke(_shade(hair, .3), 1.1));
      case 10: // bob: straight fringe
        top
          ..lineTo(67, 37)
          ..lineTo(33, 37)
          ..close();
        canvas.drawPath(top, p);
      default: // short, curly, bun, ponytail
        top
          ..lineTo(66, 40)
          ..quadraticBezierTo(58, 31.5, 48, 33)
          ..quadraticBezierTo(38, 34, 34, 42)
          ..close();
        canvas.drawPath(top, p);
        if (style == 4) {
          for (var i = 0; i <= 8; i++) {
            final a = math.pi * (1.08 + .84 * i / 8);
            canvas.drawCircle(Offset(50 + 19 * math.cos(a), 33 + 15 * math.sin(a)), 5.2, p);
          }
        }
        if (style == 7) {
          canvas.drawCircle(const Offset(64, 30), 2.2, _fill(_shade(hair, .35)));
        }
    }
  }

  void _facialHair(Canvas canvas, Path face, Color hair) {
    final style = spec['facialHair'];
    if (style == 0) return;
    final moustache = Path()
      ..moveTo(43, 56)
      ..quadraticBezierTo(46.5, 52.6, 50, 54.6)
      ..quadraticBezierTo(53.5, 52.6, 57, 56)
      ..quadraticBezierTo(53.5, 57.4, 50, 56.4)
      ..quadraticBezierTo(46.5, 57.4, 43, 56)
      ..close();
    switch (style) {
      case 1: // stubble
        canvas.save();
        canvas.clipPath(face);
        canvas.drawRect(const Rect.fromLTRB(0, 52, 100, 100), _fill(hair.withValues(alpha: .28)));
        canvas.restore();
      case 2:
        canvas.drawPath(moustache, _fill(hair));
      case 3: // beard
        canvas.save();
        canvas.clipPath(face);
        canvas.drawPath(
          Path()
            ..moveTo(30, 48)
            ..lineTo(36, 48)
            ..quadraticBezierTo(38, 62, 50, 62)
            ..quadraticBezierTo(62, 62, 64, 48)
            ..lineTo(70, 48)
            ..lineTo(70, 100)
            ..lineTo(30, 100)
            ..close(),
          _fill(hair),
        );
        canvas.restore();
        canvas.drawOval(const Rect.fromLTRB(38, 60, 62, 71), _fill(hair));
        canvas.drawPath(moustache, _fill(hair));
      case 4: // goatee
        canvas.drawOval(const Rect.fromLTRB(45, 61, 55, 68), _fill(hair));
        canvas.drawPath(moustache, _fill(hair));
    }
  }

  void _mouth(Canvas canvas) {
    const lip = Color(0xFF7A3B2E);
    const dark = Color(0xFF5A2620);
    switch (spec['mouth']) {
      case 1: // grin
        canvas.drawPath(
          Path()
            ..moveTo(44, 57)
            ..lineTo(56, 57)
            ..quadraticBezierTo(55.5, 63.5, 50, 63.5)
            ..quadraticBezierTo(44.5, 63.5, 44, 57)
            ..close(),
          _fill(dark),
        );
        canvas.drawRect(const Rect.fromLTRB(45.2, 57.2, 54.8, 59), _fill(Colors.white));
      case 2: // neutral
        canvas.drawLine(const Offset(46, 59), const Offset(54, 59), _stroke(lip, 1.6));
      case 3: // laugh
        canvas.drawPath(
          Path()
            ..moveTo(43.5, 56.5)
            ..lineTo(56.5, 56.5)
            ..quadraticBezierTo(56, 66, 50, 66)
            ..quadraticBezierTo(44, 66, 43.5, 56.5)
            ..close(),
          _fill(dark),
        );
        canvas.drawOval(const Rect.fromLTRB(46.5, 61.5, 53.5, 65), _fill(const Color(0xFFE8737A)));
        canvas.drawRect(const Rect.fromLTRB(44.8, 56.7, 55.2, 58.6), _fill(Colors.white));
      default: // smile
        canvas.drawPath(
          Path()
            ..moveTo(44.5, 57.5)
            ..quadraticBezierTo(50, 62.5, 55.5, 57.5),
          _stroke(lip, 1.8),
        );
    }
  }

  void _eyes(Canvas canvas, Color ink) {
    void open(double x) {
      canvas.drawOval(Rect.fromCenter(center: Offset(x, 46.5), width: 4.4, height: 5.4), _fill(ink));
      canvas.drawCircle(Offset(x + .9, 45.4), .95, _fill(Colors.white));
    }

    void happy(double x) => canvas.drawPath(
          Path()
            ..moveTo(x - 3, 47.5)
            ..quadraticBezierTo(x, 43.6, x + 3, 47.5),
          _stroke(ink, 1.8),
        );

    void calm(double x) => canvas.drawPath(
          Path()
            ..moveTo(x - 3, 46)
            ..quadraticBezierTo(x, 48.6, x + 3, 46),
          _stroke(ink, 1.8),
        );

    switch (spec['eyes']) {
      case 1:
        happy(43);
        happy(57);
      case 2:
        open(43);
        happy(57);
      case 3:
        calm(43);
        calm(57);
      default:
        open(43);
        open(57);
    }
  }

  void _brows(Canvas canvas, Color hair) {
    final style = spec['brows'];
    final colour = spec['hair'] == 0 && spec['hairColour'] >= 6 ? _shade(hair, .3) : _shade(hair, .1);
    final p = _stroke(colour, style == 1 ? 2.8 : 1.6);
    if (style == 2) {
      canvas.drawLine(const Offset(39.5, 39.5), const Offset(46, 37.5), p);
      canvas.drawLine(const Offset(54, 37.5), const Offset(60.5, 39.5), p);
    } else {
      canvas.drawLine(const Offset(39.5, 40.8), const Offset(46, 39.8), p);
      canvas.drawLine(const Offset(54, 39.8), const Offset(60.5, 40.8), p);
    }
  }

  void _glasses(Canvas canvas) {
    const frame = Color(0xFF2A2A2A);
    final line = _stroke(frame, 1.5);
    switch (spec['glasses']) {
      case 1:
        canvas.drawCircle(const Offset(43, 46.5), 5.4, line);
        canvas.drawCircle(const Offset(57, 46.5), 5.4, line);
      case 2:
        canvas.drawRRect(RRect.fromLTRBR(37.2, 42.3, 48.6, 51, const Radius.circular(2)), line);
        canvas.drawRRect(RRect.fromLTRBR(51.4, 42.3, 62.8, 51, const Radius.circular(2)), line);
      case 3:
        canvas.drawRRect(RRect.fromLTRBR(36.8, 42.5, 48.8, 50.8, const Radius.circular(3.5)), _fill(const Color(0xFF1C1C1E)));
        canvas.drawRRect(RRect.fromLTRBR(51.2, 42.5, 63.2, 50.8, const Radius.circular(3.5)), _fill(const Color(0xFF1C1C1E)));
        canvas.drawLine(const Offset(39, 44.5), const Offset(42, 44.5), _stroke(const Color(0x55FFFFFF), 1));
        canvas.drawLine(const Offset(53.4, 44.5), const Offset(56.4, 44.5), _stroke(const Color(0x55FFFFFF), 1));
      default:
        return;
    }
    canvas.drawLine(const Offset(48.6, 46), const Offset(51.4, 46), line);
    canvas.drawLine(const Offset(37, 45.5), const Offset(33, 44.5), line);
    canvas.drawLine(const Offset(63, 45.5), const Offset(67, 44.5), line);
  }

  void _headwear(Canvas canvas, Color colour, Color dark) {
    switch (spec['headwear']) {
      case 1: // cap
        canvas.drawPath(
          Path()
            ..moveTo(31, 38)
            ..cubicTo(30, 20, 42, 15, 50, 15)
            ..cubicTo(58, 15, 70, 20, 69, 38)
            ..close(),
          _fill(colour),
        );
        canvas.drawPath(
          Path()
            ..moveTo(30, 38.5)
            ..quadraticBezierTo(50, 32, 69, 37)
            ..quadraticBezierTo(80, 38, 83, 41.5)
            ..quadraticBezierTo(66, 40.5, 50, 40)
            ..quadraticBezierTo(38, 40, 30, 41.5)
            ..close(),
          _fill(dark),
        );
        canvas.drawCircle(const Offset(50, 15.5), 1.8, _fill(dark));
      case 2: // headband
        canvas.drawPath(
          Path()
            ..moveTo(31, 37)
            ..quadraticBezierTo(50, 28.5, 69, 37)
            ..lineTo(69.4, 42)
            ..quadraticBezierTo(50, 33.5, 30.6, 42)
            ..close(),
          _fill(colour),
        );
      case 3: // beanie
        canvas.drawPath(
          Path()
            ..moveTo(30, 40)
            ..cubicTo(29, 18, 40, 13, 50, 13)
            ..cubicTo(60, 13, 71, 18, 70, 40)
            ..close(),
          _fill(colour),
        );
        canvas.drawRRect(RRect.fromLTRBR(28.5, 33, 71.5, 41.5, const Radius.circular(4)), _fill(dark));
        canvas.drawCircle(const Offset(50, 11), 4.2, _fill(_tint(colour, .35)));
    }
  }

  @override
  bool shouldRepaint(covariant AvatarPainter oldDelegate) => oldDelegate.spec != spec;
}
''')

(ROOT/'lib/screens/avatar_editor_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../avatar.dart';

/// Design your avatar: a live preview, the parts, and their choices.
class AvatarEditorScreen extends StatefulWidget {
  const AvatarEditorScreen({super.key});

  @override
  State<AvatarEditorScreen> createState() => _AvatarEditorScreenState();
}

class _AvatarEditorScreenState extends State<AvatarEditorScreen> {
  late AvatarSpec _spec = AvatarController.instance.spec ?? AvatarSpec();
  AvatarPart _part = avatarParts.first;

  Future<void> _save() async {
    await AvatarController.instance.save(_spec);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Avatar saved')));
    Navigator.pop(context);
  }

  Future<void> _useInitials() async {
    await AvatarController.instance.clear();
    if (mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final part = _part;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Your avatar'),
        actions: [
          IconButton(
            tooltip: 'Randomise',
            onPressed: () => setState(() => _spec = AvatarSpec.random()),
            icon: const Icon(Icons.casino_outlined),
          ),
        ],
      ),
      body: Column(
        children: [
          const SizedBox(height: 8),
          Semantics(
            image: true,
            label: 'Your avatar preview',
            child: AvatarImage(spec: _spec, size: 168),
          ),
          const SizedBox(height: 12),
          SizedBox(
            height: 44,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              children: [
                for (final p in avatarParts)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: ChoiceChip(
                      label: Text(p.name),
                      selected: part == p,
                      onSelected: (_) => setState(() => _part = p),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: GridView.count(
              crossAxisCount: 4,
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
              mainAxisSpacing: 10,
              crossAxisSpacing: 10,
              childAspectRatio: .82,
              children: [
                for (var i = 0; i < part.options.length; i++)
                  _OptionTile(
                    label: part.options[i],
                    selected: _spec[part.key] == i,
                    onTap: () => setState(() => _spec = _spec.withPart(part.key, i)),
                    child: part.colours != null
                        ? Container(
                            decoration: BoxDecoration(
                              color: part.colours![i],
                              shape: BoxShape.circle,
                              border: Border.all(color: scheme.outline),
                            ),
                          )
                        : AvatarImage(spec: _spec.withPart(part.key, i), size: 64),
                  ),
              ],
            ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
              child: Row(
                children: [
                  if (AvatarController.instance.spec != null)
                    TextButton(onPressed: _useInitials, child: const Text('Use initials instead')),
                  const Spacer(),
                  FilledButton.icon(
                    onPressed: _save,
                    icon: const Icon(Icons.check_rounded),
                    label: const Text('Save avatar'),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _OptionTile extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;
  final Widget child;

  const _OptionTile({required this.label, required this.selected, required this.onTap, required this.child});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Semantics(
      button: true,
      selected: selected,
      label: label,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Container(
          padding: const EdgeInsets.all(6),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: selected ? scheme.primary : scheme.outline, width: selected ? 3 : 1),
          ),
          child: ExcludeSemantics(
            child: Column(
              children: [
                Expanded(child: Center(child: AspectRatio(aspectRatio: 1, child: child))),
                const SizedBox(height: 4),
                Text(label, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
''')

# --- Show it on Home and the account screen --------------------------------------------------
home = 'lib/screens/home_screen.dart'
patch(home, "import '../app_store.dart';\n", "import '../app_store.dart';\nimport '../avatar.dart';\n")
patch(home, '''          child: CircleAvatar(
            radius: 20,
            backgroundColor: context.tone(0xFF087B55),
            child: Text(
              initials,
              style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800),
            ),
          ),''', '''          child: UserAvatarBadge(
            initials: initials,
            radius: 20,
            initialsBackground: context.tone(0xFF087B55),
          ),''')

account = 'lib/screens/account_screen.dart'
patch(account, "import '../app_store.dart';\n", "import '../app_store.dart';\nimport '../avatar.dart';\nimport 'avatar_editor_screen.dart';\n")
patch(account, '''          Center(
            child: CircleAvatar(
              radius: 38,
              backgroundColor: context.tone(0xFF087B55),
              child: Text(
                profile.initials,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 26,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ),
          ),''', '''          Center(
            child: UserAvatarBadge(
              initials: profile.initials,
              radius: 44,
              initialsBackground: context.tone(0xFF087B55),
            ),
          ),
          Center(
            child: TextButton.icon(
              onPressed: () => Navigator.push(
                context,
                MaterialPageRoute<void>(builder: (_) => const AvatarEditorScreen()),
              ),
              icon: const Icon(Icons.face_retouching_natural_rounded),
              label: ListenableBuilder(
                listenable: AvatarController.instance,
                builder: (context, _) => Text(
                  AvatarController.instance.spec == null ? 'Design your avatar' : 'Edit your avatar',
                ),
              ),
            ),
          ),''')

main = 'lib/main.dart'
patch(main, "import 'appearance.dart';\n", "import 'appearance.dart';\nimport 'avatar.dart';\n")
patch(main, '  await AppearanceController.instance.load();\n',
      '  await AppearanceController.instance.load();\n  await AvatarController.instance.load();\n')

store = 'lib/app_store.dart'
patch(store, "import 'app_database.dart';\n", "import 'app_database.dart';\nimport 'avatar.dart';\n")
patch(store, '''  Future<void> reset() async {
    await db.clearAll();
''', '''  Future<void> reset() async {
    await db.clearAll();
    await AvatarController.instance.clear();
''')

(ROOT/'test/avatar_test.dart').write_text(r"""import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/avatar.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/account_screen.dart';
import 'package:muscletrack_t2d/screens/avatar_editor_screen.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _MemoryDb extends AppDatabase {
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'Sam Lee', age: 30, gender: 'Others');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
  @override
  Future<void> clearAll() async {}
}

void _paint(AvatarSpec spec) {
  final recorder = ui.PictureRecorder();
  AvatarPainter(spec).paint(Canvas(recorder), const Size(100, 100));
  recorder.endRecording().dispose();
}

void main() {
  final avatar = AvatarController.instance;
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await avatar.clear();
  });

  test('every choice of every part draws', () {
    for (final part in avatarParts) {
      for (var i = 0; i < part.options.length; i++) {
        _paint(AvatarSpec().withPart(part.key, i));
      }
    }
    final r = math.Random(7);
    for (var i = 0; i < 200; i++) {
      _paint(AvatarSpec.random(r));
    }
  });

  test('choices are kept in range and saved as JSON', () async {
    final spec = AvatarSpec({'hair': 99, 'skin': 4});
    expect(spec['hair'], avatarParts.firstWhere((p) => p.key == 'hair').options.length - 1);
    expect(spec['skin'], 4);
    expect(AvatarSpec.fromJson(spec.toJson()), spec);
    expect(AvatarSpec.fromJson('nonsense'), isNull);

    await avatar.save(spec.withPart('glasses', 3));
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getString('muscletrack_avatar'), isNotNull);
    avatar.spec = null;
    await avatar.load();
    expect(avatar.spec?['glasses'], 3);
  });

  testWidgets('design an avatar from the account screen', (tester) async {
    tester.view.physicalSize = const Size(1200, 2800);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await tester.pumpWidget(MaterialApp(home: AccountScreen(store: store)));
    await tester.pump();
    expect(find.text('SL'), findsOneWidget); // initials until an avatar is designed

    await tester.tap(find.text('Design your avatar'));
    await tester.pumpAndSettle();
    expect(find.byType(AvatarEditorScreen), findsOneWidget);
    await tester.tap(find.widgetWithText(ChoiceChip, 'Hair'));
    await tester.pump();
    await tester.tap(find.byWidgetPredicate((w) => w is Semantics && w.properties.label == 'Curly'));
    await tester.pump();
    // Later parts are further along the row of chips.
    await tester.scrollUntilVisible(find.widgetWithText(ChoiceChip, 'Glasses'), 120,
        scrollable: find.byWidgetPredicate((w) => w is Scrollable && w.axisDirection == AxisDirection.right));
    await tester.ensureVisible(find.widgetWithText(ChoiceChip, 'Glasses'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ChoiceChip, 'Glasses'));
    await tester.pump();
    await tester.tap(find.byWidgetPredicate((w) => w is Semantics && w.properties.label == 'Round'));
    await tester.pump();
    await tester.tap(find.text('Save avatar'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pumpAndSettle();

    expect(avatar.spec?['hair'], 4);
    expect(avatar.spec?['glasses'], 1);
    expect(find.text('SL'), findsNothing);
    expect(find.byType(AvatarImage), findsOneWidget);
    expect(find.text('Edit your avatar'), findsOneWidget);

    // Back to initials (after the "Avatar saved" message has gone).
    tester.state<ScaffoldMessengerState>(find.byType(ScaffoldMessenger)).removeCurrentSnackBar();
    await tester.pumpAndSettle();
    await tester.tap(find.text('Edit your avatar'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Use initials instead'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pumpAndSettle();
    expect(avatar.spec, isNull);
    expect(find.text('SL'), findsOneWidget);
  });

  testWidgets('Randomise changes the preview', (tester) async {
    tester.view.physicalSize = const Size(1200, 2800);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(const MaterialApp(home: AvatarEditorScreen()));
    final before = tester.widget<AvatarImage>(find.byType(AvatarImage).first).spec;
    var changed = false;
    for (var i = 0; i < 5 && !changed; i++) {
      await tester.tap(find.byTooltip('Randomise'));
      await tester.pump();
      changed = tester.widget<AvatarImage>(find.byType(AvatarImage).first).spec != before;
    }
    expect(changed, isTrue);
  });

  test('deleting all app data removes the avatar', () async {
    await avatar.save(AvatarSpec());
    final store = AppStore(_MemoryDb());
    await store.reset();
    expect(avatar.spec, isNull);
  });
}
""")

print('Applied v0.3.13 avatar')
