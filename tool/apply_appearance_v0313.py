#!/usr/bin/env python3
"""v0.3.13: appearance settings.

More > Appearance lets users choose, per device:
  - a one-tap theme (Classic, Ocean, Sunset, Forest, Berry, Lavender,
    Desert, Steel or Citrus) that sets the four choices below together
  - wallpaper: Default or one of 12 soft gradients, each with its own
    night-mode colours
  - accent colour for buttons and highlights: Default, Green, Ocean,
    Violet, Coral, Amber, Teal, Pink or Graphite
  - font colour: Default, Charcoal, Navy, Forest, Plum, Cocoa, Teal,
    Burgundy, Indigo or Slate (a light variant is used in night mode)
  - text size: Small, Default, Large or Extra large
  - font: Default (Roboto), Atkinson Hyperlegible, Lato, Poppins, Barlow,
    PT Serif, Space Mono, Comic Neue or Patrick Hand, bundled under the
    SIL Open Font License
A preview at the top shows the choices; night mode can be switched there
too. The wallpaper is painted behind each page (so pages stay opaque
during transitions); text size scales on top of the phone's own setting.

Run after tool/apply_medications_v0313.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch(path, old, new, count=1):
    f = ROOT/path
    text = f.read_text()
    if text.count(old) != count:
        raise SystemExit(f'{path}: expected {count} match(es) for {old!r}, found {text.count(old)}')
    f.write_text(text.replace(old, new))


for font in ['AtkinsonHyperlegible-Regular.ttf', 'AtkinsonHyperlegible-Bold.ttf', 'Lato-Regular.ttf',
             'Lato-Bold.ttf', 'Lato-Black.ttf', 'PT_Serif-Web-Regular.ttf', 'PT_Serif-Web-Bold.ttf',
             'ComicNeue-Regular.ttf', 'ComicNeue-Bold.ttf', 'Poppins-Regular.ttf', 'Poppins-Bold.ttf',
             'Poppins-Black.ttf', 'Barlow-Regular.ttf', 'Barlow-Bold.ttf', 'SpaceMono-Regular.ttf',
             'SpaceMono-Bold.ttf', 'PatrickHand-Regular.ttf']:
    if not (ROOT/'assets/fonts'/font).exists():
        raise SystemExit(f'missing assets/fonts/{font}')

patch('pubspec.yaml', '''  assets:
    - assets/bodymap/
''', '''  assets:
    - assets/bodymap/
    - assets/fonts/licenses/
  fonts:
    - family: AtkinsonHyperlegible
      fonts:
        - asset: assets/fonts/AtkinsonHyperlegible-Regular.ttf
        - asset: assets/fonts/AtkinsonHyperlegible-Bold.ttf
          weight: 700
    - family: Lato
      fonts:
        - asset: assets/fonts/Lato-Regular.ttf
        - asset: assets/fonts/Lato-Bold.ttf
          weight: 700
        - asset: assets/fonts/Lato-Black.ttf
          weight: 900
    - family: PTSerif
      fonts:
        - asset: assets/fonts/PT_Serif-Web-Regular.ttf
        - asset: assets/fonts/PT_Serif-Web-Bold.ttf
          weight: 700
    - family: ComicNeue
      fonts:
        - asset: assets/fonts/ComicNeue-Regular.ttf
        - asset: assets/fonts/ComicNeue-Bold.ttf
          weight: 700
    - family: Poppins
      fonts:
        - asset: assets/fonts/Poppins-Regular.ttf
        - asset: assets/fonts/Poppins-Bold.ttf
          weight: 700
        - asset: assets/fonts/Poppins-Black.ttf
          weight: 900
    - family: Barlow
      fonts:
        - asset: assets/fonts/Barlow-Regular.ttf
        - asset: assets/fonts/Barlow-Bold.ttf
          weight: 700
    - family: SpaceMono
      fonts:
        - asset: assets/fonts/SpaceMono-Regular.ttf
        - asset: assets/fonts/SpaceMono-Bold.ttf
          weight: 700
    - family: PatrickHand
      fonts:
        - asset: assets/fonts/PatrickHand-Regular.ttf
''')

(ROOT/'lib/appearance.dart').write_text(r'''import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

class WallpaperPreset {
  final String id;
  final String name;

  /// Top-to-bottom gradient for light and night mode; null keeps the
  /// theme's own background.
  final List<Color>? light;
  final List<Color>? dark;

  const WallpaperPreset(this.id, this.name, [this.light, this.dark]);
}

class FontColourPreset {
  final String id;
  final String name;
  final Color? light;
  final Color? dark;

  const FontColourPreset(this.id, this.name, [this.light, this.dark]);

  Color? forBrightness(Brightness b) => b == Brightness.dark ? dark : light;
}

class AccentPreset {
  final String id;
  final String name;

  /// Null keeps the theme's own colours (green by day, blue at night).
  final Color? light;
  final Color? dark;

  const AccentPreset(this.id, this.name, [this.light, this.dark]);

  Color? forBrightness(Brightness b) => b == Brightness.dark ? dark : light;
}

/// A named combination of wallpaper, accent, font colour and font.
class ThemePreset {
  final String id;
  final String name;
  final String wallpaper;
  final String accent;
  final String fontColour;
  final String font;

  const ThemePreset(this.id, this.name, this.wallpaper, this.accent, this.fontColour, this.font);
}

class FontPreset {
  final String id;
  final String name;
  final String description;

  /// Null for the theme's default font.
  final String? family;

  const FontPreset(this.id, this.name, this.description, [this.family]);
}

const wallpapers = [
  WallpaperPreset('default', 'Default'),
  WallpaperPreset('mint', 'Mint', [Color(0xFFDDF5EA), Color(0xFFF7FBF9)], [Color(0xFF0C1F19), Color(0xFF0B111A)]),
  WallpaperPreset('sky', 'Sky', [Color(0xFFDCEBFF), Color(0xFFF7FAFF)], [Color(0xFF0C1A2E), Color(0xFF0B111A)]),
  WallpaperPreset('sunrise', 'Sunrise', [Color(0xFFFFE3D3), Color(0xFFFFF8F2)], [Color(0xFF2A160F), Color(0xFF0B111A)]),
  WallpaperPreset('lavender', 'Lavender', [Color(0xFFEAE1FF), Color(0xFFFAF7FF)], [Color(0xFF1A1430), Color(0xFF0B111A)]),
  WallpaperPreset('sand', 'Sand', [Color(0xFFF3E9D2), Color(0xFFFCFAF4)], [Color(0xFF211C12), Color(0xFF0B111A)]),
  WallpaperPreset('rose', 'Rose', [Color(0xFFFFDDE7), Color(0xFFFFF7F9)], [Color(0xFF2B111C), Color(0xFF0B111A)]),
  WallpaperPreset('ocean', 'Ocean', [Color(0xFFC9DFFF), Color(0xFFEEF5FF)], [Color(0xFF0A1B36), Color(0xFF0B111A)]),
  WallpaperPreset('peach', 'Peach', [Color(0xFFFFD9C2), Color(0xFFFFF5EC)], [Color(0xFF2C190F), Color(0xFF0B111A)]),
  WallpaperPreset('citrus', 'Citrus', [Color(0xFFE6F5BE), Color(0xFFFBFDF0)], [Color(0xFF17200B), Color(0xFF0B111A)]),
  WallpaperPreset('slate', 'Slate', [Color(0xFFDDE3EA), Color(0xFFF6F8FA)], [Color(0xFF161C26), Color(0xFF0B111A)]),
  WallpaperPreset('aurora', 'Aurora', [Color(0xFFD3F5E8), Color(0xFFE4E0FF), Color(0xFFF7F8FF)],
      [Color(0xFF0B2A23), Color(0xFF1B1838), Color(0xFF0B111A)]),
  WallpaperPreset('dusk', 'Dusk', [Color(0xFFE4D9FF), Color(0xFFFFDFD0), Color(0xFFFFF8F2)],
      [Color(0xFF1F1735), Color(0xFF2B1812), Color(0xFF0B111A)]),
];

/// White text on each light accent is at least 4.5:1; dark text on each
/// night accent at least 7:1.
const accents = [
  AccentPreset('default', 'Default'),
  AccentPreset('green', 'Green', Color(0xFF067A57), Color(0xFF5FD4A0)),
  AccentPreset('ocean', 'Ocean', Color(0xFF1E6FD9), Color(0xFF7DB8FF)),
  AccentPreset('violet', 'Violet', Color(0xFF6A4CE2), Color(0xFFB9A8FF)),
  AccentPreset('coral', 'Coral', Color(0xFFC63A2E), Color(0xFFFF9C8F)),
  AccentPreset('amber', 'Amber', Color(0xFF9A5800), Color(0xFFFFC266)),
  AccentPreset('teal', 'Teal', Color(0xFF00796B), Color(0xFF5FD4C4)),
  AccentPreset('pink', 'Pink', Color(0xFFC2185B), Color(0xFFFF8FB8)),
  AccentPreset('graphite', 'Graphite', Color(0xFF37474F), Color(0xFFB0BEC5)),
];

const themePresets = [
  ThemePreset('classic', 'Classic', 'default', 'default', 'default', 'default'),
  ThemePreset('ocean', 'Ocean', 'ocean', 'ocean', 'navy', 'lato'),
  ThemePreset('sunset', 'Sunset', 'dusk', 'coral', 'cocoa', 'poppins'),
  ThemePreset('forest', 'Forest', 'mint', 'teal', 'forest', 'serif'),
  ThemePreset('berry', 'Berry', 'rose', 'pink', 'plum', 'poppins'),
  ThemePreset('lavender', 'Lavender', 'lavender', 'violet', 'indigo', 'atkinson'),
  ThemePreset('desert', 'Desert', 'sand', 'amber', 'cocoa', 'barlow'),
  ThemePreset('steel', 'Steel', 'slate', 'graphite', 'charcoal', 'spacemono'),
  ThemePreset('citrus', 'Citrus', 'citrus', 'green', 'forest', 'casual'),
];

/// Each colour is at least 7:1 against the light wallpapers (light) and
/// the night backgrounds (dark).
const fontColours = [
  FontColourPreset('default', 'Default'),
  FontColourPreset('charcoal', 'Charcoal', Color(0xFF1F2933), Color(0xFFE6EAF0)),
  FontColourPreset('navy', 'Navy', Color(0xFF14284B), Color(0xFFC9DAF8)),
  FontColourPreset('forest', 'Forest', Color(0xFF123D2E), Color(0xFFBFE8D5)),
  FontColourPreset('plum', 'Plum', Color(0xFF4A1942), Color(0xFFF0CDEB)),
  FontColourPreset('cocoa', 'Cocoa', Color(0xFF4A2C1A), Color(0xFFF1D9C7)),
  FontColourPreset('teal', 'Teal', Color(0xFF0B4F4A), Color(0xFFB2EDE6)),
  FontColourPreset('burgundy', 'Burgundy', Color(0xFF5A1A2B), Color(0xFFF5C6D3)),
  FontColourPreset('indigo', 'Indigo', Color(0xFF2A2A6E), Color(0xFFCFCFFF)),
  FontColourPreset('slate', 'Slate', Color(0xFF2F3E4E), Color(0xFFD5DEE8)),
];

const textSizes = <(double, String)>[
  (0.9, 'Small'),
  (1.0, 'Default'),
  (1.15, 'Large'),
  (1.3, 'Extra large'),
];

const fonts = [
  FontPreset('default', 'Default', 'Roboto, the standard Android font'),
  FontPreset('atkinson', 'Atkinson Hyperlegible', 'Designed to be easy to read', 'AtkinsonHyperlegible'),
  FontPreset('lato', 'Lato', 'Clean and friendly', 'Lato'),
  FontPreset('poppins', 'Poppins', 'Modern and geometric', 'Poppins'),
  FontPreset('barlow', 'Barlow', 'Sporty and compact', 'Barlow'),
  FontPreset('serif', 'PT Serif', 'A classic book style', 'PTSerif'),
  FontPreset('spacemono', 'Space Mono', 'Techy and monospaced', 'SpaceMono'),
  FontPreset('casual', 'Comic Neue', 'Casual and light-hearted', 'ComicNeue'),
  FontPreset('handwritten', 'Patrick Hand', 'Handwritten', 'PatrickHand'),
];

T _byId<T>(List<T> list, String id, String Function(T) idOf) =>
    list.firstWhere((e) => idOf(e) == id, orElse: () => list.first);

/// The user's appearance choices, saved on the device.
class AppearanceController extends ChangeNotifier {
  AppearanceController._();
  static final AppearanceController instance = AppearanceController._();

  static const _wallpaperKey = 'muscletrack_wallpaper';
  static const _fontColourKey = 'muscletrack_font_colour';
  static const _textSizeKey = 'muscletrack_text_size';
  static const _fontKey = 'muscletrack_font';
  static const _accentKey = 'muscletrack_accent';

  WallpaperPreset wallpaper = wallpapers.first;
  FontColourPreset fontColour = fontColours.first;
  double textScale = 1.0;
  FontPreset font = fonts.first;
  AccentPreset accent = accents.first;

  bool get isDefault =>
      wallpaper == wallpapers.first &&
      fontColour == fontColours.first &&
      textScale == 1.0 &&
      font == fonts.first &&
      accent == accents.first;

  /// The theme whose four choices are all in use, if any.
  ThemePreset? get currentTheme {
    for (final p in themePresets) {
      if (p.wallpaper == wallpaper.id && p.accent == accent.id && p.fontColour == fontColour.id && p.font == font.id) {
        return p;
      }
    }
    return null;
  }

  Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    wallpaper = _byId(wallpapers, prefs.getString(_wallpaperKey) ?? '', (w) => w.id);
    fontColour = _byId(fontColours, prefs.getString(_fontColourKey) ?? '', (c) => c.id);
    final scale = prefs.getDouble(_textSizeKey) ?? 1.0;
    textScale = textSizes.any((s) => s.$1 == scale) ? scale : 1.0;
    font = _byId(fonts, prefs.getString(_fontKey) ?? '', (f) => f.id);
    accent = _byId(accents, prefs.getString(_accentKey) ?? '', (c) => c.id);
  }

  Future<void> _save() async {
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_wallpaperKey, wallpaper.id);
    await prefs.setString(_fontColourKey, fontColour.id);
    await prefs.setDouble(_textSizeKey, textScale);
    await prefs.setString(_fontKey, font.id);
    await prefs.setString(_accentKey, accent.id);
  }

  Future<void> setAccent(AccentPreset value) async {
    accent = value;
    await _save();
  }

  /// Sets wallpaper, accent, font colour and font together; text size stays.
  Future<void> applyTheme(ThemePreset p) async {
    wallpaper = _byId(wallpapers, p.wallpaper, (w) => w.id);
    accent = _byId(accents, p.accent, (c) => c.id);
    fontColour = _byId(fontColours, p.fontColour, (c) => c.id);
    font = _byId(fonts, p.font, (f) => f.id);
    await _save();
  }

  Future<void> setWallpaper(WallpaperPreset value) async {
    wallpaper = value;
    await _save();
  }

  Future<void> setFontColour(FontColourPreset value) async {
    fontColour = value;
    await _save();
  }

  Future<void> setTextScale(double value) async {
    textScale = value;
    await _save();
  }

  Future<void> setFont(FontPreset value) async {
    font = value;
    await _save();
  }

  Future<void> reset() async {
    wallpaper = wallpapers.first;
    fontColour = fontColours.first;
    textScale = 1.0;
    font = fonts.first;
    accent = accents.first;
    await _save();
  }
}

/// Applies the appearance choices to a light or dark theme.
ThemeData applyAppearance(ThemeData base, [AppearanceController? controller]) {
  final a = controller ?? AppearanceController.instance;
  var theme = base;
  final accent = a.accent.forBrightness(base.brightness);
  if (accent != null) {
    final dark = base.brightness == Brightness.dark;
    final seeded = ColorScheme.fromSeed(seedColor: accent, brightness: base.brightness);
    theme = theme.copyWith(
      colorScheme: theme.colorScheme.copyWith(
        primary: accent,
        onPrimary: dark ? const Color(0xFF07121F) : Colors.white,
        primaryContainer: seeded.primaryContainer,
        onPrimaryContainer: seeded.onPrimaryContainer,
        secondary: seeded.secondary,
        onSecondary: seeded.onSecondary,
        secondaryContainer: seeded.secondaryContainer,
        onSecondaryContainer: seeded.onSecondaryContainer,
        tertiary: seeded.tertiary,
      ),
      navigationBarTheme: theme.navigationBarTheme.copyWith(indicatorColor: seeded.secondaryContainer),
    );
  }
  final colour = a.fontColour.forBrightness(base.brightness);
  final family = a.font.family;
  if (colour != null || family != null) {
    theme = theme.copyWith(
      textTheme: theme.textTheme.apply(fontFamily: family, bodyColor: colour, displayColor: colour),
      primaryTextTheme: theme.primaryTextTheme.apply(fontFamily: family),
      colorScheme: colour == null ? theme.colorScheme : theme.colorScheme.copyWith(onSurface: colour),
      appBarTheme: colour == null ? theme.appBarTheme : theme.appBarTheme.copyWith(foregroundColor: colour),
    );
  }
  final light = a.wallpaper.light, dark = a.wallpaper.dark;
  if (light != null && dark != null) {
    const platforms = PageTransitionsTheme();
    theme = theme.copyWith(
      scaffoldBackgroundColor: Colors.transparent,
      appBarTheme: theme.appBarTheme.copyWith(backgroundColor: Colors.transparent),
      pageTransitionsTheme: PageTransitionsTheme(builders: {
        for (final entry in platforms.builders.entries)
          entry.key: WallpaperTransitionsBuilder(entry.value, light: light, dark: dark),
      }),
    );
  }
  return theme;
}

/// Scales text by the chosen size, on top of the phone's own setting.
Widget appearanceBuilder(BuildContext context, Widget? child) {
  final mq = MediaQuery.of(context);
  final scale = AppearanceController.instance.textScale;
  if (scale == 1.0) return child!;
  return MediaQuery(
    data: mq.copyWith(textScaler: TextScaler.linear(mq.textScaler.scale(14) / 14 * scale)),
    child: child!,
  );
}

/// Paints the wallpaper behind each page, so pages stay opaque while they
/// slide over each other.
class WallpaperTransitionsBuilder extends PageTransitionsBuilder {
  final PageTransitionsBuilder inner;
  final List<Color> light;
  final List<Color> dark;

  const WallpaperTransitionsBuilder(this.inner, {required this.light, required this.dark});

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) {
    final colors = Theme.of(context).brightness == Brightness.dark ? dark : light;
    return inner.buildTransitions(
      route,
      context,
      animation,
      secondaryAnimation,
      DecoratedBox(
        decoration: BoxDecoration(
          gradient: LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: colors),
        ),
        child: child,
      ),
    );
  }
}

/// Adds the bundled fonts' licences to the app's licence page.
void registerFontLicenses() {
  const files = {
    'Atkinson Hyperlegible': 'OFL-atkinsonhyperlegible.txt',
    'Lato': 'OFL-lato.txt',
    'PT Serif': 'OFL-ptserif.txt',
    'Comic Neue': 'OFL-comicneue.txt',
    'Poppins': 'OFL-poppins.txt',
    'Barlow': 'OFL-barlow.txt',
    'Space Mono': 'OFL-spacemono.txt',
    'Patrick Hand': 'OFL-patrickhand.txt',
  };
  LicenseRegistry.addLicense(() async* {
    for (final entry in files.entries) {
      final text = await rootBundle.loadString('assets/fonts/licenses/${entry.value}');
      yield LicenseEntryWithLineBreaks([entry.key], text);
    }
  });
}
''')

(ROOT/'lib/screens/appearance_screen.dart').write_text(r'''import 'package:flutter/material.dart';

import '../appearance.dart';
import '../theme_controller.dart';

/// Wallpaper, font colour, text size and font.
class AppearanceScreen extends StatelessWidget {
  const AppearanceScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final a = AppearanceController.instance;
    return ListenableBuilder(
      listenable: Listenable.merge([a, ThemeController.instance]),
      builder: (context, _) {
        final theme = Theme.of(context);
        final scheme = theme.colorScheme;
        final dark = theme.brightness == Brightness.dark;
        Widget heading(String text) => Padding(
              padding: const EdgeInsets.fromLTRB(4, 20, 4, 8),
              child: Text(text, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900)),
            );
        return Scaffold(
          appBar: AppBar(title: const Text('Appearance')),
          body: ListView(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 32),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Preview', style: theme.textTheme.labelMedium?.copyWith(color: scheme.onSurfaceVariant)),
                      const SizedBox(height: 6),
                      Text('Good morning', style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w900)),
                      const SizedBox(height: 4),
                      Text('Your training, clearly tracked. 3 workouts this week.', style: theme.textTheme.bodyLarge),
                    ],
                  ),
                ),
              ),
              Card(
                child: SwitchListTile(
                  secondary: Icon(dark ? Icons.dark_mode_rounded : Icons.light_mode_rounded),
                  title: const Text('Night mode'),
                  value: ThemeController.instance.isDark,
                  onChanged: (_) => ThemeController.instance.toggle(),
                ),
              ),
              heading('Themes'),
              SizedBox(
                height: 104,
                child: ListView(
                  scrollDirection: Axis.horizontal,
                  children: [
                    for (final p in themePresets)
                      Padding(
                        padding: const EdgeInsets.only(right: 10),
                        child: _ThemeTile(preset: p, selected: a.currentTheme == p, dark: dark),
                      ),
                  ],
                ),
              ),
              heading('Wallpaper'),
              Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  for (final w in wallpapers)
                    _Swatch(
                      label: w.name,
                      selected: a.wallpaper == w,
                      onTap: () => a.setWallpaper(w),
                      decoration: BoxDecoration(
                        color: w.light == null ? theme.colorScheme.surface : null,
                        gradient: w.light == null
                            ? null
                            : LinearGradient(
                                begin: Alignment.topCenter,
                                end: Alignment.bottomCenter,
                                colors: dark ? w.dark! : w.light!,
                              ),
                      ),
                    ),
                ],
              ),
              heading('Accent colour'),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final c in accents)
                    ChoiceChip(
                      avatar: CircleAvatar(
                        radius: 9,
                        backgroundColor: c.forBrightness(theme.brightness) ??
                            (dark ? const Color(0xFF5AA9FF) : const Color(0xFF079669)),
                      ),
                      label: Text(c.name),
                      selected: a.accent == c,
                      onSelected: (_) => a.setAccent(c),
                    ),
                ],
              ),
              heading('Font colour'),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final c in fontColours)
                    ChoiceChip(
                      avatar: CircleAvatar(
                        radius: 9,
                        backgroundColor: c.forBrightness(theme.brightness) ??
                            (dark ? const Color(0xFFEEF3FA) : const Color(0xFF17312A)),
                      ),
                      label: Text(c.name),
                      selected: a.fontColour == c,
                      onSelected: (_) => a.setFontColour(c),
                    ),
                ],
              ),
              heading('Text size'),
              SegmentedButton<double>(
                showSelectedIcon: false,
                segments: [
                  for (final (scale, name) in textSizes)
                    ButtonSegment(
                      value: scale,
                      tooltip: name,
                      label: Text('A', style: TextStyle(fontSize: 14 * scale, fontWeight: FontWeight.w800)),
                    ),
                ],
                selected: {a.textScale},
                onSelectionChanged: (s) => a.setTextScale(s.first),
              ),
              Padding(
                padding: const EdgeInsets.only(top: 6, left: 4),
                child: Text(
                  textSizes.firstWhere((s) => s.$1 == a.textScale).$2,
                  style: TextStyle(color: scheme.onSurfaceVariant),
                ),
              ),
              heading('Font'),
              Card(
                child: Column(
                  children: [
                    for (final f in fonts)
                      ListTile(
                        title: Text(
                          f.name,
                          style: TextStyle(fontFamily: f.family, fontWeight: FontWeight.w700, fontSize: 17),
                        ),
                        subtitle: Text(f.description, style: TextStyle(fontFamily: f.family)),
                        trailing: a.font == f ? Icon(Icons.check_circle_rounded, color: scheme.primary) : null,
                        onTap: () => a.setFont(f),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
              if (!a.isDefault)
                Center(
                  child: TextButton.icon(
                    onPressed: a.reset,
                    icon: const Icon(Icons.restart_alt_rounded),
                    label: const Text('Reset to default'),
                  ),
                ),
            ],
          ),
        );
      },
    );
  }
}

class _ThemeTile extends StatelessWidget {
  final ThemePreset preset;
  final bool selected;
  final bool dark;

  const _ThemeTile({required this.preset, required this.selected, required this.dark});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final wallpaper = wallpapers.firstWhere((w) => w.id == preset.wallpaper);
    final accent = accents.firstWhere((c) => c.id == preset.accent).forBrightness(dark ? Brightness.dark : Brightness.light) ??
        (dark ? const Color(0xFF5AA9FF) : const Color(0xFF079669));
    final ink = fontColours.firstWhere((c) => c.id == preset.fontColour).forBrightness(dark ? Brightness.dark : Brightness.light) ??
        (dark ? const Color(0xFFEEF3FA) : const Color(0xFF17312A));
    final family = fonts.firstWhere((f) => f.id == preset.font).family;
    final colors = wallpaper.light == null ? null : (dark ? wallpaper.dark! : wallpaper.light!);
    return Semantics(
      button: true,
      selected: selected,
      label: '${preset.name} theme',
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => AppearanceController.instance.applyTheme(preset),
        child: Container(
          width: 96,
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color: colors == null ? scheme.surface : null,
            gradient: colors == null
                ? null
                : LinearGradient(begin: Alignment.topCenter, end: Alignment.bottomCenter, colors: colors),
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: selected ? scheme.primary : scheme.outline, width: selected ? 3 : 1),
          ),
          child: ExcludeSemantics(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Aa', style: TextStyle(fontFamily: family, fontSize: 22, fontWeight: FontWeight.w700, color: ink)),
                const Spacer(),
                Container(
                  height: 10,
                  width: 40,
                  decoration: BoxDecoration(color: accent, borderRadius: BorderRadius.circular(5)),
                ),
                const SizedBox(height: 6),
                Text(
                  preset.name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(fontFamily: family, fontSize: 12, fontWeight: FontWeight.w700, color: ink),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Swatch extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;
  final BoxDecoration decoration;

  const _Swatch({required this.label, required this.selected, required this.onTap, required this.decoration});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Semantics(
      button: true,
      selected: selected,
      label: '$label wallpaper',
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: SizedBox(
          width: 76,
          child: Column(
            children: [
              Container(
                height: 64,
                width: 64,
                decoration: decoration.copyWith(
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(
                    color: selected ? scheme.primary : scheme.outline,
                    width: selected ? 3 : 1,
                  ),
                ),
                child: selected ? Icon(Icons.check_rounded, color: scheme.primary) : null,
              ),
              const SizedBox(height: 4),
              ExcludeSemantics(child: Text(label, style: const TextStyle(fontSize: 12))),
            ],
          ),
        ),
      ),
    );
  }
}
''')

main = 'lib/main.dart'
patch(main, "import 'app_database.dart';\n", "import 'app_database.dart';\nimport 'appearance.dart';\n")
patch(main, '  await ThemeController.instance.load();\n',
      '  await ThemeController.instance.load();\n  await AppearanceController.instance.load();\n  registerFontLicenses();\n')
patch(main, '    ThemeController.instance.addListener(_refresh);\n',
      '    ThemeController.instance.addListener(_refresh);\n    AppearanceController.instance.addListener(_refresh);\n')
patch(main, '    ThemeController.instance.removeListener(_refresh);\n',
      '    ThemeController.instance.removeListener(_refresh);\n    AppearanceController.instance.removeListener(_refresh);\n')
patch(main, '''      theme: buildAppTheme(),
      darkTheme: buildDarkAppTheme(),
''', '''      theme: applyAppearance(buildAppTheme()),
      darkTheme: applyAppearance(buildDarkAppTheme()),
      builder: appearanceBuilder,
''')

about = 'lib/screens/about_screen.dart'
patch(about, "import '../reminder_service.dart';\n", "import '../reminder_service.dart';\nimport 'appearance_screen.dart';\n")
patch(about, '''        const SizedBox(height: 16),
        const _ReminderCard(),''', '''        const SizedBox(height: 16),
        Card(
          child: ListTile(
            leading: const Icon(Icons.palette_outlined),
            title: const Text('Appearance', style: TextStyle(fontWeight: FontWeight.w800)),
            subtitle: const Text('Wallpaper, font colour, text size and font'),
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: () => Navigator.push(
              context,
              MaterialPageRoute<void>(builder: (_) => const AppearanceScreen()),
            ),
          ),
        ),
        const SizedBox(height: 12),
        const _ReminderCard(),''')

# Larger text: the Home banner grows instead of clipping its text.
home = 'lib/screens/home_screen.dart'
patch(home, """    height: 205,
    clipBehavior: Clip.antiAlias,""", """    constraints: const BoxConstraints(minHeight: 205),
    clipBehavior: Clip.antiAlias,""")
patch(home, """        Positioned.fill(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(18, 15, 146, 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,""", """        Padding(
          padding: EdgeInsets.zero,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(18, 15, 146, 16),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,""")

(ROOT/'test/appearance_test.dart').write_text(r"""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:muscletrack_t2d/app_database.dart';
import 'package:muscletrack_t2d/app_store.dart';
import 'package:muscletrack_t2d/appearance.dart';
import 'package:muscletrack_t2d/main.dart';
import 'package:muscletrack_t2d/models.dart';
import 'package:muscletrack_t2d/screens/appearance_screen.dart';
import 'package:muscletrack_t2d/theme.dart';
import 'package:muscletrack_t2d/theme_controller.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _MemoryDb extends AppDatabase {
  @override
  Future<UserProfile?> loadProfile() async => const UserProfile(name: 'Sam Lee', age: 30, gender: 'Others');
  @override
  Future<List<WorkoutSession>> loadWorkouts() async => [];
  @override
  Future<List<DailyActivity>> loadDailyActivities() async => [];
}

void main() {
  final a = AppearanceController.instance;
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await a.reset();
  });

  test('the default appearance leaves the themes as they are', () {
    final light = buildAppTheme();
    final themed = applyAppearance(light);
    expect(themed.scaffoldBackgroundColor, light.scaffoldBackgroundColor);
    expect(themed.textTheme.bodyMedium, light.textTheme.bodyMedium);
  });

  test('font, colour and wallpaper apply to light and night themes', () async {
    await a.setFont(fonts.firstWhere((f) => f.id == 'lato'));
    await a.setFontColour(fontColours.firstWhere((c) => c.id == 'navy'));
    await a.setWallpaper(wallpapers.firstWhere((w) => w.id == 'sky'));
    final light = applyAppearance(buildAppTheme());
    final dark = applyAppearance(buildDarkAppTheme());
    expect(light.textTheme.bodyMedium?.fontFamily, 'Lato');
    expect(light.textTheme.bodyMedium?.color, const Color(0xFF14284B));
    expect(dark.textTheme.bodyMedium?.color, const Color(0xFFC9DAF8));
    expect(light.colorScheme.onSurface, const Color(0xFF14284B));
    expect(light.scaffoldBackgroundColor, Colors.transparent);
    expect(light.pageTransitionsTheme.builders.values, everyElement(isA<WallpaperTransitionsBuilder>()));
    // Switching between them must not throw (the v0.3.7 night-mode crash).
    expect(() => ThemeData.lerp(light, dark, .5), returnsNormally);
  });

  test('choices are saved and loaded', () async {
    await a.setTextScale(1.3);
    await a.setFont(fonts.firstWhere((f) => f.id == 'serif'));
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getDouble('muscletrack_text_size'), 1.3);
    expect(prefs.getString('muscletrack_font'), 'serif');
    await a.reset();
    SharedPreferences.setMockInitialValues({'muscletrack_text_size': 1.15, 'muscletrack_font': 'atkinson', 'muscletrack_wallpaper': 'mint'});
    await a.load();
    expect(a.textScale, 1.15);
    expect(a.font.family, 'AtkinsonHyperlegible');
    expect(a.wallpaper.id, 'mint');
  });

  test('accent colours and one-tap themes', () async {
    await a.setAccent(accents.firstWhere((c) => c.id == 'violet'));
    final light = applyAppearance(buildAppTheme());
    final dark = applyAppearance(buildDarkAppTheme());
    expect(light.colorScheme.primary, const Color(0xFF6A4CE2));
    expect(light.colorScheme.onPrimary, Colors.white);
    expect(dark.colorScheme.primary, const Color(0xFFB9A8FF));
    expect(() => ThemeData.lerp(light, dark, .5), returnsNormally);

    final sunset = themePresets.firstWhere((p) => p.id == 'sunset');
    await a.setTextScale(1.15);
    await a.applyTheme(sunset);
    expect(a.wallpaper.id, 'dusk');
    expect(a.accent.id, 'coral');
    expect(a.fontColour.id, 'cocoa');
    expect(a.font.family, 'Poppins');
    expect(a.textScale, 1.15); // text size is kept
    expect(a.currentTheme, sunset);
    await a.setFontColour(fontColours.first);
    expect(a.currentTheme, isNull);

    // Every theme refers to real choices.
    for (final p in themePresets) {
      expect(wallpapers.map((w) => w.id), contains(p.wallpaper));
      expect(accents.map((c) => c.id), contains(p.accent));
      expect(fontColours.map((c) => c.id), contains(p.fontColour));
      expect(fonts.map((f) => f.id), contains(p.font));
    }
  });

  testWidgets('the Appearance screen changes the choices', (tester) async {
    tester.view.physicalSize = const Size(1200, 8000);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(theme: applyAppearance(buildAppTheme()), home: const AppearanceScreen()));
    await tester.pump();
    await tester.tap(find.byWidgetPredicate((w) => w is Semantics && w.properties.label == 'Ocean theme'));
    await tester.pump();
    expect(a.currentTheme?.id, 'ocean');
    await tester.tap(find.widgetWithText(ChoiceChip, 'Teal').first);
    await tester.pump();
    expect(a.accent.id, 'teal');
    await tester.tap(find.text('Lato'));
    await tester.pump();
    expect(a.font.id, 'lato');
    await tester.tap(find.text('Sky'));
    await tester.pump();
    expect(a.wallpaper.id, 'sky');
    await tester.tap(find.text('Plum'));
    await tester.pump();
    expect(a.fontColour.id, 'plum');
    await tester.tap(find.byTooltip('Extra large'));
    await tester.pump();
    expect(a.textScale, 1.3);
    expect(find.text('Extra large'), findsWidgets);
    await tester.tap(find.text('Reset to default'));
    await tester.pump();
    expect(a.isDefault, isTrue);
  });

  testWidgets('the app runs with every choice and switches night mode', (tester) async {
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);
    await a.setFont(fonts.firstWhere((f) => f.id == 'casual'));
    await a.setFontColour(fontColours.firstWhere((c) => c.id == 'forest'));
    await a.setWallpaper(wallpapers.firstWhere((w) => w.id == 'rose'));
    await a.setTextScale(1.3);
    final store = AppStore(_MemoryDb());
    await tester.runAsync(store.load);
    await tester.pumpWidget(MuscleTrackApp(store: store));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(MediaQuery.of(tester.element(find.byType(Scaffold).first)).textScaler.scale(10), closeTo(13, .01));
    await ThemeController.instance.toggle();
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(tester.takeException(), isNull);
    await ThemeController.instance.toggle();
    await tester.pump(const Duration(milliseconds: 500));
  });
}
""")

print('Applied v0.3.13 appearance')
