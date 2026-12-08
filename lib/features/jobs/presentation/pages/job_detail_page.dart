import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/widgets/responsive_constrained_content.dart';
import '../../data/job_providers.dart';
import '../../domain/entities/job.dart';

class JobDetailPage extends ConsumerWidget {
  const JobDetailPage({super.key, required this.jobId});

  final String jobId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final colorScheme = Theme.of(context).colorScheme;
    final jobAsync = ref.watch(jobDetailProvider(jobId));

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: 'Back',
          onPressed: () =>
              context.canPop() ? context.pop() : context.go('/jobs'),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('Job details'),
        actions: [
          IconButton(
            tooltip: 'Save',
            onPressed: () {},
            icon: const Icon(Icons.bookmark_outline),
          ),
        ],
      ),
      body: jobAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Text('Could not load this job listing.'),
                const SizedBox(height: 12),
                FilledButton(
                  onPressed: () => ref.invalidate(jobDetailProvider(jobId)),
                  child: const Text('Try again'),
                ),
              ],
            ),
          ),
        ),
        data: (job) => _JobDetails(
          job: job,
          colorScheme: colorScheme,
          onMatchInsights: () => context.push('/ai?jobId=$jobId'),
        ),
      ),
    );
  }
}

class _JobDetails extends StatelessWidget {
  const _JobDetails({
    required this.job,
    required this.colorScheme,
    required this.onMatchInsights,
  });

  final Job job;
  final ColorScheme colorScheme;
  final VoidCallback onMatchInsights;

  @override
  Widget build(BuildContext context) {
    return ResponsiveConstrainedContent(
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            job.title,
            style: Theme.of(
              context,
            ).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 8),
          Text(job.company, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 20),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              Chip(
                label: Text(job.location),
                avatar: const Icon(Icons.location_on_outlined, size: 18),
              ),
              Chip(
                label: Text(job.type),
                avatar: const Icon(Icons.schedule_outlined, size: 18),
              ),
            ],
          ),
          const SizedBox(height: 20),
          Text(
            job.salary,
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
              color: colorScheme.primary,
              fontWeight: FontWeight.w800,
            ),
          ),
          const Divider(height: 32),
          Text(
            'About the role',
            style: Theme.of(
              context,
            ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          Text(job.description),
          const SizedBox(height: 24),
          FilledButton.icon(
            onPressed: onMatchInsights,
            icon: const Icon(Icons.auto_awesome),
            label: const Text('Match insights & cover letter'),
          ),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: () => ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('Application submitted')),
            ),
            child: const Text('Apply now'),
          ),
        ],
      ),
    );
  }
}
