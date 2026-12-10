"""Open-Core extension protocol for decoupling SaaS features from the OSS core.

In open-source self-hosted deployments (default, ``DEPLOYMENT_EDITION=oss``):
- ``NoAuthProvider`` grants immediate local workbench access without login.
- ``UnlimitedQuotaProvider`` removes public free-trial limits.
- No marketing landing pages, analytics scripts, user center, WeChat routes,
  or admin operations console are mounted.

In hosted SaaS deployments (``DEPLOYMENT_EDITION=saas`` or via
``APP_EXTENSION_MODULE=package.module:create_extension``):
- A private SaaS extension (by default ``saas_private.extension:create_extension``)
  plugs in WeChat OAuth2 login, user center sync, quotas, ``/admin`` routes,
  and marketing pages without forking the core recognition engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import importlib
import inspect
import logging
from typing import Any, Protocol, runtime_checkable

from fastapi import FastAPI, Request

logger = logging.getLogger(__name__)


@dataclass
class LocalUser:
    """Minimal user identity shared across OSS and SaaS editions."""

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


LOCAL_DEFAULT_USER = LocalUser(
    user_id="local-user",
    openid="local-user",
    nickname="Local User",
    is_admin=True,
)


@runtime_checkable
class AuthProvider(Protocol):
    mode: str

    def get_current_user(self, request: Request) -> Any | None:
        ...

    def require_user(self, request: Request) -> Any:
        ...

    def is_sample_user(self, user: Any | None) -> bool:
        ...


@runtime_checkable
class QuotaProvider(Protocol):
    def check_submission(
        self,
        user: Any,
        *,
        is_sample_drawing: bool = False,
        context: dict[str, Any] | None = None,
    ) -> None:
        ...


class NoAuthProvider:
    """Default open-source auth provider: zero login friction for private deployment."""

    mode = "none"

    def __init__(self, default_user: Any | None = None) -> None:
        self._default_user = default_user or LOCAL_DEFAULT_USER

    def get_current_user(self, request: Request) -> Any | None:
        return self._default_user

    def require_user(self, request: Request) -> Any:
        return self._default_user

    def is_sample_user(self, user: Any | None) -> bool:
        return False


class UnlimitedQuotaProvider:
    """Default open-source quota provider: no daily/active job caps."""

    def check_submission(
        self,
        user: Any,
        *,
        is_sample_drawing: bool = False,
        context: dict[str, Any] | None = None,
    ) -> None:
        return None


@dataclass
class AppExtension:
    """Container for optional SaaS or enterprise hooks."""

    name: str = "oss-core"
    edition: str = "oss"
    auth_provider: AuthProvider = field(default_factory=NoAuthProvider)
    quota_provider: QuotaProvider = field(default_factory=UnlimitedQuotaProvider)
    enable_marketing_pages: bool = False
    enable_wechat_auth: bool = False
    enable_admin_panel: bool = False
    enable_analytics: bool = False
    analytics_script_url: str | None = None
    extra_config: dict[str, Any] = field(default_factory=dict)

    def on_startup(self) -> None:
        """Optional startup initialization hook for extension stores."""
        return None

    def mount_routes(self, app: FastAPI) -> None:
        """Override or attach custom routes in SaaS/enterprise extensions."""
        return None


def _instantiate_extension(factory: Any, default_user: Any | None) -> Any:
    if not callable(factory):
        return factory
    try:
        sig = inspect.signature(factory)
        if "default_user" in sig.parameters:
            return factory(default_user=default_user)
    except (TypeError, ValueError):
        pass
    return factory()


def _import_extension(module_spec: str, default_user: Any | None) -> AppExtension | None:
    module_name, _, attr_name = module_spec.partition(":")
    attr_name = attr_name or "create_extension"
    module = importlib.import_module(module_name.strip())
    factory = getattr(module, attr_name.strip())
    ext = _instantiate_extension(factory, default_user)
    if isinstance(ext, AppExtension):
        return ext
    logger.warning("Extension %s did not return AppExtension; falling back to OSS core.", module_spec)
    return None


def load_extension(
    *,
    edition: str = "oss",
    module_spec: str = "",
    default_user: Any | None = None,
) -> AppExtension:
    """Load configured extension module or return default OSS core descriptor."""
    normalized_edition = (edition or "oss").strip().lower()
    effective_spec = (module_spec or "").strip()
    if not effective_spec and normalized_edition == "saas":
        effective_spec = "saas_private.extension:create_extension"

    if effective_spec:
        try:
            ext = _import_extension(effective_spec, default_user)
            if ext is not None:
                return ext
        except ImportError as exc:
            logger.warning(
                "SaaS/enterprise extension %s is not installed (%s); running OSS core.",
                effective_spec,
                exc,
            )
        except Exception as exc:
            logger.warning("Failed to load extension %s (%s); falling back to OSS core.", effective_spec, exc)

    return AppExtension(
        name="oss-core",
        edition="oss",
        auth_provider=NoAuthProvider(default_user),
        quota_provider=UnlimitedQuotaProvider(),
        enable_marketing_pages=False,
        enable_wechat_auth=False,
        enable_admin_panel=False,
        enable_analytics=False,
        analytics_script_url=None,
    )
