import 'package:flutter/material.dart';

import '../admin/admin_mobile_workspace.dart';
import '../recruiter/recruiter_mobile_workspace.dart';
import '../student/student_mobile_workspace.dart';
import '../tpo/tpo_mobile_workspace.dart';

class StudentDashboardScreen extends StatelessWidget {
  const StudentDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const StudentMobileWorkspace();
  }
}

class TpoDashboardScreen extends StatelessWidget {
  const TpoDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const TpoMobileWorkspace();
  }
}

class RecruiterDashboardScreen extends StatelessWidget {
  const RecruiterDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const RecruiterMobileWorkspace();
  }
}

class AdminDashboardScreen extends StatelessWidget {
  const AdminDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const AdminMobileWorkspace();
  }
}
