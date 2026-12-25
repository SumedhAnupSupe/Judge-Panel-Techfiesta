from fastapi import FastAPI

from app.api.v1.assignments import router as assignments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.rubrics import router as rubrics_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="Judge Scoring & Evaluation Portal — TechFiesta 27, PS03.",
    version="0.1.0",
)

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(rubrics_router, prefix=settings.api_v1_prefix)
app.include_router(assignments_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["Root"])
def root() -> dict[str, str]:
    return {"message": "TechFiesta Judge Portal API", "docs": "/docs"}
