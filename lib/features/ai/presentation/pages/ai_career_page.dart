import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/network/dio_provider.dart';
import '../../../auth/presentation/providers/auth_provider.dart';
import '../../data/ai_repository.dart';

class AICareerPage extends ConsumerStatefulWidget {
  const AICareerPage({super.key, this.jobId});

  final String? jobId;

  @override
  ConsumerState<AICareerPage> createState() => _AICareerPageState();
}

class _AICareerPageState extends ConsumerState<AICareerPage> {
  static const _maximumResumeBytes = 5 * 1024 * 1024;
  bool _isUploading = false;
  bool _isLoadingRecommendations = false;
  bool _isLoadingMatch = false;
  bool _isGeneratingLetter = false;
  String? _errorMessage;
  String? _coverLetterJobId;
  Map<String, dynamic>? _analysis;
  Map<String, dynamic>? _match;
  String? _coverLetter;
  List<AIJobRecommendation> _recommendations = const [];

  AIRepository get _repository => AIRepository(ref.read(dioProvider));

  @override
  void initState() {
    super.initState();
    if (widget.jobId == null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _loadRecommendations();
      });
    }
  }

  Future<void> _uploadResume() async {
    final token = ref.read(authProvider)?.accessToken;
    if (token == null) {
      setState(() => _errorMessage = 'Sign in to analyze your resume.');
      return;
    }
    setState(() {
      _isUploading = true;
      _errorMessage = null;
      _analysis = null;
    });
    try {
      final result = await FilePicker.pickFiles(
        type: FileType.custom,
        allowedExtensions: const ['pdf', 'docx', 'txt'],
      );
      if (result.isEmpty) return;

      final file = result.first;
      final fileSize = file.lengthSync();
      if (fileSize == null) {
        setState(
          () => _errorMessage = 'Could not determine the selected file size.',
        );
        return;
      }
      if (fileSize > _maximumResumeBytes) {
        setState(() => _errorMessage = 'Resume files must be 5 MB or smaller.');
        return;
      }
      final bytes = await file.readAsBytes();
      if (bytes.length > _maximumResumeBytes) {
        setState(() => _errorMessage = 'Resume files must be 5 MB or smaller.');
        return;
      }
      final analysis = await _repository.analyzeResume(
        accessToken: token,
        filename: file.name,
        bytes: bytes,
      );
      if (!mounted) return;
      setState(() => _analysis = analysis);
      await _loadRecommendations();
    } catch (error) {
      if (mounted) setState(() => _errorMessage = apiErrorMessage(error));
    } finally {
      if (mounted) setState(() => _isUploading = false);
    }
  }

  Future<void> _loadRecommendations() async {
    final token = ref.read(authProvider)?.accessToken;
    if (token == null) return;
    setState(() {
      _isLoadingRecommendations = true;
      _errorMessage = null;
    });
    try {
      final recommendations = await _repository.recommendations(
        accessToken: token,
      );
      if (mounted) setState(() => _recommendations = recommendations);
    } catch (error) {
      if (mounted) setState(() => _errorMessage = apiErrorMessage(error));
    } finally {
      if (mounted) setState(() => _isLoadingRecommendations = false);
    }
  }

  Future<void> _loadMatch() async {
    final token = ref.read(authProvider)?.accessToken;
    final jobId = widget.jobId;
    if (token == null || jobId == null) return;
    setState(() {
      _isLoadingMatch = true;
      _errorMessage = null;
    });
    try {
      final match = await _repository.matchJob(
        accessToken: token,
        jobId: jobId,
      );
      if (mounted) setState(() => _match = match);
    } catch (error) {
      if (mounted) setState(() => _errorMessage = apiErrorMessage(error));
    } finally {
      if (mounted) setState(() => _isLoadingMatch = false);
    }
  }

  Future<void> _generateCoverLetter(String jobId) async {
    final token = ref.read(authProvider)?.accessToken;
    if (token == null) return;
    setState(() {
      _isGeneratingLetter = true;
      _errorMessage = null;
    });
    try {
      final letter = await _repository.generateCoverLetter(
        accessToken: token,
        jobId: jobId,
      );
      if (mounted) {
        setState(() {
          _coverLetter = letter;
          _coverLetterJobId = jobId;
        });
      }
    } catch (error) {
      if (mounted) setState(() => _errorMessage = apiErrorMessage(error));
    } finally {
      if (mounted) setState(() => _isGeneratingLetter = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final isAuthenticated = ref.watch(authProvider) != null;
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          onPressed: () =>
              context.canPop() ? context.pop() : context.go('/jobs'),
          icon: const Icon(Icons.arrow_back),
        ),
        title: const Text('AI career studio'),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [
                  colorScheme.primary,
                  Color.alphaBlend(
                    colorScheme.tertiary.withValues(alpha: 0.45),
                    colorScheme.primary,
                  ),
                ],
              ),
              borderRadius: BorderRadius.circular(22),
            ),
            child: const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.auto_awesome, color: Colors.white, size: 28),
                SizedBox(height: 12),
                Text(
                  'Your next move, made smarter.',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 22,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                SizedBox(height: 6),
                Text(
                  'Get skill insights and job matches tailored to your experience.',
                  style: TextStyle(color: Colors.white70),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          if (!isAuthenticated)
            Card(
              child: ListTile(
                leading: const Icon(Icons.lock_outline),
                title: const Text('Sign in to use AI career tools'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => context.go('/login'),
              ),
            )
          else ...[
            _SectionCard(
              title: 'Resume intelligence',
              subtitle: 'Extract skills and experience from your resume.',
              icon: Icons.description_outlined,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      onPressed: _isUploading ? null : _uploadResume,
                      icon: _isUploading
                          ? const SizedBox(
                              height: 18,
                              width: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.upload_file),
                      label: Text(
                        _isUploading ? 'Analyzing resume...' : 'Upload resume',
                      ),
                    ),
                  ),
                  if (_analysis != null) ...[
                    const SizedBox(height: 14),
                    Text(
                      _analysis!['headline'] as String? ?? 'Candidate profile',
                      style: Theme.of(context).textTheme.titleSmall,
                    ),
                    const SizedBox(height: 8),
                    _SkillChips(skills: _stringList(_analysis!['skills'])),
                    const SizedBox(height: 8),
                    Text(
                      _analysis!['experience_summary'] as String? ?? '',
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                  ],
                ],
              ),
            ),
            const SizedBox(height: 14),
            if (widget.jobId case final jobId?)
              _SectionCard(
                title: 'Your match',
                subtitle: 'See the evidence behind your fit for this role.',
                icon: Icons.insights_outlined,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        onPressed: _isLoadingMatch ? null : _loadMatch,
                        icon: _isLoadingMatch
                            ? const SizedBox(
                                height: 18,
                                width: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.auto_awesome),
                        label: Text(
                          _isLoadingMatch
                              ? 'Finding your match...'
                              : 'Analyze match',
                        ),
                      ),
                    ),
                    if (_match != null) ...[
                      const SizedBox(height: 12),
                      Text(
                        '${_match!['score']}% match',
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          color: colorScheme.primary,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(_match!['explanation'] as String? ?? ''),
                      const SizedBox(height: 12),
                      const Text('Skills to strengthen'),
                      _SkillChips(
                        skills: _stringList(_match!['missing_skills']),
                      ),
                    ],
                    const SizedBox(height: 8),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton.tonalIcon(
                        onPressed: _isGeneratingLetter
                            ? null
                            : () => _generateCoverLetter(jobId),
                        icon: _isGeneratingLetter
                            ? const SizedBox(
                                height: 18,
                                width: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.edit_note),
                        label: Text(
                          _isGeneratingLetter
                              ? 'Writing cover letter...'
                              : 'Generate cover letter',
                        ),
                      ),
                    ),
                    if (_coverLetter != null) ...[
                      const SizedBox(height: 12),
                      SelectableText(_coverLetter!),
                    ],
                  ],
                ),
              )
            else
              _SectionCard(
                title: 'Recommended for you',
                subtitle: 'Roles ranked by your experience and skills.',
                icon: Icons.recommend_outlined,
                trailing: IconButton(
                  tooltip: 'Refresh recommendations',
                  onPressed: _isLoadingRecommendations
                      ? null
                      : _loadRecommendations,
                  icon: const Icon(Icons.refresh),
                ),
                child: _recommendationContent(context),
              ),
            if (_errorMessage != null) ...[
              const SizedBox(height: 12),
              Card(
                color: colorScheme.errorContainer,
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Text(
                    _errorMessage!,
                    style: TextStyle(color: colorScheme.onErrorContainer),
                  ),
                ),
              ),
            ],
            const SizedBox(height: 12),
            const Text(
              'Your resume is analyzed by the configured AI provider. The uploaded file is not stored.',
              textAlign: TextAlign.center,
            ),
          ],
        ],
      ),
    );
  }

  Widget _recommendationContent(BuildContext context) {
    if (_isLoadingRecommendations) {
      return const Padding(
        padding: EdgeInsets.all(20),
        child: Center(child: CircularProgressIndicator()),
      );
    }
    if (_recommendations.isEmpty) {
      return const Text(
        'Analyze your resume first to receive personalized matches and skill recommendations.',
      );
    }
    return Column(
      children: _recommendations
          .map(
            (recommendation) => Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(
                      recommendation.title,
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: Text(
                      '${recommendation.company} • ${recommendation.location}\n'
                      '${recommendation.score}% match · ${recommendation.explanation}',
                    ),
                    isThreeLine: true,
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.go('/jobs/${recommendation.id}'),
                  ),
                  if (recommendation.missingSkills.isNotEmpty) ...[
                    const Text('Skills to strengthen'),
                    _SkillChips(skills: recommendation.missingSkills),
                  ],
                  Wrap(
                    spacing: 8,
                    children: [
                      TextButton(
                        onPressed: () =>
                            context.go('/jobs/${recommendation.id}'),
                        child: const Text('View role'),
                      ),
                      TextButton.icon(
                        onPressed: _isGeneratingLetter
                            ? null
                            : () => _generateCoverLetter(recommendation.id),
                        icon: const Icon(Icons.edit_note),
                        label: const Text('Cover letter'),
                      ),
                    ],
                  ),
                  if (_coverLetter != null &&
                      _coverLetterJobId == recommendation.id) ...[
                    const SizedBox(height: 8),
                    SelectableText(_coverLetter!),
                  ],
                ],
              ),
            ),
          )
          .toList(),
    );
  }

  List<String> _stringList(Object? value) {
    if (value is! List) return const [];
    return value.whereType<String>().toList();
  }
}

class _SectionCard extends StatelessWidget {
  const _SectionCard({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.child,
    this.trailing,
  });

  final String title;
  final String subtitle;
  final IconData icon;
  final Widget child;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                CircleAvatar(
                  backgroundColor: colorScheme.secondaryContainer,
                  child: Icon(icon, color: colorScheme.onSecondaryContainer),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w800),
                      ),
                      Text(
                        subtitle,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
                if (trailing case final Widget trailingWidget) trailingWidget,
              ],
            ),
            const SizedBox(height: 16),
            child,
          ],
        ),
      ),
    );
  }
}

class _SkillChips extends StatelessWidget {
  const _SkillChips({required this.skills});

  final List<String> skills;

  @override
  Widget build(BuildContext context) {
    if (skills.isEmpty) return const Text('No skills identified.');
    return Wrap(
      spacing: 8,
      runSpacing: 4,
      children: skills
          .map(
            (skill) =>
                Chip(label: Text(skill), visualDensity: VisualDensity.compact),
          )
          .toList(),
    );
  }
}
