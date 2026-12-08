class JobPage {
  const JobPage({required this.items, required this.total});

  final List<Job> items;
  final int total;
}

class Job {
  const Job({
    required this.id,
    required this.title,
    required this.company,
    required this.location,
    required this.description,
    required this.employmentType,
    required this.isRemote,
    required this.salaryMin,
    required this.salaryMax,
    required this.postedAt,
  });

  final String id;
  final String title;
  final String company;
  final String location;
  final String description;
  final String employmentType;
  final bool isRemote;
  final double? salaryMin;
  final double? salaryMax;
  final DateTime postedAt;

  factory Job.fromJson(Map<String, dynamic> json) {
    String requiredString(String key) {
      final value = json[key];
      if (value is! String) {
        throw FormatException('Job field "$key" must be a string.');
      }
      return value;
    }

    double? optionalNumber(String key) {
      final value = json[key];
      if (value == null) return null;
      if (value is num) return value.toDouble();
      if (value is String) {
        final parsed = double.tryParse(value);
        if (parsed != null) return parsed;
      }
      throw FormatException('Job field "$key" must be a number or null.');
    }

    final remote = json['is_remote'];
    if (remote is! bool) {
      throw const FormatException('Job field "is_remote" must be a boolean.');
    }
    final postedAt = DateTime.tryParse(requiredString('posted_at'));
    if (postedAt == null) {
      throw const FormatException('Job field "posted_at" must be a date.');
    }

    return Job(
      id: requiredString('id'),
      title: requiredString('title'),
      company: requiredString('company'),
      location: requiredString('location'),
      description: requiredString('description'),
      employmentType: requiredString('employment_type'),
      isRemote: remote,
      salaryMin: optionalNumber('salary_min'),
      salaryMax: optionalNumber('salary_max'),
      postedAt: postedAt,
    );
  }

  String get salary {
    String format(double amount) {
      final wholeAmount = amount.truncateToDouble() == amount;
      return wholeAmount
          ? amount.toInt().toString()
          : amount.toStringAsFixed(2);
    }

    if (salaryMin == null && salaryMax == null) return 'Salary not specified';
    if (salaryMin == null) return 'Up to \$${format(salaryMax!)}';
    if (salaryMax == null) return 'From \$${format(salaryMin!)}';
    return '\$${format(salaryMin!)} - \$${format(salaryMax!)}';
  }

  String get type {
    if (isRemote) return 'Remote';
    return employmentType
        .split('_')
        .map((word) => '${word[0].toUpperCase()}${word.substring(1)}')
        .join(' ');
  }

  String get posted {
    final difference = DateTime.now().difference(postedAt.toLocal());
    if (difference.inDays > 0) return '${difference.inDays}d ago';
    if (difference.inHours > 0) return '${difference.inHours}h ago';
    if (difference.inMinutes > 0) return '${difference.inMinutes}m ago';
    return 'Just now';
  }
}
