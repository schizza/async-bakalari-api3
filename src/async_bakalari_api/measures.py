"""Module for working with pedagogical measures using Bakalari API v3.

``GET /api/3/marks/measures`` returns the praises and reprimands (pochvaly a
důtky, "výchovná opatření") of the student for the whole time of study.
The server encodes the text with HTML numeric entities (``&#237;``), the
parser decodes them.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
import html
import logging
from types import TracebackType
from typing import Any, Self

from dateutil import parser as dt_parser

from .bakalari import Bakalari
from .const import EndPoint
from .exceptions import Ex

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Measure:
    """One pedagogical measure (praise or reprimand).

    ``type_id`` is the school's code of the measure, for example ``pTU``
    (pochvala třídního učitele) or ``dTU`` (důtka třídního učitele).
    """

    school_year: str
    semester: str
    type_label: str
    date: date | None
    type_id: str
    text: str

    @property
    def is_praise(self) -> bool:
        """Return True when the measure is a praise rather than a reprimand.

        The API does not flag the kind of the measure.
        This heuristic follows the Bakaláři codes, where praises start with
        ``p`` (``pTU``, ``pŘŠ``) and reprimands with ``n``, ``d`` or ``s``
        (napomenutí, důtka, snížená známka z chování).
        When the code is missing, the label is searched for ``pochval``.
        """
        code = self.type_id.strip().casefold()
        if code:
            return code.startswith("p")
        return "pochval" in self.type_label.casefold()

    def as_dict(self) -> dict[str, Any]:
        """Return the measure as a JSON-serialisable dict."""
        return {
            **asdict(self),
            "date": self.date.isoformat() if self.date else None,
            "is_praise": self.is_praise,
        }

    def __str__(self) -> str:
        """Return a human readable description of the measure."""
        when = self.date.isoformat() if self.date else "bez data"
        kind = "pochvala" if self.is_praise else "opatření"
        lines = [
            f"{kind}: {self.type_label}",
            f"datum: {when}",
            f"školní rok: {self.school_year}, pololetí: {self.semester}",
        ]
        if self.text:
            lines.append(f"text: {self.text}")
        return "\n".join(lines) + "\n"


class MeasureList(list[Measure]):
    """List of measures sorted newest first, with lookup helpers."""

    def __str__(self) -> str:
        """Return string representation of all measures."""
        return "\n".join(str(m) for m in self)

    def json(self) -> list[dict[str, Any]]:
        """Return JSON-serialisable representation of the measures."""
        return [m.as_dict() for m in self]

    def by_school_year(self, school_year: str) -> list[Measure]:
        """Return measures of the given school year (for example ``"2018/19"``)."""
        return [m for m in self if m.school_year == school_year]

    def praises(self) -> list[Measure]:
        """Return only praises."""
        return [m for m in self if m.is_praise]

    def reprimands(self) -> list[Measure]:
        """Return only reprimands and other disciplinary measures."""
        return [m for m in self if not m.is_praise]

    def latest(self, n: int = 1) -> list[Measure]:
        """Return the ``n`` newest measures."""
        if n <= 0:
            return []
        return list(self[:n])


class Measures:
    """Client for fetching and parsing the pedagogical measures endpoint."""

    def __init__(self, bakalari: Bakalari) -> None:
        """Initialize Measures client."""
        self.bakalari: Bakalari = bakalari
        self._last: MeasureList | None = None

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

    async def fetch(self) -> MeasureList:
        """Fetch and parse the pedagogical measures.

        Raises:
            Ex.InvalidResponse: when the server does not return a JSON object.

        """
        log.debug("Fetching pedagogical measures")
        data = await self.bakalari.send_auth_request(EndPoint.MARKS_MEASURES)
        if not isinstance(data, dict):
            raise Ex.InvalidResponse(
                f"Measures endpoint returned {type(data).__name__}, expected an object"
            )
        measures = self.parse(data)
        self._last = measures
        return measures

    def get_last(self) -> MeasureList | None:
        """Return the last fetched list, if any."""
        return self._last

    @staticmethod
    def parse(data: dict[str, Any]) -> MeasureList:
        """Parse the raw endpoint payload into a ``MeasureList``.

        Entries that are not objects are skipped with a warning.
        HTML entities in the text and label are decoded.
        Measures are sorted newest first, entries without a date last.
        """
        measures = MeasureList()
        raw_measures = data.get("PedagogicalMeasures")
        for raw in raw_measures if isinstance(raw_measures, list) else []:
            if not isinstance(raw, dict):
                log.warning("Skipping invalid measure entry %r", raw)
                continue
            measures.append(
                Measure(
                    school_year=_as_str(raw.get("SchoolYear")),
                    semester=_as_str(raw.get("Semester")),
                    type_label=html.unescape(_as_str(raw.get("TypeLabel"))),
                    date=_parse_date(raw.get("Date")),
                    type_id=_as_str(raw.get("TypeId")),
                    text=html.unescape(_as_str(raw.get("Text"))),
                )
            )
        measures.sort(
            key=lambda m: (m.date is None, -(m.date.toordinal() if m.date else 0))
        )
        return measures


def _as_str(value: Any) -> str:
    return "" if value is None else str(value)


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return dt_parser.parse(value).date()
    except (ValueError, OverflowError):
        return None
