"""Module for working with Homeworks (domácí úkoly) using Bakalari API v3."""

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
class HomeworkEntity:
    """Represents a class, group, subject or teacher of a homework."""

    id: str
    abbrev: str
    name: str


@dataclass(frozen=True)
class HomeworkAttachment:
    """Represents a homework attachment."""

    id: str
    name: str
    type: str | None = None
    size: int | None = None


@dataclass(frozen=True)
class Homework:
    """Represents one homework."""

    id: str
    date_start: datetime | None
    date_end: datetime | None
    content: str
    notice: str
    # `finished` is the student's own mark. `done` and `closed` are set by the teacher.
    finished: bool
    done: bool
    closed: bool
    electronic: bool
    hour: int | None
    school_class: HomeworkEntity | None
    group: HomeworkEntity | None
    subject: HomeworkEntity | None
    teacher: HomeworkEntity | None
    attachments: list[HomeworkAttachment] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        """Return homework as a JSON-serializable dict."""
        data = asdict(self)
        data["date_start"] = self.date_start.isoformat() if self.date_start else None
        data["date_end"] = self.date_end.isoformat() if self.date_end else None
        return data

    def __str__(self) -> str:
        """Return string representation of homework."""
        subject = self.subject.name if self.subject else ""
        teacher = self.teacher.name if self.teacher else ""
        start = self.date_start.date() if self.date_start else ""
        end = self.date_end.date() if self.date_end else ""
        lines = [
            f"Úkol id: {self.id}",
            f"předmět: {subject}",
            f"učitel: {teacher}",
            f"zadáno: {start}",
            f"odevzdat: {end}",
            f"text: {self.content}",
        ]
        if self.notice:
            lines.append(f"poznámka: {self.notice}")
        lines.append(f"hotovo: {self.finished}")
        if self.attachments:
            lines.append(
                "přílohy: " + ", ".join(f"{a.id} ({a.name})" for a in self.attachments)
            )
        return "\n".join(lines) + "\n"


class HomeworkList(list[Homework]):
    """List of homeworks with lookup helpers."""

    def __str__(self) -> str:
        """Return string representation of all homeworks."""
        return "\n".join(str(hw) for hw in self)

    def json(self) -> list[dict[str, Any]]:
        """Return JSON-serializable representation of homeworks."""
        return [hw.as_dict() for hw in self]

    def get_homework_by_id(self, id: str) -> Homework | None:
        """Get homework by id."""
        for hw in self:
            if hw.id == id:
                return hw
        return None

    def get_unfinished(self) -> list[Homework]:
        """Get homeworks the student has not marked as finished.

        The result includes homeworks that are done or closed by the teacher,
        so it can be longer than `Homeworks.count_actual`.
        """
        return [hw for hw in self if not hw.finished]

    def get_homeworks_by_subject(self, subject: str) -> list[Homework]:
        """Get homeworks by subject id or abbreviation."""
        return [
            hw
            for hw in self
            if hw.subject and subject in (hw.subject.id, hw.subject.abbrev)
        ]

    def get_homeworks_by_date(
        self, from_date: datetime | date, to_date: datetime | date | None = None
    ) -> list[Homework]:
        """Get homeworks by due date.

        If `to_date` is set, returns homeworks due from `from_date` to `to_date`
        inclusive.
        """
        if isinstance(from_date, datetime):
            from_date = from_date.date()
        if not to_date:
            to_date = from_date
        elif isinstance(to_date, datetime):
            to_date = to_date.date()

        if to_date < from_date:
            raise ValueError("`to_date` must be after or equal to `from_date`")

        return [
            hw
            for hw in self
            if hw.date_end and from_date <= hw.date_end.date() <= to_date
        ]


class Homeworks:
    """Client for fetching and parsing homework endpoints."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize Homeworks client."""
        self.bakalari: Bakalari = bakalari
        self.homeworks: HomeworkList = HomeworkList()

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

    async def fetch_homeworks(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
    ) -> HomeworkList:
        """Fetch homeworks.

        The server returns homeworks assigned or due between `from_date` and
        `to_date`. It defaults to 14 days back and 1 day ahead.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        params: dict[str, str] = {}
        if from_date is not None:
            params["from"] = _format_date(from_date)
        if to_date is not None:
            params["to"] = _format_date(to_date)

        log.debug(f"Fetching homeworks params={params}")
        data = await self.bakalari.send_auth_request(
            request_endpoint=EndPoint.HOMEWORKS,
            params=params or None,
        )

        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Homeworks endpoint returned {type(data).__name__}, expected an object"
            )

        self.homeworks = self._parse_homeworks(data)
        return self.homeworks

    async def count_actual(self) -> int:
        """Return the server's count of homeworks still to be done.

        On real data the count matches homeworks with both `Done` and
        `Finished` false. `HomeworkList.get_unfinished` checks `Finished`
        only, so it can return more homeworks than this count.

        Raises:
            Ex.InvalidResponse: when the server does not return a number.

        """
        data = await self.bakalari.send_auth_request(EndPoint.HOMEWORKS_COUNT_ACTUAL)
        if isinstance(data, bool) or not isinstance(data, int):
            raise Ex.InvalidResponse(
                f"Homeworks count endpoint returned {type(data).__name__}, "
                "expected a number"
            )
        return data

    async def set_finished(self, id: str, finished: bool = True) -> bool:
        """Mark homework as finished or unfinished by the student.

        Errors are raised by the API client, so a response that is not an
        explicit ``false`` means the server accepted the change. That covers
        the documented ``true`` body as well as an empty ``204 No Content``.

        Returns:
            True when the server accepts the change, False when it refuses it.

        """
        state = "true" if finished else "false"
        result = await self.bakalari.send_auth_request(
            EndPoint.HOMEWORKS_STUDENT_DONE,
            extend=f"/{quote(id, safe='')}/student-done/{state}",
        )
        return result is not False

    async def get_attachment(self, id: str) -> tuple[str, bytes] | bool:
        """Download homework attachment.

        Returns:
            Tuple of filename and file data, or False on error.

        """
        try:
            # The Komens attachment endpoint also serves homework attachments
            filename, filedata = await self.bakalari.send_auth_request(
                EndPoint.KOMENS_ATTACHMENT, extend=f"/{quote(id, safe='')}"
            )
        except Exception as ex:
            log.error(f"Exception: {ex} has occurred.")
            return False

        return filename, filedata

    def _parse_homeworks(self, data: dict[str, Any]) -> HomeworkList:
        """Parse homeworks JSON payload."""
        result = HomeworkList()
        for hw in data.get("Homeworks", []) or []:
            try:
                result.append(self._parse_homework(hw))
            except Exception as ex:
                log.warning(f"Skipping invalid homework entry {hw!r}: {ex}")
        return result

    @staticmethod
    def _parse_homework(hw: dict[str, Any]) -> Homework:
        """Parse one homework entry, raise ValueError when it has no ID."""
        hw_id = hw.get("ID")
        if hw_id is None or hw_id == "":
            raise ValueError("Homework has no ID")
        return Homework(
            id=str(hw_id),
            date_start=_parse_datetime(hw.get("DateStart")),
            date_end=_parse_datetime(hw.get("DateEnd")),
            content=str(hw.get("Content") or ""),
            notice=str(hw.get("Notice") or ""),
            finished=bool(hw.get("Finished")),
            done=bool(hw.get("Done")),
            closed=bool(hw.get("Closed")),
            electronic=bool(hw.get("Electronic")),
            hour=int(hw["Hour"]) if hw.get("Hour") is not None else None,
            school_class=_parse_entity(hw.get("Class")),
            group=_parse_entity(hw.get("Group")),
            subject=_parse_entity(hw.get("Subject")),
            teacher=_parse_entity(hw.get("Teacher")),
            attachments=[
                HomeworkAttachment(
                    id=str(a.get("Id") or ""),
                    name=str(a.get("Name") or ""),
                    type=a.get("Type"),
                    size=int(a["Size"]) if a.get("Size") is not None else None,
                )
                for a in hw.get("Attachments") or []
            ],
        )


def _format_date(value: datetime | date) -> str:
    """Format a date as the `YYYY-MM-DD` string the API expects."""
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime("%Y-%m-%d")


def _parse_datetime(value: str | None) -> datetime | None:
    """Parse an API datetime string, `None` when it is missing or empty."""
    return dt_parser.parse(value) if value else None


def _parse_entity(value: dict[str, Any] | None) -> HomeworkEntity | None:
    """Parse a class, group, subject or teacher, `None` when it is missing."""
    if not value:
        return None
    return HomeworkEntity(
        id=str(value.get("Id") or "").strip(),
        abbrev=str(value.get("Abbrev") or ""),
        name=str(value.get("Name") or ""),
    )
