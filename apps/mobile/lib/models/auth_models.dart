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

class MobileStudentProfile {
  const MobileStudentProfile({
    required this.id,
    required this.enrollmentNumber,
    required this.department,
    required this.graduationYear,
    required this.cgpa,
    required this.status,
    required this.githubUsername,
    required this.portfolioUrl,
    required this.bio,
    required this.isRecruiterVisible,
  });

  final String id;
  final String enrollmentNumber;
  final String department;
  final int graduationYear;
  final String cgpa;
  final String status;
  final String githubUsername;
  final String portfolioUrl;
  final String bio;
  final bool isRecruiterVisible;

  factory MobileStudentProfile.fromJson(Map<String, dynamic> json) {
    return MobileStudentProfile(
      id: (json['id'] ?? '').toString(),
      enrollmentNumber: (json['enrollment_number'] ?? '').toString(),
      department: (json['department'] ?? '').toString(),
      graduationYear: int.tryParse((json['graduation_year'] ?? '2026').toString()) ?? 2026,
      cgpa: (json['cgpa'] ?? '0.00').toString(),
      status: (json['status'] ?? 'active').toString(),
      githubUsername: (json['github_username'] ?? '').toString(),
      portfolioUrl: (json['portfolio_url'] ?? '').toString(),
      bio: (json['bio'] ?? '').toString(),
      isRecruiterVisible: json['is_recruiter_visible'] == true,
    );
  }
}

class MobileEvidenceItem {
  const MobileEvidenceItem({
    required this.id,
    required this.kind,
    required this.title,
    required this.summary,
    required this.verificationStatus,
    required this.version,
    required this.fingerprint,
  });

  final String id;
  final String kind;
  final String title;
  final String summary;
  final String verificationStatus;
  final int version;
  final String fingerprint;

  factory MobileEvidenceItem.fromJson(Map<String, dynamic> json) {
    return MobileEvidenceItem(
      id: (json['id'] ?? '').toString(),
      kind: (json['kind'] ?? 'project').toString(),
      title: (json['title'] ?? '').toString(),
      summary: (json['summary'] ?? '').toString(),
      verificationStatus: (json['verification_status'] ?? 'submitted').toString(),
      version: int.tryParse((json['version'] ?? '1').toString()) ?? 1,
      fingerprint: (json['sha256_fingerprint'] ?? '').toString(),
    );
  }
}

class MobileCompetencyItem {
  const MobileCompetencyItem({
    required this.id,
    required this.skillName,
    required this.category,
    required this.verificationState,
    required this.confidenceScore,
    required this.evidenceCount,
  });

  final String id;
  final String skillName;
  final String category;
  final String verificationState;
  final int confidenceScore;
  final int evidenceCount;

  factory MobileCompetencyItem.fromJson(Map<String, dynamic> json) {
    return MobileCompetencyItem(
      id: (json['id'] ?? '').toString(),
      skillName: (json['skill_name'] ?? '').toString(),
      category: (json['category'] ?? '').toString(),
      verificationState: (json['verification_state'] ?? 'claimed').toString(),
      confidenceScore: int.tryParse((json['confidence_score'] ?? '0').toString()) ?? 0,
      evidenceCount: int.tryParse((json['evidence_count'] ?? '0').toString()) ?? 0,
    );
  }
}

class MobileDriveItem {
  const MobileDriveItem({
    required this.id,
    required this.companyName,
    required this.roleTitle,
    required this.minCgpa,
    required this.location,
    required this.packageLpa,
    required this.status,
  });

  final String id;
  final String companyName;
  final String roleTitle;
  final String minCgpa;
  final String location;
  final String packageLpa;
  final String status;

  factory MobileDriveItem.fromJson(Map<String, dynamic> json) {
    return MobileDriveItem(
      id: (json['id'] ?? '').toString(),
      companyName: (json['company_name'] ?? '').toString(),
      roleTitle: (json['role_title'] ?? '').toString(),
      minCgpa: (json['min_cgpa'] ?? '0.00').toString(),
      location: (json['location'] ?? '').toString(),
      packageLpa: (json['package_lpa'] ?? '').toString(),
      status: (json['status'] ?? 'open').toString(),
    );
  }
}

class MobileApplicationItem {
  const MobileApplicationItem({
    required this.id,
    required this.driveTitle,
    required this.humanDecision,
    required this.advisoryScore,
  });

  final String id;
  final String driveTitle;
  final String humanDecision;
  final int advisoryScore;

  factory MobileApplicationItem.fromJson(Map<String, dynamic> json) {
    return MobileApplicationItem(
      id: (json['id'] ?? '').toString(),
      driveTitle: (json['drive_title'] ?? '').toString(),
      humanDecision: (json['human_decision'] ?? 'pending').toString(),
      advisoryScore: int.tryParse((json['ai_advisory_score'] ?? '0').toString()) ?? 0,
    );
  }
}
