import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:talenttrace_mobile/app/talenttrace_app.dart';
import 'package:talenttrace_mobile/features/authentication/auth_provider.dart';
import 'package:talenttrace_mobile/models/auth_models.dart';

void main() {
  testWidgets(
      'Unauthenticated user opens landing page first, navigates to login, and sees no exposed password',
      (WidgetTester tester) async {
    await tester.pumpWidget(
      const ProviderScope(
        child: TalentTraceApp(allowRuntimeFontFetch: false),
      ),
    );

    // Landing screen renders first
    expect(find.text('TalentTrace'), findsOneWidget);
    expect(
      find.text('From Claimed Skills to Demonstrated Capabilities.'),
      findsOneWidget,
    );
    expect(find.text('Enter Workspace & Sign In'), findsOneWidget);

    // Tapping CTA opens LoginScreen
    await tester.tap(find.text('Enter Workspace & Sign In'));
    await tester.pumpAndSettle();

    expect(find.text('Sign In'), findsOneWidget);
    expect(find.textContaining('DemoPassword!2026'), findsNothing);
  });

  testWidgets('Student bottom nav, multi-institution switching, and 401 session expiration', (
    WidgetTester tester,
  ) async {
    final container = ProviderContainer();
    addTearDown(container.dispose);

    await tester.pumpWidget(
      UncontrolledProviderScope(
        container: container,
        child: const TalentTraceApp(allowRuntimeFontFetch: false),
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

    // Bottom NavigationBar switches cleanly to Evidence tab
    await tester.tap(find.text('Evidence'));
    await tester.pumpAndSettle();
    expect(find.text('Submit Evidence Artifact'), findsOneWidget);

    // Switching institution switches verified role & multi-tab TPO workspace cleanly
    container.read(authControllerProvider.notifier).selectInstitution('inst-beta');
    await tester.pumpAndSettle();

    expect(find.text('Campus Verification & Drive Gate'), findsOneWidget);
    await tester.tap(find.text('Reviews'));
    await tester.pumpAndSettle();
    expect(find.text('Evidence Verification Queue'), findsOneWidget);

    // 401 session expiration returns user to public flow cleanly
    container.read(authControllerProvider.notifier).handleSessionExpired();
    await tester.pumpAndSettle();

    expect(find.text('Enter Workspace & Sign In'), findsOneWidget);
  });

  testWidgets('Instant Demo Sign-In populates realistic sample data across roles', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(
      const ProviderScope(
        child: TalentTraceApp(allowRuntimeFontFetch: false),
      ),
    );

    await tester.tap(find.text('Enter Workspace & Sign In'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('Demo Student'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Demo Student'));
    await tester.pumpAndSettle();

    expect(find.text('STUDENT COMPETENCY WORKSPACE'), findsOneWidget);
    expect(find.text('Aarav Deshmukh · Student'), findsOneWidget);

    await tester.tap(find.text('Evidence'));
    await tester.pumpAndSettle();
    expect(find.text('Multi-Tenant Placement Ledger API (v2)'), findsOneWidget);

    await tester.tap(find.text('Skills'));
    await tester.pumpAndSettle();
    expect(find.text('Python'), findsOneWidget);

    await tester.tap(find.text('Drives'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Acme Cloud Systems'), findsOneWidget);

    // Sign out and preview Demo Recruiter
    await tester.tap(find.byTooltip('Sign out'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Enter Workspace & Sign In'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('Demo Recruiter'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Demo Recruiter'));
    await tester.pumpAndSettle();

    expect(find.text('Verified Campus Pipeline'), findsOneWidget);
    await tester.tap(find.text('Candidates'));
    await tester.pumpAndSettle();
    expect(find.text('Consented Candidate Dossiers'), findsOneWidget);

    // Sign out and preview Demo University Admin
    await tester.tap(find.byTooltip('Sign out'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Enter Workspace & Sign In'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Demo Admin'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Demo Admin'));
    await tester.pumpAndSettle();

    expect(find.text('Multi-Tenant RBAC & Audit Center'), findsOneWidget);
    await tester.tap(find.text('Billing'));
    await tester.pumpAndSettle();
    expect(find.text('Plan & Monthly Usage'), findsOneWidget);
  });

  testWidgets('Phase 3 mobile challenges, notifications, and placement offer acceptance work in Demo Mode', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(
      const ProviderScope(
        child: TalentTraceApp(allowRuntimeFontFetch: false),
      ),
    );

    await tester.tap(find.text('Enter Workspace & Sign In'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('Demo Student'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Demo Student'));
    await tester.pumpAndSettle();

    // Notifications bell opens feed
    await tester.tap(find.byTooltip('Notifications'));
    await tester.pumpAndSettle();
    expect(find.text('Notifications Feed'), findsOneWidget);
    Navigator.of(tester.element(find.text('Notifications Feed'))).pop();
    await tester.pumpAndSettle();

    // Skills tab renders randomized verification challenges
    await tester.tap(find.text('Skills'));
    await tester.pumpAndSettle();
    await tester.drag(find.text('Skill Competency Matrix'), const Offset(0, -450));
    await tester.pumpAndSettle();
    expect(find.text('Randomized Verification Challenges'), findsOneWidget);

    // Drives tab renders interview schedule & offer acceptance
    await tester.tap(find.text('Drives'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Accept Offer'),
      250,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.tap(find.text('Accept Offer'));
    await tester.pumpAndSettle();
    expect(find.text('accepted'), findsOneWidget);

    // Profile tab renders real Achievement Badges (Technical, Achievement, Milestone)
    await tester.tap(find.text('Profile'));
    await tester.pumpAndSettle();
    await tester.drag(find.text('Recruiter Consent Active'), const Offset(0, -450));
    await tester.pumpAndSettle();
    expect(find.text('Achievement Badges'), findsOneWidget);
    expect(find.text('Python Expert'), findsOneWidget);

    // Sign out and verify the prominent Dummy Login button inside the main card
    await tester.tap(find.byTooltip('Sign out'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Enter Workspace & Sign In'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('dummy-login-button')));
    await tester.pumpAndSettle();
    expect(find.text('STUDENT COMPETENCY WORKSPACE'), findsOneWidget);
  });
}
