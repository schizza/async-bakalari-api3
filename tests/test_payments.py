"""Tests for the Payments module."""

from __future__ import annotations

from datetime import date, datetime
import logging

from async_bakalari_api.const import EndPoint
from async_bakalari_api.exceptions import Ex
from async_bakalari_api.payments import (
    ClassFund,
    ClassFundItem,
    ClassFundMonth,
    ClassFundSummary,
    PaymentInfo,
    Payments,
)
import pytest


def build_summary() -> dict:
    """Return a summary payload shaped like the documented response."""
    return {
        "StudentNameWithClass": "Novák Jan (1.A)",
        "Balance": 1000.00,
        "Spent": -5052.97,
    }


def build_classfund() -> dict:
    """Return a class fund payload shaped like the documented response."""
    return {
        "MonthlyData": [
            {
                "Date": "2024-09-01T00:00:00+02:00",
                "MonthlyBalance": 160,
                "Items": [
                    {
                        "Description": "Kino 1.A",
                        "Date": "2024-09-04T00:00:00+02:00",
                        "Amount": -40,
                    },
                    {
                        "Description": "Příjem z banky (Jana Nováková)",
                        "Date": "2024-09-02T00:00:00+02:00",
                        "Amount": 200,
                    },
                ],
            },
            {
                "Date": "2024-08-01T00:00:00+02:00",
                "MonthlyBalance": -50,
                "Items": [
                    {
                        "Description": "Pracovní sešit Chemie 1",
                        "Date": "2024-08-29T00:00:00+02:00",
                        "Amount": -400,
                    },
                    {
                        "Description": "Příjem z banky (Jan Novák)",
                        "Date": "2024-08-01T00:00:00+02:00",
                        "Amount": 350,
                    },
                ],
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
    """Both payments endpoints are GETs on the documented paths."""
    assert (
        EndPoint.PAYMENTS_CLASSFUND_SUMMARY.endpoint
        == "/api/3/payments/classfund/summary"
    )
    assert EndPoint.PAYMENTS_CLASSFUND.endpoint == "/api/3/payments/classfund"
    assert EndPoint.PAYMENTS_CLASSFUND_SUMMARY.method == "get"
    assert EndPoint.PAYMENTS_CLASSFUND.method == "get"


def test_parse_summary_and_format():
    """The summary keeps name and amounts and formats them in Czech."""
    summary = Payments.parse_summary(build_summary())

    assert summary == ClassFundSummary(
        student_name_with_class="Novák Jan (1.A)", balance=1000.0, spent=-5052.97
    )
    assert summary.as_dict() == {
        "student_name_with_class": "Novák Jan (1.A)",
        "balance": 1000.0,
        "spent": -5052.97,
    }
    text = summary.format()
    assert text.splitlines() == [
        "Novák Jan (1.A)",
        "zůstatek: 1 000,00 Kč",
        "utraceno: -5 052,97 Kč",
    ]
    assert str(summary) == text

    garbage = Payments.parse_summary({"Balance": "abc", "Spent": True})
    assert garbage.student_name_with_class == ""
    assert garbage.balance == 0.0
    assert garbage.spent == 0.0


def test_parse_classfund_months_and_items():
    """Months keep the server order, items are parsed with dates and amounts."""
    fund = Payments.parse_classfund(build_classfund())

    assert isinstance(fund, ClassFund)
    assert [m.label for m in fund.months] == ["2024-09", "2024-08"]
    first = fund.months[0]
    assert first == ClassFundMonth(
        date=date(2024, 9, 1),
        monthly_balance=160.0,
        items=[
            ClassFundItem(description="Kino 1.A", amount=-40.0, date=date(2024, 9, 4)),
            ClassFundItem(
                description="Příjem z banky (Jana Nováková)",
                amount=200.0,
                date=date(2024, 9, 2),
            ),
        ],
    )
    assert first.items[0].is_expense and not first.items[0].is_income
    assert first.items[1].is_income and not first.items[1].is_expense
    zero = ClassFundItem(description="nic")
    assert not zero.is_income and not zero.is_expense


def test_classfund_helpers():
    """Flat items are newest first, incomes/expenses and ranges filter them."""
    fund = Payments.parse_classfund(build_classfund())

    assert [i.date for i in fund.items()] == [
        date(2024, 9, 4),
        date(2024, 9, 2),
        date(2024, 8, 29),
        date(2024, 8, 1),
    ]
    assert [i.amount for i in fund.incomes()] == [200.0, 350.0]
    assert [i.amount for i in fund.expenses()] == [-40.0, -400.0]
    assert fund.total_income == pytest.approx(550.0)
    assert fund.total_expense == pytest.approx(-440.0)

    assert [i.description for i in fund.between(date(2024, 9, 2))] == [
        "Příjem z banky (Jana Nováková)"
    ]
    assert [
        i.date for i in fund.between(datetime(2024, 8, 15, 12), datetime(2024, 9, 3))
    ] == [
        date(2024, 9, 2),
        date(2024, 8, 29),
    ]
    assert fund.between(date(2023, 1, 1), date(2023, 12, 31)) == []
    with pytest.raises(ValueError, match="date_to"):
        fund.between(date(2024, 9, 2), date(2024, 9, 1))

    # Items without a date sort last and never match a range.
    undated = ClassFund(
        months=[
            ClassFundMonth(items=[ClassFundItem(description="bez data", amount=5)]),
            ClassFundMonth(
                date=date(2024, 1, 1),
                items=[
                    ClassFundItem(description="leden", amount=1, date=date(2024, 1, 2))
                ],
            ),
        ]
    )
    assert [i.description for i in undated.items()] == ["leden", "bez data"]
    assert (
        undated.between(date(2024, 1, 1), date(2024, 12, 31))[0].description == "leden"
    )
    assert undated.months[0].label == ""


def test_classfund_as_dict_and_format():
    """as_dict is JSON friendly and format groups items by month."""
    fund = Payments.parse_classfund(build_classfund())
    data = fund.as_dict()

    assert data["total_income"] == pytest.approx(550.0)
    assert data["total_expense"] == pytest.approx(-440.0)
    assert data["months"][0]["date"] == "2024-09-01"
    assert data["months"][0]["label"] == "2024-09"
    assert data["months"][0]["monthly_balance"] == 160.0
    assert data["months"][0]["items"][0] == {
        "description": "Kino 1.A",
        "amount": -40.0,
        "date": "2024-09-04",
        "is_income": False,
        "is_expense": True,
    }

    text = fund.format()
    lines = text.splitlines()
    assert lines[0] == "2024-09  bilance: 160,00 Kč"
    assert lines[1] == "  2024-09-04       -40,00 Kč  Kino 1.A"
    assert lines[3] == "2024-08  bilance: -50,00 Kč"
    assert str(fund) == text

    assert ClassFund().format() == "Žádné platby."
    undated = ClassFund(
        months=[ClassFundMonth(items=[ClassFundItem(description="bez data", amount=5)])]
    )
    undated_text = undated.format()
    assert undated_text.splitlines()[0] == "bez data  bilance: 0,00 Kč"
    assert "bez data" in undated_text.splitlines()[1]
    assert undated.as_dict()["months"][0]["date"] is None
    assert undated.as_dict()["months"][0]["items"][0]["date"] is None


def test_parse_classfund_tolerates_garbage(caplog: pytest.LogCaptureFixture):
    """Invalid months and items are skipped, values coerced."""
    payload = {
        "MonthlyData": [
            "junk",
            {
                "Date": "garbage",
                "MonthlyBalance": "abc",
                "Items": [
                    None,
                    {"Description": None, "Date": None, "Amount": "12.5"},
                    {"Description": "bool", "Date": "", "Amount": True},
                ],
            },
            {"Date": "2024-01-01T00:00:00+01:00", "Items": "not a list"},
        ]
    }
    with caplog.at_level(logging.WARNING):
        fund = Payments.parse_classfund(payload)

    assert len(fund.months) == 2
    first = fund.months[0]
    assert first.date is None
    assert first.monthly_balance == 0.0
    assert [(i.description, i.amount, i.date) for i in first.items] == [
        ("", 12.5, None),
        ("bool", 0.0, None),
    ]
    assert fund.months[1].items == []
    assert "Skipping invalid class fund month" in caplog.text
    assert "Skipping invalid class fund item" in caplog.text

    assert Payments.parse_classfund({}).months == []
    assert Payments.parse_classfund({"MonthlyData": None}).months == []


@pytest.mark.asyncio
async def test_fetch_payment_info():
    """fetch_payment_info parses the bank details and keeps symbols as strings."""
    payload = {
        "Instructions": "Pro platbu použijte účet níže.",
        "BankAccount": "76327632/0300",
        "VariableSymbol": 123456789,
        "SpecificSymbol": 1111,
        "Amount": 0,
        "Message": "1.A  Novák Jan třídní fond",
    }
    dummy = DummyBakalari(payload)
    client = Payments(dummy)  # type: ignore[arg-type]

    assert client.get_last_payment_info() is None
    info = await client.fetch_payment_info()
    assert dummy.calls == [(EndPoint.PAYMENTS_CLASSFUND_INFO, {})]
    assert info == PaymentInfo(
        instructions="Pro platbu použijte účet níže.",
        bank_account="76327632/0300",
        variable_symbol="123456789",
        specific_symbol="1111",
        amount=0.0,
        message="1.A  Novák Jan třídní fond",
    )
    assert client.get_last_payment_info() is info
    assert info.as_dict()["variable_symbol"] == "123456789"
    text = str(info)
    assert "účet: 76327632/0300" in text
    assert "variabilní symbol: 123456789" in text
    assert "specifický symbol: 1111" in text
    assert "částka" not in text
    assert "zpráva: 1.A  Novák Jan třídní fond" in text

    bare = Payments.parse_payment_info({"BankAccount": "1/0100", "Amount": 250})
    assert bare.format() == "účet: 1/0100\nvariabilní symbol: \nčástka: 250,00 Kč"

    dummy.payload = []
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch_payment_info()
    assert client.get_last_payment_info() is info


@pytest.mark.asyncio
async def test_fetch_summary_and_cache():
    """fetch_summary hits the summary endpoint and stores the result."""
    dummy = DummyBakalari(build_summary())
    client = Payments(dummy)  # type: ignore[arg-type]

    assert client.get_last_summary() is None
    summary = await client.fetch_summary()
    assert dummy.calls == [(EndPoint.PAYMENTS_CLASSFUND_SUMMARY, {})]
    assert summary.balance == 1000.0
    assert client.get_last_summary() is summary

    dummy.payload = "nope"
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch_summary()
    assert client.get_last_summary() is summary


@pytest.mark.asyncio
async def test_fetch_classfund_params_and_validation():
    """fetch_classfund passes sort/search only when given and validates them."""
    dummy = DummyBakalari(build_classfund())
    client = Payments(dummy)  # type: ignore[arg-type]

    assert client.get_last_classfund() is None
    fund = await client.fetch_classfund()
    assert dummy.calls[-1] == (EndPoint.PAYMENTS_CLASSFUND, {"params": None})
    assert client.get_last_classfund() is fund

    await client.fetch_classfund(sort="asc")
    assert dummy.calls[-1] == (EndPoint.PAYMENTS_CLASSFUND, {"params": {"sort": "asc"}})

    await client.fetch_classfund(sort="desc", search="kino")
    assert dummy.calls[-1] == (
        EndPoint.PAYMENTS_CLASSFUND,
        {"params": {"sort": "desc", "search": "kino"}},
    )

    with pytest.raises(ValueError, match="sort"):
        await client.fetch_classfund(sort="up")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="search"):
        await client.fetch_classfund(search="   ")
    assert len(dummy.calls) == 3

    dummy.payload = [1, 2]
    with pytest.raises(Ex.InvalidResponse):
        await client.fetch_classfund()
    assert client.get_last_classfund() is not None


@pytest.mark.asyncio
async def test_context_manager_delegates():
    """The client enters and exits the underlying Bakalari session."""
    dummy = DummyBakalari(build_summary())
    async with Payments(dummy) as client:  # type: ignore[arg-type]
        assert isinstance(client, Payments)
    assert dummy.entered == 1
    assert dummy.exited == 1
