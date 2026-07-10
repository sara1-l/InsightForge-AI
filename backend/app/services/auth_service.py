from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.email import normalize_email
from app.core.exceptions import conflict, not_found
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.user import UserCreate


class AuthService:
    def register(self, db: Session, data: UserCreate) -> User:
        email = normalize_email(data.email)
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            raise conflict("Email already registered")

        user = User(
            email=email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def authenticate(self, db: Session, email: str, password: str) -> User:
        normalized_email = normalize_email(email)
        user = db.scalar(select(User).where(User.email == normalized_email))
        if user is None or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive",
            )
        return user

    def create_tokens(self, user: User) -> tuple[str, str]:
        return create_access_token(user.id), create_refresh_token(user.id)

    def get_user_by_id(self, db: Session, user_id: UUID) -> User:
        user = db.get(User, user_id)
        if user is None:
            raise not_found("User")
        return user


auth_service = AuthService()
