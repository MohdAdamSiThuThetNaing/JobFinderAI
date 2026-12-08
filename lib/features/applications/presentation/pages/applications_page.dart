import 'package:flutter/material.dart';

import '../../../../core/widgets/responsive_constrained_content.dart';

class ApplicationsPage extends StatelessWidget {
  const ApplicationsPage({super.key});

  static const applications = [
    (
      title: 'Senior Flutter Developer',
      company: 'Northstar Labs',
      status: 'Interview',
      date: 'Dec 12',
      color: 0xFF5B5FEF,
    ),
    (
      title: 'Mobile Product Engineer',
      company: 'Brightworks',
      status: 'Applied',
      date: 'Dec 8',
      color: 0xFF3E8E7E,
    ),
    (
      title: 'Flutter Engineer',
      company: 'Streamline',
      status: 'In review',
      date: 'Dec 5',
      color: 0xFFF29F67,
    ),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Applications')),
      body: ResponsiveConstrainedContent(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Row(
              children: [
                _MetricCard(
                  value: '8',
                  label: 'Applied',
                  color: Theme.of(context).colorScheme.primaryContainer,
                ),
                const SizedBox(width: 10),
                _MetricCard(
                  value: '3',
                  label: 'Interviews',
                  color: Theme.of(context).colorScheme.tertiaryContainer,
                ),
              ],
            ),
            const SizedBox(height: 20),
            Text(
              'Recent applications',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 10),
            ...applications.map(
              (application) => Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: ListTile(
                  contentPadding: const EdgeInsets.all(14),
                  leading: CircleAvatar(
                    backgroundColor: Color(
                      application.color,
                    ).withValues(alpha: 0.14),
                    child: Icon(
                      Icons.business_outlined,
                      color: Color(application.color),
                    ),
                  ),
                  title: Text(
                    application.title,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  subtitle: Padding(
                    padding: const EdgeInsets.only(top: 6),
                    child: Text('${application.company} • ${application.date}'),
                  ),
                  trailing: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: Color(application.color).withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Text(
                      application.status,
                      style: TextStyle(
                        color: Color(application.color),
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                      ),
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

class _MetricCard extends StatelessWidget {
  const _MetricCard({
    required this.value,
    required this.label,
    required this.color,
  });

  final String value;
  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        height: 92,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: color,
          borderRadius: BorderRadius.circular(18),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              value,
              style: Theme.of(
                context,
              ).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800),
            ),
            Text(label),
          ],
        ),
      ),
    );
  }
}
