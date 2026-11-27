from __future__ import annotations

from dataclasses import dataclass
from typing import AsyncIterator

import jwt
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import SessionLocal
from app.errors import AppError
from app.models import User
from app.security import decode_token

settings = get_settings()


@dataclass(frozen=True)
class CurrentUser:
    id: str
    username: str
    display_name: str
    role: str


async def get_auth_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def get_current_user(
    request: Request,
    auth_db: AsyncSession = Depends(get_auth_db),
) -> CurrentUser:
    token = request.cookies.get(settings.COOKIE_NAME)
    if not token:
        raise AppError("AUTH_REQUIRED", 401, "请先登录")

    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise AppError("AUTH_REQUIRED", 401, "登录已过期，请重新登录") from None
    except jwt.InvalidTokenError:
        raise AppError("AUTH_REQUIRED", 401, "登录状态无效，请重新登录") from None

    user_id = payload.get("sub")
    if not user_id:
        raise AppError("AUTH_REQUIRED", 401, "登录状态无效，请重新登录")

    user = await auth_db.get(User, user_id)
    if not user or not user.is_active:
        raise AppError("AUTH_REQUIRED", 401, "账号不可用，请重新登录")

    return CurrentUser(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
    )


def require_role(*roles: str):
    async def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise AppError("FORBIDDEN", 403, "没有权限执行此操作")
        return user

    return dependency