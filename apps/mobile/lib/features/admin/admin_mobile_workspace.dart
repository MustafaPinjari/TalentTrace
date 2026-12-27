import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/demo/demo_data.dart';
import '../../core/networking/api_client.dart';
import '../../core/theme/app_theme.dart';
import '../../models/auth_models.dart';
import '../../shared/brand_widgets.dart';
import '../authentication/auth_provider.dart';

class AdminMobileWorkspace extends ConsumerStatefulWidget {
  const AdminMobileWorkspace({super.key});

  @override
  ConsumerState<AdminMobileWorkspace> createState() => _AdminMobileWorkspaceState();
}

class _AdminMobileWorkspaceState extends ConsumerState<AdminMobileWorkspace> {
  int _selectedIndex = 0;
  bool _loading = false;
  String? _statusMessage;

  DashboardOverview? _overview;
  List<Map<String, dynamic>> _memberships = const [];
  List<Map<String, dynamic>> _auditLogs = const [];
  Map<String, dynamic> _billing = const {};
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
      final snap = MobileDemoData.snapshotForRole('university_admin');
      if (!mounted) return;
      setState(() {
        _loading = false;
        _statusMessage = 'Sample Demo Mode: University Governance & Audit preview.';
        _overview = snap.overview;
        _memberships = const [
          {'user_email': 'student@quasartech.edu', 'role': 'student', 'is_active': true},
          {'user_email': 'tpo@quasartech.edu', 'role': 'tp_officer', 'is_active': true},
        ];
        _auditLogs = const [
          {'action': 'evidence.verified', 'summary': 'TPO verified Distributed Ledger Capstone', 'created_at': '2026-12-27T06:00:00Z'},
          {'action': 'competency.verified', 'summary': 'Human officer verified Django competency', 'created_at': '2026-12-27T06:05:00Z'},
        ];
        _billing = const {
          'subscription': {'plan_name': 'Campus Starter', 'status': 'trial'},
          'usage': {'students_count': 42, 'assessments_count': 18},
        };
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
      final mems = await repo.fetchMemberships(instId).catchError((_) => <Map<String, dynamic>>[]);
      final audits = await repo.fetchAuditLogs(instId).catchError((_) => <Map<String, dynamic>>[]);
      final billing = await repo.fetchBillingOverview(instId).catchError((_) => <String, dynamic>{});
      final notifs = await repo.fetchNotifications(instId).catchError((_) => <MobileNotificationItem>[]);
      if (!mounted) return;
      setState(() {
        _overview = overview;
        _memberships = mems;
        _auditLogs = audits;
        _billing = billing;
        _notifications = notifs;
      });
    } catch (err) {
      if (mounted) setState(() => _statusMessage = 'Unable to sync Admin governance: $err');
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
                'University Admin (${membership.institutionCode})',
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
            if (_selectedIndex == 1) _buildMemberships(),
            if (_selectedIndex == 2) _buildAudit(),
            if (_selectedIndex == 3) _buildBilling(),
            if (_selectedIndex == 4) _buildAlerts(),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _selectedIndex,
        onDestinationSelected: (idx) => setState(() => _selectedIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.shield_outlined), label: 'Overview'),
          NavigationDestination(icon: Icon(Icons.manage_accounts_outlined), label: 'Members'),
          NavigationDestination(icon: Icon(Icons.receipt_long_outlined), label: 'Audit'),
          NavigationDestination(icon: Icon(Icons.credit_card_outlined), label: 'Billing'),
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
        const TalentTraceBrandBadge(label: 'INSTITUTION GOVERNANCE'),
        const SizedBox(height: 8),
        const Text('Multi-Tenant RBAC & Audit Center', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
        const SizedBox(height: 12),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisSpacing: 10,
          mainAxisSpacing: 10,
          childAspectRatio: 1.5,
          children: [
            _metricTile('Memberships', '${metrics['memberships_total'] ?? _memberships.length}', AppTheme.lavenderSoft),
            _metricTile('Audit Events', '${metrics['audit_events_total'] ?? _auditLogs.length}', AppTheme.coralSoft),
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

  Widget _buildMemberships() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Institutional Memberships', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        ..._memberships.map(
          (m) => Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              title: Text('${m['user_email'] ?? 'Member'}', style: const TextStyle(fontWeight: FontWeight.w800)),
              subtitle: Text('Role: ${m['role'] ?? ''}'),
              trailing: TalentTraceBrandBadge(
                label: (m['is_active'] == true) ? 'Active' : 'Revoked',
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildAudit() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Audit Chain', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        ..._auditLogs.map(
          (a) => Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              title: Text('${a['action'] ?? 'audit.event'}', style: const TextStyle(fontWeight: FontWeight.w800)),
              subtitle: Text('${a['summary'] ?? ''}'),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildBilling() {
    final sub = (_billing['subscription'] as Map<String, dynamic>?) ?? const {};
    final usage = (_billing['usage'] as Map<String, dynamic>?) ?? const {};
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Plan & Monthly Usage', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
        const SizedBox(height: 10),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Active Plan: ${sub['plan_name'] ?? 'Campus Starter'} (${sub['status'] ?? 'trial'})',
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5),
                ),
                const SizedBox(height: 8),
                Text('Tracked Students: ${usage['students_count'] ?? 0}'),
                Text('Monthly Assessments: ${usage['assessments_count'] ?? 0}'),
              ],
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
        const Text('Governance Notifications', style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800)),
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
