import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/demo/demo_data.dart';
import '../../core/networking/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../models/auth_models.dart';
import '../../shared/brand_widgets.dart';
import '../authentication/auth_provider.dart';

class RecruiterMobileWorkspace extends ConsumerStatefulWidget {
  const RecruiterMobileWorkspace({super.key});

  @override
  ConsumerState<RecruiterMobileWorkspace> createState() =>
      _RecruiterMobileWorkspaceState();
}

class _RecruiterMobileWorkspaceState
    extends ConsumerState<RecruiterMobileWorkspace> {
  int _selectedIndex = 0;
  bool _loading = false;
  String? _statusMessage;

  DashboardOverview? _overview;
  List<MobileDriveItem> _drives = const [];
  List<Map<String, dynamic>> _candidates = const [];
  List<MobileInterviewItem> _interviews = const [];
  List<MobileOfferItem> _offers = const [];
  List<MobileNotificationItem> _notifications = const [];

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
      final snap = MobileDemoData.snapshotForRole('recruiter');
      if (!mounted) return;
      setState(() {
        _loading = false;
        _statusMessage = 'Sample Demo Mode: consent-scoped Recruiter preview.';
        _overview = snap.overview;
        _drives = MobileDemoData.drives(active.institutionId);
        _candidates = const [
          {'full_name': 'Aarav Deshmukh', 'department': 'Computer Science'},
        ];
        _interviews = MobileDemoData.studentInterviews(active.institutionId);
        _offers = MobileDemoData.studentOffers(active.institutionId);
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
      final drives = await repo.fetchDrives(instId).catchError((_) => <MobileDriveItem>[]);
      final candidates = await repo.fetchStudents(instId).catchError((_) => <Map<String, dynamic>>[]);
      final interviews = await repo.fetchInterviews(instId).catchError((_) => <MobileInterviewItem>[]);
      final offers = await repo.fetchOffers(instId).catchError((_) => <MobileOfferItem>[]);
      final notifs = await repo.fetchNotifications(instId).catchError((_) => <MobileNotificationItem>[]);
      if (!mounted) return;
      setState(() {
        _overview = overview;
        _drives = drives;
        _candidates = candidates;
        _interviews = interviews;
        _offers = offers;
        _notifications = notifs;
      });
    } catch (err) {
      if (mounted) setState(() => _statusMessage = 'Unable to sync Recruiter data: $err');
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
                'Recruiter (${membership.institutionCode})',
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
                backgroundColor: AppTheme.lavenderSoft,
                padding: const EdgeInsets.all(12),
                child: Text(_statusMessage!, style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(height: 12),
            ],
            if (_loading) const LinearProgressIndicator(),
            if (_selectedIndex == 0) _buildOverview(),
            if (_selectedIndex == 1) _buildDrives(),
            if (_selectedIndex == 2) _buildCandidates(),
            if (_selectedIndex == 3) _buildPipeline(),
            if (_selectedIndex == 4) _buildAlerts(),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _selectedIndex,
        onDestinationSelected: (idx) => setState(() => _selectedIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Overview'),
          NavigationDestination(icon: Icon(Icons.business_center_outlined), label: 'Drives'),
          NavigationDestination(icon: Icon(Icons.person_search_outlined), label: 'Candidates'),
          NavigationDestination(icon: Icon(Icons.timeline_outlined), label: 'Pipeline'),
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
        const TalentTraceBrandBadge(label: 'CONSENT-SCOPED TALENT'),
        const SizedBox(height: 8),
        const Text('Verified Campus Pipeline', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
        const SizedBox(height: 12),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisSpacing: 10,
          mainAxisSpacing: 10,
          childAspectRatio: 1.5,
          children: [
            _metricTile('Consented Talent', '${metrics['consented_students'] ?? _candidates.length}', AppTheme.lavenderSoft),
            _metricTile('Open Drives', '${_drives.length}', AppTheme.coralSoft),
            _metricTile('Interviews', '${_interviews.length}', AppTheme.yellowSoft),
            _metricTile('Offers', '${_offers.length}', AppTheme.successBg),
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

  Widget _buildDrives() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Assigned Placement Drives', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        ..._drives.map(
          (d) => Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text('${d.roleTitle} — ${d.companyName}', style: const TextStyle(fontWeight: FontWeight.w800)),
              subtitle: Text('${d.location} • ${d.packageLpa} • Min CGPA ${d.minCgpa}'),
              trailing: TalentTraceBrandBadge(label: d.status),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildCandidates() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Consented Candidate Dossiers', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        ..._candidates.map(
          (c) => Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              title: Text('${c['full_name'] ?? c['user_email'] ?? 'Verified Student'}', style: const TextStyle(fontWeight: FontWeight.w800)),
              subtitle: Text('${c['department'] ?? 'CS'} • Verified Evidence & Competency Ready'),
              trailing: const Icon(Icons.verified_user_outlined),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildPipeline() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Hiring Progression', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        ..._interviews.map(
          (iv) => Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              title: Text('${iv.stage} — ${iv.driveTitle}', style: const TextStyle(fontWeight: FontWeight.w700)),
              subtitle: Text('${iv.interviewerName} • Status: ${iv.status}'),
            ),
          ),
        ),
        ..._offers.map(
          (of) => Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              title: Text('Offer: ${of.roleTitle} (${of.companyName})', style: const TextStyle(fontWeight: FontWeight.w800)),
              subtitle: Text('CTC: ${of.compensationLpa} • Status: ${of.status}'),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildAlerts() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Recruiter Activity Feed', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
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
