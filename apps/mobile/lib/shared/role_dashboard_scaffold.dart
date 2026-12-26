import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/networking/api_client.dart';
import '../core/theme/app_theme.dart';
import '../features/authentication/auth_provider.dart';
import '../models/auth_models.dart';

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
  bool _loading = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    Future.microtask(_loadDashboard);
  }

  Future<void> _loadDashboard() async {
    final active = ref.read(authControllerProvider).activeMembership;
    if (active == null) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data =
          await ref.read(mobileApiRepositoryProvider).fetchDashboard(active.institutionId);
      if (mounted) {
        setState(() {
          _overview = data;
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
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Text(
                  '403 · Role Route Mismatch',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.w700,
                    color: Colors.redAccent,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Active membership role "${membership.roleDisplay}" cannot access this screen.',
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: AppTheme.textSecondary),
                ),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: () =>
                      ref.read(authControllerProvider.notifier).logout(),
                  child: const Text('Sign Out'),
                ),
              ],
            ),
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: Text('${membership.roleDisplay} · ${membership.institutionCode}'),
        actions: [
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
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      widget.roleHeadline,
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 0.7,
                        color: AppTheme.accentOrange,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      membership.institutionName,
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      '${user.fullName.isEmpty ? user.email : user.fullName} · ${membership.roleDisplay}',
                      style: const TextStyle(
                        fontSize: 13,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                    if (user.memberships.length > 1) ...[
                      const SizedBox(height: 12),
                      DropdownButtonFormField<String>(
                        initialValue: membership.institutionId,
                        decoration: const InputDecoration(
                          labelText: 'Switch Verified Institution',
                          border: OutlineInputBorder(),
                          isDense: true,
                        ),
                        items: user.memberships
                            .map(
                              (m) => DropdownMenuItem<String>(
                                value: m.institutionId,
                                child: Text('${m.institutionName} (${m.roleDisplay})'),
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
            ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppTheme.accentOrange.withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(
                  color: AppTheme.accentOrange.withValues(alpha: 0.35),
                ),
              ),
              child: Text(
                widget.privacyBanner,
                style: const TextStyle(fontSize: 12, color: AppTheme.textPrimary),
              ),
            ),
            const SizedBox(height: 16),
            if (_loading) const LinearProgressIndicator(),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Text(
                  _error!,
                  style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                ),
              ),
            if (_overview != null && _overview!.metrics.isNotEmpty) ...[
              const Text(
                'Live Institutional Metrics',
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: _overview!.metrics.entries
                    .map(
                      (entry) => SizedBox(
                        width: 165,
                        child: Card(
                          child: Padding(
                            padding: const EdgeInsets.all(12),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  entry.key.replaceAll('_', ' '),
                                  style: const TextStyle(
                                    fontSize: 11,
                                    color: AppTheme.textSecondary,
                                  ),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  entry.value.toString(),
                                  style: const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w700,
                                    color: AppTheme.textPrimary,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    )
                    .toList(),
              ),
              const SizedBox(height: 16),
            ],
            const Text(
              'Granted Server Permission Codes',
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: membership.permissions
                  .map(
                    (code) => Chip(
                      label: Text(
                        code,
                        style: const TextStyle(fontSize: 11),
                      ),
                    ),
                  )
                  .toList(),
            ),
            if (_overview != null && _overview!.moduleStatuses.isNotEmpty) ...[
              const SizedBox(height: 16),
              const Text(
                'Downstream Capability Status',
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 8),
              ..._overview!.moduleStatuses.map(
                (mod) => Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    dense: true,
                    title: Text(mod.label, style: const TextStyle(fontSize: 13)),
                    trailing: Text(
                      mod.status,
                      style: const TextStyle(
                        fontSize: 11,
                        color: AppTheme.accentOrange,
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
