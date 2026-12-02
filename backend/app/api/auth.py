"""
API – Authentication endpoints
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me
"""
from __future__ import annotations
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from passlib.context import CryptContext
from jose import JWTError, jwt

from app.core.config import settings
from app.schemas.schemas import UserRegisterRequest, TokenResponse, UserResponse, UserPreferencesRequest, UserPreferencesResponse

router = APIRouter()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# In-memory user store for development (replace with DB in production)
_users: dict = {}
_preferences: dict = {}


def _hash_password(password: str) -> str:
    return pwd_context.hash(password)


def _verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _create_token(user_id: str, email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": user_id, "email": email, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    payload = _decode_token(token)
    user_id = payload.get("sub")
    if not user_id or user_id not in _users:
        raise HTTPException(status_code=401, detail="User not found")
    return _users[user_id]


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(payload: UserRegisterRequest):
    if any(u["email"] == payload.email for u in _users.values()):
        raise HTTPException(status_code=400, detail="Email already registered")
    user_id = str(uuid.uuid4())
    user = {
        "id": user_id,
        "email": payload.email,
        "display_name": payload.display_name or payload.email.split("@")[0],
        "hashed_password": _hash_password(payload.password),
        "is_active": True,
        "is_verified": False,
        "role": "user",
        "created_at": datetime.now(timezone.utc),
    }
    _users[user_id] = user
    token = _create_token(user_id, payload.email)
    return TokenResponse(access_token=token, expires_in=settings.jwt_expire_minutes * 60)


@router.post("/login", response_model=TokenResponse)
async def login(form: OAuth2PasswordRequestForm = Depends()):
    user = next((u for u in _users.values() if u["email"] == form.username), None)
    if not user or not _verify_password(form.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = _create_token(user["id"], user["email"])
    return TokenResponse(access_token=token, expires_in=settings.jwt_expire_minutes * 60)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(**{k: v for k, v in current_user.items() if k != "hashed_password"})


@router.put("/preferences", response_model=UserPreferencesResponse)
async def update_preferences(
    prefs: UserPreferencesRequest,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]
    pref_id = _preferences.get(user_id, {}).get("id", str(uuid.uuid4()))
    _preferences[user_id] = {"id": pref_id, "user_id": user_id, **prefs.model_dump()}
    return UserPreferencesResponse(**_preferences[user_id])


@router.get("/preferences", response_model=UserPreferencesResponse)
async def get_preferences(current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    if user_id not in _preferences:
        raise HTTPException(status_code=404, detail="Preferences not set")
    return UserPreferencesResponse(**_preferences[user_id])
