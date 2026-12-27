import '../../models/auth_models.dart';
import '../../models/badge_models.dart';

class DemoRoleSnapshot {
  const DemoRoleSnapshot({
    required this.user,
    required this.overview,
    required this.highlightsTitle,
    required this.highlights,
  });

  final UserProfile user;
  final DashboardOverview overview;
  final String highlightsTitle;
  final List<({String title, String subtitle, String badge})> highlights;
}

class MobileDemoData {
  const MobileDemoData._();

  static const String primaryInstId = 'demo-inst-quasar';
  static const String secondaryInstId = 'demo-inst-zenith';

  static UserProfile userForRole(String role) {
    switch (role) {
      case 'tp_officer':
        return const UserProfile(
          id: 'demo-user-tpo',
          email: 'officer@quasar.edu',
          fullName: 'Dr. Meera Joshi',
          headline: 'Training & Placement Officer · Quasar Tech',
          isActive: true,
          memberships: [
            MembershipSummary(
              id: 'demo-m-tpo',
              institutionId: primaryInstId,
              institutionName: 'Quasar Institute of Technology',
              institutionCode: 'QUASAR',
              role: 'tp_officer',
              status: 'active',
              isActive: true,
              permissions: [
                'student.profile.view_cohort',
                'evidence.review',
                'competency.verify',
                'placement.drive.manage',
                'placement.decision.approve',
              ],
            ),
          ],
        );
      case 'recruiter':
        return const UserProfile(
          id: 'demo-user-recruiter',
          email: 'recruiter@quasar.edu',
          fullName: 'Vikram Rao',
          headline: 'Lead Campus Recruiter · Acme Cloud Systems',
          isActive: true,
          memberships: [
            MembershipSummary(
              id: 'demo-m-recruiter',
              institutionId: primaryInstId,
              institutionName: 'Quasar Institute of Technology',
              institutionCode: 'QUASAR',
              role: 'recruiter',
              status: 'active',
              isActive: true,
              permissions: [
                'recruiter.consented_candidates.view',
                'recruiter.verified_evidence.view',
                'placement.drive.manage_own',
                'placement.shortlist.view_approved',
              ],
            ),
          ],
        );
      case 'university_admin':
        return const UserProfile(
          id: 'demo-user-admin',
          email: 'admin@quasar.edu',
          fullName: 'Prof. Suresh Iyer',
          headline: 'Dean & Tenant Administrator · Quasar Tech',
          isActive: true,
          memberships: [
            MembershipSummary(
              id: 'demo-m-admin',
              institutionId: primaryInstId,
              institutionName: 'Quasar Institute of Technology',
              institutionCode: 'QUASAR',
              role: 'university_admin',
              status: 'active',
              isActive: true,
              permissions: [
                'institution.manage',
                'membership.manage',
                'rbac.policy.view',
                'audit.view',
                'placement.governance.view',
              ],
            ),
          ],
        );
      case 'student':
      default:
        return const UserProfile(
          id: 'demo-user-student',
          email: 'student@quasar.edu',
          fullName: 'Aarav Deshmukh',
          headline: 'B.E. Computer Science · Distributed Backend & Cloud',
          isActive: true,
          memberships: [
            MembershipSummary(
              id: 'demo-m-student-q',
              institutionId: primaryInstId,
              institutionName: 'Quasar Institute of Technology',
              institutionCode: 'QUASAR',
              role: 'student',
              status: 'active',
              isActive: true,
              permissions: [
                'student.profile.self',
                'student.consent.manage',
                'evidence.submit_self',
                'competency.claim_self',
                'placement.apply_self',
              ],
            ),
            MembershipSummary(
              id: 'demo-m-student-z',
              institutionId: secondaryInstId,
              institutionName: 'Zenith Institute of Engineering',
              institutionCode: 'ZENITH',
              role: 'student',
              status: 'active',
              isActive: true,
              permissions: [
                'student.profile.self',
                'student.consent.manage',
                'evidence.submit_self',
              ],
            ),
          ],
        );
    }
  }

  static DashboardOverview studentOverview(String instId) {
    if (instId == secondaryInstId) {
      return const DashboardOverview(
        metrics: {
          'evidence_total': 2,
          'skills_verified': 2,
          'skills_total': 3,
          'assessments_passed': 1,
        },
        moduleStatuses: [
          ModuleStatusEntry(
            key: 'evidence',
            label: 'SHA-256 Evidence Vault',
            status: 'IMPLEMENTED_AND_TESTED',
          ),
          ModuleStatusEntry(
            key: 'skills',
            label: 'Skill-Gap Benchmarking',
            status: 'IMPLEMENTED_AND_TESTED',
          ),
        ],
      );
    }
    return const DashboardOverview(
      metrics: {
        'evidence_total': 4,
        'skills_verified': 3,
        'skills_total': 5,
        'assessments_passed': 2,
      },
      moduleStatuses: [
        ModuleStatusEntry(
          key: 'evidence',
          label: 'SHA-256 Evidence Vault',
          status: 'IMPLEMENTED_AND_TESTED',
        ),
        ModuleStatusEntry(
          key: 'competencies',
          label: 'Competency Verification',
          status: 'IMPLEMENTED_AND_TESTED',
        ),
        ModuleStatusEntry(
          key: 'notifications',
          label: 'Realtime Notifications',
          status: 'PLANNED',
        ),
      ],
    );
  }

  static MobileStudentProfile studentProfile(String instId) {
    if (instId == secondaryInstId) {
      return const MobileStudentProfile(
        id: 'demo-stu-z',
        enrollmentNumber: 'ZIE2026CE009',
        department: 'Computer Engineering',
        graduationYear: 2026,
        cgpa: '8.60',
        status: 'active',
        githubUsername: 'aarav-deshmukh',
        portfolioUrl: 'https://aarav.dev',
        bio: 'Visiting honors cohort engineering profile under Zenith Institute tenant boundary.',
        isRecruiterVisible: false,
      );
    }
    return const MobileStudentProfile(
      id: 'demo-stu-q',
      enrollmentNumber: 'QIT2026CS014',
      department: 'Computer Science',
      graduationYear: 2026,
      cgpa: '8.84',
      status: 'active',
      githubUsername: 'aarav-deshmukh',
      portfolioUrl: 'https://aarav.dev',
      bio: 'Backend systems developer building multi-tenant Django APIs, PostgreSQL row-level isolation, and async Python task queues.',
      isRecruiterVisible: true,
    );
  }

  static List<MobileEvidenceItem> studentEvidence(String instId) {
    if (instId == secondaryInstId) {
      return const [
        MobileEvidenceItem(
          id: 'demo-ev-z1',
          kind: 'project',
          title: 'Distributed Cache Invalidator Service',
          summary: 'Implemented lease-based key invalidation benchmark across 3 worker nodes.',
          verificationStatus: 'verified',
          version: 1,
          fingerprint: '6c4d1a90e8215f7b3d9c0a124e87f119',
        ),
        MobileEvidenceItem(
          id: 'demo-ev-z2',
          kind: 'certificate',
          title: 'PostgreSQL Query Tuning Track',
          summary: 'Hands-on indexing & EXPLAIN ANALYZE optimization lab evaluation.',
          verificationStatus: 'analyzed',
          version: 1,
          fingerprint: '3a90f44b19c871e2d4f0192b88a320de',
        ),
      ];
    }
    return const [
      MobileEvidenceItem(
        id: 'demo-ev-1',
        kind: 'repository',
        title: 'Multi-Tenant Placement Ledger API',
        summary: 'Implemented PostgreSQL row-scoped Django REST endpoints with RBAC permission tests.',
        verificationStatus: 'verified',
        version: 2,
        fingerprint: '4f8a92c1b7e04d3a8f12c9a6e0048d1f',
      ),
      MobileEvidenceItem(
        id: 'demo-ev-2',
        kind: 'project',
        title: 'PostgreSQL Indexing & Query Tuning Lab',
        summary: 'Benchmarked B-Tree vs partial indexes across 250k synthetic student records with EXPLAIN ANALYZE.',
        verificationStatus: 'analyzed',
        version: 1,
        fingerprint: '9c3d11e8f2a740b2517d904a1e8b33c9',
      ),
      MobileEvidenceItem(
        id: 'demo-ev-3',
        kind: 'internship',
        title: 'Backend Engineering Internship — FinStack Labs',
        summary: '8-week summer internship building automated pytest integration suites and webhook retries.',
        verificationStatus: 'verified',
        version: 1,
        fingerprint: '7b12e4a0c9813f5d428b01e93c44d82a',
      ),
      MobileEvidenceItem(
        id: 'demo-ev-4',
        kind: 'certificate',
        title: 'Cloud Security & RBAC Design Track',
        summary: 'Completed multi-tenant access modeling capstone and peer code audit.',
        verificationStatus: 'submitted',
        version: 1,
        fingerprint: '2e64b9d1a0837c129e041b8d5f72a190',
      ),
    ];
  }

  static List<MobileCompetencyItem> studentCompetencies(String instId) {
    if (instId == secondaryInstId) {
      return const [
        MobileCompetencyItem(
          id: 'demo-comp-z1',
          skillName: 'PostgreSQL',
          category: 'Database',
          verificationState: 'verified',
          confidenceScore: 90,
          evidenceCount: 1,
        ),
        MobileCompetencyItem(
          id: 'demo-comp-z2',
          skillName: 'System Design',
          category: 'Architecture',
          verificationState: 'verified',
          confidenceScore: 84,
          evidenceCount: 1,
        ),
        MobileCompetencyItem(
          id: 'demo-comp-z3',
          skillName: 'Testing',
          category: 'Quality',
          verificationState: 'claimed',
          confidenceScore: 70,
          evidenceCount: 0,
        ),
      ];
    }
    return const [
      MobileCompetencyItem(
        id: 'demo-comp-1',
        skillName: 'Python',
        category: 'Language',
        verificationState: 'verified',
        confidenceScore: 96,
        evidenceCount: 3,
      ),
      MobileCompetencyItem(
        id: 'demo-comp-2',
        skillName: 'Django',
        category: 'Backend',
        verificationState: 'verified',
        confidenceScore: 91,
        evidenceCount: 2,
      ),
      MobileCompetencyItem(
        id: 'demo-comp-3',
        skillName: 'PostgreSQL',
        category: 'Database',
        verificationState: 'verified',
        confidenceScore: 88,
        evidenceCount: 2,
      ),
      MobileCompetencyItem(
        id: 'demo-comp-4',
        skillName: 'System Design',
        category: 'Architecture',
        verificationState: 'analyzed',
        confidenceScore: 82,
        evidenceCount: 1,
      ),
      MobileCompetencyItem(
        id: 'demo-comp-5',
        skillName: 'Next.js',
        category: 'Frontend',
        verificationState: 'claimed',
        confidenceScore: 64,
        evidenceCount: 1,
      ),
    ];
  }

  static List<MobileDriveItem> drives(String instId) {
    if (instId == secondaryInstId) {
      return const [
        MobileDriveItem(
          id: 'demo-drive-z1',
          companyName: 'CloudScale Core',
          roleTitle: 'Distributed Systems Intern',
          minCgpa: '8.00',
          location: 'Pune',
          packageLpa: '12 LPA',
          status: 'open',
        ),
      ];
    }
    return const [
      MobileDriveItem(
        id: 'demo-drive-1',
        companyName: 'Acme Cloud Systems',
        roleTitle: 'Backend Systems Engineer',
        minCgpa: '8.00',
        location: 'Bengaluru',
        packageLpa: '18 LPA',
        status: 'open',
      ),
      MobileDriveItem(
        id: 'demo-drive-2',
        companyName: 'FinGrid Payments',
        roleTitle: 'Platform Reliability Engineer',
        minCgpa: '7.50',
        location: 'Pune',
        packageLpa: '15 LPA',
        status: 'open',
      ),
      MobileDriveItem(
        id: 'demo-drive-3',
        companyName: 'Orbit AI Robotics',
        roleTitle: 'Full-Stack Developer',
        minCgpa: '7.80',
        location: 'Hyderabad',
        packageLpa: '14 LPA',
        status: 'open',
      ),
    ];
  }

  static List<MobileApplicationItem> applications(String instId) {
    if (instId == secondaryInstId) {
      return const [
        MobileApplicationItem(
          id: 'demo-app-z1',
          driveTitle: 'CloudScale Core — Distributed Systems Intern',
          humanDecision: 'pending',
          advisoryScore: 81,
        ),
      ];
    }
    return const [
      MobileApplicationItem(
        id: 'demo-app-1',
        driveTitle: 'Acme Cloud Systems — Backend Systems Engineer',
        humanDecision: 'pending',
        advisoryScore: 86,
      ),
      MobileApplicationItem(
        id: 'demo-app-2',
        driveTitle: 'FinGrid Payments — Platform Reliability Engineer',
        humanDecision: 'approved',
        advisoryScore: 91,
      ),
    ];
  }

  static DemoRoleSnapshot snapshotForRole(String role) {
    switch (role) {
      case 'tp_officer':
        return DemoRoleSnapshot(
          user: userForRole('tp_officer'),
          overview: const DashboardOverview(
            metrics: {
              'total_students': 5,
              'recruiter_consented': 4,
              'pending_evidence_review': 3,
              'pending_decisions': 4,
              'audit_chain': 'Valid',
            },
            moduleStatuses: [
              ModuleStatusEntry(
                key: 'evidence_review',
                label: 'Evidence Verification Queue',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
              ModuleStatusEntry(
                key: 'placement_eligibility',
                label: 'Human-Approved Eligibility Gate',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
              ModuleStatusEntry(
                key: 'interviews',
                label: 'Interview Scheduling & Panels',
                status: 'DOCUMENTED_NOT_IMPLEMENTED',
              ),
              ModuleStatusEntry(
                key: 'reports',
                label: 'Placement Reports & Notifications',
                status: 'PLANNED',
              ),
            ],
          ),
          highlightsTitle: 'Operational Review Queue (Sample Cohort)',
          highlights: const [
            (
              title: 'PostgreSQL Indexing & Query Tuning Lab · Aarav Deshmukh',
              subtitle: 'AI confidence 78% · Ready for T&P faculty verification sign-off.',
              badge: 'analyzed',
            ),
            (
              title: 'Idempotent Task Worker · Rohan Kulkarni',
              subtitle: 'Verified by Dr. Meera Joshi · 92% systems & testing rubric.',
              badge: 'verified',
            ),
            (
              title: 'Acme Cloud Systems Drive · 4 Applicants Pending',
              subtitle: 'Advisory scores 68–94/100; human approval required before recruiter release.',
              badge: 'pending_human',
            ),
          ],
        );

      case 'recruiter':
        return DemoRoleSnapshot(
          user: userForRole('recruiter'),
          overview: const DashboardOverview(
            metrics: {
              'consented_candidates': 4,
              'verified_consented_evidence': 5,
              'own_created_drives': 2,
              'approved_applicants': 2,
            },
            moduleStatuses: [
              ModuleStatusEntry(
                key: 'candidate_discovery',
                label: 'Consent-Scoped Candidate Discovery',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
              ModuleStatusEntry(
                key: 'interview_pipeline',
                label: 'Interview Pipeline Workflow',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
              ModuleStatusEntry(
                key: 'offers_analytics',
                label: 'Offers & Hiring Analytics',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
            ],
          ),
          highlightsTitle: 'Consented & Officer-Approved Talent Pool',
          highlights: const [
            (
              title: 'Rohan Kulkarni · Computer Science · CGPA 9.05',
              subtitle: 'Python (94%), PostgreSQL (91%), System Design (89%) · Approved for Acme Cloud.',
              badge: 'consented',
            ),
            (
              title: 'Aarav Deshmukh · Computer Science · CGPA 8.84',
              subtitle: 'Python (96%), Django (91%), PostgreSQL (88%) · Verified Repository v2.',
              badge: 'consented',
            ),
            (
              title: 'Ananya Verma · Data Science · CGPA 8.55',
              subtitle: 'TypeScript (86%), FastAPI (84%) · Verified Telemetry Console.',
              badge: 'consented',
            ),
          ],
        );

      case 'university_admin':
      default:
        return DemoRoleSnapshot(
          user: userForRole('university_admin'),
          overview: const DashboardOverview(
            metrics: {
              'active_memberships': 8,
              'verified_evidence': 4,
              'human_approved_outcomes': 2,
              'audit_hash_chain': 'Intact',
            },
            moduleStatuses: [
              ModuleStatusEntry(
                key: 'multi_tenant_rbac',
                label: 'Multi-Tenant RBAC & PostgreSQL RLS',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
              ModuleStatusEntry(
                key: 'audit_ledger',
                label: 'SHA-256 Hash-Chained Audit Ledger',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
              ModuleStatusEntry(
                key: 'reporting_exports',
                label: 'Institutional CSV/XLSX Reporting & Ops Queue',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
              ModuleStatusEntry(
                key: 'branches',
                label: 'Branches & Departments Management',
                status: 'IMPLEMENTED_AND_TESTED',
              ),
            ],
          ),
          highlightsTitle: 'Recent Append-Only Audit Ledger Events',
          highlights: const [
            (
              title: 'placement.human_approved · seq #6',
              subtitle: 'T&P Officer approved QIT2026CS042 for Acme Cloud Systems.',
              badge: 'sha256_ok',
            ),
            (
              title: 'evidence.verified · seq #2',
              subtitle: 'Verified Multi-Tenant Placement Ledger API for QIT2026CS014.',
              badge: 'sha256_ok',
            ),
            (
              title: 'tenant.seeded · seq #1',
              subtitle: 'Initialized tenant ledger for Quasar Institute of Technology.',
              badge: 'sha256_ok',
            ),
          ],
        );
    }
  }

  static List<MobileAssignmentItem> studentAssignments(String institutionId) {
    return const [
      MobileAssignmentItem(
        id: 'demo-assign-django-1',
        targetSkill: 'Django',
        difficulty: 'intermediate',
        status: 'pending',
        attemptsUsed: 0,
        maxAttempts: 3,
        timeLimitSeconds: 900,
      ),
      MobileAssignmentItem(
        id: 'demo-assign-pg-1',
        targetSkill: 'PostgreSQL',
        difficulty: 'intermediate',
        status: 'completed',
        attemptsUsed: 1,
        maxAttempts: 3,
        timeLimitSeconds: 900,
      ),
    ];
  }

  static List<MobileAttemptItem> studentAttempts(String institutionId) {
    return const [
      MobileAttemptItem(
        id: 'demo-att-1',
        assessmentTitle: 'PostgreSQL RLS & Composite FK Verification',
        status: 'passed',
        score: 91,
        deterministicScore: 91,
        plagiarismScore: 4,
        integrityStatus: 'clean',
        questionSnapshot: [],
        codeDefenseQuestions: [],
      ),
    ];
  }

  static List<MobileInterviewItem> studentInterviews(String institutionId) {
    return const [
      MobileInterviewItem(
        id: 'demo-iv-1',
        driveTitle: 'NexaScale Labs — Platform Reliability Engineer',
        stage: 'technical',
        scheduledAt: '2026-12-29 11:00 IST',
        interviewerName: 'Vikram Rao',
        status: 'scheduled',
        recommendation: 'pending',
      ),
    ];
  }

  static List<MobileOfferItem> studentOffers(String institutionId) {
    return const [
      MobileOfferItem(
        id: 'demo-offer-1',
        companyName: 'FinGrid Technologies',
        roleTitle: 'Graduate Backend Engineer',
        compensationLpa: '16 LPA',
        status: 'released',
      ),
    ];
  }

  static List<MobileNotificationItem> notifications(String institutionId) {
    return const [
      MobileNotificationItem(
        id: 'demo-notif-1',
        title: 'Django Verification Challenge Assigned',
        body: 'Randomized practical assessment ready (3 attempts allowed, 15 min timer).',
        category: 'assessment',
        isRead: false,
      ),
      MobileNotificationItem(
        id: 'demo-notif-2',
        title: 'Released Offer: FinGrid Technologies',
        body: 'T&P Officer approved & released your 16 LPA Graduate Backend Engineer offer.',
        category: 'offer',
        isRead: false,
      ),
    ];
  }

  static MobileGitHubStatus githubStatus(String institutionId) {
    return const MobileGitHubStatus(
      oauthConfigured: false,
      username: 'aarav-dev-demo',
      repositoriesCount: 2,
    );
  }

  static MobileBadgeCollection studentBadges(String institutionId) {
    return const MobileBadgeCollection(
      earned: [
        MobileBadgeAward(
          id: 'demo-aw-python',
          badgeSlug: 'python-expert',
          badgeName: 'Python Expert',
          description: 'Demonstrated production-grade Python engineering through practical testing and human verification.',
          category: 'Programming',
          badgeGroup: 'technical',
          mobileAsset: 'assets/images/badges/python-expert.png',
          rarity: 'rare',
          unlockCriteria: 'Pass a Python practical assessment and obtain T&P Officer verification for Python.',
          verificationRequirement: 'Verified Python competency + Passed practical assessment',
          isCore22: true,
          status: 'earned',
          verificationCode: 'demo-code-python-001',
          awardReason: 'Passed practical assessment (92/100) + verified Python competency.',
          earnedAt: '2026-12-20T10:30:00Z',
        ),
        MobileBadgeAward(
          id: 'demo-aw-pg',
          badgeSlug: 'postgresql-pro',
          badgeName: 'PostgreSQL Pro',
          description: 'Verified expertise in relational schema constraints, indexing, and Row-Level Security policies.',
          category: 'Database',
          badgeGroup: 'technical',
          mobileAsset: 'assets/images/badges/postgresql-pro.png',
          rarity: 'rare',
          unlockCriteria: 'Obtain T&P Officer verification for the PostgreSQL competency.',
          verificationRequirement: 'Verified PostgreSQL competency',
          isCore22: true,
          status: 'earned',
          verificationCode: 'demo-code-pg-003',
          awardReason: 'Verified PostgreSQL competency (88%).',
          earnedAt: '2026-12-21T14:15:00Z',
        ),
        MobileBadgeAward(
          id: 'demo-aw-talent',
          badgeSlug: 'verified-talent',
          badgeName: 'Verified Talent',
          description: 'Completed end-to-end evidence validation and earned multiple human-approved competency proofs.',
          category: 'Verification',
          badgeGroup: 'achievement',
          mobileAsset: 'assets/images/badges/verified-talent.png',
          rarity: 'rare',
          unlockCriteria: 'Achieve at least 2 human-verified competencies and 1 verified Evidence Vault artifact.',
          verificationRequirement: '>= 2 Verified Competencies + >= 1 Verified Evidence',
          isCore22: true,
          status: 'earned',
          verificationCode: 'demo-code-talent-008',
          awardReason: '2 verified skills + verified ledger repository.',
          earnedAt: '2026-12-22T09:00:00Z',
        ),
        MobileBadgeAward(
          id: 'demo-aw-ass',
          badgeSlug: 'assessment-passed',
          badgeName: 'Assessment Passed',
          description: 'Completed and passed an official T&P-approved practical competency evaluation.',
          category: 'Assessment',
          badgeGroup: 'milestone',
          mobileAsset: 'assets/images/badges/assessment-passed.png',
          rarity: 'common',
          unlockCriteria: 'Receive PASSED evaluation status on an official AssessmentAttempt.',
          verificationRequirement: '>= 1 AssessmentAttempt passed',
          isCore22: true,
          status: 'earned',
          verificationCode: 'demo-code-ass-015',
          awardReason: 'Passed Tenant Isolation & Permission Guard Challenge.',
          earnedAt: '2026-12-23T11:20:00Z',
        ),
        MobileBadgeAward(
          id: 'demo-aw-gh',
          badgeSlug: 'github-verified',
          badgeName: 'GitHub Verified',
          description: 'Verified source repository activity and provenance linked to student dossier.',
          category: 'Source Provenance',
          badgeGroup: 'milestone',
          mobileAsset: 'assets/images/badges/github-verified.png',
          rarity: 'rare',
          unlockCriteria: 'Verified repository artifact with GitHub handle.',
          verificationRequirement: 'Verified GitHub repository provenance',
          isCore22: true,
          status: 'earned',
          verificationCode: 'demo-code-gh-021',
          awardReason: 'Verified Multi-Tenant Placement Ledger API repo.',
          earnedAt: '2026-12-24T16:40:00Z',
        ),
      ],
      locked: [
        MobileLockedBadgeProgress(
          definition: MobileBadgeDefinition(
            id: 'demo-def-django',
            slug: 'django-specialist',
            name: 'Django Specialist',
            description: 'Mastered multi-tenant Django REST Framework models and permission guards.',
            category: 'Backend',
            badgeGroup: 'technical',
            mobileAsset: 'assets/images/badges/django-specialist.png',
            unlockCriteria: 'Pass Django practical assessment and obtain T&P Officer verification.',
            rarity: 'rare',
            verificationRequirement: 'Verified Django competency + Passed Django assessment',
            isCore22: true,
          ),
          progressPercent: 65,
          progressDetail: 'Passed challenge; awaiting T&P Officer competency verification.',
        ),
        MobileLockedBadgeProgress(
          definition: MobileBadgeDefinition(
            id: 'demo-def-five',
            slug: 'five-skills-verified',
            name: '5 Skills Verified',
            description: 'Sustained verified breadth across five distinct human-approved technical competencies.',
            category: 'Competency Milestone',
            badgeGroup: 'milestone',
            mobileAsset: 'assets/images/badges/five-skills-verified.png',
            unlockCriteria: 'Reach verified status on at least 5 distinct competencies.',
            rarity: 'legendary',
            verificationRequirement: '>= 5 distinct Verified Competencies',
            isCore22: true,
          ),
          progressPercent: 40,
          progressDetail: '2 / 5 distinct verified competencies.',
        ),
      ],
      recentEarned: [
        MobileBadgeAward(
          id: 'demo-aw-gh',
          badgeSlug: 'github-verified',
          badgeName: 'GitHub Verified',
          description: 'Verified source repository activity and provenance linked to student dossier.',
          category: 'Source Provenance',
          badgeGroup: 'milestone',
          mobileAsset: 'assets/images/badges/github-verified.png',
          rarity: 'rare',
          unlockCriteria: 'Verified repository artifact with GitHub handle.',
          verificationRequirement: 'Verified GitHub repository provenance',
          isCore22: true,
          status: 'earned',
          verificationCode: 'demo-code-gh-021',
          awardReason: 'Verified Multi-Tenant Placement Ledger API repo.',
          earnedAt: '2026-12-24T16:40:00Z',
        ),
      ],
    );
  }
}
