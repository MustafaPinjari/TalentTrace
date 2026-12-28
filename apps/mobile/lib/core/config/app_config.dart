import 'package:flutter/foundation.dart';

enum AppEnvironment { development, staging, production }

class AppConfig {
  const AppConfig._();

  static const String appName = 'TalentTrace';
  static const String tagline =
      'From Claimed Skills to Demonstrated Capabilities.';

  static const String rawEnv = String.fromEnvironment(
    'APP_ENV',
    defaultValue: kReleaseMode ? 'production' : 'development',
  );

  static AppEnvironment get environment {
    switch (rawEnv.toLowerCase()) {
      case 'staging':
        return AppEnvironment.staging;
      case 'production':
        return AppEnvironment.production;
      default:
        return AppEnvironment.development;
    }
  }

  static const String _configuredCoreUrl = String.fromEnvironment('CORE_API_URL');
  static const String _configuredAgentUrl = String.fromEnvironment('AGENT_API_URL');

  static bool get isReleaseEndpointConfigured =>
      _configuredCoreUrl.isNotEmpty || environment == AppEnvironment.development;

  static const bool _disableDemoLogin = bool.fromEnvironment('DISABLE_DEMO_LOGIN');

  static bool get isDemoEnabled =>
      environment != AppEnvironment.production && !_disableDemoLogin;

  static String get environmentLabel => environment.name.toUpperCase();

  static String get coreApiUrl {
    if (_configuredCoreUrl.isNotEmpty) return _configuredCoreUrl;
    switch (environment) {
      case AppEnvironment.production:
        return 'https://api.talenttrace.example.edu/api/v1';
      case AppEnvironment.staging:
        return 'https://staging-api.talenttrace.example.edu/api/v1';
      case AppEnvironment.development:
        if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
          return 'http://10.0.2.2:8000/api/v1';
        }
        return 'http://127.0.0.1:8000/api/v1';
    }
  }

  static String get agentApiUrl {
    if (_configuredAgentUrl.isNotEmpty) return _configuredAgentUrl;
    switch (environment) {
      case AppEnvironment.production:
        return 'https://agent.talenttrace.example.edu/api/v1';
      case AppEnvironment.staging:
        return 'https://staging-agent.talenttrace.example.edu/api/v1';
      case AppEnvironment.development:
        if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
          return 'http://10.0.2.2:8001/api/v1';
        }
        return 'http://127.0.0.1:8001/api/v1';
    }
  }
}
