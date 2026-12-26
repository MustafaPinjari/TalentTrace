import 'package:flutter/material.dart';

import '../../shared/role_dashboard_scaffold.dart';

class StudentDashboardScreen extends StatelessWidget {
  const StudentDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const RoleDashboardScaffold(
      expectedRole: 'student',
      roleHeadline: 'STUDENT COMPETENCY WORKSPACE',
      privacyBanner:
          'Student scope active: only your personal dossier, evidence artifacts, '
          'skill-gap recommendations, and placement applications are accessible.',
    );
  }
}

class TpoDashboardScreen extends StatelessWidget {
  const TpoDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const RoleDashboardScaffold(
      expectedRole: 'tp_officer',
      roleHeadline: 'T&P OFFICER OPERATIONS WORKSPACE',
      privacyBanner:
          'Institutional T&P scope active: operational evidence verification, '
          'practical assessment grading, and human-in-the-loop placement eligibility.',
    );
  }
}

class RecruiterDashboardScreen extends StatelessWidget {
  const RecruiterDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const RoleDashboardScaffold(
      expectedRole: 'recruiter',
      roleHeadline: 'CONSENT-SCOPED RECRUITER WORKSPACE',
      privacyBanner:
          'Consent filter enforced server-side: only recruiter-visible candidates '
          'with human-verified evidence and approved placement applications appear.',
    );
  }
}

class AdminDashboardScreen extends StatelessWidget {
  const AdminDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const RoleDashboardScaffold(
      expectedRole: 'university_admin',
      roleHeadline: 'UNIVERSITY GOVERNANCE & AUDIT WORKSPACE',
      privacyBanner:
          'Separation of duties enforced: manage institutional memberships, inspect RBAC policies, '
          'and verify append-only SHA-256 audit chains without modifying operational approvals.',
    );
  }
}
