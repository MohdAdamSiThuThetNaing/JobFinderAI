import 'package:flutter_test/flutter_test.dart';
import 'package:job_finder_ai/features/jobs/domain/entities/job.dart';

void main() {
  test('parses a job returned by the API for list and detail screens', () {
    final job = Job.fromJson({
      'id': 'job-123',
      'title': 'Flutter Engineer',
      'company': 'Northstar Labs',
      'description': 'Build and maintain mobile applications.',
      'location': 'Remote',
      'employment_type': 'full_time',
      'salary_min': 100000,
      'salary_max': 125000,
      'is_remote': true,
      'posted_at': '2026-12-01T10:00:00Z',
    });

    expect(job.id, 'job-123');
    expect(job.description, 'Build and maintain mobile applications.');
    expect(job.type, 'Remote');
    expect(job.salary, r'$100000 - $125000');
  });

  test('rejects malformed job records from the API', () {
    expect(
      () => Job.fromJson({'id': 'job-123'}),
      throwsA(isA<FormatException>()),
    );
  });
}
