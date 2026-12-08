import 'dart:typed_data';

import 'package:dio/dio.dart';

class AIRepository {
  const AIRepository(this._dio);

  final Dio _dio;

  Future<Map<String, dynamic>> analyzeResume({
    required String accessToken,
    required String filename,
    required Uint8List bytes,
  }) async {
    final form = FormData.fromMap({
      'file': MultipartFile.fromBytes(bytes, filename: filename),
    });
    final response = await _dio.post<Map<String, dynamic>>(
      'ai/resume/analyze',
      data: form,
      options: _authorized(accessToken),
    );
    return _object(response.data);
  }

  Future<List<AIJobRecommendation>> recommendations({
    required String accessToken,
  }) async {
    final response = await _dio.get<Map<String, dynamic>>(
      'ai/jobs/recommendations',
      options: _authorized(accessToken),
    );
    final items = _object(response.data)['recommendations'];
    if (items is! List) {
      throw const FormatException('The API returned invalid recommendations.');
    }
    return items
        .map((item) => AIJobRecommendation.fromJson(_object(item)))
        .toList();
  }

  Future<Map<String, dynamic>> matchJob({
    required String accessToken,
    required String jobId,
  }) async {
    final response = await _dio.get<Map<String, dynamic>>(
      'ai/jobs/$jobId/match',
      options: _authorized(accessToken),
    );
    return _object(response.data);
  }

  Future<String> generateCoverLetter({
    required String accessToken,
    required String jobId,
    String tone = 'professional',
  }) async {
    final response = await _dio.post<Map<String, dynamic>>(
      'ai/jobs/$jobId/cover-letter',
      data: {'tone': tone},
      options: _authorized(accessToken),
    );
    final letter = _object(response.data)['cover_letter'];
    if (letter is! String || letter.isEmpty) {
      throw const FormatException('The API returned an empty cover letter.');
    }
    return letter;
  }

  Options _authorized(String accessToken) {
    return Options(
      headers: {'Authorization': 'Bearer $accessToken'},
      sendTimeout: const Duration(seconds: 20),
      receiveTimeout: const Duration(seconds: 65),
    );
  }

  Map<String, dynamic> _object(Object? value) {
    if (value is Map<String, dynamic>) return value;
    if (value is Map) return Map<String, dynamic>.from(value);
    throw const FormatException('The API returned an invalid response.');
  }
}

class AIJobRecommendation {
  const AIJobRecommendation({
    required this.id,
    required this.title,
    required this.company,
    required this.location,
    required this.score,
    required this.explanation,
    required this.matchingSkills,
    required this.missingSkills,
  });

  final String id;
  final String title;
  final String company;
  final String location;
  final int score;
  final String explanation;
  final List<String> matchingSkills;
  final List<String> missingSkills;

  factory AIJobRecommendation.fromJson(Map<String, dynamic> json) {
    final job = json['job'];
    if (job is! Map) {
      throw const FormatException(
        'The API returned a recommendation without a job.',
      );
    }
    final jobData = Map<String, dynamic>.from(job);
    final score = json['score'];
    if (score is! int || score < 0 || score > 100) {
      throw const FormatException('The API returned an invalid match score.');
    }
    return AIJobRecommendation(
      id: _string(jobData['id']),
      title: _string(jobData['title']),
      company: _string(jobData['company']),
      location: _string(jobData['location']),
      score: score,
      explanation: _string(json['explanation']),
      matchingSkills: _strings(json['matching_skills']),
      missingSkills: _strings(json['missing_skills']),
    );
  }

  static String _string(Object? value) {
    if (value is String && value.isNotEmpty) return value;
    throw const FormatException(
      'The API returned invalid recommendation data.',
    );
  }

  static List<String> _strings(Object? value) {
    if (value is! List || value.any((item) => item is! String)) {
      throw const FormatException('The API returned invalid skill data.');
    }
    return List<String>.from(value);
  }
}
