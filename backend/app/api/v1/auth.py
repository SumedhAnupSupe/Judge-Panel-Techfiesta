from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import Principal, get_current_principal
from app.core.security import create_access_token
from app.database.session import get_db
from app.schemas.auth import LoginRequest, MessageResponse, UserResponse
from app.services.auth import authenticate_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=UserResponse)
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)):
    authenticated = authenticate_user(db, data.email, data.password)
    if authenticated is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user, role = authenticated
    token = create_access_token(user.id, role)
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        max_age=settings.auth_token_expire_minutes * 60,
        path="/",
    )
    return UserResponse(id=user.id, name=user.name, email=user.email, role=role)


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response):
    response.delete_cookie(
        key=settings.auth_cookie_name,
        path="/",
        secure=settings.auth_cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return MessageResponse(message="Logged out")


@router.get("/me", response_model=UserResponse)
def me(principal: Principal = Depends(get_current_principal)):
    return UserResponse(
        id=principal.id,
        name=principal.name,
        email=principal.email,
        role=principal.role,
    )
