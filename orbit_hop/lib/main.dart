import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:video_player/video_player.dart';

import 'game/painter.dart';
import 'game/warp.dart';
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

  /// Tests turn this off: no image decoding or video in the test runner.
  final bool loadArt;

  @override
  State<GameScreen> createState() => _GameScreenState();
}

class _GameScreenState extends State<GameScreen>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  static const _bestKey = 'best_score';
  static const _bestRoundKey = 'best_round';

  /// Where the vortex sits in the warp video, in its pixels (1280 × 720).
  static const _videoVortex = Offset(990, 265);
  static const _videoSize = Size(1280, 720);

  /// A horizontal drag this long (logical pixels) counts as a swipe.
  static const _swipeDistance = 22.0;

  late final GameWorld _world = GameWorld(random: widget.random);
  late final Ticker _ticker = createTicker(_onTick);
  final _frame = ValueNotifier<int>(0);
  final _art = GameArt();
  VideoPlayerController? _video;
  bool _videoReady = false;

  Duration _last = Duration.zero;
  double _time = 0;
  int _best = 0;
  int _bestRound = 0;
  bool _newBest = false;
  bool _paused = false;
  GamePhase _shownPhase = GamePhase.ready;
  int _shownRound = 1;

  // Swipe tracking.
  Offset? _pointerStart;
  bool _swipeUsed = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _loadBest();
    if (widget.loadArt) {
      _loadArt();
      _loadVideo();
    }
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
      load('ship_rear.webp'),
      load('warp_tunnel.webp'),
    ]);
    if (!mounted) return;
    _art
      ..background = images[0]
      ..neutronStar = images[1]
      ..ship = images[2]
      ..shipRear = images[3]
      ..warpTunnel = images[4];
  }

  Future<void> _loadVideo() async {
    try {
      final c = VideoPlayerController.asset(
        'assets/video/warp_loop.mp4',
        videoPlayerOptions: VideoPlayerOptions(mixWithOthers: true),
      );
      await c.initialize();
      await c.setLooping(true);
      await c.setVolume(0);
      if (!mounted) {
        await c.dispose();
        return;
      }
      setState(() {
        _video = c;
        _videoReady = true;
      });
    } catch (_) {
      // No video: the painter animates the still photo instead.
    }
  }

  void _syncVideo() {
    final c = _video;
    final want = _videoReady && _world.inWarp && !_paused;
    if (c != null) {
      if (want && !c.value.isPlaying) c.play();
      if (!want && c.value.isPlaying) c.pause();
    }
    _art.warpVideoPlaying = want && (c?.value.isPlaying ?? false);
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
    final active =
        _world.phase != GamePhase.ready && _world.phase != GamePhase.over;
    if (state != AppLifecycleState.resumed && active) {
      setState(() => _paused = true);
      _syncVideo();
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
        case GameEvent.warpStart:
        case GameEvent.warpClear:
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
    _syncVideo();

    if (_world.phase != _shownPhase || _world.round != _shownRound) {
      setState(() {
        _shownPhase = _world.phase;
        _shownRound = _world.round;
      });
    }
    _frame.value++;
  }

  // ---- Input: taps for orbits, swipes in the warp tunnel ----

  void _onPointerDown(PointerDownEvent e) {
    _pointerStart = e.localPosition;
    _swipeUsed = false;
    if (_paused) {
      setState(() => _paused = false);
      _swipeUsed = true;
      return;
    }
    if (_world.phase == GamePhase.warp) return; // wait to see the swipe
    var direction = 0;
    if (_world.ringCount > 2 && _world.phase != GamePhase.warpIntro) {
      final width = context.size?.width ?? 1;
      // The star is on the right: tap right to move in, left to move out.
      direction = e.localPosition.dx < width / 2 ? 1 : -1;
    }
    if (_world.tap(direction: direction)) {
      _newBest = false;
      setState(() {});
    }
  }

  void _onPointerMove(PointerMoveEvent e) {
    final start = _pointerStart;
    if (start == null || _swipeUsed || _world.phase != GamePhase.warp) return;
    final dx = e.localPosition.dx - start.dx;
    if (dx.abs() >= _swipeDistance) {
      _swipeUsed = true;
      _world.tap(direction: dx.sign.toInt());
    }
  }

  void _onPointerUp(PointerUpEvent e) {
    final start = _pointerStart;
    _pointerStart = null;
    if (start == null || _swipeUsed || _world.phase != GamePhase.warp) return;
    // A short flick still counts if it clearly went one way.
    final dx = e.localPosition.dx - start.dx;
    if (dx.abs() >= 8) _world.tap(direction: dx.sign.toInt());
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
    // In orbit, left and right follow the screen: right is toward the star.
    final sideways =
        k == LogicalKeyboardKey.arrowLeft || k == LogicalKeyboardKey.arrowRight;
    if (sideways && !_world.inWarp) dir = -dir;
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
    _video?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: Focus(
        autofocus: true,
        onKeyEvent: _onKey,
        child: Listener(
          behavior: HitTestBehavior.opaque,
          onPointerDown: _onPointerDown,
          onPointerMove: _onPointerMove,
          onPointerUp: _onPointerUp,
          child: LayoutBuilder(
            builder: (context, box) => Stack(
              fit: StackFit.expand,
              children: [
                if (_videoReady && _world.inWarp) _buildVideo(box.biggest),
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
      ),
    );
  }

  /// The warp video: letterboxed during the cutscene, then zoomed so its
  /// vortex sits on the tunnel's vanishing point (and its ship is off-screen).
  Widget _buildVideo(Size screen) {
    final c = _video!;
    Rect rect;
    if (_world.phase == GamePhase.warpIntro) {
      final h = screen.width * _videoSize.height / _videoSize.width;
      rect = Rect.fromCenter(
        center: Offset(screen.width / 2, screen.height * 0.45),
        width: screen.width,
        height: h,
      );
    } else {
      final vp = Offset(
        screen.width * GamePainter.warpVanish.dx,
        screen.height * GamePainter.warpVanish.dy,
      );
      final s =
          [
            vp.dy / _videoVortex.dy,
            (screen.height - vp.dy) / (_videoSize.height - _videoVortex.dy),
            (screen.width - vp.dx) / (_videoSize.width - _videoVortex.dx),
          ].reduce(math.max) *
          1.02;
      rect = Rect.fromLTWH(
        vp.dx - _videoVortex.dx * s,
        vp.dy - _videoVortex.dy * s,
        _videoSize.width * s,
        _videoSize.height * s,
      );
    }
    return Positioned.fromRect(rect: rect, child: VideoPlayer(c));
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
              'After round 3: the warp challenge',
          footer: _best > 0
              ? 'Best $_best  ·  Round $_bestRound'
              : 'Tap to launch',
          titleSize: 46,
        );
      case GamePhase.playing:
      case GamePhase.roundClear:
      case GamePhase.warpOutro:
        return ValueListenableBuilder<int>(
          valueListenable: _frame,
          builder: (_, _, _) => _Hud(world: _world),
        );
      case GamePhase.warpIntro:
        return ValueListenableBuilder<int>(
          valueListenable: _frame,
          builder: (_, _, _) => _WarpIntroCaption(world: _world),
        );
      case GamePhase.warp:
        return ValueListenableBuilder<int>(
          valueListenable: _frame,
          builder: (_, _, _) => _WarpHud(world: _world, time: _time),
        );
      case GamePhase.over:
        return _CenterMessage(
          title: _newBest ? 'New best!' : 'Destroyed!',
          subtitle:
              'Score ${_world.score}   ·   '
              '${_world.inWarp ? 'Warp after round ${_world.round}' : 'Round ${_world.round}'}\n'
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
    final arriving = w.phase == GamePhase.warpOutro;
    final secs = w.timeLeft.ceil();
    final urgent = w.phase == GamePhase.playing && w.timeLeft <= 5;
    final showControls =
        w.ringCount > 2 && w.phase == GamePhase.playing && w.roundTime < 3.5;
    final warpNext = clearing && w.round % GameWorld.warpEvery == 0;

    return Stack(
      children: [
        _TopBar(
          leftLabel: 'ROUND',
          leftValue: '${w.round}',
          score: w.score,
          time: clearing || arriving ? '0' : '$secs',
          fraction: clearing || arriving
              ? 0
              : w.timeLeft / GameWorld.roundDuration,
          urgent: urgent,
        ),
        if (clearing)
          Align(
            alignment: const Alignment(0, -0.55),
            child: _Banner(
              title: 'ROUND ${w.round} CLEAR',
              subtitle:
                  '+${w.lastBonus} bonus'
                  '${warpNext
                      ? '\nWarp drive charging…'
                      : GameWorld.ringsForRound(w.round + 1) > w.ringCount
                      ? '\nNew orbit unlocked!'
                      : ''}',
            ),
          ),
        if (arriving)
          Align(
            alignment: const Alignment(0, -0.55),
            child: _Banner(
              title: 'WARP COMPLETE',
              subtitle: '+${w.lastBonus} bonus\nArrived at ${w.systemName}',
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
                    text: 'Tap left\nmove out',
                    icon: Icons.chevron_left,
                    iconFirst: true,
                  ),
                  _Hint(text: 'Tap right\nmove in', icon: Icons.chevron_right),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class _TopBar extends StatelessWidget {
  const _TopBar({
    required this.leftLabel,
    required this.leftValue,
    required this.score,
    required this.time,
    required this.fraction,
    required this.urgent,
    this.barColor = const Color(0xFF6CF2FF),
  });

  final String leftLabel, leftValue, time;
  final int score;
  final double fraction;
  final bool urgent;
  final Color barColor;

  @override
  Widget build(BuildContext context) {
    const red = Color(0xFFFF6B4A);
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 14, 20, 0),
      child: Column(
        children: [
          Row(
            children: [
              _Label(top: leftLabel, value: leftValue),
              const Spacer(),
              Text(
                '$score',
                key: const Key('score'),
                style: const TextStyle(
                  fontSize: 52,
                  fontWeight: FontWeight.w800,
                  color: Colors.white,
                  shadows: [Shadow(color: Color(0xAA6CF2FF), blurRadius: 18)],
                ),
              ),
              const Spacer(),
              _Label(
                top: 'TIME',
                value: time,
                key: const Key('timer'),
                color: urgent ? red : Colors.white,
                alignEnd: true,
              ),
            ],
          ),
          const SizedBox(height: 8),
          ClipRRect(
            borderRadius: BorderRadius.circular(3),
            child: LinearProgressIndicator(
              value: fraction,
              minHeight: 5,
              backgroundColor: Colors.white12,
              color: urgent ? red : barColor,
            ),
          ),
        ],
      ),
    );
  }
}

/// Caption over the warp cutscene.
class _WarpIntroCaption extends StatelessWidget {
  const _WarpIntroCaption({required this.world});
  final GameWorld world;

  @override
  Widget build(BuildContext context) {
    final t = world.phaseTime;
    final fade = (t / 0.8).clamp(0.0, 1.0);
    final next = GameWorld
        .systemNames[(world.system + 1) % GameWorld.systemNames.length];
    return Opacity(
      opacity: fade,
      child: Column(
        children: [
          const SizedBox(height: 70),
          const Text(
            'ENGAGING WARP DRIVE',
            style: TextStyle(
              fontSize: 26,
              fontWeight: FontWeight.w900,
              letterSpacing: 2,
              color: Colors.white,
              shadows: [Shadow(color: Color(0xCC7FB8FF), blurRadius: 22)],
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Next stop: $next',
            style: const TextStyle(fontSize: 17, color: Colors.white70),
          ),
          const Spacer(),
          const _SwipeGuide(compact: true),
          const SizedBox(height: 24),
          if (t > 1.0)
            const Text(
              'Tap to skip',
              style: TextStyle(fontSize: 14, color: Colors.white54),
            ),
          const SizedBox(height: 28),
        ],
      ),
    );
  }
}

/// HUD during the warp: progress, the swipe guide and reminders.
class _WarpHud extends StatelessWidget {
  const _WarpHud({required this.world, required this.time});
  final GameWorld world;
  final double time;

  @override
  Widget build(BuildContext context) {
    final w = world.warp;
    if (w == null) return const SizedBox.shrink();
    final urgent = w.timeLeft <= 5;
    return Stack(
      children: [
        _TopBar(
          leftLabel: 'WARP',
          leftValue: '${(w.progress * 100).round()}%',
          score: world.score,
          time: '${w.timeLeft.ceil()}',
          fraction: w.timeLeft / WarpRun.duration,
          urgent: urgent,
          barColor: const Color(0xFFB38CFF),
        ),
        if (w.showGuide)
          Align(
            alignment: const Alignment(0, 0.05),
            child: Opacity(
              opacity: (math.min(w.time, WarpRun.guideTime - w.time) / 0.3)
                  .clamp(0.0, 1.0),
              child: const _SwipeGuide(),
            ),
          ),
        if (w.showReminder)
          Align(
            alignment: const Alignment(0, 0.42),
            child: _SwipeReminder(time: time),
          ),
      ],
    );
  }
}

/// The animated "swipe left or right" card.
class _SwipeGuide extends StatefulWidget {
  const _SwipeGuide({this.compact = false});
  final bool compact;

  @override
  State<_SwipeGuide> createState() => _SwipeGuideState();
}

class _SwipeGuideState extends State<_SwipeGuide>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1400),
  )..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 28),
      padding: const EdgeInsets.fromLTRB(22, 16, 22, 18),
      decoration: BoxDecoration(
        color: const Color(0xB30B1030),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: const Color(0x88B38CFF)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (!widget.compact) ...[
            const Text(
              'WARP CHALLENGE',
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.w900,
                letterSpacing: 1.5,
                color: Colors.white,
              ),
            ),
            const SizedBox(height: 10),
          ],
          SizedBox(
            height: 64,
            width: 220,
            child: AnimatedBuilder(
              animation: _c,
              builder: (_, _) {
                // Hand sweeps right, back, left, back.
                final t = _c.value;
                final x = math.sin(t * math.pi * 2) * 70;
                return Stack(
                  alignment: Alignment.center,
                  children: [
                    const Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Icon(
                          Icons.keyboard_double_arrow_left,
                          color: Color(0xFF6CF2FF),
                          size: 34,
                        ),
                        Icon(
                          Icons.keyboard_double_arrow_right,
                          color: Color(0xFF6CF2FF),
                          size: 34,
                        ),
                      ],
                    ),
                    Transform.translate(
                      offset: Offset(x, 4),
                      child: const Icon(
                        Icons.touch_app,
                        color: Colors.white,
                        size: 44,
                      ),
                    ),
                  ],
                );
              },
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Swipe left or right\nto dodge asteroids and debris',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w600,
              color: Colors.white,
              height: 1.3,
            ),
          ),
        ],
      ),
    );
  }
}

class _SwipeReminder extends StatelessWidget {
  const _SwipeReminder({required this.time});
  final double time;

  @override
  Widget build(BuildContext context) {
    final pulse = 0.75 + 0.25 * math.sin(time * 14);
    return Opacity(
      opacity: pulse,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 8),
        decoration: BoxDecoration(
          color: const Color(0xCCFF6B4A),
          borderRadius: BorderRadius.circular(30),
        ),
        child: const Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.keyboard_double_arrow_left,
              color: Colors.white,
              size: 28,
            ),
            SizedBox(width: 6),
            Text(
              'SWIPE!',
              key: Key('swipe-reminder'),
              style: TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.w900,
                letterSpacing: 1.5,
                color: Colors.white,
              ),
            ),
            SizedBox(width: 6),
            Icon(
              Icons.keyboard_double_arrow_right,
              color: Colors.white,
              size: 28,
            ),
          ],
        ),
      ),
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
      width: 78,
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
