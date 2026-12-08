import asyncio
import json
from io import BytesIO
from uuid import uuid4

import httpx
import pytest
from docx import Document
from pydantic import SecretStr
from sqlalchemy import select

from app.ai.schemas import (
    CoverLetterResponse,
    JobMatchRequest,
    ResumeAnalysis,
)
from app.ai.service import AIConfigurationError, AIService, get_ai_service
from app.core.config import Settings
from app.models.job import Job
from app.models.user import User


class FakeAIService:
    async def analyze_resume(self, resume_text: str) -> ResumeAnalysis:
        assert "Flutter" in resume_text
        return ResumeAnalysis(
            headline="Mobile Engineer",
            skills=["Flutter", "Dart"],
            experience_years=5,
            experience_summary="Five years building mobile apps.",
        )

    async def match_job(self, user: User, job: Job) -> JobMatchRequest:
        return JobMatchRequest(
            job_id=job.id,
            score=88,
            explanation="Your Flutter experience aligns with the role.",
            matching_skills=["Flutter"],
            missing_skills=["Kubernetes"],
        )

    async def recommend_jobs(self, user: User, jobs: list[Job]) -> list[JobMatchRequest]:
        return [
            JobMatchRequest(
                job_id=job.id,
                score=88,
                explanation="Your Flutter experience aligns with the role.",
                matching_skills=["Flutter"],
                missing_skills=["Kubernetes"],
            )
            for job in jobs[:1]
        ]

    async def generate_cover_letter(
        self,
        user: User,
        job: Job,
        tone: str,
        additional_context: str | None,
    ) -> CoverLetterResponse:
        return CoverLetterResponse(
            cover_letter=f"I am excited to apply for the {job.title} position."
        )


def register(client) -> str:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ai@example.com",
            "password": "secure-password-123",
            "full_name": "Taylor Candidate",
        },
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def add_job(client) -> str:
    job = Job(
        id=uuid4(),
        title="Flutter Engineer",
        company="Northstar",
        description="Build Flutter products for our customer platform.",
        location="Remote",
        employment_type="full_time",
        salary_min=120000,
        salary_max=160000,
        is_remote=True,
        is_active=True,
    )
    client.app.state.test_session.add(job)
    client.app.state.test_session.commit()
    return str(job.id)


def set_profile(client) -> None:
    user = client.app.state.test_session.scalar(select(User).where(User.email == "ai@example.com"))
    user.skills = "Flutter, Dart"
    user.experience_years = 5
    user.experience_summary = "Five years building mobile apps."
    client.app.state.test_session.commit()


def test_resume_upload_extracts_profile_and_does_not_store_file(client) -> None:
    client.app.dependency_overrides[get_ai_service] = FakeAIService
    token = register(client)
    response = client.post(
        "/api/v1/ai/resume/analyze",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "candidate.txt",
                b"Flutter developer with five years of experience",
                "text/plain",
            )
        },
    )
    assert response.status_code == 200
    assert response.json()["skills"] == ["Flutter", "Dart"]

    profile = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert profile["skills"] == "Flutter, Dart"
    assert profile["experience_years"] == 5
    assert profile["experience_summary"] == "Five years building mobile apps."
    assert profile["resume_url"] is None


def test_resume_upload_rejects_unsupported_and_empty_files(client) -> None:
    token = register(client)
    headers = {"Authorization": f"Bearer {token}"}
    unsupported = client.post(
        "/api/v1/ai/resume/analyze",
        headers=headers,
        files={"file": ("resume.exe", b"bad", "application/octet-stream")},
    )
    assert unsupported.status_code == 415
    empty = client.post(
        "/api/v1/ai/resume/analyze",
        headers=headers,
        files={"file": ("resume.txt", b"", "text/plain")},
    )
    assert empty.status_code == 422


def test_job_match_recommendations_and_cover_letter(client) -> None:
    client.app.dependency_overrides[get_ai_service] = FakeAIService
    token = register(client)
    headers = {"Authorization": f"Bearer {token}"}
    job_id = add_job(client)
    set_profile(client)

    match = client.get(f"/api/v1/ai/jobs/{job_id}/match", headers=headers)
    assert match.status_code == 200
    assert match.json()["score"] == 88
    assert match.json()["missing_skills"] == ["Kubernetes"]

    recommendations = client.get("/api/v1/ai/jobs/recommendations", headers=headers)
    assert recommendations.status_code == 200
    assert recommendations.json()["recommendations"][0]["job"]["id"] == job_id

    cover_letter = client.post(
        f"/api/v1/ai/jobs/{job_id}/cover-letter",
        headers=headers,
        json={"tone": "confident"},
    )
    assert cover_letter.status_code == 200
    assert "Flutter Engineer" in cover_letter.json()["cover_letter"]


def test_ai_features_require_auth_and_profile(client) -> None:
    job_id = add_job(client)
    assert client.get(f"/api/v1/ai/jobs/{job_id}/match").status_code == 401
    token = register(client)
    response = client.get(
        f"/api/v1/ai/jobs/{job_id}/match",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 409


def test_resume_text_parser_rejects_malformed_pdf() -> None:
    from fastapi import HTTPException, UploadFile

    from app.ai.resume_parser import extract_resume_text

    upload = UploadFile(filename="resume.pdf", file=BytesIO(b"not-a-pdf"))
    try:
        asyncio.run(extract_resume_text(upload))
    except HTTPException as error:
        assert error.status_code == 422
    else:
        raise AssertionError("Malformed PDF should have been rejected")


def test_resume_text_parser_extracts_docx_content() -> None:
    from fastapi import UploadFile

    from app.ai.resume_parser import extract_resume_text

    document = Document()
    document.add_paragraph("Flutter engineer with five years of experience")
    file_content = BytesIO()
    document.save(file_content)
    upload = UploadFile(filename="resume.docx", file=BytesIO(file_content.getvalue()))

    extracted = asyncio.run(extract_resume_text(upload))
    assert "Flutter engineer" in extracted


def test_llm_client_uses_server_key_and_validates_json_response() -> None:
    observed_headers: dict[str, str] = {}

    def handle_request(request: httpx.Request) -> httpx.Response:
        observed_headers.update(dict(request.headers))
        assert request.url == "https://llm.example/v1/chat/completions"
        request_payload = json.loads(request.content)
        assert request_payload["response_format"] == {"type": "json_object"}
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "headline": "Mobile Engineer",
                                    "skills": ["Flutter"],
                                    "experience_years": 3,
                                    "experience_summary": "Built mobile apps.",
                                }
                            )
                        }
                    }
                ]
            },
        )

    settings = Settings(
        database_url="sqlite://",
        jwt_secret_key=SecretStr("local-test-secret-with-at-least-thirty-two-characters"),
        llm_api_key=SecretStr("server-only-secret"),
        llm_base_url="https://llm.example/v1",
    )
    service = AIService(
        settings,
        transport=httpx.MockTransport(handle_request),
    )
    result = asyncio.run(service.analyze_resume("Flutter engineer with three years' experience"))

    assert result.skills == ["Flutter"]
    assert observed_headers["authorization"] == "Bearer server-only-secret"


def test_llm_client_validates_match_and_sorts_recommendations() -> None:
    job_a = Job(
        id=uuid4(),
        title="Flutter Engineer",
        company="Northstar",
        description="Build Flutter products for our customer platform.",
        location="Remote",
        employment_type="full_time",
        is_remote=True,
    )
    job_b = Job(
        id=uuid4(),
        title="Dart Engineer",
        company="Brightworks",
        description="Build services and Dart apps.",
        location="Remote",
        employment_type="full_time",
        is_remote=True,
    )
    user = User(
        id=uuid4(),
        email="candidate@example.com",
        full_name="Taylor Candidate",
        headline="Mobile Engineer",
        skills="Flutter, Dart",
        experience_summary="Five years building mobile apps.",
    )

    def handle_request(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        if payload["messages"][0]["content"].startswith("Rank"):
            content = {
                "recommendations": [
                    {
                        "job_id": str(job_a.id),
                        "score": 70,
                        "explanation": "Relevant mobile experience.",
                        "matching_skills": ["Flutter"],
                        "missing_skills": [],
                    },
                    {
                        "job_id": str(job_b.id),
                        "score": 92,
                        "explanation": "Strong Dart experience.",
                        "matching_skills": ["Dart"],
                        "missing_skills": [],
                    },
                ]
            }
        else:
            content = {
                "job_id": str(job_a.id),
                "score": 70,
                "explanation": "Relevant mobile experience.",
                "matching_skills": ["Flutter"],
                "missing_skills": [],
            }
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps(content)}}]},
        )

    settings = Settings(
        database_url="sqlite://",
        jwt_secret_key=SecretStr("local-test-secret-with-at-least-thirty-two-characters"),
        llm_api_key=SecretStr("server-only-secret"),
        llm_base_url="https://llm.example/v1",
    )
    service = AIService(settings, transport=httpx.MockTransport(handle_request))
    match = asyncio.run(service.match_job(user, job_a))
    recommendations = asyncio.run(service.recommend_jobs(user, [job_a, job_b]))

    assert match.job_id == job_a.id
    assert [recommendation.score for recommendation in recommendations] == [92, 70]


def test_llm_client_reports_missing_server_key_without_request() -> None:
    settings = Settings(
        database_url="sqlite://",
        jwt_secret_key=SecretStr("local-test-secret-with-at-least-thirty-two-characters"),
    )
    service = AIService(settings)
    with pytest.raises(AIConfigurationError):
        asyncio.run(service.analyze_resume("Flutter engineer"))


def test_llm_endpoint_requires_key_and_openapi_has_no_provider_secret(client) -> None:
    settings = Settings(
        database_url="sqlite://",
        jwt_secret_key=SecretStr("local-test-secret-with-at-least-thirty-two-characters"),
    )
    client.app.dependency_overrides[get_ai_service] = lambda: AIService(settings)
    token = register(client)
    response = client.post(
        "/api/v1/ai/resume/analyze",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("candidate.txt", b"Flutter engineer", "text/plain")},
    )
    assert response.status_code == 503
    schema = client.get("/openapi.json").json()
    schema_text = json.dumps(schema)
    assert "LLM_API_KEY" not in schema_text
    assert "/api/v1/ai/resume/analyze" in schema["paths"]
    assert "/api/v1/ai/jobs/recommendations" in schema["paths"]
