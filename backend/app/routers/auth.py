"""Authentication router: register, login, and guest creation."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.deps import get_db
from app.models.user import User
from app.schemas.auth import GuestCreateRequest, LoginRequest, RegisterRequest, TokenResponse
from app.security import create_access_token, hash_password, verify_password

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_auth)
async def register(
    request: Request,
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Register a new user with email and password."""
    normalized_email = payload.email.strip().lower()
    stmt = select(User).where(User.email == normalized_email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists.",
        )

    user_id = str(uuid.uuid4())
    user = User(
        id=user_id,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        is_guest=False,
        language=payload.language,
        created_at=datetime.now(UTC),
    )
    db.add(user)
    await db.flush()

    token = create_access_token(user_id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user_id,
        is_guest=False,
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit(settings.rate_limit_auth)
async def login(
    request: Request,
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate existing user and issue a JWT token."""
    normalized_email = payload.email.strip().lower()
    stmt = select(User).where(User.email == normalized_email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None or not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        is_guest=user.is_guest,
    )


@router.post("/guest", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_auth)
async def create_guest(
    request: Request,
    payload: GuestCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Create an anonymous guest user."""
    user_id = str(uuid.uuid4())
    user = User(
        id=user_id,
        email=None,
        password_hash=None,
        is_guest=True,
        language=payload.language,
        created_at=datetime.now(UTC),
    )
    db.add(user)
    await db.flush()

    token = create_access_token(user_id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user_id,
        is_guest=True,
    )
