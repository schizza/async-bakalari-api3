"""Module for working with the logged-in user using Bakalari API v3.

The endpoint ``GET /api/3/user`` describes the account: who is logged in, the
class of the student, the school and, most importantly, ``EnabledModules``
with the rights the school granted.
Clients can use the rights to decide which features to offer, for example
``ShowAbsencePercentage`` in the Absence module or ``ShowEvents``.

Three small related endpoints live here as well:

* ``GET /api/3/user/student-at-school`` - whether the student is present at
  school right now, a bare JSON boolean.
  The school server needs the access system module (``AccessSystem`` with the
  right ``CanShowStudentPresentAtSchool``), otherwise the request fails.
* ``GET /api/3/logintoken`` - a one-time token for logging into the web
  version of Bakalari (``/api/3/login/<token>?returnUrl=...``).
* ``GET /api/3/webmodule`` - web modules the school exposes to the apps.

Around the summer holidays the server may omit the semester and even the
modules, so every field is optional.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import logging
from types import TracebackType
from typing import Any, Self

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class UserClass:
    """Class of the student as the server reports it."""

    id: str
    abbrev: str
    name: str

    @property
    def label(self) -> str:
        """Human readable label: name, abbreviation or id, whichever is set."""
        return self.name.strip() or self.abbrev.strip() or self.id


@dataclass(frozen=True)
class EnabledModule:
    """One module the school enabled for the user together with its rights."""

    module: str
    rights: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class UserInfo:
    """Parsed response of the user endpoint."""

    user_uid: str = ""
    campaign_category_code: str = ""
    school_class: UserClass | None = None
    full_name: str = ""
    school_organization_name: str = ""
    school_type: str | None = None
    user_type: str = ""
    user_type_text: str = ""
    study_year: int | None = None
    enabled_modules: list[EnabledModule] = field(default_factory=list)

    @property
    def modules(self) -> dict[str, list[str]]:
        """Return the enabled modules as a mapping ``module -> rights``."""
        return {m.module: list(m.rights) for m in self.enabled_modules}

    def has_module(self, name: str) -> bool:
        """Return True when the school enabled the module (case-insensitive)."""
        wanted = name.casefold()
        return any(m.module.casefold() == wanted for m in self.enabled_modules)

    def has_right(self, module: str, right: str) -> bool:
        """Return True when the module is enabled and grants the right."""
        wanted_module = module.casefold()
        wanted_right = right.casefold()
        return any(
            m.module.casefold() == wanted_module
            and any(r.casefold() == wanted_right for r in m.rights)
            for m in self.enabled_modules
        )

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable snapshot of the user info."""
        data = asdict(self)
        data["modules"] = self.modules
        return data

    def __str__(self) -> str:
        """Return a human readable description of the user."""
        lines = [
            f"uživatel: {self.full_name}",
            f"typ: {self.user_type_text or self.user_type}",
            f"škola: {self.school_organization_name}",
        ]
        if self.school_class:
            lines.append(f"třída: {self.school_class.label}")
        if self.study_year is not None:
            lines.append(f"ročník: {self.study_year}")
        if self.enabled_modules:
            lines.append("moduly:")
            lines.extend(
                f"  {m.module}: {', '.join(m.rights)}" if m.rights else f"  {m.module}"
                for m in self.enabled_modules
            )
        return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class WebModule:
    """One web module of the school, a link into the web version of Bakalari."""

    icon_id: str | None
    url: str | None
    name: str | None
    submenu: Any = None


@dataclass(frozen=True)
class WebModules:
    """Parsed response of the webmodule endpoint."""

    modules: list[WebModule] = field(default_factory=list)
    dashboard: WebModule | None = None

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable snapshot."""
        return asdict(self)


class User:
    """Client for the user related endpoints."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize User client."""
        self.bakalari: Bakalari = bakalari
        self._last: UserInfo | None = None

    async def __aenter__(self) -> Self:
        """Support usage as an async context manager."""
        await self.bakalari.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close the underlying Bakalari session on context exit."""
        await self.bakalari.__aexit__(exc_type, exc, tb)

    async def fetch(self) -> UserInfo:
        """Fetch and parse the information about the logged-in user.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug("Fetching user info")
        data = await self.bakalari.send_auth_request(EndPoint.USER)
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"User endpoint returned {type(data).__name__}, expected an object"
            )
        info = self.parse(data)
        self._last = info
        return info

    def get_last(self) -> UserInfo | None:
        """Return the last fetched user info, if any."""
        return self._last

    async def student_at_school(self) -> bool:
        """Return whether the student is present at school right now.

        The school server must run the access system module; the user info then
        lists ``AccessSystem`` with the right ``CanShowStudentPresentAtSchool``.

        Raises:
            Ex.InvalidResponse: when the server does not return a boolean.

        """
        data = await self.bakalari.send_auth_request(EndPoint.USER_STUDENT_AT_SCHOOL)
        if not isinstance(data, bool):
            raise Ex.InvalidResponse(
                f"Student-at-school endpoint returned {type(data).__name__}, "
                "expected a boolean"
            )
        return data

    async def login_token(self) -> str:
        """Return a one-time token for logging into the web version of Bakalari.

        Use it as ``<server>/api/3/login/<token>?returnUrl=next/dash.aspx``.

        Raises:
            Ex.InvalidResponse: when the server does not return a non-empty string.

        """
        data = await self.bakalari.send_auth_request(EndPoint.LOGIN_TOKEN)
        if not isinstance(data, str) or not data.strip():
            raise Ex.InvalidResponse(
                f"Login token endpoint returned {type(data).__name__}, "
                "expected a non-empty string"
            )
        return data.strip()

    async def web_modules(self) -> WebModules:
        """Fetch the web modules the school exposes to the apps.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        data = await self.bakalari.send_auth_request(EndPoint.WEB_MODULES)
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Webmodule endpoint returned {type(data).__name__}, expected an object"
            )
        return self.parse_web_modules(data)

    @staticmethod
    def parse(data: dict[str, Any]) -> UserInfo:
        """Parse the raw user payload into a ``UserInfo``.

        Modules without a name are skipped with a warning, rights that are not
        strings are dropped.
        """
        modules: list[EnabledModule] = []
        raw_modules = data.get("EnabledModules")
        for raw in raw_modules if isinstance(raw_modules, list) else []:
            if not isinstance(raw, dict) or not raw.get("Module"):
                log.warning("Skipping invalid enabled module entry %r", raw)
                continue
            raw_rights = raw.get("Rights")
            rights = [
                r
                for r in (raw_rights if isinstance(raw_rights, list) else [])
                if isinstance(r, str)
            ]
            modules.append(EnabledModule(module=str(raw["Module"]), rights=rights))

        return UserInfo(
            user_uid=_as_str(data.get("UserUID")),
            campaign_category_code=_as_str(data.get("CampaignCategoryCode")),
            school_class=_parse_class(data.get("Class")),
            full_name=_as_str(data.get("FullName")),
            school_organization_name=_as_str(data.get("SchoolOrganizationName")),
            school_type=_as_optional_str(data.get("SchoolType")),
            user_type=_as_str(data.get("UserType")),
            user_type_text=_as_str(data.get("UserTypeText")),
            study_year=_as_optional_int(data.get("StudyYear")),
            enabled_modules=modules,
        )

    @staticmethod
    def parse_web_modules(data: dict[str, Any]) -> WebModules:
        """Parse the raw webmodule payload into ``WebModules``."""
        raw_modules = data.get("WebModules")
        modules = [
            module
            for item in (raw_modules if isinstance(raw_modules, list) else [])
            if (module := _parse_web_module(item)) is not None
        ]
        return WebModules(
            modules=modules, dashboard=_parse_web_module(data.get("Dashboard"))
        )


def _parse_class(raw: Any) -> UserClass | None:
    if not isinstance(raw, dict):
        return None
    return UserClass(
        id=_as_str(raw.get("Id")),
        abbrev=_as_str(raw.get("Abbrev")),
        name=_as_str(raw.get("Name")),
    )


def _parse_web_module(raw: Any) -> WebModule | None:
    if not isinstance(raw, dict):
        if raw is not None:
            log.warning("Skipping invalid web module entry %r", raw)
        return None
    return WebModule(
        icon_id=_as_optional_str(raw.get("IconId")),
        url=_as_optional_str(raw.get("Url")),
        name=_as_optional_str(raw.get("Name")),
        submenu=raw.get("SubMenu"),
    )


def _as_str(value: Any) -> str:
    return "" if value is None else str(value)


def _as_optional_str(value: Any) -> str | None:
    return None if value is None else str(value)


def _as_optional_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
