import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../app/initial_overview_screen.dart';
import '../../features/authentication/auth_provider.dart';
import '../../features/authentication/login_screen.dart';
import '../../features/profile/role_dashboards.dart';
import '../constants/app_routes.dart';

final appRouterProvider = Provider<GoRouter>((ref) {
  final authState = ref.watch(authControllerProvider);

  return GoRouter(
    initialLocation: AppRoutes.home,
    redirect: (context, state) {
      final isAuthed =
          authState.status == AuthStatus.authenticated &&
          authState.activeMembership != null;
      final onPublic =
          state.matchedLocation == AppRoutes.home ||
          state.matchedLocation == AppRoutes.login;

      if (!isAuthed) {
        return onPublic ? null : AppRoutes.home;
      }

      final targetRoute = AppRoutes.pathForRole(authState.activeMembership!.role);
      if (onPublic) {
        return targetRoute;
      }
      if (state.matchedLocation.startsWith('/dashboard/') &&
          state.matchedLocation != targetRoute) {
        return targetRoute;
      }
      return null;
    },
    routes: [
      GoRoute(
        path: AppRoutes.home,
        builder: (context, state) => const InitialOverviewScreen(),
      ),
      GoRoute(
        path: AppRoutes.login,
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: AppRoutes.studentDashboard,
        builder: (context, state) => const StudentDashboardScreen(),
      ),
      GoRoute(
        path: AppRoutes.tpoDashboard,
        builder: (context, state) => const TpoDashboardScreen(),
      ),
      GoRoute(
        path: AppRoutes.recruiterDashboard,
        builder: (context, state) => const RecruiterDashboardScreen(),
      ),
      GoRoute(
        path: AppRoutes.adminDashboard,
        builder: (context, state) => const AdminDashboardScreen(),
      ),
      GoRoute(
        path: AppRoutes.restricted,
        builder: (context, state) => const Scaffold(
          body: Center(child: Text('403 Access Restricted')),
        ),
      ),
    ],
  );
});
