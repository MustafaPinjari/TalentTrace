# Phase 12 — Mobile Distribution & Campus Pilot Onboarding

## 1. Android Release Configuration

- Application ID: `com.talenttrace.mobile` ([build.gradle.kts](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/mobile/android/app/build.gradle.kts))
- Adaptive icon (`mipmap-anydpi-v26/ic_launcher.xml`, `#F7F7F5` background, centered `ic_launcher_foreground.png`), legacy `mipmap-*` icons (`48px`–`192px`), launch screen `launch_logo.png`, `talenttrace://verify` deep link ([AndroidManifest.xml](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/mobile/android/app/src/main/AndroidManifest.xml)), and `POST_NOTIFICATIONS` / network security config.
- Signing reads optional `apps/mobile/android/key.properties` or `ANDROID_KEYSTORE_*` environment variables when provided, falling back to debug signing locally with zero committed secrets.
- Release artifacts generated: `TalentTrace.apk` and `TalentTrace.aab` (Android App Bundle).

## 2. iOS Release Preparation

- Bundle identifier updated from template ID to `com.talenttrace.mobile` in [project.pbxproj](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/mobile/ios/Runner.xcodeproj/project.pbxproj) and display name `TalentTrace` in [Info.plist](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/mobile/ios/Runner/Info.plist).
- Generated all 15 opaque iOS `AppIcon.appiconset` PNG assets (`20px`–`1024px`) and added push/associated-domain entitlements ([Runner.entitlements](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/mobile/ios/Runner/Runner.entitlements)).
- **External Blocker:** Signed `.ipa` archive build requires macOS + Xcode + Apple Developer certificates.

## 3. Environment-Aware Mobile API Config

- Updated [app_config.dart](file:///C:/Users/mustafa/Desktop/TalentTrace/apps/mobile/lib/core/config/app_config.dart) to support `APP_ENV` (`development`, `staging`, `production`) plus explicit `--dart-define=CORE_API_URL=...` and `--dart-define=AGENT_API_URL=...`, isolating localhost/`10.0.2.2` strictly to development mode.

## 4. Campus Pilot Onboarding & Operating Lifecycle

- [onboard_campus.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/management/commands/onboard_campus.py) provisions an institution, University Admin, T&P Officer, billing subscription, 113-badge catalog, and optional `--pilot-demo-cohort` (departments, taxonomy, practical question bank, recruiter, placement drive, and pilot student).
- Automated 14-stage end-to-end PG16 test ([test_phase9_to_12.py](file:///C:/Users/mustafa/Desktop/TalentTrace/services/core-api/tenants/test_phase9_to_12.py)) proves the complete flow from onboarding through placement offer acceptance.
- Operational runbooks: [CAMPUS_PILOT_RUNBOOK.md](file:///C:/Users/mustafa/Desktop/TalentTrace/docs/deployment/CAMPUS_PILOT_RUNBOOK.md), [BACKUP_AND_DR.md](file:///C:/Users/mustafa/Desktop/TalentTrace/docs/deployment/BACKUP_AND_DR.md), and [MOBILE_RELEASE.md](file:///C:/Users/mustafa/Desktop/TalentTrace/docs/deployment/MOBILE_RELEASE.md).
