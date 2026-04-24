"""Pydantic models for authentication requests and responses."""

from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """Student self-registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    student_id: str = Field(..., min_length=1, max_length=20)


class LoginRequest(BaseModel):
    """Email + password login (fallback for SSO)."""
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    """Token refresh."""
    refresh_token: str


class TokenResponse(BaseModel):
    """Returned on successful login/register/refresh."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    department_id: UUID | None = None


class UserResponse(BaseModel):
    """Public user profile data."""
    id: UUID
    email: str
    first_name: str
    last_name: str
    role: str
    department_id: UUID | None = None
    student_id: str | None = None
    is_active: bool

    model_config = {"from_attributes": True}
