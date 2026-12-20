"""Module for working with subjects and lesson themes using Bakalari API v3.

``GET /api/3/subjects`` returns the subjects of the logged-in student together
with the contact details of the teacher who teaches each of them.
``GET /api/3/subjects/themes/{subject_id}`` returns the themes of every lesson
taught in one subject during the current school year.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
import logging
from types import TracebackType
from typing import Any, Self
from urllib.parse import quote

from dateutil import parser as dt_parser

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Teacher:
    """Teacher of a subject with the contact details the school publishes.

    Fields the school does not publish are empty strings.
    """

    id: str
    name: str = ""
    abbrev: str = ""
    email: str = ""
    web: str = ""
    school_phone: str = ""
    home_phone: str = ""
    mobile_phone: str = ""

    @property
    def label(self) -> str:
        """Human readable label: name, abbreviation or id, whichever is set."""
        return self.name.strip() or self.abbrev.strip() or self.id

    @property
    def phones(self) -> list[str]:
        """Non-empty phone numbers in the order school, mobile, home."""
        return [p for p in (self.school_phone, self.mobile_phone, self.home_phone) if p]


@dataclass(frozen=True)
class Subject:
    """One subject of the student."""

    id: str
    name: str = ""
    abbrev: str = ""
    teacher: Teacher | None = None

    def as_dict(self) -> dict[str, Any]:
        """Return the subject as a JSON-serialisable dict."""
        return asdict(self)

    def __str__(self) -> str:
        """Return a human readable description of the subject."""
        lines = [
            f"Předmět id: {self.id}",
            f"název: {self.name}",
            f"zkratka: {self.abbrev}",
        ]
        if self.teacher:
            lines.append(f"učitel: {self.teacher.label}")
            if self.teacher.email:
                lines.append(f"e-mail: {self.teacher.email}")
            if self.teacher.phones:
                lines.append(f"telefon: {', '.join(self.teacher.phones)}")
            if self.teacher.web:
                lines.append(f"web: {self.teacher.web}")
        return "\n".join(lines) + "\n"


class SubjectList(list[Subject]):
    """List of subjects with lookup helpers."""

    def __str__(self) -> str:
        """Return string representation of all subjects."""
        return "\n".join(str(s) for s in self)

    def json(self) -> list[dict[str, Any]]:
        """Return JSON-serialisable representation of the subjects."""
        return [s.as_dict() for s in self]

    def get_by_id(self, id: str) -> Subject | None:
        """Return the subject with the given id."""
        for subject in self:
            if subject.id == id:
                return subject
        return None

    def get_by_abbrev(self, abbrev: str) -> Subject | None:
        """Return the subject with the given abbreviation (case insensitive)."""
        wanted = abbrev.casefold()
        for subject in self:
            if subject.abbrev.casefold() == wanted:
                return subject
        return None


@dataclass(frozen=True)
class Theme:
    """Theme of one lesson."""

    date: date
    theme: str = ""
    note: str = ""
    hour_caption: str = ""
    lesson_label: str = ""

    def as_dict(self) -> dict[str, Any]:
        """Return the theme as a JSON-serialisable dict."""
        return {**asdict(self), "date": self.date.isoformat()}

    def __str__(self) -> str:
        """Return a human readable one-line description of the theme."""
        parts = [self.date.isoformat(), self.hour_caption, self.theme]
        if self.note:
            parts.append(f"({self.note})")
        return "  ".join(p for p in parts if p)


class ThemeList(list[Theme]):
    """List of lesson themes sorted oldest first, with lookup helpers."""

    def __str__(self) -> str:
        """Return string representation of all themes."""
        return "\n".join(str(t) for t in self)

    def json(self) -> list[dict[str, Any]]:
        """Return JSON-serialisable representation of the themes."""
        return [t.as_dict() for t in self]

    def on_date(self, day: date | datetime) -> list[Theme]:
        """Return themes taught on the given calendar day."""
        if isinstance(day, datetime):
            day = day.date()
        return [t for t in self if t.date == day]

    def between(
        self, from_date: date | datetime, to_date: date | datetime | None = None
    ) -> list[Theme]:
        """Return themes within the inclusive day range."""
        start = from_date.date() if isinstance(from_date, datetime) else from_date
        if to_date is None:
            end = start
        else:
            end = to_date.date() if isinstance(to_date, datetime) else to_date
        if end < start:
            raise ValueError("`to_date` must be after or equal to `from_date`")
        return [t for t in self if start <= t.date <= end]


@dataclass(frozen=True)
class SubjectEntity:
    """Subject reference returned with the themes."""

    id: str
    abbrev: str = ""
    name: str = ""


@dataclass
class SubjectThemes:
    """Themes of one subject for the school year."""

    subject: SubjectEntity | None = None
    themes: ThemeList = field(default_factory=ThemeList)

    def as_dict(self) -> dict[str, Any]:
        """Return the themes as a JSON-serialisable dict."""
        return {
            "subject": asdict(self.subject) if self.subject else None,
            "themes": self.themes.json(),
        }

    def __str__(self) -> str:
        """Return a human readable listing of the themes."""
        head = self.subject.name or self.subject.abbrev if self.subject else ""
        lines = [f"Témata: {head}"] if head else []
        lines.extend(str(t) for t in self.themes)
        return "\n".join(lines)


class Subjects:
    """Client for fetching subjects and their lesson themes."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize Subjects client."""
        self.bakalari: Bakalari = bakalari
        self._last: SubjectList | None = None
        self._last_themes: dict[str, SubjectThemes] = {}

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

    async def fetch(self) -> SubjectList:
        """Fetch the subjects of the student.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug("Fetching subjects")
        data = await self.bakalari.send_auth_request(EndPoint.SUBJECTS)
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Subjects endpoint returned {type(data).__name__}, expected an object"
            )
        subjects = self.parse(data)
        self._last = subjects
        return subjects

    def get_last(self) -> SubjectList | None:
        """Return the last fetched subject list, if any."""
        return self._last

    async def fetch_themes(self, subject_id: str) -> SubjectThemes:
        """Fetch the lesson themes of one subject for the school year.

        The subject id is percent-encoded because ids may contain spaces.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug(f"Fetching themes for subject {subject_id!r}")
        data = await self.bakalari.send_auth_request(
            EndPoint.SUBJECT_THEMES, extend=f"/{quote(subject_id, safe='')}"
        )
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Themes endpoint returned {type(data).__name__}, expected an object"
            )
        themes = self.parse_themes(data)
        self._last_themes[subject_id] = themes
        return themes

    def get_last_themes(self, subject_id: str) -> SubjectThemes | None:
        """Return the last fetched themes of the given subject, if any."""
        return self._last_themes.get(subject_id)

    @staticmethod
    def parse(data: dict[str, Any]) -> SubjectList:
        """Parse the raw subjects payload into a ``SubjectList``.

        Entries without ``SubjectID`` are skipped with a warning.
        A teacher is attached only when the entry carries a ``TeacherID``.
        """
        subjects = SubjectList()
        raw_subjects = data.get("Subjects")
        for raw in raw_subjects if isinstance(raw_subjects, list) else []:
            if not isinstance(raw, dict) or not raw.get("SubjectID"):
                log.warning("Skipping invalid subject entry %r", raw)
                continue
            teacher = None
            if raw.get("TeacherID"):
                teacher = Teacher(
                    id=_as_str(raw.get("TeacherID")),
                    name=_as_str(raw.get("TeacherName")),
                    abbrev=_as_str(raw.get("TeacherAbbrev")),
                    email=_as_str(raw.get("TeacherEmail")),
                    web=_as_str(raw.get("TeacherWeb")),
                    school_phone=_as_str(raw.get("TeacherSchoolPhone")),
                    home_phone=_as_str(raw.get("TeacherHomePhone")),
                    mobile_phone=_as_str(raw.get("TeacherMobilePhone")),
                )
            subjects.append(
                Subject(
                    id=_as_str(raw.get("SubjectID")),
                    name=_as_str(raw.get("SubjectName")),
                    abbrev=_as_str(raw.get("SubjectAbbrev")),
                    teacher=teacher,
                )
            )
        return subjects

    @staticmethod
    def parse_themes(data: dict[str, Any]) -> SubjectThemes:
        """Parse the raw themes payload into ``SubjectThemes``.

        Themes without a parsable ``Date`` are skipped with a warning.
        Themes are sorted oldest first.
        """
        raw_subject = data.get("Subject")
        subject = None
        if isinstance(raw_subject, dict) and raw_subject.get("Id"):
            subject = SubjectEntity(
                id=_as_str(raw_subject.get("Id")),
                abbrev=_as_str(raw_subject.get("Abbrev")),
                name=_as_str(raw_subject.get("Name")),
            )

        themes = ThemeList()
        raw_themes = data.get("Themes")
        for raw in raw_themes if isinstance(raw_themes, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid theme entry %r", raw)
                continue
            day = _parse_date(raw.get("Date"))
            if day is None:
                log.warning("Skipping theme without valid date %r", raw)
                continue
            themes.append(
                Theme(
                    date=day,
                    theme=_as_str(raw.get("Theme")),
                    note=_as_str(raw.get("Note")),
                    hour_caption=_as_str(raw.get("HourCaption")),
                    lesson_label=_as_str(raw.get("LessonLabel")),
                )
            )
        themes.sort(key=lambda t: t.date)
        return SubjectThemes(subject=subject, themes=themes)


def _as_str(value: Any) -> str:
    return "" if value is None else str(value)


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return dt_parser.parse(value).date()
    except (ValueError, OverflowError):
        return None
