import 'dart:math' as math;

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
  const GameScreen({super.key, this.random});

  /// Injectable for tests.
  final math.Random? random;

  @override
  State<GameScreen> createState() => _GameScreenState();
}

class _GameScreenState extends State<GameScreen>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  static const _bestKey = 'best_score';

  late final GameWorld _world = GameWorld(random: widget.random);
  late final Ticker _ticker = createTicker(_onTick);
  final _frame = ValueNotifier<int>(0);
  late final List<Offset> _backgroundStars;

  Duration _last = Duration.zero;
  double _time = 0;
  int _best = 0;
  bool _newBest = false;
  bool _paused = false;
  GamePhase _shownPhase = GamePhase.ready;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    final rng = math.Random(7);
    _backgroundStars = List.generate(
      70,
      (_) => Offset(rng.nextDouble(), rng.nextDouble()),
    );
    _loadBest();
    _ticker.start();
  }

  Future<void> _loadBest() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (mounted) setState(() => _best = prefs.getInt(_bestKey) ?? 0);
    } catch (_) {
      // High score is a nicety; play on without it.
    }
  }

  Future<void> _saveBest() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setInt(_bestKey, _best);
    } catch (_) {}
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed &&
        _world.phase == GamePhase.playing) {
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

    final crashed = _world.update(dt);
    if (crashed) {
      HapticFeedback.heavyImpact();
      _newBest = _world.score > _best;
      if (_newBest) {
        _best = _world.score;
        _saveBest();
      }
    }
    if (_world.phase != _shownPhase) {
      setState(() => _shownPhase = _world.phase);
    }
    _frame.value++;
  }

  void _onTap() {
    if (_paused) {
      setState(() => _paused = false);
      return;
    }
    final scoreBefore = _world.score;
    final started = _world.tap();
    if (started) _newBest = false;
    if (_world.phase == GamePhase.playing && !started) {
      HapticFeedback.selectionClick();
    }
    if (started || scoreBefore != _world.score) setState(() {});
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
      body: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTapDown: (_) => _onTap(),
        child: Stack(
          fit: StackFit.expand,
          children: [
            CustomPaint(
              painter: GamePainter(
                world: _world,
                clock: () => _time,
                backgroundStars: _backgroundStars,
                repaint: _frame,
              ),
            ),
            SafeArea(child: _buildOverlay()),
          ],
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
          subtitle: 'Tap to hop between orbits\nDodge meteors · grab stars',
          footer: _best > 0 ? 'Best $_best' : null,
          titleSize: 44,
        );
      case GamePhase.playing:
        return Align(
          alignment: Alignment.topCenter,
          child: Padding(
            padding: const EdgeInsets.only(top: 24),
            child: ValueListenableBuilder<int>(
              valueListenable: _frame,
              builder: (_, _, _) => Text(
                '${_world.score}',
                key: const Key('score'),
                style: const TextStyle(
                  fontSize: 56,
                  fontWeight: FontWeight.w800,
                  color: Colors.white,
                ),
              ),
            ),
          ),
        );
      case GamePhase.over:
        return _CenterMessage(
          title: _newBest ? 'New best!' : 'Crashed!',
          subtitle: 'Score ${_world.score}   ·   Best $_best',
          footer: 'Tap to play again',
        );
    }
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
      alignment: const Alignment(0, -0.75),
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
            ),
          ),
          const SizedBox(height: 10),
          Text(
            subtitle,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 17, color: Colors.white70),
          ),
          if (footer != null) ...[
            const SizedBox(height: 14),
            Text(
              footer!,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                color: Color(0xFFFFD45C),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
