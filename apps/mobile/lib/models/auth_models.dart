class MembershipSummary {
  const MembershipSummary({
    required this.id,
    required this.institutionId,
    required this.institutionName,
    required this.institutionCode,
    required this.role,
    required this.status,
    required this.isActive,
    required this.permissions,
  });

  final String id;
  final String institutionId;
  final String institutionName;
  final String institutionCode;
  final String role;
  final String status;
  final bool isActive;
  final List<String> permissions;

  String get roleDisplay {
    switch (role) {
      case 'student':
        return 'Student';
      case 'tp_officer':
        return 'T&P Officer';
      case 'recruiter':
        return 'Recruiter';
      case 'university_admin':
        return 'University Admin';
      default:
        return role;
    }
  }

  factory MembershipSummary.fromJson(Map<String, dynamic> json) {
    return MembershipSummary(
      id: (json['id'] ?? '').toString(),
      institutionId: (json['institution_id'] ?? '').toString(),
      institutionName: (json['institution_name'] ?? '').toString(),
      institutionCode: (json['institution_code'] ?? '').toString(),
      role: (json['role'] ?? '').toString(),
      status: (json['status'] ?? 'active').toString(),
      isActive: json['is_active'] == true,
      permissions: ((json['permissions'] as List<dynamic>?) ?? const [])
          .map((e) => e.toString())
          .toList(),
    );
  }
}

class UserProfile {
  const UserProfile({
    required this.id,
    required this.email,
    required this.fullName,
    required this.headline,
    required this.isActive,
    required this.memberships,
  });

  final String id;
  final String email;
  final String fullName;
  final String headline;
  final bool isActive;
  final List<MembershipSummary> memberships;

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    final rawMemberships = (json['memberships'] as List<dynamic>?) ?? const [];
    return UserProfile(
      id: (json['id'] ?? '').toString(),
      email: (json['email'] ?? '').toString(),
      fullName: (json['full_name'] ?? '').toString(),
      headline: (json['headline'] ?? '').toString(),
      isActive: json['is_active'] == true,
      memberships: rawMemberships
          .whereType<Map<String, dynamic>>()
          .map(MembershipSummary.fromJson)
          .toList(),
    );
  }
}

class ModuleStatusEntry {
  const ModuleStatusEntry({
    required this.key,
    required this.label,
    required this.status,
  });

  final String key;
  final String label;
  final String status;

  factory ModuleStatusEntry.fromJson(Map<String, dynamic> json) {
    return ModuleStatusEntry(
      key: (json['key'] ?? '').toString(),
      label: (json['label'] ?? '').toString(),
      status: (json['status'] ?? 'PLANNED').toString(),
    );
  }
}

class DashboardOverview {
  const DashboardOverview({
    required this.metrics,
    required this.moduleStatuses,
  });

  final Map<String, dynamic> metrics;
  final List<ModuleStatusEntry> moduleStatuses;

  factory DashboardOverview.fromJson(Map<String, dynamic> json) {
    final rawMetrics = json['metrics'];
    final rawStatuses = (json['module_statuses'] as List<dynamic>?) ?? const [];
    return DashboardOverview(
      metrics: rawMetrics is Map<String, dynamic> ? rawMetrics : const {},
      moduleStatuses: rawStatuses
          .whereType<Map<String, dynamic>>()
          .map(ModuleStatusEntry.fromJson)
          .toList(),
    );
  }
}
