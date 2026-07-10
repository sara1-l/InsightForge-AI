from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, get_refresh_token_from_cookie
from app.core.rate_limit import auth_rate_limit
from app.core.security import (
    REFRESH_COOKIE_NAME,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token_type,
)
from app.core.exceptions import unauthorized
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterResponse, TokenResponse
from app.schemas.user import UserCreate, UserRead
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
        domain=settings.refresh_cookie_domain or None,
        max_age=int(timedelta(days=settings.refresh_token_expire_days).total_seconds()),
        path="/api/v1/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")


@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(
    data: UserCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[None, Depends(auth_rate_limit)],
) -> RegisterResponse:
    auth_service.register(db, data)
    return RegisterResponse()


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[None, Depends(auth_rate_limit)],
) -> TokenResponse:
    user = auth_service.authenticate(db, data.email, data.password)
    access_token, refresh_token = auth_service.create_tokens(user)
    _set_refresh_cookie(response, refresh_token)
    return TokenResponse(access_token=access_token)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    refresh_token: Annotated[str, Depends(get_refresh_token_from_cookie)],
    _: Annotated[None, Depends(auth_rate_limit)],
) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
        if not verify_token_type(payload, "refresh"):
            raise unauthorized("Invalid refresh token")
        user_id = payload.get("sub")
        if user_id is None:
            raise unauthorized("Invalid refresh token")
    except JWTError as exc:
        raise unauthorized("Invalid refresh token") from exc

    user = auth_service.get_user_by_id(db, user_id)
    access_token = create_access_token(user.id)
    new_refresh_token = create_refresh_token(user.id)
    _set_refresh_cookie(response, new_refresh_token)
    return TokenResponse(access_token=access_token)


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    _clear_refresh_cookie(response)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserRead)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user
