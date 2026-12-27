import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../core/config/app_config.dart';
import '../../core/constants/app_routes.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/brand_widgets.dart';

class InitialOverviewScreen extends StatelessWidget {
  const InitialOverviewScreen({super.key});

  static const List<({String title, String detail, Color bg})> _modules = [
    (
      title: 'Evidence Vault & SHA-256 Versioning',
      detail: 'Submit project repositories, certificates, and verified artifacts.',
      bg: AppTheme.pureWhite,
    ),
    (
      title: 'Skill-Gap & Competency Verification',
      detail: 'Inspect role benchmarks, officer verification states, and next steps.',
      bg: AppTheme.lavenderSoft,
    ),
    (
      title: 'Consent-First Campus Placements',
      detail: 'Control recruiter dossier visibility and track human-approved outcomes.',
      bg: AppTheme.yellowSoft,
    ),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            TalentTraceMark(size: 28),
            SizedBox(width: 8),
            Text(AppConfig.appName),
          ],
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 10),
            child: TextButton(
              onPressed: () => context.go(AppRoutes.login),
              child: const Text(
                'Sign In',
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.coralOrange,
                ),
              ),
            ),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const Center(child: TalentTraceFullLogo(height: 48)),
            const SizedBox(height: 12),
            TalentTraceInkCard(
              backgroundColor: AppTheme.lavenderSoft,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const TalentTraceBrandBadge(
                    label: 'CAMPUS PLACEMENT INTELLIGENCE',
                    backgroundColor: AppTheme.sunshineYellow,
                    textColor: AppTheme.inkBlack,
                    borderColor: AppTheme.inkBlack,
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    AppConfig.tagline,
                    style: TextStyle(
                      fontSize: 19,
                      fontWeight: FontWeight.w700,
                      height: 1.2,
                      color: AppTheme.inkBlack,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Multi-tenant competency verification, T&P placement review, and consent-scoped recruiter discovery in one platform.',
                    style: TextStyle(
                      fontSize: 12.5,
                      height: 1.4,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                  const SizedBox(height: 14),
                  SizedBox(
                    width: double.infinity,
                    height: 44,
                    child: FilledButton.icon(
                      onPressed: () => context.go(AppRoutes.login),
                      icon: const Icon(Icons.login, size: 17),
                      label: const Text('Enter Workspace & Sign In'),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 18),
            const Text(
              'Verified Placement Lifecycle',
              style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w700,
                color: AppTheme.inkBlack,
              ),
            ),
            const SizedBox(height: 10),
            ..._modules.map(
              (module) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: TalentTraceInkCard(
                  backgroundColor: module.bg,
                  shadowOffset: 2.5,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        module.title,
                        style: const TextStyle(
                          fontSize: 13.5,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.inkBlack,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        module.detail,
                        style: const TextStyle(
                          fontSize: 12,
                          color: AppTheme.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
