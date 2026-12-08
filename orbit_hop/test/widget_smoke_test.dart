import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:orbit_hop/main.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets('title screen, start, play and crash', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(
        MaterialApp(home: GameScreen(random: math.Random(3))));
    expect(find.text('ORBIT HOP'), findsOneWidget);

    await tester.tapAt(const Offset(200, 400));
    await tester.pump(const Duration(milliseconds: 16));
    expect(find.byKey(const Key('score')), findsOneWidget);

    // Never hopping eventually hits a meteor.
    for (var i = 0; i < 60 * 30; i++) {
      await tester.pump(const Duration(milliseconds: 16));
      if (find.text('Tap to play again').evaluate().isNotEmpty) break;
    }
    expect(find.text('Tap to play again'), findsOneWidget);
  });
}
