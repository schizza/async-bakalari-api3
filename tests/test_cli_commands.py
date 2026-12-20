"""Tests for the CLI commands of the modules added in 0.13.0."""

from __future__ import annotations

from argparse import Namespace

from async_bakalari_api import bakalari_demo
from async_bakalari_api.const import EndPoint
import pytest

from tests.test_final_marks import build_payload as build_final_payload
from tests.test_measures import build_payload as build_measures_payload
from tests.test_payments import build_classfund, build_summary
from tests.test_subjects import build_payload as build_subjects_payload
from tests.test_subjects import build_themes_payload
from tests.test_substitutions import build_payload as build_substitutions_payload
from tests.test_user import build_payload as build_user_payload
from tests.test_user import build_web_payload


class DummyBakalari:
    """A minimal stub of Bakalari returning payloads per endpoint."""

    def __init__(self, payloads: dict[EndPoint, object]) -> None:
        """Initialize the stub with payloads keyed by endpoint."""
        self.calls: list[tuple[EndPoint, dict]] = []
        self.payloads = payloads

    async def send_auth_request(self, request_endpoint: EndPoint, **kwargs):
        """Record the call and return the payload of the endpoint."""
        self.calls.append((request_endpoint, kwargs))
        return self.payloads[request_endpoint]


@pytest.mark.asyncio
async def test_cli_user(capsys, tmp_path):
    """User prints the profile, at-school state, login token and web modules."""
    dummy = DummyBakalari(
        {
            EndPoint.USER: build_user_payload(),
            EndPoint.USER_STUDENT_AT_SCHOOL: True,
            EndPoint.LOGIN_TOKEN: "abc123",
            EndPoint.WEB_MODULES: build_web_payload(),
        }
    )

    await bakalari_demo.user(Namespace(), dummy)
    assert dummy.calls[-1][0] == EndPoint.USER
    assert capsys.readouterr().out.strip()

    await bakalari_demo.user(Namespace(user_at_school=True), dummy)
    assert "Žák je ve škole." in capsys.readouterr().out
    dummy.payloads[EndPoint.USER_STUDENT_AT_SCHOOL] = False
    await bakalari_demo.user(Namespace(user_at_school=True), dummy)
    assert "Žák není ve škole." in capsys.readouterr().out

    await bakalari_demo.user(Namespace(user_login_token=True), dummy)
    assert capsys.readouterr().out.strip() == "abc123"

    await bakalari_demo.user(Namespace(user_web_modules=True), dummy)
    out = capsys.readouterr().out
    assert ": " in out

    target = tmp_path / "user.json"
    await bakalari_demo.user(Namespace(user_save=str(target)), dummy)
    assert "uloženy do" in capsys.readouterr().out
    assert target.exists()


@pytest.mark.asyncio
async def test_cli_substitutions(capsys, tmp_path):
    """Substitutions passes the from date and prints or saves the report."""
    dummy = DummyBakalari({EndPoint.SUBSTITUTIONS: build_substitutions_payload()})

    await bakalari_demo.substitutions(Namespace(), dummy)
    assert dummy.calls[-1] == (EndPoint.SUBSTITUTIONS, {"params": None})
    assert capsys.readouterr().out.strip()

    await bakalari_demo.substitutions(Namespace(subst_from="2026-06-15"), dummy)
    assert dummy.calls[-1] == (
        EndPoint.SUBSTITUTIONS,
        {"params": {"from": "2026-06-15"}},
    )
    capsys.readouterr()

    target = tmp_path / "subst.json"
    await bakalari_demo.substitutions(Namespace(subst_save=str(target)), dummy)
    assert "uloženy do" in capsys.readouterr().out
    assert target.exists()


@pytest.mark.asyncio
async def test_cli_subjects(capsys, tmp_path):
    """Subjects lists subjects or the themes of one subject and saves JSON."""
    dummy = DummyBakalari(
        {
            EndPoint.SUBJECTS: build_subjects_payload(),
            EndPoint.SUBJECT_THEMES: build_themes_payload(),
        }
    )

    await bakalari_demo.subjects(Namespace(), dummy)
    assert dummy.calls[-1][0] == EndPoint.SUBJECTS
    assert "Předmět" in capsys.readouterr().out

    await bakalari_demo.subjects(Namespace(subjects_themes="28"), dummy)
    assert dummy.calls[-1] == (EndPoint.SUBJECT_THEMES, {"extend": "/28"})
    assert capsys.readouterr().out.strip()

    target = tmp_path / "themes.json"
    await bakalari_demo.subjects(
        Namespace(subjects_themes="28", subjects_save=str(target)), dummy
    )
    assert "Témata uložena" in capsys.readouterr().out
    assert target.exists()

    target = tmp_path / "subjects.json"
    await bakalari_demo.subjects(Namespace(subjects_save=str(target)), dummy)
    assert "Předměty uloženy" in capsys.readouterr().out
    assert target.exists()


@pytest.mark.asyncio
async def test_cli_measures(capsys, tmp_path):
    """Measures prints the list, an empty notice, or saves JSON."""
    dummy = DummyBakalari({EndPoint.MARKS_MEASURES: build_measures_payload()})

    await bakalari_demo.measures(Namespace(), dummy)
    assert capsys.readouterr().out.strip()

    target = tmp_path / "measures.json"
    await bakalari_demo.measures(Namespace(measures_save=str(target)), dummy)
    assert "uložena do" in capsys.readouterr().out
    assert target.exists()

    dummy.payloads[EndPoint.MARKS_MEASURES] = {"PedagogicalMeasures": []}
    await bakalari_demo.measures(Namespace(), dummy)
    assert "Žádná výchovná opatření." in capsys.readouterr().out


@pytest.mark.asyncio
async def test_cli_final_marks(capsys, tmp_path):
    """Final prints all terms, only the latest one, or saves JSON."""
    dummy = DummyBakalari({EndPoint.MARKS_FINAL: build_final_payload()})

    await bakalari_demo.final_marks(Namespace(), dummy)
    full = capsys.readouterr().out
    await bakalari_demo.final_marks(Namespace(final_latest=True), dummy)
    latest = capsys.readouterr().out
    assert latest.strip()
    assert len(latest) < len(full)

    target = tmp_path / "final.json"
    await bakalari_demo.final_marks(Namespace(final_save=str(target)), dummy)
    assert "uložena do" in capsys.readouterr().out
    assert target.exists()

    dummy.payloads[EndPoint.MARKS_FINAL] = {"CertificateTerms": []}
    await bakalari_demo.final_marks(Namespace(), dummy)
    assert "Žádná vysvědčení." in capsys.readouterr().out
    await bakalari_demo.final_marks(Namespace(final_latest=True), dummy)
    assert "Žádná vysvědčení." in capsys.readouterr().out


@pytest.mark.asyncio
async def test_cli_payments(capsys, tmp_path):
    """Payments prints the summary, payment info, the list, or saves JSON."""
    dummy = DummyBakalari(
        {
            EndPoint.PAYMENTS_CLASSFUND_SUMMARY: build_summary(),
            EndPoint.PAYMENTS_CLASSFUND: build_classfund(),
            EndPoint.PAYMENTS_CLASSFUND_INFO: {"BankAccount": "1/0100"},
        }
    )

    await bakalari_demo.payments(Namespace(pay_summary=True), dummy)
    assert "zůstatek" in capsys.readouterr().out

    await bakalari_demo.payments(Namespace(pay_info=True), dummy)
    assert "účet: 1/0100" in capsys.readouterr().out

    await bakalari_demo.payments(Namespace(pay_sort="desc", pay_search="kino"), dummy)
    assert dummy.calls[-1] == (
        EndPoint.PAYMENTS_CLASSFUND,
        {"params": {"sort": "desc", "search": "kino"}},
    )
    assert capsys.readouterr().out.strip()

    target = tmp_path / "payments.json"
    await bakalari_demo.payments(Namespace(pay_save=str(target)), dummy)
    assert "Platby uloženy" in capsys.readouterr().out
    assert target.exists()


@pytest.mark.asyncio
async def test_cli_marks_what_if(capsys, monkeypatch):
    """Marks --what-if parses --mark values and prints the predicted average."""
    from src.async_bakalari_api.marks import WhatIfResult  # noqa: PLC0415

    captured = {}

    class FakeMarks:
        def __init__(self, bakalari) -> None:
            pass

        async def fetch_marks(self) -> None:
            pass

        async def what_if(self, subject_id, predicted):
            captured["subject"] = subject_id
            captured["predicted"] = [(p.mark_text, p.weight) for p in predicted]
            return WhatIfResult(
                subject_id=subject_id,
                subject_abbr="M",
                subject_name="Matematika",
                average_text="1,50",
                average=1.5,
            )

    monkeypatch.setattr(bakalari_demo, "Marks", FakeMarks)

    await bakalari_demo.marks(
        Namespace(marks_what_if="101", marks_predict=["1:5", "2"]), None
    )
    assert captured == {"subject": "101", "predicted": [("1", 5), ("2", 1)]}
    assert "průměr: 1,50" in capsys.readouterr().out

    await bakalari_demo.marks(Namespace(marks_what_if="101", marks_predict=None), None)
    assert "alespoň jednu známku" in capsys.readouterr().out

    await bakalari_demo.marks(
        Namespace(marks_what_if="101", marks_predict=["1:těžká"]), None
    )
    assert "Neplatná známka" in capsys.readouterr().out
