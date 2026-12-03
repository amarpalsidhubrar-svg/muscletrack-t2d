#!/usr/bin/env python3
"""v0.3.11: rendered hologram intro for the 3D body map.

- After 5 s without a touch, the smoothed hologram animation with its
  poses (assets/bodymap/hologram.webp, made with
  tool/animation/smooth_hologram.py) plays over the body area.
- The first touch anywhere stops it and shows the interactive figure; that
  touch does not select a muscle. The figure itself stands still.
- Swiping turns the figure between front and back only (no side view).
- No intro when Android's "Remove animations" setting is on.

Run after tool/apply_living_bodymap_v0311.py.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
f = ROOT/'lib/screens/body_map_picker_screen.dart'
text = f.read_text()


def patch(old, new):
    global text
    if text.count(old) != 1:
        raise SystemExit(f'body_map_picker_screen.dart: expected one match for {old!r}')
    text = text.replace(old, new)


# --- Front and back only ------------------------------------------------
patch('enum BodyOrientation { front, side, back }', 'enum BodyOrientation { front, back }')
patch("        BodyOrientation.side => 'SIDE',\n", '')
patch('''      _viewIndex = (_viewIndex + direction) % 3;
      if (_viewIndex < 0) _viewIndex = 2;''', '''      // Front and back only: any swipe turns the body round.
      _viewIndex = (_viewIndex + 1) % 2;''')
patch('''                    children: List.generate(
                      3,''', '''                    children: List.generate(
                      2,''')
patch("'Swipe across the body to rotate. Tap muscles to select them.'",
      "'Swipe to turn front or back. Tap muscles to select them.'")

# --- Idle timer -----------------------------------------------------------
patch("import 'dart:math' as math;\n", "import 'dart:async';\nimport 'dart:math' as math;\n")
patch('  double _dragDx = 0;\n', '''  double _dragDx = 0;
  bool _showHologram = false;
  Timer? _idle;
''')
patch('    selected = {...widget.initial};\n', '''    selected = {...widget.initial};
    _restartIdleTimer();
''')
patch('  void _rotateBy(int direction) {', '''  /// The hologram poses play after 5 s without a touch.
  void _restartIdleTimer() {
    _idle?.cancel();
    _idle = Timer(const Duration(seconds: 5), () {
      if (mounted) setState(() => _showHologram = true);
    });
  }

  /// Any touch hides the hologram and restarts the idle timer.
  void _onTouch() {
    _restartIdleTimer();
    if (_showHologram) setState(() => _showHologram = false);
  }

  @override
  void dispose() {
    _idle?.cancel();
    super.dispose();
  }

  void _rotateBy(int direction) {''')
patch('''      body: SafeArea(
        child: Column(''', '''      body: Listener(
        onPointerDown: (_) => _onTouch(),
        onPointerUp: (_) => _onTouch(),
        child: SafeArea(
        child: Column(''')
patch('''          ],
        ),
      ),
    );
  }
}

class _BodyView extends StatefulWidget {''', '''          ],
        ),
      ),
      ),
    );
  }
}

class _BodyView extends StatefulWidget {''')

# --- Hologram over the body area ---------------------------------------------
patch('''            Expanded(
              child: GestureDetector(
                behavior: HitTestBehavior.opaque,''', '''            Expanded(
              child: Stack(
                fit: StackFit.expand,
                children: [
              GestureDetector(
                behavior: HitTestBehavior.opaque,''')
patch('''                ),
              ),
            ),
            Container(
              color: const Color(0xFF0E2029),''', '''                ),
              ),
              _HologramIntro(
                visible: _showHologram &&
                    !(MediaQuery.maybeDisableAnimationsOf(context) ?? false),
              ),
                ],
              ),
            ),
            Container(
              color: const Color(0xFF0E2029),''')

text = text.rstrip('\n') + r'''

/// The rendered hologram that plays while the body map is idle. It sits on
/// top of the interactive figure and swallows the touch that dismisses it.
class _HologramIntro extends StatelessWidget {
  final bool visible;

  const _HologramIntro({required this.visible});

  static const _background = Color(0xFF07141B);

  @override
  Widget build(BuildContext context) {
    Shader fade(Rect rect, Alignment from, Alignment to) => LinearGradient(
          begin: from,
          end: to,
          colors: const [Colors.transparent, Colors.white, Colors.white, Colors.transparent],
          stops: const [0, .1, .9, 1],
        ).createShader(rect);

    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 350),
      child: !visible
          ? const SizedBox.shrink(key: ValueKey('map'))
          : GestureDetector(
              key: const ValueKey('hologram'),
              behavior: HitTestBehavior.opaque,
              onTap: () {},
              onHorizontalDragStart: (_) {},
              child: ColoredBox(
                color: _background,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    // Fade the square animation's edges into the background.
                    ShaderMask(
                      blendMode: BlendMode.dstIn,
                      shaderCallback: (rect) =>
                          fade(rect, Alignment.centerLeft, Alignment.centerRight),
                      child: ShaderMask(
                        blendMode: BlendMode.dstIn,
                        shaderCallback: (rect) =>
                            fade(rect, Alignment.topCenter, Alignment.bottomCenter),
                        child: Image.asset(
                          'assets/bodymap/hologram.webp',
                          fit: BoxFit.cover,
                          gaplessPlayback: true,
                        ),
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
                                color: Color(0xFF7CF2FF),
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
'''
f.write_text(text)

# --- Asset --------------------------------------------------------------------
pub = ROOT/'pubspec.yaml'
p = pub.read_text()
if 'assets/bodymap/hologram.webp' not in p:
    p, n = re.subn(r'(\n  assets:\n)', r'\1    - assets/bodymap/hologram.webp\n', p, count=1)
    if n != 1:
        raise SystemExit('pubspec.yaml: no flutter assets list to extend')
pub.write_text(p)
if not (ROOT/'assets/bodymap/hologram.webp').exists():
    raise SystemExit('assets/bodymap/hologram.webp is missing')

# --- Tests ----------------------------------------------------------------------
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

Offset _at(WidgetTester tester, double x, double y) {
  final box = tester.getRect(find.byType(AspectRatio));
  return Offset(box.left + box.width * (.5 + (x - .5) * .94),
      box.top + box.height * (.5 + (y - .5) * .94));
}

Future<void> _turn(WidgetTester tester, {double dx = -220}) async {
  await tester.drag(find.byType(AspectRatio), Offset(dx, 0));
  await _wait(tester, 600);
}

void main() {
  testWidgets('hologram poses play after 5 s idle; first touch only stops them',
      (tester) async {
    await _open(tester);
    expect(_hologram, findsNothing);
    await _wait(tester, 4500);
    expect(_hologram, findsNothing);
    await _wait(tester, 1000);
    expect(_hologram, findsOneWidget);
    expect(find.text('Touch to choose the muscles you trained'), findsOneWidget);

    await tester.tapAt(_at(tester, .5, .27)); // over the chest
    await _wait(tester, 600);
    expect(_hologram, findsNothing);
    expect(find.text('Select body parts'), findsOneWidget);

    // Touching again keeps it away; idling brings it back.
    await _wait(tester, 4000);
    expect(_hologram, findsNothing);
    await _wait(tester, 1500);
    expect(_hologram, findsOneWidget);
  });

  testWidgets('tapping muscles selects them on the front and back',
      (tester) async {
    await _open(tester);
    await tester.tapAt(_at(tester, .5, .27)); // chest
    await _wait(tester, 300);
    expect(find.text('Save 1 selected'), findsOneWidget);

    await _turn(tester);
    expect(find.text('BACK'), findsOneWidget);
    await tester.tapAt(_at(tester, .5, .56)); // glutes
    await _wait(tester, 300);
    expect(find.text('Save 2 selected'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('swiping turns between front and back only', (tester) async {
    await _open(tester);
    await _turn(tester);
    expect(find.text('BACK'), findsOneWidget);
    await _turn(tester);
    expect(find.text('FRONT'), findsOneWidget);
    await _turn(tester, dx: 220);
    expect(find.text('BACK'), findsOneWidget);
    expect(find.text('SIDE'), findsNothing);
  });

  testWidgets('no hologram when animations are turned off', (tester) async {
    await _open(tester, still: true);
    await _wait(tester, 6000);
    expect(_hologram, findsNothing);
    await tester.tapAt(_at(tester, .5, .27));
    await _wait(tester, 300);
    expect(find.text('Save 1 selected'), findsOneWidget);
  });
}
""")

print('Applied v0.3.11 hologram intro')
