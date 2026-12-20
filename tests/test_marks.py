"""Tests for Marks module."""

import datetime as dt
import logging

from aioresponses import aioresponses
import pytest
from src.async_bakalari_api.bakalari import Bakalari
from src.async_bakalari_api.const import EndPoint
from src.async_bakalari_api.datastructure import Credentials
from src.async_bakalari_api.exceptions import Ex
from src.async_bakalari_api.marks import Marks, PredictedMark, WhatIfResult

fs = "http://fake_server"

cred: Credentials = Credentials(access_token="token", refresh_token="refresh_token")


def _payload_marks():
    """Return a synthetic payload for EndPoint.MARKS."""
    return {
        "MarkOptions": [
            {"Id": "1", "Abbrev": "Jedna", "Name": "1"},
            {"Id": "A", "Abbrev": "Áčko", "Name": "A"},
        ],
        "Subjects": [
            {
                "Subject": {"Id": "101", "Abbrev": "MAT", "Name": "Matematika"},
                "AverageText": "1.5",
                "PointsOnly": False,
                "Marks": [
                    {
                        "Id": "m1",
                        "MarkDate": "2024-01-01T12:00:00+00:00",
                        "Caption": "Písemka 1",
                        "Theme": "Lineární rovnice\n",
                        "MarkText": "1",
                        "Teacher": "Učitel A",
                        "SubjectId": "101",
                        "IsNew": True,
                        "IsPoints": False,
                        "PointsText": None,
                        "MaxPoints": None,
                        "MarkConfirmationState": "Confirmed",
                    },
                    {
                        "Id": "m2",
                        "MarkDate": "2024-01-05T08:00:00+00:00",
                        "Caption": "Písemka 2",
                        "Theme": "Funkce",
                        "MarkText": "A",
                        "Teacher": "Učitel A",
                        "SubjectId": "101",
                        "IsNew": False,
                        "IsPoints": False,
                        "PointsText": None,
                        "MaxPoints": None,
                        "MarkConfirmationState": "Unconfirmed",
                    },
                ],
            },
            {
                "Subject": {"Id": "202", "Abbrev": "AJ", "Name": "Angličtina"},
                "AverageText": "2.0",
                "PointsOnly": False,
                "Marks": [
                    {
                        "Id": "m3",
                        "MarkDate": "2024-01-03T07:30:00+00:00",
                        "Caption": "Vocabulary",
                        "Theme": "Unit 1",
                        "MarkText": "X",  # not present in MarkOptions -> triggers placeholder + warning
                        "Teacher": "Učitel B",
                        "SubjectId": "202",
                        "IsNew": True,
                        "IsPoints": False,
                        "PointsText": None,
                        "MaxPoints": None,
                    }
                ],
            },
        ],
    }


async def _prepare_marks_instance(payload=None) -> Marks:
    """Create a Bakalari + Marks instance and feed fixtures via mocked API."""
    bakalari = Bakalari(fs, credentials=cred)
    marks = Marks(bakalari)
    # authorize

    data = payload or _payload_marks()

    with aioresponses() as m:
        m.get(
            url=fs + EndPoint.MARKS.get("endpoint"),
            payload=data,
            headers={},
            status=200,
        )
        await marks.fetch_marks()

    await bakalari.__aexit__()

    return marks


async def test_marks_fetch_and_grouping():
    """Marks.fetch_marks populates subjects and marks; grouping works via get_marks_all."""
    marks = await _prepare_marks_instance()

    subjects = await marks.get_subjects()
    assert isinstance(subjects, list)
    assert len(subjects) == 2

    # Per-subject marks
    mat_marks = await marks.get_marks_by_subject("101")
    aj_marks = await marks.get_marks_by_subject("202")
    assert len(mat_marks) == 2
    assert len(aj_marks) == 1

    # Grouped view (all marks)
    groups = await marks.get_marks_all()
    # two subjects with at least one mark each
    assert len(groups) == 2
    # identifiers and some sanity
    ids = {s.id for s in groups}
    assert {"101", "202"}.issubset(ids)

    # Check that all_marks_for_subjects is a list of SubjectsBase objects
    # and that holds just marks for subject with id "101"
    all_marks_for_subjects = await marks.get_marks_all(subject_id="101")
    assert len(all_marks_for_subjects) == 1
    assert (
        all_marks_for_subjects.__repr__()
        == "[<SubjectsBase id=101 abbr=MAT name=Matematika>]"
    )

    # Empty list for unknown subject
    assert await marks.get_marks_all(subject_id="999") == []

    # Check that unknown mark option produced placeholder text (equals raw MarkText)
    # We expect the AJ mark to have marktext.text == "X"
    aj_group = next(g for g in groups if g.id == "202")
    assert len(list(aj_group.marks)) == 1
    mark = list(aj_group.marks)[0]
    assert mark.marktext is not None
    assert mark.marktext.text == "X"

    # Check __repr__ of SubjectBase
    assert (
        subjects.__repr__()
        == "[<SubjectsBase id=101 abbr=MAT name=Matematika>, <SubjectsBase id=202 abbr=AJ name=Angličtina>]"
    )

    # Check __str__ of SubjectBase
    assert (
        subjects[0].__str__()
        == "name: Matematika\nid: 101\nabbr: MAT\nAverage: 1.5\npoints_only: False\n----\n"
    )

    # Check SubjectRegistry
    assert (
        marks.subjects.__repr__()
        == "<SubjectsRegistry (id='101', abbr='MAT', name='Matematika'), (id='202', abbr='AJ', name='Angličtina')>"
    )

    assert (
        "202 abbr: AJ name: Angličtina average_text: 2.0 points_only: False"
        in marks.subjects.__str__()
    )
    assert (
        "101 abbr: MAT name: Matematika average_text: 1.5 points_only: False"
        in marks.subjects.__str__()
    )

    assert "subject_id: 101" in marks.subjects.get_marks("101").__str__()
    assert "subject_id: 202" in marks.subjects.get_marks("202").__str__()
    assert "subject_id: 202" not in marks.subjects.get_marks("101").__str__()

    formatted = mat_marks[0].__str__()

    assert "id: m1" in formatted


async def test_marks_new_and_date_filters():
    """Test new marks and date range filters."""
    marks = await _prepare_marks_instance()

    # All new marks (is_new=True): m1 (MAT) + m3 (AJ) => grouped by subjects => 2 groups
    new_grouped = await marks.get_new_marks()
    assert len(new_grouped) == 2
    ids = {s.id for s in new_grouped}
    assert {"101", "202"}.issubset(ids)

    # By date - one day containing only m1 (2024-01-01)
    date_from = dt.datetime(2024, 1, 1)
    date_to = dt.datetime(2024, 1, 1)
    by_day = await marks.get_new_marks_by_date(date_from, date_to)
    # only MAT group present, because AJ's m3 is on 2024-01-03
    assert len(by_day) == 1
    assert by_day[0].id == "101"
    assert len(list(by_day[0].marks)) == 1
    assert list(by_day[0].marks)[0].id == "m1"

    date_to = dt.datetime(2024, 1, 2)
    # By range 2024-01-01 to 2024-01-02: only m1
    by_range = await marks.get_new_marks_by_date(date_from=date_from, date_to=date_to)
    assert len(by_range) == 1
    assert by_range[0].id == "101"
    assert len(list(by_range[0].marks)) == 1
    assert list(by_range[0].marks)[0].id == "m1"

    date_from = dt.datetime(2024, 1, 2)
    date_to = dt.datetime(2024, 1, 4)

    # Only for specific subject in a range
    by_subject = await marks.get_new_marks_by_date(
        date_from=date_from, date_to=date_to, subject_id="202"
    )
    # AJ only, with m3
    assert len(by_subject) == 1
    assert by_subject[0].id == "202"
    assert len(list(by_subject[0].marks)) == 1
    assert list(by_subject[0].marks)[0].id == "m3"

    by_subject_non_exist = await marks.get_new_marks_by_date(
        date_from=date_from, date_to=date_to, subject_id="999"
    )
    assert len(by_subject_non_exist) == 0

    # get_marks_all filter: single day containing m2 only (2024-01-05)
    date_from = dt.datetime(2024, 1, 5)
    all_day = await marks.get_marks_all(date_from=date_from)
    assert len(all_day) == 1
    assert all_day[0].id == "101"
    mm = list(all_day[0].marks)
    assert len(mm) == 1 and mm[0].id == "m2"

    # get_marks_all filter: single day, specified with subjectcontaining m2 only (2024-01-05)
    date_from = dt.datetime(2024, 1, 5)
    date_to = date_from
    all_day = await marks.get_marks_all(
        subject_id="101", date_from=date_from, date_to=date_to
    )
    assert len(all_day) == 1
    assert all_day[0].id == "101"
    mm = list(all_day[0].marks)
    assert len(mm) == 1 and mm[0].id == "m2"


async def test_format_and_print_all_marks(capsys):
    """Test formatted output and printing helpers."""
    marks = await _prepare_marks_instance()

    formatted = await marks.format_all_marks()

    # headers and some content present
    assert "Matematika (MAT) | average: 1.5" in formatted
    assert "Angličtina (AJ) | average: 2.0" in formatted
    # contains lines with dates and captions
    assert "[2024-01-01] Písemka 1 -> 1 [NEW]" in formatted
    assert "[2024-01-05] Písemka 2 -> A" in formatted
    # placeholder "X" appears for AJ mark
    assert "[2024-01-03] Vocabulary -> X" in formatted


async def test_missing_markoptions_logs_warning(caplog: pytest.LogCaptureFixture):
    """If MarkText is missing in options, a warning is logged and placeholder is used."""
    with caplog.at_level(logging.WARNING, logger="Bakalari API"):
        await _prepare_marks_instance()
    # Verify the warning about MarkOptions not found is present
    assert any(
        "MarkOptions not found for MarkText" in rec.message for rec in caplog.records
    )


async def test_unknown_subject_logs_warning(caplog: pytest.LogCaptureFixture):
    """If a mark references a non-existent subject_id, a warning is logged and the mark is skipped."""
    payload = {
        "MarkOptions": [
            {"Id": "1", "Abbrev": "1", "Name": "Jedna"},
        ],
        "Subjects": [
            {
                "Subject": {"Id": "101", "Abbrev": "MAT", "Name": "Matematika"},
                "AverageText": "1.0",
                "PointsOnly": False,
                "Marks": [
                    {
                        "Id": "mx",
                        "MarkDate": "2024-01-10T08:00:00+00:00",
                        "Caption": "Orphan mark",
                        "Theme": "",
                        "MarkText": "1",
                        "Teacher": "Učitel X",
                        "SubjectId": "999",  # non-existent subject
                        "IsNew": False,
                        "IsPoints": False,
                        "PointsText": None,
                        "MaxPoints": None,
                    }
                ],
            }
        ],
    }

    with caplog.at_level(logging.WARNING, logger="Bakalari API"):
        marks = await _prepare_marks_instance(payload=payload)

    # Warning is logged for unknown subject
    assert any(
        "Subject 999 not found for mark mx" in rec.message for rec in caplog.records
    )

    # Subject 101 exists, but the orphan mark (mx) must not be attached anywhere
    subjects = await marks.get_subjects()
    assert isinstance(subjects, list)
    assert len(subjects) == 1

    mat_marks = await marks.get_marks_by_subject("101")
    assert isinstance(mat_marks, list)
    assert len(mat_marks) == 0

    # Grouped result should be empty because no subject has any marks
    groups = await marks.get_marks_all()
    assert isinstance(groups, list)
    assert len(groups) == 0


async def test_combined_valid_and_orphan_marks(caplog: pytest.LogCaptureFixture):
    """Payload with both valid and orphan marks: only valid marks are kept, orphan logs warning."""
    payload = {
        "MarkOptions": [
            {"Id": "1", "Abbrev": "1", "Name": "Jedna"},
        ],
        "Subjects": [
            {
                "Subject": {"Id": "101", "Abbrev": "MAT", "Name": "Matematika"},
                "AverageText": "1.0",
                "PointsOnly": False,
                "Marks": [
                    {
                        "Id": "mv",
                        "MarkDate": "2024-02-01T08:00:00+00:00",
                        "Caption": "Valid mark",
                        "Theme": "",
                        "MarkText": "1",
                        "Teacher": "Učitel X",
                        "SubjectId": "101",  # valid subject
                        "IsNew": False,
                        "IsPoints": False,
                        "PointsText": None,
                        "MaxPoints": None,
                    },
                    {
                        "Id": "mo",
                        "MarkDate": "2024-02-02T08:00:00+00:00",
                        "Caption": "Orphan mark",
                        "Theme": "",
                        "MarkText": "1",
                        "Teacher": "Učitel X",
                        "SubjectId": "999",  # non-existent subject
                        "IsNew": False,
                        "IsPoints": False,
                        "PointsText": None,
                        "MaxPoints": None,
                    },
                ],
            }
        ],
    }

    with caplog.at_level(logging.WARNING, logger="Bakalari API"):
        marks = await _prepare_marks_instance(payload=payload)

    # Warning about orphan mark is logged
    assert any(
        "Subject 999 not found for mark mo" in rec.message for rec in caplog.records
    )

    # Subject exists
    subjects = await marks.get_subjects()
    assert isinstance(subjects, list)
    assert len(subjects) == 1
    assert subjects[0].id == "101"

    # Only valid mark 'mv' is present for subject 101
    mat_marks = await marks.get_marks_by_subject("101")
    assert isinstance(mat_marks, list)
    assert len(mat_marks) == 1
    assert mat_marks[0].id == "mv"

    # Grouped output includes only the valid mark
    groups = await marks.get_marks_all()
    assert isinstance(groups, list)
    assert len(groups) == 1
    assert groups[0].id == "101"
    mm = list(groups[0].marks)
    assert len(mm) == 1 and mm[0].id == "mv"


async def test_async_sign_marks_success():
    """Test async_sign_marks posts subject list and returns response payload."""
    bakalari = Bakalari(server=fs, credentials=cred)
    marks = Marks(bakalari)

    with aioresponses() as m:
        m.post(
            url=fs + EndPoint.SIGN_MARKS.get("endpoint"),
            payload={"ok": True},
            headers={},
            status=200,
        )
        res = await marks.async_sign_marks(["101", "202"])
        assert res == {"ok": True}

    await bakalari.__aexit__()


def _what_if_response():
    return {
        "Marks": [
            {
                "MarkDate": "2020-01-28T00:00:00+01:00",
                "Caption": "Májovci",
                "MarkText": "3",
                "Weight": 5,
                "SubjectId": "101",
                "IsPoints": False,
                "Id": "m1",
                "PointsText": "",
                "MaxPoints": 0,
            },
            {
                "MarkDate": "2020-02-21T15:34:12+01:00",
                "Caption": None,
                "MarkText": "1",
                "Weight": 3,
                "SubjectId": "101",
                "IsPoints": False,
                "Id": None,
                "PointsText": "",
                "MaxPoints": 0,
            },
            "garbage",
            {"Id": "x", "MarkText": "2", "Weight": "abc", "MarkDate": "not a date"},
        ],
        "Subject": {"Id": "101", "Abbrev": "MAT ", "Name": "Matematika"},
        "AverageText": "2,25 ",
        "TemporaryMark": "",
        "SubjectNote": "",
        "TemporaryMarkNote": "",
        "PointsOnly": False,
        "MarkPredictionEnabled": True,
    }


async def test_what_if_sends_existing_and_predicted_marks(caplog):
    """what_if posts the subject's marks plus the predicted ones and parses the reply."""
    marks = await _prepare_marks_instance()
    url = fs + EndPoint.MARKS_WHAT_IF.get("endpoint")

    with aioresponses() as m:
        m.post(url=url, payload=_what_if_response(), headers={}, status=200)
        result = await marks.what_if(
            "101", [PredictedMark("1", weight=3), ("2-", 2), "1"]
        )
        request = next(iter(m.requests.values()))[0]

    body = request.kwargs["json"]
    existing = [item for item in body if item["Id"] is not None]
    predicted = [item for item in body if item["Id"] is None]
    assert {item["Id"] for item in existing} == {"m1", "m2"}
    assert all(item["SubjectId"] == "101" for item in body)
    assert all(isinstance(item["Weight"], int) for item in body)
    assert [(p["MarkText"], p["Weight"], p["MaxPoints"]) for p in predicted] == [
        ("1", 3, 0),
        ("2-", 2, 0),
        ("1", 1, 0),
    ]

    assert isinstance(result, WhatIfResult)
    assert result.subject_id == "101"
    assert result.subject_abbr == "MAT"
    assert result.subject_name == "Matematika"
    assert result.average_text == "2,25 "
    assert result.average == 2.25
    assert result.prediction_enabled is True
    assert [mk.mark_text for mk in result.marks] == ["3", "1", "2"]
    assert [mk.is_predicted for mk in result.marks] == [False, True, False]
    assert result.marks[0].date is not None
    assert result.marks[2].weight is None
    assert result.marks[2].date is None
    assert len(result.predicted) == 1
    assert "Skipping invalid what-if mark" in caplog.text

    data = result.as_dict()
    assert data["marks"][1]["is_predicted"] is True
    assert data["marks"][0]["date"].startswith("2020-01-28")
    text = str(result)
    assert "Matematika (MAT)" in text
    assert "(předpověď)" in text
    assert "průměr: 2,25" in text

    await marks.bakalari.__aexit__()


async def test_what_if_validation_and_invalid_response():
    """Unknown subject or no marks raise ValueError, non-object reply InvalidResponse."""
    marks = await _prepare_marks_instance()
    url = fs + EndPoint.MARKS_WHAT_IF.get("endpoint")

    with pytest.raises(ValueError, match="Unknown subject"):
        await marks.what_if("nope", ["1"])
    with pytest.raises(ValueError, match="At least one"):
        await marks.what_if("101", [])

    with aioresponses() as m:
        m.post(url=url, payload=["not", "an", "object"], headers={}, status=200)
        with pytest.raises(Ex.InvalidResponse):
            await marks.what_if("101", ["1"])

    with aioresponses() as m:
        m.post(
            url=url, payload={"AverageText": "", "Marks": None}, headers={}, status=200
        )
        result = await marks.what_if("101", ["1"])
    assert result.average is None
    assert result.marks == []
    assert result.subject_abbr == "MAT"
    assert "průměr: -" in result.format()

    await marks.bakalari.__aexit__()


async def test_count_new_returns_number_or_raises():
    """count_new returns the bare number, anything else is InvalidResponse."""
    bakalari = Bakalari(server=fs, credentials=cred)
    marks = Marks(bakalari)
    url = fs + EndPoint.MARKS_COUNT_NEW.get("endpoint")

    with aioresponses() as m:
        m.get(url=url, payload=3, headers={}, status=200)
        assert await marks.count_new() == 3

    with aioresponses() as m:
        m.get(url=url, payload={"count": 3}, headers={}, status=200)
        with pytest.raises(Ex.InvalidResponse):
            await marks.count_new()

    await bakalari.__aexit__()


async def test_async_sign_marks_invalid_input_returns_none():
    """Invalid inputs should early-return None and perform no request."""
    bakalari = Bakalari(server=fs, credentials=cred)
    marks = Marks(bakalari)

    assert await marks.async_sign_marks([]) is None
    assert await marks.async_sign_marks(None) is None  # type: ignore[arg-type]
    assert await marks.async_sign_marks("101") is None  # type: ignore[arg-type]

    await bakalari.__aexit__()


async def test_marks_marksoptions():
    """Marks.marksoptions returns a string representation of the options."""

    marks = await _prepare_marks_instance()

    assert "id: A abbrev: Áčko text: A" in marks.marksoptions.__str__()
    assert "id: 1 abbrev: Jedna text: 1" in marks.marksoptions.__str__()
    assert "id: A abbrev: Áčko text: A" in marks.marksoptions.__format__("")

    assert "id: A abbrev: Áčko text: A" in marks.marksoptions.__format__("")


async def test_marks_markoptionsregistry():
    """Marks.marksoptionsregistry returns a string representation of the options."""

    marks = await _prepare_marks_instance()

    assert (
        marks.marksoptions.registry.__repr__()
        == "<MarkOptionsRegistry (id='1', abbr='Jedna', text='1'), (id='A', abbr='Áčko', text='A')>"
    )


async def test_marks_registry():
    """Test date functions."""

    marks = await _prepare_marks_instance()

    mat_marks = marks.subjects.get_marks("101")

    assert (
        mat_marks.get_marks_by_date(date=None) == []  # pyright: ignore[reportArgumentType]
    )
    assert (
        "id='m2'"
        in mat_marks.get_marks_by_date(
            date=dt.datetime(2024, 1, 5), subject_id="101"
        ).__repr__()
    )

    assert "<MarksRegistry" in repr(mat_marks)

    assert "MarksBase" in repr(mat_marks.get("m2"))
    assert "Písemka 2" in repr(mat_marks.get("m2"))
    assert "subject_id='101'" in repr(mat_marks.get("m2"))


async def test_format_points():
    """Marks.format_points returns a string representation of the points."""

    payload = {
        "MarkOptions": [
            {"Id": "1", "Abbrev": "1", "Name": "Jedna"},
        ],
        "Subjects": [
            {
                "Subject": {"Id": "101", "Abbrev": "MAT", "Name": "Matematika"},
                "AverageText": "1.0",
                "PointsOnly": True,
                "Marks": [
                    {
                        "Id": "pt1",
                        "MarkDate": "2024-01-10T08:00:00+00:00",
                        "Caption": "Points 1",
                        "Theme": "",
                        "MarkText": "",
                        "Teacher": "Učitel",
                        "SubjectId": "101",
                        "IsNew": False,
                        "IsPoints": True,
                        "PointsText": 10,
                        "MaxPoints": None,
                    },
                    {
                        "Id": "pt2",
                        "MarkDate": "2024-01-15T08:00:00+00:00",
                        "Caption": "Points 2",
                        "Theme": "",
                        "MarkText": "",
                        "Teacher": "Učitel",
                        "SubjectId": "101",
                        "IsNew": False,
                        "IsPoints": True,
                        "PointsText": 20,
                        "MaxPoints": 100,
                    },
                ],
            }
        ],
    }

    marks = await _prepare_marks_instance(payload=payload)

    formatted = await marks.format_all_marks()

    # headers and some content present
    assert "Matematika (MAT) | average: 1.0" in formatted
    assert "points_only: True" in formatted
    assert "[2024-01-10] Points 1" in formatted
    assert "[2024-01-15] Points 2" in formatted
    assert "points: 10" in formatted
    assert "points: 20 / 100" in formatted


async def test_get_flat_ordering_and_predicate():
    """Test flat view ordering (asc/desc) and predicate filtering."""
    marks = await _prepare_marks_instance()

    flat_desc = await marks.get_flat(order="desc")
    ids_desc = [m.id for m in flat_desc]
    assert ids_desc == ["m2", "m3", "m1"]

    flat_asc = await marks.get_flat(order="asc")
    ids_asc = [m.id for m in flat_asc]
    assert ids_asc == ["m1", "m3", "m2"]

    # Only new marks, ascending
    flat_new = await marks.get_flat(predicate=lambda m: m.is_new, order="asc")
    ids_new = [m.id for m in flat_new]
    assert ids_new == ["m1", "m3"]


async def test_get_snapshot_dict_and_nondict():
    """Test snapshot in dict mode and object mode, including ordering."""
    marks = await _prepare_marks_instance()

    snapshot = await marks.get_snapshot(to_dict=True, order="desc")
    assert set(snapshot["subjects"].keys()) == {"101", "202"}
    assert set(snapshot["marks_grouped"].keys()) == {"101", "202"}
    assert len(snapshot["marks_flat"]) == 3
    # newest first in desc
    assert snapshot["marks_flat"][0]["id"] == "m2"

    snapshot_nd = await marks.get_snapshot(to_dict=False, order="asc")
    assert len(snapshot_nd["marks_flat"]) == 3
    first_item = snapshot_nd["marks_flat"][0]
    assert not isinstance(first_item, dict)
    assert hasattr(first_item, "id")
    # oldest first in asc
    assert first_item.id == "m1"


async def test_get_snapshot_for_school_year():
    """Test snapshot for a given school year range."""
    marks = await _prepare_marks_instance()

    school_year = (dt.datetime(2024, 1, 1), dt.datetime(2024, 1, 31))
    snap = await marks.get_snapshot_for_school_year(
        school_year=school_year, order="desc"
    )
    assert len(snap["marks_flat"]) == 3


async def test_diff_ids_detection():
    """Test diff of mark IDs against previous set."""
    marks = await _prepare_marks_instance()

    previous = {"m1", "m2"}
    new_ids, new_items = await marks.diff_ids(previous_ids=previous)
    assert new_ids == {"m3"}
    assert [m.id for m in new_items] == ["m3"]


async def test_get_subjects_map_and_iter_grouped_filters():
    """Test subjects map and iter_grouped with subject filter and predicate."""
    marks = await _prepare_marks_instance()

    subs = marks.get_subjects_map()
    assert subs["101"].abbr == "MAT"
    assert subs["202"].abbr == "AJ"

    grouped = list(marks.iter_grouped(subject_id="101"))
    assert len(grouped) == 1
    subj, marks_list = grouped[0]
    assert subj.id == "101"
    assert len(marks_list) == 2

    grouped_new = list(
        marks.iter_grouped(subject_id="101", predicate=lambda m: m.is_new)
    )
    assert len(grouped_new) == 1
    _, marks_list_new = grouped_new[0]
    assert [m.id for m in marks_list_new] == ["m1"]


async def test_get_flat_subject_filter_and_range():
    """Test flat view filtered by subject and date range."""
    marks = await _prepare_marks_instance()

    date_from = dt.datetime(2024, 1, 5)
    date_to = dt.datetime(2024, 1, 5)
    flat = await marks.get_flat(
        subject_id="101", date_from=date_from, date_to=date_to, order="desc"
    )
    assert [m.id for m in flat] == ["m2"]


async def test_unconfirmed_marks():
    """Test uncinfirmed marks."""

    marks = await _prepare_marks_instance()

    unconfirmed = await marks.get_unconfirmed_marks()
    assert len(unconfirmed) == 2


async def test_iter_grouped_unknown_subject_returns_empty():
    """Ensure iter_grouped returns empty list for unknown subject_id (early return branch)."""
    marks = await _prepare_marks_instance()
    grouped = list(marks.iter_grouped(subject_id="999"))
    assert grouped == []


async def test_get_all_marks_summary():
    """Test get_all_marks_summary method."""

    payload = {
        "MarkOptions": [
            {"Id": "1", "Abbrev": "Jedna", "Name": "1"},
        ],
        "Subjects": [
            {
                "Subject": {"Id": "101", "Abbrev": "MAT", "Name": "Matematika"},
                "AverageText": "1.0",
                "PointsOnly": True,
                "Marks": [
                    {
                        "Id": "pt1",
                        "MarkDate": "2024-01-10T08:00:00+00:00",
                        "Caption": "Points 1",
                        "Theme": "",
                        "MarkText": "",
                        "Teacher": "Učitel",
                        "SubjectId": "101",
                        "IsNew": False,
                        "IsPoints": True,
                        "PointsText": 10,
                        "MaxPoints": None,
                    },
                    {
                        "Id": "pt2",
                        "MarkDate": "2024-01-15T08:00:00+00:00",
                        "Caption": "Points 2",
                        "Theme": "",
                        "MarkText": "",
                        "Teacher": "Učitel",
                        "SubjectId": "101",
                        "IsNew": False,
                        "IsPoints": True,
                        "PointsText": 20,
                        "MaxPoints": 100,
                    },
                ],
            }
        ],
    }

    # Non point marks
    marks = await _prepare_marks_instance()

    summary = await marks.get_all_marks_summary()
    assert summary["avg"] == "1.75"
    assert summary["total_marks"] == "3"
    assert summary["subjects"] == "2"
    assert summary["wavg"] == "1.0"

    # Points marks
    marks = await _prepare_marks_instance(payload)

    summary = await marks.get_all_marks_summary()
    assert summary["total_point_marks"] == "2"

    # non subject marks

    marks_null = await _prepare_marks_instance(payload={"Null": False})

    summary_null = await marks_null.get_all_marks_summary()

    assert summary_null["subjects"] == "0"
    assert summary_null["wavg"] == "0"
    assert summary_null["avg"] == "0"
    assert summary_null["total_marks"] == "0"
