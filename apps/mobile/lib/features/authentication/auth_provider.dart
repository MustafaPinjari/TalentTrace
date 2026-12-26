import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../models/auth_models.dart';
import '../../core/networking/api_client.dart';

enum AuthStatus { unauthenticated, authenticating, authenticated }

class AuthState {
  const AuthState({
    required this.status,
    this.user,
    this.activeMembership,
    this.errorMessage,
    this.isDemoMode = false,
  });

  const AuthState.unauthenticated([String? message])
      : status = AuthStatus.unauthenticated,
        user = null,
        activeMembership = null,
        errorMessage = message,
        isDemoMode = false;

  final AuthStatus status;
  final UserProfile? user;
  final MembershipSummary? activeMembership;
  final String? errorMessage;
  final bool isDemoMode;
}

class AuthController extends Notifier<AuthState> {
  @override
  AuthState build() {
    final jar = ref.watch(sessionJarProvider);
    jar.onUnauthorized = handleSessionExpired;
    return const AuthState.unauthenticated();
  }

  MobileApiRepository get _repo => ref.read(mobileApiRepositoryProvider);

  Future<void> login(String email, String password) async {
    state = const AuthState(status: AuthStatus.authenticating);
    try {
      final profile = await _repo.login(email, password);
      final verified = await _repo.me().catchError((_) => profile);
      final initial = verified.memberships.isNotEmpty ? verified.memberships.first : null;
      state = AuthState(
        status: AuthStatus.authenticated,
        user: verified,
        activeMembership: initial,
      );
    } on DioException catch (err) {
      String msg = 'Unable to sign in. Check credentials and Core API connectivity.';
      if (err.error is PermissionDeniedException) {
        msg = (err.error as PermissionDeniedException).message;
      } else if (err.response?.data is Map) {
        final detail = (err.response!.data['detail'] ?? '').toString();
        if (detail.isNotEmpty) msg = detail;
      }
      state = AuthState.unauthenticated(msg);
    } catch (_) {
      state = const AuthState.unauthenticated('Unexpected sign-in error.');
    }
  }

  void setAuthenticatedForSession(UserProfile profile, {String? institutionId}) {
    final selected = profile.memberships.firstWhere(
      (m) => m.institutionId == institutionId,
      orElse: () => profile.memberships.isNotEmpty
          ? profile.memberships.first
          : const MembershipSummary(
              id: '',
              institutionId: '',
              institutionName: '',
              institutionCode: '',
              role: '',
              status: '',
              isActive: false,
              permissions: [],
            ),
    );
    state = AuthState(
      status: AuthStatus.authenticated,
      user: profile,
      activeMembership: selected.institutionId.isEmpty ? null : selected,
    );
  }

  void selectInstitution(String institutionId) {
    final currentUser = state.user;
    if (currentUser == null) return;
    for (final membership in currentUser.memberships) {
      if (membership.institutionId == institutionId) {
        state = AuthState(
          status: AuthStatus.authenticated,
          user: currentUser,
          activeMembership: membership,
          isDemoMode: state.isDemoMode,
        );
        return;
      }
    }
  }

  void enterDemoRole(UserProfile demoUser) {
    final initial =
        demoUser.memberships.isNotEmpty ? demoUser.memberships.first : null;
    state = AuthState(
      status: AuthStatus.authenticated,
      user: demoUser,
      activeMembership: initial,
      isDemoMode: true,
    );
  }

  void handleSessionExpired() {
    state = const AuthState.unauthenticated(
      'Session expired (401). Please sign in again.',
    );
  }

  Future<void> logout() async {
    if (!state.isDemoMode) {
      try {
        await _repo.logout();
      } catch (_) {
        // Clear local state regardless of transient network failure.
      }
    }
    state = const AuthState.unauthenticated();
  }
}

final authControllerProvider = NotifierProvider<AuthController, AuthState>(
  AuthController.new,
);
