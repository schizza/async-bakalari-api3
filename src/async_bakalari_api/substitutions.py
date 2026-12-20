"""Module for working with timetable changes (suplování) using Bakalari API v3.

The endpoint ``GET /api/3/substitutions`` returns a flat list of changes in the
student's timetable: substitutions, cancelled and added lessons, room changes.
Without the ``from`` query parameter the server returns 14 days starting on
Monday of the current week, with it 14 days starting on that date.

The items carry the same fields as ``Change`` inside the timetable atoms, so
``change_type`` values are passed through from the API unchanged (for example
``Canceled``, ``Added``, ``Removed``, ``Substitution``, ``RoomChanged``).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
import logging
from types import TracebackType
from typing import Any, Self

from dateutil import parser as dt_parser

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)

_CANCELLED_TYPES = frozenset({"canceled", "cancelled", "removed"})


@dataclass(frozen=True)
class Substitution:
    """One change in the timetable."""

    day: date
    change_subject: str | None = None
    hours: str | None = None
    change_type: str | None = None
    description: str | None = None
    time: str | None = None
    type_abbrev: str | None = None
    type_name: str | None = None
    display_type: str | None = None
    begin_time: str | None = None
    end_time: str | None = None
    subject_abbrev: str | None = None
    class_abbrev: str | None = None
    group_abbrev: str | None = None
    room_abbrev: str | None = None

    @property
    def subject(self) -> str | None:
        """Return the subject of the lesson, whichever field the server filled."""
        return self.change_subject or self.subject_abbrev

    @property
    def is_cancelled(self) -> bool:
        """Return True when the lesson does not take place (Canceled or Removed)."""
        return (self.change_type or "").casefold() in _CANCELLED_TYPES

    def as_dict(self) -> dict[str, Any]:
        """Return the change as a JSON-serialisable dict."""
        data = asdict(self)
        data["day"] = self.day.isoformat()
        data["subject"] = self.subject
        data["is_cancelled"] = self.is_cancelled
        return data

    def __str__(self) -> str:
        """Return a human readable description of the change."""
        parts = [self.day.isoformat()]
        if self.hours:
            parts.append(self.hours)
        if self.time:
            parts.append(f"({self.time})")
        if self.subject:
            parts.append(self.subject)
        if self.room_abbrev:
            parts.append(f"uč. {self.room_abbrev}")
        if self.change_type:
            parts.append(f"[{self.change_type}]")
        if self.description:
            parts.append(self.description)
        if self.type_name:
            parts.append(f"- {self.type_name}")
        return " ".join(parts)


class SubstitutionList(list[Substitution]):
    """List of changes with lookup helpers, sorted by day."""

    def __str__(self) -> str:
        """Return string representation of all changes, one per line."""
        return "\n".join(str(item) for item in self)

    def json(self) -> list[dict[str, Any]]:
        """Return JSON-serialisable representation of the changes."""
        return [item.as_dict() for item in self]

    def on_date(self, day: date | datetime) -> list[Substitution]:
        """Return changes on the given calendar day."""
        if isinstance(day, datetime):
            day = day.date()
        return [item for item in self if item.day == day]

    def between(
        self, from_date: date | datetime, to_date: date | datetime | None = None
    ) -> list[Substitution]:
        """Return changes inside the inclusive day range."""
        start = from_date.date() if isinstance(from_date, datetime) else from_date
        if to_date is None:
            end = start
        else:
            end = to_date.date() if isinstance(to_date, datetime) else to_date
        if end < start:
            raise ValueError("`to_date` must be after or equal to `from_date`")
        return [item for item in self if start <= item.day <= end]

    def by_type(self, change_type: str) -> list[Substitution]:
        """Return changes whose ``change_type`` matches (case-insensitive)."""
        wanted = change_type.casefold()
        return [item for item in self if (item.change_type or "").casefold() == wanted]

    def cancelled(self) -> list[Substitution]:
        """Return only the changes where the lesson does not take place."""
        return [item for item in self if item.is_cancelled]


@dataclass
class SubstitutionReport:
    """Parsed response of the substitutions endpoint."""

    date_from: date | None = None
    date_to: date | None = None
    changes: SubstitutionList = field(default_factory=SubstitutionList)

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable snapshot of the report."""
        return {
            "date_from": self.date_from.isoformat() if self.date_from else None,
            "date_to": self.date_to.isoformat() if self.date_to else None,
            "changes": self.changes.json(),
        }

    def format(self) -> str:
        """Return a human readable summary grouped by day."""
        header = "změny v rozvrhu"
        if self.date_from and self.date_to:
            header += f" {self.date_from.isoformat()} - {self.date_to.isoformat()}"
        if not self.changes:
            return f"{header}: žádné\n"
        lines = [f"{header}:"]
        current: date | None = None
        for item in self.changes:
            if item.day != current:
                current = item.day
                lines.append(f"  {current.isoformat()}")
            detail = " ".join(
                part
                for part in (
                    item.hours,
                    f"({item.time})" if item.time else None,
                    item.change_subject,
                    f"[{item.change_type}]" if item.change_type else None,
                    item.description,
                )
                if part
            )
            lines.append(f"    {detail}")
        return "\n".join(lines) + "\n"


class Substitutions:
    """Client for fetching and parsing the substitutions endpoint."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize Substitutions client."""
        self.bakalari: Bakalari = bakalari
        self._last: SubstitutionReport | None = None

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

    async def fetch(
        self, from_date: date | datetime | None = None
    ) -> SubstitutionReport:
        """Fetch and parse the timetable changes.

        Args:
            from_date: first day of the 14-day window, Monday of this week when
                ``None``.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        params: dict[str, str] | None = None
        if from_date is not None:
            params = {"from": _format_date(from_date)}

        log.debug(f"Fetching substitutions params={params}")
        data = await self.bakalari.send_auth_request(
            request_endpoint=EndPoint.SUBSTITUTIONS, params=params
        )
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Substitutions endpoint returned {type(data).__name__}, "
                "expected an object"
            )
        report = self.parse(data)
        self._last = report
        return report

    def get_last(self) -> SubstitutionReport | None:
        """Return the last fetched report, if any."""
        return self._last

    @staticmethod
    def parse(data: dict[str, Any]) -> SubstitutionReport:
        """Parse the raw endpoint payload into a ``SubstitutionReport``.

        Changes without a parsable ``Day`` are skipped with a warning.
        Changes are sorted by day, keeping the server order within a day.
        """
        changes = SubstitutionList()
        raw_changes = data.get("Changes")
        for raw in raw_changes if isinstance(raw_changes, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid substitution entry %r", raw)
                continue
            day = _parse_date(raw.get("Day"))
            lesson = raw.get("ChangeLessonInfo")
            lesson = lesson if isinstance(lesson, dict) else {}
            if day is None:
                log.warning("Skipping substitution without valid day %r", raw)
                continue
            changes.append(
                Substitution(
                    day=day,
                    change_subject=_as_optional_str(raw.get("ChangeSubject")),
                    hours=_as_optional_str(raw.get("Hours")),
                    change_type=_as_optional_str(raw.get("ChangeType")),
                    description=_as_optional_str(raw.get("Description")),
                    time=_as_optional_str(raw.get("Time")),
                    type_abbrev=_as_optional_str(raw.get("TypeAbbrev")),
                    type_name=_as_optional_str(raw.get("TypeName")),
                    display_type=_as_optional_str(raw.get("ChangeDisplayType")),
                    begin_time=_as_optional_str(raw.get("BeginTime")),
                    end_time=_as_optional_str(raw.get("EndTime")),
                    subject_abbrev=_as_optional_str(lesson.get("SubjectAbbrev")),
                    class_abbrev=_as_optional_str(lesson.get("ClassAbbrev")),
                    group_abbrev=_as_optional_str(lesson.get("GroupAbbrev")),
                    room_abbrev=_as_optional_str(lesson.get("RoomAbbrev")),
                )
            )
        changes.sort(key=lambda item: item.day)
        return SubstitutionReport(
            date_from=_parse_date(data.get("From")),
            date_to=_parse_date(data.get("To")),
            changes=changes,
        )


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return dt_parser.parse(value).date()
    except (ValueError, OverflowError):
        return None


def _as_optional_str(value: Any) -> str | None:
    return None if value is None else str(value)


def _format_date(value: date | datetime) -> str:
    """Format a date as the ``YYYY-MM-DD`` string the API expects."""
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime("%Y-%m-%d")
