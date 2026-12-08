import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/widgets/responsive_constrained_content.dart';
import '../../../jobs/data/job_providers.dart';
import '../../../jobs/domain/entities/job.dart';

class SearchPage extends ConsumerStatefulWidget {
  const SearchPage({super.key});

  @override
  ConsumerState<SearchPage> createState() => _SearchPageState();
}

class _SearchPageState extends ConsumerState<SearchPage> {
  final _queryController = TextEditingController();
  final _locationController = TextEditingController();
  String? _employmentType;
  bool _remoteOnly = false;
  JobSearchFilters _filters = (
    query: '',
    location: '',
    employmentType: null,
    remote: null,
  );

  @override
  void dispose() {
    _queryController.dispose();
    _locationController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final jobsAsync = ref.watch(jobSearchProvider(_filters));
    return Scaffold(
      appBar: AppBar(
        title: const Text('Find a job'),
        actions: [
          TextButton.icon(
            onPressed: _showFilters,
            icon: const Icon(Icons.tune),
            label: const Text('Filters'),
          ),
        ],
      ),
      body: ResponsiveConstrainedContent(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextField(
              controller: _queryController,
              textInputAction: TextInputAction.search,
              onSubmitted: (_) => _search(),
              decoration: InputDecoration(
                hintText: 'Title, skill, or company',
                prefixIcon: Icon(Icons.search),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _locationController,
              textInputAction: TextInputAction.search,
              onSubmitted: (_) => _search(),
              decoration: InputDecoration(
                hintText: 'Location',
                prefixIcon: Icon(Icons.location_on_outlined),
              ),
            ),
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                onPressed: _search,
                icon: const Icon(Icons.search),
                label: const Text('Search jobs'),
              ),
            ),
            const SizedBox(height: 18),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                jobsAsync.when(
                  data: (page) => Text(
                    '${page.total} jobs found',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  loading: () => const Text('Searching jobs…'),
                  error: (error, _) => const Text('Job search unavailable'),
                ),
                TextButton.icon(
                  onPressed: _showFilters,
                  icon: const Icon(Icons.tune),
                  label: const Text('Filters'),
                ),
              ],
            ),
            const SizedBox(height: 4),
            jobsAsync.when(
              data: (page) => page.items.isEmpty
                  ? const Padding(
                      padding: EdgeInsets.symmetric(vertical: 40),
                      child: Center(child: Text('No jobs match your search.')),
                    )
                  : Column(
                      children: page.items
                          .map((job) => _JobResult(job: job))
                          .toList(),
                    ),
              loading: () => const Padding(
                padding: EdgeInsets.all(40),
                child: Center(child: CircularProgressIndicator()),
              ),
              error: (error, _) => Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    children: [
                      const Text(
                        'Could not load jobs. Check your connection and API URL.',
                      ),
                      const SizedBox(height: 12),
                      FilledButton(
                        onPressed: () =>
                            ref.invalidate(jobSearchProvider(_filters)),
                        child: const Text('Try again'),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _search() {
    setState(() {
      _filters = (
        query: _queryController.text.trim(),
        location: _locationController.text.trim(),
        employmentType: _employmentType,
        remote: _remoteOnly ? true : null,
      );
    });
  }

  void _showFilters() {
    var selectedType = _employmentType;
    var remoteOnly = _remoteOnly;
    const employmentTypes = {
      'full_time': 'Full time',
      'part_time': 'Part time',
      'contract': 'Contract',
      'internship': 'Internship',
    };
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (context) => StatefulBuilder(
        builder: (context, setSheetState) => Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'Filter jobs',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  IconButton(
                    onPressed: () => Navigator.pop(context),
                    icon: const Icon(Icons.close),
                  ),
                ],
              ),
              const SizedBox(height: 18),
              Text(
                'Employment type',
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                children: [
                  ChoiceChip(
                    label: const Text('Any'),
                    selected: selectedType == null,
                    onSelected: (_) => setSheetState(() => selectedType = null),
                  ),
                  ...employmentTypes.entries.map(
                    (entry) => ChoiceChip(
                      label: Text(entry.value),
                      selected: selectedType == entry.key,
                      onSelected: (_) =>
                          setSheetState(() => selectedType = entry.key),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Remote only'),
                value: remoteOnly,
                onChanged: (value) => setSheetState(() => remoteOnly = value),
              ),
              const SizedBox(height: 20),
              SizedBox(
                width: double.infinity,
                height: 52,
                child: FilledButton(
                  onPressed: () {
                    setState(() {
                      _employmentType = selectedType;
                      _remoteOnly = remoteOnly;
                      _filters = (
                        query: _queryController.text.trim(),
                        location: _locationController.text.trim(),
                        employmentType: selectedType,
                        remote: remoteOnly ? true : null,
                      );
                    });
                    Navigator.pop(context);
                  },
                  child: const Text('Apply filters'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _JobResult extends StatelessWidget {
  const _JobResult({required this.job});

  final Job job;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        contentPadding: const EdgeInsets.all(14),
        leading: CircleAvatar(
          child: Text(job.company.isEmpty ? '?' : job.company[0].toUpperCase()),
        ),
        title: Text(
          job.title,
          style: const TextStyle(fontWeight: FontWeight.w800),
        ),
        subtitle: Text('${job.company} • ${job.location}\n${job.salary}'),
        isThreeLine: true,
        trailing: const Icon(Icons.chevron_right),
        onTap: () => context.go('/jobs/${job.id}'),
      ),
    );
  }
}
