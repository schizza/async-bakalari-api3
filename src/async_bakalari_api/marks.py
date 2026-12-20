"""Module to handle marks from Bakalari."""

import asyncio
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from datetime import datetime
import logging
import re
from typing import Any, Literal, TypedDict, overload

from dateutil import parser

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)


@dataclass
class MarkOptionsBase:
    """Mark options base."""

    id: str
    abbr: str
    text: str


class MarkOptionsRegistry:
    """Mark options registry."""

    def __init__(self):
        """Initialize MarkOptionsRegistry."""

        self._data: dict[str, MarkOptionsBase] = {}
        self._index: set = set()

    def append(self, marksoptions: MarkOptionsBase):
        """Set mark options."""
        if marksoptions.id not in self._index:
            self._data[marksoptions.id] = marksoptions
            self._index.add(marksoptions.id)

    def get(self, id: str) -> MarkOptionsBase | None:
        """Get mark options."""
        return self._data.get(id, None)

    def __repr__(self) -> str:
        """Representation of MarkOptionsRegistry."""

        items = ", ".join(
            f"(id={mo.id!r}, abbr={mo.abbr!r}, text={mo.text!r})"
            for mo in self._data.values()
        )
        return f"<MarkOptionsRegistry {items}>"

    def __str__(self) -> str:
        """Return string representation of data."""
        return "\n".join(
            f"id: {idx} abbrev: {self._data[idx].abbr} text: {self._data[idx].text}"
            for idx in self._index
        )


class MarkOptions(MarkOptionsRegistry):
    """Mark options."""

    def __init__(self):
        """Initialize MarkOptions."""
        self.registry = MarkOptionsRegistry()

    def append(self, marksoptions: MarkOptionsBase):
        """Append mark options."""
        self.registry.append(marksoptions=marksoptions)

    def __str__(self) -> str:
        """Return string representation of data."""
        return f"{self.registry}"

    def __getitem__(self, key: str) -> MarkOptionsBase | None:
        """Get mark options."""
        return self.registry.get(key)

    def __format__(self, format_spec: str) -> str:
        """Format string representation of data."""
        return self.__str__()


@dataclass
class MarksBase:
    """Marks base."""

    id: str
    date: datetime
    caption: str
    theme: str | None
    marktext: MarkOptionsBase | None
    teacher: str | None
    subject_id: str
    is_new: bool
    is_points: bool
    points_text: str | None
    max_points: int | None
    confirmed: bool
    weight: int | None = None

    def __str__(self) -> str:
        """Return string representation of data."""

        return (
            f"theme: {(self.theme or '').rstrip('\n')}: {' ' * 5}{(self.marktext.text if self.marktext else '')}\n"
            f"date: {self.date.date()}\n"
            f"id: {self.id}\n"
            f"is_new: {self.is_new}\n"
            f"is_points: {self.is_points}\n"
            f"points_text: {self.points_text}\n"
            f"max_points: {self.max_points}\n"
            f"confirmed: {self.confirmed}\n\n"
        )


class MarksRegistry:
    """Marks registry."""

    def __init__(self):
        """Initialize MarksRegistry."""

        self._data: dict[str, MarksBase] = {}
        self._index: set = set()

    def append(self, marks: MarksBase):
        """Set marks."""
        if marks.id not in self._index:
            self._data[marks.id] = marks
            self._index.add(marks.id)

    def find_new_marks(self) -> list[MarksBase]:
        """Find new marks."""

        return [mark for mark in self._data.values() if mark.is_new]

    def find_unconfirmed_marks(self) -> list[MarksBase]:
        """Find unconfirmed marks."""

        return [mark for mark in self._data.values() if not mark.confirmed]

    @overload
    def get_marks_by_date(
        self, *, date: datetime, date_to: datetime
    ) -> list[MarksBase]: ...
    @overload
    def get_marks_by_date(self, *, date: datetime) -> list[MarksBase]: ...
    @overload
    def get_marks_by_date(
        self, *, subject_id: str, date: datetime, date_to: datetime
    ) -> list[MarksBase]: ...
    @overload
    def get_marks_by_date(
        self, *, subject_id: str, date: datetime
    ) -> list[MarksBase]: ...

    def get_marks_by_date(
        self,
        *,
        subject_id: str | None = None,
        date: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[MarksBase]:
        """Get marks by date or date range. Or for subject by date or date range."""
        if date is None:
            return []

        start = date.date()
        end = date_to.date() if date_to is not None else start

        if subject_id is not None:
            return [
                mark
                for mark in self._data.values()
                if mark.subject_id == subject_id and start <= mark.date.date() <= end
            ]

        return [
            mark for mark in self._data.values() if start <= mark.date.date() <= end
        ]

    def get(self, id: str) -> MarksBase | None:
        """Get marks."""
        return self._data.get(id, None)

    def __repr__(self) -> str:
        """Representation of MarksRegistry."""
        items = ", ".join(
            f"(id={data.id!r}, date={data.date!r}, caption={data.caption!r}, theme={data.theme!r}, marktext={data.marktext!r}, teacher={data.teacher!r}, subject_id={data.subject_id!r}, is_new={data.is_new!r}, is_points={data.is_points!r}, points_text={data.points_text!r}, max_points={data.max_points!r})"
            for data in self._data.values()
        )
        return f"<MarksRegistry {items}>"

    def __iter__(self):
        """Iterate over marks."""
        yield from self._data.values()

    def __str__(self) -> str:
        """Return string representation of data."""
        return "\n".join(
            f"id: {idx} date: {self._data[idx].date} caption: {self._data[idx].caption} theme: {self._data[idx].theme} marktext: {self._data[idx].marktext} teacher: {self._data[idx].teacher} subject_id: {self._data[idx].subject_id} is_new: {self._data[idx].is_new} is_points: {self._data[idx].is_points} points_text: {self._data[idx].points_text} max_points: {self._data[idx].max_points}"
            for idx in self._index
        )


class SubjectsBase:
    """Subjects base."""

    id: str
    abbr: str
    name: str
    average_text: str
    points_only: bool
    marks: MarksRegistry

    def __init__(
        self, *, id: str, abbr: str, name: str, average_text: str, points_only: bool
    ) -> None:
        """Initialize SubjectsBase."""
        self.marks = MarksRegistry()
        self._data: dict[str, Any] = {}

        _setter = object.__setattr__
        _setter(self, "id", id)
        _setter(self, "abbr", abbr)
        _setter(self, "average_text", average_text)
        _setter(self, "points_only", points_only)
        _setter(self, "name", name)

    def __repr__(self) -> str:
        """Representation of SubjectsBase."""
        return f"<SubjectsBase id={self.id} abbr={self.abbr} name={self.name}>"

    def __str__(self) -> str:
        """Return string representation of data."""
        return (
            f"name: {self.name}\n"
            f"id: {self.id}\n"
            f"abbr: {self.abbr}\n"
            f"Average: {self.average_text}\n"
            f"points_only: {self.points_only}\n"
            f"----\n"
        )


class SubjectsRegistry:
    """Subjects registry."""

    def __init__(self):
        """Initialize SubjectsRegistry."""

        self._subjects: dict[str, SubjectsBase] = {}
        self._index: set = set()

    def append_subject(self, subjects: SubjectsBase):
        """Set subjects."""
        if subjects.id not in self._index:
            self._subjects[subjects.id] = subjects
            self._index.add(subjects.id)

    def append_marks(self, marks: MarksBase):
        """Set marks."""
        subject = self._subjects.get(marks.subject_id)
        if subject:
            subject.marks.append(marks)
        else:
            log.warning(f"Subject {marks.subject_id} not found for mark {marks.id}")

    def get_subject(self, id: str) -> SubjectsBase | None:
        """Get subjects."""
        return self._subjects.get(id, None)

    def get_marks(self, subject_id: str) -> MarksRegistry:
        """Get marks for subject."""

        return self._subjects[subject_id].marks

    def __repr__(self) -> str:
        """Representation of SubjectsRegistry."""
        items = ", ".join(
            f"(id={s.id!r}, abbr={s.abbr!r}, name={s.name!r})"
            for s in self._subjects.values()
        )
        return f"<SubjectsRegistry {items}>"

    def __str__(self) -> str:
        """Return string representation of data."""
        return "\n".join(
            f"id: {idx} abbr: {self._subjects[idx].abbr} name: {self._subjects[idx].name} average_text: {self._subjects[idx].average_text} points_only: {self._subjects[idx].points_only}"
            for idx in self._index
        )


@dataclass(slots=True, frozen=True)
class FlatMark:
    """Flat mark."""

    id: str
    date: datetime
    subject_id: str
    subject_abbr: str
    subject_name: str
    caption: str | None
    theme: str | None
    mark_text: str | None
    is_new: bool
    is_points: bool
    points_text: str | None
    max_points: int | None
    teacher: str | None
    confirmed: bool
    weight: int | None = None


@dataclass(frozen=True)
class PredictedMark:
    """A mark the student has not received yet, used by the what-if predictor.

    ``mark_text`` is the mark as the school writes it ("1", "2-", "A").
    ``weight`` is the weight the teacher would give it, ``max_points`` matters
    only for points based marks.
    """

    mark_text: str
    weight: int = 1
    max_points: int = 0


@dataclass(frozen=True)
class WhatIfMark:
    """One mark in the predictor response, existing or predicted (``id`` is None)."""

    id: str | None
    mark_text: str
    weight: int | None
    caption: str | None = None
    date: datetime | None = None
    is_points: bool = False
    points_text: str | None = None
    max_points: int | None = None

    @property
    def is_predicted(self) -> bool:
        """Return True for the marks that were only predicted."""
        return self.id is None

    def as_dict(self) -> dict[str, Any]:
        """Return the mark as a JSON-serialisable dict."""
        data = asdict(self)
        data["date"] = self.date.isoformat() if self.date else None
        data["is_predicted"] = self.is_predicted
        return data


@dataclass(frozen=True)
class WhatIfResult:
    """Result of the what-if predictor for one subject."""

    subject_id: str
    subject_abbr: str
    subject_name: str
    average_text: str
    average: float | None
    marks: list[WhatIfMark] = field(default_factory=list)
    points_only: bool = False
    prediction_enabled: bool = True
    temporary_mark: str = ""
    subject_note: str = ""
    temporary_mark_note: str = ""

    @property
    def predicted(self) -> list[WhatIfMark]:
        """Return only the predicted marks."""
        return [m for m in self.marks if m.is_predicted]

    def as_dict(self) -> dict[str, Any]:
        """Return the result as a JSON-serialisable dict."""
        data = asdict(self)
        data["marks"] = [m.as_dict() for m in self.marks]
        return data

    def format(self) -> str:
        """Return a human readable Czech summary."""
        lines = [f"{self.subject_name} ({self.subject_abbr})"]
        for m in self.marks:
            flag = "  (předpověď)" if m.is_predicted else ""
            weight = f" váha {m.weight}" if m.weight is not None else ""
            lines.append(f"  {m.mark_text:<4}{weight}{flag}")
        lines.append(f"průměr: {self.average_text.strip() or '-'}")
        return "\n".join(lines)

    def __str__(self) -> str:
        """Return the formatted result."""
        return self.format()


class FlatSnapshot(TypedDict):
    """Flat snapshot."""

    subjects: dict[str, dict[str, Any]]
    marks_grouped: dict[str, list[dict[str, Any]]]
    marks_flat: list[dict[str, Any]]


class Marks:
    """Marks class."""

    def __init__(self, bakalari: Bakalari):
        """Initialize Marks."""
        self.bakalari = bakalari
        self.marksoptions = MarkOptions()
        self.subjects = SubjectsRegistry()

    def _mark_to_flat(self, subj: SubjectsBase, mark: MarksBase) -> FlatMark:
        """Convert mark to flat mark."""

        return FlatMark(
            id=mark.id,
            date=mark.date,
            subject_id=mark.subject_id,
            subject_abbr=subj.abbr,
            subject_name=subj.name,
            caption=mark.caption,
            theme=(mark.theme or "").strip() if mark.theme else None,
            mark_text=(mark.marktext.text if mark.marktext else None),
            is_new=mark.is_new,
            is_points=mark.is_points,
            points_text=mark.points_text,
            max_points=mark.max_points,
            teacher=mark.teacher,
            confirmed=mark.confirmed,
            weight=mark.weight,
        )

    def _flat_to_dict(self, fm: FlatMark) -> dict[str, Any]:
        """Convert flat mark to dictionary."""

        d = asdict(fm)
        d["date"] = fm.date.isoformat()
        return d

    async def _parse_marks_options(self, options: list[dict[str, str]] | None):
        """Parse mark options."""
        for option in options or []:
            self.marksoptions.append(
                marksoptions=MarkOptionsBase(
                    id=option.get("Id") or "",
                    abbr=option.get("Abbrev") or "",
                    text=option.get("Name") or "",
                )
            )

    async def _parse_subjects(self, subjects: dict[str, Any]):
        """Parse subjects."""

        subj = subjects.get("Subject") or {}
        self.subjects.append_subject(
            subjects=SubjectsBase(
                id=subj.get("Id") or "",
                abbr=subj.get("Abbrev") or "",
                name=subj.get("Name") or "",
                average_text=subjects.get("AverageText") or "",
                points_only=bool(subjects.get("PointsOnly") or False),
            )
        )
        for mark in subjects.get("Marks") or []:
            raw_mt_id = mark.get("MarkText")
            lookup_id = raw_mt_id if raw_mt_id is not None else ""
            opt = self.marksoptions[lookup_id]
            if opt is None:
                log.warning(
                    f"MarkOptions not found for MarkText={raw_mt_id!r}; using placeholder"
                )
                palaceholder_id = raw_mt_id if raw_mt_id is not None else ""
                opt = MarkOptionsBase(
                    id=palaceholder_id, abbr=palaceholder_id, text=palaceholder_id
                )
            mark_date_raw = mark.get("MarkDate")
            try:
                mark_date = parser.parse(mark_date_raw) if mark_date_raw else None
            except (ValueError, TypeError) as exc:
                log.warning(
                    "Invalid MarkDate=%r: %s; skipping mark", mark_date_raw, exc
                )
                continue
            if mark_date is None:
                log.warning("Missing MarkDate for mark id=%r; skipping", mark.get("Id"))
                continue

            self.subjects.append_marks(
                marks=MarksBase(
                    id=mark.get("Id") or "",
                    date=mark_date,
                    caption=mark.get("Caption") or "",
                    theme=mark.get("Theme"),
                    marktext=opt,
                    teacher=mark.get("Teacher"),
                    subject_id=mark.get("SubjectId") or "",
                    is_new=mark.get("IsNew"),
                    is_points=mark.get("IsPoints"),
                    points_text=mark.get("PointsText"),
                    max_points=mark.get("MaxPoints"),
                    confirmed=mark.get("MarkConfirmationState") == "Confirmed",
                    weight=_as_optional_int(mark.get("Weight")),
                )
            )

    async def fetch_marks(self):
        """Fetch marks from Bakalari."""
        response: Any = await self.bakalari.send_auth_request(EndPoint.MARKS)

        if not isinstance(response, dict):
            log.warning("fetch_marks: unexpected response type %s", type(response))
            return

        raw_options = response.get("MarkOptions")
        options: list[dict[str, str]] | None = (
            raw_options if isinstance(raw_options, list) else None
        )
        await self._parse_marks_options(options)

        raw_subjects = response.get("Subjects")
        subjects_list: list[dict[str, Any]] = (
            [s for s in raw_subjects if isinstance(s, dict)]
            if isinstance(raw_subjects, list)
            else []
        )

        tasks = [asyncio.create_task(self._parse_subjects(s)) for s in subjects_list]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for r in results:
            if isinstance(r, Exception):
                log.warning("fetch_marks: subject parse failed: %s", r)

    async def async_sign_marks(self, subjects: list[str]):
        """Mark all marks signed."""

        if not subjects or not isinstance(subjects, list or dict):
            log.error("Missing data or data is not list or dict. Aborting.")
            return

        response: Any = await self.bakalari.send_auth_request(
            EndPoint.SIGN_MARKS, json=subjects
        )
        return response

    async def count_new(self) -> int:
        """Return the server's count of new marks (endpoint ``marks/count-new``).

        The upstream documentation notes the server tends to report zero once
        the marks were shown in any client, so treat the value as a hint only.

        Raises:
            Ex.InvalidResponse: when the server does not return a number.

        """
        data = await self.bakalari.send_auth_request(EndPoint.MARKS_COUNT_NEW)
        if isinstance(data, bool) or not isinstance(data, int):
            raise Ex.InvalidResponse(
                f"Marks count endpoint returned {type(data).__name__}, expected a number"
            )
        return data

    async def what_if(
        self,
        subject_id: str,
        new_marks: Iterable[PredictedMark | tuple[str, int] | str],
    ) -> WhatIfResult:
        """Ask the server what the subject average would be with extra marks.

        The request body is the subject's current marks (as fetched by
        ``fetch_marks``) followed by the predicted ones with ``Id`` null, so
        call ``fetch_marks()`` first.
        Each item of ``new_marks`` is a ``PredictedMark``, a ``(mark_text,
        weight)`` tuple or a bare mark text with weight 1.

        Raises:
            ValueError: for an unknown subject or no predicted marks.
            Ex.BadRequestException: the school has the predictor disabled for
                the subject (the server answers 403).
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        subject = self.subjects.get_subject(subject_id)
        if subject is None:
            raise ValueError(
                f"Unknown subject {subject_id!r}, call fetch_marks() first"
            )

        predicted = [_as_predicted(item) for item in new_marks]
        if not predicted:
            raise ValueError("At least one predicted mark is required")

        body: list[dict[str, Any]] = [
            {
                "Id": mark.id,
                "MarkText": mark.marktext.text if mark.marktext else "",
                "Weight": mark.weight if mark.weight is not None else 1,
                "MaxPoints": mark.max_points or 0,
                "SubjectId": subject_id,
            }
            for mark in subject.marks
        ]
        body.extend(
            {
                "Id": None,
                "MarkText": item.mark_text,
                "Weight": item.weight,
                "MaxPoints": item.max_points,
                "SubjectId": subject_id,
            }
            for item in predicted
        )

        response: Any = await self.bakalari.send_auth_request(
            EndPoint.MARKS_WHAT_IF, json=body
        )
        if not isinstance(response, dict):
            raise Ex.InvalidResponse(
                f"What-if endpoint returned {type(response).__name__}, expected an object"
            )
        return self._parse_what_if(response, subject)

    def _parse_what_if(
        self, data: dict[str, Any], subject: SubjectsBase
    ) -> WhatIfResult:
        raw_subject = data.get("Subject")
        raw_subject = raw_subject if isinstance(raw_subject, dict) else {}
        marks: list[WhatIfMark] = []
        raw_marks = data.get("Marks")
        for raw in raw_marks if isinstance(raw_marks, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid what-if mark %r", raw)
                continue
            raw_date = raw.get("MarkDate")
            try:
                mark_date = (
                    parser.parse(raw_date) if isinstance(raw_date, str) else None
                )
            except (ValueError, OverflowError):
                mark_date = None
            marks.append(
                WhatIfMark(
                    id=raw.get("Id") or None,
                    mark_text=str(raw.get("MarkText") or ""),
                    weight=_as_optional_int(raw.get("Weight")),
                    caption=raw.get("Caption"),
                    date=mark_date,
                    is_points=bool(raw.get("IsPoints")),
                    points_text=raw.get("PointsText"),
                    max_points=_as_optional_int(raw.get("MaxPoints")),
                )
            )
        average_text = str(data.get("AverageText") or "")
        average = self.sanitize_number(average_text) if average_text.strip() else None
        return WhatIfResult(
            subject_id=str(raw_subject.get("Id") or subject.id),
            subject_abbr=str(raw_subject.get("Abbrev") or subject.abbr).strip(),
            subject_name=str(raw_subject.get("Name") or subject.name),
            average_text=average_text,
            average=average,
            marks=marks,
            points_only=bool(data.get("PointsOnly")),
            prediction_enabled=bool(data.get("MarkPredictionEnabled", True)),
            temporary_mark=str(data.get("TemporaryMark") or ""),
            subject_note=str(data.get("SubjectNote") or ""),
            temporary_mark_note=str(data.get("TemporaryMarkNote") or ""),
        )

    async def get_subjects(self) -> list[SubjectsBase]:
        """Get list subjects."""
        return list(self.subjects._subjects.values())

    async def get_marks_by_subject(self, subject_id: str) -> list[MarksBase]:
        """Get marks for subject."""
        subject = self.subjects.get_subject(subject_id)
        return list(subject.marks) if subject else []

    async def get_new_marks(self) -> list[SubjectsBase]:
        """Get new marks for subject."""

        new_marks: list[SubjectsBase] = []

        for subject in self.subjects._subjects.values():
            if len(found := subject.marks.find_new_marks()) != 0:
                new_marks.append(
                    SubjectsBase(
                        id=subject.id,
                        abbr=subject.abbr,
                        name=subject.name,
                        average_text=subject.average_text,
                        points_only=subject.points_only,
                    )
                )
                for mark in found:
                    new_marks[-1].marks.append(mark)
        return new_marks

    async def get_unconfirmed_marks(self) -> list[SubjectsBase]:
        """Get unconfirmed marks for subject."""

        unconfirmed_marks: list[SubjectsBase] = []

        for subject in self.subjects._subjects.values():
            if len(found := subject.marks.find_unconfirmed_marks()) != 0:
                unconfirmed_marks.append(
                    SubjectsBase(
                        id=subject.id,
                        abbr=subject.abbr,
                        name=subject.name,
                        average_text=subject.average_text,
                        points_only=subject.points_only,
                    )
                )
                for mark in found:
                    unconfirmed_marks[-1].marks.append(mark)
        return unconfirmed_marks

    async def get_marks_all(  # noqa: C901
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        subject_id: str | None = None,
    ) -> list[SubjectsBase]:
        """Get all marks grouped by subject. Optionally filter by date or date range and/or subject."""

        if not date_to:
            date_to = date_from

        results: list[SubjectsBase] = []

        if subject_id is not None:
            subject = self.subjects.get_subject(subject_id)
            if not subject:
                return results

            if date_from is None or date_to is None:
                marks = list(subject.marks)
            else:
                marks = subject.marks.get_marks_by_date(date=date_from, date_to=date_to)

            if marks:
                container = SubjectsBase(
                    id=subject.id,
                    abbr=subject.abbr,
                    name=subject.name,
                    average_text=subject.average_text,
                    points_only=subject.points_only,
                )
                for mark in marks:
                    container.marks.append(mark)
                results.append(container)
            return results

        for subject in self.subjects._subjects.values():
            if date_from is None or date_to is None:
                marks = list(subject.marks)
            else:
                marks = subject.marks.get_marks_by_date(date=date_from, date_to=date_to)

            if marks:
                container = SubjectsBase(
                    id=subject.id,
                    abbr=subject.abbr,
                    name=subject.name,
                    average_text=subject.average_text,
                    points_only=subject.points_only,
                )
                for mark in marks:
                    container.marks.append(mark)
                results.append(container)

        return results

    async def format_all_marks(
        self,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        subject_id: str | None = None,
    ) -> str:
        """Return a nicely formatted string of all marks, grouped by subject."""
        groups = await self.get_marks_all(
            date_from=date_from, date_to=date_to, subject_id=subject_id
        )
        lines: list[str] = []
        for subj in groups:
            header = f"{subj.name} ({subj.abbr}) | average: {subj.average_text} | points_only: {subj.points_only}"
            lines.append(header)
            lines.append("-" * len(header))
            for m in subj.marks:
                mark_text = m.marktext.text if m.marktext else ""
                caption = m.caption or ""
                line = f"  [{m.date.date()}] {caption} -> {mark_text}"
                if m.is_new:
                    line += " [NEW]"
                if not m.confirmed:
                    line += " [UNCONFIRMED]"
                lines.append(line)
                if m.theme:
                    lines.append(f"    theme: {m.theme.strip()}")
                if m.is_points:
                    pt = m.points_text or ""
                    if m.max_points is not None:
                        lines.append(f"    points: {pt} / {m.max_points}")
                    else:
                        lines.append(f"    points: {pt}")
            lines.append("")  # blank line between subjects
        return "\n".join(lines).rstrip()

    async def get_new_marks_by_date(
        self,
        date_from: datetime,
        date_to: datetime,
        subject_id: str | None = None,
    ) -> list[SubjectsBase]:
        """Get new marks by date or date range. Optionally for a specific subject."""

        new_marks: list[SubjectsBase] = []

        if subject_id is not None:
            subject = self.subjects.get_subject(subject_id)
            if not subject:
                return new_marks
            marks = [
                m
                for m in subject.marks.get_marks_by_date(
                    date=date_from, date_to=date_to
                )
                if m.is_new
            ]
            if marks:
                container = SubjectsBase(
                    id=subject.id,
                    abbr=subject.abbr,
                    name=subject.name,
                    average_text=subject.average_text,
                    points_only=subject.points_only,
                )
                for mark in marks:
                    container.marks.append(mark)
                new_marks.append(container)
            return new_marks

        for subject in self.subjects._subjects.values():
            marks = [
                m
                for m in subject.marks.get_marks_by_date(
                    date=date_from, date_to=date_to
                )
                if m.is_new
            ]
            if marks:
                container = SubjectsBase(
                    id=subject.id,
                    abbr=subject.abbr,
                    name=subject.name,
                    average_text=subject.average_text,
                    points_only=subject.points_only,
                )
                for mark in marks:
                    container.marks.append(mark)
                new_marks.append(container)

        return new_marks

    def get_subjects_map(self) -> dict[str, SubjectsBase]:
        """Return a dictionary mapping subject IDs to SubjectsBase objects."""

        return dict(self.subjects._subjects)

    def iter_grouped(
        self,
        *,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        subject_id: str | None = None,
        predicate: Callable[[MarksBase], bool] | None = None,
    ) -> Iterable[tuple[SubjectsBase, list[MarksBase]]]:
        """Iterace skupin (předmět -> známky) s volitelnými filtry."""

        if subject_id is not None:
            subj = self.subjects.get_subject(subject_id)
            if not subj:
                return []
            marks = (
                list(subj.marks)
                if date_from is None or date_to is None
                else subj.marks.get_marks_by_date(date=date_from, date_to=date_to)
            )
            if predicate:
                marks = [m for m in marks if predicate(m)]
            return [(subj, marks)]
        out: list[tuple[SubjectsBase, list[MarksBase]]] = []
        for subj in self.subjects._subjects.values():
            marks = (
                list(subj.marks)
                if date_from is None or date_to is None
                else subj.marks.get_marks_by_date(date=date_from, date_to=date_to)
            )
            if predicate:
                marks = [m for m in marks if predicate(m)]
            if marks:
                out.append((subj, marks))
        return out

    async def get_flat(
        self,
        *,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        subject_id: str | None = None,
        order: Literal["asc", "desc"] = "desc",
        predicate: Callable[[MarksBase], bool] | None = None,
    ) -> list[FlatMark]:
        """Return flat list of marks with merged subject metadata.

        Assumeed `fetch_marks()` has been called.
        """
        items: list[FlatMark] = []
        for subj, marks in self.iter_grouped(
            date_from=date_from,
            date_to=date_to,
            subject_id=subject_id,
            predicate=predicate,
        ):
            items.extend(self._mark_to_flat(subj, m) for m in marks)
        items.sort(key=lambda x: x.date, reverse=(order == "desc"))
        return items

    async def get_snapshot(
        self,
        *,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        subject_id: str | None = None,
        order: Literal["asc", "desc"] = "desc",
        predicate: Callable[[MarksBase], bool] | None = None,
        to_dict: bool = True,
    ) -> FlatSnapshot | dict[str, Any]:
        """Create compact snapshot.

        - subjects: {id: {abbr, name, average_text, points_only}}
        - marks_grouped: {subject_id: [flat_dict...]}
        - marks_flat: [flat_dict...]
        """
        subs = self.get_subjects_map()
        subjects_dict = {
            sid: {
                "id": sid,
                "abbr": s.abbr,
                "name": s.name,
                "average_text": s.average_text,
                "points_only": s.points_only,
            }
            for sid, s in subs.items()
        }

        grouped: dict[str, list[dict[str, Any]]] = {}
        flat: list[dict[str, Any] | FlatMark] = []

        for subj, marks in self.iter_grouped(
            date_from=date_from,
            date_to=date_to,
            subject_id=subject_id,
            predicate=predicate,
        ):
            arr = []
            for m in marks:
                fm: FlatMark = self._mark_to_flat(subj, m)
                d: dict[str, Any] | FlatMark = self._flat_to_dict(fm) if to_dict else fm
                arr.append(d)
                flat.append(d)

            # defaultně jsou marks v původním pořadí – seřadíme
            arr.sort(
                key=lambda it: it["date"] if to_dict else it.date.isoformat(),
                reverse=(order == "desc"),
            )
            grouped[subj.id] = arr

        if to_dict:
            flat.sort(key=lambda it: it["date"], reverse=(order == "desc"))  # pyright: ignore[reportIndexIssue]
        else:
            flat.sort(key=lambda it: it.date.isoformat(), reverse=(order == "desc"))  # pyright: ignore[reportAttributeAccessIssue]

        return {"subjects": subjects_dict, "marks_grouped": grouped, "marks_flat": flat}

    async def get_snapshot_for_school_year(
        self,
        *,
        school_year: tuple[datetime, datetime],
        order: Literal["asc", "desc"] = "desc",
    ) -> FlatSnapshot | dict[str, Any]:
        """Return a snapshot of marks for the school year starting from the given date."""

        start, end = school_year

        return await self.get_snapshot(date_from=start, date_to=end, order=order)

    async def diff_ids(
        self,
        previous_ids: set[str],
        *,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        subject_id: str | None = None,
        predicate: Callable[[MarksBase], bool] | None = None,
    ) -> tuple[set[str], list[FlatMark]]:
        """Detect changes across marks."""

        flat = await self.get_flat(
            date_from=date_from,
            date_to=date_to,
            subject_id=subject_id,
            predicate=predicate,
            order="desc",
        )
        curr_ids = {m.id for m in flat}
        new_ids = curr_ids - previous_ids
        new_items = [m for m in flat if m.id in new_ids]
        return new_ids, new_items

    async def get_all_marks_summary(self) -> dict[str, str]:
        """Return a summary of all marks."""

        all_marks_by_subject: list[SubjectsBase] = await self.get_marks_all()
        total_subjects: int = len(all_marks_by_subject)
        total_point_marks: int = 0
        total_non_point_marks: int = 0
        total_non_points_marks_to_avg: int = 0
        total_avg = 0
        subject_avg = 0

        for subject in all_marks_by_subject:
            subject_avg += self.sanitize_number(subject.average_text)

            for mark in subject.marks:
                if mark.is_points:
                    total_point_marks += 1
                else:
                    total_non_points_marks_to_avg = (  # we have to count just numeric grades, not grades with ABSENCE or ILLNESS
                        total_non_points_marks_to_avg + 1
                        if (self.sanitize_number(mark.marktext.text) != 0)
                        else total_non_points_marks_to_avg
                    )
                    total_non_point_marks += 1
                    total_avg += self.sanitize_number(mark.marktext.text)

        if total_non_points_marks_to_avg == 0:
            total_wavg = 0
        else:
            total_wavg = total_avg / total_non_points_marks_to_avg
        if total_subjects == 0:
            subject_avg = 0
        else:
            subject_avg: float = subject_avg / total_subjects

        return {
            "wavg": str(round(total_wavg, 2)),
            "avg": str(round(subject_avg, 2)),
            "subjects": str(total_subjects),
            "total_marks": str(total_point_marks + total_non_point_marks),
            "total_point_marks": str(total_point_marks),
            "total_non_point_marks": str(total_non_point_marks),
        }

    def sanitize_number(self, number: str) -> float:
        """Sanitizes a number string and returns a float.

        Tolerates None / non-string inputs.
        """

        if not number:
            return 0.0
        match = re.search(r"\d+(?:[.,]\d+)?", number)
        if not match:
            return 0.0
        return round(float(match.group(0).replace(",", ".")), 2)


def _as_optional_int(value: Any) -> int | None:
    """Coerce an API number to int, ``None`` when missing or malformed."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_predicted(item: PredictedMark | tuple[str, int] | str) -> PredictedMark:
    """Normalise the accepted spellings of a predicted mark."""
    if isinstance(item, PredictedMark):
        return item
    if isinstance(item, tuple):
        mark_text, weight = item
        return PredictedMark(mark_text=str(mark_text), weight=int(weight))
    return PredictedMark(mark_text=str(item))
