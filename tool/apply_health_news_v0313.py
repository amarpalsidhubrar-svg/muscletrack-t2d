#!/usr/bin/env python3
"""v0.3.13: weekly health news.

- A "Health news" card on Home shows the latest research summaries; "See
  all" opens the news list, filtered by body part, and each item opens its
  summary with a link to the paper.
- The news comes from docs/news/feed.json in this repository, published on
  GitHub Pages (raw GitHub is the fallback). A scheduled weekly task writes
  it. The app keeps the last copy for offline use and checks for a new one
  at most every 6 hours (pull down to refresh).
- Information only: every list and article says it isn't health advice and
  that summaries are written with AI assistance.

Feed format (docs/news/feed.json):
  {"version": 1, "updated": "2026-12-14",
   "items": [{"id": "2026-12-14-quads-1", "published": "2026-12-14",
              "bodyPart": "Quads", "title": "...", "summary": "...",
              "studyType": "Randomised controlled trial",
              "source": "Journal name, 2026", "url": "https://doi.org/..."}]}

Run after tool/apply_morning_reminder_v0313.py. Android setup is in
tool/configure_news_android.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


patch('pubspec.yaml', '  in_app_update: ^5.0.0\n', '  in_app_update: ^5.0.0\n  url_launcher: ^6.3.2\n')

(ROOT/'lib/news.dart').write_text(r'''import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// One research summary.
class NewsItem {
  final String id;
  final DateTime published;
  final String bodyPart;
  final String title;
  final String summary;
  final String studyType;
  final String source;
  final String url;

  const NewsItem({
    required this.id,
    required this.published,
    required this.bodyPart,
    required this.title,
    required this.summary,
    this.studyType = '',
    this.source = '',
    this.url = '',
  });

  static NewsItem? tryParse(Object? json) {
    if (json is! Map) return null;
    final title = json['title'], summary = json['summary'];
    final published = DateTime.tryParse('${json['published'] ?? ''}');
    if (title is! String || summary is! String || title.trim().isEmpty || published == null) return null;
    final url = '${json['url'] ?? ''}'.trim();
    return NewsItem(
      id: '${json['id'] ?? '${published.toIso8601String()}-$title'}',
      published: published,
      bodyPart: '${json['bodyPart'] ?? 'Whole body'}'.trim(),
      title: title.trim(),
      summary: summary.trim(),
      studyType: '${json['studyType'] ?? ''}'.trim(),
      source: '${json['source'] ?? ''}'.trim(),
      // Only web links open in the browser.
      url: url.startsWith('https://') ? url : '',
    );
  }
}

class NewsFeed {
  final DateTime? updated;

  /// Newest first.
  final List<NewsItem> items;

  const NewsFeed(this.updated, this.items);

  /// Null when [text] is not a news feed.
  static NewsFeed? parse(String text) {
    try {
      final json = jsonDecode(text);
      if (json is! Map || json['items'] is! List) return null;
      final items = [
        for (final raw in json['items'] as List)
          if (NewsItem.tryParse(raw) case final item?) item,
      ]..sort((a, b) => b.published.compareTo(a.published));
      return NewsFeed(DateTime.tryParse('${json['updated'] ?? ''}'), items);
    } catch (_) {
      return null;
    }
  }

  List<String> get bodyParts => {for (final i in items) i.bodyPart}.toList()..sort();
}

typedef NewsFetcher = Future<String?> Function(Uri uri);

/// Downloads and caches the weekly news.
class NewsService extends ChangeNotifier {
  NewsService._();
  static final NewsService instance = NewsService._();

  static final sources = [
    Uri.parse('https://amarpalsidhubrar-svg.github.io/muscletrack-t2d/news/feed.json'),
    Uri.parse('https://raw.githubusercontent.com/amarpalsidhubrar-svg/muscletrack-t2d/main/docs/news/feed.json'),
  ];
  static const _cacheKey = 'health_news_feed';
  static const _fetchedKey = 'health_news_fetched_at';
  static const refreshEvery = Duration(hours: 6);

  /// Replaced in tests. Widget tests never touch the network.
  NewsFetcher fetcher = Platform.environment.containsKey('FLUTTER_TEST') ? (_) async => null : _httpGet;

  NewsFeed? feed;
  bool loading = false;

  /// The last download attempt failed and nothing newer is cached.
  bool offline = false;
  bool _cacheRead = false;

  Future<void> load({bool force = false}) async {
    if (loading) return;
    loading = true;
    try {
      // Notify only after an await: load() is called from initState, while
      // other listeners may be building.
      final prefs = await SharedPreferences.getInstance();
      notifyListeners();
      if (!_cacheRead) {
        _cacheRead = true;
        final cached = prefs.getString(_cacheKey);
        if (cached != null) feed = NewsFeed.parse(cached);
      }
      final last = DateTime.tryParse(prefs.getString(_fetchedKey) ?? '');
      if (!force && feed != null && last != null && DateTime.now().difference(last) < refreshEvery) {
        return;
      }
      for (final uri in sources) {
        final text = await fetcher(uri);
        final parsed = text == null ? null : NewsFeed.parse(text);
        if (parsed != null) {
          feed = parsed;
          offline = false;
          await prefs.setString(_cacheKey, text!);
          await prefs.setString(_fetchedKey, DateTime.now().toIso8601String());
          return;
        }
      }
      offline = true;
    } finally {
      loading = false;
      notifyListeners();
    }
  }

  @visibleForTesting
  void resetForTest() {
    feed = null;
    loading = false;
    offline = false;
    _cacheRead = false;
  }

  static Future<String?> _httpGet(Uri uri) async {
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 10);
    try {
      final request = await client.getUrl(uri);
      final response = await request.close().timeout(const Duration(seconds: 20));
      if (response.statusCode != 200) {
        await response.drain<void>();
        return null;
      }
      return await response.transform(utf8.decoder).join().timeout(const Duration(seconds: 20));
    } catch (_) {
      return null;
    } finally {
      client.close(force: true);
    }
  }
}
''')

(ROOT/'lib/screens/news_screen.dart').write_text(r'''import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../calculations.dart';
import '../news.dart';

const newsDisclaimer =
    'Health news summarises published research for general interest. It is not health '
    'advice. Summaries are written with AI assistance and may contain mistakes, so check '
    'the original paper, and talk to a health professional before changing your training '
    'or treatment.';

/// All news items, filtered by body part.
class NewsScreen extends StatefulWidget {
  const NewsScreen({super.key});

  @override
  State<NewsScreen> createState() => _NewsScreenState();
}

class _NewsScreenState extends State<NewsScreen> {
  String? _part;

  @override
  void initState() {
    super.initState();
    NewsService.instance.load();
  }

  @override
  Widget build(BuildContext context) {
    final news = NewsService.instance;
    return ListenableBuilder(
      listenable: news,
      builder: (context, _) {
        final scheme = Theme.of(context).colorScheme;
        final muted = TextStyle(color: scheme.onSurfaceVariant);
        final feed = news.feed;
        final items = [
          for (final i in feed?.items ?? const <NewsItem>[])
            if (_part == null || i.bodyPart == _part) i,
        ];
        return Scaffold(
          appBar: AppBar(title: const Text('Health news')),
          body: RefreshIndicator(
            onRefresh: () => news.load(force: true),
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 32),
              children: [
                Text(
                  feed?.updated == null
                      ? 'New research summaries every week.'
                      : 'Updated ${shortDate(feed!.updated!)} · new research summaries every week.',
                  style: muted,
                ),
                if (news.offline && feed == null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text('Can\'t reach the news right now. Pull down to try again.', style: muted),
                  ),
                if (feed != null && feed.bodyParts.length > 1) ...[
                  const SizedBox(height: 10),
                  SizedBox(
                    height: 44,
                    child: ListView(
                      scrollDirection: Axis.horizontal,
                      children: [
                        for (final part in <String?>[null, ...feed.bodyParts])
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: ChoiceChip(
                              label: Text(part ?? 'All'),
                              selected: _part == part,
                              onSelected: (_) => setState(() => _part = part),
                            ),
                          ),
                      ],
                    ),
                  ),
                ],
                const SizedBox(height: 8),
                if (news.loading && feed == null)
                  const Padding(
                    padding: EdgeInsets.all(32),
                    child: Center(child: CircularProgressIndicator()),
                  ),
                if (!news.loading && items.isEmpty)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 24),
                    child: Text('No news yet. Check back soon.', style: muted, textAlign: TextAlign.center),
                  ),
                for (final item in items) NewsTile(item: item),
                const SizedBox(height: 16),
                Text(newsDisclaimer, style: muted.copyWith(fontSize: 12)),
              ],
            ),
          ),
        );
      },
    );
  }
}

class NewsTile extends StatelessWidget {
  final NewsItem item;
  const NewsTile({super.key, required this.item});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: () => Navigator.push(
          context,
          MaterialPageRoute<void>(builder: (_) => NewsArticleScreen(item: item)),
        ),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  _PartChip(item.bodyPart),
                  const SizedBox(width: 8),
                  Text(shortDate(item.published), style: TextStyle(color: scheme.onSurfaceVariant, fontSize: 12)),
                ],
              ),
              const SizedBox(height: 8),
              Text(item.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
              if (item.source.isNotEmpty) ...[
                const SizedBox(height: 4),
                Text(item.source, style: TextStyle(color: scheme.onSurfaceVariant, fontSize: 12)),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _PartChip extends StatelessWidget {
  final String part;
  const _PartChip(this.part);

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(
        color: scheme.primary.withValues(alpha: .12),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Text(part, style: TextStyle(color: scheme.primary, fontSize: 12, fontWeight: FontWeight.w800)),
    );
  }
}

/// One summary with a link to the paper.
class NewsArticleScreen extends StatelessWidget {
  final NewsItem item;
  const NewsArticleScreen({super.key, required this.item});

  Future<void> _open(BuildContext context) async {
    final ok = await launchUrl(Uri.parse(item.url), mode: LaunchMode.externalApplication);
    if (!ok && context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Couldn\'t open the paper. Check your internet connection.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final muted = TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant);
    return Scaffold(
      appBar: AppBar(title: const Text('Health news')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 4, 16, 32),
        children: [
          Row(
            children: [
              _PartChip(item.bodyPart),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  [shortDate(item.published), if (item.studyType.isNotEmpty) item.studyType].join(' · '),
                  style: muted.copyWith(fontSize: 12),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(item.title, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900)),
          const SizedBox(height: 14),
          Text(item.summary, style: const TextStyle(fontSize: 16, height: 1.45)),
          if (item.source.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Source', style: muted.copyWith(fontWeight: FontWeight.w700)),
            Text(item.source),
          ],
          if (item.url.isNotEmpty) ...[
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: () => _open(context),
              icon: const Icon(Icons.open_in_new_rounded),
              label: const Text('Read the paper'),
            ),
          ],
          const SizedBox(height: 20),
          Text(newsDisclaimer, style: muted.copyWith(fontSize: 12)),
        ],
      ),
    );
  }
}
''')

(ROOT/'lib/widgets/news_card.dart').write_text(r'''import 'package:flutter/material.dart';

import '../news.dart';
import '../screens/news_screen.dart';

/// Home: the latest research summaries.
class HealthNewsCard extends StatefulWidget {
  const HealthNewsCard({super.key});

  @override
  State<HealthNewsCard> createState() => _HealthNewsCardState();
}

class _HealthNewsCardState extends State<HealthNewsCard> {
  @override
  void initState() {
    super.initState();
    NewsService.instance.load();
  }

  void _openAll() => Navigator.push(
        context,
        MaterialPageRoute<void>(builder: (_) => const NewsScreen()),
      );

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: NewsService.instance,
      builder: (context, _) {
        final scheme = Theme.of(context).colorScheme;
        final items = NewsService.instance.feed?.items.take(2).toList() ?? const <NewsItem>[];
        return Card(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(15, 12, 8, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.newspaper_rounded),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text('Health news', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900)),
                    ),
                    TextButton(onPressed: _openAll, child: const Text('See all')),
                  ],
                ),
                if (items.isEmpty)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(0, 2, 8, 8),
                    child: Text(
                      'Weekly summaries of new exercise research, by body part.',
                      style: TextStyle(color: scheme.onSurfaceVariant, fontSize: 13),
                    ),
                  ),
                for (final item in items)
                  InkWell(
                    borderRadius: BorderRadius.circular(12),
                    onTap: () => Navigator.push(
                      context,
                      MaterialPageRoute<void>(builder: (_) => NewsArticleScreen(item: item)),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(0, 6, 8, 6),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            item.bodyPart.toUpperCase(),
                            style: TextStyle(
                              color: scheme.primary,
                              fontSize: 11,
                              fontWeight: FontWeight.w900,
                              letterSpacing: .8,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(item.title, style: const TextStyle(fontWeight: FontWeight.w700)),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),
        );
      },
    );
  }
}
''')

home = 'lib/screens/home_screen.dart'
patch(home, "import '../widgets/medication_card.dart';\n",
      "import '../widgets/medication_card.dart';\nimport '../widgets/news_card.dart';\n")
patch(home, '''        const SizedBox(height: 12),
        MedicationLogCard(store: store),
''', '''        const SizedBox(height: 12),
        const HealthNewsCard(),
        const SizedBox(height: 12),
        MedicationLogCard(store: store),
''')

patch('lib/screens/about_screen.dart',
      "This version does not send workout records to the developer, does not use a developer-operated cloud database, and does not include advertising or analytics services.\\n\\n'",
      "This version does not send workout records to the developer, does not use a developer-operated cloud database, and does not include advertising or analytics services. Health news is downloaded from the MuscleTrack website on GitHub; no personal information is sent.\\n\\n'")

(ROOT/'test/health_news_test.dart').write_text(r"""import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/news.dart';
import 'package:muscletrack_t2d/screens/news_screen.dart';
import 'package:muscletrack_t2d/widgets/news_card.dart';
import 'package:shared_preferences/shared_preferences.dart';

String _feed(List<Map<String, Object?>> items) => jsonEncode({'version': 1, 'updated': '2026-12-14', 'items': items});

final _items = [
  {
    'id': 'a', 'published': '2026-12-14', 'bodyPart': 'Quads',
    'title': 'Slow squats build as much strength as fast ones',
    'summary': 'A trial in 60 adults compared two squat tempos over 8 weeks.',
    'studyType': 'Randomised controlled trial', 'source': 'Journal of Strength Research, 2026',
    'url': 'https://doi.org/10.0000/example',
  },
  {
    'id': 'b', 'published': '2026-12-10', 'bodyPart': 'Chest',
    'title': 'Bench press grip width and chest activation',
    'summary': 'Wider grips increased chest muscle activity in trained lifters.',
    'source': 'Sports Medicine, 2026', 'url': 'javascript:alert(1)',
  },
  {'title': 'Missing date is skipped', 'summary': 'x'},
];

void main() {
  final news = NewsService.instance;
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    news.resetForTest();
  });

  test('the feed is parsed newest first; bad items and links are dropped', () {
    final feed = NewsFeed.parse(_feed(_items))!;
    expect(feed.items.map((i) => i.id), ['a', 'b']);
    expect(feed.items.first.studyType, 'Randomised controlled trial');
    expect(feed.items.last.url, ''); // not an https link
    expect(feed.bodyParts, ['Chest', 'Quads']);
    expect(NewsFeed.parse('not json'), isNull);
    expect(NewsFeed.parse('{"items": 3}'), isNull);
  });

  test('downloads, caches and falls back to the second source', () async {
    final asked = <Uri>[];
    news.fetcher = (uri) async {
      asked.add(uri);
      return uri == NewsService.sources.last ? _feed(_items) : null;
    };
    await news.load();
    expect(asked, NewsService.sources);
    expect(news.feed!.items, hasLength(2));
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getString('health_news_feed'), isNotNull);

    // Within 6 hours the cached copy is used.
    asked.clear();
    news.resetForTest();
    await news.load();
    expect(asked, isEmpty);
    expect(news.feed!.items, hasLength(2));

    // Offline with nothing cached.
    SharedPreferences.setMockInitialValues({});
    news.resetForTest();
    news.fetcher = (_) async => null;
    await news.load();
    expect(news.feed, isNull);
    expect(news.offline, isTrue);
  });

  testWidgets('Home card, news list with body part filter, and an article', (tester) async {
    tester.view.physicalSize = const Size(1200, 3200);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    news.fetcher = (_) async => _feed(_items);
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: SingleChildScrollView(child: HealthNewsCard()))));
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
    await tester.pump();
    expect(find.text('Health news'), findsOneWidget);
    expect(find.text('Slow squats build as much strength as fast ones'), findsOneWidget);
    expect(find.text('QUADS'), findsOneWidget);

    await tester.tap(find.text('See all'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Updated 14 Dec 2026'), findsOneWidget);
    expect(find.text('Bench press grip width and chest activation'), findsOneWidget);
    expect(find.textContaining('It is not health advice'), findsOneWidget);
    await tester.tap(find.widgetWithText(ChoiceChip, 'Chest'));
    await tester.pump();
    expect(find.text('Slow squats build as much strength as fast ones'), findsNothing);
    await tester.tap(find.widgetWithText(ChoiceChip, 'All'));
    await tester.pump();

    await tester.tap(find.text('Slow squats build as much strength as fast ones'));
    await tester.pumpAndSettle();
    expect(find.byType(NewsArticleScreen), findsOneWidget);
    expect(find.text('A trial in 60 adults compared two squat tempos over 8 weeks.'), findsOneWidget);
    expect(find.textContaining('Randomised controlled trial'), findsOneWidget);
    expect(find.text('Read the paper'), findsOneWidget);
  });

  testWidgets('an article without a safe link has no button', (tester) async {
    final feed = NewsFeed.parse(_feed(_items))!;
    await tester.pumpWidget(MaterialApp(home: NewsArticleScreen(item: feed.items.last)));
    expect(find.text('Read the paper'), findsNothing);
  });
}
""")

print('Applied v0.3.13 health news')
