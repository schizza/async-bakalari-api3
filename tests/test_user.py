"""Tests for the User module."""

from __future__ import annotations

import logging

from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
from async_bakalari_api.user import (
    EnabledModule,
    User,
    UserClass,
    UserInfo,
    WebModule,
    WebModules,
)
import pytest


def build_payload() -> dict:
    """Return a payload shaped like the documented user response."""
    return {
        "UserUID": "1234/moje_id",
        "CampaignCategoryCode": "abc",
        "Class": {"Id": "XL", "Abbrev": "X.A", "Name": "X. A"},
        "FullName": "Příjmení Jméno, X.A",
        "SchoolOrganizationName": "škola",
        "SchoolType": None,
        "UserType": "parents",
        "UserTypeText": "rodič",
        "StudyYear": 1,
        "EnabledModules": [
            {
                "Module": "Komens",
                "Rights": ["ShowReceivedMessages", "SendMessages"],
            },
            {"Module": "Absence", "Rights": ["ShowAbsence", "ShowAbsencePercentage"]},
            {"Module": "Events", "Rights": ["ShowEvents"]},
            {"Module": "AccessSystem", "Rights": ["CanShowStudentPresentAtSchool"]},
        ],
        "SettingModules": {"Common": {"ActualSemester": {"SemesterId": "2"}}},
    }


def build_web_payload() -> dict:
    """Return a payload shaped like the documented webmodule response."""
    return {
        "WebModules": [
            {
                "IconId": "dokumenty",
                "SubMenu": None,
                "Url": "next/dokumentyPrehled.aspx",
                "Name": "Dokumenty",
            },
            {
                "IconId": "vyukoveZdroje",
                "SubMenu": None,
                "Url": "next/TeachingResources.aspx",
                "Name": "Výukové zdroje",
            },
        ],
        "Dashboard": {
            "IconId": None,
            "SubMenu": None,
            "Url": "next/dash.aspx",
            "Name": None,
        },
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
    """The user endpoints are GETs on the documented paths."""
    assert EndPoint.USER.endpoint == "/api/3/user"
    assert EndPoint.USER_STUDENT_AT_SCHOOL.endpoint == "/api/3/user/student-at-school"
    assert EndPoint.LOGIN_TOKEN.endpoint == "/api/3/logintoken"
    assert EndPoint.WEB_MODULES.endpoint == "/api/3/webmodule"
    assert all(
        ep.method == "get"
        for ep in (
            EndPoint.USER,
            EndPoint.USER_STUDENT_AT_SCHOOL,
            EndPoint.LOGIN_TOKEN,
            EndPoint.WEB_MODULES,
        )
    )


def test_parse_user_info():
    """All documented fields and modules are parsed."""
    info = User.parse(build_payload())

    assert info.user_uid == "1234/moje_id"
    assert info.campaign_category_code == "abc"
    assert info.school_class == UserClass(id="XL", abbrev="X.A", name="X. A")
    assert info.school_class.label == "X. A"
    assert info.full_name == "Příjmení Jméno, X.A"
    assert info.school_organization_name == "škola"
    assert info.school_type is None
    assert info.user_type == "parents"
    assert info.user_type_text == "rodič"
    assert info.study_year == 1
    assert info.enabled_modules[0] == EnabledModule(
        module="Komens", rights=["ShowReceivedMessages", "SendMessages"]
    )
    assert len(info.enabled_modules) == 4


def test_module_and_right_helpers():
    """has_module/has_right are case-insensitive, modules maps names to rights."""
    info = User.parse(build_payload())

    assert info.has_module("Absence")
    assert info.has_module("absence")
    assert not info.has_module("Marks")
    assert info.has_right("Absence", "ShowAbsencePercentage")
    assert info.has_right("absence", "showabsencepercentage")
    assert not info.has_right("Absence", "PredictMarks")
    assert not info.has_right("Marks", "ShowMarks")
    assert info.has_right("AccessSystem", "CanShowStudentPresentAtSchool")
    assert info.modules == {
        "Komens": ["ShowReceivedMessages", "SendMessages"],
        "Absence": ["ShowAbsence", "ShowAbsencePercentage"],
        "Events": ["ShowEvents"],
        "AccessSystem": ["CanShowStudentPresentAtSchool"],
    }
    # modules returns copies, mutating it does not change the info
    info.modules["Komens"].append("X")
    assert info.enabled_modules[0].rights == ["ShowReceivedMessages", "SendMessages"]


def test_as_dict_and_str():
    """as_dict is JSON friendly and __str__ lists the key facts in Czech."""
    info = User.parse(build_payload())
    data = info.as_dict()

    assert data["full_name"] == "Příjmení Jméno, X.A"
    assert data["school_class"] == {"id": "XL", "abbrev": "X.A", "name": "X. A"}
    assert data["enabled_modules"][2] == {"module": "Events", "rights": ["ShowEvents"]}
    assert data["modules"]["Events"] == ["ShowEvents"]

    text = str(info)
    assert "uživatel: Příjmení Jméno, X.A" in text
    assert "typ: rodič" in text
    assert "škola: škola" in text
    assert "třída: X. A" in text
    assert "ročník: 1" in text
    assert "  Absence: ShowAbsence, ShowAbsencePercentage" in text


def test_str_minimal_info():
    """__str__ copes with an empty user and modules without rights."""
    info = UserInfo(user_type="student", enabled_modules=[EnabledModule("Gdpr")])
    text = str(info)
    assert "typ: student" in text
    assert "třída" not in text
    assert "ročník" not in text
    assert "  Gdpr\n" in text
    assert str(UserInfo()).count("\n") == 3


def test_parse_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Missing or malformed fields fall back to safe defaults."""
    payload = {
        "Class": "not a dict",
        "StudyYear": "x",
        "SchoolType": "ZS",
        "EnabledModules": [
            "junk",
            {"Rights": ["NoModuleName"]},
            {"Module": "Marks", "Rights": "not a list"},
            {"Module": "Timetable", "Rights": [None, 1, "ShowTimetable"]},
        ],
    }
    with caplog.at_level(logging.WARNING):
        info = User.parse(payload)

    assert info.school_class is None
    assert info.study_year is None
    assert info.school_type == "ZS"
    assert info.full_name == ""
    assert info.enabled_modules == [
        EnabledModule("Marks", []),
        EnabledModule("Timetable", ["ShowTimetable"]),
    ]
    assert caplog.text.count("Skipping invalid enabled module entry") == 2

    assert User.parse({}) == UserInfo()
    assert User.parse({"EnabledModules": None, "StudyYear": True}).study_year is None
    assert User.parse({"StudyYear": "3"}).study_year == 3
    assert User.parse({"Class": {}}).school_class.label == ""


def test_parse_web_modules(caplog: pytest.LogCaptureFixture):
    """Web modules and the dashboard are parsed, junk entries skipped."""
    modules = User.parse_web_modules(build_web_payload())

    assert isinstance(modules, WebModules)
    assert modules.modules == [
        WebModule(
            icon_id="dokumenty", url="next/dokumentyPrehled.aspx", name="Dokumenty"
        ),
        WebModule(
            icon_id="vyukoveZdroje",
            url="next/TeachingResources.aspx",
            name="Výukové zdroje",
        ),
    ]
    assert modules.dashboard == WebModule(icon_id=None, url="next/dash.aspx", name=None)
    assert modules.as_dict()["dashboard"]["url"] == "next/dash.aspx"

    with caplog.at_level(logging.WARNING):
        empty = User.parse_web_modules({"WebModules": ["junk"], "Dashboard": None})
    assert empty == WebModules()
    assert "Skipping invalid web module entry" in caplog.text
    assert User.parse_web_modules({}) == WebModules()


@pytest.mark.asyncio
async def test_fetch_user_info():
    """Fetch hits the user endpoint and remembers the result."""
    dummy = DummyBakalari(build_payload())
    client = User(dummy)  # type: ignore[arg-type]

    assert client.get_last() is None
    info = await client.fetch()
    assert dummy.calls == [(EndPoint.USER, {})]
    assert info.full_name == "Příjmení Jméno, X.A"
    assert client.get_last() is info

    dummy.payload = []
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch()
    assert client.get_last() is info


@pytest.mark.asyncio
async def test_student_at_school():
    """student_at_school returns the bare boolean and rejects anything else."""
    dummy = DummyBakalari(False)
    client = User(dummy)  # type: ignore[arg-type]

    assert await client.student_at_school() is False
    assert dummy.calls[-1][0] == EndPoint.USER_STUDENT_AT_SCHOOL

    dummy.payload = True
    assert await client.student_at_school() is True

    for bad in (0, 1, "true", None, {}):
        dummy.payload = bad
        with pytest.raises(Ex.InvalidResponse):
            await client.student_at_school()


@pytest.mark.asyncio
async def test_login_token():
    """login_token returns the stripped token string."""
    dummy = DummyBakalari("  XXXXXXXX  ")
    client = User(dummy)  # type: ignore[arg-type]

    assert await client.login_token() == "XXXXXXXX"
    assert dummy.calls[-1][0] == EndPoint.LOGIN_TOKEN

    for bad in ("", "   ", None, 123, {"token": "x"}):
        dummy.payload = bad
        with pytest.raises(Ex.InvalidResponse):
            await client.login_token()


@pytest.mark.asyncio
async def test_web_modules():
    """web_modules fetches and parses the webmodule endpoint."""
    dummy = DummyBakalari(build_web_payload())
    client = User(dummy)  # type: ignore[arg-type]

    modules = await client.web_modules()
    assert dummy.calls[-1][0] == EndPoint.WEB_MODULES
    assert [m.name for m in modules.modules] == ["Dokumenty", "Výukové zdroje"]

    dummy.payload = "nope"
    with pytest.raises(Ex.InvalidResponse):
        await client.web_modules()


@pytest.mark.asyncio
async def test_context_manager_delegates():
    """The client enters and exits the underlying Bakalari session."""
    dummy = DummyBakalari(build_payload())
    async with User(dummy) as client:  # type: ignore[arg-type]
        assert isinstance(client, User)
    assert dummy.entered == 1
    assert dummy.exited == 1
