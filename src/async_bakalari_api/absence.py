"""Module for working with student absence using Bakalari API v3.

The endpoint ``GET /api/3/absence/student`` returns the absence of the logged-in
student broken down per day and, when the school grants the
``ShowAbsencePercentage`` permission, per subject.
The per-subject list is empty without that permission, so every value derived
from it (``lessons_total``, ``absences_total``, ``percentage``) is ``None`` in
that case rather than a misleading zero.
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


def _as_int(value: Any) -> int:
    """Coerce an API counter to int; missing or malformed values count as zero."""
    if value is None or isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _as_float(value: Any) -> float | None:
    """Coerce an API number to float, ``None`` when missing or malformed."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _ratio(numerator: int, denominator: int) -> float | None:
    """Return ``numerator / denominator`` or ``None`` when there is nothing to divide by."""
    if denominator <= 0:
        return None
    return numerator / denominator


@dataclass(frozen=True)
class AbsenceDay:
    """Absence counters of one school day.

    The counters are the lesson counts the API reports for that day under the
    same names (``Unsolved``, ``Ok``, ``Missed``, ``Late``, ``Soon``, ``School``,
    ``DistanceTeaching``).
    """

    date: date
    unsolved: int = 0
    ok: int = 0
    missed: int = 0
    late: int = 0
    soon: int = 0
    school: int = 0
    distance_teaching: int = 0

    @property
    def absent(self) -> int:
        """Lessons the student did not attend: ok + missed + unsolved.

        Late arrivals, early departures, school events and distance teaching are
        not counted here because the student attended those lessons.
        """
        return self.ok + self.missed + self.unsolved

    @property
    def is_empty(self) -> bool:
        """Return True when every counter is zero."""
        return not any(
            (
                self.unsolved,
                self.ok,
                self.missed,
                self.late,
                self.soon,
                self.school,
                self.distance_teaching,
            )
        )


@dataclass(frozen=True)
class AbsenceSubject:
    """Absence of one subject.

    ``lessons_count`` is the number of lessons taught so far, ``base`` the
    number of lessons the student missed in that subject.
    """

    name: str
    lessons_count: int = 0
    base: int = 0
    late: int = 0
    soon: int = 0
    school: int = 0
    distance_teaching: int = 0

    @property
    def percentage(self) -> float | None:
        """Missed share of the taught lessons as a fraction (0.18 means 18 %).

        ``None`` when no lesson has been taught yet.
        """
        return _ratio(self.base, self.lessons_count)


@dataclass(frozen=True)
class AbsenceTotals:
    """Per-day counters summed over the whole report."""

    unsolved: int = 0
    ok: int = 0
    missed: int = 0
    late: int = 0
    soon: int = 0
    school: int = 0
    distance_teaching: int = 0

    @property
    def absent(self) -> int:
        """Lessons the student did not attend: ok + missed + unsolved."""
        return self.ok + self.missed + self.unsolved


@dataclass
class AbsenceReport:
    """Parsed response of the absence endpoint."""

    percentage_threshold: float | None = None
    days: list[AbsenceDay] = field(default_factory=list)
    subjects: list[AbsenceSubject] = field(default_factory=list)

    @property
    def has_subjects(self) -> bool:
        """Return True when the school exposes the per-subject breakdown."""
        return bool(self.subjects)

    @property
    def totals(self) -> AbsenceTotals:
        """Sum the per-day counters."""
        return AbsenceTotals(
            unsolved=sum(d.unsolved for d in self.days),
            ok=sum(d.ok for d in self.days),
            missed=sum(d.missed for d in self.days),
            late=sum(d.late for d in self.days),
            soon=sum(d.soon for d in self.days),
            school=sum(d.school for d in self.days),
            distance_teaching=sum(d.distance_teaching for d in self.days),
        )

    @property
    def lessons_total(self) -> int | None:
        """Lessons taught in all subjects, ``None`` without the per-subject data."""
        if not self.subjects:
            return None
        return sum(s.lessons_count for s in self.subjects)

    @property
    def absences_total(self) -> int | None:
        """Lessons missed in all subjects, ``None`` without the per-subject data."""
        if not self.subjects:
            return None
        return sum(s.base for s in self.subjects)

    @property
    def percentage(self) -> float | None:
        """Overall missed share as a fraction (0.18 means 18 %).

        Computed from the per-subject data, so it is ``None`` when the school
        does not expose them or no lesson has been taught yet.
        """
        if not self.subjects:
            return None
        return _ratio(self.absences_total or 0, self.lessons_total or 0)

    @property
    def over_threshold(self) -> bool | None:
        """Return whether the overall percentage reached the school's threshold.

        ``None`` when either value is unknown.
        """
        pct = self.percentage
        if pct is None or self.percentage_threshold is None:
            return None
        return pct >= self.percentage_threshold

    def days_between(
        self, date_from: date | datetime, date_to: date | datetime | None = None
    ) -> list[AbsenceDay]:
        """Return the days within the inclusive range, oldest first."""
        start = date_from.date() if isinstance(date_from, datetime) else date_from
        if date_to is None:
            end = start
        else:
            end = date_to.date() if isinstance(date_to, datetime) else date_to
        return [d for d in self.days if start <= d.date <= end]

    def days_with_absence(self) -> list[AbsenceDay]:
        """Return only the days that have at least one non-zero counter."""
        return [d for d in self.days if not d.is_empty]

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable snapshot of the report.

        Dates are ISO strings, percentages fractions (0.18 means 18 %).
        """
        totals = self.totals
        return {
            "percentage_threshold": self.percentage_threshold,
            "percentage": self.percentage,
            "over_threshold": self.over_threshold,
            "has_subjects": self.has_subjects,
            "lessons_total": self.lessons_total,
            "absences_total": self.absences_total,
            "totals": {**asdict(totals), "absent": totals.absent},
            "days": [
                {**asdict(d), "date": d.date.isoformat(), "absent": d.absent}
                for d in self.days
            ],
            "subjects": [
                {**asdict(s), "percentage": s.percentage} for s in self.subjects
            ],
        }

    def format(self) -> str:
        """Return a human readable summary of the report."""
        totals = self.totals
        lines = [
            (
                f"omluvené: {totals.ok}  neomluvené: {totals.missed}  "
                f"nerozhodnuté: {totals.unsolved}  pozdní příchody: {totals.late}  "
                f"brzké odchody: {totals.soon}  školní akce: {totals.school}  "
                f"distanční: {totals.distance_teaching}"
            ),
        ]
        if self.percentage is not None:
            threshold = (
                f" (hranice {self.percentage_threshold:.0%})"
                if self.percentage_threshold is not None
                else ""
            )
            lines.append(
                f"zameškáno: {self.absences_total}/{self.lessons_total} hodin, "
                f"{self.percentage:.1%}{threshold}"
            )
        if self.subjects:
            lines.append("")
            width = max(len(s.name) for s in self.subjects)
            for s in self.subjects:
                pct = f"{s.percentage:.1%}" if s.percentage is not None else "-"
                lines.append(
                    f"  {s.name:<{width}}  {s.base:>3}/{s.lessons_count:<3}  {pct:>6}"
                )
        return "\n".join(lines)


class Absence:
    """Client for fetching and parsing the student absence endpoint."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize Absence client."""
        self.bakalari: Bakalari = bakalari
        self._last: AbsenceReport | None = None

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

    async def fetch(self) -> AbsenceReport:
        """Fetch and parse the student's absence.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug("Fetching student absence")
        data = await self.bakalari.send_auth_request(EndPoint.ABSENCE_STUDENT)
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Absence endpoint returned {type(data).__name__}, expected an object"
            )
        report = self.parse(data)
        self._last = report
        return report

    def get_last(self) -> AbsenceReport | None:
        """Return the last fetched report, if any."""
        return self._last

    @staticmethod
    def parse(data: dict[str, Any]) -> AbsenceReport:
        """Parse the raw endpoint payload into an ``AbsenceReport``.

        Days with a missing or unparsable ``Date`` and subjects without a name
        are skipped with a warning.
        Days are sorted oldest first.
        """
        days: list[AbsenceDay] = []
        raw_days = data.get("Absences")
        for raw in raw_days if isinstance(raw_days, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid absence day entry %r", raw)
                continue
            raw_date = raw.get("Date")
            try:
                parsed = dt_parser.parse(raw_date) if raw_date else None
            except (ValueError, TypeError, OverflowError) as exc:
                log.warning(
                    "Skipping absence day with invalid Date=%r: %s", raw_date, exc
                )
                continue
            if parsed is None:
                log.warning("Skipping absence day without Date: %r", raw)
                continue
            days.append(
                AbsenceDay(
                    date=parsed.date(),
                    unsolved=_as_int(raw.get("Unsolved")),
                    ok=_as_int(raw.get("Ok")),
                    missed=_as_int(raw.get("Missed")),
                    late=_as_int(raw.get("Late")),
                    soon=_as_int(raw.get("Soon")),
                    school=_as_int(raw.get("School")),
                    distance_teaching=_as_int(raw.get("DistanceTeaching")),
                )
            )
        days.sort(key=lambda d: d.date)

        subjects: list[AbsenceSubject] = []
        raw_subjects = data.get("AbsencesPerSubject")
        for raw in raw_subjects if isinstance(raw_subjects, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid absence subject entry %r", raw)
                continue
            name = str(raw.get("SubjectName") or "").strip()
            if not name:
                log.warning("Skipping absence subject without SubjectName: %r", raw)
                continue
            subjects.append(
                AbsenceSubject(
                    name=name,
                    lessons_count=_as_int(raw.get("LessonsCount")),
                    base=_as_int(raw.get("Base")),
                    late=_as_int(raw.get("Late")),
                    soon=_as_int(raw.get("Soon")),
                    school=_as_int(raw.get("School")),
                    distance_teaching=_as_int(raw.get("DistanceTeaching")),
                )
            )

        return AbsenceReport(
            percentage_threshold=_as_float(data.get("PercentageThreshold")),
            days=days,
            subjects=subjects,
        )
