"""Tests for the Events module."""

from __future__ import annotations

from argparse import Namespace
from datetime import UTC, date, datetime, timedelta, timezone
import logging

from async_bakalari_api import Events as ExportedEvents
from async_bakalari_api import bakalari_demo
from async_bakalari_api.const import EndPoint
from async_bakalari_api.events import (
    Event,
    EventEntity,
    EventList,
    Events,
    EventScope,
    EventTime,
)
from async_bakalari_api.exceptions import Ex
import pytest

TZ = timezone(timedelta(hours=2))


def build_payload() -> dict:
    """Return a payload shaped like the documented endpoint response."""
    return {
        "Events": [
            # Later event first to verify sorting.
            {
                "Id": "EXK",
                "Title": "Exkurze Praha",
                "Description": "Sraz před školou.",
                "Times": [
                    {
                        "WholeDay": False,
                        "StartTime": "2026-09-10T08:00:00+02:00",
                        "EndTime": "2026-09-10T15:30:00+02:00",
                    }
                ],
                "EventType": {"Id": "EX", "Abbrev": "exk", "Name": "exkurze"},
                "Classes": [{"Id": "XS", "Abbrev": "7.A", "Name": "7. A (celá třída)"}],
                "ClassSets": [],
                "Teachers": [{"Id": "U  12", "Abbrev": "Ha", "Name": "Hanáková Eva"}],
                "TeacherSets": [],
                "Rooms": [],
                "RoomSets": [],
                "Students": [],
                "Note": "Vezměte si svačinu.",
                "DateChanged": "2026-09-01T10:30:00+02:00",
            },
            {
                "Id": "TBVQN",
                "Title": "Zahájení školního roku",
                "Description": "",
                "Times": [
                    # Later occurrence first to verify sorting inside the event.
                    {
                        "WholeDay": False,
                        "StartTime": "2026-09-03T08:00:00+02:00",
                        "EndTime": "2026-09-03T10:45:00+02:00",
                    },
                    {
                        "WholeDay": True,
                        "StartTime": "2026-09-02T00:00:00+02:00",
                        "EndTime": "2026-09-02T23:59:00+02:00",
                    },
                ],
                "EventType": {"Id": "SA", "Abbrev": "škol", "Name": "školní akce"},
                "Classes": [
                    {"Id": "XS", "Abbrev": "1.A (celá)", "Name": "1. A (celá třída)"}
                ],
                "ClassSets": [],
                "Teachers": [{"Id": "U  12", "Abbrev": "Ha", "Name": "Příjmení jméno"}],
                "TeacherSets": [],
                "Rooms": [{"Id": "SR", "Abbrev": "1a", "Name": ""}],
                "RoomSets": [],
                "Students": [{"Id": "GQ1DS", "Abbrev": "", "Name": "Příjmení Jméno"}],
                "Note": None,
                "DateChanged": "2026-08-30T10:30:00+02:00",
            },
            {
                "Id": "HOL",
                "Title": "Podzimní prázdniny",
                "Times": [
                    {
                        "WholeDay": True,
                        "StartTime": "2026-10-29T00:00:00+01:00",
                        "EndTime": "2026-10-30T23:59:00+01:00",
                    }
                ],
                "EventType": {"Id": "PR", "Abbrev": "prázd", "Name": "prázdniny"},
            },
        ]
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


def test_endpoint_definitions():
    """The three event endpoints are GETs on the documented paths."""
    assert EndPoint.EVENTS.endpoint == "/api/3/events"
    assert EndPoint.EVENTS_MY.endpoint == "/api/3/events/my"
    assert EndPoint.EVENTS_PUBLIC.endpoint == "/api/3/events/public"
    assert all(
        ep.method == "get"
        for ep in (EndPoint.EVENTS, EndPoint.EVENTS_MY, EndPoint.EVENTS_PUBLIC)
    )
    assert ExportedEvents is Events


def test_parse_events_sorted_and_fields():
    """Events are parsed with all nested entities and sorted by start."""
    events = Events.parse(build_payload())

    assert isinstance(events, EventList)
    assert [ev.id for ev in events] == ["TBVQN", "EXK", "HOL"]

    first = events[0]
    assert first.title == "Zahájení školního roku"
    assert first.description == ""
    assert first.note == ""
    assert first.event_type == EventEntity(id="SA", abbrev="škol", name="školní akce")
    assert first.type_name == "školní akce"
    assert first.classes == [
        EventEntity(id="XS", abbrev="1.A (celá)", name="1. A (celá třída)")
    ]
    assert first.teachers[0].abbrev == "Ha"
    assert first.rooms[0].label == "1a"
    assert first.students[0].name == "Příjmení Jméno"
    assert first.date_changed == datetime(2026, 8, 30, 10, 30, tzinfo=TZ)

    # Occurrences are sorted inside the event.
    assert [t.whole_day for t in first.times] == [True, False]
    assert first.start == datetime(2026, 9, 2, 0, 0, tzinfo=TZ)
    assert first.end == datetime(2026, 9, 3, 10, 45, tzinfo=TZ)
    assert first.whole_day is False

    exk = events[1]
    assert exk.note == "Vezměte si svačinu."
    assert exk.description == "Sraz před školou."
    assert exk.whole_day is False

    hol = events[2]
    assert hol.whole_day is True
    assert hol.times[0].days == [date(2026, 10, 29), date(2026, 10, 30)]
    assert hol.classes == []
    assert hol.date_changed is None


def test_event_without_times():
    """An event without occurrences has no start or end and is never upcoming."""
    ev = Event(id="X", title="Bez času")
    assert ev.start is None
    assert ev.end is None
    assert ev.whole_day is False
    assert ev.is_upcoming(datetime(2000, 1, 1)) is False
    assert ev.occurs_on(date(2026, 9, 2)) is False
    assert ev.as_dict()["start"] is None


def test_lookup_helpers():
    """List helpers filter by id, day, range, upcoming state and type."""
    events = Events.parse(build_payload())

    assert events.get_by_id("EXK") is events[1]
    assert events.get_by_id("nope") is None

    assert [ev.id for ev in events.on_date(date(2026, 9, 3))] == ["TBVQN"]
    assert [ev.id for ev in events.on_date(datetime(2026, 10, 30, 12))] == ["HOL"]
    assert events.on_date(date(2026, 9, 4)) == []

    assert [ev.id for ev in events.between(date(2026, 9, 1), date(2026, 9, 30))] == [
        "TBVQN",
        "EXK",
    ]
    assert [ev.id for ev in events.between(datetime(2026, 10, 30, 8))] == ["HOL"]
    with pytest.raises(ValueError, match="to_date"):
        events.between(date(2026, 9, 2), date(2026, 9, 1))

    now = datetime(2026, 9, 10, 12, 0, tzinfo=TZ)
    assert [ev.id for ev in events.upcoming(now)] == ["EXK", "HOL"]
    # A naive now is interpreted in the event's own timezone.
    assert [ev.id for ev in events.upcoming(datetime(2026, 9, 10, 16, 0))] == ["HOL"]
    # Comparison with another timezone works as well.
    assert [
        ev.id for ev in events.upcoming(datetime(2026, 10, 30, 23, 30, tzinfo=UTC))
    ] == []

    assert [ev.id for ev in events.by_type("exk")] == ["EXK"]
    assert [ev.id for ev in events.by_type("SA")] == ["TBVQN"]
    assert [ev.id for ev in events.by_type("prázdniny")] == ["HOL"]
    assert events.by_type("x") == []


def test_upcoming_defaults_to_now():
    """Without an explicit now the current time is used."""
    future = datetime.now(TZ) + timedelta(days=1)
    past = datetime.now(TZ) - timedelta(days=1)
    events = EventList(
        [
            Event(
                id="F",
                title="f",
                times=[EventTime(future, future + timedelta(hours=1))],
            ),
            Event(
                id="P", title="p", times=[EventTime(past, past + timedelta(hours=1))]
            ),
        ]
    )
    assert [ev.id for ev in events.upcoming()] == ["F"]
    naive = datetime.now() + timedelta(days=1)
    assert Event(id="N", title="n", times=[EventTime(naive, naive)]).is_upcoming()


def test_as_dict_and_json_are_serialisable():
    """as_dict flattens datetimes to ISO strings and adds derived values."""
    events = Events.parse(build_payload())
    data = events.json()

    assert [d["id"] for d in data] == ["TBVQN", "EXK", "HOL"]
    first = data[0]
    assert first["start"] == "2026-09-02T00:00:00+02:00"
    assert first["end"] == "2026-09-03T10:45:00+02:00"
    assert first["whole_day"] is False
    assert first["times"][0] == {
        "start": "2026-09-02T00:00:00+02:00",
        "end": "2026-09-02T23:59:00+02:00",
        "whole_day": True,
    }
    assert first["event_type"] == {"id": "SA", "abbrev": "škol", "name": "školní akce"}
    assert first["date_changed"] == "2026-08-30T10:30:00+02:00"
    assert data[2]["whole_day"] is True
    assert data[2]["date_changed"] is None


def test_str_formats_event():
    """__str__ lists the times, participants and texts in Czech."""
    events = Events.parse(build_payload())
    text = str(events)

    assert "Akce id: TBVQN" in text
    assert "typ: školní akce" in text
    assert "kdy: 2026-09-02 (celý den)" in text
    assert "kdy: 2026-09-03 08:00 - 2026-09-03 10:45" in text
    assert "kdy: 2026-10-29 - 2026-10-30 (celé dny)" in text
    assert "třídy: 1. A (celá třída)" in text
    assert "místnosti: 1a" in text
    assert "žáci: Příjmení Jméno" in text
    assert "popis: Sraz před školou." in text
    assert "poznámka: Vezměte si svačinu." in text


def test_parse_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid entries, times and entities are skipped or coerced."""
    payload = {
        "Events": [
            "not a dict",
            {"Title": "bez id"},
            {
                "Id": "OK",
                "Title": None,
                "Times": [
                    "junk",
                    {"StartTime": "garbage", "EndTime": "2026-09-01T10:00:00+02:00"},
                    {"StartTime": "2026-09-01T08:00:00+02:00", "EndTime": None},
                    {
                        "StartTime": "2026-09-01T08:00:00+02:00",
                        "EndTime": "2026-09-01T09:00:00+02:00",
                    },
                ],
                "EventType": "not a dict",
                "Classes": "not a list",
                "Teachers": [None, {"Id": "T"}],
            },
        ]
    }
    with caplog.at_level(logging.WARNING):
        events = Events.parse(payload)

    assert [ev.id for ev in events] == ["OK"]
    ev = events[0]
    assert ev.title == ""
    assert len(ev.times) == 1
    assert ev.event_type is None
    assert ev.classes == []
    assert ev.teachers == [EventEntity(id="T", abbrev="", name="")]
    assert ev.teachers[0].label == "T"
    assert "Skipping invalid event entry" in caplog.text
    assert "Skipping event time without valid start/end" in caplog.text
    assert "Skipping invalid event time" in caplog.text

    assert Events.parse({}) == []
    assert Events.parse({"Events": None}) == []


def test_event_time_days_handles_reversed_range():
    """A reversed start/end still yields the start day."""
    t = EventTime(datetime(2026, 9, 2, 10), datetime(2026, 9, 1, 10))
    assert t.days == [date(2026, 9, 2)]


@pytest.mark.asyncio
async def test_fetch_scopes_and_params():
    """Fetch hits the endpoint of the scope and passes the from parameter."""
    dummy = DummyBakalari(build_payload())
    client = Events(dummy)  # type: ignore[arg-type]

    my = await client.fetch_my()
    assert dummy.calls[-1] == (EndPoint.EVENTS_MY, {"params": None})
    assert [ev.id for ev in my] == ["TBVQN", "EXK", "HOL"]
    assert client.get_last() is my
    assert client.get_last("my") is my
    assert client.get_last(EventScope.ALL) is None

    await client.fetch_all(from_date=date(2026, 9, 1))
    assert dummy.calls[-1] == (EndPoint.EVENTS, {"params": {"from": "2026-09-01"}})

    await client.fetch_public(from_date=datetime(2026, 9, 5, 13, 0))
    assert dummy.calls[-1] == (
        EndPoint.EVENTS_PUBLIC,
        {"params": {"from": "2026-09-05"}},
    )

    await client.fetch("public")
    assert dummy.calls[-1][0] == EndPoint.EVENTS_PUBLIC
    assert client.get_last(EventScope.PUBLIC) is not None

    with pytest.raises(ValueError):
        await client.fetch("nope")


@pytest.mark.asyncio
async def test_fetch_rejects_non_object():
    """A non-object response raises InvalidResponse and keeps the last list."""
    dummy = DummyBakalari(build_payload())
    client = Events(dummy)  # type: ignore[arg-type]
    first = await client.fetch_my()

    dummy.payload = ["not", "an", "object"]
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch_my()
    assert client.get_last() is first


@pytest.mark.asyncio
async def test_context_manager_delegates():
    """The client enters and exits the underlying Bakalari session."""
    dummy = DummyBakalari(build_payload())
    async with Events(dummy) as client:  # type: ignore[arg-type]
        assert isinstance(client, Events)
    assert dummy.entered == 1
    assert dummy.exited == 1


def test_is_upcoming_naive_event_with_aware_now():
    """A naive event compared with an aware now drops the timezone of now."""
    naive = datetime(2026, 9, 1, 10, 0)
    ev = Event(id="N", title="n", times=[EventTime(naive, naive)])
    assert ev.is_upcoming(datetime(2026, 9, 1, 9, 0, tzinfo=UTC)) is True
    assert ev.is_upcoming(datetime(2026, 9, 1, 11, 0, tzinfo=UTC)) is False


@pytest.mark.asyncio
async def test_cli_events_command(monkeypatch, capsys, tmp_path):
    """The CLI command prints, filters upcoming events and saves JSON."""
    dummy = DummyBakalari(build_payload())

    await bakalari_demo.events(Namespace(events_scope=None), dummy)
    assert dummy.calls[-1] == (EndPoint.EVENTS_MY, {"params": None})
    out = capsys.readouterr().out
    assert "Akce id: TBVQN" in out
    assert "Akce id: HOL" in out

    await bakalari_demo.events(
        Namespace(events_scope=EventScope.PUBLIC, events_from="2026-09-01"), dummy
    )
    assert dummy.calls[-1] == (
        EndPoint.EVENTS_PUBLIC,
        {"params": {"from": "2026-09-01"}},
    )
    capsys.readouterr()

    class Future(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 10, 1, tzinfo=tz)

    monkeypatch.setattr("async_bakalari_api.events.datetime", Future)
    await bakalari_demo.events(Namespace(events_upcoming=True), dummy)
    out = capsys.readouterr().out
    assert "Akce id: HOL" in out
    assert "Akce id: EXK" not in out

    monkeypatch.setattr("async_bakalari_api.events.datetime", datetime)
    dummy.payload = {"Events": []}
    await bakalari_demo.events(Namespace(), dummy)
    assert "Žádné akce." in capsys.readouterr().out

    dummy.payload = build_payload()
    target = tmp_path / "events.json"
    await bakalari_demo.events(Namespace(events_save=str(target)), dummy)
    assert "Akce uloženy do" in capsys.readouterr().out
    assert target.exists()
    assert b'"TBVQN"' in target.read_bytes()
