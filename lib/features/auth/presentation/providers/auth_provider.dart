import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/network/dio_provider.dart';

class AuthSession {
  const AuthSession({required this.accessToken});

  final String accessToken;
}

class AuthNotifier extends Notifier<AuthSession?> {
  @override
  AuthSession? build() => null;

  Future<void> login({required String email, required String password}) async {
    final response = await ref
        .read(dioProvider)
        .post<Map<String, dynamic>>(
          'auth/login',
          data: {'email': email.trim(), 'password': password},
        );
    state = AuthSession(accessToken: _accessTokenFrom(response.data));
  }

  Future<void> register({
    required String fullName,
    required String email,
    required String password,
  }) async {
    final response = await ref
        .read(dioProvider)
        .post<Map<String, dynamic>>(
          'auth/register',
          data: {
            'full_name': fullName.trim(),
            'email': email.trim(),
            'password': password,
          },
        );
    state = AuthSession(accessToken: _accessTokenFrom(response.data));
  }

  void logout() => state = null;

  String _accessTokenFrom(Map<String, dynamic>? data) {
    final token = data?['access_token'];
    if (token is! String || token.isEmpty) {
      throw const FormatException('The API did not return an access token.');
    }
    return token;
  }
}

final authProvider = NotifierProvider<AuthNotifier, AuthSession?>(
  AuthNotifier.new,
);

String apiErrorMessage(Object error) {
  if (error is DioException) {
    final detail = error.response?.data;
    if (detail is Map<String, dynamic> && detail['detail'] is String) {
      return detail['detail'] as String;
    }
    return error.response == null
        ? 'Could not connect to JobFinder AI. Check the API URL and try again.'
        : 'Request failed (${error.response?.statusCode ?? 'unknown'}). Please try again.';
  }
  if (error is FormatException) return error.message;
  return 'Something went wrong. Please try again.';
}
