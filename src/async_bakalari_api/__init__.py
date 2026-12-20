"""Async client to communicate with Bakalari API v3."""

from .absence import Absence, AbsenceReport
from .bakalari import Bakalari
from .bakalari_demo import main
from .datastructure import Credentials, Schools
from .events import Event, EventList, Events, EventScope
from .exceptions import Ex
from .homeworks import Homeworks
from .komens import Komens
from .logger_api import configure_logging
from .marks import Marks
from .timetable import Timetable

__all__ = [
    "Absence",
    "AbsenceReport",
    "Bakalari",
    "Credentials",
    "Event",
    "EventList",
    "EventScope",
    "Events",
    "Ex",
    "main",
    "Schools",
    "Homeworks",
    "Komens",
    "Marks",
    "Timetable",
    "configure_logging",
]
