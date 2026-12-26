import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:talenttrace_mobile/app/talenttrace_app.dart';
import 'package:talenttrace_mobile/features/authentication/auth_provider.dart';
import 'package:talenttrace_mobile/models/auth_models.dart';

void main() {
  testWidgets('Unauthenticated user lands on TalentTrace sign-in screen', (
    WidgetTester tester,
  ) async {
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
    expect(find.text('Sign In'), findsOneWidget);
  });

  testWidgets('Role routing, multi-institution switching, and 401 session expiration', (
    WidgetTester tester,
  ) async {
    final container = ProviderContainer();
    addTearDown(container.dispose);

    await tester.pumpWidget(
      UncontrolledProviderScope(
        container: container,
        child: const TalentTraceApp(),
      ),
    );

    const profile = UserProfile(
      id: 'user-1',
      email: 'dual@quasar.edu',
      fullName: 'Dual Context',
      headline: 'Student / Officer',
      isActive: true,
      memberships: [
        MembershipSummary(
          id: 'm1',
          institutionId: 'inst-alpha',
          institutionName: 'Alpha Tech',
          institutionCode: 'ALPHA',
          role: 'student',
          status: 'active',
          isActive: true,
          permissions: ['dashboard.view', 'evidence.submit'],
        ),
        MembershipSummary(
          id: 'm2',
          institutionId: 'inst-beta',
          institutionName: 'Beta Eng',
          institutionCode: 'BETA',
          role: 'tp_officer',
          status: 'active',
          isActive: true,
          permissions: ['dashboard.view', 'evidence.review'],
        ),
      ],
    );

    container
        .read(authControllerProvider.notifier)
        .setAuthenticatedForSession(profile, institutionId: 'inst-alpha');
    await tester.pumpAndSettle();

    expect(find.text('STUDENT COMPETENCY WORKSPACE'), findsOneWidget);
    expect(find.text('evidence.submit'), findsOneWidget);

    // Switching institution switches verified role & route cleanly
    container.read(authControllerProvider.notifier).selectInstitution('inst-beta');
    await tester.pumpAndSettle();

    expect(find.text('T&P OFFICER OPERATIONS WORKSPACE'), findsOneWidget);
    expect(find.text('evidence.review'), findsOneWidget);

    // 401 session expiration returns user to login screen cleanly
    container.read(authControllerProvider.notifier).handleSessionExpired();
    await tester.pumpAndSettle();

    expect(find.text('Sign In'), findsOneWidget);
    expect(
      find.text('Session expired (401). Please sign in again.'),
      findsOneWidget,
    );
  });
}
