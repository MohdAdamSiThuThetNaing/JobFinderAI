import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/widgets/responsive_constrained_content.dart';

class SavedJobsPage extends StatelessWidget {
  const SavedJobsPage({super.key});

  @override
  Widget build(BuildContext context) {
    final jobs = [
      ('Senior Flutter Developer', 'Northstar Labs', 'San Francisco'),
      ('Mobile Product Engineer', 'Brightworks', 'New York'),
      ('Flutter Engineer', 'Streamline', 'Remote'),
    ];

    return Scaffold(
      appBar: AppBar(title: const Text('Saved jobs')),
      body: ResponsiveConstrainedContent(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(
              '${jobs.length} opportunities',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 10),
            ...jobs.asMap().entries.map(
              (entry) => Card(
                margin: const EdgeInsets.only(bottom: 10),
                clipBehavior: Clip.antiAlias,
                child: InkWell(
                  onTap: () => context.go('/jobs/${entry.key + 1}'),
                  child: ListTile(
                    contentPadding: const EdgeInsets.all(14),
                    leading: Container(
                      width: 48,
                      height: 48,
                      decoration: BoxDecoration(
                        color: Theme.of(context).colorScheme.primaryContainer,
                        borderRadius: BorderRadius.circular(14),
                      ),
                      child: Center(
                        child: Text(
                          entry.value.$2.substring(0, 1),
                          style: const TextStyle(fontWeight: FontWeight.w800),
                        ),
                      ),
                    ),
                    title: Text(
                      entry.value.$1,
                      style: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                    subtitle: Padding(
                      padding: const EdgeInsets.only(top: 5),
                      child: Text('${entry.value.$2} • ${entry.value.$3}'),
                    ),
                    trailing: const Icon(
                      Icons.bookmark,
                      color: Color(0xFF5B5FEF),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
