# TalentTrace Mobile Release & Store Packaging Guide

## 1. Android Release Configuration

- Application ID: `com.talenttrace.mobile` (`apps/mobile/android/app/build.gradle.kts`)
- Cleartext HTTP restricted strictly to `localhost`, `127.0.0.1`, and `10.0.2.2` via `android:networkSecurityConfig="@xml/network_security_config"`; all production API traffic enforces HTTPS/TLS.
- `android:allowBackup="false"` prevents local session/preference backup leakage.
- Permissions requested: `INTERNET` and `POST_NOTIFICATIONS` (for FCM alerts registered via `/api/v1/tenants/institutions/<id>/notifications/devices/`).
- Deep link scheme configured in `AndroidManifest.xml` & `ios/Runner/Info.plist`: `talenttrace://verify/<verification_code>`.

### Keystore Generation & Signing (Operator Action)

Do NOT commit `upload-keystore.jks` or `key.properties` to Git. Generate an operator signing key locally:

```powershell
keytool -genkey -v -keystore "$env:USERPROFILE\talenttrace-upload-keystore.jks" -keyalg RSA -keysize 2048 -validity 10000 -alias upload
```

Then build signed release artifacts:

```powershell
cd apps\mobile
flutter build appbundle --release --dart-define=CORE_API_URL=https://api.talenttrace.example.com/api/v1 --dart-define=AGENT_API_URL=https://agent.talenttrace.example.com/api/v1
flutter build apk --release --dart-define=CORE_API_URL=https://api.talenttrace.example.com/api/v1 --dart-define=AGENT_API_URL=https://agent.talenttrace.example.com/api/v1
```

## 2. iOS Release Packaging (macOS Xcode Required)

- Bundle ID should match `com.talenttrace.mobile` in `ios/Runner.xcodeproj`.
- Provision Push Notifications capability (`aps-environment`) and upload the `.p8` APNs key to the Core API runtime environment (`APNS_AUTH_KEY_PATH`).
- Run `flutter build ipa --release` inside macOS CI / Xcode Cloud using Apple Distribution certificates.
