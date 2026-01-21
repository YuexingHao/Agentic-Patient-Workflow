"""Authentication package."""

from .service import (
    Token,
    TokenData,
    UserCreate,
    UserLogin,
    UserResponse,
    verify_password,
    get_password_hash,
    create_access_token,
    decode_access_token,
    get_user_by_email,
    get_user_by_id,
    create_user,
    authenticate_user,
)
from .router import router as auth_router, get_current_user

__all__ = [
    "Token",
    "TokenData",
    "UserCreate",
    "UserLogin",
    "UserResponse",
    "verify_password",
    "get_password_hash",
    "create_access_token",
    "decode_access_token",
    "get_user_by_email",
    "get_user_by_id",
    "create_user",
    "authenticate_user",
    "auth_router",
    "get_current_user",
]
