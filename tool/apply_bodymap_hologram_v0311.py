#!/usr/bin/env python3
"""v0.3.11: hologram body map.

Rewrites lib/screens/body_map_picker_screen.dart:
- The posing hologram animation (assets/bodymap/hologram.webp, made with
  tool/animation/smooth_hologram.py) plays as soon as the 3D body map
  opens, and again after 5 s without a touch.
- The first touch stops it (and selects nothing). Front and back hologram
  images (assets/bodymap/front.webp, back.webp) then sit side by side on
  the same page: tap a muscle on either to select it; it glows in its own
  shape. Faint outlines show what can be tapped.
- No animation when Android's "Remove animations" setting is on.

Run after tool/apply_bodymap_v033.py (it replaces the screen that and
apply_bodymap_rotation_v034.py produce).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

for asset in ['hologram.webp', 'front.webp', 'back.webp']:
    if not (ROOT/'assets/bodymap'/asset).exists():
        raise SystemExit(f'assets/bodymap/{asset} is missing')

(ROOT/'lib/screens/body_map_picker_screen.dart').write_text(r'''import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

const _background = Color(0xFF07141B);
const _ice = Color(0xFF7CF2FF);

/// Pick the muscles trained in a workout on front and back hologram images.
/// A posing hologram animation plays when the screen opens and after 5 s
/// without a touch; any touch stops it.
class BodyMapPickerScreen extends StatefulWidget {
  final Set<String> initial;
  const BodyMapPickerScreen({super.key, this.initial = const {}});

  @override
  State<BodyMapPickerScreen> createState() => _BodyMapPickerScreenState();
}

class _BodyMapPickerScreenState extends State<BodyMapPickerScreen> {
  late Set<String> selected;
  bool _showHologram = true;
  Timer? _idle;

  static const parts = <String>[
    'Chest',
    'Shoulders',
    'Biceps',
    'Triceps',
    'Forearms',
    'Core',
    'Upper back',
    'Lats',
    'Lower back',
    'Glutes',
    'Quads',
    'Hamstrings',
    'Calves',
  ];

  @override
  void initState() {
    super.initState();
    selected = {...widget.initial};
  }

  @override
  void dispose() {
    _idle?.cancel();
    super.dispose();
  }

  void toggle(String part) {
    setState(() {
      if (!selected.add(part)) selected.remove(part);
    });
  }

  /// Any touch stops the hologram; it plays again after 5 s without touches.
  void _onTouch() {
    _idle?.cancel();
    _idle = Timer(const Duration(seconds: 5), () {
      if (mounted) setState(() => _showHologram = true);
    });
    if (_showHologram) setState(() => _showHologram = false);
  }

  @override
  Widget build(BuildContext context) {
    final still = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    return Scaffold(
      backgroundColor: _background,
      appBar: AppBar(
        title: const Text('3D body map'),
        backgroundColor: _background,
        foregroundColor: Colors.white,
        actions: [
          TextButton(
            onPressed: () => setState(selected.clear),
            child: const Text('Clear'),
          ),
        ],
      ),
      body: Listener(
        onPointerDown: (_) => _onTouch(),
        onPointerUp: (_) => _onTouch(),
        child: SafeArea(
          child: Column(
            children: [
              const Padding(
                padding: EdgeInsets.fromLTRB(14, 8, 14, 4),
                child: Row(
                  children: [
                    Icon(Icons.touch_app_rounded, color: _ice, size: 18),
                    SizedBox(width: 7),
                    Expanded(
                      child: Text(
                        'Tap the muscles you trained on the front or back.',
                        style: TextStyle(color: Color(0xFFC5D9E3), fontSize: 12),
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    Padding(
                      padding: const EdgeInsets.fromLTRB(10, 6, 10, 6),
                      child: Row(
                        children: [
                          Expanded(
                            child: _HoloPhoto(
                              view: _HoloView.front,
                              selected: selected,
                              onToggle: toggle,
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: _HoloPhoto(
                              view: _HoloView.back,
                              selected: selected,
                              onToggle: toggle,
                            ),
                          ),
                        ],
                      ),
                    ),
                    _HologramIntro(visible: _showHologram && !still),
                  ],
                ),
              ),
              Container(
                color: const Color(0xFF0E2029),
                padding: const EdgeInsets.fromLTRB(12, 10, 12, 14),
                child: Column(
                  children: [
                    SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: parts.map((part) {
                          final active = selected.contains(part);
                          return Padding(
                            padding: const EdgeInsets.only(right: 6),
                            child: FilterChip(
                              selected: active,
                              label: Text(part),
                              onSelected: (_) => toggle(part),
                              selectedColor: const Color(0xFF2CC6DB),
                              checkmarkColor: Colors.white,
                              labelStyle: TextStyle(
                                color: active ? Colors.white : const Color(0xFFDDECF2),
                                fontWeight: FontWeight.w700,
                              ),
                              backgroundColor: const Color(0xFF17313D),
                              side: BorderSide(
                                color: active ? _ice : const Color(0xFF31505D),
                              ),
                            ),
                          );
                        }).toList(),
                      ),
                    ),
                    const SizedBox(height: 10),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton.icon(
                        onPressed: selected.isEmpty
                            ? null
                            : () => Navigator.pop(context, selected),
                        icon: const Icon(Icons.check_rounded),
                        label: Text(
                          selected.isEmpty
                              ? 'Select body parts'
                              : 'Save ${selected.length} selected',
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// A muscle outline, in fractions of the image. Unless [mirrored] is false
/// the points describe the viewer's left side and are mirrored for the
/// right.
class _Region {
  final List<Offset> points;
  final bool mirrored;
  const _Region(this.points, {this.mirrored = true});
}

/// One hologram image with the muscles that can be tapped on it. Regions
/// are checked in order, so smaller ones come first.
class _HoloView {
  final String label;
  final String asset;
  final double aspectRatio;
  final double axis;
  final Map<String, _Region> regions;

  const _HoloView({
    required this.label,
    required this.asset,
    required this.aspectRatio,
    required this.axis,
    required this.regions,
  });

  static const front = _HoloView(
    label: 'FRONT',
    asset: 'assets/bodymap/front.webp',
    aspectRatio: 150 / 309,
    axis: .5,
    regions: {
      'Shoulders': _Region([Offset(.33, .19), Offset(.26, .19), Offset(.2, .23), Offset(.2, .28), Offset(.27, .27), Offset(.33, .23)]),
      'Chest': _Region([Offset(.49, .2), Offset(.37, .2), Offset(.31, .24), Offset(.33, .3), Offset(.42, .31), Offset(.49, .29)]),
      'Biceps': _Region([Offset(.2, .29), Offset(.28, .28), Offset(.29, .33), Offset(.26, .39), Offset(.19, .4), Offset(.18, .34)]),
      'Forearms': _Region([Offset(.18, .41), Offset(.26, .41), Offset(.24, .47), Offset(.2, .52), Offset(.15, .51), Offset(.15, .46)]),
      'Core': _Region([Offset(.37, .31), Offset(.5, .32), Offset(.63, .31), Offset(.64, .38), Offset(.6, .44), Offset(.4, .44), Offset(.36, .38)], mirrored: false),
      'Quads': _Region([Offset(.31, .5), Offset(.48, .52), Offset(.47, .66), Offset(.45, .78), Offset(.36, .79), Offset(.3, .66)]),
      'Calves': _Region([Offset(.32, .81), Offset(.43, .81), Offset(.42, .87), Offset(.39, .91), Offset(.35, .91), Offset(.31, .86)]),
    },
  );

  static const back = _HoloView(
    label: 'BACK',
    asset: 'assets/bodymap/back.webp',
    aspectRatio: 230 / 476,
    axis: .545,
    regions: {
      'Shoulders': _Region([Offset(.36, .18), Offset(.29, .18), Offset(.24, .22), Offset(.24, .27), Offset(.3, .27), Offset(.36, .23)]),
      'Triceps': _Region([Offset(.24, .27), Offset(.31, .28), Offset(.29, .33), Offset(.25, .37), Offset(.19, .37), Offset(.19, .32)]),
      'Forearms': _Region([Offset(.18, .38), Offset(.25, .38), Offset(.22, .43), Offset(.17, .47), Offset(.11, .46), Offset(.13, .42)]),
      'Upper back': _Region([Offset(.545, .13), Offset(.65, .17), Offset(.72, .2), Offset(.66, .27), Offset(.545, .32), Offset(.43, .27), Offset(.37, .2), Offset(.44, .17)], mirrored: false),
      'Lats': _Region([Offset(.37, .26), Offset(.43, .28), Offset(.52, .33), Offset(.51, .38), Offset(.42, .39), Offset(.38, .33)]),
      'Lower back': _Region([Offset(.48, .34), Offset(.61, .34), Offset(.67, .41), Offset(.545, .42), Offset(.42, .41)], mirrored: false),
      'Glutes': _Region([Offset(.36, .42), Offset(.54, .43), Offset(.54, .54), Offset(.44, .56), Offset(.35, .54), Offset(.33, .48)]),
      'Hamstrings': _Region([Offset(.32, .57), Offset(.53, .58), Offset(.5, .66), Offset(.48, .73), Offset(.36, .73), Offset(.31, .65)]),
      'Calves': _Region([Offset(.31, .74), Offset(.42, .74), Offset(.43, .8), Offset(.41, .86), Offset(.35, .89), Offset(.3, .82)]),
    },
  );

  /// The outline of [part] on an image of [size], both sides.
  Path pathFor(String part, Size size) {
    final region = regions[part]!;
    Offset at(Offset f, {bool flip = false}) =>
        Offset((flip ? 2 * axis - f.dx : f.dx) * size.width, f.dy * size.height);
    final path = _smooth([for (final f in region.points) at(f)]);
    if (region.mirrored) {
      path.addPath(_smooth([for (final f in region.points) at(f, flip: true)]), Offset.zero);
    }
    return path;
  }

  String? partAt(Offset point, Size size) {
    for (final part in regions.keys) {
      if (pathFor(part, size).contains(point)) return part;
    }
    return null;
  }
}

/// Smooth closed curve through [pts] (Catmull-Rom as cubic Béziers).
Path _smooth(List<Offset> pts) {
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

class _HoloPhoto extends StatelessWidget {
  final _HoloView view;
  final Set<String> selected;
  final ValueChanged<String> onToggle;

  const _HoloPhoto({
    required this.view,
    required this.selected,
    required this.onToggle,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
          decoration: BoxDecoration(
            color: const Color(0xFF17313D),
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: const Color(0xFF31505D)),
          ),
          child: Text(
            view.label,
            style: const TextStyle(
              color: _ice,
              fontSize: 10,
              fontWeight: FontWeight.w900,
              letterSpacing: 1,
            ),
          ),
        ),
        const SizedBox(height: 6),
        Flexible(
          child: AspectRatio(
              aspectRatio: view.aspectRatio,
              child: LayoutBuilder(
                builder: (context, box) {
                  final size = box.biggest;
                  return GestureDetector(
                    behavior: HitTestBehavior.opaque,
                    onTapUp: (details) {
                      final part = view.partAt(details.localPosition, size);
                      if (part != null) onToggle(part);
                    },
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        _FadedEdges(
                          horizontal: .05,
                          vertical: .05,
                          child: Image.asset(
                            view.asset,
                            fit: BoxFit.fill,
                            filterQuality: FilterQuality.medium,
                          ),
                        ),
                        CustomPaint(painter: _MusclePainter(view, Set.of(selected))),
                      ],
                    ),
                  );
                },
              ),
          ),
        ),
      ],
    );
  }
}

/// Fades the edges of an image into the page background.
class _FadedEdges extends StatelessWidget {
  final double horizontal;
  final double vertical;
  final Widget child;

  const _FadedEdges({
    required this.horizontal,
    required this.vertical,
    required this.child,
  });

  static Shader _fade(Rect rect, Alignment from, Alignment to, double edge) =>
      LinearGradient(
        begin: from,
        end: to,
        colors: const [Colors.transparent, Colors.white, Colors.white, Colors.transparent],
        stops: [0, edge, 1 - edge, 1],
      ).createShader(rect);

  @override
  Widget build(BuildContext context) => ShaderMask(
        blendMode: BlendMode.dstIn,
        shaderCallback: (rect) =>
            _fade(rect, Alignment.centerLeft, Alignment.centerRight, horizontal),
        child: ShaderMask(
          blendMode: BlendMode.dstIn,
          shaderCallback: (rect) =>
              _fade(rect, Alignment.topCenter, Alignment.bottomCenter, vertical),
          child: child,
        ),
      );
}

/// Faint outlines of the tappable muscles; selected ones glow.
class _MusclePainter extends CustomPainter {
  final _HoloView view;
  final Set<String> selected;

  _MusclePainter(this.view, this.selected);

  @override
  void paint(Canvas canvas, Size size) {
    for (final part in view.regions.keys) {
      final path = view.pathFor(part, size);
      if (selected.contains(part)) {
        canvas.drawPath(
          path,
          Paint()
            ..color = const Color(0xAA45E8FF)
            ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8),
        );
        canvas.drawPath(path, Paint()..color = const Color(0x8845E8FF));
        canvas.drawPath(
          path,
          Paint()
            ..color = _ice
            ..style = PaintingStyle.stroke
            ..strokeWidth = 1.6,
        );
      } else {
        canvas.drawPath(
          path,
          Paint()
            ..color = _ice.withValues(alpha: .22)
            ..style = PaintingStyle.stroke
            ..strokeWidth = 1,
        );
      }
    }
  }

  @override
  bool shouldRepaint(covariant _MusclePainter oldDelegate) =>
      oldDelegate.view != view || !setEquals(oldDelegate.selected, selected);
}

/// The posing hologram animation. It sits on top of the images and
/// swallows the touch that stops it.
class _HologramIntro extends StatelessWidget {
  final bool visible;

  const _HologramIntro({required this.visible});

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 350),
      child: !visible
          ? const SizedBox.shrink(key: ValueKey('map'))
          : GestureDetector(
              key: const ValueKey('hologram'),
              behavior: HitTestBehavior.opaque,
              onTap: () {},
              child: ColoredBox(
                color: _background,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    _FadedEdges(
                      horizontal: .1,
                      vertical: .1,
                      child: Image.asset(
                        'assets/bodymap/hologram.webp',
                        fit: BoxFit.cover,
                        gaplessPlayback: true,
                      ),
                    ),
                    Positioned(
                      left: 0,
                      right: 0,
                      bottom: 14,
                      child: Center(
                        child: DecoratedBox(
                          decoration: BoxDecoration(
                            color: const Color(0xCC0E2029),
                            borderRadius: BorderRadius.circular(20),
                            border: Border.all(color: const Color(0xFF31505D)),
                          ),
                          child: const Padding(
                            padding: EdgeInsets.symmetric(horizontal: 14, vertical: 7),
                            child: Text(
                              'Touch to choose the muscles you trained',
                              style: TextStyle(
                                color: _ice,
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
    );
  }
}
''')

# --- Assets: the hologram folder replaces the old digital-twin picture -----
pub = ROOT/'pubspec.yaml'
p = pub.read_text()
p = p.replace('    - assets/digital_twin_bodymap.webp\n', '    - assets/bodymap/\n')
if '    - assets/bodymap/\n' not in p:
    raise SystemExit('pubspec.yaml: could not add assets/bodymap/')
pub.write_text(p)

# --- Tests ------------------------------------------------------------------
(ROOT/'test/body_map_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/screens/body_map_picker_screen.dart';

final _hologram = find.byWidgetPredicate((w) =>
    w is Image &&
    w.image is AssetImage &&
    (w.image as AssetImage).assetName == 'assets/bodymap/hologram.webp');

Future<void> _open(WidgetTester tester, {bool still = false}) async {
  tester.view.physicalSize = const Size(1080, 2340);
  tester.view.devicePixelRatio = 2.6;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(MaterialApp(
    home: Builder(
      builder: (context) => MediaQuery(
        data: MediaQuery.of(context).copyWith(disableAnimations: still),
        child: const BodyMapPickerScreen(),
      ),
    ),
  ));
  await tester.pump(const Duration(milliseconds: 100));
}

Future<void> _wait(WidgetTester tester, int ms) async {
  for (var i = 0; i < ms ~/ 50; i++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
}

/// A point on the front (0) or back (1) image, in fractions of the image.
Offset _on(WidgetTester tester, int image, double x, double y) {
  final box = tester.getRect(find.byType(AspectRatio).at(image));
  return box.topLeft + Offset(box.width * x, box.height * y);
}

void main() {
  testWidgets('hologram plays on open; the first touch only stops it',
      (tester) async {
    await _open(tester);
    expect(_hologram, findsOneWidget);
    expect(find.text('Touch to choose the muscles you trained'), findsOneWidget);

    await tester.tapAt(_on(tester, 0, .42, .25)); // over the chest
    await _wait(tester, 600);
    expect(_hologram, findsNothing);
    expect(find.text('FRONT'), findsOneWidget);
    expect(find.text('BACK'), findsOneWidget);
    expect(find.text('Select body parts'), findsOneWidget);
  });

  testWidgets('hologram plays again after 5 seconds without touches',
      (tester) async {
    await _open(tester);
    await tester.tapAt(_on(tester, 0, .5, .95));
    await _wait(tester, 4000);
    expect(_hologram, findsNothing);
    await _wait(tester, 1500);
    expect(_hologram, findsOneWidget);
  });

  testWidgets('tapping muscles on the front and back images selects them',
      (tester) async {
    await _open(tester);
    await tester.tapAt(_on(tester, 0, .5, .95));
    await _wait(tester, 600);

    await tester.tapAt(_on(tester, 0, .42, .25)); // front: chest
    await _wait(tester, 100);
    expect(find.text('Save 1 selected'), findsOneWidget);
    await tester.tapAt(_on(tester, 1, .45, .48)); // back: glutes
    await _wait(tester, 100);
    expect(find.text('Save 2 selected'), findsOneWidget);
    await tester.tapAt(_on(tester, 1, .66, .23)); // back: upper back
    await _wait(tester, 100);
    expect(find.text('Save 3 selected'), findsOneWidget);
    await tester.tapAt(_on(tester, 0, .42, .25)); // chest again: unselect
    await _wait(tester, 100);
    expect(find.text('Save 2 selected'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('no hologram when animations are turned off', (tester) async {
    await _open(tester, still: true);
    expect(_hologram, findsNothing);
    await tester.tapAt(_on(tester, 0, .42, .25));
    await _wait(tester, 100);
    expect(find.text('Save 1 selected'), findsOneWidget);
  });
}
""")

print('Applied v0.3.11 hologram body map')
