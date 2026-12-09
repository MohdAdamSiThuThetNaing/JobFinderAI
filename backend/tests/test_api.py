from uuid import uuid4

from sqlalchemy import select

from app.core.social_auth import InvalidSocialCredential, SocialProfile
from app.models.job import Job
from app.models.social_identity import SocialIdentity
from app.models.user import User


def register(client) -> tuple[dict, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Alex@example.com",
            "password": "secure-password-123",
            "full_name": "Alex Morgan",
        },
    )
    assert response.status_code == 201
    body = response.json()
    return body["user"], body["access_token"]


def create_job(client, *, title: str = "Flutter Engineer", **overrides) -> dict:
    job = Job(
        id=uuid4(),
        title=title,
        company=overrides.get("company", "Northstar Labs"),
        description=overrides.get("description", "Build mobile apps with Flutter."),
        location=overrides.get("location", "Remote"),
        employment_type=overrides.get("employment_type", "full_time"),
        salary_min=overrides.get("salary_min", 120000),
        salary_max=overrides.get("salary_max", 160000),
        is_remote=overrides.get("is_remote", True),
        is_active=overrides.get("is_active", True),
    )
    session = client.app.state.test_session
    session.add(job)
    session.commit()
    session.refresh(job)
    return {"id": str(job.id), "title": job.title}


def test_register_login_and_profile_update(client) -> None:
    user, token = register(client)
    assert user["email"] == "alex@example.com"

    headers = {"Authorization": f"Bearer {token}"}
    profile = client.get("/api/v1/users/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["full_name"] == "Alex Morgan"

    updated = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"headline": "Senior Mobile Developer", "location": "Seattle"},
    )
    assert updated.status_code == 200
    assert updated.json()["headline"] == "Senior Mobile Developer"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ALEX@example.com", "password": "secure-password-123"},
    )
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"


def test_social_sign_in_creates_then_reuses_provider_identity(client, monkeypatch) -> None:
    profile = SocialProfile(
        provider="google",
        subject="google-user-123",
        email="new.user@gmail.com",
        full_name="New User",
        email_verified=True,
    )
    monkeypatch.setattr(
        "app.api.routes.auth.verify_google_credential",
        lambda _credential, _settings: profile,
    )
    payload = {"provider": "google", "credential": "test-credential-123"}

    created = client.post("/api/v1/auth/social", json=payload)
    assert created.status_code == 200
    user_id = created.json()["user"]["id"]

    signed_in = client.post("/api/v1/auth/social", json=payload)
    assert signed_in.status_code == 200
    assert signed_in.json()["user"]["id"] == user_id
    assert client.app.state.test_session.query(SocialIdentity).count() == 1


def test_invalid_social_sign_in_credentials_are_rejected(client, monkeypatch) -> None:
    def reject_credential(_credential, _settings):
        raise InvalidSocialCredential("bad token")

    monkeypatch.setattr(
        "app.api.routes.auth.verify_google_credential",
        reject_credential,
    )
    response = client.post(
        "/api/v1/auth/social",
        json={"provider": "google", "credential": "invalid-credential"},
    )
    assert response.status_code == 401


def test_jobs_search_filters_and_pagination(client) -> None:
    create_job(client, title="Flutter Engineer")
    create_job(
        client,
        title="Backend Engineer",
        company="Acme",
        location="New York",
        employment_type="contract",
        is_remote=False,
        salary_max=90000,
    )
    create_job(client, title="Inactive Flutter Role", is_active=False)

    response = client.get(
        "/api/v1/jobs",
        params={"q": "flutter", "remote": "true", "page": 1, "page_size": 1},
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["title"] == "Flutter Engineer"

    salary_filtered = client.get(
        "/api/v1/jobs",
        params={"employment_type": "full_time", "min_salary": 130000},
    )
    assert salary_filtered.status_code == 200
    assert [item["title"] for item in salary_filtered.json()["items"]] == ["Flutter Engineer"]


def test_job_writes_require_admin_and_support_deactivation(client) -> None:
    _, token = register(client)
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "title": "Product Designer",
        "company": "Canvas Studio",
        "description": "Design a refined mobile product for our customers.",
        "location": "Remote",
        "employment_type": "full_time",
        "salary_min": 100000,
        "salary_max": 140000,
        "is_remote": True,
    }

    forbidden = client.post("/api/v1/jobs", headers=headers, json=payload)
    assert forbidden.status_code == 403

    session = client.app.state.test_session
    admin = session.scalar(select(User).where(User.email == "alex@example.com"))
    admin.is_admin = True
    session.commit()

    created = client.post("/api/v1/jobs", headers=headers, json=payload)
    assert created.status_code == 201
    job_id = created.json()["id"]

    invalid_update = client.patch(
        f"/api/v1/jobs/{job_id}",
        headers=headers,
        json={"salary_min": 150000},
    )
    assert invalid_update.status_code == 422

    deleted = client.delete(f"/api/v1/jobs/{job_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/jobs/{job_id}").status_code == 404


def test_save_and_apply_to_jobs(client) -> None:
    _, token = register(client)
    headers = {"Authorization": f"Bearer {token}"}
    job = create_job(client)

    saved = client.put(f"/api/v1/saved-jobs/{job['id']}", headers=headers)
    assert saved.status_code == 204
    assert client.put(f"/api/v1/saved-jobs/{job['id']}", headers=headers).status_code == 204
    saved_list = client.get("/api/v1/saved-jobs", headers=headers)
    assert saved_list.status_code == 200
    assert saved_list.json()[0]["id"] == job["id"]

    application = client.post(
        f"/api/v1/applications/jobs/{job['id']}",
        headers=headers,
        json={"cover_letter": "I would love to join the team."},
    )
    assert application.status_code == 201
    assert application.json()["status"] == "applied"
    assert application.json()["job"]["id"] == job["id"]
    assert client.get("/api/v1/applications", headers=headers).json()[0]["job"]["id"] == job["id"]
    duplicate = client.post(
        f"/api/v1/applications/jobs/{job['id']}",
        headers=headers,
        json={},
    )
    assert duplicate.status_code == 409
    application_id = application.json()["id"]
    status_update = client.patch(
        f"/api/v1/applications/{application_id}/status",
        headers=headers,
        json={"status": "interview"},
    )
    assert status_update.status_code == 403
    session = client.app.state.test_session
    admin = session.scalar(select(User).where(User.email == "alex@example.com"))
    admin.is_admin = True
    session.commit()
    status_update = client.patch(
        f"/api/v1/applications/{application_id}/status",
        headers=headers,
        json={"status": "interview"},
    )
    assert status_update.status_code == 200
    assert status_update.json()["status"] == "interview"


def test_protected_routes_and_openapi_documentation(client) -> None:
    assert client.get("/api/v1/users/me").status_code == 401
    schema = client.get("/openapi.json").json()
    assert "/api/v1/jobs" in schema["paths"]
    assert "/api/v1/auth/register" in schema["paths"]
    assert "/api/v1/applications" in schema["paths"]
    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    assert client.get("/docs").status_code == 200


def test_admin_dashboard_is_served_by_the_api(client) -> None:
    response = client.get("/admin")
    assert response.status_code == 200
    assert "JobFinder" in response.text
    assert 'id="login-error"' in response.text
    assert client.get("/admin/static/admin.js").status_code == 200
    favicon = client.get("/admin/static/favicon.svg")
    assert favicon.status_code == 200
    assert "<svg" in favicon.text


def test_admin_lists_all_jobs_and_accounts(client) -> None:
    _, token = register(client)
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/v1/admin/jobs", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403

    session = client.app.state.test_session
    admin = session.scalar(select(User).where(User.email == "alex@example.com"))
    admin.is_admin = True
    session.commit()

    create_job(client, title="Active listing")
    create_job(client, title="Inactive listing", is_active=False)

    jobs = client.get("/api/v1/admin/jobs", headers=headers)
    assert jobs.status_code == 200
    assert jobs.json()["total"] == 2
    assert {job["is_active"] for job in jobs.json()["items"]} == {True, False}

    users = client.get("/api/v1/admin/users", headers=headers)
    assert users.status_code == 200
    assert users.json()["total"] == 1
    assert users.json()["items"][0]["is_admin"] is True
    assert "hashed_password" not in users.text


def test_admin_user_status_cannot_disable_self_or_last_admin(client) -> None:
    _, token = register(client)
    headers = {"Authorization": f"Bearer {token}"}
    session = client.app.state.test_session
    admin = session.scalar(select(User).where(User.email == "alex@example.com"))
    admin.is_admin = True
    session.commit()

    self_disable = client.patch(
        f"/api/v1/admin/users/{admin.id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert self_disable.status_code == 409

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "candidate@example.com",
            "password": "secure-password-456",
            "full_name": "Candidate User",
        },
    )
    assert registration.status_code == 201
    candidate_token = registration.json()["access_token"]
    candidate_user = session.scalar(select(User).where(User.is_admin.is_(False)))
    assert candidate_user is not None

    disabled = client.patch(
        f"/api/v1/admin/users/{candidate_user.id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert disabled.status_code == 200
    assert disabled.json()["is_active"] is False
    assert client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {candidate_token}"},
    ).status_code == 401

