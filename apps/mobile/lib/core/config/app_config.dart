class AppConfig {
  const AppConfig._();

  static const String appName = 'TalentTrace';
  static const String tagline =
      'From Claimed Skills to Demonstrated Capabilities.';

  static const String coreApiUrl = String.fromEnvironment(
    'CORE_API_URL',
    defaultValue: 'http://10.0.2.2:8000/api/v1',
  );

  static const String agentApiUrl = String.fromEnvironment(
    'AGENT_API_URL',
    defaultValue: 'http://10.0.2.2:8001/api/v1',
  );
}
