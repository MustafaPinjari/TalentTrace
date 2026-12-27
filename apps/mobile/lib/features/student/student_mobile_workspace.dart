import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/demo/demo_data.dart';
import '../../core/networking/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../models/auth_models.dart';
import '../../models/badge_models.dart';
import '../../shared/brand_widgets.dart';
import '../authentication/auth_provider.dart';

class StudentMobileWorkspace extends ConsumerStatefulWidget {
  const StudentMobileWorkspace({super.key});

  @override
  ConsumerState<StudentMobileWorkspace> createState() =>
      _StudentMobileWorkspaceState();
}

class _StudentMobileWorkspaceState
    extends ConsumerState<StudentMobileWorkspace> {
  int _selectedIndex = 0;
  bool _loading = false;
  String? _statusMessage;

  DashboardOverview? _overview;
  MobileStudentProfile? _profile;
  List<MobileEvidenceItem> _evidence = const [];
  List<MobileCompetencyItem> _competencies = const [];
  List<MobileAssignmentItem> _assignments = const [];
  List<MobileAttemptItem> _attempts = const [];
  List<MobileDriveItem> _drives = const [];
  List<MobileApplicationItem> _applications = const [];
  List<MobileInterviewItem> _interviews = const [];
  List<MobileOfferItem> _offers = const [];
  List<MobileNotificationItem> _notifications = const [];
  MobileGitHubStatus? _githubStatus;
  MobileBadgeCollection? _badges;

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadAll);
  }

  Future<void> _loadAll() async {
    final auth = ref.read(authControllerProvider);
    final active = auth.activeMembership;
    if (active == null) return;
    if (auth.isDemoMode) {
      final instId = active.institutionId;
      if (!mounted) return;
      setState(() {
        _loading = false;
        _statusMessage =
            'Sample Demo Mode: displaying offline synthetic records for ${active.institutionCode}.';
        _overview = MobileDemoData.studentOverview(instId);
        _profile = MobileDemoData.studentProfile(instId);
        _evidence = List<MobileEvidenceItem>.from(
          MobileDemoData.studentEvidence(instId),
        );
        _competencies = List<MobileCompetencyItem>.from(
          MobileDemoData.studentCompetencies(instId),
        );
        _assignments = List<MobileAssignmentItem>.from(
          MobileDemoData.studentAssignments(instId),
        );
        _attempts = List<MobileAttemptItem>.from(
          MobileDemoData.studentAttempts(instId),
        );
        _drives = List<MobileDriveItem>.from(MobileDemoData.drives(instId));
        _applications = List<MobileApplicationItem>.from(
          MobileDemoData.applications(instId),
        );
        _interviews = List<MobileInterviewItem>.from(
          MobileDemoData.studentInterviews(instId),
        );
        _offers = List<MobileOfferItem>.from(
          MobileDemoData.studentOffers(instId),
        );
        _notifications = List<MobileNotificationItem>.from(
          MobileDemoData.notifications(instId),
        );
        _githubStatus = MobileDemoData.githubStatus(instId);
        _badges = MobileDemoData.studentBadges(instId);
      });
      return;
    }
    setState(() {
      _loading = true;
      _statusMessage = null;
    });
    final repo = ref.read(mobileApiRepositoryProvider);
    final instId = active.institutionId;

    try {
      final results = await Future.wait<dynamic>([
        repo.fetchDashboard(instId),
        repo.fetchMyStudentProfile(instId).catchError((_) => null),
        repo.fetchEvidence(instId),
        repo.fetchCompetencies(instId),
        repo.fetchDrives(instId),
        repo.fetchApplications(instId),
        repo.fetchAssignments(instId).catchError((_) => <MobileAssignmentItem>[]),
        repo.fetchAttempts(instId).catchError((_) => <MobileAttemptItem>[]),
        repo.fetchInterviews(instId).catchError((_) => <MobileInterviewItem>[]),
        repo.fetchOffers(instId).catchError((_) => <MobileOfferItem>[]),
        repo.fetchNotifications(instId).catchError((_) => <MobileNotificationItem>[]),
        repo.fetchGitHubStatus(instId).catchError(
              (_) => const MobileGitHubStatus(
                oauthConfigured: false,
                username: '',
                repositoriesCount: 0,
              ),
            ),
        repo.fetchBadgeCollection(instId, scope: 'core').catchError(
              (_) => const MobileBadgeCollection(
                earned: [],
                locked: [],
                recentEarned: [],
              ),
            ),
      ]);
      if (!mounted) return;
      setState(() {
        _overview = results[0] as DashboardOverview;
        _profile = results[1] as MobileStudentProfile?;
        _evidence = results[2] as List<MobileEvidenceItem>;
        _competencies = results[3] as List<MobileCompetencyItem>;
        _drives = results[4] as List<MobileDriveItem>;
        _applications = results[5] as List<MobileApplicationItem>;
        _assignments = results[6] as List<MobileAssignmentItem>;
        _attempts = results[7] as List<MobileAttemptItem>;
        _interviews = results[8] as List<MobileInterviewItem>;
        _offers = results[9] as List<MobileOfferItem>;
        _notifications = results[10] as List<MobileNotificationItem>;
        _githubStatus = results[11] as MobileGitHubStatus?;
        _badges = results[12] as MobileBadgeCollection?;
      });
    } catch (_) {
      if (mounted) {
        setState(() {
          _statusMessage =
              'Live API metrics unavailable without an active Core API connection.';
        });
      }
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _openSubmitEvidenceSheet(String instId) async {
    final titleCtrl = TextEditingController();
    final urlCtrl = TextEditingController();
    final summaryCtrl = TextEditingController();
    final skillsCtrl = TextEditingController(text: 'Python, Django');
    String selectedKind = 'repository';

    final submitted = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.warmWhite,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Padding(
          padding: EdgeInsets.fromLTRB(
            20,
            20,
            20,
            MediaQuery.of(ctx).viewInsets.bottom + 24,
          ),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'Submit Evidence Artifact',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.inkBlack,
                  ),
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  initialValue: selectedKind,
                  decoration: const InputDecoration(labelText: 'Artifact Kind'),
                  items: const [
                    DropdownMenuItem(value: 'repository', child: Text('Code Repository')),
                    DropdownMenuItem(value: 'project', child: Text('Project')),
                    DropdownMenuItem(value: 'certificate', child: Text('Certificate')),
                    DropdownMenuItem(value: 'internship', child: Text('Internship')),
                  ],
                  onChanged: (v) {
                    if (v != null) setSheetState(() => selectedKind = v);
                  },
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: titleCtrl,
                  decoration: const InputDecoration(labelText: 'Title'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: urlCtrl,
                  decoration: const InputDecoration(labelText: 'Source URL (optional)'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: skillsCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Claimed Skills (comma-separated)',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: summaryCtrl,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'Implementation Summary'),
                ),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: () async {
                    if (titleCtrl.text.trim().isEmpty ||
                        summaryCtrl.text.trim().isEmpty) {
                      return;
                    }
                    final isDemo = ref.read(authControllerProvider).isDemoMode;
                    if (isDemo) {
                      final newItem = MobileEvidenceItem(
                        id: 'demo-ev-${DateTime.now().millisecondsSinceEpoch}',
                        kind: selectedKind,
                        title: titleCtrl.text.trim(),
                        summary: summaryCtrl.text.trim(),
                        verificationStatus: 'submitted',
                        version: 1,
                        fingerprint:
                            'demo${DateTime.now().millisecondsSinceEpoch.toRadixString(16)}a7f9021c',
                      );
                      if (mounted) {
                        setState(() {
                          _evidence = [newItem, ..._evidence];
                        });
                      }
                      if (ctx.mounted) Navigator.of(ctx).pop(false);
                      return;
                    }
                    await ref.read(mobileApiRepositoryProvider).submitEvidence(
                          instId,
                          kind: selectedKind,
                          title: titleCtrl.text.trim(),
                          sourceUrl: urlCtrl.text.trim(),
                          summary: summaryCtrl.text.trim(),
                          claimedSkills: skillsCtrl.text
                              .split(',')
                              .map((s) => s.trim())
                              .where((s) => s.isNotEmpty)
                              .toList(),
                        );
                    if (ctx.mounted) Navigator.of(ctx).pop(true);
                  },
                  child: const Text('Submit Evidence'),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    if (submitted == true) {
      await _loadAll();
    }
  }

  Future<void> _openNotificationsSheet(String instId) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.warmWhite,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Padding(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Notifications Feed',
                style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 12),
              if (_notifications.isEmpty)
                const Text('No notifications right now.')
              else
                ..._notifications.map(
                  (n) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: TalentTraceInkCard(
                      backgroundColor: n.isRead ? AppTheme.pureWhite : AppTheme.yellowSoft,
                      child: Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(n.title, style: const TextStyle(fontWeight: FontWeight.w700)),
                                const SizedBox(height: 4),
                                Text(n.body, style: const TextStyle(fontSize: 11.5)),
                              ],
                            ),
                          ),
                          if (!n.isRead)
                            TextButton(
                              onPressed: () async {
                                if (ref.read(authControllerProvider).isDemoMode) {
                                  setState(() {
                                    _notifications = _notifications
                                        .map(
                                          (item) => item.id == n.id
                                              ? MobileNotificationItem(
                                                  id: item.id,
                                                  title: item.title,
                                                  body: item.body,
                                                  category: item.category,
                                                  isRead: true,
                                                )
                                              : item,
                                        )
                                        .toList();
                                  });
                                } else {
                                  await ref
                                      .read(mobileApiRepositoryProvider)
                                      .markNotificationRead(instId, n.id);
                                  await _loadAll();
                                }
                                if (ctx.mounted) setSheetState(() {});
                              },
                              child: const Text('Read'),
                            ),
                        ],
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _openClaimSkillSheet(String instId) async {
    final skillCtrl = TextEditingController();
    final catCtrl = TextEditingController(text: 'Engineering');
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.warmWhite,
      builder: (ctx) => Padding(
        padding: EdgeInsets.fromLTRB(
          20,
          20,
          20,
          MediaQuery.of(ctx).viewInsets.bottom + 24,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Claim Skill & Trigger Verification',
              style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: skillCtrl,
              decoration: const InputDecoration(labelText: 'Skill (e.g. Django)'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: catCtrl,
              decoration: const InputDecoration(labelText: 'Category'),
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: () async {
                final name = skillCtrl.text.trim();
                if (name.isEmpty) return;
                if (ref.read(authControllerProvider).isDemoMode) {
                  setState(() {
                    _competencies = [
                      MobileCompetencyItem(
                        id: 'demo-comp-${DateTime.now().millisecondsSinceEpoch}',
                        skillName: name,
                        category: catCtrl.text.trim(),
                        verificationState: 'assessment_pending',
                        confidenceScore: 25,
                        evidenceCount: 0,
                      ),
                      ..._competencies,
                    ];
                    _assignments = [
                      MobileAssignmentItem(
                        id: 'demo-assign-${DateTime.now().millisecondsSinceEpoch}',
                        targetSkill: name,
                        difficulty: 'intermediate',
                        status: 'pending',
                        attemptsUsed: 0,
                        maxAttempts: 3,
                        timeLimitSeconds: 900,
                      ),
                      ..._assignments,
                    ];
                  });
                } else {
                  await ref.read(mobileApiRepositoryProvider).claimCompetency(
                        instId,
                        skillName: name,
                        category: catCtrl.text.trim(),
                      );
                  await _loadAll();
                }
                if (ctx.mounted) Navigator.of(ctx).pop();
              },
              child: const Text('Submit Skill Claim'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _openChallengeRunnerSheet(
    String instId,
    MobileAssignmentItem assign,
  ) async {
    final isDemo = ref.read(authControllerProvider).isDemoMode;
    MobileAttemptItem? started;
    if (isDemo) {
      started = MobileAttemptItem(
        id: 'demo-attempt-${DateTime.now().millisecondsSinceEpoch}',
        assessmentTitle: '${assign.targetSkill} Practical Verification',
        status: 'assigned',
        score: 0,
        deterministicScore: 0,
        plagiarismScore: 0,
        integrityStatus: 'clean',
        questionSnapshot: [
          {
            'id': 'q-demo-1',
            'title': 'Tenant-Scoped ORM Query',
            'prompt':
                'Write a safe ${assign.targetSkill} handler ensuring institution_id isolation and parameterized queries.',
          },
        ],
        codeDefenseQuestions: const [],
      );
    } else {
      started = await ref.read(mobileApiRepositoryProvider).startAssignment(instId, assign.id);
    }
    if (!mounted) return;

    final codeCtrl = TextEditingController(
      text: 'def solve(institution_id, records):\n    return [r for r in records if r["institution_id"] == institution_id]\n',
    );
    final notesCtrl = TextEditingController(text: 'Submitted from TalentTrace Mobile');
    final defenseCtrl = TextEditingController();
    MobileAttemptItem currentAttempt = started;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.warmWhite,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Padding(
          padding: EdgeInsets.fromLTRB(
            20,
            20,
            20,
            MediaQuery.of(ctx).viewInsets.bottom + 24,
          ),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  currentAttempt.assessmentTitle,
                  style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                ...currentAttempt.questionSnapshot.map(
                  (q) => Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: TalentTraceInkCard(
                      backgroundColor: AppTheme.lavenderSoft,
                      child: Text(
                        '${q['title'] ?? 'Question'}: ${q['prompt'] ?? ''}',
                        style: const TextStyle(fontSize: 11.5),
                      ),
                    ),
                  ),
                ),
                if (currentAttempt.codeDefenseQuestions.isEmpty) ...[
                  TextField(
                    controller: codeCtrl,
                    maxLines: 5,
                    decoration: const InputDecoration(labelText: 'Python / Practical Solution'),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: notesCtrl,
                    decoration: const InputDecoration(labelText: 'Submission Notes'),
                  ),
                  const SizedBox(height: 14),
                  FilledButton(
                    onPressed: () async {
                      if (isDemo) {
                        final res = MobileAttemptItem(
                          id: currentAttempt.id,
                          assessmentTitle: currentAttempt.assessmentTitle,
                          status: 'submitted',
                          score: 86,
                          deterministicScore: 86,
                          plagiarismScore: 6,
                          integrityStatus: 'clean',
                          questionSnapshot: currentAttempt.questionSnapshot,
                          codeDefenseQuestions: const [
                            {
                              'id': 'cd-1',
                              'question': 'Why must institution_id filtering happen server-side on every record?',
                            },
                          ],
                        );
                        setState(() => _attempts = [res, ..._attempts]);
                        setSheetState(() => currentAttempt = res);
                        return;
                      }
                      final res = await ref.read(mobileApiRepositoryProvider).submitAttempt(
                            instId,
                            currentAttempt.id,
                            submittedCode: codeCtrl.text,
                            submittedAnswers: const {},
                            submissionNotes: notesCtrl.text,
                          );
                      await _loadAll();
                      setSheetState(() => currentAttempt = res);
                    },
                    child: const Text('Submit Solution & Run Check'),
                  ),
                ] else ...[
                  Text(
                    'Code Defense Verification (AST Plagiarism: ${currentAttempt.plagiarismScore}%)',
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    (currentAttempt.codeDefenseQuestions.first['question'] ?? '').toString(),
                    style: const TextStyle(fontSize: 11.5),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: defenseCtrl,
                    maxLines: 3,
                    decoration: const InputDecoration(labelText: 'Explain your code defense'),
                  ),
                  const SizedBox(height: 12),
                  FilledButton(
                    onPressed: () async {
                      if (!isDemo && currentAttempt.codeDefenseQuestions.isNotEmpty) {
                        await ref.read(mobileApiRepositoryProvider).submitCodeDefense(
                          instId,
                          currentAttempt.id,
                          [
                            {
                              'question_id':
                                  (currentAttempt.codeDefenseQuestions.first['id'] ?? 'cd-1').toString(),
                              'answer': defenseCtrl.text,
                            },
                          ],
                        );
                        await _loadAll();
                      }
                      if (ctx.mounted) Navigator.of(ctx).pop();
                    },
                    child: const Text('Submit Code Defense'),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final auth = ref.watch(authControllerProvider);
    final user = auth.user;
    final membership = auth.activeMembership;

    if (user == null || membership == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    final instId = membership.institutionId;

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            const TalentTraceMark(size: 26),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                'Student · ${membership.institutionCode}',
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Notifications',
            icon: Badge.count(
              count: _notifications.where((n) => !n.isRead).length,
              isLabelVisible: _notifications.any((n) => !n.isRead),
              child: const Icon(Icons.notifications_outlined),
            ),
            onPressed: () => _openNotificationsSheet(instId),
          ),
          IconButton(
            tooltip: 'Refresh',
            icon: const Icon(Icons.refresh),
            onPressed: _loadAll,
          ),
          IconButton(
            tooltip: 'Sign out',
            icon: const Icon(Icons.logout),
            onPressed: () => ref.read(authControllerProvider.notifier).logout(),
          ),
        ],
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: _loadAll,
          child: IndexedStack(
            index: _selectedIndex,
            children: [
              _buildOverviewTab(user, membership),
              _buildProfileTab(instId),
              _buildEvidenceTab(instId),
              _buildCompetenciesTab(instId),
              _buildOpportunitiesTab(instId),
            ],
          ),
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _selectedIndex,
        onDestinationSelected: (idx) => setState(() => _selectedIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Overview'),
          NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
          NavigationDestination(icon: Icon(Icons.folder_outlined), label: 'Evidence'),
          NavigationDestination(icon: Icon(Icons.verified_outlined), label: 'Skills'),
          NavigationDestination(icon: Icon(Icons.work_outline), label: 'Drives'),
        ],
      ),
    );
  }

  Widget _buildOverviewTab(UserProfile user, MembershipSummary membership) {
    final metrics = _overview?.metrics ?? const {};
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        TalentTraceInkCard(
          backgroundColor: AppTheme.lavenderSoft,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const TalentTraceBrandBadge(
                label: 'STUDENT COMPETENCY WORKSPACE',
                backgroundColor: AppTheme.sunshineYellow,
                textColor: AppTheme.inkBlack,
                borderColor: AppTheme.inkBlack,
              ),
              const SizedBox(height: 10),
              Text(
                membership.institutionName,
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.inkBlack,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                '${user.fullName.isEmpty ? user.email : user.fullName} · Student',
                style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
              ),
              if (user.memberships.length > 1) ...[
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  initialValue: membership.institutionId,
                  isExpanded: true,
                  decoration: const InputDecoration(
                    labelText: 'Switch Verified Institution',
                    isDense: true,
                  ),
                  items: user.memberships
                      .map(
                        (m) => DropdownMenuItem<String>(
                          value: m.institutionId,
                          child: Text(
                            '${m.institutionName} (${m.roleDisplay})',
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      )
                      .toList(),
                  onChanged: (nextId) {
                    if (nextId != null) {
                      ref
                          .read(authControllerProvider.notifier)
                          .selectInstitution(nextId);
                      Future.microtask(_loadAll);
                    }
                  },
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 14),
        if (_loading) const LinearProgressIndicator(),
        if (_statusMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              _statusMessage!,
              style: const TextStyle(fontSize: 11.5, color: AppTheme.textSecondary),
            ),
          ),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            SizedBox(
              width: 170,
              child: TalentTraceInkCard(
                shadowOffset: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Evidence Artifacts', style: TextStyle(fontSize: 10.5)),
                    const SizedBox(height: 6),
                    Text(
                      '${metrics['evidence_total'] ?? _evidence.length}',
                      style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
              ),
            ),
            SizedBox(
              width: 170,
              child: TalentTraceInkCard(
                backgroundColor: AppTheme.yellowSoft,
                shadowOffset: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Verified Skills', style: TextStyle(fontSize: 10.5)),
                    const SizedBox(height: 6),
                    Text(
                      '${metrics['skills_verified'] ?? 0} / ${metrics['skills_total'] ?? _competencies.length}',
                      style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
        if (_githubStatus != null || _assignments.isNotEmpty) ...[
          const SizedBox(height: 14),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              if (_githubStatus != null && _githubStatus!.username.isNotEmpty)
                Chip(
                  backgroundColor: AppTheme.pureWhite,
                  label: Text('GitHub: @${_githubStatus!.username}'),
                ),
              Chip(
                backgroundColor: AppTheme.lavenderSoft,
                label: Text('${_assignments.where((a) => a.status != "completed").length} Challenge(s) Pending'),
              ),
            ],
          ),
        ],
        const SizedBox(height: 18),
        const Text(
          'Granted Server Permission Codes',
          style: TextStyle(
            fontSize: 13.5,
            fontWeight: FontWeight.w700,
            color: AppTheme.inkBlack,
          ),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: membership.permissions
              .map(
                (code) => Chip(
                  backgroundColor: AppTheme.pureWhite,
                  side: const BorderSide(color: AppTheme.border),
                  label: Text(code, style: const TextStyle(fontSize: 10.5)),
                ),
              )
              .toList(),
        ),
      ],
    );
  }

  Widget _buildProfileTab(String instId) {
    final p = _profile;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (p == null)
          const TalentTraceInkCard(
            child: Text('Student profile record not loaded or pending onboarding.'),
          )
        else ...[
          TalentTraceInkCard(
            backgroundColor: p.isRecruiterVisible ? AppTheme.yellowSoft : AppTheme.softIvory,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  p.isRecruiterVisible
                      ? 'Recruiter Consent Active'
                      : 'Private Dossier (Hidden from Recruiters)',
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.inkBlack,
                  ),
                ),
                const SizedBox(height: 10),
                OutlinedButton(
                  onPressed: () async {
                    if (ref.read(authControllerProvider).isDemoMode) {
                      setState(() {
                        _profile = MobileStudentProfile(
                          id: p.id,
                          enrollmentNumber: p.enrollmentNumber,
                          department: p.department,
                          graduationYear: p.graduationYear,
                          cgpa: p.cgpa,
                          status: p.status,
                          githubUsername: p.githubUsername,
                          portfolioUrl: p.portfolioUrl,
                          bio: p.bio,
                          isRecruiterVisible: !p.isRecruiterVisible,
                        );
                      });
                      return;
                    }
                    final updated = await ref
                        .read(mobileApiRepositoryProvider)
                        .updateRecruiterConsent(instId, !p.isRecruiterVisible);
                    if (mounted) setState(() => _profile = updated);
                  },
                  child: Text(
                    p.isRecruiterVisible ? 'Set Dossier Private' : 'Enable Recruiter Consent',
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          TalentTraceInkCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Enrollment: ${p.enrollmentNumber}',
                    style: const TextStyle(fontWeight: FontWeight.w700)),
                const SizedBox(height: 6),
                Text('Department: ${p.department}'),
                const SizedBox(height: 6),
                Text('Batch ${p.graduationYear} · CGPA ${p.cgpa} · Status: ${p.status}'),
                if (p.bio.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  Text(p.bio),
                ],
              ],
            ),
          ),
        ],
        const SizedBox(height: 18),
        _buildAchievementBadgesSection(),
      ],
    );
  }

  Widget _buildAchievementBadgesSection() {
    final earned = _badges?.earned ?? const <MobileBadgeAward>[];
    final locked = _badges?.locked ?? const <MobileLockedBadgeProgress>[];

    Widget renderGroup(String heading, String groupKey) {
      final grpEarned = earned.where((e) => e.badgeGroup == groupKey).toList();
      final grpLocked = locked.where((l) => l.definition.badgeGroup == groupKey).toList();
      if (grpEarned.isEmpty && grpLocked.isEmpty) return const SizedBox.shrink();
      return Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              heading,
              style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                ...grpEarned.map(
                  (aw) => SizedBox(
                    width: 148,
                    child: InkWell(
                      onTap: () => _openBadgeDetailSheet(
                        name: aw.badgeName,
                        assetPath: aw.mobileAsset,
                        description: aw.description,
                        criteria: aw.unlockCriteria,
                        earned: true,
                        awardReason: aw.awardReason,
                        verificationCode: aw.verificationCode,
                      ),
                      child: TalentTraceInkCard(
                        shadowOffset: 2,
                        child: Column(
                          children: [
                            SizedBox(
                              height: 84,
                              width: 84,
                              child: Image.asset(aw.mobileAsset, fit: BoxFit.contain),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              aw.badgeName,
                              textAlign: TextAlign.center,
                              style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700),
                            ),
                            const SizedBox(height: 4),
                            TalentTraceBrandBadge(label: aw.rarity),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
                ...grpLocked.map(
                  (item) => SizedBox(
                    width: 148,
                    child: InkWell(
                      onTap: () => _openBadgeDetailSheet(
                        name: item.definition.name,
                        assetPath: item.definition.mobileAsset,
                        description: item.definition.description,
                        criteria: item.definition.unlockCriteria,
                        earned: false,
                        progressPercent: item.progressPercent,
                        progressDetail: item.progressDetail,
                      ),
                      child: TalentTraceInkCard(
                        backgroundColor: AppTheme.softIvory,
                        shadowOffset: 1,
                        child: Column(
                          children: [
                            Opacity(
                              opacity: 0.42,
                              child: SizedBox(
                                height: 84,
                                width: 84,
                                child: Image.asset(item.definition.mobileAsset, fit: BoxFit.contain),
                              ),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              item.definition.name,
                              textAlign: TextAlign.center,
                              style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600),
                            ),
                            const SizedBox(height: 6),
                            LinearProgressIndicator(
                              value: (item.progressPercent / 100).clamp(0.0, 1.0),
                              color: AppTheme.lavender,
                              backgroundColor: AppTheme.pureWhite,
                            ),
                            const SizedBox(height: 4),
                            Text(
                              'Locked · ${item.progressPercent}%',
                              style: const TextStyle(fontSize: 10, color: AppTheme.textMuted),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text(
              'Achievement Badges',
              style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w700),
            ),
            TalentTraceBrandBadge(label: '${earned.length} Earned'),
          ],
        ),
        const SizedBox(height: 12),
        if (earned.isEmpty && locked.isEmpty)
          const TalentTraceInkCard(
            child: Text('Complete verified assessments and competencies to unlock official TalentTrace badges.'),
          )
        else ...[
          renderGroup('A. Technical Badges', 'technical'),
          renderGroup('B. Achievement Badges', 'achievement'),
          renderGroup('C. Milestone Badges', 'milestone'),
        ],
      ],
    );
  }

  void _openBadgeDetailSheet({
    required String name,
    required String assetPath,
    required String description,
    required String criteria,
    required bool earned,
    String? awardReason,
    String? verificationCode,
    int progressPercent = 0,
    String progressDetail = '',
  }) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: AppTheme.warmWhite,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Opacity(
                opacity: earned ? 1.0 : 0.45,
                child: SizedBox(
                  height: 120,
                  width: 120,
                  child: Image.asset(assetPath, fit: BoxFit.contain),
                ),
              ),
              const SizedBox(height: 12),
              Text(name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
              const SizedBox(height: 8),
              Text(description, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12)),
              const SizedBox(height: 12),
              TalentTraceInkCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Unlock Requirements', style: TextStyle(fontWeight: FontWeight.w700)),
                    const SizedBox(height: 4),
                    Text(criteria, style: const TextStyle(fontSize: 11.5)),
                    if (earned && (awardReason ?? '').isNotEmpty) ...[
                      const SizedBox(height: 8),
                      Text('Verified: $awardReason', style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600)),
                    ],
                    if (earned && (verificationCode ?? '').isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text('Proof Code: $verificationCode', style: const TextStyle(fontSize: 10, color: AppTheme.textMuted)),
                    ],
                    if (!earned) ...[
                      const SizedBox(height: 8),
                      Text('Progress ($progressPercent%): $progressDetail', style: const TextStyle(fontSize: 10.5)),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildEvidenceTab(String instId) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        FilledButton.icon(
          onPressed: () => _openSubmitEvidenceSheet(instId),
          icon: const Icon(Icons.add),
          label: const Text('Submit Evidence Artifact'),
        ),
        const SizedBox(height: 16),
        if (_evidence.isEmpty)
          const TalentTraceInkCard(
            child: Text('No evidence artifacts recorded yet.'),
          )
        else
          ..._evidence.map(
            (ev) => Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: TalentTraceInkCard(
                shadowOffset: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Text(
                            '${ev.title} (v${ev.version})',
                            style: const TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w700,
                              color: AppTheme.inkBlack,
                            ),
                          ),
                        ),
                        TalentTraceBrandBadge(label: ev.verificationStatus),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(ev.summary, style: const TextStyle(fontSize: 12)),
                    if (ev.fingerprint.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text(
                        'sha256:${ev.fingerprint.substring(0, ev.fingerprint.length > 16 ? 16 : ev.fingerprint.length)}...',
                        style: const TextStyle(fontSize: 10.5, color: AppTheme.textMuted),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildCompetenciesTab(String instId) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        FilledButton.icon(
          onPressed: () => _openClaimSkillSheet(instId),
          icon: const Icon(Icons.add_task),
          label: const Text('Claim Skill for Verification'),
        ),
        const SizedBox(height: 16),
        const Text(
          'Skill Competency Matrix',
          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 10),
        if (_competencies.isEmpty)
          const TalentTraceInkCard(
            child: Text('No competencies recorded yet.'),
          )
        else
          ..._competencies.map(
            (c) => Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: TalentTraceInkCard(
                shadowOffset: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          c.skillName,
                          style: const TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.inkBlack,
                          ),
                        ),
                        TalentTraceBrandBadge(label: c.verificationState),
                      ],
                    ),
                    const SizedBox(height: 8),
                    LinearProgressIndicator(
                      value: (c.confidenceScore / 100).clamp(0.0, 1.0),
                      color: AppTheme.coralOrange,
                      backgroundColor: AppTheme.softIvory,
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Confidence: ${c.confidenceScore}% · ${c.evidenceCount} artifact(s)',
                      style: const TextStyle(fontSize: 11.5),
                    ),
                  ],
                ),
              ),
            ),
          ),
        const SizedBox(height: 14),
        const Text(
          'Randomized Verification Challenges',
          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 10),
        if (_assignments.isEmpty)
          const TalentTraceInkCard(
            child: Text('No randomized verification challenges assigned yet.'),
          )
        else
          ..._assignments.map(
            (a) => Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: TalentTraceInkCard(
                backgroundColor: AppTheme.lavenderSoft,
                shadowOffset: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          a.targetSkill,
                          style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700),
                        ),
                        TalentTraceBrandBadge(label: a.status),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Difficulty: ${a.difficulty} · Attempts: ${a.attemptsUsed}/${a.maxAttempts} · Limit: ${(a.timeLimitSeconds / 60).round()}m',
                      style: const TextStyle(fontSize: 11.5),
                    ),
                    if (a.attemptsUsed < a.maxAttempts) ...[
                      const SizedBox(height: 10),
                      FilledButton(
                        onPressed: () => _openChallengeRunnerSheet(instId, a),
                        child: const Text('Start Timed Challenge'),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildOpportunitiesTab(String instId) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text(
          'Open Campus Drives',
          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 10),
        if (_drives.isEmpty)
          const TalentTraceInkCard(child: Text('No active campus drives.'))
        else
          ..._drives.map(
            (d) => Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: TalentTraceInkCard(
                shadowOffset: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${d.companyName} — ${d.roleTitle}',
                      style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 4),
                    Text('Min CGPA ${d.minCgpa} · ${d.packageLpa} · ${d.location}'),
                    if (d.status == 'open') ...[
                      const SizedBox(height: 10),
                      FilledButton(
                        onPressed: () async {
                          if (ref.read(authControllerProvider).isDemoMode) {
                            final alreadyApplied = _applications.any(
                              (a) => a.driveTitle.contains(d.companyName),
                            );
                            if (alreadyApplied) return;
                            setState(() {
                              _applications = [
                                MobileApplicationItem(
                                  id: 'demo-app-${DateTime.now().millisecondsSinceEpoch}',
                                  driveTitle: '${d.companyName} — ${d.roleTitle}',
                                  humanDecision: 'pending',
                                  advisoryScore: 84,
                                ),
                                ..._applications,
                              ];
                            });
                            return;
                          }
                          await ref
                              .read(mobileApiRepositoryProvider)
                              .applyToDrive(instId, d.id);
                          await _loadAll();
                        },
                        child: const Text('Apply to Drive'),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
        const SizedBox(height: 18),
        const Text(
          'Application Tracker',
          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 10),
        if (_applications.isEmpty)
          const TalentTraceInkCard(child: Text('No placement applications submitted yet.'))
        else
          ..._applications.map(
            (app) => Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: TalentTraceInkCard(
                shadowOffset: 2,
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Expanded(
                      child: Text(
                        '${app.driveTitle} (Match ${app.advisoryScore}%)',
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                    TalentTraceBrandBadge(label: app.humanDecision),
                  ],
                ),
              ),
            ),
          ),
        const SizedBox(height: 18),
        const Text(
          'Interview Schedule',
          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 10),
        if (_interviews.isEmpty)
          const TalentTraceInkCard(child: Text('No interviews scheduled yet.'))
        else
          ..._interviews.map(
            (iv) => Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: TalentTraceInkCard(
                shadowOffset: 2,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(iv.driveTitle, style: const TextStyle(fontWeight: FontWeight.w700)),
                    const SizedBox(height: 4),
                    Text('Stage: ${iv.stage} · Panel: ${iv.interviewerName} · ${iv.scheduledAt}'),
                  ],
                ),
              ),
            ),
          ),
        const SizedBox(height: 18),
        const Text(
          'Placement Offers',
          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 10),
        if (_offers.isEmpty)
          const TalentTraceInkCard(child: Text('No placement offers released yet.'))
        else
          ..._offers.map(
            (offer) => Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: TalentTraceInkCard(
                backgroundColor: offer.status == 'accepted' ? AppTheme.yellowSoft : AppTheme.pureWhite,
                shadowOffset: 2,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Text(
                            '${offer.companyName} — ${offer.roleTitle}',
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                        ),
                        TalentTraceBrandBadge(label: offer.status),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text('Compensation: ${offer.compensationLpa}'),
                    if (offer.status == 'released') ...[
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          FilledButton(
                            onPressed: () async {
                              if (ref.read(authControllerProvider).isDemoMode) {
                                setState(() {
                                  _offers = _offers
                                      .map(
                                        (o) => o.id == offer.id
                                            ? MobileOfferItem(
                                                id: o.id,
                                                companyName: o.companyName,
                                                roleTitle: o.roleTitle,
                                                compensationLpa: o.compensationLpa,
                                                status: 'accepted',
                                              )
                                            : o,
                                      )
                                      .toList();
                                });
                                return;
                              }
                              await ref
                                  .read(mobileApiRepositoryProvider)
                                  .actionOffer(instId, offer.id, 'accept');
                              await _loadAll();
                            },
                            child: const Text('Accept Offer'),
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }
}
