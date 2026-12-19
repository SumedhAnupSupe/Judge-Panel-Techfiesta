from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live")
def liveness() -> dict[str, str]:
    """Confirm that the API process is running."""
    return {"status": "alive"}


@router.get("/ready")
def readiness(db: Session = Depends(get_db)) -> dict[str, str]:
    """Confirm that the API can reach its configured database."""
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "connected"}
