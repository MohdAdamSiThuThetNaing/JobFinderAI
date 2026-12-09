import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_facebook_auth/flutter_facebook_auth.dart';
import 'package:google_sign_in/google_sign_in.dart';

import '../../../../core/network/dio_provider.dart';

const _googleIosClientId = String.fromEnvironment('GOOGLE_IOS_CLIENT_ID');
const _googleServerClientId = String.fromEnvironment('GOOGLE_SERVER_CLIENT_ID');

class AuthSession {
  const AuthSession({required this.accessToken});

  final String accessToken;
}

class AuthNotifier extends Notifier<AuthSession?> {
  Future<void>? _googleInitialization;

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

  Future<void> loginWithGoogle() async {
    _googleInitialization ??= GoogleSignIn.instance.initialize(
      clientId: _googleIosClientId.isEmpty ? null : _googleIosClientId,
      serverClientId: _googleServerClientId.isEmpty
          ? null
          : _googleServerClientId,
    );
    await _googleInitialization;

    late final GoogleSignInAccount account;
    try {
      account = await GoogleSignIn.instance.authenticate();
    } on GoogleSignInException catch (error) {
      if (error.code == GoogleSignInExceptionCode.canceled) {
        throw const SocialLoginCancelled();
      }
      throw SocialLoginException(
        error.description ?? 'Google sign-in could not be completed.',
      );
    }

    final idToken = account.authentication.idToken;
    if (idToken == null || idToken.isEmpty) {
      throw const SocialLoginException(
        'Google did not return an ID token. Check your OAuth client setup.',
      );
    }
    await _loginWithSocial(provider: 'google', credential: idToken);
  }

  Future<void> loginWithFacebook() async {
    final result = await FacebookAuth.instance.login(
      permissions: const ['email', 'public_profile'],
      loginTracking: LoginTracking.limited,
    );
    if (result.status == LoginStatus.cancelled) {
      throw const SocialLoginCancelled();
    }
    final accessToken = result.accessToken;
    if (result.status != LoginStatus.success || accessToken == null) {
      throw SocialLoginException(
        result.message ?? 'Facebook sign-in could not be completed.',
      );
    }

    await _loginWithSocial(
      provider: 'facebook',
      credential: accessToken.tokenString,
      nonce: accessToken is LimitedToken ? accessToken.nonce : null,
    );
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

  Future<void> _loginWithSocial({
    required String provider,
    required String credential,
    String? nonce,
  }) async {
    final response = await ref
        .read(dioProvider)
        .post<Map<String, dynamic>>(
          'auth/social',
          data: {
            'provider': provider,
            'credential': credential,
            'nonce': nonce,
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

class SocialLoginCancelled implements Exception {
  const SocialLoginCancelled();
}

class SocialLoginException implements Exception {
  const SocialLoginException(this.message);

  final String message;

  @override
  String toString() => message;
}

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
  if (error is SocialLoginException) return error.message;
  return 'Something went wrong. Please try again.';
}
