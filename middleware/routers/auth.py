# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# LOGIN ROUTE. The endpoint where callers exchange username/password for a
# security token used on all other requests.
# === END OVERVIEW ===

"""POST /api/v1/auth/token — exchange username+password for a JWT."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from ..auth import authenticate_user, create_access_token, get_current_user

router = APIRouter()


@router.post("/token")
def issue_token(form: OAuth2PasswordRequestForm = Depends()) -> dict[str, str]:
    user = authenticate_user(form.username, form.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token({"sub": user["username"], "roles": user["roles"]})
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
def whoami(user: dict = Depends(get_current_user)) -> dict:
    return {"username": user["username"], "roles": user["roles"]}
