import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:orbit_hop/main.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets('title screen, start, timer counts down, then crash', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(
      MaterialApp(home: GameScreen(random: math.Random(3), loadArt: false)),
    );
    expect(find.text('ORBIT HOP'), findsOneWidget);

    await tester.tapAt(const Offset(200, 400));
    await tester.pump(const Duration(milliseconds: 16));
    expect(find.byKey(const Key('score')), findsOneWidget);
    expect(find.text('ROUND'), findsOneWidget);
    expect(find.text('30'), findsOneWidget);

    for (var i = 0; i < 70; i++) {
      await tester.pump(const Duration(milliseconds: 16));
    }
    expect(find.text('29'), findsOneWidget);

    // Never hopping eventually hits a meteor.
    for (var i = 0; i < 60 * 30; i++) {
      await tester.pump(const Duration(milliseconds: 16));
      if (find.text('Tap to fly again').evaluate().isNotEmpty) break;
    }
    expect(find.text('Tap to fly again'), findsOneWidget);
  });
}
