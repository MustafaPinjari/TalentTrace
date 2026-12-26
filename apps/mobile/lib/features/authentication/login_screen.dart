import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/config/app_config.dart';
import '../../core/demo/demo_data.dart';
import '../../core/theme/app_theme.dart';
import '../../shared/brand_widgets.dart';
import 'auth_provider.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _obscurePassword = true;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);
    final isLoading = authState.status == AuthStatus.authenticating;

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            TalentTraceMark(size: 32),
            SizedBox(width: 10),
            Text(AppConfig.appName),
          ],
        ),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            const Center(child: TalentTraceFullLogo(height: 54)),
            const SizedBox(height: 14),
            TalentTraceInkCard(
              backgroundColor: AppTheme.lavenderSoft,
              child: const Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  TalentTraceBrandBadge(
                    label: 'Verified Competency Workspace',
                    backgroundColor: AppTheme.sunshineYellow,
                    textColor: AppTheme.inkBlack,
                    borderColor: AppTheme.inkBlack,
                  ),
                  SizedBox(height: 12),
                  Text(
                    AppConfig.tagline,
                    style: TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.w700,
                      height: 1.2,
                      color: AppTheme.inkBlack,
                    ),
                  ),
                  SizedBox(height: 8),
                  Text(
                    'Sign in with your verified institutional account to access role-scoped competencies, evidence tracking, and campus placements.',
                    style: TextStyle(fontSize: 15, color: AppTheme.textSecondary),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),
            TalentTraceInkCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (authState.errorMessage != null)
                    Container(
                      margin: const EdgeInsets.only(bottom: 16),
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: AppTheme.dangerBg,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: AppTheme.dangerText, width: 1.5),
                      ),
                      child: Text(
                        authState.errorMessage!,
                        style: const TextStyle(
                          color: AppTheme.dangerText,
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  TextField(
                    controller: _emailController,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(
                      labelText: 'Institutional Email',
                      hintText: 'you@institution.edu',
                    ),
                  ),
                  const SizedBox(height: 16),
                  TextField(
                    controller: _passwordController,
                    obscureText: _obscurePassword,
                    decoration: InputDecoration(
                      labelText: 'Password',
                      hintText: 'Enter institutional password',
                      suffixIcon: IconButton(
                        tooltip: _obscurePassword ? 'Show password' : 'Hide password',
                        icon: Icon(
                          _obscurePassword ? Icons.visibility : Icons.visibility_off,
                        ),
                        onPressed: () => setState(() => _obscurePassword = !_obscurePassword),
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),
                  SizedBox(
                    height: 52,
                    child: FilledButton(
                      onPressed: isLoading
                          ? null
                          : () {
                              ref
                                  .read(authControllerProvider.notifier)
                                  .login(_emailController.text, _passwordController.text);
                            },
                      child: Text(isLoading ? 'Signing in...' : 'Sign In'),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            TalentTraceInkCard(
              backgroundColor: AppTheme.yellowSoft,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const TalentTraceBrandBadge(
                    label: 'INSTANT DEMO PREVIEW · SAMPLE DATA',
                    backgroundColor: AppTheme.pureWhite,
                    textColor: AppTheme.inkBlack,
                    borderColor: AppTheme.inkBlack,
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    'Explore any role workspace immediately with synthetic sample data—no password required.',
                    style: TextStyle(fontSize: 14, color: AppTheme.textSecondary),
                  ),
                  const SizedBox(height: 14),
                  Wrap(
                    spacing: 10,
                    runSpacing: 10,
                    children: [
                      for (final demoRole in const [
                        ('Demo Student', 'student'),
                        ('Demo T&P Officer', 'tp_officer'),
                        ('Demo Recruiter', 'recruiter'),
                        ('Demo Admin', 'university_admin'),
                      ])
                        FilledButton.tonal(
                          style: FilledButton.styleFrom(
                            backgroundColor: AppTheme.pureWhite,
                            foregroundColor: AppTheme.inkBlack,
                            side: const BorderSide(
                              color: AppTheme.inkBlack,
                              width: 1.5,
                            ),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(14),
                            ),
                          ),
                          onPressed: isLoading
                              ? null
                              : () {
                                  final user =
                                      MobileDemoData.userForRole(demoRole.$2);
                                  ref
                                      .read(authControllerProvider.notifier)
                                      .enterDemoRole(user);
                                },
                          child: Text(
                            demoRole.$1,
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                        ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),
            const Text(
              'Or prefill email for live Core API sign-in',
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w700,
                color: AppTheme.inkBlack,
              ),
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                for (final pair in const [
                  ('Student', 'student@quasar.edu'),
                  ('T&P Officer', 'officer@quasar.edu'),
                  ('Recruiter', 'recruiter@quasar.edu'),
                  ('University Admin', 'admin@quasar.edu'),
                ])
                  ActionChip(
                    backgroundColor: AppTheme.pureWhite,
                    side: const BorderSide(color: AppTheme.inkBlack, width: 1.25),
                    label: Text(
                      pair.$1,
                      style: const TextStyle(
                        fontWeight: FontWeight.w600,
                        color: AppTheme.inkBlack,
                      ),
                    ),
                    onPressed: isLoading
                        ? null
                        : () {
                            _emailController.text = pair.$2;
                          },
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
