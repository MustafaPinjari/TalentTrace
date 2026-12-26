class AppRoutes {
  const AppRoutes._();

  static const String home = '/';
  static const String login = '/login';
  static const String studentDashboard = '/dashboard/student';
  static const String tpoDashboard = '/dashboard/tpo';
  static const String recruiterDashboard = '/dashboard/recruiter';
  static const String adminDashboard = '/dashboard/admin';
  static const String restricted = '/restricted';

  static String pathForRole(String role) {
    switch (role) {
      case 'student':
        return studentDashboard;
      case 'tp_officer':
        return tpoDashboard;
      case 'recruiter':
        return recruiterDashboard;
      case 'university_admin':
        return adminDashboard;
      default:
        return login;
    }
  }
}
