"""Open-Core user identity contract.

The open-source edition runs with zero login friction (``NoAuthProvider``).
Proprietary authentication providers (such as WeChat OAuth2 in ``saas_private``)
plug in via ``app.extensions.AppExtension``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, Request

from app.config import JOB_DB_PATH


@dataclass
class CurrentUser:
    user_id: str
    unionid: str | None = None
    openid: str | None = None
    nickname: str | None = None
    avatar_url: str | None = None
    status: str = "active"
    daily_task_limit: int | None = None
    service_account_openid: str | None = None
    central_user_id: str | None = None
    central_synced_at: float | None = None
    is_admin: bool = False


def init_auth_store(db_path: Path = JOB_DB_PATH) -> None:
    """No-op in OSS core; SaaS auth extensions initialize their own tables."""
    return None


def current_user(request: Request) -> CurrentUser | None:
    """No session user in OSS core."""
    return None


def require_user(request: Request) -> CurrentUser:
    """Reject unauthenticated requests when AUTH_REQUIRED is enabled without an auth extension."""
    raise HTTPException(status_code=401, detail="Authentication required.")
