"""
Authentication and authorization dependencies.
These are the three-check pattern from the Security Document:
  1. get_current_user — Is the JWT valid?
  2. require_role — Does the user have the right role?
  3. require_department — Is the user in the right department?
"""

from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as redis

from app.auth.service import decode_access_token
from app.database import get_db
from app.models.base import Role
from app.models.models import Profile
from app.redis_client import get_redis

# Bearer token extractor
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
    cache: redis.Redis = Depends(get_redis),
) -> Profile:
    """
    CHECK 1: Validate the access token and return the user profile.
    
    - Decodes the JWT
    - Checks if the token has been revoked (jwt_blocklist in Redis)
    - Loads the user profile from the database
    - Verifies the user is active
    """
    token = credentials.credentials

    # Decode JWT
    try:
        payload = decode_access_token(token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check blocklist (revoked tokens)
    jti = payload.get("jti")
    if jti and await cache.sismember("jwt_blocklist", jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )

    # Load user profile
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    result = await db.execute(select(Profile).where(Profile.id == UUID(user_id)))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account deactivated")

    return user


def require_role(*allowed_roles: Role):
    """
    CHECK 2: Verify the user has one of the allowed roles.
    
    Usage:
        @router.get("/admin-only")
        async def admin_endpoint(
            user: Profile = Depends(get_current_user),
            _: None = Depends(require_role(Role.ADMIN, Role.SUPER_ADMIN)),
        ):
    """
    async def role_checker(user: Profile = Depends(get_current_user)) -> None:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
    return role_checker


def require_department(dept_id_param: str = "dept_id"):
    """
    CHECK 3: Verify the user belongs to the requested department.
    Super admins bypass this check.
    
    Usage:
        @router.get("/departments/{dept_id}/schedules")
        async def get_schedules(
            dept_id: UUID,
            user: Profile = Depends(get_current_user),
            _: None = Depends(require_department()),
        ):
    """
    async def department_checker(
        request: Request,
        user: Profile = Depends(get_current_user),
    ) -> None:
        # Super admins can access any department
        if user.role == Role.SUPER_ADMIN:
            return

        dept_id = request.path_params.get(dept_id_param)
        if dept_id and str(user.department_id) != str(dept_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied for this department",
            )
    return department_checker


def require_self_or_admin(user_id_param: str = "user_id"):
    """
    Verify the user is accessing their own data, or is an admin.
    Used for profile updates, personal time entries, etc.
    """
    async def checker(
        request: Request,
        user: Profile = Depends(get_current_user),
    ) -> None:
        if user.role in (Role.SUPER_ADMIN, Role.ADMIN):
            return
        target_id = request.path_params.get(user_id_param)
        if target_id and str(user.id) != str(target_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    return checker
