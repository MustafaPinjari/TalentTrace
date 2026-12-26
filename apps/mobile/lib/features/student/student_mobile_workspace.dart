import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/demo/demo_data.dart';
import '../../core/networking/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../models/auth_models.dart';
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
  List<MobileDriveItem> _drives = const [];
  List<MobileApplicationItem> _applications = const [];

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
        _drives = List<MobileDriveItem>.from(MobileDemoData.drives(instId));
        _applications = List<MobileApplicationItem>.from(
          MobileDemoData.applications(instId),
        );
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
      ]);
      if (!mounted) return;
      setState(() {
        _overview = results[0] as DashboardOverview;
        _profile = results[1] as MobileStudentProfile?;
        _evidence = results[2] as List<MobileEvidenceItem>;
        _competencies = results[3] as List<MobileCompetencyItem>;
        _drives = results[4] as List<MobileDriveItem>;
        _applications = results[5] as List<MobileApplicationItem>;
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
                    fontSize: 19,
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
            const TalentTraceMark(size: 30),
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
              _buildCompetenciesTab(),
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
                  fontSize: 20,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.inkBlack,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                '${user.fullName.isEmpty ? user.email : user.fullName} · Student',
                style: const TextStyle(fontSize: 14, color: AppTheme.textSecondary),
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
              style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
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
                    const Text('Evidence Artifacts', style: TextStyle(fontSize: 12)),
                    const SizedBox(height: 6),
                    Text(
                      '${metrics['evidence_total'] ?? _evidence.length}',
                      style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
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
                    const Text('Verified Skills', style: TextStyle(fontSize: 12)),
                    const SizedBox(height: 6),
                    Text(
                      '${metrics['skills_verified'] ?? 0} / ${metrics['skills_total'] ?? _competencies.length}',
                      style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 18),
        const Text(
          'Granted Server Permission Codes',
          style: TextStyle(
            fontSize: 16,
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
                  label: Text(code, style: const TextStyle(fontSize: 12)),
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
                    fontSize: 17,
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
      ],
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
                              fontSize: 16,
                              fontWeight: FontWeight.w700,
                              color: AppTheme.inkBlack,
                            ),
                          ),
                        ),
                        TalentTraceBrandBadge(label: ev.verificationStatus),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(ev.summary, style: const TextStyle(fontSize: 14)),
                    if (ev.fingerprint.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text(
                        'sha256:${ev.fingerprint.substring(0, ev.fingerprint.length > 16 ? 16 : ev.fingerprint.length)}...',
                        style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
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

  Widget _buildCompetenciesTab() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: _competencies.isEmpty
          ? [
              const TalentTraceInkCard(
                child: Text('No competencies recorded yet.'),
              ),
            ]
          : _competencies
              .map(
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
                                fontSize: 16,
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
                          style: const TextStyle(fontSize: 13),
                        ),
                      ],
                    ),
                  ),
                ),
              )
              .toList(),
    );
  }

  Widget _buildOpportunitiesTab(String instId) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text(
          'Open Campus Drives',
          style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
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
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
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
          style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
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
      ],
    );
  }
}
