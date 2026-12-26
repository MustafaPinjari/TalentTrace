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
            TalentTraceMark(size: 32),
            SizedBox(width: 10),
            Text(AppConfig.appName),
          ],
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: TextButton(
              onPressed: () => context.go(AppRoutes.login),
              child: const Text(
                'Sign In',
                style: TextStyle(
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
          padding: const EdgeInsets.all(20),
          children: [
            const Center(child: TalentTraceFullLogo(height: 62)),
            const SizedBox(height: 16),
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
                  const SizedBox(height: 14),
                  const Text(
                    AppConfig.tagline,
                    style: TextStyle(
                      fontSize: 26,
                      fontWeight: FontWeight.w700,
                      height: 1.15,
                      color: AppTheme.inkBlack,
                    ),
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    'Multi-tenant competency verification, T&P placement review, and consent-scoped recruiter discovery in one platform.',
                    style: TextStyle(
                      fontSize: 15,
                      height: 1.45,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                  const SizedBox(height: 18),
                  SizedBox(
                    width: double.infinity,
                    height: 52,
                    child: FilledButton.icon(
                      onPressed: () => context.go(AppRoutes.login),
                      icon: const Icon(Icons.login),
                      label: const Text('Enter Workspace & Sign In'),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            const Text(
              'Verified Placement Lifecycle',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
                color: AppTheme.inkBlack,
              ),
            ),
            const SizedBox(height: 12),
            ..._modules.map(
              (module) => Padding(
                padding: const EdgeInsets.only(bottom: 14),
                child: TalentTraceInkCard(
                  backgroundColor: module.bg,
                  shadowOffset: 3,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        module.title,
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.inkBlack,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        module.detail,
                        style: const TextStyle(
                          fontSize: 14,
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
