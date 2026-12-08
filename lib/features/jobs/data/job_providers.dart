import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/network/dio_provider.dart';
import '../domain/entities/job.dart';
import 'job_repository.dart';

typedef JobSearchFilters = ({
  String query,
  String location,
  String? employmentType,
  bool? remote,
});

final jobRepositoryProvider = Provider<JobRepository>(
  (ref) => JobRepository(ref.watch(dioProvider)),
);

final jobsProvider = FutureProvider<JobPage>(
  (ref) => ref.watch(jobRepositoryProvider).list(),
);

final jobSearchProvider = FutureProvider.family<JobPage, JobSearchFilters>(
  (ref, filters) => ref
      .watch(jobRepositoryProvider)
      .list(
        query: filters.query,
        location: filters.location,
        employmentType: filters.employmentType,
        remote: filters.remote,
        pageSize: 50,
      ),
);

final jobDetailProvider = FutureProvider.family<Job, String>(
  (ref, id) => ref.watch(jobRepositoryProvider).get(id),
);
