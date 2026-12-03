#!/usr/bin/env python3
"""v0.3.12: 3D body progress.

- Body progress gets a "3D view" (default) next to the existing list: the
  front and back hologram images side by side, coloured by how often each
  muscle group was trained this week or this month:
    glowing red  - more than twice a week
    orange       - up to twice a week
    neutral      - not trained
  with each trained group's share of the period's training as a % badge.
- Muscle groups trained less than once every two weeks get a prompt to
  work on them, with a shortcut to log a workout.
- A colour legend stays at the bottom of the screen.
- The hologram images, muscle shapes and glow drawing move from the body
  map picker into lib/widgets/hologram_body.dart so both screens share them.

Run after tool/apply_bodymap_hologram_v0311.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


# --- Shared hologram widget ---------------------------------------------------
(ROOT/'lib/widgets/hologram_body.dart').write_text(r'''import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

const _ice = Color(0xFF7CF2FF);

/// How a muscle group is drawn on the hologram. Groups without a style
/// show only a faint outline.
class MuscleStyle {
  final Color color;
  final double glow;

  const MuscleStyle(this.color, {this.glow = 8});

  /// Picked on the body map.
  static const selected = MuscleStyle(Color(0xFF45E8FF));

  /// Trained more than twice a week.
  static const hot = MuscleStyle(Color(0xFFFF2D3F), glow: 12);

  /// Trained up to twice a week.
  static const warm = MuscleStyle(Color(0xFFFF9F1C), glow: 6);
}

/// A muscle outline, in fractions of the image. Unless [mirrored] is false
/// the points describe the viewer's left side and are mirrored for the
/// right. [label] is where a badge for the group goes.
class Region {
  final List<Offset> points;
  final Offset label;
  final bool mirrored;
  const Region(this.points, {required this.label, this.mirrored = true});
}

/// One hologram image with the muscle groups that can be tapped on it.
/// Regions are checked in order, so smaller ones come first.
class HoloView {
  final String label;
  final String asset;
  final double aspectRatio;
  final double axis;
  final Map<String, Region> regions;

  const HoloView({
    required this.label,
    required this.asset,
    required this.aspectRatio,
    required this.axis,
    required this.regions,
  });

  static const front = HoloView(
    label: 'FRONT',
    asset: 'assets/bodymap/front.webp',
    aspectRatio: 150 / 309,
    axis: .5,
    regions: {
      'Shoulders': Region([Offset(.33, .19), Offset(.26, .19), Offset(.2, .23), Offset(.2, .28), Offset(.27, .27), Offset(.33, .23)], label: Offset(.74, .23)),
      'Chest': Region([Offset(.49, .2), Offset(.37, .2), Offset(.31, .24), Offset(.33, .3), Offset(.42, .31), Offset(.49, .29)], label: Offset(.41, .255)),
      'Biceps': Region([Offset(.2, .29), Offset(.28, .28), Offset(.29, .33), Offset(.26, .39), Offset(.19, .4), Offset(.18, .34)], label: Offset(.235, .34)),
      'Forearms': Region([Offset(.18, .41), Offset(.26, .41), Offset(.24, .47), Offset(.2, .52), Offset(.15, .51), Offset(.15, .46)], label: Offset(.8, .46)),
      'Core': Region([Offset(.37, .31), Offset(.5, .32), Offset(.63, .31), Offset(.64, .38), Offset(.6, .44), Offset(.4, .44), Offset(.36, .38)], label: Offset(.5, .38), mirrored: false),
      'Quads': Region([Offset(.31, .5), Offset(.48, .52), Offset(.47, .66), Offset(.45, .78), Offset(.36, .79), Offset(.3, .66)], label: Offset(.395, .66)),
      'Calves': Region([Offset(.32, .81), Offset(.43, .81), Offset(.42, .87), Offset(.39, .91), Offset(.35, .91), Offset(.31, .86)], label: Offset(.63, .86)),
    },
  );

  static const back = HoloView(
    label: 'BACK',
    asset: 'assets/bodymap/back.webp',
    aspectRatio: 230 / 476,
    axis: .545,
    regions: {
      'Shoulders': Region([Offset(.36, .18), Offset(.29, .18), Offset(.24, .22), Offset(.24, .27), Offset(.3, .27), Offset(.36, .23)], label: Offset(.3, .225)),
      'Triceps': Region([Offset(.24, .27), Offset(.31, .28), Offset(.29, .33), Offset(.25, .37), Offset(.19, .37), Offset(.19, .32)], label: Offset(.84, .32)),
      'Forearms': Region([Offset(.18, .38), Offset(.25, .38), Offset(.22, .43), Offset(.17, .47), Offset(.11, .46), Offset(.13, .42)], label: Offset(.18, .425)),
      'Upper back': Region([Offset(.545, .13), Offset(.65, .17), Offset(.72, .2), Offset(.66, .27), Offset(.545, .32), Offset(.43, .27), Offset(.37, .2), Offset(.44, .17)], label: Offset(.545, .22), mirrored: false),
      'Lats': Region([Offset(.37, .26), Offset(.43, .28), Offset(.52, .33), Offset(.51, .38), Offset(.42, .39), Offset(.38, .33)], label: Offset(.44, .335)),
      'Lower back': Region([Offset(.48, .34), Offset(.61, .34), Offset(.67, .41), Offset(.545, .42), Offset(.42, .41)], label: Offset(.545, .385), mirrored: false),
      'Glutes': Region([Offset(.36, .42), Offset(.54, .43), Offset(.54, .54), Offset(.44, .56), Offset(.35, .54), Offset(.33, .48)], label: Offset(.44, .49)),
      'Hamstrings': Region([Offset(.32, .57), Offset(.53, .58), Offset(.5, .66), Offset(.48, .73), Offset(.36, .73), Offset(.31, .65)], label: Offset(.67, .65)),
      'Calves': Region([Offset(.31, .74), Offset(.42, .74), Offset(.43, .8), Offset(.41, .86), Offset(.35, .89), Offset(.3, .82)], label: Offset(.37, .81)),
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

/// A hologram image with its FRONT/BACK label. Muscle groups in [styles]
/// glow in that style, [badges] are drawn on them, and tapping a group
/// calls [onTapPart].
class HoloBodyImage extends StatelessWidget {
  final HoloView view;
  final Map<String, MuscleStyle> styles;
  final Map<String, String> badges;
  final ValueChanged<String>? onTapPart;

  const HoloBodyImage({
    super.key,
    required this.view,
    this.styles = const {},
    this.badges = const {},
    this.onTapPart,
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
                final onTap = onTapPart;
                return GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTapUp: onTap == null
                      ? null
                      : (details) {
                          final part = view.partAt(details.localPosition, size);
                          if (part != null) onTap(part);
                        },
                  child: Stack(
                    fit: StackFit.expand,
                    children: [
                      FadedEdges(
                        horizontal: .05,
                        vertical: .05,
                        child: Image.asset(
                          view.asset,
                          fit: BoxFit.fill,
                          filterQuality: FilterQuality.medium,
                        ),
                      ),
                      CustomPaint(painter: _MusclePainter(view, styles)),
                      for (final entry in badges.entries)
                        if (view.regions.containsKey(entry.key))
                          Positioned(
                            left: view.regions[entry.key]!.label.dx * size.width,
                            top: view.regions[entry.key]!.label.dy * size.height,
                            child: FractionalTranslation(
                              translation: const Offset(-.5, -.5),
                              child: _Badge(entry.value),
                            ),
                          ),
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
class FadedEdges extends StatelessWidget {
  final double horizontal;
  final double vertical;
  final Widget child;

  const FadedEdges({
    super.key,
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

/// A small label on a muscle group, e.g. "25%".
class _Badge extends StatelessWidget {
  final String text;
  const _Badge(this.text);

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
        decoration: BoxDecoration(
          color: const Color(0xD907141B),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: Colors.white.withValues(alpha: .35), width: .8),
        ),
        child: Text(
          text,
          maxLines: 1,
          textScaler: TextScaler.noScaling,
          style: const TextStyle(color: Colors.white, fontSize: 9, fontWeight: FontWeight.w800, height: 1.2),
        ),
      );
}

/// Faint outlines of every muscle group; styled groups glow.
class _MusclePainter extends CustomPainter {
  final HoloView view;
  final Map<String, MuscleStyle> styles;

  _MusclePainter(this.view, this.styles);

  @override
  void paint(Canvas canvas, Size size) {
    for (final part in view.regions.keys) {
      final path = view.pathFor(part, size);
      final style = styles[part];
      if (style == null) {
        canvas.drawPath(
          path,
          Paint()
            ..color = _ice.withValues(alpha: .22)
            ..style = PaintingStyle.stroke
            ..strokeWidth = 1,
        );
        continue;
      }
      canvas.drawPath(
        path,
        Paint()
          ..color = style.color.withValues(alpha: .65)
          ..maskFilter = MaskFilter.blur(BlurStyle.normal, style.glow),
      );
      canvas.drawPath(path, Paint()..color = style.color.withValues(alpha: .5));
      canvas.drawPath(
        path,
        Paint()
          ..color = Color.lerp(style.color, Colors.white, .35)!
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.6,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _MusclePainter oldDelegate) =>
      oldDelegate.view != view || !mapEquals(oldDelegate.styles, styles);
}
''')

# --- Body map picker uses the shared widget ---------------------------------------
picker = 'lib/screens/body_map_picker_screen.dart'
text = (ROOT/picker).read_text()
start = text.index('/// A muscle outline, in fractions of the image.')
end = text.index('/// The posing hologram animation.')
text = text[:start] + text[end:]
(ROOT/picker).write_text(text)
patch(picker, "import 'package:flutter/foundation.dart';\nimport 'package:flutter/material.dart';\n",
      "import 'package:flutter/material.dart';\n\nimport '../widgets/hologram_body.dart';\n")
for side in ['front', 'back']:
    patch(picker, f'''                            child: _HoloPhoto(
                              view: _HoloView.{side},
                              selected: selected,
                              onToggle: toggle,
                            ),''', f'''                            child: HoloBodyImage(
                              view: HoloView.{side},
                              styles: {{for (final part in selected) part: MuscleStyle.selected}},
                              onTapPart: toggle,
                            ),''')
patch(picker, '                    _FadedEdges(', '                    FadedEdges(')

# --- Progress per body part --------------------------------------------------------
(ROOT/'lib/body_progress.dart').write_text(r'''import 'dart:math' as math;

import 'models.dart';

enum ProgressPeriod { week, month }

/// How often a muscle group was trained: none, up to twice a week, or more.
enum MuscleHeat { none, warm, hot }

/// Training per body part over this week (from Monday) or this month.
class BodyProgress {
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

  final ProgressPeriod period;

  /// Length of the period so far, in weeks (at least one).
  final double weeks;

  /// Workouts in the period that recorded body parts.
  final int workouts;

  /// Sessions per body part in the period.
  final Map<String, int> counts;

  const BodyProgress._(this.period, this.weeks, this.workouts, this.counts);

  factory BodyProgress.of(List<WorkoutSession> all, ProgressPeriod period,
      {DateTime? now}) {
    final clock = now ?? DateTime.now();
    final today = DateTime(clock.year, clock.month, clock.day);
    final start = period == ProgressPeriod.week
        ? today.subtract(Duration(days: today.weekday - 1))
        : DateTime(today.year, today.month, 1);
    final days = today.difference(start).inDays + 1;
    final weeks = period == ProgressPeriod.week ? 1.0 : math.max(1.0, days / 7);

    final counts = <String, int>{};
    var workouts = 0;
    for (final workout in all) {
      if (workout.workoutType.toLowerCase() == 'rest day') continue;
      final day = DateTime(workout.date.year, workout.date.month, workout.date.day);
      if (day.isBefore(start) || day.isAfter(today)) continue;
      final trained = workout.bodyParts.toSet();
      if (trained.isEmpty) continue;
      workouts++;
      for (final part in trained) {
        counts[part] = (counts[part] ?? 0) + 1;
      }
    }
    return BodyProgress._(period, weeks, workouts, counts);
  }

  int count(String part) => counts[part] ?? 0;

  int get _total => counts.values.fold(0, (a, b) => a + b);

  /// Share of the period's body-part training, 0-100.
  int percent(String part) =>
      _total == 0 ? 0 : (100 * count(part) / _total).round();

  MuscleHeat heat(String part) {
    final c = count(part);
    if (c == 0) return MuscleHeat.none;
    return c / weeks > 2 ? MuscleHeat.hot : MuscleHeat.warm;
  }

  /// Groups trained less than once every two weeks, in [parts] order.
  List<String> get lagging =>
      [for (final part in parts) if (count(part) / weeks < .5) part];

  /// Trained groups, most trained first.
  List<String> get trained => [
        for (final part in parts)
          if (count(part) > 0) part,
      ]..sort((a, b) => count(b).compareTo(count(a)));
}
''')

# --- Body progress screen ----------------------------------------------------------
(ROOT/'lib/screens/body_progress_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_colors.dart';
import '../app_store.dart';
import '../body_progress.dart';
import '../widgets/hologram_body.dart';
import 'strength_workout_screen.dart';

enum _Mode { hologram, list }

class BodyProgressScreen extends StatefulWidget {
  final AppStore store;
  const BodyProgressScreen({super.key, required this.store});

  @override
  State<BodyProgressScreen> createState() => _BodyProgressScreenState();
}

class _BodyProgressScreenState extends State<BodyProgressScreen> {
  _Mode _mode = _Mode.hologram;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Body progress')),
      backgroundColor: Theme.of(context).scaffoldBackgroundColor,
      body: ListenableBuilder(
        listenable: widget.store,
        builder: (context, _) => Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
              child: SizedBox(
                width: double.infinity,
                child: SegmentedButton<_Mode>(
                  segments: const [
                    ButtonSegment(
                      value: _Mode.hologram,
                      icon: Icon(Icons.view_in_ar_rounded),
                      label: Text('3D view'),
                    ),
                    ButtonSegment(
                      value: _Mode.list,
                      icon: Icon(Icons.format_list_bulleted_rounded),
                      label: Text('List'),
                    ),
                  ],
                  selected: {_mode},
                  onSelectionChanged: (s) => setState(() => _mode = s.first),
                ),
              ),
            ),
            Expanded(
              child: _mode == _Mode.hologram
                  ? _HologramProgress(store: widget.store)
                  : _FrequencyList(store: widget.store),
            ),
          ],
        ),
      ),
      bottomNavigationBar: _mode == _Mode.hologram ? const _Legend() : null,
    );
  }
}

class _HologramProgress extends StatefulWidget {
  final AppStore store;
  const _HologramProgress({required this.store});

  @override
  State<_HologramProgress> createState() => _HologramProgressState();
}

class _HologramProgressState extends State<_HologramProgress> {
  ProgressPeriod _period = ProgressPeriod.week;
  String? _focus;

  static const _heatStyles = {
    MuscleHeat.hot: MuscleStyle.hot,
    MuscleHeat.warm: MuscleStyle.warm,
  };

  String get _periodName => _period == ProgressPeriod.week ? 'this week' : 'this month';

  static String _list(List<String> names) {
    final shown = names.take(4).toList();
    final rest = names.length - shown.length;
    if (rest > 0) return '${shown.join(', ')} and $rest more';
    if (shown.length == 1) return shown.first;
    return '${shown.sublist(0, shown.length - 1).join(', ')} and ${shown.last}';
  }

  @override
  Widget build(BuildContext context) {
    final progress = BodyProgress.of(widget.store.workouts, _period);
    Map<String, MuscleStyle> styles(HoloView view) => {
          for (final part in view.regions.keys)
            if (_heatStyles[progress.heat(part)] != null)
              part: _heatStyles[progress.heat(part)]!,
        };
    Map<String, String> badges(HoloView view) => {
          for (final part in view.regions.keys)
            if (progress.count(part) > 0) part: '${progress.percent(part)}%',
        };
    final focus = _focus;
    final muted = TextStyle(color: context.tone(0xFF667871));

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 20),
      children: [
        SegmentedButton<ProgressPeriod>(
          segments: const [
            ButtonSegment(value: ProgressPeriod.week, label: Text('This week')),
            ButtonSegment(value: ProgressPeriod.month, label: Text('This month')),
          ],
          selected: {_period},
          onSelectionChanged: (s) => setState(() {
            _period = s.first;
            _focus = null;
          }),
        ),
        const SizedBox(height: 10),
        Text(
          '${progress.workouts} workout${progress.workouts == 1 ? '' : 's'} with body parts $_periodName'
          ' • ${progress.trained.length} of ${BodyProgress.parts.length} muscle groups trained',
          textAlign: TextAlign.center,
          style: muted,
        ),
        const SizedBox(height: 10),
        Container(
          height: 430,
          padding: const EdgeInsets.fromLTRB(8, 12, 8, 8),
          decoration: BoxDecoration(
            color: const Color(0xFF07141B),
            borderRadius: BorderRadius.circular(20),
          ),
          child: Row(
            children: [
              for (final view in [HoloView.front, HoloView.back]) ...[
                if (view == HoloView.back) const SizedBox(width: 8),
                Expanded(
                  child: HoloBodyImage(
                    view: view,
                    styles: styles(view),
                    badges: badges(view),
                    onTapPart: (part) => setState(() => _focus = part),
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 8),
        Text(
          focus == null
              ? 'Tap a muscle group for details.'
              : progress.count(focus) == 0
                  ? '$focus: not trained $_periodName'
                  : '$focus: ${progress.percent(focus)}% of your training $_periodName • '
                      '${progress.count(focus)} session${progress.count(focus) == 1 ? '' : 's'}',
          textAlign: TextAlign.center,
          style: focus == null ? muted : const TextStyle(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 12),
        if (progress.workouts == 0)
          _Prompt(
            title: 'No body parts logged $_periodName',
            body: 'Select the muscles you trained with the 3D body map when you log a workout.',
            store: widget.store,
          )
        else if (progress.lagging.isNotEmpty)
          _Prompt(
            title: 'Time to work on ${_list(progress.lagging)}',
            body: progress.lagging.length == 1
                ? 'It has had little or no training $_periodName.'
                : 'They have had little or no training $_periodName.',
            store: widget.store,
          ),
        if (progress.trained.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text(
            'Share of your training $_periodName',
            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 8),
          for (final part in progress.trained)
            _ShareRow(
              part: part,
              percent: progress.percent(part),
              sessions: progress.count(part),
              heat: progress.heat(part),
            ),
        ],
      ],
    );
  }
}

class _Prompt extends StatelessWidget {
  final String title;
  final String body;
  final AppStore store;

  const _Prompt({required this.title, required this.body, required this.store});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.lightbulb_outline_rounded, color: Color(0xFFFF9F1C)),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(title, style: const TextStyle(fontWeight: FontWeight.w900)),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Text(body),
            const SizedBox(height: 10),
            FilledButton.icon(
              onPressed: () => Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => StrengthWorkoutScreen(store: store)),
              ),
              icon: const Icon(Icons.fitness_center_rounded, size: 18),
              label: const Text('Log a workout'),
            ),
          ],
        ),
      ),
    );
  }
}

class _ShareRow extends StatelessWidget {
  final String part;
  final int percent;
  final int sessions;
  final MuscleHeat heat;

  const _ShareRow({
    required this.part,
    required this.percent,
    required this.sessions,
    required this.heat,
  });

  @override
  Widget build(BuildContext context) {
    final color = heat == MuscleHeat.hot ? MuscleStyle.hot.color : MuscleStyle.warm.color;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        children: [
          SizedBox(
            width: 92,
            child: Text(part, style: const TextStyle(fontWeight: FontWeight.w800)),
          ),
          Expanded(
            child: ClipRRect(
              borderRadius: BorderRadius.circular(6),
              child: LinearProgressIndicator(
                value: percent / 100,
                minHeight: 8,
                color: color,
                backgroundColor: color.withValues(alpha: .15),
              ),
            ),
          ),
          SizedBox(
            width: 92,
            child: Text(
              '$percent% • $sessions×',
              textAlign: TextAlign.end,
              style: const TextStyle(fontWeight: FontWeight.w800),
            ),
          ),
        ],
      ),
    );
  }
}

class _Legend extends StatelessWidget {
  const _Legend();

  @override
  Widget build(BuildContext context) {
    Widget item(Widget swatch, String label, {int flex = 1}) => Expanded(
          flex: flex,
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              swatch,
              const SizedBox(width: 6),
              Flexible(
                child: Text(label, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
              ),
            ],
          ),
        );
    Widget dot(Color color, {bool glow = false}) => Container(
          width: 14,
          height: 14,
          decoration: BoxDecoration(
            color: color,
            shape: BoxShape.circle,
            boxShadow: glow ? [BoxShadow(color: color, blurRadius: 8)] : null,
          ),
        );
    return SafeArea(
      child: Container(
        padding: const EdgeInsets.fromLTRB(10, 10, 10, 12),
        decoration: BoxDecoration(
          color: Theme.of(context).colorScheme.surface,
          border: Border(top: BorderSide(color: Theme.of(context).dividerColor)),
        ),
        child: Row(
          children: [
            item(dot(MuscleStyle.hot.color, glow: true), 'More than twice a week', flex: 13),
            item(dot(MuscleStyle.warm.color), 'Up to twice a week', flex: 11),
            item(
              Container(
                width: 14,
                height: 14,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(color: const Color(0xFF7CF2FF), width: 1.5),
                ),
              ),
              'Not trained',
              flex: 8,
            ),
          ],
        ),
      ),
    );
  }
}

/// All-time count of sessions per body part (the original list).
class _FrequencyList extends StatelessWidget {
  final AppStore store;
  const _FrequencyList({required this.store});

  @override
  Widget build(BuildContext context) {
    final counts = <String, int>{};
    for (final workout in store.workouts) {
      if (workout.workoutType.toLowerCase() == 'rest day') continue;
      for (final part in workout.bodyParts.toSet()) {
        counts[part] = (counts[part] ?? 0) + 1;
      }
    }
    final items = counts.entries.toList()
      ..sort((a, b) => b.value.compareTo(a.value));

    if (items.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(28),
          child: Text(
            'Use the 3D body map when logging a workout to build your body-part training history.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text(
          'Training frequency',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.w900),
        ),
        const SizedBox(height: 6),
        Text(
          'Number of workout sessions in which each body part was selected.',
          style: TextStyle(color: context.tone(0xFF667871)),
        ),
        const SizedBox(height: 14),
        ...items.map(
          (e) => Card(
            child: ListTile(
              leading: CircleAvatar(
                backgroundColor: context.tone(0xFFE1F7F9),
                child: Icon(
                  Icons.accessibility_new_rounded,
                  color: context.tone(0xFF0A8FA3),
                ),
              ),
              title: Text(
                e.key,
                style: const TextStyle(fontWeight: FontWeight.w800),
              ),
              trailing: Text(
                '${e.value} session${e.value == 1 ? '' : 's'}',
                style: const TextStyle(fontWeight: FontWeight.w900),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
''')

patch('lib/screens/home_screen.dart',
      "          subtitle: 'See which body parts you train most often',",
      "          subtitle: 'A 3D heat map of the muscles you train',")

# --- Tests -------------------------------------------------------------------------
(ROOT/'test/body_progress_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/body_progress.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/body_progress_screen.dart';

WorkoutSession _session(DateTime date, List<String> parts) => WorkoutSession(
      date: date,
      workoutType: 'Body Map',
      durationMin: 40,
      bodyParts: parts,
    );

class _MemoryDb extends AppDatabase {
  final List<WorkoutSession> workouts;
  _MemoryDb(this.workouts);
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'AS');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => List.of(workouts);
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
}

void main() {
  // Thursday 24 December 2026: the week started on Monday 21 December.
  final now = DateTime(2026, 12, 24, 18);
  final week = [
    _session(DateTime(2026, 12, 21), ['Chest', 'Biceps']),
    _session(DateTime(2026, 12, 22), ['Chest']),
    _session(DateTime(2026, 12, 24), ['Chest', 'Quads']),
    _session(DateTime(2026, 12, 20), ['Glutes']), // last week
    WorkoutSession(date: DateTime(2026, 12, 23), workoutType: 'Rest Day', durationMin: 0),
  ];

  test('week: heat, share and lagging muscle groups', () {
    final p = BodyProgress.of(week, ProgressPeriod.week, now: now);
    expect(p.workouts, 3);
    expect(p.count('Chest'), 3);
    expect(p.heat('Chest'), MuscleHeat.hot); // more than twice
    expect(p.heat('Biceps'), MuscleHeat.warm); // once
    expect(p.heat('Glutes'), MuscleHeat.none); // only last week
    expect(p.percent('Chest'), 60); // 3 of 5 body-part sessions
    expect(p.percent('Biceps'), 20);
    expect(p.lagging, contains('Glutes'));
    expect(p.lagging, isNot(contains('Chest')));
    expect(p.trained.first, 'Chest');
  });

  test('month: thresholds follow the weekly average', () {
    final p = BodyProgress.of(week, ProgressPeriod.month, now: now);
    // 24 days is about 3.4 weeks: 3 chest sessions is under twice a week.
    expect(p.count('Chest'), 3);
    expect(p.heat('Chest'), MuscleHeat.warm);
    expect(p.count('Glutes'), 1);
    expect(p.lagging, contains('Glutes')); // once in 3.4 weeks
    expect(p.lagging, isNot(contains('Chest')));
  });

  testWidgets('3D view shows the legend, prompt and details; list still works',
      (tester) async {
    tester.view.physicalSize = const Size(1200, 2600);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    final today = DateTime.now();
    final store = AppStore(_MemoryDb([
      _session(today, ['Chest', 'Biceps']),
      _session(today, ['Chest']),
      _session(today, ['Chest']),
    ]));
    await store.load();
    await tester.pumpWidget(MaterialApp(home: BodyProgressScreen(store: store)));
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('More than twice a week'), findsOneWidget);
    expect(find.text('Up to twice a week'), findsOneWidget);
    expect(find.text('Not trained'), findsOneWidget);
    expect(find.textContaining('Time to work on'), findsOneWidget);
    expect(find.text('Share of your training this week'), findsOneWidget);
    // Share badges on the hologram: chest 3 of 4 sessions, biceps 1.
    expect(find.text('75%'), findsOneWidget);
    expect(find.text('25%'), findsOneWidget);

    // Tap the chest on the front image.
    final front = tester.getRect(find.byType(AspectRatio).first);
    await tester.tapAt(front.topLeft + Offset(front.width * .42, front.height * .25));
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.text('Chest: 75% of your training this week • 3 sessions'), findsOneWidget);

    await tester.tap(find.text('List'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Training frequency'), findsOneWidget);
    expect(find.text('More than twice a week'), findsNothing);
    expect(tester.takeException(), isNull);
  });
}
""")

print('Applied v0.3.12 3D body progress')
