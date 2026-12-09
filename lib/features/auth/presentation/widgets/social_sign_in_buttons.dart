import 'package:flutter/material.dart';

class SocialSignInButtons extends StatelessWidget {
  const SocialSignInButtons({
    required this.enabled,
    required this.onGoogle,
    required this.onFacebook,
    super.key,
  });

  final bool enabled;
  final VoidCallback onGoogle;
  final VoidCallback onFacebook;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const Row(
          children: [
            Expanded(child: Divider()),
            Padding(
              padding: EdgeInsets.symmetric(horizontal: 12),
              child: Text('OR CONTINUE WITH'),
            ),
            Expanded(child: Divider()),
          ],
        ),
        const SizedBox(height: 16),
        SizedBox(
          width: double.infinity,
          height: 48,
          child: OutlinedButton.icon(
            onPressed: enabled ? onGoogle : null,
            icon: const Text(
              'G',
              style: TextStyle(
                color: Color(0xFF4285F4),
                fontSize: 19,
                fontWeight: FontWeight.w800,
              ),
            ),
            label: const Text('Continue with Google'),
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          width: double.infinity,
          height: 48,
          child: OutlinedButton.icon(
            onPressed: enabled ? onFacebook : null,
            icon: const Icon(Icons.facebook, color: Color(0xFF1877F2)),
            label: const Text('Continue with Facebook'),
          ),
        ),
      ],
    );
  }
}
