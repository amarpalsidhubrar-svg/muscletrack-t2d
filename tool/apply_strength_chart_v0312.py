#!/usr/bin/env python3
"""v0.3.12: strength chart per muscle group.

Tapping a muscle group in Body progress > Stats opens a page with a line
chart of its strength over the chosen period: time on the x-axis, kg on
the y-axis, one line per exercise that mainly works the muscle group.
The y-axis shows either the heaviest weight lifted in each workout or the
estimated one-rep max (e1RM). Touching the chart shows the values for the
nearest workout. A legend lists each exercise with its first and latest
values, and the per-exercise strength changes follow below.

Colours are the dataviz reference categorical palette (light and dark
steps), checked for colour-blind separation and contrast against the app's
card surfaces (#FFFFFF light, #141C29 dark).

Run after tool/apply_strength_stats_v0312.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


# --- Per-workout points ------------------------------------------------------------------
sp = 'lib/strength_progress.dart'
patch(sp, "import 'body_progress.dart';\n", "import 'dart:math' as math;\n\nimport 'body_progress.dart';\n")
patch(sp, '''class _Best {''', '''/// An exercise's best in one workout: the heaviest weight lifted in a set
/// and the best estimated one-rep max, both in kg.
class StrengthPoint {
  final DateTime date;
  final double topKg;
  final double e1rm;
  const StrengthPoint(this.date, this.topKg, this.e1rm);
}

class _Best {''')
patch(sp, '''  final Map<String, List<ExerciseChange>> changes;

  const StrengthProgress._(this.period, this.start, this.workouts, this.sessions, this.changes);''',
      '''  final Map<String, List<ExerciseChange>> changes;

  /// Weighted workouts of each listed exercise in the period, oldest first.
  final Map<String, List<StrengthPoint>> points;

  const StrengthProgress._(
      this.period, this.start, this.workouts, this.sessions, this.changes, this.points);''')
patch(sp, '''    final history = <String, List<_Best>>{};
''', '''    final history = <String, List<_Best>>{};
    final points = <String, List<StrengthPoint>>{};
''')
patch(sp, '''      final best = <String, _Best>{};
      for (final set in workout.sets) {
        final type = ExerciseCatalog.find(set.exerciseName);
        if (type == null || set.reps <= 0) continue;
        final e1rm = epleyE1rm(set.weightKg, set.reps);''', '''      final best = <String, _Best>{};
      final weighted = <String, StrengthPoint>{};
      for (final set in workout.sets) {
        final type = ExerciseCatalog.find(set.exerciseName);
        if (type == null || set.reps <= 0) continue;
        final e1rm = epleyE1rm(set.weightKg, set.reps);
        if (set.weightKg > 0) {
          final prev = weighted[type.name];
          weighted[type.name] = StrengthPoint(
            workout.date,
            math.max(prev?.topKg ?? 0, set.weightKg),
            math.max(prev?.e1rm ?? 0, e1rm),
          );
        }''')
patch(sp, '''      best.forEach((name, value) => history.putIfAbsent(name, () => []).add(value));
''', '''      best.forEach((name, value) => history.putIfAbsent(name, () => []).add(value));
      weighted.forEach((name, value) => points.putIfAbsent(name, () => []).add(value));
''')
patch(sp, '    return StrengthProgress._(period, start, workouts, sessions, changes);\n',
      '    return StrengthProgress._(period, start, workouts, sessions, changes, points);\n')
patch(sp, '''  int sessionsFor(String muscle) => sessions[muscle] ?? 0;
''', '''  int sessionsFor(String muscle) => sessions[muscle] ?? 0;

  /// Weighted exercises that mainly work [muscle], for the chart: at most
  /// [limit], the most often logged, in the exercise list's order so each
  /// keeps its colour.
  List<String> chartExercises(String muscle, {int limit = 8}) {
    final names = [
      for (final type in ExerciseCatalog.all)
        if (type.primary.contains(muscle) && (points[type.name]?.isNotEmpty ?? false)) type.name,
    ];
    if (names.length <= limit) return names;
    final kept = ([...names]..sort((a, b) => points[b]!.length.compareTo(points[a]!.length)))
        .take(limit)
        .toSet();
    return [for (final n in names) if (kept.contains(n)) n];
  }
''')

# --- Chart widget ------------------------------------------------------------------------------
(ROOT/'lib/widgets/strength_chart.dart').write_text(r'''import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Categorical colours in fixed order (dataviz reference palette), with
/// separate steps for the light and dark card surfaces.
const _lightSeries = [
  Color(0xFF257DE0), Color(0xFFF47230), Color(0xFF00B894), Color(0xFFF2A600),
  Color(0xFFEE7FAC), Color(0xFF008A17), Color(0xFF6A4CE2), Color(0xFFEC4647),
];
const _darkSeries = [
  Color(0xFF338CED), Color(0xFFE76624), Color(0xFF00A888), Color(0xFFD28E05),
  Color(0xFFE24D8B), Color(0xFF0AAC23), Color(0xFF9887EF), Color(0xFFEB6263),
];

Color seriesColor(BuildContext context, int index) {
  final colors = Theme.of(context).brightness == Brightness.dark ? _darkSeries : _lightSeries;
  return colors[index % colors.length];
}

/// "62.5" or "70" (to the nearest 0.1 kg).
String formatKg(double kg) {
  final r = (kg * 10).round() / 10;
  return r == r.roundToDouble() ? r.toStringAsFixed(0) : r.toStringAsFixed(1);
}

const _months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

DateTime _day(DateTime d) => DateTime(d.year, d.month, d.day);

class ChartSeries {
  final String name;
  final Color color;
  final List<(DateTime, double)> points;
  const ChartSeries(this.name, this.color, this.points);
}

/// Line chart of kg over time, from [start] to [end] (days).
class StrengthChart extends StatefulWidget {
  final List<ChartSeries> series;
  final DateTime start;
  final DateTime end;
  final double height;

  const StrengthChart({
    super.key,
    required this.series,
    required this.start,
    required this.end,
    this.height = 240,
  });

  @override
  State<StrengthChart> createState() => _StrengthChartState();
}

class _Geometry {
  static const left = 44.0, right = 10.0, top = 10.0, bottom = 26.0;

  final Size size;
  final DateTime start;
  final DateTime end;
  final double yMin;
  final double yMax;
  final double yStep;

  _Geometry(this.size, this.start, this.end, this.yMin, this.yMax, this.yStep);

  factory _Geometry.of(Size size, List<ChartSeries> series, DateTime start, DateTime end) {
    final values = [for (final s in series) for (final p in s.points) p.$2];
    var lo = values.reduce(math.min), hi = values.reduce(math.max);
    if (hi - lo < 1e-9) {
      final pad = math.max(hi * .1, 5);
      lo -= pad;
      hi += pad;
    }
    final step = _niceStep((hi - lo) / 4);
    final yMin = math.max(0.0, (lo / step).floor() * step);
    final yMax = (hi / step).ceil() * step;
    return _Geometry(size, _day(start), _day(end), yMin, yMax == yMin ? yMin + step : yMax, step);
  }

  static double _niceStep(double raw) {
    final mag = math.pow(10, (math.log(raw) / math.ln10).floor()).toDouble();
    final norm = raw / mag;
    final nice = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10;
    return nice * mag;
  }

  Rect get plot => Rect.fromLTRB(left, top, size.width - right, size.height - bottom);

  int get _days => math.max(1, end.difference(start).inDays);

  double x(DateTime d) =>
      plot.left + plot.width * (_day(d).difference(start).inDays / _days).clamp(0.0, 1.0);

  double y(double v) => plot.bottom - plot.height * (v - yMin) / (yMax - yMin);

  DateTime dateAt(double dx) => start.add(
      Duration(days: (((dx - plot.left) / plot.width).clamp(0.0, 1.0) * _days).round()));

  String xLabel(DateTime d) {
    if (_days <= 62) return '${d.day} ${_months[d.month - 1]}';
    if (_days <= 800) return "${_months[d.month - 1]} '${(d.year % 100).toString().padLeft(2, '0')}";
    return '${d.year}';
  }
}

class _StrengthChartState extends State<StrengthChart> {
  DateTime? _selected;

  void _select(_Geometry g, double dx) {
    // The workout day nearest the touch.
    DateTime? nearest;
    var best = double.infinity;
    for (final s in widget.series) {
      for (final p in s.points) {
        final d = (g.x(p.$1) - dx).abs();
        if (d < best) {
          best = d;
          nearest = _day(p.$1);
        }
      }
    }
    if (nearest != _selected) setState(() => _selected = nearest);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final labelStyle = (theme.textTheme.labelSmall ?? const TextStyle(fontSize: 11))
        .copyWith(color: scheme.onSurfaceVariant);
    final cardColor = theme.cardTheme.color ?? scheme.surface;

    return SizedBox(
      height: widget.height,
      child: LayoutBuilder(
        builder: (context, box) {
          final g = _Geometry.of(box.biggest, widget.series, widget.start, widget.end);
          final selected = _selected;
          final rows = selected == null
              ? const <(ChartSeries, double)>[]
              : [
                  for (final s in widget.series)
                    for (final p in s.points.where((p) => _day(p.$1) == selected).take(1))
                      (s, p.$2),
                ];
          final sx = selected == null ? 0.0 : g.x(selected);
          return Semantics(
            label: 'Strength chart. ${[
              for (final s in widget.series)
                '${s.name}: ${formatKg(s.points.first.$2)} to ${formatKg(s.points.last.$2)} kg',
            ].join('. ')}',
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTapDown: (d) => _select(g, d.localPosition.dx),
              onHorizontalDragStart: (d) => _select(g, d.localPosition.dx),
              onHorizontalDragUpdate: (d) => _select(g, d.localPosition.dx),
              child: Stack(
                clipBehavior: Clip.none,
                children: [
                  Positioned.fill(
                    child: CustomPaint(
                      painter: _ChartPainter(
                        g: g,
                        series: widget.series,
                        selected: selected,
                        labelStyle: labelStyle,
                        grid: scheme.onSurface.withValues(alpha: .08),
                        axis: scheme.onSurface.withValues(alpha: .25),
                        crosshair: scheme.onSurface.withValues(alpha: .35),
                        ring: cardColor,
                      ),
                    ),
                  ),
                  if (selected != null && rows.isNotEmpty)
                    Positioned(
                      top: 0,
                      left: sx < box.maxWidth / 2 ? sx + 10 : null,
                      right: sx >= box.maxWidth / 2 ? box.maxWidth - sx + 10 : null,
                      child: IgnorePointer(
                        child: _Tooltip(date: selected, rows: rows, color: cardColor),
                      ),
                    ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}

class _Tooltip extends StatelessWidget {
  final DateTime date;
  final List<(ChartSeries, double)> rows;
  final Color color;

  const _Tooltip({required this.date, required this.rows, required this.color});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      constraints: const BoxConstraints(maxWidth: 250),
      padding: const EdgeInsets.fromLTRB(10, 8, 10, 8),
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: scheme.outline),
        boxShadow: const [BoxShadow(color: Color(0x22000000), blurRadius: 8, offset: Offset(0, 2))],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '${date.day} ${_months[date.month - 1]} ${date.year}',
            style: TextStyle(fontSize: 12, color: scheme.onSurfaceVariant, fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 4),
          for (final (series, value) in rows)
            Padding(
              padding: const EdgeInsets.only(top: 2),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    width: 8,
                    height: 8,
                    decoration: BoxDecoration(color: series.color, shape: BoxShape.circle),
                  ),
                  const SizedBox(width: 6),
                  Flexible(
                    child: Text(
                      series.name,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 12),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    '${formatKg(value)} kg',
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

class _ChartPainter extends CustomPainter {
  final _Geometry g;
  final List<ChartSeries> series;
  final DateTime? selected;
  final TextStyle labelStyle;
  final Color grid;
  final Color axis;
  final Color crosshair;
  final Color ring;

  _ChartPainter({
    required this.g,
    required this.series,
    required this.selected,
    required this.labelStyle,
    required this.grid,
    required this.axis,
    required this.crosshair,
    required this.ring,
  });

  void _text(Canvas canvas, String text, Offset at, {double alignX = 0, double alignY = 0}) {
    final tp = TextPainter(
      text: TextSpan(text: text, style: labelStyle),
      textDirection: TextDirection.ltr,
    )..layout();
    tp.paint(canvas, at - Offset(tp.width * alignX, tp.height * alignY));
  }

  @override
  void paint(Canvas canvas, Size size) {
    final plot = g.plot;
    final gridPaint = Paint()
      ..color = grid
      ..strokeWidth = 1;

    // Horizontal grid and kg labels.
    for (var v = g.yMin; v <= g.yMax + 1e-9; v += g.yStep) {
      final y = g.y(v);
      canvas.drawLine(Offset(plot.left, y), Offset(plot.right, y), gridPaint);
      _text(canvas, formatKg(v), Offset(plot.left - 6, y), alignX: 1, alignY: .5);
    }
    // Baseline and date labels: start, middle, end.
    canvas.drawLine(Offset(plot.left, plot.bottom), Offset(plot.right, plot.bottom),
        Paint()..color = axis..strokeWidth = 1);
    final mid = g.start.add(Duration(days: g.end.difference(g.start).inDays ~/ 2));
    _text(canvas, g.xLabel(g.start), Offset(plot.left, plot.bottom + 6));
    _text(canvas, g.xLabel(mid), Offset(g.x(mid), plot.bottom + 6), alignX: .5);
    _text(canvas, g.xLabel(g.end), Offset(plot.right, plot.bottom + 6), alignX: 1);

    final sel = selected;
    if (sel != null) {
      final x = g.x(sel);
      canvas.drawLine(Offset(x, plot.top), Offset(x, plot.bottom),
          Paint()..color = crosshair..strokeWidth = 1);
    }

    for (final s in series) {
      final pts = [for (final p in s.points) Offset(g.x(p.$1), g.y(p.$2))];
      if (pts.length > 1) {
        final path = Path()..moveTo(pts.first.dx, pts.first.dy);
        for (final p in pts.skip(1)) {
          path.lineTo(p.dx, p.dy);
        }
        canvas.drawPath(
          path,
          Paint()
            ..color = s.color
            ..style = PaintingStyle.stroke
            ..strokeWidth = 2
            ..strokeJoin = StrokeJoin.round
            ..strokeCap = StrokeCap.round,
        );
      }
      // Dots when they don't crowd the line; always the latest one.
      final showAll = pts.length <= 16;
      for (var i = 0; i < pts.length; i++) {
        final isSelected = sel != null && DateTime(s.points[i].$1.year, s.points[i].$1.month, s.points[i].$1.day) == sel;
        if (!showAll && i != pts.length - 1 && !isSelected) continue;
        final r = isSelected ? 5.0 : 4.0;
        canvas.drawCircle(pts[i], r + 2, Paint()..color = ring);
        canvas.drawCircle(pts[i], r, Paint()..color = s.color);
      }
    }
  }

  @override
  bool shouldRepaint(covariant _ChartPainter old) =>
      old.series != series || old.selected != selected || old.g.size != g.size ||
      old.labelStyle != labelStyle || old.ring != ring;
}
''')

# --- Muscle group page ---------------------------------------------------------------------------
(ROOT/'lib/screens/muscle_strength_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../app_store.dart';
import '../calculations.dart';
import '../strength_progress.dart';
import '../widgets/strength_chart.dart';

const _gain = Color(0xFF1E9E5A);
const _loss = Color(0xFFE5484D);

/// Strength of one muscle group over time: a chart of kg per workout for
/// each exercise that mainly works it, and each exercise's change.
class MuscleStrengthScreen extends StatefulWidget {
  final AppStore store;
  final String muscle;
  final StatsPeriod period;

  const MuscleStrengthScreen({
    super.key,
    required this.store,
    required this.muscle,
    required this.period,
  });

  @override
  State<MuscleStrengthScreen> createState() => _MuscleStrengthScreenState();
}

class _MuscleStrengthScreenState extends State<MuscleStrengthScreen> {
  late StatsPeriod _period = widget.period;
  bool _e1rm = false;

  String get _since => _period.label.startsWith('1 ') ? _period.label.substring(2) : _period.label;

  Color _changeColor(double percent) {
    final r = percent.round();
    return r > 0 ? _gain : (r < 0 ? _loss : Theme.of(context).colorScheme.onSurfaceVariant);
  }

  @override
  Widget build(BuildContext context) {
    final stats = StrengthProgress.of(widget.store.workouts, _period);
    final muscle = widget.muscle;
    final percent = stats.percent(muscle);
    final sessions = stats.sessionsFor(muscle);
    final names = stats.chartExercises(muscle);
    final series = [
      for (var i = 0; i < names.length; i++)
        ChartSeries(names[i], seriesColor(context, i), [
          for (final p in stats.points[names[i]]!) (p.date, _e1rm ? p.e1rm : p.topKg),
        ]),
    ];
    final changes = [...stats.changesFor(muscle)]..sort((a, b) => b.percent.compareTo(a.percent));
    final muted = TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant);

    return Scaffold(
      appBar: AppBar(title: Text('$muscle strength')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 4, 16, 28),
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                percent == null ? '—' : formatChange(percent),
                style: TextStyle(
                  fontSize: 34,
                  height: 1.1,
                  fontWeight: FontWeight.w900,
                  color: percent == null ? muted.color : _changeColor(percent),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text(
                    'in the last $_since · $sessions session${sessions == 1 ? '' : 's'}',
                    style: muted,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          SizedBox(
            height: 44,
            child: ListView(
              scrollDirection: Axis.horizontal,
              children: [
                for (final period in StatsPeriod.values)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(
                      label: Text(period.label),
                      selected: _period == period,
                      onSelected: (_) => setState(() => _period = period),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          SegmentedButton<bool>(
            segments: const [
              ButtonSegment(value: false, label: Text('Weight lifted')),
              ButtonSegment(value: true, label: Text('Estimated 1RM')),
            ],
            selected: {_e1rm},
            onSelectionChanged: (s) => setState(() => _e1rm = s.first),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 14, 14, 12),
              child: series.isEmpty
                  ? Padding(
                      padding: const EdgeInsets.symmetric(vertical: 28, horizontal: 8),
                      child: Text(
                        'No weighted sets for $muscle in the last $_since. Log an exercise '
                        'for it from the list to see your strength over time.',
                        textAlign: TextAlign.center,
                        style: muted,
                      ),
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          _e1rm ? 'Estimated 1RM (kg)' : 'Heaviest weight lifted (kg)',
                          style: const TextStyle(fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 2),
                        Text('Touch the chart to see a workout.', style: muted.copyWith(fontSize: 12)),
                        const SizedBox(height: 10),
                        StrengthChart(
                          key: ValueKey('$_period $_e1rm'),
                          series: series,
                          start: stats.start,
                          end: DateTime.now(),
                        ),
                        const SizedBox(height: 12),
                        for (final s in series)
                          Padding(
                            padding: const EdgeInsets.symmetric(vertical: 4),
                            child: Row(
                              children: [
                                Container(
                                  width: 18,
                                  height: 4,
                                  decoration: BoxDecoration(
                                    color: s.color,
                                    borderRadius: BorderRadius.circular(2),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(s.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                                ),
                                Text(
                                  s.points.length == 1
                                      ? '${formatKg(s.points.first.$2)} kg'
                                      : '${formatKg(s.points.first.$2)} to ${formatKg(s.points.last.$2)} kg',
                                  style: muted,
                                ),
                              ],
                            ),
                          ),
                      ],
                    ),
            ),
          ),
          const SizedBox(height: 18),
          const Text(
            'Change by exercise',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 2),
          Text(
            'Estimated 1RM in your first and latest workouts of the period.',
            style: muted.copyWith(fontSize: 12),
          ),
          if (changes.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 12),
              child: Text(
                'Log an exercise for $muscle from the list in at least two workouts '
                'of the period to see its strength change.',
                style: muted,
              ),
            ),
          for (final c in changes)
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(c.exercise, style: const TextStyle(fontWeight: FontWeight.w800)),
              subtitle: Text(
                '${c.reps ? '${c.from.round()} to ${c.to.round()} reps' : '${c.from.toStringAsFixed(0)} to ${c.to.toStringAsFixed(0)} kg e1RM'}\n'
                '${shortDate(c.fromDate)} – ${shortDate(c.toDate)}',
              ),
              trailing: Text(
                formatChange(c.percent),
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: _changeColor(c.percent)),
              ),
            ),
        ],
      ),
    );
  }
}
''')

# --- Stats rows open the page --------------------------------------------------------------------
progress = 'lib/screens/body_progress_screen.dart'
patch(progress, "import '../strength_progress.dart';\n",
      "import '../strength_progress.dart';\nimport 'muscle_strength_screen.dart';\n")
text = (ROOT/progress).read_text()
a = text.index('  void _showDetails(String muscle, StrengthProgress stats) {')
b = text.index('  @override\n  Widget build(BuildContext context) {\n    final stats = StrengthProgress.of(widget.store.workouts, _period);')
(ROOT/progress).write_text(text[:a] + text[b:])
patch(progress, '                    onTap: () => _showDetails(muscle, stats),\n', '''                    onTap: () => Navigator.push(
                      context,
                      MaterialPageRoute<void>(
                        builder: (_) => MuscleStrengthScreen(
                          store: widget.store,
                          muscle: muscle,
                          period: _period,
                        ),
                      ),
                    ),
''')
patch(progress, "'latest workouts of the period. Tap a muscle group to see its exercises.',",
      "'latest workouts of the period. Tap a muscle group for its strength chart.',")

# --- Tests --------------------------------------------------------------------------------------
st = 'test/strength_progress_test.dart'
patch(st, """    await tester.tap(find.text('Chest'));
    await tester.pumpAndSettle();
    expect(find.text('Chest · +10%'), findsOneWidget);
    expect(find.text('Bench press'), findsOneWidget);
    expect(find.textContaining('80 to 88 kg e1RM'), findsOneWidget);
    expect(find.text('2 sessions in the last 10 years'), findsOneWidget);""", """    await tester.tap(find.text('Chest'));
    await tester.pumpAndSettle();
    expect(find.text('Chest strength'), findsOneWidget);
    expect(find.text('in the last 10 years · 2 sessions'), findsOneWidget);
    expect(find.text('+10%'), findsNWidgets(2)); // headline and the exercise row
    expect(find.byType(StrengthChart), findsOneWidget);
    expect(find.text('Heaviest weight lifted (kg)'), findsOneWidget);
    expect(find.text('60 to 66 kg'), findsOneWidget); // legend: weight lifted
    expect(find.textContaining('80 to 88 kg e1RM'), findsOneWidget);

    // Over one month the two workouts are well apart on the chart.
    await tester.tap(find.text('1 month'));
    await tester.pumpAndSettle();
    // Touch the right end of the chart: the latest workout's values.
    final chart = tester.getRect(find.byType(StrengthChart));
    await tester.tapAt(Offset(chart.right - 12, chart.center.dy));
    await tester.pump();
    expect(find.text('66 kg'), findsOneWidget);

    await tester.tap(find.text('Estimated 1RM'));
    await tester.pumpAndSettle();
    expect(find.text('Estimated 1RM (kg)'), findsOneWidget);
    expect(find.text('80 to 88 kg'), findsOneWidget);""")
patch(st, "import 'package:muscletrack_t2d/strength_progress.dart';\n",
      "import 'package:muscletrack_t2d/strength_progress.dart';\nimport 'package:muscletrack_t2d/widgets/strength_chart.dart';\n")
patch(st, """  test('a muscle group averages its exercises', () {""", """  test('chart points: heaviest weight and best e1RM per workout', () {
    final workouts = [
      _w(DateTime(2026, 12, 3), [_s('Bench press', 60, 10), _s('Bench press', 70, 3), _s('Push-up', 0, 20)]),
      _w(DateTime(2026, 12, 8), [_s('Bench press', 66, 10), _s('Pectoral fly', 30, 12)]),
    ];
    final p = StrengthProgress.of(workouts, StatsPeriod.week1, now: today);
    final bench = p.points['Bench press']!;
    expect(bench.map((e) => e.topKg), [70, 66]);
    expect(bench.first.e1rm, closeTo(80, 1e-9)); // 60 x 10 beats 70 x 3 (77)
    expect(p.points.containsKey('Push-up'), isFalse); // bodyweight: not charted
    expect(p.chartExercises('Chest'), ['Bench press', 'Pectoral fly']);
    expect(p.chartExercises('Chest', limit: 1), ['Bench press']);
    expect(formatKg(62.5), '62.5');
    expect(formatKg(70), '70');
    expect(formatKg(66 * (1 + 10 / 30)), '88');
  });

  test('a muscle group averages its exercises', () {""")

print('Applied v0.3.12 strength chart')
