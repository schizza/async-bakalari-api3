"""Tests for homeworks parsing, filtering and fetch methods."""

from __future__ import annotations

from datetime import date, datetime
from typing import cast

from async_bakalari_api.bakalari import Bakalari
from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
from async_bakalari_api.homeworks import Homeworks
import pytest


def homework_payload(
    hw_id: str,
    *,
    date_start: str = "2026-10-05T00:00:00+02:00",
    date_end: str = "2026-10-07T00:00:00+02:00",
    subject: dict | None = None,
    finished: bool = False,
    attachments: list | None = None,
) -> dict:
    """Return one homework entry as returned by the API."""
    return {
        "ID": hw_id,
        "DateStart": date_start,
        "DateEnd": date_end,
        "Content": f"Úkol {hw_id}",
        "Notice": "",
        "Done": False,
        "Closed": False,
        "Electronic": False,
        "Hour": 3,
        "Class": {"Id": "1W", "Abbrev": "1.B", "Name": "I.B"},
        "Group": {"Id": "0G", "Abbrev": "celá", "Name": "celá třída"},
        "Subject": subject or {"Id": "10", "Abbrev": "M", "Name": "Matematika"},
        "Teacher": {"Id": "T1", "Abbrev": "Uč", "Name": "Učitel Testovací"},
        "Attachments": attachments or [],
        "Finished": finished,
    }


def build_sample_payload() -> dict:
    """Return a representative homeworks payload."""
    return {
        "Homeworks": [
            homework_payload(
                "HW1",
                date_start="2026-10-01T00:00:00+02:00",
                date_end="2026-10-02T00:00:00+02:00",
                subject={"Id": "6B", "Abbrev": "Č", "Name": "Český jazyk"},
                finished=True,
            ),
            homework_payload("HW2", finished=True),
            homework_payload(
                "HW3",
                attachments=[
                    {"Id": "A1", "Name": "zadani.pdf", "Type": "pdf", "Size": 1234}
                ],
            ),
        ]
    }


class DummyBakalari:
    """A minimal stub of Bakalari to capture requests."""

    def __init__(self, payload=None):
        """Initialize the DummyBakalari instance."""
        self.calls: list[tuple[EndPoint, dict]] = []
        self.payload = payload
        self.entered = 0
        self.exited = 0

    async def __aenter__(self):
        """Count context entries."""
        self.entered += 1
        return self

    async def __aexit__(self, *_exc_info: object) -> None:
        """Count context exits."""
        self.exited += 1

    async def send_auth_request(self, request_endpoint: EndPoint, **kwargs):
        """Record the request and return the canned payload."""
        self.calls.append((request_endpoint, kwargs))
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


def homeworks_for(dummy: DummyBakalari) -> Homeworks:
    """Return a Homeworks client backed by the stub."""
    return Homeworks(cast(Bakalari, dummy))


@pytest.mark.asyncio
async def test_fetch_homeworks_parses_payload():
    """Test parsing of all homework fields."""
    dummy = DummyBakalari(build_sample_payload())
    hw = homeworks_for(dummy)

    result = await hw.fetch_homeworks()

    assert dummy.calls == [(EndPoint.HOMEWORKS, {"params": None})]
    assert [h.id for h in result] == ["HW1", "HW2", "HW3"]
    assert hw.homeworks is result

    first = result[0]
    assert first.date_start == datetime.fromisoformat("2026-10-01T00:00:00+02:00")
    assert first.date_end.date() == date(2026, 10, 2)
    assert first.content == "Úkol HW1"
    assert first.finished is True
    assert first.done is False
    assert first.hour == 3
    assert first.school_class.abbrev == "1.B"
    assert first.group.name == "celá třída"
    assert first.subject.id == "6B"
    assert first.teacher.abbrev == "Uč"
    assert first.attachments == []

    att = result[2].attachments[0]
    assert (att.id, att.name, att.type, att.size) == ("A1", "zadani.pdf", "pdf", 1234)


@pytest.mark.asyncio
async def test_fetch_homeworks_sends_date_params():
    """Test that from/to dates are sent as query params."""
    dummy = DummyBakalari({"Homeworks": []})
    hw = homeworks_for(dummy)

    result = await hw.fetch_homeworks(
        from_date=datetime(2026, 10, 1, 12, 30), to_date=date(2026, 10, 31)
    )

    assert result == []
    assert dummy.calls[0][1]["params"] == {"from": "2026-10-01", "to": "2026-10-31"}


@pytest.mark.asyncio
async def test_fetch_homeworks_handles_empty_and_invalid_entries():
    """Test that a non-object response raises and bad entries are skipped."""
    for bad in (None, ["not", "a", "dict"]):
        hw = homeworks_for(DummyBakalari(bad))
        with pytest.raises(Ex.InvalidResponse):
            await hw.fetch_homeworks()

    hw = homeworks_for(DummyBakalari({}))
    assert await hw.fetch_homeworks() == []

    payload = {
        "Homeworks": [
            {"Content": "no ID"},
            {"ID": None, "Content": "null ID"},
            {"ID": "", "Content": "empty ID"},
            {
                "ID": "MIN",
                "DateStart": None,
                "DateEnd": None,
                "Hour": None,
                "Class": None,
                "Attachments": None,
            },
            {
                "ID": "ATT",
                "Subject": {"Id": None, "Abbrev": "M"},
                "Attachments": [{"Name": "bez-id.pdf"}],
            },
        ]
    }
    hw = homeworks_for(DummyBakalari(payload))
    result = await hw.fetch_homeworks()

    assert len(result) == 2
    assert result[1].attachments[0].id == ""
    assert result[1].subject.id == ""
    minimal = result[0]
    assert minimal.id == "MIN"
    assert minimal.date_start is None
    assert minimal.date_end is None
    assert minimal.hour is None
    assert minimal.school_class is None
    assert minimal.subject is None
    assert minimal.attachments == []
    assert minimal.finished is False


@pytest.mark.asyncio
async def test_homework_list_helpers():
    """Test lookup and filter helpers on HomeworkList."""
    hw = homeworks_for(DummyBakalari(build_sample_payload()))
    result = await hw.fetch_homeworks()

    assert result.get_homework_by_id("HW2").id == "HW2"
    assert result.get_homework_by_id("missing") is None
    assert [h.id for h in result.get_unfinished()] == ["HW3"]
    assert [h.id for h in result.get_homeworks_by_subject("Č")] == ["HW1"]
    assert [h.id for h in result.get_homeworks_by_subject("10")] == ["HW2", "HW3"]

    assert [h.id for h in result.get_homeworks_by_date(date(2026, 10, 2))] == ["HW1"]
    assert [
        h.id
        for h in result.get_homeworks_by_date(
            datetime(2026, 10, 1), datetime(2026, 10, 7)
        )
    ] == ["HW1", "HW2", "HW3"]
    with pytest.raises(ValueError):
        result.get_homeworks_by_date(date(2026, 10, 7), date(2026, 10, 1))


@pytest.mark.asyncio
async def test_homework_formatting_and_json():
    """Test string output and JSON representation."""
    hw = homeworks_for(DummyBakalari(build_sample_payload()))
    result = await hw.fetch_homeworks()

    text = str(result)
    assert "Úkol id: HW1" in text
    assert "předmět: Český jazyk" in text
    assert "odevzdat: 2026-10-02" in text
    assert "přílohy: A1 (zadani.pdf)" in text

    data = result.json()
    assert data[0]["id"] == "HW1"
    assert data[0]["date_end"] == "2026-10-02T00:00:00+02:00"
    assert data[0]["subject"] == {"id": "6B", "abbrev": "Č", "name": "Český jazyk"}
    assert data[2]["attachments"] == [
        {"id": "A1", "name": "zadani.pdf", "type": "pdf", "size": 1234}
    ]

    minimal = Homeworks._parse_homework({"ID": "X", "Notice": "pozor"})
    assert "poznámka: pozor" in str(minimal)
    assert minimal.as_dict()["date_start"] is None


@pytest.mark.asyncio
async def test_count_actual():
    """Test count of active homeworks."""
    dummy = DummyBakalari(2)
    assert await homeworks_for(dummy).count_actual() == 2
    assert dummy.calls == [(EndPoint.HOMEWORKS_COUNT_ACTUAL, {})]

    assert await homeworks_for(DummyBakalari(0)).count_actual() == 0

    for bad in (None, True, "2", {"Count": 2}):
        with pytest.raises(Ex.InvalidResponse):
            await homeworks_for(DummyBakalari(bad)).count_actual()


@pytest.mark.asyncio
async def test_async_context_manager():
    """Test that the client enters and exits the Bakalari session."""
    dummy = DummyBakalari({"Homeworks": []})
    async with homeworks_for(dummy) as hw:
        assert dummy.entered == 1
        assert await hw.fetch_homeworks() == []
    assert dummy.exited == 1


@pytest.mark.asyncio
async def test_get_attachment():
    """Test attachment download and error handling."""
    dummy = DummyBakalari(["zadani.pdf", b"data"])
    assert await homeworks_for(dummy).get_attachment("A1") == ("zadani.pdf", b"data")
    assert dummy.calls == [(EndPoint.KOMENS_ATTACHMENT, {"extend": "/A1"})]

    dummy = DummyBakalari(["a b.pdf", b"data"])
    await homeworks_for(dummy).get_attachment("U   4AAAAG")
    assert dummy.calls[0][1] == {"extend": "/U%20%20%204AAAAG"}

    failing = DummyBakalari(RuntimeError("boom"))
    assert await homeworks_for(failing).get_attachment("A1") is False


@pytest.mark.asyncio
async def test_set_finished():
    """Test marking homework as finished and unfinished."""
    dummy = DummyBakalari(True)
    assert await homeworks_for(dummy).set_finished("HW1") is True
    assert dummy.calls == [
        (EndPoint.HOMEWORKS_STUDENT_DONE, {"extend": "/HW1/student-done/true"})
    ]

    dummy = DummyBakalari(True)
    assert await homeworks_for(dummy).set_finished("ZSQCVE[IMJ", finished=False) is True
    assert dummy.calls[0][1] == {"extend": "/ZSQCVE%5BIMJ/student-done/false"}

    # 204 No Content comes back from the API client as None and is a success.
    assert await homeworks_for(DummyBakalari(None)).set_finished("HW1") is True
    # Only an explicit false from the server is a refusal.
    assert await homeworks_for(DummyBakalari(False)).set_finished("HW1") is False
