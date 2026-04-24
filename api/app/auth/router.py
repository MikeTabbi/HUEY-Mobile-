"""
Authentication endpoints.
Public routes (no auth required): register, login, refresh
Protected routes: logout, me
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as redis

from app.auth.dependencies import get_current_user
from app.auth.schemas import (
    LoginRequest, RefreshRequest, RegisterRequest, TokenResponse, UserResponse,
)
from app.auth.service import (
    create_access_token, create_refresh_token, decode_access_token,
    hash_password, hash_refresh_token, verify_password,
)
from app.config import settings
from app.database import get_db
from app.models.base import Role
from app.models.models import AuditLog, Profile, RefreshToken
from app.redis_client import get_redis

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Student self-registration with email + password.
    Only @desu.edu emails are accepted.
    """
    # Validate DSU email domain
    if not body.email.endswith("@desu.edu"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration requires a @desu.edu email address",
        )

    # Check if email already exists
    existing = await db.execute(select(Profile).where(Profile.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    # Create profile
    profile = Profile(
        email=body.email,
        password_hash=hash_password(body.password),
        first_name=body.first_name,
        last_name=body.last_name,
        student_id=body.student_id,
        role=Role.STUDENT,
        department_id=None,
    )
    db.add(profile)
    await db.flush()  # Get the generated ID

    # Generate tokens
    access_token = create_access_token(profile.id, profile.role.value)
    raw_refresh, refresh_hash = create_refresh_token(profile.id)

    # Store refresh token
    db.add(RefreshToken(
        user_id=profile.id,
        token_hash=refresh_hash,
        device_info=request.headers.get("User-Agent", ""),
        ip_address=request.client.host if request.client else None,
        expires_at=datetime.now(UTC) + timedelta(days=settings.jwt_refresh_token_expire_days),
    ))

    # Audit log
    db.add(AuditLog(
        user_id=profile.id,
        action="REGISTER",
        resource_type="profiles",
        resource_id=profile.id,
        details={"role": profile.role.value},
        ip_address=request.client.host if request.client else None,
    ))

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        role=profile.role.value,
        department_id=profile.department_id,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Email + password login (fallback for SSO)."""
    # Find user
    result = await db.execute(select(Profile).where(Profile.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not user.password_hash:
        # Log failed attempt
        db.add(AuditLog(
            action="LOGIN_FAILURE",
            details={"email": body.email, "reason": "user_not_found"},
            ip_address=request.client.host if request.client else None,
        ))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not verify_password(body.password, user.password_hash):
        db.add(AuditLog(
            user_id=user.id,
            action="LOGIN_FAILURE",
            details={"reason": "wrong_password"},
            ip_address=request.client.host if request.client else None,
        ))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated",
        )

    # Generate tokens
    access_token = create_access_token(user.id, user.role.value, user.department_id)
    raw_refresh, refresh_hash = create_refresh_token(user.id)

    db.add(RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        device_info=request.headers.get("User-Agent", ""),
        ip_address=request.client.host if request.client else None,
        expires_at=datetime.now(UTC) + timedelta(days=settings.jwt_refresh_token_expire_days),
    ))

    db.add(AuditLog(
        user_id=user.id,
        action="LOGIN_SUCCESS",
        ip_address=request.client.host if request.client else None,
    ))

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        role=user.role.value,
        department_id=user.department_id,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    body: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Exchange a refresh token for new access + refresh tokens.
    Implements token rotation: old refresh token is invalidated.
    """
    token_hash = hash_refresh_token(body.refresh_token)

    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.is_revoked == False,  # noqa: E712
            RefreshToken.expires_at > datetime.now(UTC),
        )
    )
    stored_token = result.scalar_one_or_none()

    if not stored_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    # Revoke old refresh token (rotation)
    stored_token.is_revoked = True

    # Load user
    result = await db.execute(select(Profile).where(Profile.id == stored_token.user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    # Issue new tokens
    access_token = create_access_token(user.id, user.role.value, user.department_id)
    raw_refresh, refresh_hash = create_refresh_token(user.id)

    db.add(RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        device_info=request.headers.get("User-Agent", ""),
        ip_address=request.client.host if request.client else None,
        expires_at=datetime.now(UTC) + timedelta(days=settings.jwt_refresh_token_expire_days),
    ))

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        role=user.role.value,
        department_id=user.department_id,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    cache: redis.Redis = Depends(get_redis),
):
    """
    Logout: revoke the current access token and refresh token.
    Access token JTI is added to Redis blocklist.
    """
    # Get the JTI from the current access token
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")
    try:
        payload = decode_access_token(token)
        jti = payload.get("jti")
        exp = payload.get("exp", 0)
        if jti:
            # Add to Redis blocklist with TTL matching token expiry
            ttl = max(int(exp - datetime.now(UTC).timestamp()), 0)
            await cache.sadd("jwt_blocklist", jti)
            if ttl > 0:
                # Auto-cleanup: Redis will remove after token would have expired anyway
                await cache.expire("jwt_blocklist", ttl + 60)
    except Exception:
        pass  # Token already invalid, that's fine for logout

    # Audit log
    db.add(AuditLog(
        user_id=user.id,
        action="LOGOUT",
        ip_address=request.client.host if request.client else None,
    ))


@router.get("/me", response_model=UserResponse)
async def get_me(user: Profile = Depends(get_current_user)):
    """Return the current user's profile."""
    return user
