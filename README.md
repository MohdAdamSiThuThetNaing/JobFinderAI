# JobFinder AI

Flutter mobile client for JobFinder AI. The FastAPI, PostgreSQL, and Alembic
backend lives in [`backend/README.md`](./backend/README.md).

The backend hosts the AI features. The Flutter client sends authenticated
requests to `API_BASE_URL`; configure that URL at build time, for example:

```bash
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```

LLM provider keys belong in the backend environment only. Never include them
in Flutter build arguments, assets, or network requests.

To manage job listings and user accounts in a browser, start the backend and
open `http://localhost:8000/admin`. Sign in with an administrator account.

Registration supports email/password, Google, and Facebook sign-in. Configure
provider IDs in `ios/Flutter/AuthConfig.xcconfig`, pass Google client IDs with
Flutter `--dart-define` flags, and set backend verification settings in
`backend/.env`; see [backend/README.md](./backend/README.md).

## Getting Started

This project is a starting point for a Flutter application.

A few resources to get you started if this is your first Flutter project:

- [Learn Flutter](https://docs.flutter.dev/get-started/learn-flutter)
- [Write your first Flutter app](https://docs.flutter.dev/get-started/codelab)
- [Flutter learning resources](https://docs.flutter.dev/reference/learning-resources)

For help getting started with Flutter development, view the
[online documentation](https://docs.flutter.dev/), which offers tutorials,
samples, guidance on mobile development, and a full API reference.
# JobFinderAI
