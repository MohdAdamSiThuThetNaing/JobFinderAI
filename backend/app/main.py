from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.deps import DatabaseSession
from app.api.routes import admin, ai, applications, auth, jobs, saved_jobs, users
from app.core.config import get_settings

settings = get_settings()
static_dir = Path(__file__).parent / "static"

app = FastAPI(
    title="JobFinder AI API",
    summary="Candidate profiles, job discovery, saved listings, and applications.",
    description=(
        "REST API for JobFinder AI. Authenticate with a bearer access token from "
        "`POST /api/v1/auth/login` or `POST /api/v1/auth/register`. "
        "Interactive OpenAPI documentation is available at `/docs`."
    ),
    version="1.0.0",
    contact={"name": "JobFinder AI"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.mount("/admin/static", StaticFiles(directory=static_dir), name="admin-static")


@app.get("/admin", include_in_schema=False)
def admin_dashboard() -> FileResponse:
    return FileResponse(static_dir / "admin.html")


app.include_router(admin.router, prefix=settings.api_v1_prefix)
app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(users.router, prefix=settings.api_v1_prefix)
app.include_router(jobs.router, prefix=settings.api_v1_prefix)
app.include_router(applications.router, prefix=settings.api_v1_prefix)
app.include_router(saved_jobs.router, prefix=settings.api_v1_prefix)
app.include_router(ai.router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["operations"], summary="Check API and database health")
def health(db: DatabaseSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
