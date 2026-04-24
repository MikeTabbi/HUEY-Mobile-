"""
Authentication service — JWT management and password hashing.
This is the core security module. Every token operation goes through here.
"""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

# ── Password Hashing ─────────────────────────────────────
# bcrypt with auto-upgrade: if we later switch to argon2,
# passlib will re-hash on next login automatically.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plaintext password. Store the result in the database."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    return pwd_context.verify(plain_password, hashed_password)


# ── JWT Key Management ───────────────────────────────────
# In development, auto-generate a temporary RSA key pair.
# In production, keys MUST be provided via environment variables.

def _load_keys() -> tuple[str, str]:
    """Load or generate RSA key pair for JWT signing."""
    if settings.jwt_private_key and settings.jwt_public_key:
        return settings.jwt_private_key, settings.jwt_public_key

    # Development only: generate temporary keys
    if settings.is_development:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode()
        public_pem = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode()
        return private_pem, public_pem

    raise ValueError(
        "JWT_PRIVATE_KEY and JWT_PUBLIC_KEY must be set in production. "
        "Generate with: openssl genrsa -out private.pem 2048 && "
        "openssl rsa -in private.pem -pubout -out public.pem"
    )


PRIVATE_KEY, PUBLIC_KEY = _load_keys()


# ── Token Creation ───────────────────────────────────────

def create_access_token(
    user_id: uuid.UUID,
    role: str,
    department_id: uuid.UUID | None = None,
) -> str:
    """
    Create a short-lived access token (JWT).
    Contains: user ID, role, department, unique ID (jti), expiration.
    """
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "dept": str(department_id) if department_id else None,
        "jti": str(uuid.uuid4()),  # Unique token ID for revocation
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_token_expire_minutes),
        "type": "access",
    }
    return jwt.encode(payload, PRIVATE_KEY, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: uuid.UUID) -> tuple[str, str]:
    """
    Create a long-lived refresh token.
    Returns: (raw_token, token_hash) — store the hash in the database.
    """
    raw_token = str(uuid.uuid4())
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    return raw_token, token_hash


# ── Token Validation ─────────────────────────────────────

def decode_access_token(token: str) -> dict:
    """
    Decode and validate an access token.
    Raises JWTError if invalid, expired, or wrong type.
    """
    try:
        payload = jwt.decode(
            token,
            PUBLIC_KEY,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != "access":
            raise JWTError("Invalid token type")
        return payload
    except JWTError:
        raise


def hash_refresh_token(raw_token: str) -> str:
    """Hash a refresh token for database lookup."""
    return hashlib.sha256(raw_token.encode()).hexdigest()
