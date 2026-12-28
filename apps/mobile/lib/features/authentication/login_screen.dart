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
  String _selectedRole = 'student';

  static const _roles = [
    (label: 'Student', role: 'student', email: 'student@quasar.edu'),
    (label: 'T&P Officer', role: 'tp_officer', email: 'officer@quasar.edu'),
    (label: 'Recruiter', role: 'recruiter', email: 'recruiter@quasar.edu'),
    (label: 'University Admin', role: 'university_admin', email: 'admin@quasar.edu'),
  ];

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  String get _selectedRoleLabel {
    for (final r in _roles) {
      if (r.role == _selectedRole) return r.label;
    }
    return 'Student';
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);
    final isLoading = authState.status == AuthStatus.authenticating;

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            TalentTraceMark(size: 28),
            SizedBox(width: 8),
            Text(AppConfig.appName),
          ],
        ),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const Center(child: TalentTraceFullLogo(height: 44)),
            const SizedBox(height: 12),
            TalentTraceInkCard(
              backgroundColor: AppTheme.lavenderSoft,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const TalentTraceBrandBadge(
                    label: 'Verified Competency Workspace',
                    backgroundColor: AppTheme.sunshineYellow,
                    textColor: AppTheme.inkBlack,
                    borderColor: AppTheme.inkBlack,
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    AppConfig.tagline,
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                      height: 1.2,
                      color: AppTheme.inkBlack,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    AppConfig.isDemoEnabled
                        ? 'Sign in with your institutional account or use Dummy Login to explore role-scoped workflows.'
                        : 'Sign in with your verified institutional email and password.',
                    style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
            TalentTraceInkCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (authState.errorMessage != null)
                    Container(
                      margin: const EdgeInsets.only(bottom: 12),
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppTheme.dangerBg,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: AppTheme.dangerText, width: 1.25),
                      ),
                      child: Text(
                        authState.errorMessage!,
                        style: const TextStyle(
                          color: AppTheme.dangerText,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: [
                      for (final r in _roles)
                        ChoiceChip(
                          selected: _selectedRole == r.role,
                          selectedColor: AppTheme.lavenderSoft,
                          backgroundColor: AppTheme.warmWhite,
                          side: BorderSide(
                            color: _selectedRole == r.role
                                ? AppTheme.inkBlack
                                : AppTheme.border,
                            width: 1.25,
                          ),
                          visualDensity: VisualDensity.compact,
                          label: Text(
                            r.label,
                            style: const TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.w600,
                              color: AppTheme.inkBlack,
                            ),
                          ),
                          onSelected: isLoading
                              ? null
                              : (_) {
                                  setState(() {
                                    _selectedRole = r.role;
                                    if (AppConfig.isDemoEnabled) {
                                      _emailController.text = r.email;
                                    }
                                  });
                                },
                        ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _emailController,
                    keyboardType: TextInputType.emailAddress,
                    style: const TextStyle(fontSize: 13.5),
                    decoration: const InputDecoration(
                      labelText: 'Institutional Email',
                      labelStyle: TextStyle(fontSize: 12.5),
                      hintText: 'you@institution.edu',
                    ),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _passwordController,
                    obscureText: _obscurePassword,
                    style: const TextStyle(fontSize: 13.5),
                    decoration: InputDecoration(
                      labelText: 'Password',
                      labelStyle: const TextStyle(fontSize: 12.5),
                      hintText: 'Enter institutional password',
                      suffixIcon: IconButton(
                        tooltip: _obscurePassword ? 'Show password' : 'Hide password',
                        icon: Icon(
                          _obscurePassword ? Icons.visibility : Icons.visibility_off,
                          size: 18,
                        ),
                        onPressed: () =>
                            setState(() => _obscurePassword = !_obscurePassword),
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),
                  SizedBox(
                    height: 44,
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
                  if (AppConfig.isDemoEnabled) ...[
                    const SizedBox(height: 10),
                    SizedBox(
                      height: 42,
                      child: OutlinedButton.icon(
                        key: const Key('dummy-login-button'),
                        style: OutlinedButton.styleFrom(
                          backgroundColor: AppTheme.lavenderSoft,
                          foregroundColor: AppTheme.inkBlack,
                        ),
                        onPressed: isLoading
                            ? null
                            : () {
                                final user = MobileDemoData.userForRole(_selectedRole);
                                ref
                                    .read(authControllerProvider.notifier)
                                    .enterDemoRole(user);
                              },
                        icon: const Icon(Icons.bolt_rounded, size: 17, color: AppTheme.coralOrange),
                        label: Text('Dummy Login · $_selectedRoleLabel'),
                      ),
                    ),
                  ],
                ],
              ),
            ),
            if (AppConfig.isDemoEnabled) ...[
              const SizedBox(height: 14),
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
                  const SizedBox(height: 8),
                  const Text(
                    'Jump straight into any workspace using synthetic sample records.',
                    style: TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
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
                            minimumSize: const Size(0, 38),
                            padding: const EdgeInsets.symmetric(
                              horizontal: 12,
                              vertical: 8,
                            ),
                            side: const BorderSide(
                              color: AppTheme.inkBlack,
                              width: 1.25,
                            ),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(10),
                            ),
                          ),
                          onPressed: isLoading
                              ? null
                              : () {
                                  final user = MobileDemoData.userForRole(demoRole.$2);
                                  ref
                                      .read(authControllerProvider.notifier)
                                      .enterDemoRole(user);
                                },
                          child: Text(
                            demoRole.$1,
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                    ],
                  ),
                ],
              ),
            ),
            ],
          ],
        ),
      ),
    );
  }
}
