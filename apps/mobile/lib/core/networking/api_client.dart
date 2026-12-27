import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../models/auth_models.dart';
import '../../models/badge_models.dart';
import '../config/app_config.dart';

class SessionExpiredException implements Exception {
  SessionExpiredException([this.message = 'Your session expired. Sign in again.']);
  final String message;
  @override
  String toString() => message;
}

class PermissionDeniedException implements Exception {
  PermissionDeniedException([
    this.message = 'Access denied by server RBAC policy.',
  ]);
  final String message;
  @override
  String toString() => message;
}

class SessionCookieJar {
  String? sessionId;
  String? csrfToken;
  void Function()? onUnauthorized;

  void clear() {
    sessionId = null;
    csrfToken = null;
  }

  void absorbSetCookies(List<String>? setCookies) {
    if (setCookies == null) return;
    for (final raw in setCookies) {
      final pair = raw.split(';').first.trim();
      final idx = pair.indexOf('=');
      if (idx <= 0) continue;
      final name = pair.substring(0, idx).trim();
      final value = pair.substring(idx + 1).trim();
      if (name == 'sessionid' && value.isNotEmpty) {
        sessionId = value;
      } else if (name == 'csrftoken' && value.isNotEmpty) {
        csrfToken = value;
      }
    }
  }

  String? buildCookieHeader() {
    final parts = <String>[];
    if (sessionId != null && sessionId!.isNotEmpty) {
      parts.add('sessionid=$sessionId');
    }
    if (csrfToken != null && csrfToken!.isNotEmpty) {
      parts.add('csrftoken=$csrfToken');
    }
    return parts.isEmpty ? null : parts.join('; ');
  }
}

final sessionJarProvider = Provider<SessionCookieJar>((ref) {
  return SessionCookieJar();
});

final coreDioProvider = Provider<Dio>((ref) {
  final jar = ref.watch(sessionJarProvider);
  final dio = Dio(
    BaseOptions(
      baseUrl: AppConfig.coreApiUrl,
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 15),
      headers: const {'Content-Type': 'application/json'},
    ),
  );
  if (kIsWeb) {
    (dio.httpClientAdapter as dynamic).withCredentials = true;
  }

  dio.interceptors.add(
    InterceptorsWrapper(
      onRequest: (options, handler) {
        final cookieHeader = jar.buildCookieHeader();
        if (cookieHeader != null) {
          options.headers['Cookie'] = cookieHeader;
        }
        final method = options.method.toUpperCase();
        if (method != 'GET' && method != 'HEAD' && method != 'OPTIONS') {
          if (jar.csrfToken != null && jar.csrfToken!.isNotEmpty) {
            options.headers['X-CSRFToken'] = jar.csrfToken;
          }
        }
        handler.next(options);
      },
      onResponse: (response, handler) {
        jar.absorbSetCookies(response.headers['set-cookie']);
        handler.next(response);
      },
      onError: (err, handler) {
        jar.absorbSetCookies(err.response?.headers['set-cookie']);
        final status = err.response?.statusCode;
        if (status == 401) {
          jar.clear();
          jar.onUnauthorized?.call();
          handler.reject(
            DioException(
              requestOptions: err.requestOptions,
              response: err.response,
              error: SessionExpiredException(),
              type: err.type,
            ),
          );
          return;
        }
        if (status == 403) {
          final detail = (err.response?.data is Map)
              ? (err.response!.data['detail'] ?? '').toString()
              : '';
          handler.reject(
            DioException(
              requestOptions: err.requestOptions,
              response: err.response,
              error: PermissionDeniedException(
                detail.isEmpty ? 'Access denied by server RBAC policy.' : detail,
              ),
              type: err.type,
            ),
          );
          return;
        }
        handler.next(err);
      },
    ),
  );

  return dio;
});

final agentDioProvider = Provider<Dio>((ref) {
  return Dio(
    BaseOptions(
      baseUrl: AppConfig.agentApiUrl,
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 30),
      headers: const {'Content-Type': 'application/json'},
    ),
  );
});

class MobileApiRepository {
  MobileApiRepository(this._dio, this._jar);

  final Dio _dio;
  final SessionCookieJar _jar;

  Future<void> ensureCsrf() async {
    if (_jar.csrfToken != null && _jar.csrfToken!.isNotEmpty) return;
    await _dio.get<dynamic>('/accounts/csrf/');
  }

  Future<UserProfile> login(String email, String password) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/accounts/login/',
      data: {'email': email.trim(), 'password': password},
    );
    return UserProfile.fromJson(res.data ?? const {});
  }

  Future<UserProfile> me() async {
    final res = await _dio.get<Map<String, dynamic>>('/accounts/me/');
    return UserProfile.fromJson(res.data ?? const {});
  }

  Future<void> logout() async {
    try {
      await ensureCsrf();
      await _dio.post<dynamic>('/accounts/logout/');
    } finally {
      _jar.clear();
    }
  }

  Future<DashboardOverview> fetchDashboard(String institutionId) async {
    final res = await _dio.get<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/dashboard/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return DashboardOverview.fromJson(res.data ?? const {});
  }

  Future<MobileStudentProfile?> fetchMyStudentProfile(String institutionId) async {
    final res = await _dio.get<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/students/me/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return res.data == null ? null : MobileStudentProfile.fromJson(res.data!);
  }

  Future<MobileStudentProfile> updateRecruiterConsent(
    String institutionId,
    bool visible,
  ) async {
    await ensureCsrf();
    final res = await _dio.patch<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/students/me/',
      data: {'is_recruiter_visible': visible},
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileStudentProfile.fromJson(res.data ?? const {});
  }

  Future<List<MobileEvidenceItem>> fetchEvidence(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/evidence/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileEvidenceItem.fromJson)
        .toList();
  }

  Future<void> submitEvidence(
    String institutionId, {
    required String kind,
    required String title,
    required String sourceUrl,
    required String summary,
    required List<String> claimedSkills,
  }) async {
    await ensureCsrf();
    await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/evidence/',
      data: {
        'kind': kind,
        'title': title,
        'source_url': sourceUrl,
        'summary': summary,
        'claimed_skills': claimedSkills,
      },
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
  }

  Future<List<MobileCompetencyItem>> fetchCompetencies(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/competencies/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileCompetencyItem.fromJson)
        .toList();
  }

  Future<List<MobileDriveItem>> fetchDrives(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/placements/drives/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileDriveItem.fromJson)
        .toList();
  }

  Future<List<MobileApplicationItem>> fetchApplications(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/placements/applications/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileApplicationItem.fromJson)
        .toList();
  }

  Future<void> applyToDrive(String institutionId, String driveId) async {
    await ensureCsrf();
    await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/placements/drives/$driveId/apply/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
  }

  Future<List<MobileAssignmentItem>> fetchAssignments(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/assessments/assignments/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileAssignmentItem.fromJson)
        .toList();
  }

  Future<MobileAttemptItem> startAssignment(String institutionId, String assignmentId) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/assessments/assignments/$assignmentId/start/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileAttemptItem.fromJson(res.data ?? const {});
  }

  Future<List<MobileAttemptItem>> fetchAttempts(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/assessments/attempts/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileAttemptItem.fromJson)
        .toList();
  }

  Future<MobileAttemptItem> submitAttempt(
    String institutionId,
    String attemptId, {
    required String submittedCode,
    required Map<String, dynamic> submittedAnswers,
    required String submissionNotes,
  }) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/assessments/attempts/$attemptId/submit/',
      data: {
        'submitted_code': submittedCode,
        'submitted_answers': submittedAnswers,
        'submission_notes': submissionNotes,
      },
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileAttemptItem.fromJson(res.data ?? const {});
  }

  Future<MobileAttemptItem> submitCodeDefense(
    String institutionId,
    String attemptId,
    List<Map<String, String>> answers,
  ) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/assessments/attempts/$attemptId/defense/',
      data: {'answers': answers},
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileAttemptItem.fromJson(res.data ?? const {});
  }

  Future<MobileCompetencyItem> claimCompetency(
    String institutionId, {
    required String skillName,
    String category = 'Engineering',
    String claimedLevel = 'intermediate',
  }) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/competencies/',
      data: {
        'skill_name': skillName,
        'category': category,
        'claimed_level': claimedLevel,
      },
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileCompetencyItem.fromJson(res.data ?? const {});
  }

  Future<MobileCompetencyItem> appealCompetency(
    String institutionId,
    String competencyId,
    String appealNotes,
  ) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/competencies/$competencyId/appeal/',
      data: {'appeal_notes': appealNotes},
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileCompetencyItem.fromJson(res.data ?? const {});
  }

  Future<List<MobileInterviewItem>> fetchInterviews(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/placements/interviews/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileInterviewItem.fromJson)
        .toList();
  }

  Future<List<MobileOfferItem>> fetchOffers(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/placements/offers/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileOfferItem.fromJson)
        .toList();
  }

  Future<MobileOfferItem> actionOffer(
    String institutionId,
    String offerId,
    String action,
  ) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/placements/offers/$offerId/action/',
      data: {'action': action},
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileOfferItem.fromJson(res.data ?? const {});
  }

  Future<List<MobileNotificationItem>> fetchNotifications(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/notifications/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(MobileNotificationItem.fromJson)
        .toList();
  }

  Future<MobileNotificationItem> markNotificationRead(
    String institutionId,
    String notificationId,
  ) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/notifications/$notificationId/read/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileNotificationItem.fromJson(res.data ?? const {});
  }

  Future<MobileGitHubStatus> fetchGitHubStatus(String institutionId) async {
    final res = await _dio.get<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/integrations/github/status/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileGitHubStatus.fromJson(res.data ?? const {});
  }

  Future<MobileBadgeCollection> fetchBadgeCollection(
    String institutionId, {
    String scope = 'core',
    String? studentId,
  }) async {
    final params = <String, dynamic>{'scope': scope};
    if (studentId != null && studentId.isNotEmpty) {
      params['student_id'] = studentId;
    }
    final res = await _dio.get<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/badges/',
      queryParameters: params,
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return MobileBadgeCollection.fromJson(res.data ?? const {});
  }

  Future<List<Map<String, dynamic>>> fetchStudents(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/students/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const []).whereType<Map<String, dynamic>>().toList();
  }

  Future<List<Map<String, dynamic>>> fetchEvidenceList(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/evidence/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const []).whereType<Map<String, dynamic>>().toList();
  }

  Future<void> verifyEvidence(
    String institutionId,
    String evidenceId, {
    required String verificationStatus,
    String notes = '',
  }) async {
    await ensureCsrf();
    await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/evidence/$evidenceId/verify/',
      data: {'verification_status': verificationStatus, 'notes': notes},
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
  }

  Future<void> verifyCompetency(
    String institutionId,
    String competencyId, {
    required String verificationState,
    String verifiedLevel = 'intermediate',
    String notes = '',
  }) async {
    await ensureCsrf();
    await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/competencies/$competencyId/review/',
      data: {
        'verification_state': verificationState,
        'verified_level': verifiedLevel,
        'rationale': notes,
      },
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
  }

  Future<void> decideApplication(
    String institutionId,
    String applicationId, {
    required String humanDecision,
    String notes = '',
  }) async {
    await ensureCsrf();
    final reason = notes.trim().length >= 3 ? notes.trim() : 'Officer decision recorded';
    await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/placements/applications/$applicationId/decision/',
      data: {'human_decision': humanDecision, 'decision_reason': reason},
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
  }

  Future<List<Map<String, dynamic>>> fetchMemberships(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/memberships/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const []).whereType<Map<String, dynamic>>().toList();
  }

  Future<List<Map<String, dynamic>>> fetchAuditLogs(String institutionId) async {
    final res = await _dio.get<List<dynamic>>(
      '/tenants/institutions/$institutionId/audit/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return (res.data ?? const []).whereType<Map<String, dynamic>>().toList();
  }

  Future<Map<String, dynamic>> fetchBillingOverview(String institutionId) async {
    final res = await _dio.get<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/billing/',
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return res.data ?? const {};
  }

  Future<Map<String, dynamic>> pollTenantEvents(String institutionId) async {
    final res = await _dio.get<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/events/stream/',
      queryParameters: const {'mode': 'poll'},
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return res.data ?? const {};
  }

  Future<Map<String, dynamic>> registerPushToken(
    String institutionId, {
    required String platform,
    required String deviceToken,
    String deviceLabel = 'TalentTrace Mobile',
  }) async {
    await ensureCsrf();
    final res = await _dio.post<Map<String, dynamic>>(
      '/tenants/institutions/$institutionId/notifications/devices/',
      data: {
        'platform': platform,
        'device_token': deviceToken,
        'device_label': deviceLabel,
      },
      options: Options(headers: {'X-Institution-Id': institutionId}),
    );
    return res.data ?? const {};
  }
}

final mobileApiRepositoryProvider = Provider<MobileApiRepository>((ref) {
  return MobileApiRepository(
    ref.watch(coreDioProvider),
    ref.watch(sessionJarProvider),
  );
});
