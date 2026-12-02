import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:talenttrace_mobile/app/talenttrace_app.dart';

void main() {
  testWidgets('Initial TalentTrace overview renders', (WidgetTester tester) async {
    await tester.pumpWidget(
      const ProviderScope(
        child: TalentTraceApp(),
      ),
    );

    expect(find.text('TalentTrace'), findsOneWidget);
    expect(
      find.text('From Claimed Skills to Demonstrated Capabilities.'),
      findsOneWidget,
    );
  });
}
