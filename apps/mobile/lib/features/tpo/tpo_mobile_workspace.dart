import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/demo/demo_data.dart';
import '../../core/networking/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../models/auth_models.dart';
import '../../shared/brand_widgets.dart';
import '../authentication/auth_provider.dart';

class TpoMobileWorkspace extends ConsumerStatefulWidget {
  const TpoMobileWorkspace({super.key});

  @override
  ConsumerState<TpoMobileWorkspace> createState() => _TpoMobileWorkspaceState();
}

class _TpoMobileWorkspaceState extends ConsumerState<TpoMobileWorkspace> {
  int _selectedIndex = 0;
  bool _loading = false;
  String? _statusMessage;
  Timer? _pollTimer;

  DashboardOverview? _overview;
  List<Map<String, dynamic>> _students = const [];
  List<Map<String, dynamic>> _evidence = const [];
  List<MobileApplicationItem> _applications = const [];
  List<MobileNotificationItem> _notifications = const [];

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadAll);
    _pollTimer = Timer.periodic(const Duration(seconds: 30), (_) => _pollEvents());
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  Future<void> _pollEvents() async {
    final auth = ref.read(authControllerProvider);
    final active = auth.activeMembership;
    if (active == null || auth.isDemoMode) return;
    try {
      await ref.read(mobileApiRepositoryProvider).pollTenantEvents(active.institutionId);
    } catch (_) {}
  }

  Future<void> _loadAll() async {
    final auth = ref.read(authControllerProvider);
    final active = auth.activeMembership;
    if (active == null) return;
    if (auth.isDemoMode) {
      final snap = MobileDemoData.snapshotForRole('tp_officer');
      if (!mounted) return;
      setState(() {
        _loading = false;
        _statusMessage = 'Sample Demo Mode: T&P Officer operations preview.';
        _overview = snap.overview;
        _students = const [
          {'full_name': 'Aarav Deshmukh', 'enrollment_number': 'QT2026001', 'department': 'Computer Science', 'cgpa': '8.92'},
          {'full_name': 'Diya Kulkarni', 'enrollment_number': 'QT2026014', 'department': 'IT', 'cgpa': '9.15'},
        ];
        _evidence = const [
          {'id': 'demo-ev-1', 'title': 'Distributed Ledger Capstone', 'student_name': 'Aarav Deshmukh', 'verification_status': 'analyzed'},
          {'id': 'demo-ev-2', 'title': 'PostgreSQL Indexing Benchmark', 'student_name': 'Diya Kulkarni', 'verification_status': 'submitted'},
        ];
        _applications = MobileDemoData.applications(active.institutionId);
        _notifications = MobileDemoData.notifications(active.institutionId);
      });
      return;
    }

    setState(() {
      _loading = true;
      _statusMessage = null;
    });
    try {
      final repo = ref.read(mobileApiRepositoryProvider);
      final instId = active.institutionId;
      final overview = await repo.fetchDashboard(instId);
      final students = await repo.fetchStudents(instId).catchError((_) => <Map<String, dynamic>>[]);
      final evidence = await repo.fetchEvidenceList(instId).catchError((_) => <Map<String, dynamic>>[]);
      final apps = await repo.fetchApplications(instId).catchError((_) => <MobileApplicationItem>[]);
      final notifs = await repo.fetchNotifications(instId).catchError((_) => <MobileNotificationItem>[]);
      if (!mounted) return;
      setState(() {
        _overview = overview;
        _students = students;
        _evidence = evidence;
        _applications = apps;
        _notifications = notifs;
      });
    } catch (err) {
      if (mounted) {
        setState(() => _statusMessage = 'Unable to sync T&P workspace: $err');
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = ref.watch(authControllerProvider);
    final membership = auth.activeMembership;
    if (membership == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            const TalentTraceMark(size: 26),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                'T&P Operations (${membership.institutionCode})',
                overflow: TextOverflow.ellipsis,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
          ],
        ),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _loadAll),
          IconButton(
            icon: const Icon(Icons.logout),
            tooltip: 'Sign out',
            onPressed: () => ref.read(authControllerProvider.notifier).logout(),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadAll,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (_statusMessage != null) ...[
              TalentTraceInkCard(
                backgroundColor: AppTheme.yellowSoft,
                padding: const EdgeInsets.all(12),
                child: Text(_statusMessage!, style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(height: 12),
            ],
            if (_loading) const LinearProgressIndicator(),
            if (_selectedIndex == 0) _buildOverview(),
            if (_selectedIndex == 1) _buildStudents(),
            if (_selectedIndex == 2) _buildEvidenceReview(auth.isDemoMode, membership.institutionId),
            if (_selectedIndex == 3) _buildPlacements(auth.isDemoMode, membership.institutionId),
            if (_selectedIndex == 4) _buildNotifications(auth.isDemoMode, membership.institutionId),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _selectedIndex,
        onDestinationSelected: (idx) => setState(() => _selectedIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Overview'),
          NavigationDestination(icon: Icon(Icons.groups_outlined), label: 'Students'),
          NavigationDestination(icon: Icon(Icons.verified_outlined), label: 'Reviews'),
          NavigationDestination(icon: Icon(Icons.work_outline), label: 'Placements'),
          NavigationDestination(icon: Icon(Icons.notifications_outlined), label: 'Alerts'),
        ],
      ),
    );
  }

  Widget _buildOverview() {
    final metrics = _overview?.metrics ?? const {};
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const TalentTraceBrandBadge(label: 'PLACEMENT OFFICE'),
        const SizedBox(height: 8),
        const Text(
          'Campus Verification & Drive Gate',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 12),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisSpacing: 10,
          mainAxisSpacing: 10,
          childAspectRatio: 1.5,
          children: [
            _metricTile('Students', '${metrics['students_total'] ?? _students.length}', AppTheme.lavenderSoft),
            _metricTile('Pending Reviews', '${metrics['pending_evidence_reviews'] ?? _evidence.length}', AppTheme.coralSoft),
            _metricTile('Active Drives', '${metrics['active_drives'] ?? 2}', AppTheme.yellowSoft),
            _metricTile('Applications', '${_applications.length}', AppTheme.successBg),
          ],
        ),
      ],
    );
  }

  Widget _metricTile(String label, String value, Color bg) {
    return TalentTraceInkCard(
      backgroundColor: bg,
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(label, style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700, color: AppTheme.textSecondary)),
          const SizedBox(height: 4),
          Text(value, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: AppTheme.inkBlack)),
        ],
      ),
    );
  }

  Widget _buildStudents() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Institutional Students', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        ..._students.map(
          (s) => Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Card(
              child: ListTile(
                title: Text('${s['full_name'] ?? s['user_email'] ?? 'Student'}', style: const TextStyle(fontWeight: FontWeight.w800)),
                subtitle: Text('${s['enrollment_number'] ?? ''} • ${s['department'] ?? ''} • CGPA ${s['cgpa'] ?? '—'}'),
                trailing: const TalentTraceBrandBadge(label: 'Active'),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildEvidenceReview(bool isDemo, String instId) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Evidence Verification Queue', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        if (_evidence.isEmpty)
          const Card(child: Padding(padding: EdgeInsets.all(16), child: Text('No evidence artifacts in queue.')))
        else
          ..._evidence.map(
            (ev) => Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${ev['title'] ?? 'Evidence'}', style: const TextStyle(fontWeight: FontWeight.w800)),
                    const SizedBox(height: 4),
                    Text('Student: ${ev['student_name'] ?? '—'} • Status: ${ev['verification_status'] ?? 'submitted'}'),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        ElevatedButton(
                          onPressed: () async {
                            if (isDemo) {
                              setState(() => _statusMessage = 'Demo mode: verification simulated locally.');
                              return;
                            }
                            await ref.read(mobileApiRepositoryProvider).verifyEvidence(
                                  instId,
                                  '${ev['id']}',
                                  verificationStatus: 'verified',
                                  notes: 'Verified via TPO Mobile Workspace',
                                );
                            await _loadAll();
                          },
                          child: const Text('Verify'),
                        ),
                        const SizedBox(width: 8),
                        OutlinedButton(
                          onPressed: () async {
                            if (isDemo) {
                              setState(() => _statusMessage = 'Demo mode: flag simulated locally.');
                              return;
                            }
                            await ref.read(mobileApiRepositoryProvider).verifyEvidence(
                                  instId,
                                  '${ev['id']}',
                                  verificationStatus: 'flagged',
                                  notes: 'Flagged for clarification on mobile',
                                );
                            await _loadAll();
                          },
                          child: const Text('Flag'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildPlacements(bool isDemo, String instId) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Candidate Drive Decisions', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        if (_applications.isEmpty)
          const Card(child: Padding(padding: EdgeInsets.all(16), child: Text('No candidate drive applications awaiting review.')))
        else
          ..._applications.map(
            (app) => Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(app.driveTitle, style: const TextStyle(fontWeight: FontWeight.w800)),
                    const SizedBox(height: 4),
                    Text('Advisory Score: ${app.advisoryScore}% • Decision: ${app.humanDecision}'),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        ElevatedButton(
                          onPressed: () async {
                            if (isDemo) {
                              setState(() => _statusMessage = 'Demo mode: application approval simulated.');
                              return;
                            }
                            await ref.read(mobileApiRepositoryProvider).decideApplication(
                                  instId,
                                  app.id,
                                  humanDecision: 'approved',
                                  notes: 'Approved from TPO Mobile',
                                );
                            await _loadAll();
                          },
                          child: const Text('Approve'),
                        ),
                        const SizedBox(width: 8),
                        OutlinedButton(
                          onPressed: () async {
                            if (isDemo) {
                              setState(() => _statusMessage = 'Demo mode: hold simulated.');
                              return;
                            }
                            await ref.read(mobileApiRepositoryProvider).decideApplication(
                                  instId,
                                  app.id,
                                  humanDecision: 'hold',
                                  notes: 'Placed on hold from TPO Mobile',
                                );
                            await _loadAll();
                          },
                          child: const Text('Hold'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildNotifications(bool isDemo, String instId) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Operational Notifications', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        ElevatedButton.icon(
          icon: const Icon(Icons.notifications_active_outlined),
          label: const Text('Register Device for Push Notifications'),
          onPressed: () async {
            if (isDemo) {
              setState(() => _statusMessage = 'Demo mode: push device token boundary tested locally.');
              return;
            }
            await ref.read(mobileApiRepositoryProvider).registerPushToken(
                  instId,
                  platform: 'android',
                  deviceToken: 'tt-mobile-fcm-${DateTime.now().millisecondsSinceEpoch}',
                );
            if (mounted) {
              setState(() => _statusMessage = 'Registered device token for FCM alerts.');
            }
          },
        ),
        const SizedBox(height: 12),
        ..._notifications.map(
          (n) => Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              title: Text(n.title, style: const TextStyle(fontWeight: FontWeight.w700)),
              subtitle: Text(n.body),
            ),
          ),
        ),
      ],
    );
  }
}
