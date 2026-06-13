# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# LOGIN / SECURITY. Issues and checks security tokens (JWT) so only logged-in
# callers can run analyses. Guards the protected endpoints.
# === END OVERVIEW ===

"""
JWT auth — minimal but real.
The token check is enforced on protected routes via Depends(get_current_user).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

# In-memory user store — replace with Odoo res_users lookup in prod.
FAKE_USERS = {
    "admin": {
        "username": "admin",
        # bcrypt hash of "admin"
        "hashed_password": pwd_context.hash("admin"),
        "roles": ["sales", "inventory", "crm", "accounting"],
    },
    "warehouse": {
        "username": "warehouse",
        "hashed_password": pwd_context.hash("warehouse"),
        "roles": ["inventory"],
    },
}


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def authenticate_user(username: str, password: str) -> dict[str, Any] | None:
    user = FAKE_USERS.get(username)
    if not user or not verify_password(password, user["hashed_password"]):
        return None
    return user


def create_access_token(data: dict[str, Any], expires_minutes: int | None = None) -> str:
    expire_minutes = expires_minutes or settings.middleware_access_token_expire_minutes
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    payload = {**data, "exp": expire}
    return jwt.encode(payload, settings.middleware_secret_key, algorithm="HS256")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict[str, Any]:
    err = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.middleware_secret_key, algorithms=["HS256"])
        username = payload.get("sub")
        if username is None:
            raise err
    except JWTError as exc:
        raise err from exc
    user = FAKE_USERS.get(username)
    if user is None:
        raise err
    return user
