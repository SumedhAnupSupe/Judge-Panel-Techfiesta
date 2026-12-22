from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models import Admin, Assignment, Evaluation, Judge


@dataclass(frozen=True)
class Principal:
    id: UUID
    name: str
    email: str | None
    role: str


def get_current_principal(
    request: Request,
    db: Session = Depends(get_db),
) -> Principal:
    """Resolve the authenticated admin or judge from the session cookie."""
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    try:
        payload = decode_access_token(token)
        user_id = UUID(payload["sub"])
        role = payload["role"]
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        ) from None

    model = Admin if role == "admin" else Judge if role == "judge" else None
    user = db.get(model, user_id) if model else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session",
        )

    return Principal(id=user.id, name=user.name, email=user.email, role=role)


def require_admin(
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Allow only authenticated admin accounts."""
    if principal.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return principal


def require_judge(
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Allow only authenticated judge accounts."""
    if principal.role != "judge":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Judge access required",
        )
    return principal


def get_authorized_assignment(
    assignment_id: UUID,
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> Assignment:
    """Load an assignment only when the principal is its judge or an admin."""
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if principal.role == "judge" and assignment.judge_id != principal.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if principal.role not in {"admin", "judge"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return assignment


def get_authorized_evaluation(
    evaluation_id: UUID,
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> Evaluation:
    """Load an evaluation only when its assignment belongs to the judge or caller is admin."""
    statement = (
        select(Evaluation)
        .join(Assignment, Evaluation.assignment_id == Assignment.id)
        .where(Evaluation.id == evaluation_id)
    )
    if principal.role == "judge":
        statement = statement.where(Assignment.judge_id == principal.id)
    elif principal.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    evaluation = db.scalar(statement)
    if evaluation is None:
        # A 404 for foreign-owned records avoids confirming that an ID exists.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation not found")
    return evaluation
