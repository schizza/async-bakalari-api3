"""Tests for the Subjects module."""

from __future__ import annotations

from datetime import date, datetime
import logging

from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
from async_bakalari_api.subjects import (
    Subject,
    SubjectEntity,
    SubjectList,
    Subjects,
    SubjectThemes,
    Teacher,
    Theme,
    ThemeList,
)
import pytest


def build_payload() -> dict:
    """Return a payload shaped like the documented subjects response."""
    return {
        "Subjects": [
            {
                "SubjectID": "28",
                "SubjectName": "Český jazyk a literatura",
                "SubjectAbbrev": "ČJL",
                "TeacherID": "UZBNM",
                "TeacherName": "Příjmení jméno",
                "TeacherAbbrev": "Př",
                "TeacherEmail": "email@skola.cz",
                "TeacherWeb": "",
                "TeacherSchoolPhone": None,
                "TeacherHomePhone": None,
                "TeacherMobilePhone": None,
            },
            {
                "SubjectID": "10",
                "SubjectName": "Matematika",
                "SubjectAbbrev": "M",
                "TeacherID": "UQBOA",
                "TeacherName": "Nováková Jana",
                "TeacherAbbrev": "No",
                "TeacherEmail": "novakova@skola.cz",
                "TeacherWeb": "https://skola.cz/novakova",
                "TeacherSchoolPhone": "123 456 789",
                "TeacherHomePhone": "",
                "TeacherMobilePhone": "777 888 999",
            },
            {
                "SubjectID": "TV 1",
                "SubjectName": "Tělesná výchova",
                "SubjectAbbrev": "TV",
                "TeacherID": None,
            },
        ]
    }


def build_themes_payload() -> dict:
    """Return a payload shaped like the documented themes response."""
    return {
        "Subject": {"Id": "28", "Abbrev": "ČJL", "Name": "Český jazyk a literatura"},
        "Themes": [
            # Later theme first to verify sorting.
            {
                "Date": "2026-09-05T00:00:00+02:00",
                "Theme": "D a VJR",
                "Note": "",
                "HourCaption": "6. hod",
                "LessonLabel": "2",
            },
            {
                "Date": "2026-09-03T00:00:00+02:00",
                "Theme": "Světový realismus",
                "Note": "domácí četba",
                "HourCaption": "1. hod",
                "LessonLabel": "1",
            },
            {
                "Date": "2026-09-10T00:00:00+02:00",
                "Theme": "Opakování",
                "Note": None,
                "HourCaption": "1. hod",
                "LessonLabel": "3",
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


def test_endpoint_definitions():
    """The subjects endpoints are GETs on the documented paths."""
    assert EndPoint.SUBJECTS.endpoint == "/api/3/subjects"
    assert EndPoint.SUBJECTS.method == "get"
    assert EndPoint.SUBJECT_THEMES.endpoint == "/api/3/subjects/themes"
    assert EndPoint.SUBJECT_THEMES.method == "get"


def test_parse_subjects_and_teachers():
    """Subjects carry their teacher, nulls become empty strings."""
    subjects = Subjects.parse(build_payload())

    assert isinstance(subjects, SubjectList)
    assert [s.id for s in subjects] == ["28", "10", "TV 1"]

    cjl = subjects[0]
    assert cjl == Subject(
        id="28",
        name="Český jazyk a literatura",
        abbrev="ČJL",
        teacher=Teacher(
            id="UZBNM",
            name="Příjmení jméno",
            abbrev="Př",
            email="email@skola.cz",
        ),
    )
    assert cjl.teacher is not None
    assert cjl.teacher.school_phone == ""
    assert cjl.teacher.phones == []
    assert cjl.teacher.label == "Příjmení jméno"

    math = subjects[1]
    assert math.teacher is not None
    assert math.teacher.phones == ["123 456 789", "777 888 999"]
    assert math.teacher.web == "https://skola.cz/novakova"

    # No TeacherID means no teacher at all.
    assert subjects[2].teacher is None


def test_teacher_label_fallbacks():
    """Label falls back to abbreviation and then to id."""
    assert Teacher(id="T1", abbrev="Ab").label == "Ab"
    assert Teacher(id="T1", name="  ").label == "T1"


def test_subject_lookup_helpers():
    """Lookup by id and by abbreviation (case insensitive)."""
    subjects = Subjects.parse(build_payload())

    assert subjects.get_by_id("10") is subjects[1]
    assert subjects.get_by_id("nope") is None
    assert subjects.get_by_abbrev("čjl") is subjects[0]
    assert subjects.get_by_abbrev("M") is subjects[1]
    assert subjects.get_by_abbrev("X") is None


def test_subject_json_and_str():
    """as_dict/json are serialisable, __str__ lists teacher contacts in Czech."""
    subjects = Subjects.parse(build_payload())
    data = subjects.json()

    assert data[0]["id"] == "28"
    assert data[0]["teacher"]["email"] == "email@skola.cz"
    assert data[2]["teacher"] is None

    text = str(subjects)
    assert "Předmět id: 10" in text
    assert "učitel: Nováková Jana" in text
    assert "e-mail: novakova@skola.cz" in text
    assert "telefon: 123 456 789, 777 888 999" in text
    assert "web: https://skola.cz/novakova" in text
    # Subject without teacher prints no contact lines.
    assert "Předmět id: TV 1\nnázev: Tělesná výchova\nzkratka: TV\n" in text


def test_parse_subjects_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid entries are skipped with a warning."""
    payload = {"Subjects": ["junk", {"SubjectName": "bez id"}, {"SubjectID": "1"}]}
    with caplog.at_level(logging.WARNING):
        subjects = Subjects.parse(payload)

    assert [s.id for s in subjects] == ["1"]
    assert subjects[0].name == ""
    assert "Skipping invalid subject entry" in caplog.text
    assert Subjects.parse({}) == []
    assert Subjects.parse({"Subjects": None}) == []


def test_parse_themes_sorted_and_fields():
    """Themes are parsed, nulls coerced and sorted oldest first."""
    result = Subjects.parse_themes(build_themes_payload())

    assert isinstance(result, SubjectThemes)
    assert result.subject == SubjectEntity(
        id="28", abbrev="ČJL", name="Český jazyk a literatura"
    )
    assert isinstance(result.themes, ThemeList)
    assert [t.date for t in result.themes] == [
        date(2026, 9, 3),
        date(2026, 9, 5),
        date(2026, 9, 10),
    ]
    assert result.themes[0] == Theme(
        date=date(2026, 9, 3),
        theme="Světový realismus",
        note="domácí četba",
        hour_caption="1. hod",
        lesson_label="1",
    )
    assert result.themes[2].note == ""


def test_theme_lookup_helpers():
    """on_date and between accept date or datetime and are inclusive."""
    themes = Subjects.parse_themes(build_themes_payload()).themes

    assert [t.theme for t in themes.on_date(date(2026, 9, 5))] == ["D a VJR"]
    assert [t.theme for t in themes.on_date(datetime(2026, 9, 10, 8))] == ["Opakování"]
    assert themes.on_date(date(2026, 9, 4)) == []

    assert [t.theme for t in themes.between(date(2026, 9, 3), date(2026, 9, 5))] == [
        "Světový realismus",
        "D a VJR",
    ]
    assert [t.theme for t in themes.between(datetime(2026, 9, 10, 12))] == ["Opakování"]
    with pytest.raises(ValueError, match="to_date"):
        themes.between(date(2026, 9, 5), date(2026, 9, 3))


def test_themes_json_and_str():
    """as_dict flattens dates, __str__ lists themes with the subject head."""
    result = Subjects.parse_themes(build_themes_payload())
    data = result.as_dict()

    assert data["subject"] == {
        "id": "28",
        "abbrev": "ČJL",
        "name": "Český jazyk a literatura",
    }
    assert data["themes"][0]["date"] == "2026-09-03"
    assert data["themes"][0]["theme"] == "Světový realismus"

    assert str(result.themes).splitlines()[1] == "2026-09-05  6. hod  D a VJR"

    text = str(result)
    assert text.startswith("Témata: Český jazyk a literatura")
    assert "2026-09-03  1. hod  Světový realismus  (domácí četba)" in text
    assert "2026-09-05  6. hod  D a VJR" in text

    # Without a subject the heading is omitted.
    bare = SubjectThemes(themes=result.themes)
    assert bare.as_dict()["subject"] is None
    assert str(bare).startswith("2026-09-03")
    only_abbrev = SubjectThemes(subject=SubjectEntity(id="1", abbrev="M"))
    assert str(only_abbrev) == "Témata: M"


def test_parse_themes_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid themes and a missing subject are handled."""
    payload = {
        "Subject": {"Abbrev": "bez id"},
        "Themes": [
            "junk",
            {"Date": "garbage", "Theme": "x"},
            {"Date": None},
            {"Date": "2026-09-01T00:00:00+02:00", "Theme": None},
        ],
    }
    with caplog.at_level(logging.WARNING):
        result = Subjects.parse_themes(payload)

    assert result.subject is None
    assert len(result.themes) == 1
    assert result.themes[0].theme == ""
    assert "Skipping invalid theme entry" in caplog.text
    assert "Skipping theme without valid date" in caplog.text
    assert Subjects.parse_themes({}).themes == []


@pytest.mark.asyncio
async def test_fetch_subjects():
    """Fetch hits the subjects endpoint and remembers the result."""
    dummy = DummyBakalari(build_payload())
    client = Subjects(dummy)  # type: ignore[arg-type]

    assert client.get_last() is None
    subjects = await client.fetch()
    assert dummy.calls == [(EndPoint.SUBJECTS, {})]
    assert [s.abbrev for s in subjects] == ["ČJL", "M", "TV"]
    assert client.get_last() is subjects

    dummy.payload = "not an object"
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch()
    assert client.get_last() is subjects


@pytest.mark.asyncio
async def test_fetch_themes_encodes_subject_id():
    """fetch_themes percent-encodes the id and remembers the result per subject."""
    dummy = DummyBakalari(build_themes_payload())
    client = Subjects(dummy)  # type: ignore[arg-type]

    assert client.get_last_themes("TV 1") is None
    result = await client.fetch_themes("TV 1")
    assert dummy.calls[-1] == (EndPoint.SUBJECT_THEMES, {"extend": "/TV%201"})
    assert client.get_last_themes("TV 1") is result
    assert client.get_last_themes("28") is None

    await client.fetch_themes("a/b")
    assert dummy.calls[-1][1] == {"extend": "/a%2Fb"}

    dummy.payload = []
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch_themes("28")


@pytest.mark.asyncio
async def test_context_manager_delegates():
    """The client enters and exits the underlying Bakalari session."""
    dummy = DummyBakalari(build_payload())
    async with Subjects(dummy) as client:  # type: ignore[arg-type]
        assert isinstance(client, Subjects)
    assert dummy.entered == 1
    assert dummy.exited == 1
