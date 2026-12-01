"""Tests for the Absence module."""

from __future__ import annotations

from datetime import date, datetime
import logging

from async_bakalari_api import Absence as ExportedAbsence
from async_bakalari_api.absence import (
    Absence,
    AbsenceDay,
    AbsenceReport,
    AbsenceSubject,
)
from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
import pytest


def build_payload() -> dict:
    """Return a payload shaped like the documented endpoint response."""
    return {
        "PercentageThreshold": 0.18,
        "Absences": [
            # Later day first to verify sorting.
            {
                "Date": "2024-03-05T00:00:00+01:00",
                "Unsolved": 1,
                "Ok": 2,
                "Missed": 0,
                "Late": 1,
                "Soon": 0,
                "School": 0,
                "DistanceTeaching": 0,
            },
            {
                "Date": "2024-03-04T00:00:00+01:00",
                "Unsolved": 0,
                "Ok": 5,
                "Missed": 1,
                "Late": 0,
                "Soon": 2,
                "School": 3,
                "DistanceTeaching": 4,
            },
            {
                "Date": "2024-03-06T00:00:00+01:00",
                "Unsolved": 0,
                "Ok": 0,
                "Missed": 0,
                "Late": 0,
                "Soon": 0,
                "School": 0,
                "DistanceTeaching": 0,
            },
        ],
        "AbsencesPerSubject": [
            {
                "SubjectName": "Český jazyk a literatura",
                "LessonsCount": 18,
                "Base": 3,
                "Late": 0,
                "Soon": 0,
                "School": 0,
                "DistanceTeaching": 0,
            },
            {
                "SubjectName": "Matematika",
                "LessonsCount": 22,
                "Base": 5,
                "Late": 1,
                "Soon": 0,
                "School": 2,
                "DistanceTeaching": 0,
            },
        ],
    }


class DummyBakalari:
    """A minimal stub of Bakalari to capture requests."""

    def __init__(self, payload) -> None:
        """Initialize the stub with the payload to return."""
        self.calls: list[EndPoint] = []
        self.payload = payload
        self.entered = 0
        self.exited = 0

    async def send_auth_request(self, request_endpoint: EndPoint, **kwargs):
        """Record the endpoint and return the payload."""
        self.calls.append(request_endpoint)
        return self.payload

    async def __aenter__(self):
        """Enter the context manager."""
        self.entered += 1
        return self

    async def __aexit__(self, *_):
        """Exit the context manager."""
        self.exited += 1


def test_endpoint_definition():
    """The absence endpoint is a GET on the documented path."""
    assert EndPoint.ABSENCE_STUDENT.endpoint == "/api/3/absence/student"
    assert EndPoint.ABSENCE_STUDENT.method == "get"
    assert ExportedAbsence is Absence


def test_parse_days_sorted_and_counters():
    """Days are parsed, coerced to ints and sorted oldest first."""
    report = Absence.parse(build_payload())

    assert [d.date for d in report.days] == [
        date(2024, 3, 4),
        date(2024, 3, 5),
        date(2024, 3, 6),
    ]
    first = report.days[0]
    assert first == AbsenceDay(
        date=date(2024, 3, 4),
        unsolved=0,
        ok=5,
        missed=1,
        late=0,
        soon=2,
        school=3,
        distance_teaching=4,
    )
    assert first.absent == 6
    assert not first.is_empty
    assert report.days[2].is_empty
    assert report.days_with_absence() == report.days[:2]


def test_parse_subjects_and_percentages():
    """Per-subject data give lessons, missed lessons and percentages."""
    report = Absence.parse(build_payload())

    assert report.has_subjects
    assert report.subjects[0] == AbsenceSubject(
        name="Český jazyk a literatura",
        lessons_count=18,
        base=3,
    )
    assert report.subjects[0].percentage == pytest.approx(3 / 18)
    assert report.lessons_total == 40
    assert report.absences_total == 8
    assert report.percentage == pytest.approx(0.2)
    assert report.percentage_threshold == pytest.approx(0.18)
    assert report.over_threshold is True


def test_totals_sum_days():
    """Totals add up the per-day counters."""
    totals = Absence.parse(build_payload()).totals

    assert totals.unsolved == 1
    assert totals.ok == 7
    assert totals.missed == 1
    assert totals.late == 1
    assert totals.soon == 2
    assert totals.school == 3
    assert totals.distance_teaching == 4
    assert totals.absent == 9


def test_days_between_inclusive_with_date_and_datetime():
    """days_between accepts date or datetime bounds and is inclusive."""
    report = Absence.parse(build_payload())

    assert [d.date for d in report.days_between(date(2024, 3, 5))] == [date(2024, 3, 5)]
    assert [
        d.date
        for d in report.days_between(
            datetime(2024, 3, 4, 8, 0), datetime(2024, 3, 5, 23, 0)
        )
    ] == [date(2024, 3, 4), date(2024, 3, 5)]
    assert report.days_between(date(2024, 1, 1), date(2024, 1, 31)) == []


def test_without_subject_permission_derived_values_are_none():
    """Without AbsencesPerSubject nothing pretends to be a percentage."""
    payload = build_payload()
    payload["AbsencesPerSubject"] = []
    report = Absence.parse(payload)

    assert not report.has_subjects
    assert report.lessons_total is None
    assert report.absences_total is None
    assert report.percentage is None
    assert report.over_threshold is None
    # Day counters are still available.
    assert report.totals.ok == 7


def test_parse_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid or incomplete entries are skipped with a warning, counters coerce."""
    payload = {
        "PercentageThreshold": "not-a-number",
        "Absences": [
            {"Date": "2020-02-30T00:00:00+01:00", "Ok": 1},  # invalid date
            {"Ok": 1},  # missing date
            "garbage",
            {
                "Date": "2024-03-04",
                "Ok": "3",
                "Missed": None,
                "Late": True,
                "Soon": "many",
                "School": [1],
            },
        ],
        "AbsencesPerSubject": [
            {"LessonsCount": 10, "Base": 1},  # no name
            {"SubjectName": "Fyzika", "LessonsCount": 0, "Base": 0},
            42,
        ],
    }
    with caplog.at_level(logging.WARNING, logger="async_bakalari_api.absence"):
        report = Absence.parse(payload)

    assert report.percentage_threshold is None
    assert len(report.days) == 1
    day = report.days[0]
    assert day.date == date(2024, 3, 4)
    assert day.ok == 3
    assert day.missed == 0
    assert day.late == 0  # bool is not a counter
    assert day.soon == 0  # non-numeric string
    assert day.school == 0  # non-numeric type
    assert len(report.subjects) == 1
    assert report.subjects[0].percentage is None  # no lessons taught yet
    assert report.percentage is None
    assert sum("Skipping" in r.message for r in caplog.records) == 5


def test_parse_missing_lists():
    """A payload without the lists yields an empty report."""
    report = Absence.parse({})

    assert report == AbsenceReport()
    assert report.totals.absent == 0
    assert report.as_dict()["days"] == []


def test_as_dict_is_json_friendly():
    """as_dict uses ISO dates, fractions and derived fields."""
    snapshot = Absence.parse(build_payload()).as_dict()

    assert snapshot["percentage"] == pytest.approx(0.2)
    assert snapshot["percentage_threshold"] == pytest.approx(0.18)
    assert snapshot["over_threshold"] is True
    assert snapshot["has_subjects"] is True
    assert snapshot["lessons_total"] == 40
    assert snapshot["absences_total"] == 8
    assert snapshot["totals"]["absent"] == 9
    assert snapshot["days"][0]["date"] == "2024-03-04"
    assert snapshot["days"][0]["absent"] == 6
    assert snapshot["subjects"][1]["name"] == "Matematika"
    assert snapshot["subjects"][1]["percentage"] == pytest.approx(5 / 22)


def test_format_lists_totals_and_subjects():
    """format() is a readable summary with totals and a subject table."""
    text = Absence.parse(build_payload()).format()

    assert "omluvené: 7" in text
    assert "neomluvené: 1" in text
    assert "8/40 hodin, 20.0% (hranice 18%)" in text
    assert "Matematika" in text
    assert "22.7%" in text

    # Without subjects the percentage line and table are missing.
    payload = build_payload()
    payload["AbsencesPerSubject"] = []
    text = Absence.parse(payload).format()
    assert "hodin" not in text
    assert "Matematika" not in text


@pytest.mark.asyncio
async def test_fetch_calls_endpoint_and_sets_last():
    """fetch() hits the endpoint, parses and remembers the report."""
    dummy = DummyBakalari(build_payload())
    absence = Absence(dummy)  # pyright: ignore[]

    assert absence.get_last() is None
    report = await absence.fetch()

    assert dummy.calls == [EndPoint.ABSENCE_STUDENT]
    assert absence.get_last() is report
    assert report.lessons_total == 40


@pytest.mark.asyncio
async def test_fetch_rejects_non_object_response():
    """A non-dict response raises Ex.InvalidResponse and keeps the last report."""
    dummy = DummyBakalari(["not", "an", "object"])
    absence = Absence(dummy)  # pyright: ignore[]

    with pytest.raises(Ex.InvalidResponse):
        await absence.fetch()
    assert absence.get_last() is None


@pytest.mark.asyncio
async def test_async_context_manager_delegates_to_bakalari():
    """The context manager opens and closes the Bakalari session."""
    dummy = DummyBakalari(build_payload())

    async with Absence(dummy) as absence:  # pyright: ignore[]
        assert dummy.entered == 1
        report = await absence.fetch()
        assert report.has_subjects
    assert dummy.exited == 1
