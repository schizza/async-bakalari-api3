"""Module for working with school events (akce) using Bakalari API v3.

The server exposes three lists under ``/api/3/events``:

* ``/events`` - every event the user is allowed to see,
* ``/events/my`` - events the user (or the linked student) takes part in,
* ``/events/public`` - events marked as public by the school.

Without the ``from`` query parameter the server returns the whole school year.
With it the list starts at that date.
Around the middle of the summer holidays the server stops serving the past
school year and returns an empty list.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from enum import StrEnum
import logging
from types import TracebackType
from typing import Any, Self

from dateutil import parser as dt_parser

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)


class EventScope(StrEnum):
    """Which list of events to fetch."""

    ALL = "all"
    MY = "my"
    PUBLIC = "public"


_SCOPE_ENDPOINTS: dict[EventScope, EndPoint] = {
    EventScope.ALL: EndPoint.EVENTS,
    EventScope.MY: EndPoint.EVENTS_MY,
    EventScope.PUBLIC: EndPoint.EVENTS_PUBLIC,
}


@dataclass(frozen=True)
class EventEntity:
    """A class, teacher, room, student or event type attached to an event."""

    id: str
    abbrev: str
    name: str

    @property
    def label(self) -> str:
        """Human readable label: name, abbreviation or id, whichever is set."""
        return self.name.strip() or self.abbrev.strip() or self.id


@dataclass(frozen=True)
class EventTime:
    """One occurrence of an event.

    ``whole_day`` events keep the times the server sent, typically midnight to
    23:59 of the same day.
    """

    start: datetime
    end: datetime
    whole_day: bool = False

    @property
    def days(self) -> list[date]:
        """Calendar days covered by this occurrence, in order."""
        first = self.start.date()
        last = self.end.date()
        if last < first:
            return [first]
        return [
            date.fromordinal(o) for o in range(first.toordinal(), last.toordinal() + 1)
        ]

    def occurs_on(self, day: date | datetime) -> bool:
        """Return True when the occurrence touches the given calendar day."""
        if isinstance(day, datetime):
            day = day.date()
        return self.start.date() <= day <= self.end.date()


@dataclass(frozen=True)
class Event:
    """One school event.

    ``times`` holds every occurrence of the event sorted by start.
    The ``*_sets`` lists are groups of classes, teachers or rooms the server
    may send instead of (or next to) the individual entities.
    """

    id: str
    title: str
    description: str = ""
    note: str = ""
    times: list[EventTime] = field(default_factory=list)
    event_type: EventEntity | None = None
    classes: list[EventEntity] = field(default_factory=list)
    class_sets: list[EventEntity] = field(default_factory=list)
    teachers: list[EventEntity] = field(default_factory=list)
    teacher_sets: list[EventEntity] = field(default_factory=list)
    rooms: list[EventEntity] = field(default_factory=list)
    room_sets: list[EventEntity] = field(default_factory=list)
    students: list[EventEntity] = field(default_factory=list)
    date_changed: datetime | None = None

    @property
    def start(self) -> datetime | None:
        """Start of the first occurrence, ``None`` when the event has no times."""
        return self.times[0].start if self.times else None

    @property
    def end(self) -> datetime | None:
        """End of the last occurrence, ``None`` when the event has no times."""
        return max((t.end for t in self.times), default=None)

    @property
    def whole_day(self) -> bool:
        """Return True when every occurrence is a whole-day one."""
        return bool(self.times) and all(t.whole_day for t in self.times)

    @property
    def type_name(self) -> str:
        """Name of the event type or an empty string."""
        return self.event_type.label if self.event_type else ""

    def occurs_on(self, day: date | datetime) -> bool:
        """Return True when any occurrence touches the given calendar day."""
        return any(t.occurs_on(day) for t in self.times)

    def is_upcoming(self, now: datetime | None = None) -> bool:
        """Return True when the event has not ended yet.

        Naive ``now`` values are compared in the timezone of the event itself.
        """
        end = self.end
        if end is None:
            return False
        return end >= _align(now, end)

    def as_dict(self) -> dict[str, Any]:
        """Return the event as a JSON-serialisable dict."""
        data = asdict(self)
        data["times"] = [
            {
                "start": t.start.isoformat(),
                "end": t.end.isoformat(),
                "whole_day": t.whole_day,
            }
            for t in self.times
        ]
        data["start"] = self.start.isoformat() if self.start else None
        data["end"] = self.end.isoformat() if self.end else None
        data["whole_day"] = self.whole_day
        data["date_changed"] = (
            self.date_changed.isoformat() if self.date_changed else None
        )
        return data

    def __str__(self) -> str:
        """Return a human readable description of the event."""
        lines = [f"Akce id: {self.id}", f"název: {self.title}"]
        if self.event_type:
            lines.append(f"typ: {self.event_type.label}")
        for t in self.times:
            if t.whole_day:
                first, last = t.start.date(), t.end.date()
                when = (
                    f"{first.isoformat()} (celý den)"
                    if first == last
                    else f"{first.isoformat()} - {last.isoformat()} (celé dny)"
                )
            else:
                when = f"{t.start:%Y-%m-%d %H:%M} - {t.end:%Y-%m-%d %H:%M}"
            lines.append(f"kdy: {when}")
        for label, items in (
            ("třídy", self.classes + self.class_sets),
            ("učitelé", self.teachers + self.teacher_sets),
            ("místnosti", self.rooms + self.room_sets),
            ("žáci", self.students),
        ):
            names = [e.label for e in items if e.label]
            if names:
                lines.append(f"{label}: {', '.join(names)}")
        if self.description:
            lines.append(f"popis: {self.description}")
        if self.note:
            lines.append(f"poznámka: {self.note}")
        return "\n".join(lines) + "\n"


class EventList(list[Event]):
    """List of events with lookup helpers.

    The list is sorted by the start of the first occurrence; events without
    any occurrence come last.
    """

    def __str__(self) -> str:
        """Return string representation of all events."""
        return "\n".join(str(ev) for ev in self)

    def json(self) -> list[dict[str, Any]]:
        """Return JSON-serialisable representation of the events."""
        return [ev.as_dict() for ev in self]

    def get_by_id(self, id: str) -> Event | None:
        """Return the event with the given id."""
        for ev in self:
            if ev.id == id:
                return ev
        return None

    def on_date(self, day: date | datetime) -> list[Event]:
        """Return events that touch the given calendar day."""
        return [ev for ev in self if ev.occurs_on(day)]

    def between(
        self, from_date: date | datetime, to_date: date | datetime | None = None
    ) -> list[Event]:
        """Return events with an occurrence inside the inclusive day range."""
        start = from_date.date() if isinstance(from_date, datetime) else from_date
        if to_date is None:
            end = start
        else:
            end = to_date.date() if isinstance(to_date, datetime) else to_date
        if end < start:
            raise ValueError("`to_date` must be after or equal to `from_date`")
        return [
            ev
            for ev in self
            if any(t.start.date() <= end and t.end.date() >= start for t in ev.times)
        ]

    def upcoming(self, now: datetime | None = None) -> list[Event]:
        """Return events that have not ended yet, soonest first."""
        return [ev for ev in self if ev.is_upcoming(now)]

    def by_type(self, event_type: str) -> list[Event]:
        """Return events whose type matches the given id, abbreviation or name."""
        return [
            ev
            for ev in self
            if ev.event_type
            and event_type
            in (ev.event_type.id, ev.event_type.abbrev, ev.event_type.name)
        ]


class Events:
    """Client for fetching and parsing the events endpoints."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize Events client."""
        self.bakalari: Bakalari = bakalari
        self._last: dict[EventScope, EventList] = {}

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
        self,
        scope: EventScope | str = EventScope.MY,
        from_date: datetime | date | None = None,
    ) -> EventList:
        """Fetch events of the given scope.

        Args:
            scope: ``EventScope.ALL``, ``EventScope.MY`` or ``EventScope.PUBLIC``.
            from_date: first day to include, the whole school year when ``None``.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        scope = EventScope(scope)
        params: dict[str, str] | None = None
        if from_date is not None:
            params = {"from": _format_date(from_date)}

        log.debug(f"Fetching {scope.value} events params={params}")
        data = await self.bakalari.send_auth_request(
            request_endpoint=_SCOPE_ENDPOINTS[scope],
            params=params,
        )
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Events endpoint returned {type(data).__name__}, expected an object"
            )
        events = self.parse(data)
        self._last[scope] = events
        return events

    async def fetch_all(self, from_date: datetime | date | None = None) -> EventList:
        """Fetch every event visible to the user."""
        return await self.fetch(EventScope.ALL, from_date)

    async def fetch_my(self, from_date: datetime | date | None = None) -> EventList:
        """Fetch events the user takes part in."""
        return await self.fetch(EventScope.MY, from_date)

    async def fetch_public(self, from_date: datetime | date | None = None) -> EventList:
        """Fetch the school's public events."""
        return await self.fetch(EventScope.PUBLIC, from_date)

    def get_last(self, scope: EventScope | str = EventScope.MY) -> EventList | None:
        """Return the last fetched list of the given scope, if any."""
        return self._last.get(EventScope(scope))

    @staticmethod
    def parse(data: dict[str, Any]) -> EventList:
        """Parse the raw endpoint payload into an ``EventList``.

        Entries without an ``Id`` and occurrences without parsable times are
        skipped with a warning.
        """
        events = EventList()
        raw_events = data.get("Events")
        for raw in raw_events if isinstance(raw_events, list) else []:
            if not isinstance(raw, dict) or not raw.get("Id"):
                log.warning("Skipping invalid event entry %r", raw)
                continue
            events.append(_parse_event(raw))
        events.sort(key=lambda ev: (ev.start is None, ev.start or datetime.min))
        return events


def _parse_event(raw: dict[str, Any]) -> Event:
    times: list[EventTime] = []
    raw_times = raw.get("Times")
    for item in raw_times if isinstance(raw_times, list) else []:
        if not isinstance(item, dict):
            log.warning("Skipping invalid event time %r", item)
            continue
        start = _parse_datetime(item.get("StartTime"))
        end = _parse_datetime(item.get("EndTime"))
        if start is None or end is None:
            log.warning("Skipping event time without valid start/end %r", item)
            continue
        times.append(
            EventTime(start=start, end=end, whole_day=bool(item.get("WholeDay")))
        )
    times.sort(key=lambda t: t.start)

    return Event(
        id=str(raw.get("Id")),
        title=_as_str(raw.get("Title")),
        description=_as_str(raw.get("Description")),
        note=_as_str(raw.get("Note")),
        times=times,
        event_type=_parse_entity(raw.get("EventType")),
        classes=_parse_entities(raw.get("Classes")),
        class_sets=_parse_entities(raw.get("ClassSets")),
        teachers=_parse_entities(raw.get("Teachers")),
        teacher_sets=_parse_entities(raw.get("TeacherSets")),
        rooms=_parse_entities(raw.get("Rooms")),
        room_sets=_parse_entities(raw.get("RoomSets")),
        students=_parse_entities(raw.get("Students")),
        date_changed=_parse_datetime(raw.get("DateChanged")),
    )


def _parse_entity(raw: Any) -> EventEntity | None:
    if not isinstance(raw, dict):
        return None
    return EventEntity(
        id=_as_str(raw.get("Id")),
        abbrev=_as_str(raw.get("Abbrev")),
        name=_as_str(raw.get("Name")),
    )


def _parse_entities(raw: Any) -> list[EventEntity]:
    if not isinstance(raw, list):
        return []
    return [ent for item in raw if (ent := _parse_entity(item)) is not None]


def _parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return dt_parser.parse(value)
    except (ValueError, OverflowError):
        return None


def _as_str(value: Any) -> str:
    return "" if value is None else str(value)


def _format_date(value: datetime | date) -> str:
    """Format a date as the ``YYYY-MM-DD`` string the API expects."""
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime("%Y-%m-%d")


def _align(now: datetime | None, reference: datetime) -> datetime:
    """Return ``now`` made comparable with ``reference`` (aware vs. naive)."""
    if now is None:
        now = datetime.now(reference.tzinfo) if reference.tzinfo else datetime.now()
    elif reference.tzinfo and now.tzinfo is None:
        now = now.replace(tzinfo=reference.tzinfo)
    elif reference.tzinfo is None and now.tzinfo is not None:
        now = now.replace(tzinfo=None)
    return now
