import 'package:dio/dio.dart';

import '../domain/entities/job.dart';

class JobRepository {
  const JobRepository(this._dio);

  final Dio _dio;

  Future<JobPage> list({
    String query = '',
    String location = '',
    String? employmentType,
    bool? remote,
    int pageSize = 20,
  }) async {
    final queryParameters = <String, Object>{'page': 1, 'page_size': pageSize};
    if (query.trim().isNotEmpty) queryParameters['q'] = query.trim();
    if (location.trim().isNotEmpty) {
      queryParameters['location'] = location.trim();
    }
    if (employmentType != null) {
      queryParameters['employment_type'] = employmentType;
    }
    if (remote != null) queryParameters['remote'] = remote;

    final response = await _dio.get<Map<String, dynamic>>(
      'jobs',
      queryParameters: queryParameters,
    );
    final data = response.data;
    if (data == null || data['items'] is! List || data['total'] is! int) {
      throw const FormatException('The API returned an invalid job listing.');
    }

    final items = (data['items'] as List).map((item) {
      if (item is! Map<String, dynamic>) {
        throw const FormatException('The API returned an invalid job record.');
      }
      return Job.fromJson(item);
    }).toList();

    return JobPage(items: items, total: data['total'] as int);
  }

  Future<Job> get(String id) async {
    final response = await _dio.get<Map<String, dynamic>>('jobs/$id');
    final data = response.data;
    if (data == null) {
      throw const FormatException('The API returned an invalid job listing.');
    }
    return Job.fromJson(data);
  }
}
