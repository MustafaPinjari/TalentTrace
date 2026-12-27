import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/demo/demo_data.dart';
import '../core/networking/api_client.dart';
import '../core/theme/app_theme.dart';
import '../features/authentication/auth_provider.dart';
import '../models/auth_models.dart';
import 'brand_widgets.dart';

class RoleDashboardScaffold extends ConsumerStatefulWidget {
  const RoleDashboardScaffold({
    super.key,
    required this.expectedRole,
    required this.roleHeadline,
    required this.privacyBanner,
  });

  final String expectedRole;
  final String roleHeadline;
  final String privacyBanner;

  @override
  ConsumerState<RoleDashboardScaffold> createState() =>
      _RoleDashboardScaffoldState();
}

class _RoleDashboardScaffoldState extends ConsumerState<RoleDashboardScaffold> {
  DashboardOverview? _overview;
  DemoRoleSnapshot? _demoSnapshot;
  List<MobileNotificationItem> _notifications = const [];
  bool _loading = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadDashboard);
  }

  Future<void> _loadDashboard() async {
    final auth = ref.read(authControllerProvider);
    final active = auth.activeMembership;
    if (active == null) return;
    if (auth.isDemoMode) {
      final snap = MobileDemoData.snapshotForRole(widget.expectedRole);
      if (mounted) {
        setState(() {
          _loading = false;
          _error = 'Sample Demo Mode: displaying offline synthetic records.';
          _demoSnapshot = snap;
          _overview = snap.overview;
          _notifications = MobileDemoData.notifications(active.institutionId);
        });
      }
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
      _demoSnapshot = null;
    });
    try {
      final repo = ref.read(mobileApiRepositoryProvider);
      final data = await repo.fetchDashboard(active.institutionId);
      final notifs = await repo.fetchNotifications(active.institutionId).catchError(
            (_) => <MobileNotificationItem>[],
          );
      if (mounted) {
        setState(() {
          _overview = data;
          _notifications = notifs;
        });
      }
    } catch (err) {
      if (mounted) {
        setState(() {
          _error = err is PermissionDeniedException
              ? err.message
              : 'Dashboard metrics unavailable without an active Core API connection.';
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          _loading = false;
        });
      }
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

    if (membership.role != widget.expectedRole) {
      return Scaffold(
        appBar: AppBar(title: const Text('Access Restricted')),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: TalentTraceInkCard(
              backgroundColor: AppTheme.dangerBg,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text(
                    '403 · Role Route Mismatch',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                      color: AppTheme.dangerText,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    'Active membership role "${membership.roleDisplay}" cannot access this screen.',
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: AppTheme.textSecondary),
                  ),
                  const SizedBox(height: 18),
                  FilledButton(
                    onPressed: () =>
                        ref.read(authControllerProvider.notifier).logout(),
                    child: const Text('Sign Out'),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            const TalentTraceMark(size: 26),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                '${membership.roleDisplay} · ${membership.institutionCode}',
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
            onPressed: () {
              showModalBottomSheet<void>(
                context: context,
                backgroundColor: AppTheme.warmWhite,
                builder: (ctx) => Padding(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Institutional Notifications',
                        style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 12),
                      if (_notifications.isEmpty)
                        const Text('No notifications queued.')
                      else
                        ..._notifications.map(
                          (n) => Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: TalentTraceInkCard(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(n.title, style: const TextStyle(fontWeight: FontWeight.w700)),
                                  const SizedBox(height: 4),
                                  Text(n.body, style: const TextStyle(fontSize: 11.5)),
                                ],
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              );
            },
          ),
          IconButton(
            tooltip: 'Refresh',
            icon: const Icon(Icons.refresh),
            onPressed: _loadDashboard,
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
          onRefresh: _loadDashboard,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              TalentTraceInkCard(
                backgroundColor: AppTheme.lavenderSoft,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    TalentTraceBrandBadge(
                      label: widget.roleHeadline,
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
                      '${user.fullName.isEmpty ? user.email : user.fullName} · ${membership.roleDisplay}',
                      style: const TextStyle(
                        fontSize: 12,
                        color: AppTheme.textSecondary,
                      ),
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
                          }
                        },
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: AppTheme.yellowSoft,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AppTheme.inkBlack, width: 1.5),
                ),
                child: Text(
                  widget.privacyBanner,
                  style: const TextStyle(
                    fontSize: 11.5,
                    fontWeight: FontWeight.w500,
                    color: AppTheme.inkBlack,
                  ),
                ),
              ),
              const SizedBox(height: 18),
              if (_loading) const LinearProgressIndicator(),
              if (_error != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Text(
                    _error!,
                    style: const TextStyle(fontSize: 11.5, color: AppTheme.textSecondary),
                  ),
                ),
              if (_overview != null && _overview!.metrics.isNotEmpty) ...[
                const Text(
                  'Live Institutional Metrics',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.inkBlack,
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 12,
                  runSpacing: 12,
                  children: _overview!.metrics.entries
                      .map(
                        (entry) => SizedBox(
                          width: 170,
                          child: TalentTraceInkCard(
                            shadowOffset: 3,
                            padding: const EdgeInsets.all(14),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  entry.key.replaceAll('_', ' '),
                                  style: const TextStyle(
                                    fontSize: 10.5,
                                    color: AppTheme.textSecondary,
                                  ),
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  entry.value.toString(),
                                  style: const TextStyle(
                                    fontSize: 15,
                                    fontWeight: FontWeight.w700,
                                    color: AppTheme.inkBlack,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      )
                      .toList(),
                ),
                const SizedBox(height: 20),
              ],
              if (_demoSnapshot != null && _demoSnapshot!.highlights.isNotEmpty) ...[
                Text(
                  _demoSnapshot!.highlightsTitle,
                  style: const TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.inkBlack,
                  ),
                ),
                const SizedBox(height: 10),
                ..._demoSnapshot!.highlights.map(
                  (item) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: TalentTraceInkCard(
                      shadowOffset: 3,
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  item.title,
                                  style: const TextStyle(
                                    fontSize: 12,
                                    fontWeight: FontWeight.w700,
                                    color: AppTheme.inkBlack,
                                  ),
                                ),
                              ),
                              const SizedBox(width: 8),
                              TalentTraceBrandBadge(label: item.badge),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(
                            item.subtitle,
                            style: const TextStyle(
                              fontSize: 11.5,
                              color: AppTheme.textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 20),
              ],
              const Text(
                'Granted Server Permission Codes',
                style: TextStyle(
                  fontSize: 13.5,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.inkBlack,
                ),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: membership.permissions
                    .map(
                      (code) => Chip(
                        backgroundColor: AppTheme.pureWhite,
                        side: const BorderSide(color: AppTheme.border),
                        label: Text(
                          code,
                          style: const TextStyle(fontSize: 10.5, color: AppTheme.inkBlack),
                        ),
                      ),
                    )
                    .toList(),
              ),
              if (_overview != null && _overview!.moduleStatuses.isNotEmpty) ...[
                const SizedBox(height: 20),
                const Text(
                  'Downstream Capability Status',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.inkBlack,
                  ),
                ),
                const SizedBox(height: 10),
                ..._overview!.moduleStatuses.map(
                  (mod) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: TalentTraceInkCard(
                      shadowOffset: 2,
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Text(
                              mod.label,
                              style: const TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w600,
                                color: AppTheme.inkBlack,
                              ),
                            ),
                          ),
                          TalentTraceBrandBadge(label: mod.status),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
