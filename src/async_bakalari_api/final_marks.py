"""Module for working with final marks (vysvědčení) using Bakalari API v3.

The endpoint ``GET /api/3/marks/final`` returns every certificate term
(``CertificateTerms``) since the start of the study.
Each term carries the final marks, the subjects they belong to and term level
information such as the school year, semester, achievement text, marks average
and absence counters.

The server sends the terms oldest first and this module keeps that order, so
``CertificateTerms.latest()`` is simply the last entry.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
import logging
from types import TracebackType
from typing import Any, Self

from dateutil import parser as dt_parser

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class FinalMark:
    """One final mark on a certificate."""

    id: str
    subject_id: str
    mark_text: str
    mark_date: datetime | None = None
    edit_date: datetime | None = None

    def as_dict(self) -> dict[str, Any]:
        """Return the mark as a JSON-serialisable dict."""
        return {
            "id": self.id,
            "subject_id": self.subject_id,
            "mark_text": self.mark_text,
            "mark_date": self.mark_date.isoformat() if self.mark_date else None,
            "edit_date": self.edit_date.isoformat() if self.edit_date else None,
        }


@dataclass(frozen=True)
class FinalSubject:
    """Subject referenced by final marks of one term."""

    id: str
    abbrev: str
    name: str

    @property
    def label(self) -> str:
        """Human readable label: name, abbreviation or id, whichever is set."""
        return self.name.strip() or self.abbrev.strip() or self.id


@dataclass(frozen=True)
class CertificateTerm:
    """One certificate term (half year) with its final marks.

    ``grade`` is the grade (ročník) the student attended, ``year_in_school``
    the year of study at the school, ``semester`` the half year (``"1"`` or
    ``"2"``).
    ``marks_average`` is the average the server computed for the term.
    """

    school_year: str = ""
    semester: str = ""
    semester_name: str = ""
    grade: int | None = None
    grade_name: str = ""
    year_in_school: int | None = None
    repeated: bool = False
    closed: bool = False
    achievement_text: str = ""
    marks_average: float | None = None
    absent_hours: int | None = None
    not_excused_hours: int | None = None
    certificate_date: datetime | None = None
    final_marks: list[FinalMark] = field(default_factory=list)
    subjects: list[FinalSubject] = field(default_factory=list)

    @property
    def label(self) -> str:
        """Short Czech label such as ``2018/19, 1. pololetí``."""
        semester = self.semester_name or self.semester
        parts = [self.school_year, f"{semester} pololetí" if semester else ""]
        return ", ".join(p for p in parts if p)

    def subject(self, subject_id: str) -> FinalSubject | None:
        """Return the subject with the given id, ``None`` when unknown."""
        for subject in self.subjects:
            if subject.id == subject_id:
                return subject
        return None

    def subject_name(self, subject_id: str) -> str:
        """Return the subject name for the id, the id itself when unknown."""
        subject = self.subject(subject_id)
        return subject.label if subject else subject_id

    def marks_with_subjects(self) -> list[tuple[FinalSubject | None, FinalMark]]:
        """Return ``(subject, mark)`` pairs in the order the server sent the marks."""
        return [(self.subject(mark.subject_id), mark) for mark in self.final_marks]

    def mark_for_subject(self, subject_id: str) -> FinalMark | None:
        """Return the final mark of the given subject, ``None`` when missing."""
        for mark in self.final_marks:
            if mark.subject_id == subject_id:
                return mark
        return None

    def as_dict(self) -> dict[str, Any]:
        """Return the term as a JSON-serialisable dict."""
        data = asdict(self)
        data["label"] = self.label
        data["certificate_date"] = (
            self.certificate_date.isoformat() if self.certificate_date else None
        )
        data["final_marks"] = [mark.as_dict() for mark in self.final_marks]
        return data

    def format(self) -> str:
        """Return a human readable Czech summary with a subject table."""
        lines = [self.label or "vysvědčení"]
        details: list[str] = []
        if self.grade_name:
            details.append(f"ročník: {self.grade_name}")
        if self.achievement_text:
            details.append(f"prospěch: {self.achievement_text}")
        if self.marks_average is not None:
            details.append(f"průměr: {self.marks_average:.2f}")
        if self.absent_hours is not None:
            unexcused = (
                f" (neomluvených {self.not_excused_hours})"
                if self.not_excused_hours is not None
                else ""
            )
            details.append(f"zameškáno: {self.absent_hours} hodin{unexcused}")
        if details:
            lines.append("  ".join(details))
        pairs = self.marks_with_subjects()
        if pairs:
            lines.append("")
            names = [
                subject.label if subject else mark.subject_id for subject, mark in pairs
            ]
            width = max(len(name) for name in names)
            for name, (_, mark) in zip(names, pairs, strict=True):
                lines.append(f"  {name:<{width}}  {mark.mark_text}")
        return "\n".join(lines)

    def __str__(self) -> str:
        """Return the formatted summary."""
        return self.format()


class CertificateTerms(list[CertificateTerm]):
    """List of certificate terms, oldest first."""

    def __str__(self) -> str:
        """Return every term formatted, separated by blank lines."""
        return "\n\n".join(term.format() for term in self)

    def json(self) -> list[dict[str, Any]]:
        """Return JSON-serialisable representation of the terms."""
        return [term.as_dict() for term in self]

    def latest(self) -> CertificateTerm | None:
        """Return the most recent term, ``None`` when the list is empty."""
        return self[-1] if self else None

    def by_school_year(self, school_year: str) -> list[CertificateTerm]:
        """Return the terms of the given school year, e.g. ``"2018/19"``."""
        return [term for term in self if term.school_year == school_year]

    def school_years(self) -> list[str]:
        """Return the distinct school years in order of appearance."""
        years: list[str] = []
        for term in self:
            if term.school_year and term.school_year not in years:
                years.append(term.school_year)
        return years


class FinalMarks:
    """Client for fetching and parsing the final marks endpoint."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize FinalMarks client."""
        self.bakalari: Bakalari = bakalari
        self._last: CertificateTerms | None = None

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

    async def fetch(self) -> CertificateTerms:
        """Fetch and parse all certificate terms.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug("Fetching final marks")
        data = await self.bakalari.send_auth_request(EndPoint.MARKS_FINAL)
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Final marks endpoint returned {type(data).__name__}, expected an object"
            )
        terms = self.parse(data)
        self._last = terms
        return terms

    def get_last(self) -> CertificateTerms | None:
        """Return the last fetched terms, if any."""
        return self._last

    @staticmethod
    def parse(data: dict[str, Any]) -> CertificateTerms:
        """Parse the raw endpoint payload into ``CertificateTerms``.

        Terms that are not objects, marks without an ``Id`` and subjects
        without an ``Id`` are skipped with a warning.
        The order of the terms is kept as sent by the server (oldest first).
        """
        terms = CertificateTerms()
        raw_terms = data.get("CertificateTerms")
        for raw in raw_terms if isinstance(raw_terms, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid certificate term %r", raw)
                continue
            terms.append(_parse_term(raw))
        return terms


def _parse_term(raw: dict[str, Any]) -> CertificateTerm:
    marks: list[FinalMark] = []
    raw_marks = raw.get("FinalMarks")
    for item in raw_marks if isinstance(raw_marks, list) else []:
        if not isinstance(item, dict) or not item.get("Id"):
            log.warning("Skipping invalid final mark %r", item)
            continue
        marks.append(
            FinalMark(
                id=str(item.get("Id")),
                subject_id=_as_str(item.get("SubjectId")),
                mark_text=_as_str(item.get("MarkText")),
                mark_date=_parse_datetime(item.get("MarkDate")),
                edit_date=_parse_datetime(item.get("EditDate")),
            )
        )

    subjects: list[FinalSubject] = []
    raw_subjects = raw.get("Subjects")
    for item in raw_subjects if isinstance(raw_subjects, list) else []:
        if not isinstance(item, dict) or not item.get("Id"):
            log.warning("Skipping invalid final mark subject %r", item)
            continue
        subjects.append(
            FinalSubject(
                id=str(item.get("Id")),
                abbrev=_as_str(item.get("Abbrev")),
                name=_as_str(item.get("Name")),
            )
        )

    return CertificateTerm(
        school_year=_as_str(raw.get("SchoolYear")),
        semester=_as_str(raw.get("Semester")),
        semester_name=_as_str(raw.get("SemesterName")),
        grade=_as_int(raw.get("Grade")),
        grade_name=_as_str(raw.get("GradeName")),
        year_in_school=_as_int(raw.get("YearInSchool")),
        repeated=bool(raw.get("Repeated")),
        closed=bool(raw.get("Closed")),
        achievement_text=_as_str(raw.get("AchievementText")),
        marks_average=_as_float(raw.get("MarksAverage")),
        absent_hours=_as_int(raw.get("AbsentHours")),
        not_excused_hours=_as_int(raw.get("NotExcusedHours")),
        certificate_date=_parse_datetime(raw.get("CertificateDate")),
        final_marks=marks,
        subjects=subjects,
    )


def _parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return dt_parser.parse(value)
    except (ValueError, OverflowError):
        return None


def _as_str(value: Any) -> str:
    return "" if value is None else str(value)


def _as_int(value: Any) -> int | None:
    """Coerce an API number to int, ``None`` when missing or malformed."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_float(value: Any) -> float | None:
    """Coerce an API number to float, ``None`` when missing or malformed."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
