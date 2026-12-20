"""Tests for the FinalMarks module."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging

from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
from async_bakalari_api.final_marks import (
    CertificateTerm,
    CertificateTerms,
    FinalMark,
    FinalMarks,
    FinalSubject,
)
import pytest

TZ = timezone(timedelta(hours=1))


def build_term(school_year: str, semester: str, **overrides) -> dict:
    """Return one certificate term shaped like the documented response."""
    term = {
        "FinalMarks": [
            {
                "MarkDate": "2018-01-24T20:56:00+01:00",
                "EditDate": "2018-01-24T20:56:00+01:00",
                "MarkText": "1",
                "SubjectId": "26",
                "Id": f"{school_year}-{semester}-chv",
            },
            {
                "MarkDate": "2018-01-24T20:56:00+01:00",
                "EditDate": "2018-01-25T08:00:00+01:00",
                "MarkText": "2",
                "SubjectId": "28",
                "Id": f"{school_year}-{semester}-cjl",
            },
            {
                "MarkDate": "2018-01-27T18:14:00+01:00",
                "EditDate": "2018-01-27T18:14:00+01:00",
                "MarkText": "1",
                "SubjectId": "99",  # subject not listed on purpose
                "Id": f"{school_year}-{semester}-unknown",
            },
        ],
        "Subjects": [
            {"Id": "26", "Abbrev": "Chv", "Name": "Chování"},
            {"Id": "28", "Abbrev": "ČJL", "Name": "Český jazyk a literatura"},
            {"Id": "10", "Abbrev": "M", "Name": "Matematika"},
        ],
        "GradeName": "první",
        "Grade": 1,
        "YearInSchool": 1,
        "SchoolYear": school_year,
        "Semester": semester,
        "SemesterName": f"{semester}.",
        "Repeated": False,
        "Closed": True,
        "AchievementText": "prospěl s vyznamenáním",
        "MarksAverage": 1.23,
        "AbsentHours": 23,
        "NotExcusedHours": 0,
        "CertificateDate": "2018-01-31T00:00:00+01:00",
    }
    term.update(overrides)
    return term


def build_payload() -> dict:
    """Return a payload with three terms, oldest first."""
    return {
        "CertificateTerms": [
            build_term("2017/18", "1"),
            build_term("2017/18", "2", CertificateDate="2018-06-29T00:00:00+02:00"),
            build_term(
                "2018/19",
                "1",
                GradeName="druhý",
                Grade=2,
                YearInSchool=2,
                MarksAverage=1.5,
                AbsentHours=8,
                NotExcusedHours=2,
                CertificateDate="2019-01-31T00:00:00+01:00",
            ),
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
    """The final marks endpoint is a GET on the documented path."""
    assert EndPoint.MARKS_FINAL.endpoint == "/api/3/marks/final"
    assert EndPoint.MARKS_FINAL.method == "get"


def test_parse_terms_and_fields():
    """Terms keep the server order and all fields are parsed."""
    terms = FinalMarks.parse(build_payload())

    assert isinstance(terms, CertificateTerms)
    assert [(t.school_year, t.semester) for t in terms] == [
        ("2017/18", "1"),
        ("2017/18", "2"),
        ("2018/19", "1"),
    ]

    first = terms[0]
    assert first.semester_name == "1."
    assert first.grade == 1
    assert first.grade_name == "první"
    assert first.year_in_school == 1
    assert first.repeated is False
    assert first.closed is True
    assert first.achievement_text == "prospěl s vyznamenáním"
    assert first.marks_average == pytest.approx(1.23)
    assert first.absent_hours == 23
    assert first.not_excused_hours == 0
    assert first.certificate_date == datetime(2018, 1, 31, tzinfo=TZ)
    assert first.label == "2017/18, 1. pololetí"

    assert first.subjects[1] == FinalSubject(
        id="28", abbrev="ČJL", name="Český jazyk a literatura"
    )
    assert first.subjects[1].label == "Český jazyk a literatura"
    assert FinalSubject(id="X", abbrev="ab", name="").label == "ab"
    assert FinalSubject(id="X", abbrev=" ", name="").label == "X"

    mark = first.final_marks[1]
    assert mark == FinalMark(
        id="2017/18-1-cjl",
        subject_id="28",
        mark_text="2",
        mark_date=datetime(2018, 1, 24, 20, 56, tzinfo=TZ),
        edit_date=datetime(2018, 1, 25, 8, 0, tzinfo=TZ),
    )


def test_term_helpers():
    """Subject lookup, pairing and per-subject marks work with unknown subjects."""
    term = FinalMarks.parse(build_payload())[0]

    assert term.subject("26").abbrev == "Chv"
    assert term.subject("nope") is None
    assert term.subject_name("28") == "Český jazyk a literatura"
    assert term.subject_name("99") == "99"

    pairs = term.marks_with_subjects()
    assert [(s.abbrev if s else None, m.mark_text) for s, m in pairs] == [
        ("Chv", "1"),
        ("ČJL", "2"),
        (None, "1"),
    ]

    assert term.mark_for_subject("28").mark_text == "2"
    assert term.mark_for_subject("10") is None


def test_list_helpers():
    """latest, by_school_year and school_years."""
    terms = FinalMarks.parse(build_payload())

    assert terms.latest() is terms[2]
    assert [t.semester for t in terms.by_school_year("2017/18")] == ["1", "2"]
    assert terms.by_school_year("1999/00") == []
    assert terms.school_years() == ["2017/18", "2018/19"]

    empty = CertificateTerms()
    assert empty.latest() is None
    assert empty.school_years() == []
    assert empty.json() == []
    assert str(empty) == ""


def test_as_dict_and_json():
    """as_dict flattens datetimes to ISO strings and adds the label."""
    terms = FinalMarks.parse(build_payload())
    data = terms.json()

    assert len(data) == 3
    first = data[0]
    assert first["label"] == "2017/18, 1. pololetí"
    assert first["certificate_date"] == "2018-01-31T00:00:00+01:00"
    assert first["marks_average"] == pytest.approx(1.23)
    assert first["subjects"][0] == {"id": "26", "abbrev": "Chv", "name": "Chování"}
    assert first["final_marks"][1] == {
        "id": "2017/18-1-cjl",
        "subject_id": "28",
        "mark_text": "2",
        "mark_date": "2018-01-24T20:56:00+01:00",
        "edit_date": "2018-01-25T08:00:00+01:00",
    }

    bare = CertificateTerm(
        final_marks=[FinalMark(id="x", subject_id="1", mark_text="3")]
    )
    assert bare.as_dict()["certificate_date"] is None
    assert bare.as_dict()["final_marks"][0]["mark_date"] is None
    assert bare.label == ""


def test_format_and_str():
    """Format renders a Czech header and a subject table."""
    terms = FinalMarks.parse(build_payload())
    text = terms[2].format()

    assert text.splitlines()[0] == "2018/19, 1. pololetí"
    assert "ročník: druhý" in text
    assert "prospěch: prospěl s vyznamenáním" in text
    assert "průměr: 1.50" in text
    assert "zameškáno: 8 hodin (neomluvených 2)" in text
    assert "  Chování                   1" in text
    assert "  Český jazyk a literatura  2" in text
    assert "  99                        1" in text
    assert str(terms[2]) == text
    assert str(terms).count("pololetí") == 3

    bare = CertificateTerm()
    assert bare.format() == "vysvědčení"
    partial = CertificateTerm(school_year="2020/21", absent_hours=3)
    assert partial.format() == "2020/21\nzameškáno: 3 hodin"


def test_parse_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid terms, marks and subjects are skipped, values coerced."""
    payload = {
        "CertificateTerms": [
            "not a dict",
            {
                "FinalMarks": [
                    "junk",
                    {"MarkText": "1", "SubjectId": "26"},
                    {
                        "Id": "ok",
                        "MarkText": None,
                        "SubjectId": None,
                        "MarkDate": "garbage",
                    },
                ],
                "Subjects": ["junk", {"Abbrev": "M"}, {"Id": "10"}],
                "Grade": "2",
                "YearInSchool": "x",
                "MarksAverage": "1.5",
                "AbsentHours": True,
                "NotExcusedHours": None,
                "CertificateDate": None,
                "Repeated": None,
                "Closed": 1,
            },
        ]
    }
    with caplog.at_level(logging.WARNING):
        terms = FinalMarks.parse(payload)

    assert len(terms) == 1
    term = terms[0]
    assert [m.id for m in term.final_marks] == ["ok"]
    assert term.final_marks[0].mark_text == ""
    assert term.final_marks[0].subject_id == ""
    assert term.final_marks[0].mark_date is None
    assert term.subjects == [FinalSubject(id="10", abbrev="", name="")]
    assert term.grade == 2
    assert term.year_in_school is None
    assert term.marks_average == pytest.approx(1.5)
    assert term.absent_hours is None
    assert term.not_excused_hours is None
    assert term.certificate_date is None
    assert term.repeated is False
    assert term.closed is True
    assert "Skipping invalid certificate term" in caplog.text
    assert "Skipping invalid final mark " in caplog.text
    assert "Skipping invalid final mark subject" in caplog.text

    assert FinalMarks.parse({}) == []
    assert FinalMarks.parse({"CertificateTerms": None}) == []

    averages = FinalMarks.parse(
        {
            "CertificateTerms": [
                {"MarksAverage": None},
                {"MarksAverage": True},
                {"MarksAverage": "abc"},
                {"MarksAverage": 2},
            ]
        }
    )
    assert [t.marks_average for t in averages] == [None, None, None, 2.0]


@pytest.mark.asyncio
async def test_fetch_records_endpoint_and_caches():
    """Fetch hits the endpoint without params and stores the result."""
    dummy = DummyBakalari(build_payload())
    client = FinalMarks(dummy)  # type: ignore[arg-type]

    assert client.get_last() is None
    terms = await client.fetch()
    assert dummy.calls == [(EndPoint.MARKS_FINAL, {})]
    assert len(terms) == 3
    assert client.get_last() is terms


@pytest.mark.asyncio
async def test_fetch_rejects_non_object():
    """A non-object response raises InvalidResponse and keeps the last list."""
    dummy = DummyBakalari(build_payload())
    client = FinalMarks(dummy)  # type: ignore[arg-type]
    first = await client.fetch()

    dummy.payload = ["not", "an", "object"]
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch()
    assert client.get_last() is first


@pytest.mark.asyncio
async def test_context_manager_delegates():
    """The client enters and exits the underlying Bakalari session."""
    dummy = DummyBakalari(build_payload())
    async with FinalMarks(dummy) as client:  # type: ignore[arg-type]
        assert isinstance(client, FinalMarks)
    assert dummy.entered == 1
    assert dummy.exited == 1
