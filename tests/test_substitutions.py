"""Tests for the Substitutions module."""

from __future__ import annotations

from datetime import date, datetime
import logging

from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
from async_bakalari_api.substitutions import (
    Substitution,
    SubstitutionList,
    SubstitutionReport,
    Substitutions,
)
import pytest


def build_payload() -> dict:
    """Return a payload shaped like the documented endpoint response."""
    return {
        "From": "2026-06-15T00:00:00+02:00",
        "To": "2026-06-29T00:00:00+02:00",
        "Changes": [
            # Later day first to verify sorting.
            {
                "ChangeSubject": None,
                "Day": "2026-06-18T00:00:00+02:00",
                "Hours": "1. hod",
                "ChangeType": "Added",
                "Description": "Přidáno do rozvrhu",
                "Time": "8:00 - 8:45",
                "TypeAbbrev": None,
                "TypeName": None,
            },
            {
                "ChangeSubject": None,
                "Day": "2026-06-15T00:00:00+02:00",
                "Hours": "1. hod",
                "ChangeType": "Removed",
                "Description": "Vyjmuto z rozvrhu",
                "Time": "8:00 - 8:45",
                "TypeAbbrev": None,
                "TypeName": None,
            },
            {
                "ChangeSubject": "M",
                "Day": "2026-06-15T00:00:00+02:00",
                "Hours": "3. - 4. hod",
                "ChangeType": "Canceled",
                "Description": "přednáška",
                "Time": "10:00 - 11:40",
                "TypeAbbrev": "odp",
                "TypeName": "odpadlá hodina",
            },
            {
                "ChangeSubject": "ČJ",
                "Day": "2026-06-16T00:00:00+02:00",
                "Hours": "2. hod",
                "ChangeType": "Substitution",
                "Description": "Supl. Nováková",
                "Time": "8:55 - 9:40",
                "TypeAbbrev": "supl",
                "TypeName": "suplování",
            },
            # Shape seen on a real server: subject only in ChangeLessonInfo.
            {
                "ChangeSubject": None,
                "Day": "2026-06-17T00:00:00+02:00",
                "Hours": "6. hod",
                "ChangeType": "Substitution",
                "ChangeDisplayType": "SubstituteTeacher",
                "Description": "Suplování: Nováková Jana",
                "Time": "12:45 - 13:30",
                "TypeAbbrev": None,
                "TypeName": None,
                "AtomType": "Hour",
                "ChangeLessonInfo": {
                    "ClassAbbrev": "6.B",
                    "GroupAbbrev": "celá",
                    "IsClassGroup": True,
                    "SubjectAbbrev": "M",
                    "RoomAbbrev": "21",
                },
                "BeginTime": "12:45",
                "EndTime": "13:30",
                "Start": 0,
                "Duration": 0,
            },
        ],
    }


class DummyBakalari:
    """A minimal stub of Bakalari to capture requests."""

    def __init__(self, payload) -> None:
        """Initialize the stub with the payload to return."""
        self.calls: list[tuple[EndPoint, dict]] = []
        self.payload = payload
        self.entered = 0
        self.exited = 0

    async def send_auth_request(self, request_endpoint: EndPoint, **kwargs):
        """Record the endpoint and return the payload."""
        self.calls.append((request_endpoint, kwargs))
        return self.payload

    async def __aenter__(self):
        """Enter the context manager."""
        self.entered += 1
        return self

    async def __aexit__(self, *_):
        """Exit the context manager."""
        self.exited += 1


def test_endpoint_definition():
    """The substitutions endpoint is a GET on the documented path."""
    assert EndPoint.SUBSTITUTIONS.endpoint == "/api/3/substitutions"
    assert EndPoint.SUBSTITUTIONS.method == "get"


def test_parse_report_sorted_and_fields():
    """Changes are parsed, sorted by day and the window dates are kept."""
    report = Substitutions.parse(build_payload())

    assert isinstance(report, SubstitutionReport)
    assert report.date_from == date(2026, 6, 15)
    assert report.date_to == date(2026, 6, 29)
    assert isinstance(report.changes, SubstitutionList)
    assert [c.day for c in report.changes] == [
        date(2026, 6, 15),
        date(2026, 6, 15),
        date(2026, 6, 16),
        date(2026, 6, 17),
        date(2026, 6, 18),
    ]
    # Server order within a day is kept (stable sort).
    assert [c.change_type for c in report.changes[:2]] == ["Removed", "Canceled"]

    cancelled = report.changes[1]
    assert cancelled == Substitution(
        day=date(2026, 6, 15),
        change_subject="M",
        hours="3. - 4. hod",
        change_type="Canceled",
        description="přednáška",
        time="10:00 - 11:40",
        type_abbrev="odp",
        type_name="odpadlá hodina",
    )
    assert cancelled.is_cancelled
    assert report.changes[0].is_cancelled  # Removed
    assert not report.changes[2].is_cancelled  # Substitution
    assert not report.changes[4].is_cancelled  # Added

    real = report.changes[3]
    assert real.change_subject is None
    assert real.subject == "M"
    assert cancelled.subject == "M"
    assert real.display_type == "SubstituteTeacher"
    assert (real.begin_time, real.end_time) == ("12:45", "13:30")
    assert (real.class_abbrev, real.group_abbrev, real.room_abbrev) == (
        "6.B",
        "celá",
        "21",
    )
    assert report.changes[0].room_abbrev is None


def test_is_cancelled_variants():
    """is_cancelled accepts both spellings and ignores case, None is False."""
    assert Substitution(day=date(2026, 1, 1), change_type="cancelled").is_cancelled
    assert Substitution(day=date(2026, 1, 1), change_type="REMOVED").is_cancelled
    assert not Substitution(day=date(2026, 1, 1)).is_cancelled


def test_list_helpers():
    """on_date, between, by_type and cancelled filter the list."""
    changes = Substitutions.parse(build_payload()).changes

    assert [c.change_type for c in changes.on_date(date(2026, 6, 15))] == [
        "Removed",
        "Canceled",
    ]
    assert [c.change_type for c in changes.on_date(datetime(2026, 6, 16, 12))] == [
        "Substitution"
    ]
    assert changes.on_date(date(2026, 6, 19)) == []

    assert [c.change_type for c in changes.between(date(2026, 6, 16))] == [
        "Substitution"
    ]
    assert [
        c.change_type
        for c in changes.between(datetime(2026, 6, 16, 8), datetime(2026, 6, 18, 20))
    ] == ["Substitution", "Substitution", "Added"]
    with pytest.raises(ValueError, match="to_date"):
        changes.between(date(2026, 6, 18), date(2026, 6, 15))

    assert [c.day for c in changes.by_type("canceled")] == [date(2026, 6, 15)]
    assert [c.description for c in changes.by_type("Added")] == ["Přidáno do rozvrhu"]
    assert changes.by_type("RoomChanged") == []
    assert [c.change_type for c in changes.cancelled()] == ["Removed", "Canceled"]


def test_json_and_as_dict():
    """Serialisation flattens dates to ISO strings and adds is_cancelled."""
    report = Substitutions.parse(build_payload())
    data = report.as_dict()

    assert data["date_from"] == "2026-06-15"
    assert data["date_to"] == "2026-06-29"
    assert data["changes"][1] == {
        "day": "2026-06-15",
        "change_subject": "M",
        "hours": "3. - 4. hod",
        "change_type": "Canceled",
        "description": "přednáška",
        "time": "10:00 - 11:40",
        "type_abbrev": "odp",
        "type_name": "odpadlá hodina",
        "display_type": None,
        "begin_time": None,
        "end_time": None,
        "subject_abbrev": None,
        "class_abbrev": None,
        "group_abbrev": None,
        "room_abbrev": None,
        "subject": "M",
        "is_cancelled": True,
    }
    assert data["changes"][3]["subject"] == "M"
    assert data["changes"][3]["room_abbrev"] == "21"
    assert report.changes.json() == data["changes"]
    assert SubstitutionReport().as_dict() == {
        "date_from": None,
        "date_to": None,
        "changes": [],
    }


def test_str_and_format():
    """Human readable output groups changes by day."""
    report = Substitutions.parse(build_payload())

    assert str(report.changes[1]) == (
        "2026-06-15 3. - 4. hod (10:00 - 11:40) M [Canceled] přednáška - odpadlá hodina"
    )
    assert str(Substitution(day=date(2026, 1, 1))) == "2026-01-01"
    assert str(report.changes).count("\n") == 4
    assert str(report.changes[3]) == (
        "2026-06-17 6. hod (12:45 - 13:30) M uč. 21 [Substitution] "
        "Suplování: Nováková Jana"
    )

    text = report.format()
    assert text.startswith("změny v rozvrhu 2026-06-15 - 2026-06-29:\n")
    assert (
        "  2026-06-15\n    1. hod (8:00 - 8:45) [Removed] Vyjmuto z rozvrhu\n" in text
    )
    assert "    3. - 4. hod (10:00 - 11:40) M [Canceled] přednáška\n" in text
    assert text.count("  2026-06-15\n") == 1
    assert "  2026-06-18\n" in text

    assert SubstitutionReport().format() == "změny v rozvrhu: žádné\n"
    only_from = SubstitutionReport(date_from=date(2026, 6, 15))
    assert only_from.format() == "změny v rozvrhu: žádné\n"


def test_parse_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid entries and dates are skipped, missing fields become None."""
    payload = {
        "From": "garbage",
        "To": None,
        "Changes": [
            "junk",
            {"Day": "not a date", "ChangeType": "Added"},
            {"Day": None},
            {"Day": "2026-06-15T00:00:00+02:00"},
        ],
    }
    with caplog.at_level(logging.WARNING):
        report = Substitutions.parse(payload)

    assert report.date_from is None
    assert report.date_to is None
    assert len(report.changes) == 1
    assert report.changes[0] == Substitution(day=date(2026, 6, 15))
    assert "Skipping invalid substitution entry" in caplog.text
    assert caplog.text.count("Skipping substitution without valid day") == 2

    assert Substitutions.parse({}).changes == []
    assert Substitutions.parse({"Changes": None}).changes == []


@pytest.mark.asyncio
async def test_fetch_params_and_last():
    """Fetch passes the from parameter only when given and keeps the result."""
    dummy = DummyBakalari(build_payload())
    client = Substitutions(dummy)  # type: ignore[arg-type]

    assert client.get_last() is None
    report = await client.fetch()
    assert dummy.calls[-1] == (EndPoint.SUBSTITUTIONS, {"params": None})
    assert client.get_last() is report

    await client.fetch(from_date=date(2026, 6, 15))
    assert dummy.calls[-1] == (
        EndPoint.SUBSTITUTIONS,
        {"params": {"from": "2026-06-15"}},
    )

    await client.fetch(from_date=datetime(2026, 6, 20, 13, 0))
    assert dummy.calls[-1] == (
        EndPoint.SUBSTITUTIONS,
        {"params": {"from": "2026-06-20"}},
    )


@pytest.mark.asyncio
async def test_fetch_rejects_non_object():
    """A non-object response raises InvalidResponse and keeps the last report."""
    dummy = DummyBakalari(build_payload())
    client = Substitutions(dummy)  # type: ignore[arg-type]
    first = await client.fetch()

    dummy.payload = ["not", "an", "object"]
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch()
    assert client.get_last() is first


@pytest.mark.asyncio
async def test_context_manager_delegates():
    """The client enters and exits the underlying Bakalari session."""
    dummy = DummyBakalari(build_payload())
    async with Substitutions(dummy) as client:  # type: ignore[arg-type]
        assert isinstance(client, Substitutions)
    assert dummy.entered == 1
    assert dummy.exited == 1
