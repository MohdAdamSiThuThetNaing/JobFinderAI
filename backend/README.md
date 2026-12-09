# JobFinder AI API

FastAPI backend for JobFinder AI. The API uses PostgreSQL, SQLAlchemy 2, and
Alembic. Interactive API documentation is generated from the route and schema
definitions:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
- Admin dashboard: `http://localhost:8000/admin`

## Requirements

- Python 3.11+
- PostgreSQL 14+

## Local setup

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
```

Set `JWT_SECRET_KEY` in `.env` to a unique random value of at least 32
characters. Generate one with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

For AI features, set `LLM_API_KEY` on the backend deployment only. The client
never receives the provider credential. `LLM_BASE_URL` and `LLM_MODEL` select
an OpenAI-compatible chat-completions provider; default values target OpenAI.
Leave the key unset to disable AI endpoints (they respond with HTTP 503).

Create the PostgreSQL database named `jobfinder_ai`, then apply migrations and
start the API:

```bash
createdb jobfinder_ai
alembic upgrade head
uvicorn app.main:app --reload
```

Set `DATABASE_URL` to a PostgreSQL SQLAlchemy URL in `.env`, for example
`postgresql+psycopg://postgres:postgres@localhost:5432/jobfinder_ai`.

### Google and Facebook sign-in

The app's registration screen supports email/password, Google, and Facebook.
Before using social sign-in:

1. Set `GOOGLE_SERVER_CLIENT_ID` in `backend/.env` to the Google **Web/server
   OAuth client ID**.
2. Set `FACEBOOK_APP_ID` and `FACEBOOK_APP_SECRET` in `backend/.env`. The app
   secret is backend-only and must never be added to Flutter, iOS configuration,
   or source control. The API verifies Google ID tokens and Facebook tokens
   before issuing its own bearer token.
3. Configure the iOS app identifiers in `ios/Flutter/AuthConfig.xcconfig`.
   Create it from `ios/Flutter/AuthConfig.xcconfig.example` and provide the
   Facebook App ID and Client Token, Google iOS client ID, its reversed URL
   scheme, and the same Google Web/server client ID.
4. Apply the migration from the backend virtual environment:

   ```bash
   cd backend
   source .venv/bin/activate
   alembic upgrade head
   ```

5. Pass both Google client IDs to Flutter at build time and run the app. For a
   physical iPhone, use the Mac's LAN IP for `API_BASE_URL`:

   ```bash
   flutter run \
     --dart-define=API_BASE_URL=http://YOUR_MAC_LAN_IP:8000/api/v1 \
     --dart-define=GOOGLE_IOS_CLIENT_ID=YOUR_IOS_CLIENT_ID \
     --dart-define=GOOGLE_SERVER_CLIENT_ID=YOUR_WEB_CLIENT_ID
   ```

Existing email/password accounts are linked to a social identity when the
verified provider email matches. New social users are registered as candidates.
On iOS, Facebook Limited Login is supported and its signed ID token, audience,
issuer, expiry, and nonce are verified server-side.

The iOS build includes Google and Facebook login options. App Store submissions
that offer third-party sign-in may also need Sign in with Apple under Apple's
login-services requirements.

## API overview

All versioned endpoints use the `/api/v1` prefix.

| Method | Path | Purpose | Auth |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Register a candidate and return a bearer token | No |
| `POST` | `/auth/login` | Sign in and return a bearer token | No |
| `POST` | `/auth/social` | Sign in or register with Google or Facebook | No |
| `GET` | `/users/me` | Read the authenticated candidate profile | Yes |
| `PATCH` | `/users/me` | Update profile fields | Yes |
| `GET` | `/admin/jobs` | List active and inactive job listings | Admin |
| `GET` | `/admin/users` | List user accounts | Admin |
| `PATCH` | `/admin/users/{user_id}/status` | Enable or disable a user account | Admin |
| `POST` | `/jobs` | Publish a job listing | Admin |
| `GET` | `/jobs` | Search jobs with filters and pagination | No |
| `GET` | `/jobs/{job_id}` | Get a job listing | No |
| `PATCH` | `/jobs/{job_id}` | Update a job listing | Admin |
| `DELETE` | `/jobs/{job_id}` | Deactivate a job listing | Admin |
| `POST` | `/applications/jobs/{job_id}` | Apply to a job | Yes |
| `GET` | `/applications` | Track the candidate's applications | Yes |
| `PATCH` | `/applications/{application_id}/status` | Update application status | Admin |
| `GET` | `/saved-jobs` | List saved jobs | Yes |
| `PUT` | `/saved-jobs/{job_id}` | Save a job (idempotent) | Yes |
| `DELETE` | `/saved-jobs/{job_id}` | Unsave a job | Yes |
| `POST` | `/ai/resume/analyze` | Extract profile skills and experience | Yes |
| `GET` | `/ai/jobs/recommendations` | Recommend active jobs with match explanations and skill gaps | Yes |
| `GET` | `/ai/jobs/{job_id}/match` | Explain an individual candidate/job match | Yes |
| `POST` | `/ai/jobs/{job_id}/cover-letter` | Generate a tailored cover letter | Yes |

Job search supports `q`, `location`, `employment_type`, `remote`, `min_salary`,
`page`, and `page_size` query parameters. Employment types are `full_time`,
`part_time`, `contract`, and `internship`.

Use the returned `access_token` as `Authorization: Bearer <token>` for protected
routes. Passwords are hashed with Argon2; signed tokens use HS256 and expire
according to `ACCESS_TOKEN_EXPIRE_MINUTES`.

New accounts are candidates. Job publishing, editing, and deactivation require
an administrator account; set `users.is_admin` only through trusted database
administration.

After starting the API, open `http://localhost:8000/admin` to use the browser
dashboard. Sign in with an administrator account to add, edit, publish, or
deactivate job listings and to enable or disable user accounts. The dashboard
does not grant administrator privileges; promote trusted accounts only through
trusted database administration. For example, after registering the intended
admin account, promote it from a trusted database session:

```sql
UPDATE users SET is_admin = TRUE WHERE email = 'your-admin@example.com';
```

Resume analysis accepts PDF, DOCX, and TXT files up to 5 MB. The backend
extracts at most 40,000 characters, sends that text to the configured LLM
provider for analysis, and saves only the extracted profile fields. The uploaded
file and raw resume text are not persisted by this API. Use a provider approved
for your data-handling requirements and disclose provider processing to users.
The resume text and job descriptions are treated as untrusted data in prompts;
AI output is schema-validated and should be reviewed by candidates before use.

For Flutter, configure the backend URL at build time, for example:

```bash
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```

Use the correct host address for each device/simulator. Never pass `LLM_API_KEY`
or other provider credentials through Flutter `--dart-define`, app assets, or
client requests.

## Database migrations

Create a new migration after changing the SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe schema change"
alembic upgrade head
```

Review autogenerated migrations before applying them in production.

## Tests and lint

The test suite uses SQLite in-memory and does not need a PostgreSQL server:

```bash
python -m pytest
ruff check .
```

## Production notes

Configure PostgreSQL, `DATABASE_URL`, and a randomly generated JWT secret via
the deployment secret manager. Run Alembic migrations as a release step. Add
your trusted web client origins to the CORS policy before enabling browser
clients; cross-origin requests are disabled by default.
