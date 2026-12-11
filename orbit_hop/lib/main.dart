import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'game/painter.dart';
import 'game/world.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
  runApp(const OrbitHopApp());
}

class OrbitHopApp extends StatelessWidget {
  const OrbitHopApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Orbit Hop',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true),
      home: const GameScreen(),
    );
  }
}

class GameScreen extends StatefulWidget {
  const GameScreen({super.key, this.random, this.loadArt = true});

  /// Injectable for tests.
  final math.Random? random;
  final bool loadArt;

  @override
  State<GameScreen> createState() => _GameScreenState();
}

class _GameScreenState extends State<GameScreen>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  static const _bestKey = 'best_score';
  static const _bestRoundKey = 'best_round';

  late final GameWorld _world = GameWorld(random: widget.random);
  late final Ticker _ticker = createTicker(_onTick);
  final _frame = ValueNotifier<int>(0);
  final _art = GameArt();

  Duration _last = Duration.zero;
  double _time = 0;
  int _best = 0;
  int _bestRound = 0;
  bool _newBest = false;
  bool _paused = false;
  GamePhase _shownPhase = GamePhase.ready;
  int _shownRound = 1;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _loadBest();
    if (widget.loadArt) _loadArt();
    _ticker.start();
  }

  Future<void> _loadArt() async {
    Future<ui.Image?> load(String name) async {
      try {
        final data = await rootBundle.load('assets/images/$name');
        final codec = await ui.instantiateImageCodec(data.buffer.asUint8List());
        return (await codec.getNextFrame()).image;
      } catch (_) {
        return null; // the painter falls back to vector art
      }
    }

    final images = await Future.wait([
      load('nebula_bg.webp'),
      load('neutron_star.webp'),
      load('ship.webp'),
    ]);
    if (!mounted) return;
    _art
      ..background = images[0]
      ..neutronStar = images[1]
      ..ship = images[2];
  }

  Future<void> _loadBest() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (mounted) {
        setState(() {
          _best = prefs.getInt(_bestKey) ?? 0;
          _bestRound = prefs.getInt(_bestRoundKey) ?? 0;
        });
      }
    } catch (_) {
      // High score is a nicety; play on without it.
    }
  }

  Future<void> _saveBest() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setInt(_bestKey, _best);
      await prefs.setInt(_bestRoundKey, _bestRound);
    } catch (_) {}
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed &&
        (_world.phase == GamePhase.playing ||
            _world.phase == GamePhase.roundClear)) {
      setState(() => _paused = true);
    }
  }

  void _onTick(Duration now) {
    final dt = _last == Duration.zero
        ? 0.0
        : (now - _last).inMicroseconds / 1e6;
    _last = now;
    if (_paused) return;
    _time += dt;

    _world.update(dt);
    for (final e in _world.events) {
      switch (e) {
        case GameEvent.hop:
          HapticFeedback.selectionClick();
        case GameEvent.star:
          HapticFeedback.lightImpact();
        case GameEvent.nova:
        case GameEvent.roundClear:
          HapticFeedback.mediumImpact();
        case GameEvent.crash:
          HapticFeedback.heavyImpact();
          _newBest = _world.score > _best;
          if (_newBest) _best = _world.score;
          _bestRound = math.max(_bestRound, _world.round);
          _saveBest();
        case GameEvent.roundStart:
          break;
      }
    }
    _world.events.clear();

    if (_world.phase != _shownPhase || _world.round != _shownRound) {
      setState(() {
        _shownPhase = _world.phase;
        _shownRound = _world.round;
      });
    }
    _frame.value++;
  }

  void _onTapDown(TapDownDetails d) {
    if (_paused) {
      setState(() => _paused = false);
      return;
    }
    var direction = 0;
    if (_world.ringCount > 2) {
      final width = context.size?.width ?? 1;
      direction = d.localPosition.dx < width / 2 ? -1 : 1;
    }
    if (_world.tap(direction: direction)) {
      _newBest = false;
      setState(() {});
    }
  }

  KeyEventResult _onKey(FocusNode node, KeyEvent e) {
    if (e is! KeyDownEvent) return KeyEventResult.ignored;
    final k = e.logicalKey;
    int? dir;
    if (k == LogicalKeyboardKey.arrowLeft ||
        k == LogicalKeyboardKey.arrowDown) {
      dir = -1;
    } else if (k == LogicalKeyboardKey.arrowRight ||
        k == LogicalKeyboardKey.arrowUp) {
      dir = 1;
    } else if (k == LogicalKeyboardKey.space || k == LogicalKeyboardKey.enter) {
      dir = 0;
    }
    if (dir == null) return KeyEventResult.ignored;
    if (_paused) {
      setState(() => _paused = false);
    } else if (_world.tap(direction: dir)) {
      _newBest = false;
      setState(() {});
    }
    return KeyEventResult.handled;
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _ticker.dispose();
    _frame.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: Focus(
        autofocus: true,
        onKeyEvent: _onKey,
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTapDown: _onTapDown,
          child: Stack(
            fit: StackFit.expand,
            children: [
              RepaintBoundary(
                child: CustomPaint(
                  painter: GamePainter(
                    world: _world,
                    art: _art,
                    clock: () => _time,
                    repaint: _frame,
                  ),
                ),
              ),
              SafeArea(child: _buildOverlay()),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildOverlay() {
    if (_paused) {
      return const _CenterMessage(title: 'Paused', subtitle: 'Tap to resume');
    }
    switch (_shownPhase) {
      case GamePhase.ready:
        return _CenterMessage(
          title: 'ORBIT HOP',
          subtitle:
              'Tap to hop between orbits\n'
              'Survive 30 seconds to clear a round\n'
              'Each round adds an orbit',
          footer: _best > 0
              ? 'Best $_best  ·  Round $_bestRound'
              : 'Tap to launch',
          titleSize: 46,
        );
      case GamePhase.playing:
      case GamePhase.roundClear:
        return ValueListenableBuilder<int>(
          valueListenable: _frame,
          builder: (_, _, _) => _Hud(world: _world),
        );
      case GamePhase.over:
        return _CenterMessage(
          title: _newBest ? 'New best!' : 'Destroyed!',
          subtitle:
              'Score ${_world.score}   ·   Round ${_world.round}\n'
              'Best $_best',
          footer: 'Tap to fly again',
        );
    }
  }
}

/// Score, round and the round's countdown, plus banners and control hints.
class _Hud extends StatelessWidget {
  const _Hud({required this.world});

  final GameWorld world;

  @override
  Widget build(BuildContext context) {
    final w = world;
    final clearing = w.phase == GamePhase.roundClear;
    final secs = w.timeLeft.ceil();
    final urgent = !clearing && w.timeLeft <= 5;
    final showControls =
        w.ringCount > 2 && w.phase == GamePhase.playing && w.roundTime < 3.5;

    return Stack(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 0),
          child: Column(
            children: [
              Row(
                children: [
                  _Label(top: 'ROUND', value: '${w.round}'),
                  const Spacer(),
                  Text(
                    '${w.score}',
                    key: const Key('score'),
                    style: const TextStyle(
                      fontSize: 52,
                      fontWeight: FontWeight.w800,
                      color: Colors.white,
                      shadows: [
                        Shadow(color: Color(0xAA6CF2FF), blurRadius: 18),
                      ],
                    ),
                  ),
                  const Spacer(),
                  _Label(
                    top: 'TIME',
                    value: clearing ? '0' : '$secs',
                    key: const Key('timer'),
                    color: urgent ? const Color(0xFFFF6B4A) : Colors.white,
                    alignEnd: true,
                  ),
                ],
              ),
              const SizedBox(height: 8),
              ClipRRect(
                borderRadius: BorderRadius.circular(3),
                child: LinearProgressIndicator(
                  value: clearing ? 0 : w.timeLeft / GameWorld.roundDuration,
                  minHeight: 5,
                  backgroundColor: Colors.white12,
                  color: urgent
                      ? const Color(0xFFFF6B4A)
                      : const Color(0xFF6CF2FF),
                ),
              ),
            ],
          ),
        ),
        if (clearing)
          Align(
            alignment: const Alignment(0, -0.55),
            child: _Banner(
              title: 'ROUND ${w.round} CLEAR',
              subtitle:
                  '+${w.lastBonus} bonus'
                  '${GameWorld.ringsForRound(w.round + 1) > w.ringCount ? '\nNew orbit unlocked!' : ''}',
            ),
          ),
        if (showControls)
          const Align(
            alignment: Alignment.bottomCenter,
            child: Padding(
              padding: EdgeInsets.only(bottom: 28),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                children: [
                  _Hint(
                    text: 'Tap left\nhop inward',
                    icon: Icons.chevron_left,
                    iconFirst: true,
                  ),
                  _Hint(
                    text: 'Tap right\nhop outward',
                    icon: Icons.chevron_right,
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class _Label extends StatelessWidget {
  const _Label({
    super.key,
    required this.top,
    required this.value,
    this.color = Colors.white,
    this.alignEnd = false,
  });

  final String top, value;
  final Color color;
  final bool alignEnd;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 72,
      child: Column(
        crossAxisAlignment: alignEnd
            ? CrossAxisAlignment.end
            : CrossAxisAlignment.start,
        children: [
          Text(
            top,
            style: const TextStyle(
              fontSize: 12,
              color: Colors.white60,
              letterSpacing: 1.5,
            ),
          ),
          Text(
            value,
            style: TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.w800,
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}

class _Banner extends StatelessWidget {
  const _Banner({required this.title, required this.subtitle});
  final String title, subtitle;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 26, vertical: 16),
      decoration: BoxDecoration(
        color: const Color(0xAA0B1030),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: const Color(0x666CF2FF)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            title,
            style: const TextStyle(
              fontSize: 26,
              fontWeight: FontWeight.w900,
              letterSpacing: 1.5,
              color: Colors.white,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            subtitle,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w700,
              color: Color(0xFFFFD45C),
            ),
          ),
        ],
      ),
    );
  }
}

class _Hint extends StatelessWidget {
  const _Hint({required this.text, required this.icon, this.iconFirst = false});
  final String text;
  final IconData icon;
  final bool iconFirst;

  @override
  Widget build(BuildContext context) {
    final label = Text(
      text,
      textAlign: TextAlign.center,
      style: const TextStyle(fontSize: 15, color: Colors.white70, height: 1.3),
    );
    final arrow = Icon(icon, color: const Color(0xFF6CF2FF), size: 30);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: iconFirst ? [arrow, label] : [label, arrow],
    );
  }
}

class _CenterMessage extends StatelessWidget {
  const _CenterMessage({
    required this.title,
    required this.subtitle,
    this.footer,
    this.titleSize = 36,
  });

  final String title;
  final String subtitle;
  final String? footer;
  final double titleSize;

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: const Alignment(0, -0.8),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            title,
            style: TextStyle(
              fontSize: titleSize,
              fontWeight: FontWeight.w900,
              letterSpacing: 2,
              color: Colors.white,
              shadows: const [Shadow(color: Color(0xAA6CF2FF), blurRadius: 24)],
            ),
          ),
          const SizedBox(height: 10),
          Text(
            subtitle,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 17,
              color: Colors.white70,
              height: 1.35,
            ),
          ),
          if (footer != null) ...[
            const SizedBox(height: 14),
            Text(
              footer!,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w700,
                color: Color(0xFFFFD45C),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
