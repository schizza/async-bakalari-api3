"""Tests for the Measures module."""

from __future__ import annotations

from datetime import date
import logging

from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
from async_bakalari_api.measures import Measure, MeasureList, Measures
import pytest


def build_payload() -> dict:
    """Return a payload shaped like the documented endpoint response."""
    return {
        "PedagogicalMeasures": [
            # Older entry first to verify sorting.
            {
                "SchoolYear": "2017/18",
                "Semester": "2",
                "TypeLabel": "pochvala třídního učitele",
                "Date": "2018-04-16T00:00:00+02:00",
                "TypeId": "pTU",
                "Text": "za &#250;čast v olympi&#225;d&#225;ch z odborn&#253;ch předmětů",
            },
            {
                "SchoolYear": "2018/19",
                "Semester": "2",
                "TypeLabel": "důtka třídního učitele",
                "Date": "2019-02-18T00:00:00+01:00",
                "TypeId": "dTU",
                "Text": "Důtka tř&#237;dn&#237;ho učitele za nevhodn&#233; chov&#225;n&#237;",
            },
            {
                "SchoolYear": "2018/19",
                "Semester": "1",
                "TypeLabel": "pochvala ředitele školy",
                "Date": "2018-12-20T00:00:00+01:00",
                "TypeId": "pŘŠ",
                "Text": "za reprezentaci školy",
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


def test_endpoint_definition():
    """The measures endpoint is a GET on the documented path."""
    assert EndPoint.MARKS_MEASURES.endpoint == "/api/3/marks/measures"
    assert EndPoint.MARKS_MEASURES.method == "get"


def test_parse_sorted_newest_first_and_entities_decoded():
    """Measures are parsed, HTML entities decoded and sorted newest first."""
    measures = Measures.parse(build_payload())

    assert isinstance(measures, MeasureList)
    assert [m.type_id for m in measures] == ["dTU", "pŘŠ", "pTU"]
    assert measures[0] == Measure(
        school_year="2018/19",
        semester="2",
        type_label="důtka třídního učitele",
        date=date(2019, 2, 18),
        type_id="dTU",
        text="Důtka třídního učitele za nevhodné chování",
    )
    assert measures[2].text == "za účast v olympiádách z odborných předmětů"


def test_is_praise_heuristic():
    """Praise is detected by the type code, with the label as a fallback."""
    assert Measure("", "", "pochvala", None, "pTU", "").is_praise is True
    assert Measure("", "", "pochvala", None, "pŘŠ", "").is_praise is True
    assert Measure("", "", "důtka", None, "dTU", "").is_praise is False
    assert Measure("", "", "napomenutí", None, "nTU", "").is_praise is False
    # Without a code the label decides.
    assert Measure("", "", "Pochvala ředitele", None, "", "").is_praise is True
    assert Measure("", "", "důtka ředitele", None, " ", "").is_praise is False


def test_lookup_helpers():
    """Filters by school year, kind and recency."""
    measures = Measures.parse(build_payload())

    assert [m.type_id for m in measures.by_school_year("2018/19")] == ["dTU", "pŘŠ"]
    assert measures.by_school_year("2000/01") == []
    assert [m.type_id for m in measures.praises()] == ["pŘŠ", "pTU"]
    assert [m.type_id for m in measures.reprimands()] == ["dTU"]
    assert [m.type_id for m in measures.latest()] == ["dTU"]
    assert [m.type_id for m in measures.latest(2)] == ["dTU", "pŘŠ"]
    assert measures.latest(0) == []
    assert len(measures.latest(10)) == 3


def test_json_and_str():
    """as_dict flattens the date and adds is_praise, __str__ is Czech."""
    measures = Measures.parse(build_payload())
    data = measures.json()

    assert data[0]["date"] == "2019-02-18"
    assert data[0]["is_praise"] is False
    assert data[1]["is_praise"] is True
    assert data[2]["text"] == "za účast v olympiádách z odborných předmětů"

    text = str(measures)
    assert "opatření: důtka třídního učitele" in text
    assert "pochvala: pochvala ředitele školy" in text
    assert "datum: 2019-02-18" in text
    assert "školní rok: 2018/19, pololetí: 2" in text
    assert "text: za reprezentaci školy" in text


def test_parse_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid entries are skipped, missing fields coerced, undated entries last."""
    payload = {
        "PedagogicalMeasures": [
            "junk",
            {"TypeId": None, "Text": None, "Date": "garbage"},
            {"TypeId": "pTU", "Date": "2020-01-01T00:00:00+01:00"},
            {"TypeId": "dTU", "Date": None},
        ]
    }
    with caplog.at_level(logging.WARNING):
        measures = Measures.parse(payload)

    assert [m.type_id for m in measures] == ["pTU", "", "dTU"]
    assert measures[1].date is None
    assert measures[1].text == ""
    assert measures[1].as_dict()["date"] is None
    assert "bez data" in str(measures[1])
    assert "Skipping invalid measure entry" in caplog.text
    assert Measures.parse({}) == []
    assert Measures.parse({"PedagogicalMeasures": None}) == []


@pytest.mark.asyncio
async def test_fetch_and_invalid_response():
    """Fetch hits the endpoint, remembers the result and rejects non-objects."""
    dummy = DummyBakalari(build_payload())
    client = Measures(dummy)  # type: ignore[arg-type]

    assert client.get_last() is None
    measures = await client.fetch()
    assert dummy.calls == [(EndPoint.MARKS_MEASURES, {})]
    assert len(measures) == 3
    assert client.get_last() is measures

    dummy.payload = ["not", "an", "object"]
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch()
    assert client.get_last() is measures


@pytest.mark.asyncio
async def test_context_manager_delegates():
    """The client enters and exits the underlying Bakalari session."""
    dummy = DummyBakalari(build_payload())
    async with Measures(dummy) as client:  # type: ignore[arg-type]
        assert isinstance(client, Measures)
    assert dummy.entered == 1
    assert dummy.exited == 1
