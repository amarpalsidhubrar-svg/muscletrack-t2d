#!/usr/bin/env python3
"""v0.3.13: design your own avatar.

- Your account > "Design your avatar" opens an editor with a live preview
  and two kinds of avatar:
  - 3D portrait: 50 3D cartoon portraits (25 men, 25 women) filtered by
    men / women and hairstyle (short, buzz & bald, wavy, curly, long, tied
    up, braids & locs, cap or scarf), with skin, hair and eye colour you can
    change. The recolouring keeps the picture's shading (see
    tool/avatars3d/README.md for how the masks were made).
  - Drawn: skin tone, face shape, hair style and colour, eyes, eyebrows,
    mouth, facial hair, glasses, headwear, outfit and its colour, and
    background, shown as little previews of your avatar.
  Randomise picks a look.
- The avatar replaces the initials at the top of Home and on the account
  screen ("Use initials instead" goes back). It is saved on the device
  (removed with all app data).

Run after tool/apply_morning_reminder_v0313.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

for n in range(1, 51):
    for kind in 'pm':
        if not (ROOT/f'assets/avatars3d/{kind}{n:02d}.webp').exists():
            raise SystemExit(f'assets/avatars3d/{kind}{n:02d}.webp is missing')


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


(ROOT/'lib/avatar_portraits.dart').write_text(r'''import 'dart:async';
import 'dart:collection';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// A colour in CIELAB (D65). The 3D portraits are recoloured in Lab so the
/// shading of the original picture is kept.
class Lab {
  final double l, a, b;
  const Lab(this.l, this.a, this.b);

  double get chroma => math.sqrt(a * a + b * b);

  Color get color {
    final rgb = labToRgb(l, a, b);
    return Color.fromARGB(255, rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255);
  }
}

/// A named colour choice for the 3D portraits.
class PortraitColour {
  final String name;
  final Lab lab;
  const PortraitColour(this.name, this.lab);
}

const portraitSkinTones = [
  PortraitColour('Porcelain', Lab(84, 14, 22)),
  PortraitColour('Fair', Lab(78, 18, 28)),
  PortraitColour('Light', Lab(73, 24, 33)),
  PortraitColour('Medium', Lab(66, 27, 37)),
  PortraitColour('Tan', Lab(59, 29, 39)),
  PortraitColour('Brown', Lab(51, 27, 33)),
  PortraitColour('Dark brown', Lab(43, 24, 28)),
  PortraitColour('Deep', Lab(35, 19, 21)),
];

const portraitHairColours = [
  PortraitColour('Black', Lab(8, 1, 0)),
  PortraitColour('Dark brown', Lab(18, 8, 9)),
  PortraitColour('Brown', Lab(30, 13, 19)),
  PortraitColour('Light brown', Lab(45, 13, 25)),
  PortraitColour('Auburn', Lab(32, 27, 25)),
  PortraitColour('Ginger', Lab(47, 33, 45)),
  PortraitColour('Blonde', Lab(72, 8, 40)),
  PortraitColour('Platinum', Lab(88, 2, 12)),
  PortraitColour('Grey', Lab(62, 0, 2)),
  PortraitColour('Blue', Lab(45, -2, -45)),
  PortraitColour('Pink', Lab(62, 45, -5)),
  PortraitColour('Purple', Lab(35, 35, -38)),
];

const portraitEyeColours = [
  PortraitColour('Dark brown', Lab(22, 10, 18)),
  PortraitColour('Brown', Lab(35, 14, 30)),
  PortraitColour('Hazel', Lab(45, 6, 32)),
  PortraitColour('Amber', Lab(55, 14, 50)),
  PortraitColour('Green', Lab(52, -32, 30)),
  PortraitColour('Blue', Lab(55, -6, -38)),
  PortraitColour('Grey', Lab(58, -3, -8)),
];

enum Hairstyle { short, buzz, wavy, curly, long, tied, braids, covered }

extension HairstyleLabel on Hairstyle {
  String get label => switch (this) {
        Hairstyle.short => 'Short',
        Hairstyle.buzz => 'Buzz & bald',
        Hairstyle.wavy => 'Wavy',
        Hairstyle.curly => 'Curly',
        Hairstyle.long => 'Long',
        Hairstyle.tied => 'Tied up',
        Hairstyle.braids => 'Braids & locs',
        Hairstyle.covered => 'Cap or scarf',
      };
}

/// One of the 50 3D cartoon portraits, with the original colours of its
/// skin, hair and eyes (the medians the recolouring starts from).
class Portrait {
  final int number;
  final bool woman;
  final List<Hairstyle> hair;
  final Lab skin;
  final Lab hairColour;
  final Lab eyes;

  /// The hair is under a headscarf, so hair colour has nothing to change.
  final bool hairCovered;

  const Portrait(this.number, this.woman, this.hair, this.skin, this.hairColour, this.eyes,
      {this.hairCovered = false});

  String get _n => number.toString().padLeft(2, '0');
  String get imageAsset => 'assets/avatars3d/p$_n.webp';
  String get maskAsset => 'assets/avatars3d/m$_n.webp';

  String get description =>
      '${woman ? 'Woman' : 'Man'}, ${hair.map((h) => h.label.toLowerCase()).join(', ')}';
}

/// 25 men (1-25) then 25 women (26-50).
const portraits = [
  Portrait(1, false, [Hairstyle.short, Hairstyle.wavy], Lab(76.3, 21.4, 30.4), Lab(19.1, 10.3, 12.0), Lab(4.8, 3.2, 3.4)),
  Portrait(2, false, [Hairstyle.short, Hairstyle.curly], Lab(48.9, 25.3, 26.1), Lab(3.6, 0.9, -1.4), Lab(5.8, 4.1, 3.1)),
  Portrait(3, false, [Hairstyle.short, Hairstyle.wavy], Lab(76.7, 20.7, 29.4), Lab(3.9, 1.2, -1.8), Lab(8.7, 5.5, 2.1)),
  Portrait(4, false, [Hairstyle.short, Hairstyle.wavy], Lab(70.5, 25.1, 37.3), Lab(6.4, 4.4, 2.3), Lab(7.9, 4.8, 4.8)),
  Portrait(5, false, [Hairstyle.short], Lab(76.0, 23.9, 31.6), Lab(53.3, 14.3, 29.1), Lab(5.9, 2.1, 2.0)),
  Portrait(6, false, [Hairstyle.buzz], Lab(49.4, 26.2, 28.4), Lab(14.9, 4.1, -9.5), Lab(3.0, 0.8, 0.4)),
  Portrait(7, false, [Hairstyle.short, Hairstyle.curly], Lab(72.0, 27.7, 36.9), Lab(3.0, 1.4, -0.1), Lab(5.3, 1.2, 2.5)),
  Portrait(8, false, [Hairstyle.buzz], Lab(78.6, 20.1, 33.6), Lab(19.1, 4.8, 2.1), Lab(4.0, 3.1, 1.5)),
  Portrait(9, false, [Hairstyle.short], Lab(80.0, 20.2, 19.6), Lab(37.0, 30.3, 38.5), Lab(7.1, 2.9, 1.2)),
  Portrait(10, false, [Hairstyle.covered], Lab(73.8, 25.3, 40.5), Lab(1.7, 0.9, 0.7), Lab(4.1, 2.0, 1.6)),
  Portrait(11, false, [Hairstyle.braids, Hairstyle.long], Lab(50.0, 26.5, 30.9), Lab(3.0, 0.7, -1.0), Lab(6.3, 1.6, 0.1)),
  Portrait(12, false, [Hairstyle.short, Hairstyle.curly], Lab(72.6, 22.5, 30.3), Lab(11.6, 8.9, 9.1), Lab(7.1, 3.2, 2.1)),
  Portrait(13, false, [Hairstyle.short], Lab(72.7, 28.0, 37.5), Lab(2.9, 0.8, -0.4), Lab(4.9, 4.2, 3.9)),
  Portrait(14, false, [Hairstyle.buzz], Lab(66.1, 29.1, 35.4), Lab(5.1, 2.4, 2.4), Lab(4.8, 3.3, 2.6)),
  Portrait(15, false, [Hairstyle.short, Hairstyle.curly], Lab(58.6, 29.5, 36.6), Lab(8.0, 2.2, -1.4), Lab(5.3, 3.3, 2.7)),
  Portrait(16, false, [Hairstyle.short, Hairstyle.wavy], Lab(73.2, 24.3, 36.9), Lab(3.4, 1.1, -0.7), Lab(7.2, 2.9, 3.5)),
  Portrait(17, false, [Hairstyle.short, Hairstyle.curly], Lab(74.2, 25.4, 29.5), Lab(57.4, 12.2, 23.5), Lab(5.5, 2.7, 0.6)),
  Portrait(18, false, [Hairstyle.braids], Lab(50.7, 27.9, 32.5), Lab(17.1, 4.1, -4.2), Lab(4.2, 1.6, 1.6)),
  Portrait(19, false, [Hairstyle.short], Lab(75.0, 23.3, 37.6), Lab(5.1, 1.5, -0.3), Lab(7.1, 4.1, 3.2)),
  Portrait(20, false, [Hairstyle.short, Hairstyle.wavy], Lab(76.7, 21.7, 29.0), Lab(5.6, 2.1, -1.2), Lab(4.4, 2.5, 1.0)),
  Portrait(21, false, [Hairstyle.buzz], Lab(53.6, 27.2, 32.6), Lab(18.7, 3.3, -7.3), Lab(6.7, 2.0, 1.3)),
  Portrait(22, false, [Hairstyle.short, Hairstyle.curly], Lab(74.5, 23.6, 34.5), Lab(10.5, 6.3, 6.4), Lab(6.0, 2.3, 1.5)),
  Portrait(23, false, [Hairstyle.short, Hairstyle.wavy], Lab(68.6, 26.4, 38.0), Lab(3.9, 1.2, -0.8), Lab(6.3, 2.3, 2.7)),
  Portrait(24, false, [Hairstyle.short, Hairstyle.wavy], Lab(75.6, 22.4, 32.9), Lab(5.2, 1.9, 0.0), Lab(4.4, 3.0, 1.6)),
  Portrait(25, false, [Hairstyle.short, Hairstyle.curly], Lab(70.6, 28.9, 39.1), Lab(10.3, 6.6, 4.8), Lab(8.2, 7.2, 5.3)),
  Portrait(26, true, [Hairstyle.long, Hairstyle.curly], Lab(70.8, 27.9, 42.1), Lab(6.3, 5.0, 3.9), Lab(5.1, 1.1, 0.5)),
  Portrait(27, true, [Hairstyle.tied], Lab(73.3, 25.9, 31.6), Lab(62.7, 13.3, 26.4), Lab(3.5, 1.6, 0.7)),
  Portrait(28, true, [Hairstyle.long], Lab(76.0, 22.8, 35.3), Lab(8.1, 4.8, 3.3), Lab(3.4, 1.0, 0.4)),
  Portrait(29, true, [Hairstyle.braids, Hairstyle.long], Lab(62.2, 30.6, 38.4), Lab(18.3, 4.7, 0.1), Lab(2.8, 0.5, 0.2)),
  Portrait(30, true, [Hairstyle.covered], Lab(75.5, 24.5, 33.7), Lab(20.0, 0.0, 0.0), Lab(4.8, 2.2, 1.0), hairCovered: true),
  Portrait(31, true, [Hairstyle.long, Hairstyle.wavy], Lab(77.8, 22.9, 27.2), Lab(36.8, 32.7, 42.2), Lab(8.8, 1.9, 0.5)),
  Portrait(32, true, [Hairstyle.tied, Hairstyle.curly], Lab(71.8, 26.7, 38.9), Lab(8.8, 2.4, -3.7), Lab(2.7, 0.9, 0.6)),
  Portrait(33, true, [Hairstyle.curly], Lab(60.7, 30.2, 42.5), Lab(4.1, 3.2, 1.9), Lab(7.0, 1.8, 1.7)),
  Portrait(34, true, [Hairstyle.tied], Lab(69.5, 28.3, 31.7), Lab(13.9, 7.4, 1.2), Lab(6.6, 3.6, 3.2)),
  Portrait(35, true, [Hairstyle.long, Hairstyle.wavy], Lab(72.1, 26.5, 40.0), Lab(12.0, 8.5, 7.0), Lab(5.8, 0.5, 0.1)),
  Portrait(36, true, [Hairstyle.buzz, Hairstyle.short], Lab(48.5, 26.8, 30.9), Lab(91.8, 2.4, 17.5), Lab(3.2, 1.2, 0.7)),
  Portrait(37, true, [Hairstyle.tied], Lab(71.9, 26.8, 30.6), Lab(18.6, 11.0, 8.3), Lab(3.7, 1.0, 0.4)),
  Portrait(38, true, [Hairstyle.braids], Lab(79.2, 21.0, 27.1), Lab(5.8, 2.8, 0.1), Lab(2.8, 1.4, 0.4)),
  Portrait(39, true, [Hairstyle.long, Hairstyle.wavy], Lab(71.9, 27.7, 39.0), Lab(70.3, 13.7, 31.0), Lab(4.0, 0.4, 1.0)),
  Portrait(40, true, [Hairstyle.long, Hairstyle.wavy], Lab(69.8, 28.3, 37.5), Lab(3.8, 3.1, 0.8), Lab(2.6, 0.7, 0.5)),
  Portrait(41, true, [Hairstyle.long, Hairstyle.curly], Lab(66.4, 27.7, 38.6), Lab(3.1, 0.7, -0.4), Lab(5.6, 1.3, 1.6)),
  Portrait(42, true, [Hairstyle.long, Hairstyle.wavy], Lab(73.9, 25.1, 27.8), Lab(17.7, 19.1, -5.6), Lab(5.1, 1.5, 0.8)),
  Portrait(43, true, [Hairstyle.tied], Lab(74.9, 24.8, 28.1), Lab(18.7, 8.2, 6.2), Lab(6.0, 1.2, 0.2)),
  Portrait(44, true, [Hairstyle.braids, Hairstyle.tied], Lab(70.6, 27.3, 37.6), Lab(6.6, 2.0, -2.6), Lab(6.4, 1.6, 1.2)),
  Portrait(45, true, [Hairstyle.buzz], Lab(70.0, 27.4, 39.6), Lab(86.7, 6.4, 13.4), Lab(6.6, 1.1, 1.6)),
  Portrait(46, true, [Hairstyle.long, Hairstyle.wavy], Lab(70.8, 28.2, 38.2), Lab(11.7, 10.4, 10.4), Lab(8.1, 3.0, 2.4)),
  Portrait(47, true, [Hairstyle.long, Hairstyle.curly], Lab(68.9, 28.9, 39.1), Lab(14.1, 11.2, 12.5), Lab(7.6, 1.3, 1.1)),
  Portrait(48, true, [Hairstyle.tied], Lab(52.5, 28.0, 34.1), Lab(7.7, 2.3, -1.1), Lab(3.8, 0.8, 0.5)),
  Portrait(49, true, [Hairstyle.long], Lab(77.0, 22.4, 32.8), Lab(5.1, 2.9, 1.4), Lab(3.7, 1.4, 0.6)),
  Portrait(50, true, [Hairstyle.curly], Lab(73.2, 26.4, 27.8), Lab(5.6, 5.0, 3.4), Lab(4.7, 2.0, 0.3)),
];

// --- Colour maths (the same formulas as tool/avatars3d/colour.py) ----------------------

final Float64List _toLinear = Float64List.fromList([
  for (var i = 0; i < 256; i++)
    i / 255 <= 0.04045 ? i / 255 / 12.92 : math.pow((i / 255 + 0.055) / 1.055, 2.4).toDouble(),
]);

double _f(double t) => t > 0.008856 ? math.pow(t, 1 / 3).toDouble() : 7.787 * t + 16 / 116;
double _fi(double t) => t > 0.206893 ? t * t * t : (t - 16 / 116) / 7.787;

int _to8(double c) {
  if (c <= 0) return 0;
  if (c >= 1) return 255;
  final s = c <= 0.0031308 ? c * 12.92 : 1.055 * math.pow(c, 1 / 2.4) - 0.055;
  return (s * 255 + 0.5).floor().clamp(0, 255);
}

/// 8-bit sRGB to Lab, written into [out].
void rgbToLab(int r, int g, int b, Float64List out) {
  final lr = _toLinear[r], lg = _toLinear[g], lb = _toLinear[b];
  final x = (0.4124564 * lr + 0.3575761 * lg + 0.1804375 * lb) / 0.95047;
  final y = 0.2126729 * lr + 0.7151522 * lg + 0.0721750 * lb;
  final z = (0.0193339 * lr + 0.1191920 * lg + 0.9503041 * lb) / 1.08883;
  final fx = _f(x), fy = _f(y), fz = _f(z);
  out[0] = 116 * fy - 16;
  out[1] = 500 * (fx - fy);
  out[2] = 200 * (fy - fz);
}

/// Lab to 8-bit sRGB packed as 0xRRGGBB.
int labToRgb(double l, double a, double b) {
  final fy = (l + 16) / 116;
  final x = _fi(fy + a / 500) * 0.95047;
  final y = _fi(fy);
  final z = _fi(fy - b / 200) * 1.08883;
  final r = _to8(3.2404542 * x - 1.5371385 * y - 0.4985314 * z);
  final g = _to8(-0.9692660 * x + 1.8760108 * y + 0.0415560 * z);
  final bl = _to8(0.0556434 * x - 0.2040259 * y + 1.0572252 * z);
  return r << 16 | g << 8 | bl;
}

double _smooth(double x, double a, double b) {
  final t = ((x - a) / (b - a)).clamp(0.0, 1.0);
  return t * t * (3 - 2 * t);
}

class _Region {
  final int channel;
  final Lab from;
  final Lab to;
  final bool skin;
  final bool hair;
  late final double _dl = to.l - from.l;
  late final double _cos, _sin, _scale, _w, _rc2;

  _Region(this.channel, this.from, this.to, {this.skin = false, this.hair = false}) {
    final ang = math.atan2(to.b, to.a) - math.atan2(from.b, from.a);
    _cos = math.cos(ang);
    _sin = math.sin(ang);
    _scale = to.chroma / math.max(from.chroma, 1e-6);
    _w = _smooth(from.chroma, 12, 22);
    _rc2 = math.max(from.chroma * from.chroma, 1e-6);
  }

  /// Moves [lab] towards the new colour by the coverage [m] (0-1);
  /// [skinCover] is how much of the pixel is skin.
  void apply(Float64List lab, double m, double skinCover) {
    final l = lab[0], a = lab[1], b = lab[2];
    var nl = l + _dl;
    if (hair) nl += _smooth(m, .85, 1) * (nl - to.l) * .6 * (_dl / 60).clamp(0.0, 1.0);
    nl = nl.clamp(0.0, 100.0);
    double na, nb;
    if (skin) {
      // Skin always has a clear hue: rotate it and scale its chroma.
      na = (a * _cos - b * _sin) * _scale;
      nb = (a * _sin + b * _cos) * _scale;
    } else {
      // Hair and eyes: how much of the original hue the pixel has, or (for
      // near-grey originals like black hair) its lightness.
      final par = ((a * from.a + b * from.b) / _rc2).clamp(0.0, 1.5);
      final q = (nl / math.max(to.l, 1)).clamp(0.0, 1.0) * (1 - .6 * _smooth(nl, 85, 100));
      final p = _w * par + (1 - _w) * q;
      var ta = to.a;
      // Hair over skin (beards, stubble, the hairline) reads warmer.
      if (hair && to.b > 0) ta += .25 * to.b * _smooth(skinCover, 0, .3);
      na = ta * p;
      nb = to.b * p;
    }
    lab[0] = l + m * (nl - l);
    lab[1] = a + m * (na - a);
    lab[2] = b + m * (nb - b);
  }
}

/// Recolours a portrait. [rgba] is the picture and [mask] its masks (red =
/// skin, green = hair, blue = eyes coverage), both RGBA bytes of the same
/// size. Null colours stay as they are.
Uint8List recolourPortrait(Uint8List rgba, Uint8List mask, Portrait p,
    {Lab? skin, Lab? hair, Lab? eyes}) {
  final out = Uint8List.fromList(rgba);
  final regions = [
    if (skin != null) _Region(0, p.skin, skin, skin: true),
    if (hair != null && !p.hairCovered) _Region(1, p.hairColour, hair, hair: true),
    if (eyes != null) _Region(2, p.eyes, eyes),
  ];
  if (regions.isEmpty) return out;
  final lab = Float64List(3);
  for (var i = 0; i + 3 < out.length && i + 3 < mask.length; i += 4) {
    var touched = false;
    for (final r in regions) {
      if (mask[i + r.channel] != 0) {
        touched = true;
        break;
      }
    }
    if (!touched) continue;
    rgbToLab(out[i], out[i + 1], out[i + 2], lab);
    for (final r in regions) {
      final m = mask[i + r.channel];
      if (m != 0) r.apply(lab, m / 255, mask[i] / 255);
    }
    final rgb = labToRgb(lab[0], lab[1], lab[2]);
    out[i] = rgb >> 16 & 255;
    out[i + 1] = rgb >> 8 & 255;
    out[i + 2] = rgb & 255;
  }
  return out;
}

// --- Loading and caching -----------------------------------------------------------

/// Which portrait and colours to show. Colour indexes are 0 for the
/// portrait's own colour, then 1.. into the palettes above.
@immutable
class PortraitLook {
  final int portrait;
  final int skin;
  final int hair;
  final int eyes;

  const PortraitLook(this.portrait, {this.skin = 0, this.hair = 0, this.eyes = 0});

  Portrait get data => portraits[portrait.clamp(0, portraits.length - 1)];

  static Lab? _pick(List<PortraitColour> palette, int i) =>
      i <= 0 || i > palette.length ? null : palette[i - 1].lab;

  Lab? get skinLab => _pick(portraitSkinTones, skin);
  Lab? get hairLab => _pick(portraitHairColours, hair);
  Lab? get eyesLab => _pick(portraitEyeColours, eyes);

  bool get isOriginal => skinLab == null && (hairLab == null || data.hairCovered) && eyesLab == null;

  String get key => '$portrait/$skin/${data.hairCovered ? 0 : hair}/$eyes';

  @override
  bool operator ==(Object other) => other is PortraitLook && other.key == key;

  @override
  int get hashCode => key.hashCode;
}

class _Pixels {
  final ui.Image image;
  final Uint8List rgba;
  final Uint8List mask;
  _Pixels(this.image, this.rgba, this.mask);
}

class _Job {
  final Uint8List rgba, mask;
  final int portrait;
  final Lab? skin, hair, eyes;
  _Job(this.rgba, this.mask, this.portrait, this.skin, this.hair, this.eyes);
}

Uint8List _runJob(_Job j) =>
    recolourPortrait(j.rgba, j.mask, portraits[j.portrait], skin: j.skin, hair: j.hair, eyes: j.eyes);

/// Decodes portraits and keeps the recent recoloured ones.
class PortraitRenderer {
  PortraitRenderer._();

  static final _pixels = LinkedHashMap<int, Future<_Pixels>>();
  static final _images = LinkedHashMap<String, ui.Image>();
  static final _pending = <String, Future<ui.Image>>{};

  /// Forgets everything (tests start each case fresh).
  @visibleForTesting
  static void reset() {
    _pixels.clear();
    _images.clear();
    _pending.clear();
  }

  /// The finished picture if it is ready.
  static ui.Image? cached(PortraitLook look) {
    final image = _images.remove(look.key);
    if (image != null) _images[look.key] = image; // most recent last
    return image;
  }

  static Future<ui.Image> render(PortraitLook look) {
    final hit = cached(look);
    if (hit != null) return SynchronousFuture(hit);
    return _pending.putIfAbsent(look.key, () async {
      try {
        final image = await _render(look);
        _images[look.key] = image;
        while (_images.length > 16) {
          _images.remove(_images.keys.first);
        }
        return image;
      } finally {
        _pending.remove(look.key);
      }
    });
  }

  static Future<ui.Image> _decode(String asset) async {
    final data = await rootBundle.load(asset);
    final codec = await ui.instantiateImageCodec(data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes));
    final frame = await codec.getNextFrame();
    codec.dispose();
    return frame.image;
  }

  static Future<_Pixels> _load(int index) {
    final hit = _pixels.remove(index);
    if (hit != null) {
      _pixels[index] = hit;
      return hit;
    }
    final future = () async {
      final p = portraits[index];
      final image = await _decode(p.imageAsset);
      final mask = await _decode(p.maskAsset);
      final rgba = await image.toByteData(format: ui.ImageByteFormat.rawRgba);
      final maskRgba = await mask.toByteData(format: ui.ImageByteFormat.rawRgba);
      mask.dispose();
      return _Pixels(image, rgba!.buffer.asUint8List(), maskRgba!.buffer.asUint8List());
    }();
    _pixels[index] = future;
    while (_pixels.length > 6) {
      _pixels.remove(_pixels.keys.first);
    }
    // A failed load is not kept, so it is tried again next time.
    future.then((_) {}, onError: (Object _) {
      _pixels.remove(index);
    });
    return future;
  }

  static Future<ui.Image> _render(PortraitLook look) async {
    final index = look.portrait.clamp(0, portraits.length - 1);
    final px = await _load(index);
    if (look.isOriginal) return px.image;
    final job = _Job(px.rgba, px.mask, index, look.skinLab, look.hairLab, look.eyesLab);
    // Recolouring takes a moment, so do it off the UI thread.
    final out = await compute(_runJob, job);
    final completer = Completer<ui.Image>();
    ui.decodeImageFromPixels(out, px.image.width, px.image.height, ui.PixelFormat.rgba8888, completer.complete);
    return completer.future;
  }
}

/// A 3D portrait avatar in a circle.
class PortraitAvatarImage extends StatefulWidget {
  final PortraitLook look;
  final double size;

  const PortraitAvatarImage({super.key, required this.look, required this.size});

  @override
  State<PortraitAvatarImage> createState() => _PortraitAvatarImageState();
}

class _PortraitAvatarImageState extends State<PortraitAvatarImage> {
  ui.Image? _image;

  @override
  void initState() {
    super.initState();
    _resolve();
  }

  @override
  void didUpdateWidget(covariant PortraitAvatarImage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.look != widget.look) _resolve();
  }

  void _resolve() {
    final look = widget.look;
    final hit = PortraitRenderer.cached(look);
    if (hit != null) {
      _image = hit;
      return;
    }
    // Keep showing the previous picture until the new one is ready.
    PortraitRenderer.render(look).then((image) {
      if (mounted && widget.look == look) setState(() => _image = image);
    }, onError: (Object _) {});
  }

  @override
  Widget build(BuildContext context) => SizedBox.square(
        dimension: widget.size,
        child: ClipOval(
          child: _image == null
              ? const ColoredBox(color: Color(0xFF2C3650))
              : RawImage(image: _image, fit: BoxFit.cover, filterQuality: FilterQuality.medium),
        ),
      );
}
''')

(ROOT/'lib/avatar.dart').write_text(r'''import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'avatar_portraits.dart';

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

/// The 3D portrait settings and how many choices each has: style (0 drawn,
/// 1 3D portrait), which portrait, and its skin, hair and eye colours (0 is
/// the portrait's own colour).
final portraitSettings = {
  'style': 2,
  'portrait': portraits.length,
  'pSkin': portraitSkinTones.length + 1,
  'pHair': portraitHairColours.length + 1,
  'pEyes': portraitEyeColours.length + 1,
};

/// The choice for each part, by index into [AvatarPart.options], plus the
/// [portraitSettings].
class AvatarSpec {
  final Map<String, int> values;

  const AvatarSpec._(this.values);

  static const _defaults = {
    'skin': 1, 'face': 0, 'hair': 2, 'hairColour': 1, 'eyes': 0, 'brows': 0, 'mouth': 0,
    'facialHair': 0, 'glasses': 0, 'headwear': 0, 'outfit': 0, 'outfitColour': 0, 'background': 0,
    'style': 1, 'portrait': 0, 'pSkin': 0, 'pHair': 0, 'pEyes': 0,
  };

  static final _keys = [for (final p in avatarParts) p.key, ...portraitSettings.keys];

  factory AvatarSpec([Map<String, int> values = const {}]) {
    final v = <String, int>{};
    for (final part in avatarParts) {
      final n = values[part.key] ?? _defaults[part.key]!;
      v[part.key] = n.clamp(0, part.options.length - 1);
    }
    for (final e in portraitSettings.entries) {
      final n = values[e.key] ?? _defaults[e.key]!;
      v[e.key] = n.clamp(0, e.value - 1);
    }
    return AvatarSpec._(Map.unmodifiable(v));
  }

  int operator [](String key) => values[key]!;

  AvatarSpec withPart(String key, int value) => AvatarSpec({...values, key: value});

  bool get isPortrait => this['style'] == 1;

  PortraitLook get portraitLook =>
      PortraitLook(this['portrait'], skin: this['pSkin'], hair: this['pHair'], eyes: this['pEyes']);

  /// A random look of the given style (1 = 3D portrait, 0 = drawn).
  factory AvatarSpec.random([math.Random? random, int style = 1]) {
    final r = random ?? math.Random();
    int pick(String key) => r.nextInt(avatarParts.firstWhere((p) => p.key == key).options.length);
    // Often keep the portrait's own colours.
    int colour(String key) => r.nextDouble() < .4 ? 0 : 1 + r.nextInt(portraitSettings[key]! - 1);
    return AvatarSpec({
      for (final p in avatarParts) p.key: pick(p.key),
      // Plainer looks are more common.
      'facialHair': r.nextDouble() < .5 ? 0 : pick('facialHair'),
      'glasses': r.nextDouble() < .6 ? 0 : pick('glasses'),
      'headwear': r.nextDouble() < .7 ? 0 : pick('headwear'),
      'style': style,
      'portrait': r.nextInt(portraits.length),
      'pSkin': colour('pSkin'),
      'pHair': colour('pHair'),
      'pEyes': colour('pEyes'),
    });
  }

  String toJson() => jsonEncode(values);

  static AvatarSpec? fromJson(String? text) {
    if (text == null) return null;
    try {
      final map = jsonDecode(text);
      if (map is! Map) return null;
      final values = {
        for (final e in map.entries)
          if (e.key is String && e.value is int) e.key as String: e.value as int,
      };
      // Saved before 3D portraits existed: a drawn avatar.
      values.putIfAbsent('style', () => 0);
      return AvatarSpec(values);
    } catch (_) {
      return null;
    }
  }

  @override
  bool operator ==(Object other) => other is AvatarSpec && _keys.every((k) => other[k] == this[k]);

  @override
  int get hashCode => Object.hashAll([for (final k in _keys) this[k]]);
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

/// Draws an avatar in a circle: the 3D portrait or the drawn avatar.
class AvatarImage extends StatelessWidget {
  final AvatarSpec spec;
  final double size;

  const AvatarImage({super.key, required this.spec, required this.size});

  @override
  Widget build(BuildContext context) => spec.isPortrait
      ? PortraitAvatarImage(look: spec.portraitLook, size: size)
      : SizedBox.square(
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
import '../avatar_portraits.dart';

enum _Section { portrait, skin, hair, eyes }

extension on _Section {
  String get label => switch (this) {
        _Section.portrait => 'Face & hairstyle',
        _Section.skin => 'Skin colour',
        _Section.hair => 'Hair colour',
        _Section.eyes => 'Eye colour',
      };
}

/// Design your avatar: a live preview, then either a 3D portrait with its
/// colours, or a drawn avatar part by part.
class AvatarEditorScreen extends StatefulWidget {
  const AvatarEditorScreen({super.key});

  @override
  State<AvatarEditorScreen> createState() => _AvatarEditorScreenState();
}

class _AvatarEditorScreenState extends State<AvatarEditorScreen> {
  late AvatarSpec _spec = AvatarController.instance.spec ?? AvatarSpec();
  AvatarPart _part = avatarParts.first;
  _Section _section = _Section.portrait;
  bool? _women; // null: everyone
  Hairstyle? _hairstyle; // null: all hairstyles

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

  void _set(String key, int value) => setState(() => _spec = _spec.withPart(key, value));

  @override
  Widget build(BuildContext context) {
    final preview = (MediaQuery.sizeOf(context).height * .2).clamp(96.0, 168.0);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Your avatar'),
        actions: [
          IconButton(
            tooltip: 'Randomise',
            onPressed: () => setState(() => _spec = AvatarSpec.random(null, _spec['style'])),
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
            child: AvatarImage(spec: _spec, size: preview),
          ),
          const SizedBox(height: 10),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: SegmentedButton<int>(
              segments: const [
                ButtonSegment(value: 1, icon: Icon(Icons.face_rounded), label: Text('3D portrait')),
                ButtonSegment(value: 0, icon: Icon(Icons.brush_rounded), label: Text('Drawn')),
              ],
              selected: {_spec['style']},
              showSelectedIcon: false,
              onSelectionChanged: (s) => _set('style', s.first),
            ),
          ),
          const SizedBox(height: 8),
          _ChipRow(children: [
            if (_spec.isPortrait)
              for (final s in _Section.values)
                ChoiceChip(
                  label: Text(s.label),
                  selected: _section == s,
                  onSelected: (_) => setState(() => _section = s),
                )
            else
              for (final p in avatarParts)
                ChoiceChip(
                  label: Text(p.name),
                  selected: _part == p,
                  onSelected: (_) => setState(() => _part = p),
                ),
          ]),
          const SizedBox(height: 4),
          Expanded(child: _spec.isPortrait ? _portraitBody(context) : _drawnBody(context)),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
              child: Row(
                children: [
                  if (AvatarController.instance.spec != null)
                    Flexible(
                      child: TextButton(onPressed: _useInitials, child: const Text('Use initials instead')),
                    ),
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

  // --- 3D portrait ---------------------------------------------------------------

  Widget _portraitBody(BuildContext context) {
    final current = _spec.portraitLook.data;
    switch (_section) {
      case _Section.portrait:
        return _portraitGrid(context);
      case _Section.skin:
        return _colourGrid(context, 'pSkin', portraitSkinTones, current.skin);
      case _Section.hair:
        return _colourGrid(context, 'pHair', portraitHairColours, current.hairColour,
            note: current.hairCovered ? 'The hair is covered in this portrait, so its colour does not change.' : null);
      case _Section.eyes:
        return _colourGrid(context, 'pEyes', portraitEyeColours, current.eyes);
    }
  }

  Widget _portraitGrid(BuildContext context) {
    final shown = [
      for (var i = 0; i < portraits.length; i++)
        if ((_women == null || portraits[i].woman == _women) &&
            (_hairstyle == null || portraits[i].hair.contains(_hairstyle)))
          i,
    ];
    return CustomScrollView(
      slivers: [
        SliverToBoxAdapter(
          child: _ChipRow(children: [
            for (final (value, label) in const [(null, 'Everyone'), (false, 'Men'), (true, 'Women')])
              ChoiceChip(
                label: Text(label),
                selected: _women == value,
                onSelected: (_) => setState(() => _women = value),
              ),
          ]),
        ),
        SliverToBoxAdapter(
          child: _ChipRow(children: [
            ChoiceChip(
              label: const Text('All hairstyles'),
              selected: _hairstyle == null,
              onSelected: (_) => setState(() => _hairstyle = null),
            ),
            for (final h in Hairstyle.values)
              ChoiceChip(
                label: Text(h.label),
                selected: _hairstyle == h,
                onSelected: (_) => setState(() => _hairstyle = h),
              ),
          ]),
        ),
        if (shown.isEmpty)
          const SliverToBoxAdapter(
            child: Padding(
              padding: EdgeInsets.all(24),
              child: Text('No portraits match. Try another hairstyle.', textAlign: TextAlign.center),
            ),
          ),
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
          sliver: SliverGrid.count(
            crossAxisCount: 4,
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            children: [
              for (final i in shown)
                _PortraitTile(
                  portrait: portraits[i],
                  selected: _spec['portrait'] == i,
                  onTap: () => _set('portrait', i),
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _colourGrid(BuildContext context, String key, List<PortraitColour> palette, Lab original,
      {String? note}) {
    final scheme = Theme.of(context).colorScheme;
    Widget swatch(Color c) => Container(
          decoration: BoxDecoration(
            color: c,
            shape: BoxShape.circle,
            border: Border.all(color: scheme.outline),
          ),
        );
    return Column(
      children: [
        if (note != null)
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 4, 20, 4),
            child: Text(note, style: TextStyle(color: scheme.onSurfaceVariant)),
          ),
        Expanded(
          child: GridView.count(
            crossAxisCount: 4,
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            childAspectRatio: .82,
            children: [
              _OptionTile(
                label: 'Original',
                selected: _spec[key] == 0,
                onTap: () => _set(key, 0),
                child: swatch(original.color),
              ),
              for (var i = 0; i < palette.length; i++)
                _OptionTile(
                  label: palette[i].name,
                  selected: _spec[key] == i + 1,
                  onTap: () => _set(key, i + 1),
                  child: swatch(palette[i].lab.color),
                ),
            ],
          ),
        ),
      ],
    );
  }

  // --- Drawn -----------------------------------------------------------------------

  Widget _drawnBody(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final part = _part;
    return GridView.count(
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
            onTap: () => _set(part.key, i),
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
    );
  }
}

/// A horizontally scrolling row of chips.
class _ChipRow extends StatelessWidget {
  final List<Widget> children;
  const _ChipRow({required this.children});

  @override
  Widget build(BuildContext context) => SizedBox(
        height: 44,
        child: ListView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 12),
          children: [
            for (final c in children) Padding(padding: const EdgeInsets.symmetric(horizontal: 4), child: c),
          ],
        ),
      );
}

class _PortraitTile extends StatelessWidget {
  final Portrait portrait;
  final bool selected;
  final VoidCallback onTap;

  const _PortraitTile({required this.portrait, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Semantics(
      button: true,
      selected: selected,
      label: 'Portrait ${portrait.number}: ${portrait.description}',
      child: InkWell(
        onTap: onTap,
        customBorder: const CircleBorder(),
        child: Container(
          padding: const EdgeInsets.all(3),
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(color: selected ? scheme.primary : Colors.transparent, width: 3),
          ),
          child: ClipOval(
            child: Image.asset(
              portrait.imageAsset,
              fit: BoxFit.cover,
              cacheWidth: 192,
              gaplessPlayback: true,
              excludeFromSemantics: true,
              errorBuilder: (_, __, ___) => const ColoredBox(color: Color(0xFF2C3650)),
            ),
          ),
        ),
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

patch('pubspec.yaml', '''    - assets/fonts/licenses/
''', '''    - assets/fonts/licenses/
    - assets/avatars3d/
''')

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
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/avatar.dart';
import 'package:muscletrack_t2d/avatar_portraits.dart';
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

Finder _labelled(String label) =>
    find.byWidgetPredicate((w) => w is Semantics && w.properties.label == label);

Finder _labelStarts(String start) => find.byWidgetPredicate(
    (w) => w is Semantics && (w.properties.label ?? '').startsWith(start));

Future<Uint8List> _rgba(String asset, WidgetTester tester) async {
  final bytes = await tester.runAsync(() async {
    final data = await rootBundle.load(asset);
    final codec = await ui.instantiateImageCodec(data.buffer.asUint8List());
    final image = (await codec.getNextFrame()).image;
    expect([image.width, image.height], [384, 384], reason: asset);
    final rgba = await image.toByteData(format: ui.ImageByteFormat.rawRgba);
    return rgba!.buffer.asUint8List();
  });
  return bytes!;
}

/// Taps a chip in the [row]-th horizontal chip row, scrolling to it first.
Future<void> _tapChip(WidgetTester tester, String label, {int row = 0}) async {
  final chip = find.widgetWithText(ChoiceChip, label);
  final rows = find.byWidgetPredicate((w) => w is Scrollable && w.axisDirection == AxisDirection.right);
  await tester.scrollUntilVisible(chip, 100, scrollable: rows.at(row));
  await tester.pumpAndSettle();
  await tester.tap(chip);
  await tester.pump();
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
    PortraitRenderer.reset();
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
    await tester.tap(find.text('Drawn'));
    await tester.pump();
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

    expect(avatar.spec?['style'], 0);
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

  test('portrait settings are kept in range and old saved avatars stay drawn', () {
    final spec = AvatarSpec({'portrait': 80, 'pHair': 99, 'pSkin': -3});
    expect(spec.isPortrait, isTrue); // new avatars start as 3D portraits
    expect(spec['portrait'], portraits.length - 1);
    expect(spec['pHair'], portraitHairColours.length);
    expect(spec['pSkin'], 0);
    expect(AvatarSpec.fromJson(spec.toJson()), spec);
    expect(AvatarSpec.fromJson('{"hair": 3}')!.isPortrait, isFalse);
    expect(spec.withPart('pEyes', 2), isNot(spec));
    final r = math.Random(3);
    for (var i = 0; i < 50; i++) {
      expect(AvatarSpec.random(r).isPortrait, isTrue);
      expect(AvatarSpec.random(r, 0).isPortrait, isFalse);
    }
  });

  test('25 men and 25 women, every hairstyle filter has portraits', () {
    expect(portraits.length, 50);
    expect(portraits.where((p) => p.woman).length, 25);
    for (var i = 0; i < 50; i++) {
      expect(portraits[i].number, i + 1);
      expect(portraits[i].woman, i >= 25);
      expect(portraits[i].hair, isNotEmpty);
    }
    for (final h in Hairstyle.values) {
      expect(portraits.where((p) => p.hair.contains(h)), isNotEmpty, reason: h.label);
    }
  });

  test('Lab conversion round trips', () {
    final lab = Float64List(3);
    for (final rgb in [0x000000, 0xFFFFFF, 0xC68A5E, 0x3D6FE0, 0x7F7F7F, 0xE0609E]) {
      rgbToLab(rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, lab);
      final back = labToRgb(lab[0], lab[1], lab[2]);
      for (final shift in [16, 8, 0]) {
        expect(((back >> shift & 255) - (rgb >> shift & 255)).abs(), lessThanOrEqualTo(1));
      }
    }
    rgbToLab(255, 255, 255, lab);
    expect(lab[0], closeTo(100, .01));
    expect(lab[1].abs() + lab[2].abs(), lessThan(.05));
  });

  test('recolouring moves each region to the new colour and leaves the rest', () {
    final p = portraits[0];
    int px(Lab c) => labToRgb(c.l, c.a, c.b);
    Uint8List pixel(int rgb) => Uint8List.fromList([rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, 255]);
    final lab = Float64List(3);
    void expectNear(Uint8List out, Lab want) {
      rgbToLab(out[0], out[1], out[2], lab);
      expect(lab[0], closeTo(want.l, 2));
      expect(lab[1], closeTo(want.a, 3));
      expect(lab[2], closeTo(want.b, 3));
    }

    const deep = Lab(35, 19, 21), pink = Lab(62, 45, -5), green = Lab(52, -32, 30);
    final skinMask = Uint8List.fromList([255, 0, 0, 255]);
    expectNear(recolourPortrait(pixel(px(p.skin)), skinMask, p, skin: deep), deep);
    expectNear(recolourPortrait(pixel(px(p.hairColour)), Uint8List.fromList([0, 255, 0, 255]), p, hair: pink), pink);
    expectNear(recolourPortrait(pixel(px(p.eyes)), Uint8List.fromList([0, 0, 255, 255]), p, eyes: green), green);
    // Half coverage moves half way (in lightness).
    final half = recolourPortrait(pixel(px(p.skin)), Uint8List.fromList([128, 0, 0, 255]), p, skin: deep);
    rgbToLab(half[0], half[1], half[2], lab);
    expect(lab[0], closeTo((p.skin.l + deep.l) / 2, 2));
    // No mask, no change; nothing chosen, no change.
    final bg = pixel(0x2C3650);
    expect(recolourPortrait(bg, Uint8List(4), p, skin: deep, hair: pink, eyes: green), bg);
    expect(recolourPortrait(pixel(px(p.skin)), skinMask, p), pixel(px(p.skin)));
    // A headscarf has no hair colour to change.
    final scarf = portraits[29];
    expect(scarf.hairCovered, isTrue);
    final hairPx = pixel(px(scarf.hairColour));
    expect(recolourPortrait(hairPx, Uint8List.fromList([0, 255, 0, 255]), scarf, hair: pink), hairPx);
  });

  testWidgets('every portrait and mask is bundled, 384 px, with skin, hair and eyes', (tester) async {
    for (final p in portraits) {
      final mask = await _rgba(p.maskAsset, tester);
      await _rgba(p.imageAsset, tester);
      var skin = 0, hair = 0, eyes = 0;
      for (var i = 0; i < mask.length; i += 4) {
        if (mask[i] > 200) skin++;
        if (mask[i + 1] > 100) hair++; // beards and stubble are partly covered
        if (mask[i + 2] > 120) eyes++;
      }
      expect(skin, greaterThan(8000), reason: 'skin ${p.number}');
      expect(eyes, greaterThan(40), reason: 'eyes ${p.number}');
      if (!p.hairCovered) expect(hair, greaterThan(2000), reason: 'hair ${p.number}');
    }
  });

  testWidgets('a recoloured portrait renders', (tester) async {
    const look = PortraitLook(32, skin: 2, hair: 11, eyes: 6);
    // Image decoding needs real async work, so render first, then show it.
    final image = await tester.runAsync(() => PortraitRenderer.render(look));
    await tester.pumpWidget(const Directionality(
      textDirection: TextDirection.ltr,
      child: Center(child: PortraitAvatarImage(look: look, size: 120)),
    ));
    expect(image!.width, 384);
    final raw = tester.widget<RawImage>(find.byType(RawImage));
    expect(raw.image, isNotNull);
    // Pink hair: the top of the afro is now pink, not near-black.
    final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.rawRgba));
    final rgba = bytes!.buffer.asUint8List();
    final at = (40 * 384 + 192) * 4;
    expect(rgba[at], greaterThan(rgba[at + 1] + 40), reason: 'red over green');
    expect(rgba[at], greaterThan(90));
  });

  testWidgets('choose a 3D portrait by hairstyle and change its colours', (tester) async {
    tester.view.physicalSize = const Size(1200, 2800);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Builder(
          builder: (context) => TextButton(
            onPressed: () => Navigator.push(
                context, MaterialPageRoute<void>(builder: (_) => const AvatarEditorScreen())),
            child: const Text('Open'),
          ),
        ),
      ),
    ));
    await tester.tap(find.text('Open'));
    await tester.pumpAndSettle();
    expect(find.text('Face & hairstyle'), findsOneWidget);
    expect(_labelStarts('Portrait 1:'), findsOneWidget);

    await _tapChip(tester, 'Women', row: 1);
    expect(_labelStarts('Portrait 1:'), findsNothing);
    await _tapChip(tester, 'Curly', row: 2);
    expect(_labelStarts('Portrait '), findsNWidgets(6)); // 26, 32, 33, 41, 47, 50
    await tester.tap(_labelStarts('Portrait 33:'));
    await tester.pump();

    await _tapChip(tester, 'Hair colour');
    await tester.tap(_labelled('Pink'));
    await tester.pump();
    await _tapChip(tester, 'Eye colour');
    await tester.tap(_labelled('Green'));
    await tester.pump();
    await _tapChip(tester, 'Skin colour');
    await tester.tap(_labelled('Tan'));
    await tester.pump();

    await tester.tap(find.text('Save avatar'));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pumpAndSettle();
    expect(find.byType(AvatarEditorScreen), findsNothing);
    final spec = avatar.spec!;
    expect(spec.isPortrait, isTrue);
    expect(spec['portrait'], 32);
    expect(spec['pHair'], 11);
    expect(spec['pEyes'], 5);
    expect(spec['pSkin'], 5);
  });

  testWidgets('men with long hair, and a filter with no match', (tester) async {
    tester.view.physicalSize = const Size(1200, 2800);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(const MaterialApp(home: AvatarEditorScreen()));
    await _tapChip(tester, 'Men', row: 1);
    await _tapChip(tester, 'Tied up', row: 2);
    expect(find.text('No portraits match. Try another hairstyle.'), findsOneWidget);
    await _tapChip(tester, 'Long', row: 2);
    expect(_labelStarts('Portrait 11:'), findsOneWidget);
    expect(_labelStarts('Portrait '), findsOneWidget);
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
