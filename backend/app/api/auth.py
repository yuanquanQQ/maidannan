from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_db
from app.deps import CurrentUser, get_current_user
from app.errors import AppError
from app.models import User
from app.rate_limit import check
from app.schemas import LoginRequest, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()
HINT_COOKIE = "gc_logged_in"


@router.post("/login", response_model=UserOut)
async def login(
    payload: LoginRequest,
    response: Response,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    username = payload.username.strip().lower()
    ip = request.client.host if request.client else "unknown"

    # Docker NAT can make every phone look like the same gateway IP, so keep
    # the IP limit generous and enforce the tighter limit per username.
    check(f"login:ip:{ip}", 20)
    check(f"login:user:{username}", 5)

    user = await db.scalar(select(User).where(func.lower(User.username) == username))
    if not user or not verify_password(payload.password, user.password_hash):
        raise AppError("AUTH_INVALID_CREDENTIALS", 401, "账号或密码错误")
    if not user.is_active:
        raise AppError("AUTH_INVALID_CREDENTIALS", 401, "账号或密码错误")

    token = create_access_token(user.id, user.role)
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        max_age=settings.JWT_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    # Non-sensitive hint: lets the SPA avoid an expected 401 /auth/me request
    # when nobody is logged in. The real session cookie remains HttpOnly.
    response.set_cookie(
        key=HINT_COOKIE,
        value="1",
        max_age=settings.JWT_EXPIRE_MINUTES * 60,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return user


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    response.delete_cookie(key=settings.COOKIE_NAME, path="/")
    response.delete_cookie(key=HINT_COOKIE, path="/")
    return None


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser = Depends(get_current_user)) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
    )